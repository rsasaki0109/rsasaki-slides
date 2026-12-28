"""How far can the car go without checking its pose against the map?

For every start pose i on KITTI 05, put the car at the true pose (as if it had just
checked the map), drive L metres on the estimate alone, and look at the sideways error.
Every point of the stretch is compared with the room on the side the error pushes the
car to (lateral.npz from lateral_clearance.py).

"imu" is integrated anew from every start, from the true pose and the true velocity:
accelerations and angular rates of the OXTS unit, nothing else.

usage: drift.py <gt_tum.txt> <lateral.npz> <kitti_raw> name=path[:velo] ... imu
  TUM files in the IMU frame, or the Velodyne's pose with :velo
  kitti_raw/2011_09_30/ holds calib_imu_to_velo.txt, drive_0018_sync/oxts/timestamps.txt
  and, for "imu", drive_0018_extract/oxts
writes drift_result.json
"""
import json
import os
import sys
from datetime import datetime, timezone
from multiprocessing import Pool

import numpy as np
from scipy.spatial.transform import Rotation

GT, LAT, RAW = sys.argv[1:4]
DAY = os.path.join(RAW, "2011_09_30")
HERE = os.path.dirname(os.path.abspath(__file__))
LENGTHS = [10, 25, 50, 100, 200, 400]
SEEN = 15.0 - 0.9  # lateral_clearance.py looks 15 m to each side


def tum(path):
    a = np.loadtxt(path)
    T = np.tile(np.eye(4), (len(a), 1, 1))
    T[:, :3, :3] = Rotation.from_quat(a[:, 4:8]).as_matrix()
    T[:, :3, 3] = a[:, 1:4]
    return a[:, 0], T


def velo_from_imu():
    v = {l.split(":")[0]: l.split(":")[1] for l in open(os.path.join(DAY, "calib_imu_to_velo.txt")) if ":" in l}
    T = np.eye(4)
    T[:3, :3] = np.array(v["R"].split(), float).reshape(3, 3)
    T[:3, 3] = np.array(v["T"].split(), float)
    return T


def stamps(path):
    return np.array([datetime.strptime(l.strip()[:26], "%Y-%m-%d %H:%M:%S.%f").replace(tzinfo=timezone.utc).timestamp()
                     for l in open(path) if l.strip()])


def associate(tg, tq, max_diff=0.02):
    j = np.clip(np.searchsorted(tg, tq), 1, len(tg) - 1)
    j = np.where(np.abs(tg[j - 1] - tq) < np.abs(tg[j] - tq), j - 1, j)
    ok = np.abs(tg[j] - tq) < max_diff
    return j[ok], np.where(ok)[0]


def ape(G, Q):
    a, b = Q[:, :3, 3], G[:, :3, 3]
    ma, mb = a.mean(0), b.mean(0)
    U, _, Vt = np.linalg.svd((a - ma).T @ (b - mb))
    D = np.eye(3); D[2, 2] = np.sign(np.linalg.det(Vt.T @ U.T))
    return float(np.sqrt((((Vt.T @ D @ U.T @ (a - ma).T).T + mb - b) ** 2).sum(1).mean()))


class Imu:
    """Strapdown integration at 100 Hz, read out every 10th sample."""

    def __init__(self):
        ox = os.path.join(DAY, "2011_09_30_drive_0018_extract", "oxts")
        self.t = stamps(os.path.join(ox, "timestamps.txt"))
        d = np.array([np.loadtxt(os.path.join(ox, "data", f"{i:010d}.txt")) for i in range(len(self.t))])
        self.R = Rotation.from_euler("xyz", d[:, 3:6]).as_matrix()
        self.v = d[:, [7, 6, 10]]  # east, north, up
        self.acc, self.dt = d[:, 11:14], np.diff(self.t)
        self.dR = Rotation.from_rotvec(d[:-1, 17:20] * self.dt[:, None]).as_matrix()

    def run(self, a, b):
        R0 = self.R[a]
        R, p, v = R0.copy(), np.zeros(3), self.v[a].copy()
        out = [np.eye(4)]
        for q in range(a, b):
            acc = R @ self.acc[q] + (0.0, 0.0, -9.80665)
            h = self.dt[q]
            p = p + v * h + 0.5 * acc * h * h
            v = v + acc * h
            R = R @ self.dR[q]
            if (q + 1 - a) % 10 == 0:
                T = np.eye(4); T[:3, :3] = R0.T @ R; T[:3, 3] = R0.T @ p
                out.append(T)
        return np.array(out)


