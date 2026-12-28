"""Run the #7 walking controllers 1000 times where 20 runs showed no fall.

usage: long_run.py <#7 scripts dir> <out.json> [n] [training seed, default 0]
"""
import json
import multiprocessing as mp
import os
import sys

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np

SCRIPTS = sys.argv[1]
sys.path.insert(0, SCRIPTS)
N = int(sys.argv[3]) if len(sys.argv) > 3 else 1000
SEED = sys.argv[4] if len(sys.argv) > 4 else "0"   # which of #7's three trainings
HAND = (2.5, 0.15, 0.3, -1.0, 0.0)
PUSH = [int(p) for p in os.environ.get("PUSH", "30,40,50").split(",")]
CTRLS = os.environ.get("CTRLS", "hand,rl_flat,rl_random").split(",")
CASES = [(c, f"押される {p} N", dict(push_n=p)) for p in PUSH for c in CTRLS]
POL = {}


def init():
    from evaluate import PPOPolicy
    from quadruped import TrotGait
    POL["hand"] = lambda: TrotGait(*HAND)
    a = PPOPolicy(os.path.join(SCRIPTS, "policies", "flat" + SEED)); b = PPOPolicy(os.path.join(SCRIPTS, "policies", "random" + SEED))
    POL["rl_flat"] = lambda: a
    POL["rl_random"] = lambda: b


def job(args):
    from quadruped import Quadruped, run_episode
    ci, seed = args
    ctrl, name, cond = CASES[ci]
    r = run_episode(Quadruped(cond=dict(cond), start_noise=True), POL[ctrl](), seed)
    return dict(controller=ctrl, cond=name, seed=seed, fell=r["fell"], speed=r["speed"])


if __name__ == "__main__":
    jobs = [(ci, 7000 + s) for ci in range(len(CASES)) for s in range(N)]   # first 20 seeds = #7's
    with mp.get_context("spawn").Pool(4, initializer=init) as pool:
        res = pool.map(job, jobs, chunksize=10)
    json.dump(res, open(sys.argv[2], "w"), ensure_ascii=False)
    for ctrl, name, _ in CASES:
        rs = [r for r in res if r["controller"] == ctrl and r["cond"] == name]
        f20 = sum(r["fell"] for r in rs[:20]); f = sum(r["fell"] for r in rs)
        print(f"{ctrl:9s} {name:12s} first 20: {f20}/20   all: {f}/{len(rs)} ({100 * f / len(rs):.1f}%)", flush=True)
