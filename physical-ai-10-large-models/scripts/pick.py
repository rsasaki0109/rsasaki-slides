"""Which object does the instruction mean? CLIP (an open vision-language model) vs geometry.

For each query, every object is cut out of the camera image (mask box + margin) and:
  clip      CLIP scores each cut-out against "a photo of <query>"; the best one is picked
  geometry  classical: positions and sizes from the 3D points (here the scene's true
            values); only answers left/right, near/far and size words
  hybrid    words about where/how big -> geometry, words about what (colour, shape) -> clip
Chance is 1 in 4.

usage: pick.py <scenes.npz> <out.json> [model]
"""
import json
import sys
import time

import numpy as np
import torch
from PIL import Image
from transformers import CLIPModel, CLIPProcessor

d = np.load(sys.argv[1])
scenes = json.loads(str(d["scenes"]))
name = sys.argv[3] if len(sys.argv) > 3 else "openai/clip-vit-base-patch16"
torch.set_num_threads(4)
model = CLIPModel.from_pretrained(name).eval()
proc = CLIPProcessor.from_pretrained(name)
GEOM = {"left/right", "near/far", "size"}


def crops(k):
    rgb, mask = d["rgb"][k], d["mask"][k]
    out = []
    for i in range(4):
        ys, xs = np.nonzero(mask == i)
        cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
        h = max(xs.max() - xs.min(), ys.max() - ys.min()) / 2 + 10
        box = [int(max(cx - h, 0)), int(max(cy - h, 0)), int(min(cx + h, rgb.shape[1])), int(min(cy + h, rgb.shape[0]))]
        out.append(Image.fromarray(rgb).crop(box))
    return out


def geometry(objs, text):
    xs = [o["x"] for o in objs]; ys = [o["y"] for o in objs]; vs = [o["vol"] for o in objs]
    if "leftmost" in text: return int(np.argmin(xs))
    if "rightmost" in text: return int(np.argmax(xs))
    if "closest" in text: return int(np.argmin(ys))
    if "farthest" in text: return int(np.argmax(ys))
    if "biggest" in text: return int(np.argmax(vs))
    if "smallest" in text: return int(np.argmin(vs))
    return None


res = []
t0 = time.time()
with torch.no_grad():
    for k, sc in enumerate(scenes):
        ims = crops(k)
        texts = [f"a photo of {q[1]}" for q in sc["queries"]]
        inp = proc(text=texts, images=ims, return_tensors="pt", padding=True)
        logits = model(**inp).logits_per_text.numpy()   # (queries, 4)
        for (qt, text, tgt), lg in zip(sc["queries"], logits):
            c = int(np.argmax(lg))
            g = geometry(sc["objs"], text)
            h = g if qt in GEOM else c
            res.append(dict(scene=k, type=qt, text=text, target=tgt, clip=c, geometry=g, hybrid=h))
sec = (time.time() - t0) / len(scenes)
types = ["colour", "shape", "colour+shape", "left/right", "near/far", "size"]
summary = {}
for t in types:
    rs = [r for r in res if r["type"] == t]
    summary[t] = dict(n=len(rs), clip=float(np.mean([r["clip"] == r["target"] for r in rs])),
                      hybrid=float(np.mean([r["hybrid"] == r["target"] for r in rs])),
                      geometry=None if t not in GEOM else float(np.mean([r["geometry"] == r["target"] for r in rs])))
    print("%-13s n=%3d  clip %3.0f%%  hybrid %3.0f%%" % (t, len(rs), 100 * summary[t]["clip"], 100 * summary[t]["hybrid"]))
print("model", name, "sec per scene %.2f" % sec)
json.dump(dict(model=name, summary=summary, sec_per_scene=sec, results=res), open(sys.argv[2], "w"), indent=0)
