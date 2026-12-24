"""KITTI 05 with a heading error injected, against the run with the correct mounting (same start pose).

usage: python plot_trajectories.py <folder with run_*>"""
import os
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager

font_manager.fontManager.addfont('/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf')
plt.rcParams['font.family'] = 'IPAGothic'
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'configs'))
from evaluate_end_shift import load, shift
os.chdir(sys.argv[1])
OUT = '/home/user/rsasaki-slides/physical-ai-02-calibration/img/'

base = load('base')
fig, ax = plt.subplots(figsize=(11, 6), dpi=200)
G = base[1]
ax.plot(G[:, 0], G[:, 1], color='#222222', lw=4, alpha=0.25, solid_capstyle='round')
ax.plot(G[-1, 0], G[-1, 1], 'o', ms=11, color='#222222', mec='white', mew=2)
ax.plot([], [], color='#222222', lw=4, alpha=0.25, label='正しい取り付け')
for label, name, c in [('左に 1° ずれ', 'yaw1', '#257de0'), ('左に 5° ずれ', 'yaw5', '#f47230'), ('右に 5° ずれ', 'yaw-5', '#00a383')]:
    P = load(name)[1]
    err = np.linalg.norm(shift(name, base)[1][-1])
    print(label, round(err, 1))
    ax.plot(P[:, 0], P[:, 1], color=c, lw=1.6, label=f'{label}（終点が {err:.0f} m 動く）')
    ax.plot(P[-1, 0], P[-1, 1], 'o', ms=9, color=c, mec='white', mew=2)
ax.plot(G[0, 0], G[0, 1], 's', ms=10, color='#222222', mec='white', mew=2)
ax.annotate('スタート', G[0, :2], xytext=(8, -18), textcoords='offset points',
            fontsize=12, color='#333333', ha='left', va='top')
ax.set_aspect('equal'); ax.grid(color='#e6e6e6', lw=0.8)
for s in ax.spines.values(): s.set_color('#bbbbbb')
ax.tick_params(colors='#666666', labelsize=11); ax.set_xlabel('m', color='#666666')
ax.legend(loc='center left', bbox_to_anchor=(1.03, 0.5), fontsize=15, frameon=False, labelspacing=1.0)
fig.tight_layout(); fig.savefig(OUT + 'kitti05_yaw_error.png', bbox_inches='tight'); plt.close(fig)
