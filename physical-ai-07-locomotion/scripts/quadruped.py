"""A small four-legged robot in MuJoCo and a walking task (gymnasium env).

Robot: 4 kg body (30 x 15 cm), four legs with 3 joints each (hip sideways, hip forward, knee),
joint position control at 50 Hz. Task: walk forward at 0.3 m/s for 20 s without falling.

Test conditions (all optional, set per episode):
  slope_deg   ground tilted uphill (done by tilting gravity, equivalent to an inclined plane)
  rough_cm    random bumps on the ground, up to this height
  friction    ground friction coefficient (default 1.0)
  payload_kg  extra mass on the body
  push_n      sideways/forward shoves of this force for 0.1 s, every 2-4 s
  delay_s     actuator dead time (commands reach the motors this much later)
  motor       motor strength factor (1.0 = nominal)
"""
import gymnasium as gym
import mujoco
import numpy as np

HIP_X, HIP_Y = 0.12, 0.075
THIGH, SHANK = 0.11, 0.11
STAND = np.array([0.0, 0.6, -1.2] * 4)     # standing pose: abduction, hip, knee per leg
LEGS = ["FL", "FR", "RL", "RR"]
CTRL_DT = 0.02
GAIT_HZ = 2.0                              # rhythm signal given to the learned policy (a clock)
SIM_DT = 0.002
# Height field: 2.5 cm cells. Half size 10 m so that a robot walking 20 s at ~0.35 m/s stays on the
# bumps (with the earlier 5 m the robot walked off the edge at x = 5 m and dropped, which was counted
# as a fall; the saved policies were trained with that 5 m field).
HF_N, HF_SIZE = 800, 10.0


def model_xml():
    legs = ""
    for name in LEGS:
        sx = 1 if name[0] == "F" else -1
        sy = 1 if name[1] == "L" else -1
        legs += f"""
      <body name="{name}_hip" pos="{sx * HIP_X} {sy * HIP_Y} 0">
        <joint name="{name}_abd" axis="1 0 0" range="-0.6 0.6"/>
        <geom type="cylinder" size="0.02 0.015" euler="1.5708 0 0" mass="0.3"/>
        <body name="{name}_thigh" pos="0 {sy * 0.03} 0">
          <joint name="{name}_hip" axis="0 1 0" range="-1.5 2.0"/>
          <geom type="capsule" fromto="0 0 0 0 0 -{THIGH}" size="0.015" mass="0.4"/>
          <body name="{name}_shank" pos="0 0 -{THIGH}">
            <joint name="{name}_knee" axis="0 1 0" range="-2.6 -0.3"/>
            <geom type="capsule" fromto="0 0 0 0 0 -{SHANK}" size="0.012" mass="0.15"/>
            <geom name="{name}_foot" type="sphere" pos="0 0 -{SHANK}" size="0.018" mass="0.05" friction="1 0.005 0.0001"/>
          </body>
        </body>
      </body>"""
    acts = "".join(f'<position joint="{n}_{j}" kp="40" forcerange="-10 10"/>' for n in LEGS for j in ("abd", "hip", "knee"))
    return f"""
<mujoco>
  <compiler angle="radian"/>
  <option timestep="{SIM_DT}" integrator="implicitfast"/>
  <default><joint damping="0.4" armature="0.01"/><geom condim="3" friction="1 0.005 0.0001"/></default>
  <asset><hfield name="ground" nrow="{HF_N}" ncol="{HF_N}" size="{HF_SIZE} {HF_SIZE} 0.1 0.1"/></asset>
  <worldbody>
    <geom name="plane" type="plane" size="{HF_SIZE} {HF_SIZE} 0.1"/>
    <geom name="floor" type="hfield" hfield="ground" pos="0 0 0"/>
    <body name="torso" pos="0 0 0.25">
      <freejoint/>
      <geom name="torso" type="box" size="0.15 0.075 0.03" mass="4"/>
      {legs}
    </body>
  </worldbody>
  <actuator>{acts}</actuator>
</mujoco>"""


