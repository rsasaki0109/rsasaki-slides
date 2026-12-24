"""Top-down trajectories on KITTI 05, SE(3)-aligned to the OXTS ground truth."""
import copy, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from evo.core import sync
from evo.tools import file_interface
from evo.core.trajectory import PoseTrajectory3D

font_manager.fontManager.addfont('/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf')
plt.rcParams['font.family'] = 'IPAGothic'
L = '/home/user/work/loc/'
OUT = '/home/user/rsasaki-slides/physical-ai-01-localization/img/'
gt_all = file_interface.read_tum_trajectory_file(L + 'gt_tum.txt')
calib = {l.split(':')[0]: l.split(':')[1] for l in open('/home/user/work/kitti_raw/2011_09_30/calib_imu_to_velo.txt') if ':' in l}
T = np.eye(4); T[:3, :3] = np.array(calib['R'].split(), float).reshape(3, 3); T[:3, 3] = np.array(calib['T'].split(), float)

GTS, STAMPS = {}, {}
PATHS = []
def aligned(path, velo=False):
    tr = file_interface.read_tum_trajectory_file(path)
    if velo:
        tr = PoseTrajectory3D(poses_se3=[p @ T for p in tr.poses_se3], timestamps=tr.timestamps)
    gt, est = sync.associate_trajectories(gt_all, tr, max_diff=0.02)
    est.align(gt, correct_scale=False)
    GTS[path], STAMPS[path] = gt.positions_xyz, est.timestamps
    PATHS.append(path)
    return est.positions_xyz

import glob
kiss = glob.glob(L + 'results/*/bag_poses_tum.txt')[0]
runs = [
    ('KISS-ICP（LiDAR のみ）', aligned(kiss, True), '#257de0'),
    ('RKO-LIO 本家（LiDAR+IMU）', aligned(L + 'run_rko/None_0/None_0_tum.txt'), '#f47230'),
    ('lidar_slam（LiDAR+IMU）', aligned('/home/user/work/dist/first_05_v1.0/odometry_tum.txt'), '#00b894'),
    ('lidar_slam 来た道に気づく（ループ閉じ込み）', aligned('/home/user/work/dist/map05_first/trajectory_optimized.tum'), '#6a4ce2'),
]
G = gt_all.positions_xyz

def frame(ax):
    ax.set_aspect('equal'); ax.grid(color='#e6e6e6', lw=0.8)
    for s in ax.spines.values(): s.set_color('#bbbbbb')
    ax.tick_params(colors='#666666', labelsize=11)
    ax.set_xlabel('m', color='#666666'); 

# 1) full view: everyone overlaps the truth
fig, ax = plt.subplots(figsize=(8, 6), dpi=200)
ax.plot(G[:, 0], G[:, 1], color='#222222', lw=4, alpha=0.25, label='正解（GPS/INS）', solid_capstyle='round')
for name, P, c in runs:
    ax.plot(P[:, 0], P[:, 1], color=c, lw=1.6, label=name)
frame(ax); ax.legend(loc='lower left', fontsize=11, frameon=False)
fig.tight_layout(); fig.savefig(OUT + 'kitti05_traj.png', bbox_inches='tight'); plt.close(fig)

# 2) zoom on the worst spot of KISS-ICP
fig, ax = plt.subplots(figsize=(6, 6), dpi=200)
Gs = GTS[kiss]
d = np.linalg.norm(runs[0][1][:, :2] - Gs[:, :2], axis=1)
# lidar_slam stamps its poses 0.05 s later than the other two: compare every run at the same instants
ts = STAMPS[kiss]
runs = [(name, np.column_stack([np.interp(ts, STAMPS[q], P[:, k]) for k in range(3)]), c)
        for (name, P, c), q in zip(runs, PATHS)]
i = len(Gs) - 1; cx, cy = Gs[i, 0] - 8, Gs[i, 1]; r = 12
for name, P, c in runs: print(name, np.linalg.norm(P[-1, :2] - Gs[-1, :2]))
ax.plot(Gs[:, 0], Gs[:, 1], color='#222222', lw=6, alpha=0.25, label='正解')
ax.plot(Gs[-1, 0], Gs[-1, 1], 'o', ms=12, color='#222222', mec='white', mew=2)
for name, P, c in runs:
    ax.plot(P[:, 0], P[:, 1], color=c, lw=2, label=name.split('（')[0])
    ax.plot(P[-1, 0], P[-1, 1], 'o', ms=10, color=c, mec='white', mew=2)
ax.set_xlim(cx - r, cx + r); ax.set_ylim(cy - r, cy + r); frame(ax)
ax.legend(loc='upper left', fontsize=11, frameon=False)
fig.tight_layout(); fig.savefig(OUT + 'kitti05_traj_zoom.png', bbox_inches='tight'); plt.close(fig)
print('zoom at', i, d[i])

# 3) IMU only flies away
imu = file_interface.read_tum_trajectory_file(L + 'imu_only_tum.txt').positions_xyz
fig, ax = plt.subplots(figsize=(8, 6), dpi=200)
ax.plot(imu[:, 0], imu[:, 1], color='#ec4647', lw=2)
ax.plot(G[:, 0], G[:, 1], color='#222222', lw=2.5)
ax.annotate('IMU だけで積分', imu[-1, :2], xytext=(10, 15), textcoords='offset points', ha='left', fontsize=14, color='#333333')
ax.annotate('正解（2.2 km）', G[len(G)//3, :2], xytext=(-15, 25), textcoords='offset points', ha='right', fontsize=14, color='#333333')
frame(ax)
fig.tight_layout(); fig.savefig(OUT + 'kitti05_imu_only.png', bbox_inches='tight'); plt.close(fig)
