import yaml, sys, numpy as np
from scipy.spatial.transform import Rotation as R
base = yaml.safe_load(open('lidarslam_kitti.yaml'))
q = base['extrinsic_lidar2base_quat_xyzw_xyz']
V = {'base': {}}
for d in (0.5, 1, 2, 5): V[f'yaw{d}'] = {'rot': ('z', d)}
for d in (0.5, 1, 2): V[f'pitch{d}'] = {'rot': ('y', d)}
V['roll1'] = {'rot': ('x', 1)}
for t in (0.1, 0.3, 1.0): V[f'tx{t}'] = {'t': (0, t)}
V['tz0.3'] = {'t': (2, 0.3)}
for dt in (0.01, 0.02, 0.05, 0.1, -0.05): V[f'dt{dt}'] = {'dt': dt}
for name, v in V.items():
    p = dict(base); e = list(q)
    if 'rot' in v:
        ax, deg = v['rot']
        r = R.from_euler(ax, deg, degrees=True) * R.from_quat(e[:4])
        e[:4] = [float(x) for x in r.as_quat()]
    if 't' in v:
        i, t = v['t']; e[4 + i] += t
    p['extrinsic_lidar2base_quat_xyzw_xyz'] = e
    if 'dt' in v: p['lidar_timestamps.offset_seconds'] = v['dt']
    yaml.safe_dump(p, open(f'{name}.yaml', 'w'))
print(' '.join(V))
