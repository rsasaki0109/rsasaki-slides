"""Same robot, different numbers: how the test protocol changes a reported success rate.

Uses the recorded grasp trials of #6 (exp_result.json): no new simulation.
  A. which objects are in the test set (learned grasp scorer, 1 cm depth noise)
  B. how many trials: resample k trials from the 900 recorded ones, many times
  C. "best of several runs": report the best of m runs of 10 trials
  D. comparing two methods with few trials: how often the worse one looks better
  E. zero failures: the 95% upper bound on the failure rate (exact binomial)

usage: protocol.py <#6 exp_result.json> <out.json>
"""
import json
import sys

import numpy as np
from scipy.stats import beta

d = json.load(open(sys.argv[1]))
out = {}
rng = np.random.default_rng(0)

# A. test set choice
L = [r for r in d["learned"] if r["n_train"] == 30000 and r["noise"] == 0.01]
fams = ["box", "cylinder", "sphere", "capsule", "ellipsoid", "lshape"]
rate = lambda rs, k: 100 * np.mean([r[k] for r in rs])
A = {}
sets = {"学習に使った形だけ": fams[:3], "全部の形": fams, "学習していない形だけ": fams[3:], "L 字だけ": ["lshape"],
        "楕円体だけ": ["ellipsoid"]}
for name, fs in sets.items():
    rs = [r for r in L if r["family"] in fs]
    A[name] = dict(learned=rate(rs, "learned"), rule=rate(rs, "classical"), n=len(rs))
    print("A %-12s learned %.0f%%  rule %.0f%%  (n=%d)" % (name, A[name]["learned"], A[name]["rule"], len(rs)))
out["test_set"] = A

# B. number of trials: rule-based, clean camera, all shapes (true rate ~ the 900-trial rate)
P = np.array([r["success"] for r in d["trials"] if r["kind"] == "perception" and r["cond"] == ["noise", 0.01]], float)
true = P.mean()
B = {"true": float(true)}
for k in [10, 20, 50, 100, 300]:
    m = np.array([rng.choice(P, k, replace=True).mean() for _ in range(20000)])
    lo, hi = np.percentile(m, [2.5, 97.5])
    B[k] = dict(lo=float(lo), hi=float(hi))
    print("B k=%3d  measured 95%% range %.0f%%-%.0f%%  (all 900: %.1f%%)" % (k, 100 * lo, 100 * hi, 100 * true))
out["n_trials"] = B

# C. best of m runs of 10
C = {}
for m_ in [1, 3, 5, 10]:
    best = np.array([max(rng.choice(P, 10).mean() for _ in range(m_)) for _ in range(5000)])
    C[m_] = dict(median=float(np.median(best)), p_100=float(np.mean(best == 1.0)))
    print("C best of %2d runs of 10: median %.0f%%, reports 100%% in %.0f%% of cases" % (m_, 100 * np.median(best), 100 * C[m_]["p_100"]))
out["best_of"] = C

# D. compare learned vs rule on unseen shapes (1 cm noise): true rates from the 450 recorded trials each
U = [r for r in L if r["family"] in fams[3:]]
pl, pr = np.mean([r["learned"] for r in U]), np.mean([r["classical"] for r in U])
D = {"learned": float(pl), "rule": float(pr)}
for k in [10, 20, 50, 100, 300]:
    a = rng.binomial(k, pl, 20000) / k; b = rng.binomial(k, pr, 20000) / k
    D[k] = dict(wrong=float(np.mean(b > a)), tie=float(np.mean(a == b)))
    print("D k=%3d each: rule looks better %.0f%%, tie %.0f%%" % (k, 100 * D[k]["wrong"], 100 * D[k]["tie"]))
out["compare"] = D

# E. zero failures in n tries: one-sided 95% upper bound (Clopper-Pearson)
E = {}
for n in [10, 20, 100, 300, 1000, 3000]:
    E[n] = float(1 - 0.05 ** (1 / n))
    print("E 0 failures in %4d: failure rate could still be up to %.2f%% (rule of three: %.2f%%)" % (n, 100 * E[n], 300 / n))
out["zero_fail"] = E
json.dump(out, open(sys.argv[2], "w"), ensure_ascii=False, indent=1)
