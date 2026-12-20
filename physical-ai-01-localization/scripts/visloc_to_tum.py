"""Turn visloc-rs poses (KITTI 3x4 rows, rectified left camera, one per frame) into a TUM
trajectory of the IMU, stamped with the raw KITTI image times, so score.py can grade it
exactly like the LiDAR runs (same OXTS ground truth, same alignment, same metrics).

usage: visloc_to_tum.py vo_poses.txt image_00/timestamps.txt calib_dir out_tum.txt
  calib_dir: KITTI raw 2011_09_30 (calib_cam_to_cam.txt, calib_velo_to_cam.txt, calib_imu_to_velo.txt)
"""
import sys
import datetime as dt
import numpy as np
from scipy.spatial.transform import Rotation

poses_path, stamps_path, calib, out = sys.argv[1:5]

def read_calib(name):
    return {k.strip(): v for k, v in (l.split(':', 1) for l in open(f'{calib}/{name}') if ':' in l)}

def rt(c):
    T = np.eye(4)
    T[:3, :3] = np.array(c['R'].split(), float).reshape(3, 3)
    T[:3, 3] = np.array(c['T'].split(), float)
    return T

R0 = np.eye(4); R0[:3, :3] = np.array(read_calib('calib_cam_to_cam.txt')['R_rect_00'].split(), float).reshape(3, 3)
T_rect_velo = R0 @ rt(read_calib('calib_velo_to_cam.txt'))
T_velo_imu = rt(read_calib('calib_imu_to_velo.txt'))
T_cam_imu = T_rect_velo @ T_velo_imu          # IMU point -> rectified left camera
T_imu_cam = np.linalg.inv(T_cam_imu)

stamps = [dt.datetime.strptime(l.strip()[:26], '%Y-%m-%d %H:%M:%S.%f').replace(tzinfo=dt.timezone.utc).timestamp()
          for l in open(stamps_path) if l.strip()]
rows = [np.array(l.split(), float) for l in open(poses_path) if len(l.split()) >= 12]
with open(out, 'w') as f:
    for i, r in enumerate(rows):
        P = np.eye(4); P[:3, :] = r[:12].reshape(3, 4)   # camera i in camera-0 frame
        Q = T_imu_cam @ P @ T_cam_imu                     # IMU i in IMU-0 frame
        q = Rotation.from_matrix(Q[:3, :3]).as_quat()
        f.write(f'{stamps[i]:.9f} ' + ' '.join(f'{v:.9f}' for v in (*Q[:3, 3], *q)) + '\n')
print(len(rows), 'poses ->', out)
