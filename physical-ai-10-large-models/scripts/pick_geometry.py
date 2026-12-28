"""Rule for the place and size words, shared by pick.py (true values) and measured.py."""
import numpy as np


def geometry(objs, text):
    xs = [o["x"] for o in objs]; ys = [o["y"] for o in objs]; vs = [o["vol"] for o in objs]
    if "leftmost" in text: return int(np.argmin(xs))
    if "rightmost" in text: return int(np.argmax(xs))
    if "closest" in text: return int(np.argmin(ys))
    if "farthest" in text: return int(np.argmax(ys))
    if "biggest" in text: return int(np.argmax(vs))
    if "smallest" in text: return int(np.argmin(vs))
    return None
