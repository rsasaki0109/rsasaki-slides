"""Top view of the KITTI rig (no car outline): where the laser, IMU and colour camera sit and which way each one's x axis points.
Sensor positions from KITTI raw 2011_09_30 calibration (velodyne at the origin); the car outline is only a guide."""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch
font_manager.fontManager.addfont('/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf')
plt.rcParams['font.family'] = 'IPAGothic'
RAW = '/home/user/work/kitti_raw/2011_09_30/'
def read(fn):
    d = {}
    for line in open(RAW + fn):
        k, v = line.split(':', 1)
        try: d[k] = np.array([float(x) for x in v.split()])
        except ValueError: pass
    return d
iv = read('calib_imu_to_velo.txt'); vc = read('calib_velo_to_cam.txt')
imu_in_velo = iv['T']                         # IMU origin expressed in the velodyne frame
R_vc = vc['R'].reshape(3, 3); T_vc = vc['T']
cam0_in_velo = -R_vc.T @ T_vc                 # camera 0 origin in the velodyne frame
cam2_in_velo = cam0_in_velo + R_vc.T @ np.array([0.06, 0, 0])  # colour camera ~6 cm right of cam0
cam_x_in_velo = R_vc.T @ np.array([1, 0, 0])  # camera x axis (points right in the image)
cam_z_in_velo = R_vc.T @ np.array([0, 0, 1])  # camera z axis (looks forward)
print('imu', imu_in_velo, 'cam0', cam0_in_velo)

fig, ax = plt.subplots(figsize=(9, 5.2), dpi=200)
L = 0.32
ax.annotate('', (0.9, 0.7), (0.3, 0.7), arrowprops=dict(arrowstyle='-|>', color='#999999', lw=2))
ax.text(0.95, 0.7, '車の進む向き', va='center', fontsize=14, color='#666666')
def sensor(p, c, name, axes, lp):
    for d, lab in axes:
        e = (p[0] + L * d[0], p[1] + L * d[1])
        ax.annotate('', e, (p[0], p[1]), arrowprops=dict(arrowstyle='-|>', color=c, lw=2.4), zorder=2)
        ax.text(e[0] + 0.04 * np.sign(d[0]), e[1] + (0.07 if d[1] >= 0 else -0.09), lab, fontsize=13, color=c, ha='center', va='center')
    ax.plot(p[0], p[1], 'o', ms=15, color=c, mec='white', mew=2.5, zorder=3)
    ax.text(lp[0], lp[1], name, fontsize=15, color='#222222', ha='center', va='center')
sensor(np.zeros(3), '#257de0', 'LiDAR', [([1, 0], 'x')], (0.0, -0.2))
sensor(imu_in_velo, '#f47230', 'IMU', [([1, 0], 'x')], (imu_in_velo[0], imu_in_velo[1] + 0.2))
sensor(cam2_in_velo, '#00a383', 'カメラ', [(cam_z_in_velo[:2], '前 = z'), (cam_x_in_velo[:2], 'x = 画像の右')], (cam2_in_velo[0] + 0.25, cam2_in_velo[1] + 0.2))
ax.text(-0.25, -0.72, f'IMU は LiDAR より {abs(imu_in_velo[0]):.2f} m 後ろ・{imu_in_velo[1]:.2f} m 左・{abs(imu_in_velo[2]):.2f} m 下\nカメラの「x」は、LiDAR の「x」と 90 度違う向き',
        fontsize=14, color='#444444', ha='center', va='center', linespacing=1.6)
ax.set_xlim(-1.3, 1.5); ax.set_ylim(-0.95, 0.85); ax.set_aspect('equal'); ax.axis('off')
fig.tight_layout(); fig.savefig('/home/user/rsasaki-slides/physical-ai-02-calibration/img/kitti_rig.png', bbox_inches='tight'); plt.close(fig)
