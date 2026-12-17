"""Table-top scenes with four coloured objects, rendered in MuJoCo, plus language queries.

Each scene: 4 objects (box / cylinder / ball / capsule, 5 colours, sizes vary), random places
on a 30 x 30 cm table area. Rendered from the robot's camera (front, looking down 45 deg) with
a per-object segmentation mask (ground truth masks; #6 showed depth segmentation works).

Query types (the target is always the only object that fits):
  colour        "the red object"
  shape         "the ball"
  colour+shape  "the red box" with both a red non-box and a non-red box present
  left/right    "the leftmost object" / "the rightmost object" (as seen by the robot)
  near/far      "the object closest to the robot" / "farthest from the robot"
  size          "the biggest object" / "the smallest object"

usage: MUJOCO_GL=egl scenes.py <n_scenes> <out.npz>
"""
import sys

import mujoco
import numpy as np

SHAPES = ["box", "cylinder", "ball", "capsule"]
COLOURS = {"red": [0.85, 0.12, 0.12], "green": [0.15, 0.65, 0.2], "blue": [0.15, 0.3, 0.85],
           "yellow": [0.95, 0.8, 0.1], "white": [0.95, 0.95, 0.95]}
W = H = 448


def geom(shape, s, rgb):
    c = f'rgba="{rgb[0]} {rgb[1]} {rgb[2]} 1"'
    if shape == "box":
        return s, f'<geom type="box" size="{s} {s * 0.8} {s}" {c}/>'
    if shape == "cylinder":
        return s * 1.3, f'<geom type="cylinder" size="{s * 0.8} {s * 1.3}" {c}/>'
    if shape == "ball":
        return s, f'<geom type="sphere" size="{s}" {c}/>'
    return s * 0.7, f'<geom type="capsule" size="{s * 0.7} {s * 1.2}" euler="0 90 0" {c}/>'


def volume(shape, s):
    return {"box": 8 * s * s * 0.8 * s, "cylinder": np.pi * (0.8 * s) ** 2 * 2.6 * s, "ball": 4 / 3 * np.pi * s ** 3,
            "capsule": np.pi * (0.7 * s) ** 2 * 2.4 * s + 4 / 3 * np.pi * (0.7 * s) ** 3}[shape]


def make_scene(rng):
    while True:
        objs = []
        for _ in range(4):
            sh = SHAPES[rng.integers(4)]; col = list(COLOURS)[rng.integers(5)]
            objs.append(dict(shape=sh, colour=col, size=float(rng.uniform(0.018, 0.04))))
        # positions: 4 of 9 grid cells (10 cm apart) + jitter, so objects never overlap
        cells = rng.choice(9, 4, replace=False)
        for o, c in zip(objs, cells):
            o["x"] = float((c % 3 - 1) * 0.11 + rng.uniform(-0.015, 0.015))
            o["y"] = float((c // 3 - 1) * 0.11 + rng.uniform(-0.015, 0.015))
            o["vol"] = float(volume(o["shape"], o["size"]))
        if len({(o["shape"], o["colour"]) for o in objs}) == 4:
            return objs


def render(objs):
    bodies = ""
    for i, o in enumerate(objs):
        z, g = geom(o["shape"], o["size"], COLOURS[o["colour"]])
        bodies += f'<body name="o{i}" pos="{o["x"]} {o["y"]} {z}" euler="0 0 {np.rad2deg(o.get("yaw", 0))}">{g}</body>'
    xml = f"""<mujoco><visual><headlight ambient="0.45 0.45 0.45" diffuse="0.6 0.6 0.6"/></visual>
    <worldbody><geom name="table" type="plane" size="1 1 0.01" rgba="0.55 0.45 0.35 1"/>{bodies}</worldbody></mujoco>"""
    m = mujoco.MjModel.from_xml_string(xml)
    d = mujoco.MjData(m)
    mujoco.mj_forward(m, d)
    r = mujoco.Renderer(m, H, W)
    cam = mujoco.MjvCamera()
    cam.lookat[:] = [0, 0.0, 0.0]
    cam.distance, cam.azimuth, cam.elevation = 0.62, 90, -45   # robot stands at -y looking toward +y
    r.update_scene(d, cam)
    rgb = r.render().copy()
    r.enable_segmentation_rendering()
    r.update_scene(d, cam)
    seg = r.render()[..., 0].copy()
    # geom id -> object index (geom 0 is the table)
    mask = np.full(seg.shape, -1, np.int8)
    for i in range(len(objs)):
        gid = m.body(f"o{i}").geomadr[0]
        mask[seg == gid] = i
    r.close()
    return rgb, mask


def queries(objs, rng):
    """Yields (type, text, target index)."""
    out = []
    cols = [o["colour"] for o in objs]; shs = [o["shape"] for o in objs]
    for i, o in enumerate(objs):
        if cols.count(o["colour"]) == 1:
            out.append(("colour", f"the {o['colour']} object", i))
        if shs.count(o["shape"]) == 1:
            out.append(("shape", f"the {o['shape']}", i))
        if cols.count(o["colour"]) > 1 and shs.count(o["shape"]) > 1:
            out.append(("colour+shape", f"the {o['colour']} {o['shape']}", i))
    xs = [o["x"] for o in objs]; ys = [o["y"] for o in objs]; vs = [o["vol"] for o in objs]

    def clear(vals, k, gap):
        s = sorted(vals)
        return (s[1] - s[0] > gap) if k == 0 else (s[-1] - s[-2] > gap)
    # robot looks along +y; its left is -x
    if clear(xs, 0, 0.03): out.append(("left/right", "the leftmost object", int(np.argmin(xs))))
    if clear(xs, 1, 0.03): out.append(("left/right", "the rightmost object", int(np.argmax(xs))))
    if clear(ys, 0, 0.03): out.append(("near/far", "the object closest to the robot", int(np.argmin(ys))))
    if clear(ys, 1, 0.03): out.append(("near/far", "the object farthest from the robot", int(np.argmax(ys))))
    if sorted(vs)[-1] > 1.5 * sorted(vs)[-2]: out.append(("size", "the biggest object", int(np.argmax(vs))))
    if sorted(vs)[1] > 1.5 * sorted(vs)[0]: out.append(("size", "the smallest object", int(np.argmin(vs))))
    return out


if __name__ == "__main__":
    n, path = int(sys.argv[1]), sys.argv[2]
    rng = np.random.default_rng(0)
    rgbs, masks, scenes = [], [], []
    for k in range(n):
        objs = make_scene(rng)
        for o in objs:
            o["yaw"] = float(rng.uniform(0, np.pi))
        rgb, mask = render(objs)
        rgbs.append(rgb); masks.append(mask); scenes.append(dict(objs=objs, queries=queries(objs, rng)))
    import json
    np.savez_compressed(path, rgb=np.array(rgbs), mask=np.array(masks), scenes=json.dumps(scenes))
    print("scenes", n, "queries", sum(len(s["queries"]) for s in scenes))
