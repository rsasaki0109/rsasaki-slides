"""Evaluate walking controllers under different conditions: fall rate and speed over 20 s.

usage: evaluate.py <flat_policy_dir> <random_policy_dir> <out.json> [previous_result.json]
With a previous result, its hand-designed gait parameters are reused instead of re-tuning.
Controllers: the hand-designed trot (tuned on flat ground here first), PPO trained on flat
ground, PPO trained with randomized conditions.
"""
import itertools
import json
import multiprocessing as mp
import os
import sys

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np

from quadruped import Quadruped, TrotGait, run_episode

N_EP = 20
CONDS = {
    "平地": {},
    "上り坂 8°": dict(slope_deg=8),
    "下り坂 8°": dict(slope_deg=-8),
    "でこぼこ 3 cm": dict(rough_cm=3),
    "滑る床 (摩擦 0.3)": dict(friction=0.3),
    "荷物 +2 kg": dict(payload_kg=2),
    "押される 30 N": dict(push_n=30),
    "遅れ 0.04 秒": dict(delay_s=0.04),
    "モーター 8 割": dict(motor=0.8),
    # outside the randomized training range
    "上り坂 15°": dict(slope_deg=15),
    "でこぼこ 6 cm": dict(rough_cm=6),
    "荷物 +4 kg": dict(payload_kg=4),
    "押される 60 N": dict(push_n=60),
}


class PPOPolicy:
    def __init__(self, path):
        import torch
        torch.set_num_threads(1)
        from stable_baselines3 import PPO
        from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize
        self.model = PPO.load(os.path.join(path, "policy"), device="cpu")
        self.norm = VecNormalize.load(os.path.join(path, "vecnorm.pkl"), DummyVecEnv([lambda: Quadruped()]))
        self.norm.training = False

    def __call__(self, obs):
        a, _ = self.model.predict(self.norm.normalize_obs(obs[None]), deterministic=True)
        return a[0]


def _hand_score(args):
    p, seeds = args
    env = Quadruped(start_noise=True)
    rs = [run_episode(env, TrotGait(*p), s) for s in seeds]
    return (sum(r["fell"] for r in rs), abs(np.mean([r["speed"] for r in rs]) - 0.3)), p


def tune_hand():
    """Search on flat ground only (like tuning a real robot in the lab): fewest falls, then speed
    closest to 0.3 m/s. Rhythm, hip swing, knee lift, pitch and roll balance gains. Two rounds:
    3 runs of every setting, then 20 other runs of the 100 best, so that a setting which was
    merely lucky three times is not picked."""
    grid = list(itertools.product([1.5, 2.0, 2.5, 3.0], [0.1, 0.15, 0.2, 0.25, 0.3], [0.2, 0.3, 0.4, 0.6],
                                  [-1.0, -0.5, 0.0, 0.5, 1.0], [-1.0, -0.5, 0.0, 0.5, 1.0]))
    with mp.get_context("spawn").Pool(4) as pool:
        scores = pool.map(_hand_score, [(p, range(3)) for p in grid], chunksize=10)
        final = pool.map(_hand_score, [(s[1], range(100, 120)) for s in sorted(scores)[:100]], chunksize=2)
    print(f"{sum(s[0][0] == 0 for s in scores)} of {len(grid)} gaits never fell on flat ground (3 runs each)")
    print(f"{sum(s[0][0] == 0 for s in final)} of the 100 best never fell in 20 more runs")
    return min(final)[1]


POLICIES = {}


def init(paths, hand):
    POLICIES["hand"] = lambda: TrotGait(*hand)
    POLICIES["rl_flat"] = (lambda p=PPOPolicy(paths[0]): p)
    POLICIES["rl_random"] = (lambda p=PPOPolicy(paths[1]): p)


def job(args):
    ctrl, cname, seed = args
    env = Quadruped(cond=dict(CONDS[cname]) or {"slope_deg": 0.0}, start_noise=True)
    r = run_episode(env, POLICIES[ctrl](), seed)
    r.update(controller=ctrl, cond=cname, seed=seed)
    return r


if __name__ == "__main__":
    hand = json.load(open(sys.argv[4]))["hand_params"] if len(sys.argv) > 4 else tune_hand()
    print("hand gait", hand, flush=True)
    jobs = [(c, k, 7000 + s) for c in ("hand", "rl_flat", "rl_random") for k in CONDS for s in range(N_EP)]
    with mp.get_context("spawn").Pool(4, initializer=init, initargs=((sys.argv[1], sys.argv[2]), hand)) as pool:
        res = pool.map(job, jobs, chunksize=5)
    json.dump(dict(hand_params=hand, results=res), open(sys.argv[3], "w"), ensure_ascii=False, indent=0)
    for c in ("hand", "rl_flat", "rl_random"):
        for k in CONDS:
            rs = [r for r in res if r["controller"] == c and r["cond"] == k]
            ok = [r["speed"] for r in rs if not r["fell"]]
            print(f"{c:9s} {k:14s} fell {sum(r['fell'] for r in rs):2d}/{len(rs)}  speed {np.mean(ok) if ok else float('nan'):.2f}")
