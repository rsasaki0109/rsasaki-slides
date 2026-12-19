"""Extra figures for deck #1, all from the same KITTI 05 data and runs as the slides.

  kitti05_frame.png   camera image + the LiDAR scan of the same moment, seen from above (frame 180)
  scan_align.png      two scans 0.5 s apart, before / after moving one by the lidar_slam odometry
  scan_time.png       one scan (frame 190, 0.8 m driven per sweep) coloured by when each point was measured
  loop_map.png        loop closures of the NDT re-run (3.00 m): 7 right, 1 wrong (checked against GPS/INS)

usage: python plot_figures.py <scans.npz>
  scans.npz: the first 401 /kitti/velo messages of kitti05_bag (keys s0.. = Nx4 x,y,z,i; t0.. = stamps)
Runs: odometry = /home/user/work/dist/first_05_v1.0 (lidar_slam, point times from azimuth),
      loops   = /home/user/work/loc/run_bec_t0.3 (re-run with one wrong loop) and run_map_c (5 right loops).
"""
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap
from PIL import Image, ImageFilter
from scipy.spatial.transform import Rotation as Rot

font_manager.fontManager.addfont('/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf')
plt.rcParams['font.family'] = 'IPAGothic'
OUT = '/home/user/rsasaki-slides/physical-ai-01-localization/img/'
RAW = '/home/user/work/kitti_raw/2011_09_30/'
INK, MUTED, GRID = '#222222', '#666666', '#e6e6e6'
BLUE, ORANGE, GREEN, PURPLE, GREY = '#257de0', '#f47230', '#00a383', '#8e5bd6', '#9a9a9a'
scans = np.load(sys.argv[1])
F = 180  # 8.3 m/s, quiet street, no plates readable

def tum(path):
    a = np.loadtxt(path)
    T = np.tile(np.eye(4), (len(a), 1, 1))
    T[:, :3, :3] = Rot.from_quat(a[:, 4:8]).as_matrix(); T[:, :3, 3] = a[:, 1:4]
    return a[:, 0], T

def obstacle(s):
    """points 0.3-2.5 m above the road (velodyne 1.73 m high), as in the map of deck #4"""
    h = s[:, 2] + 1.73
    return s[(h > 0.3) & (h < 2.5) & (np.hypot(s[:, 0], s[:, 1]) > 2.5)]

def topdown(ax, r):
    ax.set_aspect('equal'); ax.set_xlim(-r, r); ax.set_ylim(-r, r)
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values(): sp.set_visible(False)

def scalebar(ax, x, y, L=10):
    ax.plot([x, x + L], [y, y], color=INK, lw=2)
    ax.text(x + L / 2, y + 0.8, f'{L} m', ha='center', va='bottom', fontsize=12, color=INK)

def car(ax, c=INK, dy=0.0, alpha=1.0):
    # 1.8 m x 4.5 m box around the laser (roughly centred), forward = up
    ax.add_patch(plt.Rectangle((-0.9, -2.7 + dy), 1.8, 4.5, fc='white', ec=c, lw=1.6, alpha=alpha, zorder=4))

# odometry of lidar_slam (base = IMU frame); scan i <-> pose with stamp t_i + 0.05 s
to, To = tum('/home/user/work/dist/first_05_v1.0/odometry_tum.txt')
E = np.eye(4)  # lidar -> base, from the run's params (first_v1.0.yaml)
E[:3, :3] = Rot.from_quat([-0.007412088, 0.001015086, 0.000385188, 0.999971941]).as_matrix()
E[:3, 3] = [0.810543972, -0.307054372, 0.802723995]
def lidar_pose(i):
    t = float(scans[f't{i}'])
    j = int(np.argmin(np.abs(to - t - 0.05)))
    assert abs(to[j] - t - 0.05) < 0.005
    return To[j] @ E

# 1. camera + scan of the same moment ------------------------------------------------
img = Image.open(RAW + f'2011_09_30_drive_0018_sync/image_02/data/{F:010d}.png').convert('RGB')
# blur the licence plate of the car ahead
box = (650, 179, 686, 197)
img.paste(img.crop(box).filter(ImageFilter.GaussianBlur(5)), box)
s = scans[f's{F}']
fig = plt.figure(figsize=(7, 6.0), dpi=200)
ax0 = fig.add_axes([0, 0.61, 1, 0.34]); ax0.imshow(img); ax0.axis('off')
ax0.set_title('カメラ（左前）', loc='left', fontsize=15, color=INK)
ax1 = fig.add_axes([0.0, 0.0, 1.0, 0.54])
gnd = s[(s[:, 2] + 1.73) <= 0.3]
obs = obstacle(s)
ax1.scatter(-gnd[:, 1], gnd[:, 0], s=0.4, c='#c8c8c8', lw=0)
ax1.scatter(-obs[:, 1], obs[:, 0], s=0.8, c=BLUE, lw=0)
car(ax1)
ax1.annotate('', (0, 6.5), (0, 3.0), arrowprops=dict(arrowstyle='-|>', color=INK, lw=1.8))
topdown(ax1, 26); ax1.set_ylim(-9, 15); scalebar(ax1, 14, -8.5)
ax1.set_title(f'同じ瞬間の LiDAR 1 回転（{len(s):,} 点）を上から', loc='left', fontsize=15, color=INK)
ax1.text(-26, -8.5, '青：高さ 0.3〜2.5 m（壁・車・木）　灰：地面', fontsize=12, color=MUTED, va='bottom', bbox=dict(fc='white', ec='none', alpha=0.9, pad=2))
fig.savefig(OUT + 'kitti05_frame.png', bbox_inches='tight'); plt.close(fig)

