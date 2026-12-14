"""Drift since the last map check: for every start pose i on KITTI 05, align the
estimate to the ground truth at i (as if the robot had just re-checked its pose
against the map), drive L metres, and take the error at the end, split into the
sideways part (perpendicular to the heading) that pushes a car off its lane.

usage: drift.py gt_tum.txt name=path[:velo] ...   (TUM files, IMU frame unless :velo)
"""
import json
import sys

import numpy as np
from scipy.spatial.transform import Rotation as R

import os
CAL = os.environ.get("KITTI_IMU_TO_VELO", "calib_imu_to_velo.txt")


def tum(path):
    a = np.loadtxt(path)
    T = np.tile(np.eye(4), (len(a), 1, 1))
    T[:, :3, :3] = R.from_quat(a[:, 4:8]).as_matrix()
    T[:, :3, 3] = a[:, 1:4]
    return a[:, 0], T


def T_velo_imu():
    v = {l.split(":")[0]: l.split(":")[1] for l in open(CAL) if ":" in l}
    T = np.eye(4)
    T[:3, :3] = np.array(v["R"].split(), float).reshape(3, 3)
    T[:3, 3] = np.array(v["T"].split(), float)
    return T


def associate(tg, tq, max_diff=0.02):
    j = np.clip(np.searchsorted(tg, tq), 1, len(tg) - 1)
    j = np.where(np.abs(tg[j - 1] - tq) < np.abs(tg[j] - tq), j - 1, j)
    ok = np.abs(tg[j] - tq) < max_diff
    return j[ok], np.where(ok)[0]


def ape(G, Q):
    a, b = Q[:, :3, 3], G[:, :3, 3]
    ma, mb = a.mean(0), b.mean(0)
    U, S, Vt = np.linalg.svd((a - ma).T @ (b - mb))
    D = np.eye(3); D[2, 2] = np.sign(np.linalg.det(Vt.T @ U.T))
    Rm = Vt.T @ D @ U.T
    return float(np.sqrt((((Rm @ (a - ma).T).T + mb - b) ** 2).sum(1).mean()))


tg, G_all = tum(sys.argv[1])
LENGTHS = [10, 25, 50, 100, 200, 400]
out = {}
for spec in sys.argv[2:]:
    name, path = spec.split("=", 1)
    velo = path.endswith(":velo")
    tq, Q = tum(path[:-5] if velo else path)
    if velo:
        Q = Q @ T_velo_imu()
    gi, qi = associate(tg, tq)
    G, Q = G_all[gi], Q[qi]
    # one sample every 0.1 s at most (IMU-only runs at 100 Hz)
    keep = np.concatenate([[0], np.where(np.diff(tq[qi]) > 0.09)[0] + 1]) if len(qi) > 5000 else np.arange(len(qi))
    keep = np.unique(np.concatenate([keep, np.arange(0, len(qi), 10)])) if len(qi) > 5000 else keep
    G, Q = G[keep], Q[keep]
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[:, :3, 3], axis=0), axis=1))])
    res = {"ape_rmse_m": round(ape(G, Q), 3)}
    for L in LENGTHS:
        side, total = [], []
        for i in range(0, len(G), 5):
            j = int(np.searchsorted(d, d[i] + L))
            if j >= len(G):
                break
            dg = np.linalg.inv(G[i]) @ G[j]
            de = np.linalg.inv(Q[i]) @ Q[j]
            e = np.linalg.inv(dg) @ de  # estimate as seen from the true pose j (IMU frame: x fwd, y left)
            side.append(abs(e[1, 3]))
            total.append(np.linalg.norm(e[:3, 3]))
        side = np.array(side)
        res[f"{L}m"] = {"side_median": round(float(np.median(side)), 3),
                        "side_p95": round(float(np.percentile(side, 95)), 3),
                        "total_median": round(float(np.median(total)), 3), "n": len(side)}
    out[name] = res
    print(name, res["ape_rmse_m"], {k: (v["side_median"], v["side_p95"]) for k, v in res.items() if k != "ape_rmse_m"})
json.dump(out, open("drift.json", "w"), indent=1)
