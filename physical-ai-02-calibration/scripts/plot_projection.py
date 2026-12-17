"""Project one KITTI Velodyne scan onto the left colour camera, with and without an injected mounting error.
Scans were exported from the KITTI 05 rosbag (/kitti/velo) used in #1; calibration from the KITTI raw 2011_09_30 files."""
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from PIL import Image
font_manager.fontManager.addfont('/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf')
plt.rcParams['font.family'] = 'IPAGothic'
RAW = '/home/user/work/kitti_raw/2011_09_30/'
OUT = '/home/user/rsasaki-slides/physical-ai-02-calibration/img/'
scans = np.load(sys.argv[1])
F = int(sys.argv[2]) if len(sys.argv) > 2 else 300

def read(fn):
    d = {}
    for line in open(RAW + fn):
        k, v = line.split(':', 1)
        try: d[k] = np.array([float(x) for x in v.split()])
        except ValueError: pass
    return d
v2c = read('calib_velo_to_cam.txt'); c2c = read('calib_cam_to_cam.txt')
T = np.eye(4); T[:3, :3] = v2c['R'].reshape(3, 3); T[:3, 3] = v2c['T']
R0 = np.eye(4); R0[:3, :3] = c2c['R_rect_00'].reshape(3, 3)
P2 = c2c['P_rect_02'].reshape(3, 4)
img = np.asarray(Image.open(RAW + f'2011_09_30_drive_0018_sync/image_02/data/{F:010d}.png'))
H, W = img.shape[:2]

def rotz(deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    M = np.eye(4); M[:2, :2] = [[c, -s], [s, c]]; return M

def project(pts, M=np.eye(4)):
    X = np.c_[pts[:, :3], np.ones(len(pts))]
    X = X[(X[:, 0] > 2)]
    C = (R0 @ T @ M @ X.T)
    p = P2 @ C
    z = p[2]; u, v = p[0] / z, p[1] / z
    ok = (z > 2) & (u >= 0) & (u < W) & (v >= 0) & (v < H)
    return u[ok], v[ok], C[2][ok]

base = scans[f's{F}']; prev = scans[f's{F-1}']
dt = float(scans[f't{F}'] - scans[f't{F-1}'])
shift = np.eye(4); shift[0, 3] = 1.0
panels = [('正しい対応表', base, np.eye(4)),
          ('向きが 1 度ずれ', base, rotz(1.0)),
          ('位置が 1 m ずれ（前後）', base, shift),
          (f'時刻が {dt:.1f} 秒ずれ（1 つ前の測定）', prev, np.eye(4))]
U0, U1, V0, V1 = 640, 1240, 110, 312  # around the parked car; licence plate left out of the crop
fig, axes = plt.subplots(2, 2, figsize=(14, 5.4), dpi=200)
for ax, (title, pts, M) in zip(axes.flat, panels):
    u, v, z = project(pts, M)
    ax.imshow(img[V0:V1, U0:U1], extent=(U0, U1, V1, V0))
    ax.scatter(u, v, c=np.clip(z, 3, 30), cmap='turbo_r', s=3, lw=0, alpha=0.95)
    ax.set_xlim(U0, U1); ax.set_ylim(V1, V0); ax.axis('off')
    ax.set_title(title, fontsize=15, loc='left', color='#222222')
fig.tight_layout(h_pad=2.2); fig.savefig(OUT + 'projection_errors.png', bbox_inches='tight'); plt.close(fig)
print('frame', F, 'dt', dt)
