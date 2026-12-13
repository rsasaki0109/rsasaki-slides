"""KITTI 05 with a mounting error injected, aligned at the start only (as a robot that knows where it starts)."""
import copy
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from evo.core import sync
from evo.tools import file_interface

font_manager.fontManager.addfont('/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf')
plt.rcParams['font.family'] = 'IPAGothic'
C = '/home/user/work/calib/'
OUT = '/home/user/rsasaki-slides/physical-ai-02-calibration/img/'
gt_all = file_interface.read_tum_trajectory_file('/home/user/work/loc/gt_tum.txt')

def start_aligned(name):
    tr = file_interface.read_tum_trajectory_file(C + f'run_{name}/odometry_tum.txt')
    gt, est = sync.associate_trajectories(gt_all, tr, max_diff=0.02)
    est.align_origin(gt)
    return gt.positions_xyz, est.positions_xyz

runs = [('正しい取り付け', 'base', '#00b894'), ('向きが 1° ずれ', 'yaw1', '#257de0'),
        ('向きが 5° ずれ', 'yaw5', '#f47230')]
fig, ax = plt.subplots(figsize=(8, 6), dpi=200)
G = None
for label, name, c in runs:
    g, P = start_aligned(name)
    if G is None:
        G = g
        ax.plot(G[:, 0], G[:, 1], color='#222222', lw=4, alpha=0.25, solid_capstyle='round')
        ax.plot(G[-1, 0], G[-1, 1], 'o', ms=11, color='#222222', mec='white', mew=2)
    ax.plot(P[:, 0], P[:, 1], color=c, lw=1.6)
    ax.plot(P[-1, 0], P[-1, 1], 'o', ms=9, color=c, mec='white', mew=2)
    err = np.linalg.norm(P[-1] - g[-1])  # 3D, as in the table
    print(label, 'end error', round(err, 1))
    ax.plot([], [], color=c, lw=2.5, label=f'{label}（終点 {err:.0f} m ずれ）')
ax.plot([], [], color='#222222', lw=4, alpha=0.25, label='正解（GPS/INS）')
ax.plot(G[0, 0], G[0, 1], 's', ms=10, color='#222222', mec='white', mew=2)
ax.annotate('スタート', G[0, :2], xytext=(8, -18), textcoords='offset points',
            fontsize=12, color='#333333', ha='left', va='top')
ax.set_aspect('equal'); ax.grid(color='#e6e6e6', lw=0.8)
for s in ax.spines.values(): s.set_color('#bbbbbb')
ax.tick_params(colors='#666666', labelsize=11); ax.set_xlabel('m', color='#666666')
ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.1), ncol=2, fontsize=11, frameon=False)
fig.tight_layout(); fig.savefig(OUT + 'kitti05_yaw_error.png', bbox_inches='tight'); plt.close(fig)
