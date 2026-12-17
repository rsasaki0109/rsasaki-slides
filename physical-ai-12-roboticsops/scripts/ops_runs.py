"""Regression-test material: run lidar_slam's odometry on KITTI 05 many times.

Variants (from one base parameter file):
  repeat      the same settings, 3 runs, 1 thread         -> is the result reproducible?
  threads4    the same settings, 3 runs, 4 threads        -> does parallelism change it?
  harmless    small changes that "should not matter": voxel 0.9 / 1.1 m, matching distance
              0.45 / 0.55 m, at most 50 iterations, ignore points closer than 1.5 m
For each run: APE RMSE and max (vs OXTS, after alignment), KITTI drift t_rel, wall time.

VARIANTS=name,name,... runs only those (used to check the "harmless" changes on KITTI 07).

usage: ops_runs.py <base.yaml> <bag> <out_dir> <evaluate.py> <python with lidarslam> <python with evo>
"""
import copy
import json
import os
import subprocess
import sys
import time

import yaml

base_path, bag, out, evaluate, py_slam, py_evo = sys.argv[1:7]
os.makedirs(out, exist_ok=True)
base = yaml.safe_load(open(base_path))
V = []
for i in range(3):
    V.append((f"repeat{i}", {}))
for i in range(3):
    V.append((f"threads4_{i}", dict(max_num_threads=4)))
V += [("voxel0.9", dict(voxel_size=0.9)), ("voxel1.1", dict(voxel_size=1.1)),
      ("corr0.45", dict(max_correspondence_distance=0.45)), ("corr0.55", dict(max_correspondence_distance=0.55)),
      ("iter50", dict(max_iterations=50)), ("minrange1.5", dict(min_range=1.5))]
if os.environ.get("VARIANTS"):
    keep = os.environ["VARIANTS"].split(",")
    V = [v for v in V if v[0] in keep]
res = {}
for name, ch in V:
    p = copy.deepcopy(base); p.update(ch)
    yp = os.path.join(out, name + ".yaml"); yaml.safe_dump(p, open(yp, "w"))
    run = os.path.join(out, "run_" + name)
    t0 = time.time()
    subprocess.run([py_slam, "-m", "lidarslam", "odometry", bag, "--params", yp, "--out", run,
                    "--lidar-topic", "/kitti/velo", "--imu-topic", "/kitti/imu"],
                   stdout=open(os.path.join(out, "log_" + name + ".txt"), "w"), stderr=subprocess.STDOUT, check=True)
    wall = time.time() - t0
    ev = subprocess.run([py_evo, evaluate, f"ops_{name}={run}/odometry_tum.txt"], capture_output=True, text=True,
                        cwd=out).stdout
    res[name] = dict(change=ch, wall_s=wall, eval=ev.strip().splitlines()[-3:])
    print(name, "%.0fs" % wall, ev.strip().replace("\n", " | ")[-300:], flush=True)
json.dump(res, open(os.path.join(out, "ops_runs.json"), "w"), indent=1)
