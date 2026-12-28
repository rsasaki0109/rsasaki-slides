"""Sim-to-sim gap: the walking controllers of #7 in a simulator set up a little differently.

None of these settings were varied in #7's training (randomization covered slope, bumps,
friction, payload, pushes, actuator delay and motor strength). Each is a modelling choice a
different simulator, or the real robot, could make differently. All on flat ground.

usage: sim_gap.py <#7 scripts dir> <out.json> [controllers, default hand,rl_flat,rl_random] [training seed, default 0]
  rl_wide = the policy trained by train_wide.py (folder policies/$WIDE next to this script, default wide0)
"""
import json
import multiprocessing as mp
import os
import sys

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np

SCRIPTS = sys.argv[1]
sys.path.insert(0, SCRIPTS)
N_EP = 20
SEED = sys.argv[4] if len(sys.argv) > 4 else "0"   # which of #7's three trainings
HAND = (2.5, 0.15, 0.3, -1.0, 0.0)   # hand gait chosen in #7

CHANGES = {
    "そのまま": {},
    "計算の刻み 2→5 ms": dict(timestep=0.005),
    "地面が柔らかい": dict(solref=0.06),           # contact time constant 0.02 s -> 0.06 s
    "関節の摩擦 3 倍": dict(damping=3.0),
    "関節の摩擦なし": dict(damping=0.0),
    "モーターが柔らかい (kp 半分)": dict(kp=0.5),
    "体の重心 3 cm 後ろ": dict(com_x=-0.03),
    "傾きセンサにノイズ": dict(imu_noise=0.05),
    "センサが 0.02 秒遅れ": dict(obs_delay=1),
}


def make_env(ch):
    from quadruped import Quadruped, CTRL_DT
    import mujoco

    class Changed(Quadruped):
        def __init__(self):
            super().__init__(cond={"slope_deg": 0.0}, start_noise=True)
            m = self.m
            if "timestep" in ch:
                m.opt.timestep = ch["timestep"]
                self.n_sub = int(round(CTRL_DT / ch["timestep"]))
            if "solref" in ch:
                m.geom_solref[:, 0] = ch["solref"]
            if "damping" in ch:
                m.dof_damping[6:] *= ch["damping"] / 1.0 if ch["damping"] > 0 else 0.0
            if "kp" in ch:
                m.actuator_gainprm[:, 0] *= ch["kp"]
                m.actuator_biasprm[:, 1] *= ch["kp"]
            if "com_x" in ch:
                m.body_ipos[m.body("torso").id, 0] += ch["com_x"]
            self.ch = ch
            self.nrng = np.random.default_rng(0)

        def reset(self, seed=None, options=None):
            o, i = super().reset(seed, options)
            self.nrng = np.random.default_rng(seed)
            self.obuf = [o] * self.ch.get("obs_delay", 0)
            return self.obs_out(o), i

        def obs_out(self, o):
            o = o.copy()
            if "imu_noise" in self.ch:
                o[:3] += self.nrng.normal(0, self.ch["imu_noise"], 3)   # gravity direction
                o[3:6] += self.nrng.normal(0, self.ch["imu_noise"], 3)  # (scaled) angular rate
            if "obs_delay" in self.ch:
                self.obuf.append(o)
                o = self.obuf.pop(0)
            return o

        def step(self, a):
            o, r, te, tr, info = super().step(a)
            return self.obs_out(o), r, te, tr, info

    return Changed()


POL = {}


def init():
    from evaluate import PPOPolicy
    from quadruped import TrotGait
    POL["hand"] = lambda: TrotGait(*HAND)
    p1 = PPOPolicy(os.path.join(SCRIPTS, "policies", "flat" + SEED))
    p2 = PPOPolicy(os.path.join(SCRIPTS, "policies", "random" + SEED))
    POL["rl_flat"] = lambda: p1
    POL["rl_random"] = lambda: p2
    wide = os.path.join(os.path.dirname(os.path.abspath(__file__)), "policies", os.environ.get("WIDE", "wide0"))
    if os.path.exists(os.path.join(wide, "policy.zip")):
        p3 = PPOPolicy(wide)
        POL["rl_wide"] = lambda: p3


def job(args):
    from quadruped import run_episode
    ctrl, name, seed = args
    env = make_env(CHANGES[name])
    r = run_episode(env, POL[ctrl](), seed)
    r.update(controller=ctrl, change=name, seed=seed)
    return r


if __name__ == "__main__":
    ctrls = sys.argv[3].split(",") if len(sys.argv) > 3 else ["hand", "rl_flat", "rl_random"]
    jobs = [(c, k, 9000 + s) for c in ctrls for k in CHANGES for s in range(N_EP)]
    with mp.get_context("spawn").Pool(4, initializer=init) as pool:
        res = pool.map(job, jobs, chunksize=5)
    json.dump(res, open(sys.argv[2], "w"), ensure_ascii=False, indent=0)
    for c in ctrls:
        for k in CHANGES:
            rs = [r for r in res if r["controller"] == c and r["change"] == k]
            ok = [r["speed"] for r in rs if not r["fell"]]
            print(f"{c:9s} {k:22s} fell {sum(r['fell'] for r in rs):2d}/{len(rs)}  speed {np.mean(ok) if ok else float('nan'):.2f}",
                  flush=True)
