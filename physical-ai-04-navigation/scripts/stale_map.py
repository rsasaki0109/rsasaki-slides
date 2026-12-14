"""Does the map from the first drive still match on the revisit?

KITTI 05 passes some streets twice. Map A = scans from the first pass, B = the
revisit. For every obstacle cell of A (seen in >= 2 first-pass scans) near a
revisited stretch, ask the revisit scans: is the cell now seen through (a beam in
that direction ends >= 1 m behind it)? Those obstacles are gone. Symmetric for B.

usage: stale_map.py <map.npz> <raw_dir> <poses_05.txt>
"""
import glob
import os
import sys

import numpy as np

m = np.load(sys.argv[1]); raw = sys.argv[2]
P = np.loadtxt(sys.argv[3]).reshape(-1, 3, 4)
ij, fr, lo, res, shape, route = m["ij"], m["frame"], m["lo"], float(m["res"]), m["shape"], m["route"]
frames = np.arange(0, len(P), 10)
pos = route[frames]
# revisit pairs: frame a and a much later frame b within 4 m
pairs = []
for ai, a in enumerate(frames):
    dd = np.linalg.norm(pos - pos[ai], axis=1)
    later = np.where((frames > a + 400) & (dd < 4.0))[0]
    if len(later):
        pairs.append((a, frames[later[0]]))
first = sorted(set(a for a, _ in pairs)); second = sorted(set(b for _, b in pairs))
print("revisited first-pass scans", len(first), "revisit scans", len(second))
cell = ij[:, 0] * shape[1] + ij[:, 1]


def occupied(scan_set, min_scans=2):
    sel = np.isin(fr, scan_set)
    u = np.unique(np.stack([cell[sel], fr[sel]], 1), axis=0)
    c = np.bincount(u[:, 0], minlength=shape[0] * shape[1])
    return np.where(c >= min_scans)[0]


def seen_through(cells, scan_set, nbins=720):
    """cells (linear idx) -> bool: some scan of scan_set has a beam passing >= 1 m behind it."""
    xy = (np.stack([cells // shape[1], cells % shape[1]], 1) + 0.5) * res + lo
    through = np.zeros(len(cells), bool)
    observed = np.zeros(len(cells), bool)
    for k in scan_set:
        sel = fr == k
        o = route[k]
        pts = (ij[sel] + 0.5) * res + lo
        ang = np.arctan2(pts[:, 1] - o[1], pts[:, 0] - o[0])
        rng = np.linalg.norm(pts - o, axis=1)
        b = ((ang + np.pi) / (2 * np.pi) * nbins).astype(int) % nbins
        far = np.full(nbins, 0.0)
        np.maximum.at(far, b, rng)  # farthest obstacle return per direction
        ca = np.arctan2(xy[:, 1] - o[1], xy[:, 0] - o[0])
        cr = np.linalg.norm(xy - o, axis=1)
        cb = ((ca + np.pi) / (2 * np.pi) * nbins).astype(int) % nbins
        near = (cr < 25) & (cr > 3)
        observed |= near
        # nearest return in that direction lies >= 1 m behind the cell -> the beam passed it
        nearest = np.full(nbins, np.inf)
        np.minimum.at(nearest, b, rng)
        through |= near & (nearest[cb] > cr + 1.0) & np.isfinite(nearest[cb])
    return through, observed


for label, src, dst in [("first-pass obstacles gone on the revisit", first, second),
                        ("revisit obstacles not there on the first pass", second, first)]:
    cells = occupied(src)
    xy = (np.stack([cells // shape[1], cells % shape[1]], 1) + 0.5) * res + lo
    dmin = np.min(np.linalg.norm(xy[:, None, :] - route[dst][None, :, :], axis=2), axis=1)
    cells = cells[dmin < 15]
    th, ob = seen_through(cells, dst)
    print(f"{label}: {th[ob].mean():.3f} of {ob.sum()} observed cells ({ob.sum() * res * res:.0f} m2)")
np.save("pairs.npy", np.array(pairs))
