"""Score a camera trajectory at the LiDAR map's keyframe times (camera slide of deck #1).

usage: score_camera.py gt_tum.txt lidar_keyframes.tum name=traj.tum ...
  lidar_keyframes.tum  trajectory_optimized.tum written by `python -m lidarslam map`
  traj.tum             IMU-frame TUM, e.g. from visloc_to_tum.py (also for ORB-SLAM3's
                       CameraTrajectory.txt, which has the same KITTI 3x4 format)

Takes the pose nearest to each keyframe time, aligns it to the ground truth (SE(3)) and prints
the APE RMSE and the final-position error: 3D, horizontal only and height only.
"""
import sys

import numpy as np
from evo.core import sync
from evo.core.trajectory import PoseTrajectory3D
from evo.tools import file_interface

gt_all = file_interface.read_tum_trajectory_file(sys.argv[1])
keyframes = np.loadtxt(sys.argv[2])[:, 0]


def rms(x):
    return float(np.sqrt(np.mean(x ** 2)))


for arg in sys.argv[3:]:
    name, path = arg.split('=', 1)
    traj = file_interface.read_tum_trajectory_file(path)
    nearest = np.array([np.argmin(np.abs(traj.timestamps - t)) for t in keyframes])
    est = PoseTrajectory3D(positions_xyz=traj.positions_xyz[nearest],
                           orientations_quat_wxyz=traj.orientations_quat_wxyz[nearest],
                           timestamps=traj.timestamps[nearest])
    gt, est = sync.associate_trajectories(gt_all, est, max_diff=0.02)
    est.align(gt)
    e = est.positions_xyz - gt.positions_xyz
    xy, dist = np.linalg.norm(e[:, :2], axis=1), np.linalg.norm(e, axis=1)
    print(f'{name:14s} n {len(e):5d}  APE {rms(dist):.2f} m (horizontal {rms(xy):.2f}, height {rms(e[:, 2]):.2f})'
          f'  goal {dist[-1]:.2f} m (horizontal {xy[-1]:.2f}, height {e[-1, 2]:+.2f})')
