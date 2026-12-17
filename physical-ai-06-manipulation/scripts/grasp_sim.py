"""Tabletop grasping in MuJoCo: a parallel-jaw gripper picks one object seen by a depth camera.

- World: table plane, one object (box / cylinder / sphere / lying capsule / ellipsoid / L-shape)
  with random size, yaw, mass and friction.
- Depth camera: simulated by ray casting (mujoco.mj_multiRay), so no GPU or OpenGL is needed.
  One oblique view: the far side of the object is not seen.
- Gripper: top-down, opens to 8 cm, fingers squeeze with a limited force.
- A grasp is (x, y, yaw). Execution: open, descend, close, lift 20 cm, hold. Success = object
  still lifted at the end.
"""
import numpy as np
import mujoco
from scipy.ndimage import binary_dilation, label

MAX_OPEN = 0.08          # total opening of the gripper (m)
FINGER_HALF_W = 0.01     # finger half-width along the approach (palm) axis
GRIP_FORCE = 15.0        # N per finger
# Finger pads have the lowest friction of the object range: MuJoCo takes the larger of the two
# surfaces, so the contact friction is the object's own (0.3-1.0).
CAM_POS = np.array([0.0, -0.30, 0.40])
CAM_TARGET = np.array([0.0, 0.0, 0.03])
CAM_W, CAM_H, CAM_FOV = 96, 72, np.deg2rad(50)


# ------------------------------------------------------------------ objects
def random_object(rng, family):
    """Returns a dict describing one object. Sizes are half-sizes in metres."""
    o = dict(family=family, yaw=rng.uniform(0, np.pi), pos=rng.uniform(-0.03, 0.03, 2),
             mass=rng.uniform(0.05, 0.5), mu=rng.uniform(0.3, 1.0))
    if family == "box":
        o["size"] = [rng.uniform(0.01, 0.035), rng.uniform(0.01, 0.05), rng.uniform(0.015, 0.06)]
    elif family == "cylinder":
        o["size"] = [rng.uniform(0.012, 0.035), rng.uniform(0.02, 0.06)]
    elif family == "sphere":
        o["size"] = [rng.uniform(0.015, 0.035)]
    elif family == "capsule":      # lying on its side
        o["size"] = [rng.uniform(0.012, 0.03), rng.uniform(0.02, 0.06)]
    elif family == "ellipsoid":
        o["size"] = [rng.uniform(0.012, 0.03), rng.uniform(0.03, 0.06), rng.uniform(0.015, 0.04)]
    elif family == "lshape":       # two boxes: a long bar and a block on one end
        o["size"] = [rng.uniform(0.012, 0.025), rng.uniform(0.04, 0.07), rng.uniform(0.015, 0.03),
                     rng.uniform(0.02, 0.035)]
    else:
        raise ValueError(family)
    return o


def object_xml(o):
    mu = o["mu"]
    fr = f'friction="{mu} 0.005 0.0001"'
    s = o["size"]
    if o["family"] == "box":
        z = s[2]
        geoms = f'<geom type="box" size="{s[0]} {s[1]} {s[2]}" {fr}/>'
    elif o["family"] == "cylinder":
        z = s[1]
        geoms = f'<geom type="cylinder" size="{s[0]} {s[1]}" {fr}/>'
    elif o["family"] == "sphere":
        z = s[0]
        geoms = f'<geom type="sphere" size="{s[0]}" {fr}/>'
    elif o["family"] == "capsule":
        z = s[0]
        geoms = f'<geom type="capsule" size="{s[0]} {s[1]}" euler="90 0 0" {fr}/>'
    elif o["family"] == "ellipsoid":
        z = s[2]
        geoms = f'<geom type="ellipsoid" size="{s[0]} {s[1]} {s[2]}" {fr}/>'
    elif o["family"] == "lshape":
        z = s[2]
        bw, bl, bh, blk = s
        geoms = (f'<geom type="box" size="{bw} {bl} {bh}" {fr}/>'
                 f'<geom type="box" size="{blk} {blk} {bh}" pos="{blk - bw:.4f} {bl - blk:.4f} 0" {fr}/>')
    return z, geoms


