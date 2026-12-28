import json
import sys

import numpy as np

out = sys.argv[1]
p = np.load(f"{out}/points.npy")
meta = json.load(open(f"{out}/meta.json"))
objs = json.load(open(f"{out}/objects.json"))
names = meta["methods"]
print("frames", len(np.unique(p[:, 0])), "sec/frame (sgbm, da)", np.round(meta["sec_per_frame"], 2), "threads", meta["threads"])
bins = [(1, 10), (10, 20), (20, 40), (40, 80)]


def stats(t, e):
    ok = e > 0
    t2, e2 = t[ok], e[ok]
    err = np.abs(e2 - t2)
    return ok.mean(), np.median(err), np.median(err / t2), np.percentile(err, 90), np.median(e2 / t2), (err / t2 < 0.1).mean()


print("\n== per LiDAR pixel: coverage, median |err| m, median rel, p90 |err| m, median ratio, share within 10%")
for mi, name in enumerate(names):
    q = p[p[:, 1] == mi]
    if name == "da_mono_zoom2x":
        continue
    for lo, hi in bins:
        s = q[(q[:, 2] >= lo) & (q[:, 2] < hi)]
        c, med, rel, p90, ratio, w10 = stats(s[:, 2], s[:, 3])
        print(f"{name:10s} {lo:2d}-{hi:2d} m n={len(s):8d} cov {c:.2f} med {med:5.2f} rel {rel:.3f} p90 {p90:6.2f} ratio {ratio:.3f} within10% {w10:.2f}")
    c, med, rel, p90, ratio, w10 = stats(q[:, 2], q[:, 3])
    print(f"{name:10s} all     cov {c:.2f} med {med:5.2f} rel {rel:.3f} p90 {p90:6.2f} ratio {ratio:.3f} within10% {w10:.2f} (counting unmeasured pixels as misses: {w10 * c:.2f})")

print("\n== zoom 2x (same pixels: central crop)")
z = p[p[:, 1] == 2]
d = p[p[:, 1] == 1]
# rows are aligned per frame (same LiDAR pixel order) -> mask the central-crop pixels via zoom>0
mask = z[:, 3] > 0
for label, e in [("da_mono (original image)", d[mask, 3]), ("da_mono zoom2x", z[mask, 3]), ("zoom2x * 2", z[mask, 3] * 2)]:
    t = z[mask, 2]
    c, med, rel, p90, ratio, w10 = stats(t, e)
    print(f"{label:26s} med {med:5.2f} rel {rel:.3f} ratio {ratio:.3f} within10% {w10:.2f}")
s = p[p[:, 1] == 0]
c, med, rel, p90, ratio, w10 = stats(s[mask, 2], s[mask, 3])
print(f"{'sgbm (same pixels)':26s} med {med:5.2f} rel {rel:.3f} ratio {ratio:.3f} within10% {w10:.2f} cov {c:.2f}")

print("\n== objects (median depth in the central half of YOLO boxes), n =", len(objs))
from collections import Counter
print(Counter(o["label"] for o in objs))
for lo, hi in [(0, 15), (15, 30), (30, 80)]:
    sel = [o for o in objs if lo <= o["true"] < hi and o["label"] in ("car", "truck")]
    row = f"cars {lo:2d}-{hi:2d} m n={len(sel):4d}"
    for name in ("sgbm", "da_mono"):
        e = np.array([abs(o[name] - o["true"]) for o in sel if o[name]])
        r = np.array([abs(o[name] - o["true"]) / o["true"] for o in sel if o[name]])
        miss = sum(1 for o in sel if not o[name])
        row += f" | {name} med {np.median(e):.2f} m p90 {np.percentile(e, 90):.2f} m rel {np.median(r):.3f} worst {e.max():.1f} miss {miss}"
    print(row)
people = [o for o in objs if o["label"] in ("person", "bicycle")]
for name in ("sgbm", "da_mono"):
    e = np.array([abs(o[name] - o["true"]) for o in people if o[name]])
    if len(e):
        print("people", name, len(e), "med", np.median(e).round(2), "max", e.max().round(2))

print("\n== cars whose box touches the left or right edge of the image vs the rest")
cars = [o for o in objs if o["label"] in ("car", "truck")]
edge = [o["box"][0] <= 2 or o["box"][2] >= 1223 for o in cars]  # images are 1226 px wide
for label, sel in [("edge", [o for o, e in zip(cars, edge) if e]), ("rest", [o for o, e in zip(cars, edge) if not e])]:
    row = f"{label:9s} n={len(sel)}"
    for name in ("sgbm", "da_mono"):
        r = np.array([abs(o[name] - o["true"]) / o["true"] if o[name] else np.inf for o in sel])
        row += f" | {name} over 10% {(r >= 0.1).sum()} ({(r >= 0.1).mean():.0%}) miss {np.isinf(r).sum()}"
    print(row)