# 2. two scans 0.5 s apart, before / after alignment ---------------------------------------
A, B = F, F + 5
Pa, Pb = lidar_pose(A), lidar_pose(B)
rel = np.linalg.inv(Pa) @ Pb  # scan B in the frame of scan A, from the odometry
sa, sb = obstacle(scans[f's{A}'])[:, :3], obstacle(scans[f's{B}'])[:, :3]
sb_moved = (rel[:3, :3] @ sb.T).T + rel[:3, 3]
shift = np.linalg.norm(rel[:2, 3]); yaw = np.degrees(Rot.from_matrix(rel[:3, :3]).as_euler('zyx')[0])
print(f'scans {A}->{B}: moved {shift:.2f} m, turned {yaw:.2f} deg')
fig, axes = plt.subplots(1, 2, figsize=(9.6, 5.2), dpi=200)
for ax, (title, q) in zip(axes, [('重ねただけ', sb), (f'{shift:.1f} m 前へずらすと一致', sb_moved)]):
    ax.scatter(-sa[:, 1], sa[:, 0], s=0.7, c=BLUE, lw=0)
    ax.scatter(-q[:, 1], q[:, 0], s=0.7, c=ORANGE, lw=0)
    topdown(ax, 22); ax.set_title(title, fontsize=16, color=INK)
axes[0].scatter([], [], s=60, c=BLUE, label='前の点群'); axes[0].scatter([], [], s=60, c=ORANGE, label='0.5 秒後の点群')
fig.legend(loc='lower center', ncol=2, fontsize=14, frameon=False, handletextpad=0.2, bbox_to_anchor=(0.5, -0.06))
scalebar(axes[1], 10, -21)
fig.tight_layout(w_pad=1.5); fig.savefig(OUT + 'scan_align.png', bbox_inches='tight'); plt.close(fig)

# 3. one sweep coloured by measurement time ------------------------------------------------
# KITTI raw: the Velodyne spins clockwise seen from above; a sweep starts and ends facing backwards
# and passes the front at the camera trigger (timestamps_start / timestamps / timestamps_end).
FT = 190  # 0.80 m driven during this sweep (the drive's average speed, 28 km/h)
s = scans[f's{FT}']
dt = float(scans[f't{FT + 1}'] - scans[f't{FT}'])
o = obstacle(s)
az = np.degrees(np.arctan2(o[:, 1], o[:, 0]))
frac = (180.0 - az) / 360.0
v = np.linalg.norm((np.linalg.inv(lidar_pose(FT)) @ lidar_pose(FT + 1))[:3, 3])
print(f'frame {FT}: sweep {dt:.3f} s, moved {v:.2f} m during it')
cmap = LinearSegmentedColormap.from_list('t', [ORANGE, '#c9b9c9', BLUE])
fig, ax = plt.subplots(figsize=(7.6, 5.4), dpi=200)
sc = ax.scatter(-o[:, 1], o[:, 0], s=1.0, c=frac * dt, cmap=cmap, vmin=0, vmax=dt, lw=0)
car(ax, c=ORANGE, dy=-v / 2, alpha=0.9); car(ax, c=BLUE, dy=v / 2, alpha=0.9)
ax.annotate('', (0, 3.2), (0, -3.6), arrowprops=dict(arrowstyle='-|>', color=INK, lw=1.8))
ax.annotate(f'1 回転の間に\n{v:.1f} m 進む', (1.0, 0.0), xytext=(9, 1.0), fontsize=14, color=INK, va='center',
            bbox=dict(fc='white', ec='none', alpha=0.85, pad=2), arrowprops=dict(arrowstyle='-', color=INK, lw=1))
ax.annotate('ここから測り始め', (-0.4, -15), xytext=(-24, -13), fontsize=13, color=ORANGE, va='center',
            arrowprops=dict(arrowstyle='->', color=ORANGE, lw=1.2))
