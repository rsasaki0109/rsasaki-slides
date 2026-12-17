"""APE / end-point / KITTI drift for every run in dist/, median per tool and sequence."""
import glob, sys, json
import numpy as np
from evo.tools import file_interface
from evo.core import sync
sys.path.insert(0, '/home/user/work/loc')
GT = {'05': '/home/user/work/loc/gt_tum.txt', '07': '/home/user/work/loc07/gt_tum.txt'}

def trel(g, e, lengths=range(100, 801, 100), step=10):
    P = np.array(g.poses_se3); Q = np.array(e.poses_se3)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, :3, 3], axis=0), axis=1))]
    errs = []
    for i in range(0, len(P), step):
        for L in lengths:
            j = np.searchsorted(d, d[i] + L)
            if j >= len(P): continue
            dg = np.linalg.inv(P[i]) @ P[j]; de = np.linalg.inv(Q[i]) @ Q[j]
            E = np.linalg.inv(dg) @ de
            errs.append(np.linalg.norm(E[:3, 3]) / L)
    return 100 * np.mean(errs)

res = {}
for run in sorted(glob.glob('/home/user/work/dist/*_0[57]_v*/')):
    name = run.rstrip('/').split('/')[-1]; tool, seq, v = name.split('_')
    f = glob.glob(run + '*_tum.txt') + glob.glob(run + '*/*_tum.txt')
    if not f: continue
    gt = file_interface.read_tum_trajectory_file(GT[seq]); t = file_interface.read_tum_trajectory_file(f[0])
    g, e = sync.associate_trajectories(gt, t, max_diff=0.02)
    tr = trel(g, e)
    e.align(g)
    d = np.linalg.norm(e.positions_xyz - g.positions_xyz, axis=1)
    r = dict(ape=float(np.sqrt((d ** 2).mean())), end=float(d[-1]), drift=float(tr))
    res.setdefault((tool, seq), []).append(r)
    print(f'{name:16s} ape {r["ape"]:.2f} end {r["end"]:.2f} drift {r["drift"]:.3f}')
print()
out = {}
for (tool, seq), rs in sorted(res.items()):
    m = {k: float(np.median([r[k] for r in rs])) for k in rs[0]}
    out[f'{tool}_{seq}'] = dict(median=m, runs=rs)
    print(f'{tool:5s} {seq}  n={len(rs)}  median ape {m["ape"]:.2f}  end {m["end"]:.2f}  drift {m["drift"]:.3f}  '
          f'range ape {min(r["ape"] for r in rs):.2f}-{max(r["ape"] for r in rs):.2f} end {min(r["end"] for r in rs):.2f}-{max(r["end"] for r in rs):.2f}')
json.dump(out, open('/home/user/work/dist/scores_dist.json', 'w'), indent=1)
