"""Train a walking policy with PPO (stable-baselines3) on the quadruped.

usage: train.py <flat|random> <steps> <out_dir>
  flat:   always flat ground, nominal robot
  random: every episode draws slope, bumps, friction, payload, pushes, delay, motor strength
"""
import os
import sys

os.environ.setdefault("OMP_NUM_THREADS", "1")
import torch
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import SubprocVecEnv, VecNormalize, VecMonitor

from quadruped import Quadruped

torch.set_num_threads(1)


def make(randomize, seed):
    def f():
        return Quadruped(randomize=randomize, seed=seed)
    return f


if __name__ == "__main__":
    mode, steps, out = sys.argv[1], int(float(sys.argv[2])), sys.argv[3]
    os.makedirs(out, exist_ok=True)
    venv = VecMonitor(SubprocVecEnv([make(mode == "random", 1000 + i) for i in range(8)]))
    venv = VecNormalize(venv, norm_obs=True, norm_reward=True, clip_obs=10.0)
    model = PPO("MlpPolicy", venv, n_steps=512, batch_size=4096, n_epochs=5, learning_rate=3e-4,
                gamma=0.99, gae_lambda=0.95, clip_range=0.2, ent_coef=0.0, seed=0, verbose=1,
                policy_kwargs=dict(net_arch=[128, 128], activation_fn=torch.nn.ELU, log_std_init=-1.5))
    model.learn(total_timesteps=steps)
    model.save(os.path.join(out, "policy"))
    venv.save(os.path.join(out, "vecnorm.pkl"))
