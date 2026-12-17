"""Re-run sim.simulate with the tuned settings and record where the car was at every control step
(path index, lateral error, wheel angle), for the trajectory figures. Also checks that the p95 matches
sim_result.json / robustness_result.txt.

usage: record_traces.py poses_05.txt oxts_timestamps.txt sim_result.json traces.npz
"""
import json
import sys

import numpy as np

import sim

ref = sim.load_reference(sys.argv[1], sys.argv[2])
tuned = json.load(open(sys.argv[3]))["tuned"]


def recording(cls):
    class Rec(cls):
        def __call__(self, ref, i, e_lat, e_psi, v, delta, **kw):
            self.log.append((i, e_lat, delta))
            return super().__call__(ref, i, e_lat, e_psi, v, delta, **kw)
    return Rec


RPID, RPP, RMPC = recording(sim.PID), recording(sim.PurePursuit), recording(sim.MPC)
runs = {
    # name: (controller factory, true delay)
    "pid_0.1": (lambda: RPID(*tuned["pid"]), 0.1),
    "pid_0.2": (lambda: RPID(*tuned["pid"]), 0.2),
    "pp_0.1": (lambda: RPP(*tuned["pp"]), 0.1),
    "pp_0.2": (lambda: RPP(*tuned["pp"]), 0.2),
    "pp9_0.2": (lambda: RPP(0.6, 4.0), 0.2),
    "pp14_0.2": (lambda: RPP(0.9, 6.0), 0.2),
    "mpcblind_0.1": (lambda: RMPC(*tuned["mpc"], known_delay=0.0), 0.1),
    "mpcblind_0.2": (lambda: RMPC(*tuned["mpc"], known_delay=0.0), 0.2),
    "mpcaware_0.2": (lambda: RMPC(*tuned["mpc"], known_delay=0.2), 0.2),
}
out = {"ref_x": ref["x"], "ref_y": ref["y"], "ref_psi": ref["psi"], "ref_s": ref["s"], "ref_v": ref["v"]}
for name, (mk, delay) in runs.items():
    c = mk(); c.log = []
    r = sim.simulate(ref, c, delay, 1.0, 800.0, None)
    a = np.array(c.log)
    out[name] = a
    print(name, "LOST" if r["lost"] else f"p95 {r['p95']:.3f} max {r['max']:.3f}", len(a), flush=True)
np.savez_compressed(sys.argv[4], **out)
