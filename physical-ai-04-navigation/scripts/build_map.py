"""2D obstacle map of KITTI 05 (raw 2011_09_30 drive 0018) from every 10th LiDAR scan.

Points 0.3-2.0 m above the ground (Velodyne mounted 1.73 m high), within 30 m,
moved to the world with the official odometry poses (camera 0 frame: x right,
z forward). Grid 0.2 m on the ground plane (x, z).

usage: build_map.py <raw_dir with velodyne_points/ and calib_*.txt> <poses_05.txt> <out.npz>
"""
import glob
import os
import sys

import numpy as np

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
frames, pts_world, origins = [], [], []
for f in sorted(glob.glob(os.path.join(raw, "velodyne_points", "*.bin"))):
    k = int(os.path.basename(f)[:-4])
    v = np.fromfile(f, dtype=np.float32).reshape(-1, 4)[:, :3].astype(np.float64)
    h = v[:, 2] + VELO_H
    r = np.linalg.norm(v[:, :2], axis=1)
    keep = (h > 0.3) & (h < 2.0) & (r < 30) & (r > 2.5)
    T = np.eye(4); T[:3, :] = P[k]
    W = T @ T_cam_velo
    p = (W[:3, :3] @ v[keep].T).T + W[:3, 3]
    pts_world.append(p[:, [0, 2]])
    frames.append(np.full(len(p), k))
    origins.append(W[[0, 2], 3])
pts = np.concatenate(pts_world)
fr = np.concatenate(frames)
route = P[:, [0, 2], 3]  # camera centres, every frame
lo = np.minimum(pts.min(0), route.min(0)) - 5
ij = np.floor((pts - lo) / RES).astype(int)
shape = ij.max(0) + 1
np.savez_compressed(out, ij=ij, frame=fr, lo=lo, res=RES, shape=shape, route=route,
                    scan_origin=np.array(origins), scan_frame=np.arange(0, len(P), 10)[:len(origins)])
print("points", len(pts), "grid", shape, "extent m", shape * RES)
