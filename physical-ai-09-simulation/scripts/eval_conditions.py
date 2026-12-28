"""The wider-practice policy on #7's 13 test conditions (same seeds as #7).

usage: WIDE=wide0 eval_conditions.py <#7 scripts dir> <out.json>
"""
import json
import multiprocessing as mp
import os
import sys

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np

SCRIPTS = sys.argv[1]
sys.path.insert(0, SCRIPTS)
POL = {}


def init():
    from evaluate import PPOPolicy
    POL["p"] = PPOPolicy(os.path.join(os.path.dirname(os.path.abspath(__file__)), "policies", os.environ.get("WIDE", "wide0")))


def job(args):
    from evaluate import CONDS
    from quadruped import Quadruped, run_episode
    cname, seed = args
    r = run_episode(Quadruped(cond=dict(CONDS[cname]) or {"slope_deg": 0.0}, start_noise=True), POL["p"], seed)
    r.update(controller="rl_wide", cond=cname, seed=seed)
    return r


if __name__ == "__main__":
    from evaluate import CONDS
    jobs = [(k, 7000 + s) for k in CONDS for s in range(20)]
    with mp.get_context("spawn").Pool(4, initializer=init) as pool:
        res = pool.map(job, jobs, chunksize=5)
    json.dump(res, open(sys.argv[2], "w"), ensure_ascii=False, indent=0)
    for k in CONDS:
        rs = [r for r in res if r["cond"] == k]
        ok = [r["speed"] for r in rs if not r["fell"]]
        print(f"rl_wide {k:14s} fell {sum(r['fell'] for r in rs):2d}/20  speed {np.mean(ok) if ok else float('nan'):.2f}", flush=True)
