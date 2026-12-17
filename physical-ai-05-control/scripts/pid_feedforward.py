"""PID (tuned gains from sim_result.json) plus curvature feed-forward atan(L*kappa) at the
nearest path point, on the test section. Shows how much of PID's error is not knowing the curve.

usage: pid_feedforward.py poses_05.txt oxts_timestamps.txt sim_result.json
"""
import json
import sys

import numpy as np

import sim

ref = sim.load_reference(sys.argv[1], sys.argv[2])
gains = json.load(open(sys.argv[3]))["tuned"]["pid"]


class PIDFF(sim.PID):
    def __call__(self, ref, i, e_lat, e_psi, v, delta):
        return super().__call__(ref, i, e_lat, e_psi, v, delta) + np.arctan(sim.WB * ref["kappa"][i])


for speed in (1.0, 1.5):
    for delay in (0.0, 0.1, 0.2, 0.3):
        for name, cls in (("pid", sim.PID), ("pid+ff", PIDFF)):
            r = sim.simulate(ref, cls(*gains), delay, speed, 800.0, None)
            print(name, speed, delay, "LOST" if r["lost"] else f"p95 {r['p95']:.3f} max {r['max']:.3f}", flush=True)
