"""Room left on each side of a 1.8 m wide car along the driven route.

usage: lateral_clearance.py   (reads map.npz from build_map.py, writes lateral.npz)
"""
import numpy as np
m = np.load('map.npz')
# cells seen as obstacle in >= K different scans (drops trails of moving cars)
ij, fr, shape = m['ij'], m['frame'], m['shape']
u = np.unique(np.stack([ij[:, 0] * shape[1] + ij[:, 1], fr], 1), axis=0)
nscan = np.bincount(u[:, 0], minlength=shape[0] * shape[1]).reshape(shape)
np.save('nscan.npy', nscan)
lo, res, route = m['lo'], float(m['res']), m['route']
K = 3
occ = nscan >= K
seg = np.linalg.norm(np.diff(route, axis=0), axis=1)
s = np.concatenate([[0], np.cumsum(seg)])
idx = np.where(np.concatenate([[False], seg > 0.05]))[0]
steps = np.arange(0.0, 15.0, 0.05)
def ray(p, d):
    q = p[None] + steps[:, None] * d[None]
    ij = np.floor((q - lo) / res).astype(int)
    ok = (ij >= 0).all(1) & (ij[:, 0] < occ.shape[0]) & (ij[:, 1] < occ.shape[1])
    hit = np.zeros(len(steps), bool); hit[ok] = occ[ij[ok, 0], ij[ok, 1]]
    # ignore along-strip: sample +-0.5 m along heading too is overkill; single ray
    return steps[hit][0] if hit.any() else np.inf
L, R = [], []
for i in idx:
    a, b = route[max(i - 3, 0)], route[min(i + 3, len(route) - 1)]
    h = (b - a) / max(np.linalg.norm(b - a), 1e-6)
    left = np.array([-h[1], h[0]])
    L.append(ray(route[i], left)); R.append(ray(route[i], -left))
L, R = np.array(L), np.array(R)
width = L + R
HALF = 0.9  # half of a 1.8 m car
slack = np.minimum(L, R) - HALF  # room before the nearer side is touched
fin = np.isfinite(slack)
print('points', len(idx), 'finite', fin.mean().round(3))
print('free width (left+right) median %.1f m, p10 %.1f' % (np.median(width[np.isfinite(width)]), np.percentile(width[np.isfinite(width)], 10)))
print('nearer side distance from centre: p5 %.2f p10 %.2f p25 %.2f median %.2f' % tuple(np.percentile(np.minimum(L, R)[fin], [5, 10, 25, 50])))
print('slack (nearer side - 0.9 m): p5 %.2f p10 %.2f median %.2f' % tuple(np.percentile(slack[fin], [5, 10, 50])))
for t in [0.5, 1.0, 1.5, 2.0]:
    print(f'share of route with slack < {t} m: {(slack[fin] < t).mean():.2f}')
np.savez('lateral.npz', idx=idx, s=s[idx], L=L, R=R, slack=slack)
