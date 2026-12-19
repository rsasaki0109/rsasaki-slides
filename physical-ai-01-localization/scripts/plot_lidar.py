"""LiDAR explainer figure: how a range is measured, and one real KITTI scan seen in 3D.

usage: plot_lidar.py scans.npz   (scans exported from the KITTI 05 rosbag, key s180 = Nx4 x,y,z,intensity)
"""
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
font_manager.fontManager.addfont('/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf')
plt.rcParams['font.family'] = 'IPAGothic'
OUT = '/home/user/rsasaki-slides/physical-ai-01-localization/img/'
INK, MUTED, BLUE, ORANGE = '#222222', '#666666', '#257de0', '#f47230'

# 1. Principle: a pulse goes out, bounces back, distance = c * t / 2
fig, ax = plt.subplots(figsize=(7, 3.2), dpi=200)
ax.add_patch(plt.Rectangle((0, 0.35), 0.6, 0.6, fc='#dddddd', ec='#999999'))
ax.text(0.3, 0.12, 'LiDAR', ha='center', fontsize=14, color=INK)
ax.add_patch(plt.Rectangle((5.6, -0.2), 0.35, 1.7, fc='#bbbbbb', ec='#999999'))
ax.text(5.78, -0.45, '物', ha='center', fontsize=14, color=INK)
ax.annotate('', (5.55, 0.85), (0.65, 0.85), arrowprops=dict(arrowstyle='-|>', color=ORANGE, lw=2.5))
ax.annotate('', (0.65, 0.45), (5.55, 0.45), arrowprops=dict(arrowstyle='-|>', color=BLUE, lw=2.5))
ax.text(3.1, 1.0, '光を出す', ha='center', fontsize=14, color=ORANGE)
ax.text(3.1, 0.12, '跳ね返ってくる', ha='center', fontsize=14, color=BLUE)
ax.text(3.1, -0.75, '距離 ＝ 光の速さ × 往復の時間 ÷ 2', ha='center', fontsize=15, color=INK)
ax.text(3.1, -1.2, '（10 m 先なら、往復 0.000 000 067 秒）', ha='center', fontsize=12, color=MUTED)
ax.set_xlim(-0.2, 6.3); ax.set_ylim(-1.4, 1.5); ax.axis('off')
fig.tight_layout(); fig.savefig(OUT + 'lidar_principle.png', bbox_inches='tight'); plt.close(fig)

# 2. One real scan, 3D view, coloured by height
d = np.load(sys.argv[1]); s = d['s180']
r = np.linalg.norm(s[:, :2], axis=1)
k = (r < 35) & (s[:, 2] > -2.5) & (s[:, 2] < 3)
p = s[k][::2]
fig = plt.figure(figsize=(7, 5), dpi=200)
ax = fig.add_subplot(111, projection='3d')
ax.scatter(p[:, 0], p[:, 1], p[:, 2], c=np.clip(p[:, 2], -2, 1.5), cmap='viridis', s=0.4, lw=0)
ax.scatter([0], [0], [0], c=ORANGE, s=60, depthshade=False)
ax.view_init(elev=32, azim=-125)
ax.set_xlim(-30, 30); ax.set_ylim(-30, 30); ax.set_zlim(-8, 8)
ax.set_box_aspect((1, 1, 0.27), zoom=1.5); ax.set_axis_off()
ax.set_title(f'KITTI の LiDAR、1 回転分（{len(s):,} 点）', fontsize=15, color=INK, pad=0)
fig.savefig(OUT + 'lidar_scan3d.png'); plt.close(fig)
# trim the empty margin a 3D axis leaves around the cloud
from PIL import Image, ImageOps
im = Image.open(OUT + 'lidar_scan3d.png').convert('RGB')
box = ImageOps.invert(im).getbbox()
im.crop((max(box[0] - 20, 0), max(box[1] - 20, 0), box[2] + 20, box[3] + 20)).save(OUT + 'lidar_scan3d.png')
print(len(s))
