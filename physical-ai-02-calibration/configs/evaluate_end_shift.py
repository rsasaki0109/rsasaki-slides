"""How far each injected error moves the trajectory from the run with the correct mounting (run_base).

Every run starts at the same pose, so no ground truth is needed. Clock-error runs are compared at the
true time: the injected offset is taken back out of their stamps first.

usage: python evaluate_end_shift.py yaw1 yaw-1 tx1.0 dt0.5
"""
import re
import sys
import numpy as np
from evo.tools import file_interface


def load(name):
    t = file_interface.read_tum_trajectory_file(f'run_{name}/odometry_tum.txt')
    m = re.fullmatch(r'dt(-?[\d.]+)', name)
    stamps = t.timestamps - (float(m[1]) if m else 0.0)
    T0 = np.linalg.inv(t.poses_se3[0])
    return stamps, np.array([(T0 @ T)[:3, 3] for T in t.poses_se3])


def shift(name, base):
    """Return times and the xyz displacement from the base run at those times."""
    tb, pb = base
    t, p = load(name)
    ok = (t >= tb[0]) & (t <= tb[-1])
    t, p = t[ok], p[ok]
    return t, p - np.stack([np.interp(t, tb, pb[:, k]) for k in range(3)], 1)


if __name__ == '__main__':
    base = load('base')
    for n in sys.argv[1:]:
        d = shift(n, base)[1]
        r = np.linalg.norm(d, axis=1)
        print(f'{n:8s} end moved {r[-1]:6.2f} m (horizontal {np.linalg.norm(d[-1, :2]):6.2f}, height {d[-1, 2]:+6.2f})  largest {r.max():6.2f} m')