def build_model(o):
    z, geoms = object_xml(o)
    yaw_deg = np.rad2deg(o["yaw"])
    grip = o.get("grip", GRIP_FORCE)
    xml = f"""
<mujoco>
  <option timestep="0.002" integrator="implicitfast" cone="elliptic" impratio="10"/>
  <default><geom condim="4" solref="0.004 1"/></default>
  <worldbody>
    <geom name="table" type="plane" size="1 1 0.01" friction="0.8 0.005 0.0001"/>
    <body name="obj" pos="{o['pos'][0]} {o['pos'][1]} {z + 0.001}" euler="0 0 {yaw_deg}">
      <freejoint/>
      {geoms.replace('<geom ', f'<geom mass="{o["mass"] / max(geoms.count("<geom"), 1):.4f}" ')}
    </body>
    <body name="hand" pos="0 0 0" gravcomp="1">
      <joint name="hx" type="slide" axis="1 0 0" damping="200"/>
      <joint name="hy" type="slide" axis="0 1 0" damping="200"/>
      <joint name="hz" type="slide" axis="0 0 1" damping="200"/>
      <joint name="hyaw" type="hinge" axis="0 0 1" damping="5"/>
      <geom type="box" size="0.02 0.06 0.01" mass="0.5"/>
      <body name="fl" pos="0 0 -0.035" gravcomp="1">
        <joint name="jl" type="slide" axis="0 1 0" range="-0.002 0.045" damping="5"/>
        <geom type="box" size="{FINGER_HALF_W} 0.005 0.025" pos="0 0.005 0" mass="0.05" friction="0.3 0.005 0.0001"/>
      </body>
      <body name="fr" pos="0 0 -0.035" gravcomp="1">
        <joint name="jr" type="slide" axis="0 -1 0" range="-0.002 0.045" damping="5"/>
        <geom type="box" size="{FINGER_HALF_W} 0.005 0.025" pos="0 -0.005 0" mass="0.05" friction="0.3 0.005 0.0001"/>
      </body>
    </body>
  </worldbody>
  <actuator>
    <position joint="hx" kp="4000"/>
    <position joint="hy" kp="4000"/>
    <position joint="hz" kp="4000"/>
    <position joint="hyaw" kp="200"/>
    <position joint="jl" kp="2000" forcerange="-{grip} {grip}" ctrlrange="-0.01 0.045"/>
    <position joint="jr" kp="2000" forcerange="-{grip} {grip}" ctrlrange="-0.01 0.045"/>
  </actuator>
</mujoco>"""
    return mujoco.MjModel.from_xml_string(xml)


def settle(m, d, seconds=0.5):
    d.ctrl[:] = [0.4, 0, 0.5, 0, 0.04, 0.04]
    d.qpos[7:11] = [0.4, 0, 0.5, 0]  # hand joints start at their targets
    for _ in range(int(seconds / m.opt.timestep)):
        mujoco.mj_step(m, d)


# ------------------------------------------------------------------ depth camera
def camera_rays():
    f = CAM_TARGET - CAM_POS
    f /= np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r)
    u = np.cross(r, f)
    tx = np.tan(CAM_FOV / 2)
    ty = tx * CAM_H / CAM_W
    xs = np.linspace(-tx, tx, CAM_W)
    ys = np.linspace(-ty, ty, CAM_H)
    X, Y = np.meshgrid(xs, ys)
    dirs = f[None] + X.reshape(-1, 1) * r[None] + Y.reshape(-1, 1) * u[None]
    return dirs / np.linalg.norm(dirs, axis=1, keepdims=True)


RAYS = camera_rays()


