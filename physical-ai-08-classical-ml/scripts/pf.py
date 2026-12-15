"""Particle filter global localization on a LiDAR map of KITTI 05 (unknown start).

Map: 2D obstacle grid (0.2 m) from the EVEN scans (frames 0, 20, 40, ...), as in #4.
Localize with the ODD scans (frames 10, 30, ...), so no scan is matched to itself.
Odometry: true motion between used scans + 5% length noise + 0.02 rad heading noise.
Start: unknown. Particles spread over every cell within 3 m of the mapped road
(the prior "the car is on a road"), random heading.
Measurement: likelihood field (distance to nearest obstacle cell, capped 2 m),
120 points per scan, sigma 0.5 m, tempered by 1/10.
Metrics per run: scans until the estimate is within 2 m and stays; whether it
settled at a wrong place (cloud < 3 m wide, > 5 m from truth at the end).

With SCAN_SOURCE=sim (used in #9), the localization scans are replaced by scans a
simulator would give: rays cast in the same obstacle grid from the true pose (720 directions,
2.5-30 m, range noise 2 cm). Everything else is identical.

usage: pf.py <raw_dir> <poses_05.txt> <out.json>
"""
import glob
import json
import os
import sys
import time

import numpy as np
from scipy.ndimage import distance_transform_edt

raw, poses_path, out = sys.argv[1:4]
RES = 0.2
VELO_H = 1.73


def read(path):
    d = {}
    for line in open(path):
        if ":" in line:
            k, v = line.split(":", 1)
            try:
                d[k] = np.array([float(x) for x in v.split()])
            except ValueError:
                pass
    return d


c2c = read(os.path.join(raw, "calib_cam_to_cam.txt"))
v2c = read(os.path.join(raw, "calib_velo_to_cam.txt"))
R0 = np.eye(4); R0[:3, :3] = c2c["R_rect_00"].reshape(3, 3)
Tv = np.eye(4); Tv[:3, :3] = v2c["R"].reshape(3, 3); Tv[:3, 3] = v2c["T"]
T_cam_velo = R0 @ Tv
P = np.loadtxt(poses_path).reshape(-1, 3, 4)

scans = {}
for f in sorted(glob.glob(os.path.join(raw, "velodyne_points", "*.bin"))):
    k = int(os.path.basename(f)[:-4])
    v = np.fromfile(f, dtype=np.float32).reshape(-1, 4)[:, :3].astype(np.float64)
    h = v[:, 2] + VELO_H
    r = np.linalg.norm(v[:, :2], axis=1)
    keep = (h > 0.3) & (h < 2.0) & (r < 30) & (r > 2.5)
    pc = (T_cam_velo[:3, :3] @ v[keep].T).T + T_cam_velo[:3, 3]  # camera frame
    scans[k] = pc[:, [0, 2]]  # (x right, z forward) in the camera frame


def pose2d(k):
    T = P[k]
    # heading of the camera z axis on the ground plane (x, z)
    return np.array([T[0, 3], T[2, 3], np.arctan2(T[0, 2], T[2, 2])])


def to_world(pts, pose):
    # camera frame (x right, z fwd) -> world (x, z); rotation about the up axis
    x, z, th = pose
    c, s = np.cos(th), np.sin(th)
    return np.stack([x + c * pts[:, 0] + s * pts[:, 1], z - s * pts[:, 0] + c * pts[:, 1]], 1)


frames = sorted(scans)
map_frames = frames[0::2]
loc_frames = frames[1::2]
# sanity: world points from pose2d must match the 3D transform
k0 = frames[5]
T = np.eye(4); T[:3, :] = P[k0]
v3 = (T[:3, :3] @ np.c_[scans[k0][:, 0], np.zeros(len(scans[k0])), scans[k0][:, 1]].T).T + T[:3, 3]
assert np.abs(to_world(scans[k0], pose2d(k0)) - v3[:, [0, 2]]).max() < 0.5

pts = np.concatenate([to_world(scans[k], pose2d(k)) for k in map_frames])
route = P[:, [0, 2], 3]
lo = np.minimum(pts.min(0), route.min(0)) - 10
shape = (np.ceil((np.maximum(pts.max(0), route.max(0)) + 10 - lo) / RES)).astype(int)
occ = np.zeros(shape, bool)
ij = np.floor((pts - lo) / RES).astype(int)
occ[ij[:, 0], ij[:, 1]] = True
dist = np.minimum(distance_transform_edt(~occ) * RES, 2.0).astype(np.float32)
# road prior: cells within 3 m of the route, from the map-building drive
road = np.zeros(shape, bool)
rij = np.floor((route - lo) / RES).astype(int)
road[rij[:, 0], rij[:, 1]] = True
road = distance_transform_edt(~road) * RES < 3.0
road_cells = np.argwhere(road)
if os.environ.get("SCAN_SOURCE") == "sim":
    rng0 = np.random.default_rng(123)
    ang = np.linspace(-np.pi, np.pi, 720, endpoint=False)
    rr = np.arange(2.5, 30.0, 0.1)
    for k in loc_frames:
        pose = pose2d(k)
        loc = np.stack([np.outer(np.sin(ang), rr), np.outer(np.cos(ang), rr)], -1)  # (720, R, 2) x right, z fwd
        w = to_world(loc.reshape(-1, 2), pose).reshape(len(ang), len(rr), 2)
        ij_ = np.floor((w - lo) / RES).astype(int)
        inside = (ij_[..., 0] >= 0) & (ij_[..., 0] < shape[0]) & (ij_[..., 1] >= 0) & (ij_[..., 1] < shape[1])
        hit = np.zeros(inside.shape, bool)
        hit[inside] = occ[ij_[..., 0][inside], ij_[..., 1][inside]]
        first = np.where(hit.any(1), hit.argmax(1), -1)
        r_hit = rr[first[first >= 0]] + rng0.normal(0, 0.02, (first >= 0).sum())
        a_hit = ang[first >= 0]
        scans[k] = np.stack([r_hit * np.sin(a_hit), r_hit * np.cos(a_hit)], 1)
    print("simulated scans: mean points", np.mean([len(scans[k]) for k in loc_frames]))
