"""Write one lidar_slam config per injected mounting / clock error into the current directory."""
import copy
import os
import yaml
from scipy.spatial.transform import Rotation as R

HERE = os.path.dirname(os.path.abspath(__file__))
base = yaml.safe_load(open(os.path.join(HERE, 'lidarslam_kitti.yaml')))
KEY = 'extrinsic_lidar2base_quat_xyzw_xyz'

V = {'base': {}}
for d in (1, 2, 5):                      # heading [deg], + is to the left
    for s in (1, -1): V[f'yaw{s * d}'] = {'rot': ('z', s * d)}
for d in (1, 2):                         # pitch [deg], + is nose down
    for s in (1, -1): V[f'pitch{s * d}'] = {'rot': ('y', s * d)}
for s in (1, -1): V[f'roll{s}'] = {'rot': ('x', s)}
for t in (0.3, 1.0, -1.0): V[f'tx{t}'] = {'t': (0, t)}   # forward [m]
for t in (1.0, -1.0): V[f'ty{t}'] = {'t': (1, t)}        # left [m]
for t in (0.3, -0.3, 1.0, -1.0): V[f'tz{t}'] = {'t': (2, t)}  # up [m]
for dt in (0.05, 0.1, -0.1, 0.2, -0.2, 0.5, -0.5, 1.0, -1.0): V[f'dt{dt}'] = {'dt': dt}  # LiDAR clock [s]

for name, v in V.items():
    p = copy.deepcopy(base)
    e = p[KEY]
    if 'rot' in v:
        axis, deg = v['rot']
        e[:4] = [float(x) for x in (R.from_euler(axis, deg, degrees=True) * R.from_quat(e[:4])).as_quat()]
    if 't' in v:
        i, t = v['t']
        e[4 + i] += t
    if 'dt' in v:
        p['lidar_timestamps.offset_seconds'] = v['dt']
    yaml.safe_dump(p, open(f'{name}.yaml', 'w'))
print(' '.join(V))