def capture(m, d, rng, depth_noise=0.0, calib_offset=(0.0, 0.0, 0.0), depth_scale=0.0):
    """Point cloud of the scene above the table, in robot coordinates, as the robot believes
    them: depth noise (std, m) along each ray, a depth scale error (e.g. 0.1 = every depth
    10% too long, like a monocular depth network), and a calibration error that shifts the cloud."""
    n = len(RAYS)
    geomid = np.zeros(n, dtype=np.int32)
    dist = np.zeros(n)
    hand = m.body("hand").id
    mujoco.mj_multiRay(m, d, CAM_POS, RAYS.flatten(), None, 1, hand, geomid, dist, None, n, 2.0)
    ok = dist > 0
    dd = dist[ok] * (1 + depth_scale) + (rng.normal(0, depth_noise, ok.sum()) if depth_noise > 0 else 0)
    pts = CAM_POS + RAYS[ok] * dd[:, None] + np.asarray(calib_offset)
    return segment(pts)


def segment(pts, thresh=0.004, cell=0.004):
    """Fit the table plane z = ax + by + c robustly (it is most of the view), keep points clearly
    above it, keep the largest connected cluster (noise leaves stray points all over the table),
    and express z as height above the table."""
    A = np.c_[pts[:, :2], np.ones(len(pts))]
    keep = np.ones(len(pts), bool)
    for _ in range(5):
        coef, *_ = np.linalg.lstsq(A[keep], pts[keep, 2], rcond=None)
        res = pts[:, 2] - A @ coef
        sd = np.std(res[keep])
        keep = np.abs(res) < max(3 * sd, 0.002)
    obj = res > max(thresh, 3 * sd)
    if obj.sum() < 3:
        return np.zeros((0, 3))
    p = pts[obj]
    ij = np.floor((p[:, :2] - p[:, :2].min(0)) / cell).astype(int)
    grid = np.zeros(ij.max(0) + 1, int)
    np.add.at(grid, (ij[:, 0], ij[:, 1]), 1)
    lab, n = label(binary_dilation(grid > 0))
    sizes = np.bincount(lab[ij[:, 0], ij[:, 1]], minlength=n + 1)
    sizes[0] = 0
    sel = lab[ij[:, 0], ij[:, 1]] == np.argmax(sizes)
    out = p[sel].copy()
    out[:, 2] = res[obj][sel]
    return out


# ------------------------------------------------------------------ execution
def execute(m, d, gx, gy, yaw, top_z):
    """Top-down grasp at (gx, gy) with the closing axis at angle yaw + 90deg. Returns success."""
    tip = max(top_z - 0.045, 0.008)
    hz = tip + 0.06
    dt = m.opt.timestep
    hand_q = slice(7, 11)

    def run(seconds, target_fn):
        steps = int(seconds / dt)
        for k in range(steps):
            d.ctrl[:] = target_fn((k + 1) / steps)
            mujoco.mj_step(m, d)

    # move above the grasp, open
    start = d.qpos[hand_q].copy()
    above = np.array([gx, gy, 0.25, yaw])
    run(0.5, lambda a: [*(start + (above - start) * a), 0.042, 0.042])
    run(0.6, lambda a: [gx, gy, 0.25 + (hz - 0.25) * a, yaw, 0.042, 0.042])
    run(0.5, lambda a: [gx, gy, hz, yaw, -0.01, -0.01])
    run(0.8, lambda a: [gx, gy, hz + (0.25 - hz) * a, yaw, -0.01, -0.01])
    run(0.5, lambda a: [gx, gy, 0.25, yaw, -0.01, -0.01])
    return bool(d.body("obj").xpos[2] > 0.12)


def trial(o, grasp_fn, rng, depth_noise=0.0, calib_offset=(0.0, 0.0, 0.0), depth_scale=0.0):
    """Build the scene, capture the cloud, plan with grasp_fn(cloud) -> (x, y, yaw, top) or None,
    execute. Returns (success, plan, true object xy after settling)."""
    m = build_model(o)
    d = mujoco.MjData(m)
    settle(m, d)
    cloud = capture(m, d, rng, depth_noise, calib_offset, depth_scale)
    true_xy = d.body("obj").xpos[:2].copy()
    plan = grasp_fn(cloud)
    if plan is None:
        return False, None, true_xy
    return execute(m, d, *plan), plan, true_xy


