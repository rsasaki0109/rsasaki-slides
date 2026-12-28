"""Train a walking policy whose practice also varies the simulator's own settings.

Same as #7's "random" training (slope, bumps, friction, payload, pushes, delay, motor) plus,
every episode: joint friction (damping 0-1.5, nominal 0.4), ground softness (contact time
constant 0.02-0.08 s), motor stiffness (kp x0.5-1.2), body centre of mass (+-3 cm), tilt
sensor noise (0-0.05) and sensor delay (0 or 0.02 s).

usage: train_wide.py <#7 scripts dir> <steps> <out_dir> [init_policy_dir]
  init_policy_dir: start from an already trained policy (e.g. #7's policies/random0) and keep
  practising with the wider settings (fine-tuning), instead of starting from scratch.
"""
import os
import sys

os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path.insert(0, sys.argv[1])
import numpy as np
import torch
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import SubprocVecEnv, VecNormalize, VecMonitor

from quadruped import Quadruped

torch.set_num_threads(1)


class WideQuadruped(Quadruped):
    def __init__(self, seed=None):
        super().__init__(randomize=True, seed=seed, start_noise=True)
        m = self.m
        self.b_damp = m.dof_damping.copy()
        self.b_solref = m.geom_solref.copy()
        self.b_gain = m.actuator_gainprm[:, 0].copy()
        self.b_bias = m.actuator_biasprm[:, 1].copy()
        self.b_ipos = m.body_ipos.copy()
        self.torso = m.body("torso").id

    def reset(self, seed=None, options=None):
        o, i = super().reset(seed, options)   # draws #7's conditions with self.rng
        r, m = self.rng, self.m
        m.dof_damping[:] = self.b_damp
        m.dof_damping[6:] = r.uniform(0.0, 1.5)
        m.geom_solref[:] = self.b_solref
        m.geom_solref[:, 0] = r.uniform(0.02, 0.08)
        k = r.uniform(0.5, 1.2)
        m.actuator_gainprm[:, 0] = self.b_gain * k
        m.actuator_biasprm[:, 1] = self.b_bias * k
        m.body_ipos[:] = self.b_ipos
        m.body_ipos[self.torso, 0] += r.uniform(-0.03, 0.03)
        self.noise = r.uniform(0, 0.05)
        self.obuf = [o] * int(r.random() < 0.5)
        return self.obs_out(o), i

    def obs_out(self, o):
        o = o.copy()
        o[:6] += self.rng.normal(0, self.noise, 6)
        self.obuf.append(o)
        return self.obuf.pop(0)

    def step(self, a):
        o, rew, te, tr, info = super().step(a)
        return self.obs_out(o), rew, te, tr, info


def make(seed):
    return lambda: WideQuadruped(seed=seed)


if __name__ == "__main__":
    steps, out = int(float(sys.argv[2])), sys.argv[3]
    os.makedirs(out, exist_ok=True)
    venv = VecMonitor(SubprocVecEnv([make(1000 + i) for i in range(8)], start_method="spawn"))
    if len(sys.argv) > 4:
        init = sys.argv[4]
        venv = VecNormalize.load(os.path.join(init, "vecnorm.pkl"), venv)
        venv.training = True
        model = PPO.load(os.path.join(init, "policy"), env=venv, device="cpu", seed=0)
        model.learn(total_timesteps=steps)
        model.save(os.path.join(out, "policy"))
        venv.save(os.path.join(out, "vecnorm.pkl"))
        sys.exit(0)
    venv = VecNormalize(venv, norm_obs=True, norm_reward=True, clip_obs=10.0)
    model = PPO("MlpPolicy", venv, n_steps=512, batch_size=4096, n_epochs=5, learning_rate=3e-4,
                gamma=0.99, gae_lambda=0.95, clip_range=0.2, ent_coef=0.0, seed=0, verbose=1,
                policy_kwargs=dict(net_arch=[128, 128], activation_fn=torch.nn.ELU, log_std_init=-1.5))
    model.learn(total_timesteps=steps)
    model.save(os.path.join(out, "policy"))
    venv.save(os.path.join(out, "vecnorm.pkl"))
