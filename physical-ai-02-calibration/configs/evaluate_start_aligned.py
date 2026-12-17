import sys, copy, numpy as np
from evo.tools import file_interface
from evo.core import sync, metrics
gt_all = file_interface.read_tum_trajectory_file('gt_tum.txt')
for n in sys.argv[1:]:
    est = file_interface.read_tum_trajectory_file(f'run_{n}/odometry_tum.txt')
    gt, est = sync.associate_trajectories(gt_all, est, max_diff=0.02)
    e1 = copy.deepcopy(est); e1.align_origin(gt)
    a = metrics.APE(metrics.PoseRelation.translation_part); a.process_data((gt, e1))
    s = a.get_all_statistics()
    end = np.linalg.norm(gt.positions_xyz[-1]-e1.positions_xyz[-1])
    # 1 km point error
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(gt.positions_xyz,axis=0),axis=1))])
    k = np.searchsorted(d, 1000)
    e1k = np.linalg.norm(gt.positions_xyz[k]-e1.positions_xyz[k])
    print(f"{n:9s} origin-aligned rmse {s['rmse']:7.2f} m  max {s['max']:7.2f} m  at1km {e1k:6.2f} m  end {end:6.2f} m")
