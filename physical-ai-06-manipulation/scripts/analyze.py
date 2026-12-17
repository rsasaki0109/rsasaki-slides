"""Summaries of experiments.py output, as used on the slides.

usage: analyze.py exp.json
"""
import collections
import json
import sys

import numpy as np

d = json.load(open(sys.argv[1]))
T = d["trials"]
SEEN = ("box", "cylinder", "sphere")


def pct(xs):
    return f"{100 * np.mean(xs):5.1f}% (n={len(xs)})"


print("== tolerance: success vs offset, by clearance (gap between finger and object per side)")
g = collections.defaultdict(list)
for t in T:
    if t["kind"] == "tolerance":
        cb = "<1cm" if t["clearance"] < 0.01 else "1-2cm" if t["clearance"] < 0.02 else ">=2cm"
        g[(cb, t["offset"])].append(t["success"])
for cb in ("<1cm", "1-2cm", ">=2cm"):
    print(cb, "  ".join(f"{int(o * 1000)}mm:{100 * np.mean(g[(cb, o)]):.0f}" for o in sorted({k[1] for k in g})))

print("\n== perception errors (rule-based planner)")
g = collections.defaultdict(list)
for t in T:
    if t["kind"] == "perception":
        c = tuple(t["cond"])
        g[(c, "seen" if t["family"] in SEEN else "unseen")].append(t["success"])
        g[(c, "all")].append(t["success"])
        g[(c, t["family"])].append(t["success"])
for c in sorted({k[0] for k in g}, key=lambda c: (c[0], c[1])):
    print(f"{c[0]:6s} {c[1]:+.3f}  all {pct(g[(c, 'all')])}  seen {pct(g[(c, 'seen')])}  unseen {pct(g[(c, 'unseen')])}")
ce = [t["centre_err"] for t in T if t["kind"] == "perception" and t["cond"][0] == "none" and t["centre_err"] is not None]
print("rule-based grasp centre vs true object centre (clean camera): median %.1f mm, p90 %.1f mm" % (1000 * np.median(ce), 1000 * np.percentile(ce, 90)))

print("\n== grip force and the invisible physics (seen shapes, clean camera)")
for gf in (2.0, 5.0, 15.0):
    P = [t for t in T if t["kind"] == "physics" and t["grip"] == gf]
    r = np.array([t["mu"] * 2 * gf / (t["mass"] * 9.81) for t in P])
    s = np.array([t["success"] for t in P])
    lo = r < 1
    print(f"grip {gf:4.1f} N: success {pct(s)};  friction*grip < weight: {lo.sum()} objects, success {100 * s[lo].mean() if lo.any() else float('nan'):.0f}%;"
          f"  >=1.5x weight: success {100 * s[r >= 1.5].mean():.0f}%")

print("\n== learned grasp scorer vs rule-based (train: box/cylinder/sphere only), positive rate %.2f" % d["train_positive_rate"])
g = collections.defaultdict(list)
for r in d["learned"]:
    for key in (r["family"], "seen" if r["family"] in SEEN else "unseen"):
        g[(r["n_train"], r["noise"], key, "learned")].append(r["learned"])
        g[(r["n_train"], r["noise"], key, "rule")].append(r["classical"])
for n in sorted({k[0] for k in g}):
    for noise in (0.002, 0.01):
        row = "  ".join(f"{fam}: L {100 * np.mean(g[(n, noise, fam, 'learned')]):.0f} / R {100 * np.mean(g[(n, noise, fam, 'rule')]):.0f}"
                        for fam in ("seen", "unseen", "box", "cylinder", "sphere", "capsule", "ellipsoid", "lshape"))
        print(f"n={n:5d} noise {noise * 1000:.0f}mm  {row}")
