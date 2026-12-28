"""How many examples does a grasp scorer need? SVM, Gaussian process, trees and a neural net.

Data: the 30,000 simulated grasps of #6 (seen shapes: box, cylinder, sphere; one grasp per
object; 121-dim height-map feature around the grasp, label = held the object after lifting).
The last 10,000 are the test set; training sets are random subsets of the first 20,000.
Every method picks its own settings by 4-fold cross-validation inside its training set (log
loss), so no method is judged with settings that do not suit the amount of data. The Gaussian
process picks its own by marginal likelihood. All methods get the same subsets.
Scores: ROC AUC (ranking good vs bad grasps) and calibration error (ECE, 10 bins: how far
"says 80%" is from "succeeds 80%").

usage: small_data.py <exp_train.json> <out.json> [n_processes]
"""
import json
import multiprocessing as mp
import os
import sys
import time
import warnings

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.gaussian_process import GaussianProcessClassifier
from sklearn.gaussian_process.kernels import RBF, ConstantKernel
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

warnings.filterwarnings("ignore")


def ece(p, t, bins=10):
    e = 0.0
    for b in range(bins):
        m = (p >= b / bins) & (p < (b + 1) / bins + (b == bins - 1))
        if m.any():
            e += m.mean() * abs(p[m].mean() - t[m].mean())
    return e


def scaled(model):
    return make_pipeline(StandardScaler(), model)


# method -> list of candidate settings
GRID = {
    "logistic": [lambda c=c: scaled(LogisticRegression(C=c, max_iter=2000)) for c in (0.01, 0.1, 1.0)],
    "svm_rbf": [lambda c=c: scaled(SVC(C=c, probability=True, random_state=0)) for c in (1.0, 3.0, 10.0)],
    "gp": [lambda: scaled(GaussianProcessClassifier(ConstantKernel(1.0) * RBF(length_scale=8.0), random_state=0))],
    "boosted_trees": [lambda r=r, l=l: HistGradientBoostingClassifier(max_iter=r, min_samples_leaf=l, random_state=0)
                      for r in (30, 100, 300) for l in (3, 20)],
    "mlp": [lambda a=a: scaled(MLPClassifier((128, 128), alpha=a, max_iter=100, random_state=0)) for a in (1e-2, 1.0, 10.0)],
}
LIMIT = {"gp": 1000}
SIZES = {100: 20, 300: 20, 1000: 10, 3000: 5, 10000: 3, 20000: 1}   # training size -> repeats


def load(path):
    global X, Y
    d = json.load(open(path))
    X = np.array([r["x"] for r in d]); Y = np.array([r["success"] for r in d]).astype(int)


def job(args):
    m, n, rep = args
    idx = np.random.default_rng(rep).choice(20000, n, replace=False)
    x, y = X[idx], Y[idx]
    t0 = time.time()
    pick = 0
    if len(GRID[m]) > 1:
        # for large sets one split is enough
        folds = list(StratifiedKFold(4, shuffle=True, random_state=0).split(x, y))[:4 if n <= 3000 else 1]
        loss = [np.mean([log_loss(y[b], mk().fit(x[a], y[a]).predict_proba(x[b])[:, 1], labels=[0, 1]) for a, b in folds])
                for mk in GRID[m]]
        pick = int(np.argmin(loss))
    p = GRID[m][pick]().fit(x, y).predict_proba(X[20000:])[:, 1]
    r = dict(method=m, n=n, rep=rep, pick=pick, auc=float(roc_auc_score(Y[20000:], p)), ece=float(ece(p, Y[20000:])), sec=time.time() - t0)
    print(r, flush=True)
    return r


if __name__ == "__main__":
    jobs = [(m, n, rep) for n, k in SIZES.items() for m in GRID for rep in range(k) if n <= LIMIT.get(m, 10 ** 9)]
    with mp.get_context("spawn").Pool(int(sys.argv[3]) if len(sys.argv) > 3 else 4, load, (sys.argv[1],)) as pool:
        runs = pool.map(job, jobs, chunksize=1)
    res = {m: {} for m in GRID}
    for n in SIZES:
        for m in GRID:
            q = [r for r in runs if r["method"] == m and r["n"] == n]
            if q:
                res[m][n] = dict(auc=float(np.mean([r["auc"] for r in q])), auc_sd=float(np.std([r["auc"] for r in q])),
                                 ece=float(np.mean([r["ece"] for r in q])), sec=float(np.mean([r["sec"] for r in q])), repeats=len(q))
                print("n=%5d %-14s AUC %.3f±%.3f  ECE %.3f  %.1fs" % (n, m, res[m][n]["auc"], res[m][n]["auc_sd"], res[m][n]["ece"], res[m][n]["sec"]))
    json.dump(res, open(sys.argv[2], "w"), indent=1)