class Quadruped(gym.Env):
    """Observation: gravity direction and angular/linear velocity in the body frame, joint angles
    (relative to standing) and speeds, previous action, and a 2 Hz clock (sin, cos): without a
    rhythm signal the trained policy only walked while its exploration noise shook it. Action: joint angle targets relative to
    standing, scaled by 0.4 rad."""

    def __init__(self, randomize=False, cond=None, seed=None, target_speed=0.3, start_noise=False):
        self.m = mujoco.MjModel.from_xml_string(model_xml())
        self.d = mujoco.MjData(self.m)
        self.randomize = randomize
        self.start_noise = start_noise
        self.fixed_cond = cond or {}
        self.target = target_speed
        self.rng = np.random.default_rng(seed)
        self.observation_space = gym.spaces.Box(-np.inf, np.inf, (47,), np.float32)
        self.action_space = gym.spaces.Box(-1, 1, (12,), np.float32)
        self.base_mass = self.m.body("torso").mass.copy()
        self.base_kp = self.m.actuator_gainprm[:, 0].copy()
        self.base_bias = self.m.actuator_biasprm[:, :3].copy()
        self.n_sub = int(round(CTRL_DT / SIM_DT))
        self.floor = self.m.geom("floor").id
        self.plane = self.m.geom("plane").id
        self.feet = [self.m.geom(f"{n}_foot").id for n in LEGS]

    # ---------------------------------------------------------------- conditions
    def sample_cond(self):
        r = self.rng
        return dict(slope_deg=r.uniform(-10, 10), rough_cm=0.0 if r.random() < 0.3 else r.uniform(0.5, 4), friction=r.uniform(0.3, 1.2),
                    payload_kg=r.uniform(0, 2), push_n=r.uniform(0, 40), delay_s=r.choice([0.0, 0.02, 0.04]),
                    motor=r.uniform(0.8, 1.1))

    def apply_cond(self, c):
        m = self.m
        slope = np.deg2rad(c.get("slope_deg", 0.0))
        m.opt.gravity[:] = [-9.81 * np.sin(slope), 0, -9.81 * np.cos(slope)]   # uphill = walking against x-gravity
        rough = c.get("rough_cm", 0.0) / 100
        if rough > 0:
            # random bumps about 5-10 cm across (foot scale): noise smoothed over 3 cells
            h = self.rng.uniform(0, 1, (HF_N, HF_N))
            k = np.ones(3) / 3
            h = np.apply_along_axis(lambda v: np.convolve(v, k, "same"), 0, h)
            h = np.apply_along_axis(lambda v: np.convolve(v, k, "same"), 1, h)
            h = (h - h.min()) / (h.max() - h.min() + 1e-9)
            m.hfield_data[:] = (h * rough / 0.1).ravel()
            m.hfield_data.reshape(HF_N, HF_N)[HF_N // 2 - 10:HF_N // 2 + 10, HF_N // 2 - 10:HF_N // 2 + 10] = 0  # flat start pad
        else:
            m.hfield_data[:] = 0
        # flat ground is a plane; the height map collides only when the ground is bumpy
        bumpy = rough > 0
        m.geom_contype[self.floor] = m.geom_conaffinity[self.floor] = int(bumpy)
        m.geom_contype[self.plane] = m.geom_conaffinity[self.plane] = int(not bumpy)
        m.geom_friction[self.floor, 0] = m.geom_friction[self.plane, 0] = c.get("friction", 1.0)
        m.body("torso").mass[:] = self.base_mass + c.get("payload_kg", 0.0)
        s = c.get("motor", 1.0)
        m.actuator_forcerange[:] = np.array([-10, 10]) * s
        self.delay_steps = int(round(c.get("delay_s", 0.0) / SIM_DT))
        self.push_n = c.get("push_n", 0.0)
        self.cond = c

    # ---------------------------------------------------------------- gym API
    def reset(self, seed=None, options=None):
        if seed is not None:
            self.rng = np.random.default_rng(seed)
        c = dict(self.fixed_cond)
        if self.randomize and not self.fixed_cond:
            c = self.sample_cond()
        self.apply_cond(c)
        mujoco.mj_resetData(self.m, self.d)
        self.d.qpos[2] = 0.25 + c.get("rough_cm", 0.0) / 100
        self.d.qpos[7:] = STAND
        if self.start_noise:                   # no two runs start alike: pose, heading and speed vary a little
            self.d.qpos[7:] += self.rng.uniform(-0.05, 0.05, 12)
            tilt = self.rng.uniform(-0.03, 0.03, 3)
            self.d.qpos[3:7] = np.r_[1.0, tilt / 2] / np.linalg.norm(np.r_[1.0, tilt / 2])
            self.d.qvel[:3] = self.rng.uniform(-0.1, 0.1, 3)
        self.d.ctrl[:] = STAND
        mujoco.mj_forward(self.m, self.d)
        self.buf = [STAND.copy()] * (self.delay_steps + 1)
        self.prev_action = np.zeros(12)
        self.air_time = np.zeros(4)
        self.prev_contact = np.ones(4, bool)
        self.t = 0.0
        self.next_push = self.rng.uniform(2, 4)
        self.push_left = 0
        self.x0 = 0.0
        return self.obs(), {}

    def obs(self):
        d = self.d
        R = d.xmat[1].reshape(3, 3)
        g = R.T @ (self.m.opt.gravity / np.linalg.norm(self.m.opt.gravity))   # what a tilt sensor feels: includes the slope
        v = R.T @ d.qvel[:3]
        w = d.qvel[3:6]
        clock = 2 * np.pi * GAIT_HZ * self.t
        return np.concatenate([g, w * 0.25, v * 2.0, (d.qpos[7:] - STAND), d.qvel[6:] * 0.05, self.prev_action,
                               [np.sin(clock), np.cos(clock)]]).astype(np.float32)

    def step(self, action):
        action = np.clip(action, -1, 1)
        target = STAND + 0.4 * action
        d = self.d
        for _ in range(self.n_sub):
            self.buf.append(target)
            d.ctrl[:] = self.buf.pop(0)
            self.apply_push()
            mujoco.mj_step(self.m, d)
        self.t += CTRL_DT
        R = d.xmat[1].reshape(3, 3)
        v = R.T @ d.qvel[:3]
        up = R[2, 2]
        # reward: track forward speed, stay upright and level, move smoothly
        # speed along the world's forward direction (x) and no sideways drift, so circling does not pay
        vw = d.qvel[:3]
        r = 1.0 * np.exp(-((vw[0] - self.target) ** 2 + vw[1] ** 2) / 0.05)
        r += 0.3 * np.exp(-d.qvel[5] ** 2 / 0.1)                      # keep heading (no turning)
        r += 0.2                                                       # alive
        r -= 0.3 * d.qvel[2] ** 2
        r -= 0.5 * (1 - up)
        r -= 0.0005 * np.sum(np.square(d.actuator_force))
        r -= 0.1 * np.sum(np.square(action - self.prev_action))
        # step properly: reward each foot's time in the air when it lands (a shaking shuffle earns nothing)
        contact = self.foot_contacts()
        landed = contact & ~self.prev_contact
        r += 2.0 * np.sum((self.air_time - 0.15) * landed)
        self.air_time = np.where(contact, 0.0, self.air_time + CTRL_DT)
        self.prev_contact = contact
        self.prev_action = action
        fell = d.qpos[2] < 0.08 or up < 0.5
        if fell:
            r -= 10
        trunc = self.t >= 20.0
        return self.obs(), float(r), bool(fell), bool(trunc), {"x": float(d.qpos[0]), "fell": bool(fell)}

    def foot_contacts(self):
        c = np.zeros(4, bool)
        for k in range(self.d.ncon):
            con = self.d.contact[k]
            for g in (con.geom1, con.geom2):
                if g in self.feet:
                    c[self.feet.index(g)] = True
        return c

    def apply_push(self):
        d = self.d
        if self.push_n <= 0:
            return
        if self.push_left > 0:
            self.push_left -= 1
            if self.push_left == 0:
                d.xfrc_applied[1, :3] = 0
        elif self.t >= self.next_push:
            a = self.rng.uniform(0, 2 * np.pi)
            d.xfrc_applied[1, :3] = [self.push_n * np.cos(a), self.push_n * np.sin(a), 0]
            self.push_left = int(0.1 / SIM_DT)
            self.next_push = self.t + self.rng.uniform(2, 4)


# ---------------------------------------------------------------- hand-designed walking
class TrotGait:
    """A hand-designed trot: diagonal legs move together on a sine-wave rhythm, the knee lifts the
    foot during the swing, and a balance term tilts the hips against body pitch/roll."""

    def __init__(self, freq=2.0, hip_amp=0.35, knee_lift=0.5, k_pitch=0.5, k_roll=0.5):
        self.freq, self.hip_amp, self.knee_lift, self.k_pitch, self.k_roll = freq, hip_amp, knee_lift, k_pitch, k_roll
        self.t = 0.0

    def reset(self):
        self.t = 0.0

    def __call__(self, obs):
        g = obs[:3]                      # gravity in the body frame: g[0] ~ pitch, g[1] ~ roll
        a = np.zeros(12)
        for i, name in enumerate(LEGS):
            phase = 2 * np.pi * self.freq * self.t + (0 if name in ("FL", "RR") else np.pi)
            s = np.sin(phase)
            sy = 1 if name[1] == "L" else -1
            a[3 * i + 0] = self.k_roll * g[1] * sy               # widen the low side
            a[3 * i + 1] = -self.hip_amp * s - self.k_pitch * g[0]   # +hip moves the foot backward
            a[3 * i + 2] = -self.knee_lift * max(0.0, np.cos(phase))  # bend knee = lift foot while swinging forward
        self.t += CTRL_DT
        return np.clip(a / 0.4, -1, 1)


def run_episode(env, policy, seed):
    """policy(obs) -> action. Returns dict(fell, distance, speed, seconds)."""
    obs, _ = env.reset(seed=seed)
    if hasattr(policy, "reset"):
        policy.reset()
    done = False
    while not done:
        obs, r, term, trunc, info = env.step(policy(obs))
        done = term or trunc
    return dict(fell=info["fell"], distance=info["x"], seconds=env.t, speed=info["x"] / env.t)