ax.annotate('ここで 1 回転', (0.4, -15), xytext=(8, -13), fontsize=13, color=BLUE, va='center',
            arrowprops=dict(arrowstyle='->', color=BLUE, lw=1.2))
ax.plot([0, 0], [-19, -4], color=MUTED, lw=1, ls=(0, (3, 3)))
topdown(ax, 26); ax.set_ylim(-19, 17); scalebar(ax, 14, -18.5)
cb = fig.colorbar(sc, ax=ax, fraction=0.035, pad=0.01, ticks=[0, 0.05, dt])
cb.ax.set_yticklabels(['0 秒', '0.05', f'{dt:.2f}']); cb.ax.tick_params(labelsize=12, colors=MUTED); cb.outline.set_visible(False)
cb.set_label('その点を測った時刻', fontsize=13, color=MUTED)
fig.tight_layout(); fig.savefig(OUT + 'scan_time.png', bbox_inches='tight'); plt.close(fig)

# 4. loop closures of the re-run on the ground-truth route -----------------------------------
tg, G = tum('/home/user/work/loc/gt_tum.txt')
calib = {l.split(':')[0]: l.split(':')[1] for l in open(RAW + 'calib_imu_to_velo.txt') if ':' in l}
Tv = np.eye(4); Tv[:3, :3] = np.array(calib['R'].split(), float).reshape(3, 3); Tv[:3, 3] = np.array(calib['T'].split(), float)

def loops(run):
    raw = np.loadtxt(run + '/trajectory_raw.tum')
    Ed = np.loadtxt(run + '/loop_edges.csv', delimiter=',', skiprows=1, ndmin=2)
    out = []
    for e in Ed:
        a, b = int(e[0]), int(e[1])
        ia = int(np.argmin(np.abs(tg - raw[a, 0]))); ib = int(np.argmin(np.abs(tg - raw[b, 0])))
        Va, Vb = G[ia] @ Tv, G[ib] @ Tv  # laser poses from GPS/INS
        M = np.eye(4); M[:3, :3] = Rot.from_quat(e[6:10]).as_matrix(); M[:3, 3] = e[3:6]
        err = np.linalg.norm((np.linalg.inv(np.linalg.inv(Va) @ Vb) @ M)[:3, 3])  # measured vs true relative pose
        out.append((G[ia, :3, 3], G[ib, :3, 3], err, np.linalg.norm(Va[:3, 3] - Vb[:3, 3]), e[2]))
    return out

L = loops('/home/user/work/loc/run_bec_t0.3')
for pa, pb, err, dist, fit in L: print(f'loop err {err:.2f} m, places {dist:.1f} m apart, fitness {fit:.3f}')
P = G[:, :3, 3]
fig, ax = plt.subplots(figsize=(4.4, 4.4), dpi=250)
ax.plot(P[:, 0], P[:, 1], color=GREY, lw=2.2, solid_capstyle='round', zorder=1)
good = [l for l in L if l[2] < 2.0]; bad = [l for l in L if l[2] >= 2.0]
for pa, pb, *_ in good:
    ax.plot(pa[0], pa[1], 'o', ms=9, color=GREEN, mec='white', mew=1.2, zorder=3)
for pa, pb, err, dist, fit in bad:
    ax.plot(pa[0], pa[1], 'X', ms=13, color=ORANGE, mec='white', mew=1.2, zorder=4)
    ax.annotate(f'取り違え\n実は {dist:.0f} m 離れた所', (pa[0] + 6, pa[1]), xytext=(pa[0] + 55, pa[1] + 85),
                fontsize=15, color=INK, arrowprops=dict(arrowstyle='->', color=INK, lw=1.2))
ax.plot([], [], 'o', ms=9, color=GREEN, label=f'正しい（{len(good)} か所）')
ax.plot([], [], 'X', ms=11, color=ORANGE, label=f'取り違え（{len(bad)} か所）')
ax.plot(P[0, 0], P[0, 1], 's', ms=8, color=INK); ax.annotate('スタート', (P[0, 0], P[0, 1]), xytext=(6, -18), textcoords='offset points', fontsize=14, color=MUTED)
ax.set_aspect('equal'); ax.set_xticks([]); ax.set_yticks([])
for sp in ax.spines.values(): sp.set_visible(False)
x0, y0 = P[:, 0].min(), P[:, 1].min()
ax.plot([x0, x0 + 100], [y0 - 25, y0 - 25], color=INK, lw=2); ax.text(x0 + 50, y0 - 18, '100 m', ha='center', fontsize=12, color=INK)
ax.legend(loc='upper center', fontsize=14, frameon=False, ncol=2, columnspacing=0.6,
          bbox_to_anchor=(0.5, 0.0), handletextpad=0.1)
fig.tight_layout(); fig.savefig(OUT + 'loop_map.png', bbox_inches='tight'); plt.close(fig)
print('ok')