def run(spec):
    tg, G_all = tum(GT)
    lat = np.load(LAT)
    room_l, room_r = np.full((2, 3000), np.nan)
    room_l[lat["idx"]], room_r[lat["idx"]] = lat["L"] - 0.9, lat["R"] - 0.9
    if spec == "imu":
        name, imu = "imu", Imu()
        sel = np.arange(0, len(tg), 10)
        G, t = G_all[sel], tg[sel]
        assert np.allclose(imu.t, tg, atol=1e-3)
    else:
        name, path = spec.split("=", 1)
        velo = path.endswith(":velo")
        tq, Q = tum(path[:-5] if velo else path)
        if velo:
            Q = Q @ velo_from_imu()
        gi, qi = associate(tg, tq)
        G, Q, t = G_all[gi], Q[qi], tq[qi]
    sync = stamps(os.path.join(DAY, "2011_09_30_drive_0018_sync", "oxts", "timestamps.txt"))
    f = np.abs(sync[None] - t[:, None]).argmin(1)
    L_, R_ = room_l[f], room_r[f]
    # skip standstill (no measurement) and spots where the map says the real car did not fit
    usable = ~np.isnan(L_) & (np.fmin(L_, R_) >= 0)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[:, :3, 3], axis=0), axis=1))])
    side, hit, n = {L: [] for L in LENGTHS}, dict.fromkeys(LENGTHS, 0), dict.fromkeys(LENGTHS, 0)
    for i in range(0, len(G), 5):
        ends = {L: int(np.searchsorted(d, d[i] + L)) for L in LENGTHS}
        ends = {L: j for L, j in ends.items() if j < len(G)}
        if not ends:
            break
        k = np.arange(i, max(ends.values()) + 1)
        rel = imu.run(sel[i], sel[k[-1]]) if spec == "imu" else np.linalg.inv(Q[i]) @ Q[k]
        # estimate as seen from the true pose (x forward, y left)
        y = (np.linalg.inv(np.linalg.inv(G[i]) @ G[k]) @ rel)[:, 1, 3]
        # the estimate is off to the left -> the car steers back to the right, and vice versa
        off = np.abs(y) > np.minimum(np.where(y > 0, R_[k], L_[k]), SEEN)
        for L, j in ends.items():
            m = np.arange(0, j - i + 1, 2)
            m = m[usable[k[m]]]
            side[L].append(abs(y[j - i])); n[L] += len(m); hit[L] += int(off[m].sum())
    res = {} if spec == "imu" else {"ape_rmse_m": round(ape(G, Q), 3)}
    for L in LENGTHS:
        res[f"{L}m"] = {"side_median": round(float(np.median(side[L])), 3),
                        "side_p95": round(float(np.percentile(side[L], 95)), 3),
                        "off_lane_pct": round(100 * hit[L] / n[L], 2), "n": len(side[L])}
    return name, res


if __name__ == "__main__":
    with Pool(4) as pool:
        out = dict(pool.imap(run, sys.argv[4:]))
    for name, r in out.items():
        print(name, r.get("ape_rmse_m", ""))
        for L in LENGTHS:
            print("  %3d m  side median %.2f p95 %.2f m, off lane %.2f%%" % (L, *[r[f"{L}m"][k] for k in ("side_median", "side_p95", "off_lane_pct")]))
    json.dump(out, open(os.path.join(HERE, "drift_result.json"), "w"), indent=1)