# ------------------------------------------------------------------ classical planner
def classical_grasp(cloud, n_yaw=36):
    """Rule-based top-down grasp from a point cloud: for each yaw, the object's extent along the
    closing direction; pick the narrowest that fits, centred on the extent box."""
    if len(cloud) < 10:
        return None
    xy = cloud[:, :2]
    top = np.percentile(cloud[:, 2], 95)
    best = None
    for yaw in np.linspace(0, np.pi, n_yaw, endpoint=False):
        c = np.array([-np.sin(yaw), np.cos(yaw)])   # closing axis
        a = np.array([np.cos(yaw), np.sin(yaw)])    # palm axis
        pc, pa = xy @ c, xy @ a
        width = pc.max() - pc.min()
        if best is None or width < best[0]:
            centre = c * (pc.max() + pc.min()) / 2 + a * (pa.max() + pa.min()) / 2
            best = (width, centre, yaw)
    width, centre, yaw = best
    if width > MAX_OPEN - 0.01:
        return None
    return float(centre[0]), float(centre[1]), float(yaw), float(top)


# ------------------------------------------------------------------ learned scorer
GRID_C, GRID_A = 12, 5          # cells across the closing axis and along the palm axis
SPAN_C, SPAN_A = 0.06, 0.025    # half spans (m)


def grasp_features(cloud, gx, gy, yaw):
    """Height map of the cloud in the gripper frame: max height per cell, and which cells are seen."""
    c = np.array([-np.sin(yaw), np.cos(yaw)])
    a = np.array([np.cos(yaw), np.sin(yaw)])
    rel = cloud[:, :2] - [gx, gy]
    pc, pa = rel @ c, rel @ a
    ic = np.floor((pc + SPAN_C) / (2 * SPAN_C) * GRID_C).astype(int)
    ia = np.floor((pa + SPAN_A) / (2 * SPAN_A) * GRID_A).astype(int)
    ok = (ic >= 0) & (ic < GRID_C) & (ia >= 0) & (ia < GRID_A)
    hmap = np.zeros((GRID_C, GRID_A))
    seen = np.zeros((GRID_C, GRID_A))
    np.maximum.at(hmap, (ic[ok], ia[ok]), cloud[ok, 2])
    seen[ic[ok], ia[ok]] = 1
    top = np.percentile(cloud[:, 2], 95) if len(cloud) else 0
    return np.concatenate([hmap.ravel() / 0.1, seen.ravel(), [top / 0.1]])


def candidates(cloud, rng, n=None, grid=True):
    """Grasp candidates around the visible object: offsets of up to 3 cm, 12 yaw angles."""
    lo, hi = cloud[:, :2].min(0), cloud[:, :2].max(0)
    ctr = (lo + hi) / 2
    out = []
    if grid:
        for yaw in np.linspace(0, np.pi, 12, endpoint=False):
            for dx in np.linspace(-0.03, 0.03, 7):
                for dy in np.linspace(-0.03, 0.03, 7):
                    out.append((ctr[0] + dx, ctr[1] + dy, yaw))
    else:
        for _ in range(n):
            out.append((ctr[0] + rng.uniform(-0.03, 0.03), ctr[1] + rng.uniform(-0.03, 0.03), rng.uniform(0, np.pi)))
    return out


def learned_grasp_fn(model):
    def fn(cloud):
        if len(cloud) < 10:
            return None
        cands = candidates(cloud, None)
        X = np.array([grasp_features(cloud, *g) for g in cands])
        p = model.predict_proba(X)[:, 1]
        g = cands[int(np.argmax(p))]
        return g[0], g[1], g[2], float(np.percentile(cloud[:, 2], 95))
    return fn
