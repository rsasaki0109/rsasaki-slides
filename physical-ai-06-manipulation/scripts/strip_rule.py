"""A small fix to the rule of grasp_sim.classical_grasp: look only at the points between the
2 cm wide fingers (a strip through the centroid of the cloud), not at the extent of the whole
object. Same 150 objects per shape and noise as the learned grasps in experiments.py.

usage: strip_rule.py   (about 30 s on 4 cores; output saved in strip_rule_result.txt)
"""
import multiprocessing as mp
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np

import grasp_sim as gs

SEEN, UNSEEN = ["box", "cylinder", "sphere"], ["capsule", "ellipsoid", "lshape"]
STRIP = gs.FINGER_HALF_W + 0.004


def strip_grasp(cloud, n_yaw=24):
    if len(cloud) < 10:
        return None
    xy = cloud[:, :2]
    centre, best = xy.mean(0), None
    for yaw in np.linspace(0, np.pi, n_yaw, endpoint=False):
        c = np.array([-np.sin(yaw), np.cos(yaw)])   # closing axis
        a = np.array([np.cos(yaw), np.sin(yaw)])    # palm axis
        pc = (xy @ c)[np.abs(xy @ a - centre @ a) < STRIP]
        if len(pc) < 3:
            continue
        if best is None or np.ptp(pc) < best[0]:
            best = (np.ptp(pc), c * (pc.max() + pc.min()) / 2 + a * (centre @ a), yaw)
    if best is None or best[0] > gs.MAX_OPEN - 0.01:
        return None
    return float(best[1][0]), float(best[1][1]), float(best[2]), float(np.percentile(cloud[:, 2], 95))


def job(args):
    family, noise, seed = args
    o = gs.random_object(np.random.default_rng(seed), family)
    return gs.trial(o, strip_grasp, np.random.default_rng(seed), depth_noise=noise)[0]


if __name__ == "__main__":
    with mp.get_context("spawn").Pool(4) as pool:
        for noise in (0.002, 0.01):
            r = {f: 100 * np.mean(pool.map(job, [(f, noise, 500000 + k) for k in range(150)], chunksize=10)) for f in SEEN + UNSEEN}
            print(f"noise {noise * 1000:.0f}mm  seen {np.mean([r[f] for f in SEEN]):.0f}  unseen {np.mean([r[f] for f in UNSEEN]):.0f}  "
                  + "  ".join(f"{f}: {v:.0f}" for f, v in r.items()), flush=True)
