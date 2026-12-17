"""A small open vision-language model (sees the whole image) picks the object by number.

Each object gets a number (1-4) drawn next to it ("set-of-marks"); the model is asked
"Which number is on <query>? Answer with the number only." A fixed number of queries per
type (same random draw for every model).

usage: vlm.py <scenes.npz> <out.json> <model> [per_type]
"""
import json
import re
import sys
import time

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont
from transformers import AutoModelForImageTextToText, AutoProcessor

d = np.load(sys.argv[1])
scenes = json.loads(str(d["scenes"]))
name = sys.argv[3]
per = int(sys.argv[4]) if len(sys.argv) > 4 else 40
torch.set_num_threads(int(__import__("os").environ.get("THREADS", 4)))
proc = AutoProcessor.from_pretrained(name)
model = AutoModelForImageTextToText.from_pretrained(name, dtype=torch.float32).eval()
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)


def marked(k):
    im = Image.fromarray(d["rgb"][k]); dr = ImageDraw.Draw(im)
    for i in range(4):
        ys, xs = np.nonzero(d["mask"][k] == i)
        x, y = xs.max() + 4, ys.min() - 4
        dr.rectangle([x, y, x + 20, y + 26], fill="black")
        dr.text((x + 4, y + 1), str(i + 1), fill="white", font=font)
    return im


rng = np.random.default_rng(1)
allq = [(k, q) for k, s in enumerate(scenes) for q in s["queries"]]
types = ["colour", "shape", "colour+shape", "left/right", "near/far", "size"]
pick = []
for t in types:
    idx = [i for i, (_, q) in enumerate(allq) if q[0] == t]
    pick += [allq[i] for i in rng.choice(idx, min(per, len(idx)), replace=False)]
res = []
t0 = time.time()
for k, (qt, text, tgt) in pick:
    msgs = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text":
            f"Four objects on a table are labeled with the numbers 1, 2, 3 and 4. The robot's camera took this picture. "
            f"Which number labels {text}? Answer with the number only."}]}]
    prompt = proc.apply_chat_template(msgs, add_generation_prompt=True)
    inp = proc(text=prompt, images=[marked(k)], return_tensors="pt")
    with torch.no_grad():
        out = model.generate(**inp, max_new_tokens=5, do_sample=False)
    ans = proc.batch_decode(out[:, inp["input_ids"].shape[1]:], skip_special_tokens=True)[0]
    m = re.search(r"[1-4]", ans)
    p = int(m.group()) - 1 if m else -1
    res.append(dict(scene=k, type=qt, text=text, target=tgt, pred=p, answer=ans))
    if len(res) % 20 == 0:
        print(len(res), "%.1fs/query" % ((time.time() - t0) / len(res)), flush=True)
summary = {t: float(np.mean([r["pred"] == r["target"] for r in res if r["type"] == t])) for t in types}
for t in types:
    print("%-13s %3.0f%%" % (t, 100 * summary[t]))
json.dump(dict(model=name, summary=summary, sec_per_query=(time.time() - t0) / len(res), results=res),
          open(sys.argv[2], "w"), indent=0)