print("map", shape, "road cells", len(road_cells), "area m2 %.0f" % (len(road_cells) * RES * RES))


def likelihood(parts, pts):
    x, z, th = parts[:, 0:1], parts[:, 1:2], parts[:, 2:3]
    c, s = np.cos(th), np.sin(th)
    wx = x + c * pts[:, 0] + s * pts[:, 1]
    wz = z - s * pts[:, 0] + c * pts[:, 1]
    i = np.clip(((wx - lo[0]) / RES).astype(np.int32), 0, shape[0] - 1)
    j = np.clip(((wz - lo[1]) / RES).astype(np.int32), 0, shape[1] - 1)
    d = dist[i, j]
    return -(d ** 2).sum(1) / (2 * 0.5 ** 2) / 10.0


def run(n_part, seed):
    rng = np.random.default_rng(seed)
    cells = road_cells[rng.integers(0, len(road_cells), n_part)]
    parts = np.c_[lo + (cells + rng.random((n_part, 2))) * RES, rng.uniform(-np.pi, np.pi, n_part)]
    logw = np.zeros(n_part)
    errs, spreads = [], []
    prev = None
    for k in loc_frames:
        truth = pose2d(k)
        if prev is not None:
            a, b = pose2d(prev), truth
            # odometry in the previous camera frame
            c, s = np.cos(a[2]), np.sin(a[2])
            dxw, dzw = b[0] - a[0], b[1] - a[1]
            dx_l = c * dxw - s * dzw; dz_l = s * dxw + c * dzw
            dth = (b[2] - a[2] + np.pi) % (2 * np.pi) - np.pi
            L = np.hypot(dx_l, dz_l)
            # noisy odometry reading
            f = 1 + rng.normal(0, 0.05)
            dx_m, dz_m, dth_m = dx_l * f, dz_l * f, dth + rng.normal(0, 0.02)
            # propagate particles with their own noise
            m = len(parts)
            fx = 1 + rng.normal(0, 0.08, m)
            ddx = dx_m * fx + rng.normal(0, 0.3, m)
            ddz = dz_m * fx + rng.normal(0, 0.3, m)
            c, s = np.cos(parts[:, 2]), np.sin(parts[:, 2])
            parts[:, 0] += c * ddx + s * ddz
            parts[:, 1] += -s * ddx + c * ddz
            parts[:, 2] += dth_m + rng.normal(0, 0.03 + 0.002 * L, m)
        sc = scans[k]
        sc = sc[rng.choice(len(sc), min(120, len(sc)), replace=False)]
        logw = logw + likelihood(parts, sc)
        w = np.exp(logw - logw.max()); w /= w.sum()
        mean = (w[:, None] * parts[:, :2]).sum(0)
        errs.append(float(np.hypot(*(mean - truth[:2]))))
        spreads.append(float(np.sqrt((w * ((parts[:, :2] - mean) ** 2).sum(1)).sum())))
        if 1.0 / (w ** 2).sum() < n_part / 2:
            idx = np.searchsorted(np.cumsum(w), (rng.random() + np.arange(n_part)) / n_part)
            parts = parts[np.minimum(idx, n_part - 1)].copy()
            logw = np.zeros(n_part)
        prev = k
    errs = np.array(errs)
    ok = errs < 2.0
    conv = None
    for i in range(len(errs)):
        if ok[i:].mean() > 0.95:
            conv = i
            break
    wrong = spreads[-1] < 3.0 and errs[-1] > 5.0
    return dict(conv=conv, wrong=bool(wrong), final_err=float(errs[-1]), errs=errs.tolist())


N_RUNS = int(os.environ.get("N_RUNS", 20))
SIZES = [int(v) for v in os.environ.get("SIZES", "300,1000,3000,10000,30000").split(",")]
res = {}
for n_part in SIZES:
    t0 = time.time()
    rr = [run(n_part, sd) for sd in range(N_RUNS)]
    conv = [r["conv"] for r in rr]
    succ = [c for c in conv if c is not None]
    res[n_part] = dict(runs=rr, n_ok=len(succ), n_wrong=sum(r["wrong"] for r in rr),
                       conv_median=float(np.median(succ)) if succ else None,
                       sec_per_scan=(time.time() - t0) / N_RUNS / len(loc_frames))
    print(n_part, "ok %d/%d" % (len(succ), N_RUNS), "wrong", res[n_part]["n_wrong"], "median scans to lock",
          res[n_part]["conv_median"], "ms/scan %.1f" % (1000 * res[n_part]["sec_per_scan"]), flush=True)
json.dump(dict(res=res, scan_dt=2.0, n_scans=len(loc_frames)), open(out, "w"))
