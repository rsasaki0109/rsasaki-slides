"""Ground truth (OXTS GPS/INS) and IMU-only dead reckoning for KITTI raw 0018 (= odometry 05).

Writes, in the IMU frame, TUM files (t x y z qx qy qz qw; t in Unix seconds):
  gt_tum.txt        OXTS GNSS/INS solution, 100 Hz
  imu_only_tum.txt  strapdown integration of the OXTS accelerations and angular rates,
                    started from the true pose and velocity, nothing else
"""
import os
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

DRIVE = os.environ.get('KITTI_DRIVE', '0018')  # 0018 = odometry 05, 0027 = odometry 07
OX = Path(os.environ.get('KITTI_RAW', 'kitti_raw')) / f'2011_09_30/2011_09_30_drive_{DRIVE}_extract/oxts'
OUT = Path(__file__).resolve().parent


def stamps():
    out = []
    for line in (OX / 'timestamps.txt').read_text().split('\n'):
        if not line.strip():
            continue
        day, clock = line.split(' ')
        whole, frac = clock.split('.')
        m = datetime.strptime(f'{day} {whole}', '%Y-%m-%d %H:%M:%S').replace(tzinfo=timezone.utc)
        out.append(m.timestamp() + float('0.' + frac))
    return np.array(out)


t = stamps()
d = np.array([np.loadtxt(OX / 'data' / f'{i:010d}.txt') for i in range(len(t))])
lat, lon, alt, roll, pitch, yaw = d[:, 0], d[:, 1], d[:, 2], d[:, 3], d[:, 4], d[:, 5]
vn, ve, vu = d[:, 6], d[:, 7], d[:, 10]
acc = d[:, 11:14]   # ax ay az, vehicle frame, gravity included
gyr = d[:, 17:20]   # wx wy wz

# Mercator projection as in the KITTI devkit
er = 6378137.0
scale = np.cos(lat[0] * np.pi / 180)
px = scale * lon * np.pi * er / 180
py = scale * er * np.log(np.tan((90 + lat) * np.pi / 360))
P = np.stack([px, py, alt], 1)
R = Rotation.from_euler('xyz', np.stack([roll, pitch, yaw], 1)).as_matrix()  # Rz Ry Rx
R0, P0 = R[0], P[0]
Rg = np.einsum('ji,njk->nik', R0, R)              # R0^T R
Pg = (P - P0) @ R0                                 # R0^T (P - P0)


def write(name, ts, Ps, Rs):
    q = Rotation.from_matrix(Rs).as_quat()        # x y z w
    np.savetxt(OUT / name, np.column_stack([ts, Ps, q]), fmt='%.9f')


write('gt_tum.txt', t, Pg, Rg)

# IMU-only strapdown in the local level frame (ENU, origin at the first pose), then into the GT frame
g = np.array([0.0, 0.0, -9.80665])
Rk, pk = R[0].copy(), np.zeros(3)
vk = np.array([ve[0], vn[0], vu[0]])
Ps, Rs = [pk.copy()], [Rk.copy()]
for k in range(len(t) - 1):
    dt = t[k + 1] - t[k]
    a_w = Rk @ acc[k] + g
    pk = pk + vk * dt + 0.5 * a_w * dt * dt
    vk = vk + a_w * dt
    Rk = Rk @ Rotation.from_rotvec(gyr[k] * dt).as_matrix()
    Ps.append(pk.copy())
    Rs.append(Rk.copy())
Ps, Rs = np.array(Ps), np.array(Rs)
write('imu_only_tum.txt', t, Ps @ R0, np.einsum('ji,njk->nik', R0, Rs))

L = np.sum(np.linalg.norm(np.diff(Pg, axis=0), axis=1))
print(f'{len(t)} samples, {t[-1]-t[0]:.1f} s, path {L:.0f} m')
for s in (10, 30, 60, 120):
    k = int(np.argmin(np.abs(t - t[0] - s)))
    print(f'IMU only after {s:3d} s: position error {np.linalg.norm(Ps[k] @ R0 - Pg[k]):.1f} m')
