"""Score trajectories against the OXTS ground truth (IMU frame) on KITTI 05.

usage: evaluate.py name=path[:velo] ...
  :velo  the trajectory is the Velodyne's pose; it is moved to the IMU frame first.

For each: APE (evo, SE(3) Umeyama alignment, translation RMSE / max), and the KITTI
odometry drift t_rel (%) over 100..800 m segments. Writes scores.json.
"""
import os
import json
import sys
from pathlib import Path

import numpy as np
from evo.core import metrics, sync
from evo.core.trajectory import PoseTrajectory3D
from evo.tools import file_interface

HERE = Path(__file__).resolve().parent
CAL = Path(os.environ.get('KITTI_RAW', 'kitti_raw')) / Path('2011_09_30/calib_imu_to_velo.txt')


def T_velo_imu():
    v = {l.split(':')[0]: l.split(':')[1] for l in CAL.read_text().splitlines() if ':' in l}
    T = np.eye(4)
    T[:3, :3] = np.array(v['R'].split(), float).reshape(3, 3)
    T[:3, 3] = np.array(v['T'].split(), float)
    return T


def load(path, velo):
    tr = file_interface.read_tum_trajectory_file(path)
    if velo:
        T = T_velo_imu()
        tr = PoseTrajectory3D(poses_se3=[p @ T for p in tr.poses_se3], timestamps=tr.timestamps)
    return tr


def kitti_trel(gt, est, lengths=range(100, 801, 100), step=10):
    P = np.array(gt.poses_se3)
    Q = np.array(est.poses_se3)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, :3, 3], axis=0), axis=1))])
    errs = []
    for i in range(0, len(P), step):
        for L in lengths:
            j = int(np.searchsorted(d, d[i] + L))
            if j >= len(P):
                continue
            dg = np.linalg.inv(P[i]) @ P[j]
            de = np.linalg.inv(Q[i]) @ Q[j]
            e = np.linalg.inv(de) @ dg
            errs.append(np.linalg.norm(e[:3, 3]) / L)
    return 100 * float(np.mean(errs)) if errs else float('nan')


gt_all = file_interface.read_tum_trajectory_file(HERE / 'gt_tum.txt')
out = {}
for arg in sys.argv[1:]:
    name, spec = arg.split('=', 1)
    velo = spec.endswith(':velo')
    path = spec[:-5] if velo else spec
    est = load(path, velo)
    gt, est = sync.associate_trajectories(gt_all, est, max_diff=0.02)
    est.align(gt, correct_scale=False)
    ape = metrics.APE(metrics.PoseRelation.translation_part)
    ape.process_data((gt, est))
    s = ape.get_all_statistics()
    L = float(np.sum(np.linalg.norm(np.diff(gt.positions_xyz, axis=0), axis=1)))
    out[name] = {'poses': est.num_poses, 'path_m': round(L, 1), 'ape_rmse_m': round(s['rmse'], 3),
                 'ape_max_m': round(s['max'], 3), 't_rel_pct': round(kitti_trel(gt, est), 3)}
    print(f"{name:28s} poses {est.num_poses:6d}  APE rmse {s['rmse']:8.3f} m  max {s['max']:8.3f} m  "
          f"t_rel {out[name]['t_rel_pct']:.3f} %")
prev = json.loads((HERE / 'scores.json').read_text()) if (HERE / 'scores.json').exists() else {}
prev.update(out)
(HERE / 'scores.json').write_text(json.dumps(prev, indent=1))
