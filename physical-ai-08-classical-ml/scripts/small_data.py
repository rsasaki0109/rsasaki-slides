"""How many examples does a grasp scorer need? Classical vs boosted trees vs neural net.

Data: the 30,000 simulated grasps of #6 (seen shapes: box, cylinder, sphere; one
grasp per object; 121-dim height-map feature around the planned grasp, label = held
the object after lifting). Last 10,000 are the test set; training sets are random
subsets of the first 20,000 (5 repeats each).
Scores: ROC AUC (ranking good vs bad grasps), and calibration error (ECE, 10 bins:
how far "says 80%" is from "succeeds 80%").

usage: small_data.py <exp_train.json> <out.json>
"""
import json
import sys
import time
import warnings

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.gaussian_process import GaussianProcessClassifier
from sklearn.gaussian_process.kernels import RBF, ConstantKernel
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

warnings.filterwarnings("ignore")
d = json.load(open(sys.argv[1]))
X = np.array([r["x"] for r in d]); y = np.array([r["success"] for r in d]).astype(int)
Xtr_all, ytr_all, Xte, yte = X[:20000], y[:20000], X[20000:], y[20000:]
print("positive rate", y.mean(), "dims", X.shape[1])


def ece(p, t, bins=10):
    e = 0.0
    for b in range(bins):
        m = (p >= b / bins) & (p < (b + 1) / bins + (b == bins - 1))
        if m.any():
            e += m.mean() * abs(p[m].mean() - t[m].mean())
    return e


MODELS = {
    "logistic": lambda: make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=2000)),
    "svm_rbf": lambda: make_pipeline(StandardScaler(), SVC(C=3.0, gamma="scale", probability=True, random_state=0)),
    "gp": lambda: make_pipeline(StandardScaler(), GaussianProcessClassifier(
        ConstantKernel(1.0) * RBF(length_scale=8.0), random_state=0)),
    # default leaf size (20) cannot split at all on 30 examples; shrink it for small sets
    "boosted_trees": lambda: HistGradientBoostingClassifier(max_iter=300, learning_rate=0.1, random_state=0),
    "mlp": lambda: make_pipeline(StandardScaler(), MLPClassifier((128, 128), max_iter=500, early_stopping=True,
                                                                 random_state=0)),
}
LIMIT = {"gp": 1000, "svm_rbf": 10000}
SIZES = [30, 100, 300, 1000, 3000, 10000, 20000]
res = {m: {} for m in MODELS}
for n in SIZES:
    for m, mk in MODELS.items():
        if n > LIMIT.get(m, 10 ** 9):
            continue
        aucs, eces, secs = [], [], []
        for rep in range(5 if n < 20000 else 1):
            rng = np.random.default_rng(rep)
            idx = rng.choice(20000, n, replace=False)
            if ytr_all[idx].min() == ytr_all[idx].max():
                continue
            t0 = time.time()
            model = mk()
            if m == "boosted_trees":
                model.set_params(min_samples_leaf=max(3, min(20, n // 15)))
            if m == "mlp" and n < 100:
                model.set_params(mlpclassifier__early_stopping=False)
            model.fit(Xtr_all[idx], ytr_all[idx])
            p = model.predict_proba(Xte)[:, 1]
            secs.append(time.time() - t0)
            aucs.append(roc_auc_score(yte, p)); eces.append(ece(p, yte))
        res[m][n] = dict(auc=float(np.mean(aucs)), auc_sd=float(np.std(aucs)), ece=float(np.mean(eces)),
                         sec=float(np.mean(secs)))
        print("n=%5d %-14s AUC %.3f±%.3f  ECE %.3f  %.1fs" % (n, m, np.mean(aucs), np.std(aucs), np.mean(eces),
                                                            np.mean(secs)), flush=True)
json.dump(res, open(sys.argv[2], "w"), indent=1)
