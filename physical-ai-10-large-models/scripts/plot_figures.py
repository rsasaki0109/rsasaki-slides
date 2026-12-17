"""Extra figures for #10 from the saved results (no model is run here).

  inputs.png      what each method gets for one query: the numbered whole image (dialogue model),
                  the four cut-outs (CLIP), the 3D positions and sizes (geometry)
  picks.png       real scenes with the target and the objects CLIP and the dialogue model picked
                  (one query of each type from the 120 the dialogue model answered)
  clip_shapes.png which shape CLIP picked instead, over its wrong answers to shape and colour+shape queries

usage: plot_figures.py <scenes.npz from scenes.py 200> pick_result.json vlm_result.json <img dir>
"""
import collections
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.patches import Rectangle
from PIL import Image, ImageDraw, ImageFont

font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams["font.family"] = "IPAGothic"
INK, MUTED, GRID = "#222222", "#666666", "#e6e6e6"
C1, C2, C3, BASE = "#257de0", "#f47230", "#00a383", "#9a9a9a"
d = np.load(sys.argv[1])
scenes = json.loads(str(d["scenes"]))
pick = json.load(open(sys.argv[2]))["results"]
vlm = json.load(open(sys.argv[3]))["results"]
OUT = sys.argv[4]
for r in pick:  # the scenes file must be the one the results were made from
    assert any(q[1] == r["text"] and q[2] == r["target"] for q in scenes[r["scene"]]["queries"])
JA = {"red": "赤い", "green": "緑の", "blue": "青い", "yellow": "黄色い", "white": "白い",
      "box": "箱", "cylinder": "円柱", "ball": "球", "capsule": "カプセル"}
CROP_Y = (40, 390)


def ja(text):
    t = text[4:] if text.startswith("the ") else text
    fixed = {"leftmost object": "一番左の物", "rightmost object": "一番右の物", "object closest to the robot": "一番手前の物",
             "object farthest from the robot": "一番奥の物", "biggest object": "一番大きい物", "smallest object": "一番小さい物"}
    if t in fixed:
        return fixed[t]
    w = t.split()
    if w[-1] == "object":
        return JA[w[0]] + "物"
    return "".join(JA[x] for x in w)


def box(k, i, pad=6):
    ys, xs = np.nonzero(d["mask"][k] == i)
    return xs.min() - pad, ys.min() - pad - CROP_Y[0], xs.max() - xs.min() + 2 * pad, ys.max() - ys.min() + 2 * pad


def numbered(k):
    """The image the dialogue model saw (same marks as vlm.py)."""
    im = Image.fromarray(d["rgb"][k]); dr = ImageDraw.Draw(im)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
    for i in range(4):
        ys, xs = np.nonzero(d["mask"][k] == i)
        x, y = xs.max() + 4, ys.min() - 4
        dr.rectangle([x, y, x + 20, y + 26], fill="black")
        dr.text((x + 4, y + 1), str(i + 1), fill="white", font=font)
    return np.asarray(im)


def crops(k):
    """The cut-outs CLIP saw (same boxes as pick.py)."""
    rgb, mask = d["rgb"][k], d["mask"][k]
    out = []
    for i in range(4):
        ys, xs = np.nonzero(mask == i)
        cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
        h = max(xs.max() - xs.min(), ys.max() - ys.min()) / 2 + 10
        b = [int(max(cx - h, 0)), int(max(cy - h, 0)), int(min(cx + h, rgb.shape[1])), int(min(cy + h, rgb.shape[0]))]
        out.append(np.asarray(Image.fromarray(rgb).crop(b)))
    return out


# ------------------------------------------------------------------ 1. what each method sees
k = 1   # the scene shown on the experiment slide (scene.png)
objs = scenes[k]["objs"]
fig = plt.figure(figsize=(13, 3.9), dpi=200)
gs = fig.add_gridspec(2, 5, width_ratios=[2.1, 0.75, 0.75, 0.15, 1.6], wspace=0.08, hspace=0.08)
ax = fig.add_subplot(gs[:, 0])
ax.imshow(numbered(k)[CROP_Y[0]:CROP_Y[1]]); ax.axis("off")
ax.text(0.0, 1.03, "対話型モデル：番号付きの画像全体", transform=ax.transAxes, fontsize=15, color=C2, va="bottom")
cr = crops(k)
for i in range(4):
    a = fig.add_subplot(gs[i // 2, 1 + i % 2])
    a.imshow(cr[i]); a.set_xticks([]); a.set_yticks([])
    for s in a.spines.values():
        s.set_color("#cccccc")
    if i == 0:
        a.text(0.0, 1.06, "CLIP：切り抜き 4 枚", transform=a.transAxes, fontsize=15, color=C1, va="bottom")
ax = fig.add_subplot(gs[:, 4])
for i, o in enumerate(objs):
    r = (o["vol"] ** (1 / 3)) * 0.5
    ax.add_patch(plt.Circle((o["x"], o["y"]), r, color=C3, alpha=0.25, lw=0))
    ax.plot(o["x"], o["y"], "o", ms=5, color=C3)
    ax.text(o["x"] + r + 0.008, o["y"], f"{i + 1}", fontsize=13, color=INK, va="center")
ax.annotate("", (0, -0.2), (0, -0.25), arrowprops=dict(arrowstyle="-|>", color=MUTED, lw=1.5))
ax.text(0.012, -0.235, "ロボット", fontsize=12, color=MUTED, va="center")
ax.set_xlim(-0.2, 0.2); ax.set_ylim(-0.26, 0.18); ax.set_aspect("equal")
ax.set_xticks([]); ax.set_yticks([])
for s in ax.spines.values():
    s.set_color("#cccccc")
ax.text(0.0, 1.03, "古典の計算：上から見た位置と大きさ", transform=ax.transAxes, fontsize=15, color=C3, va="bottom")
fig.savefig(f"{OUT}/inputs.png", bbox_inches="tight"); plt.close(fig)

# ------------------------------------------------------------------ 2. picks on real scenes
clip_of = {(r["scene"], r["text"]): r["clip"] for r in pick}
want = [("colour", True, True), ("shape", True, None), ("colour+shape", True, None),
        ("left/right", False, True), ("near/far", False, False), ("size", False, False)]
chosen = []
for t, clip_ok, vlm_ok in want:   # first query (in vlm.py's order) of each type with this outcome
    for r in vlm:
        if r["type"] != t or r["scene"] in [c[0]["scene"] for c in chosen]:
            continue
        c = clip_of[(r["scene"], r["text"])]
        if (c == r["target"]) == clip_ok and (vlm_ok is None or (r["pred"] == r["target"]) == vlm_ok):
            chosen.append((r, c))
            break
TYPE = {"colour": "色", "shape": "形", "colour+shape": "色＋形", "left/right": "左右", "near/far": "遠近", "size": "大きさ"}
fig, axs = plt.subplots(2, 3, figsize=(13, 7.2), dpi=200)
for ax, (r, c) in zip(axs.ravel(), chosen):
    k = r["scene"]
    ax.imshow(d["rgb"][k][CROP_Y[0]:CROP_Y[1]]); ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    x, y, w, h = box(k, r["target"], 12)
    ax.add_patch(Rectangle((x, y), w, h, fill=False, ec="white", lw=3.5, ls=(0, (3, 2))))
    for idx, col, pad, lw in [(c, C1, 4, 3), (r["pred"], C2, 8, 3)]:
        if idx >= 0:
            x, y, w, h = box(k, idx, pad)
            ax.add_patch(Rectangle((x, y), w, h, fill=False, ec=col, lw=lw))
    mark = lambda ok: "○" if ok else "×"
    ax.set_title(f"{TYPE[r['type']]}「{ja(r['text'])}」", fontsize=16, color=INK)
    ax.text(0.02, 0.03, f"CLIP {mark(c == r['target'])}", transform=ax.transAxes, fontsize=14, color="white",
            bbox=dict(boxstyle="round,pad=0.25", fc=C1, ec="none"))
    ax.text(0.30, 0.03, f"対話型 {mark(r['pred'] == r['target'])}", transform=ax.transAxes, fontsize=14, color="white",
            bbox=dict(boxstyle="round,pad=0.25", fc=C2, ec="none"))
    print(r["type"], r["text"], "scene", k, "target", r["target"], "clip", c, "vlm", r["pred"])
fig.text(0.5, 0.0, "白い点線：正解　青い枠：CLIP が選んだ物　オレンジの枠：対話型モデルが選んだ物",
         ha="center", fontsize=15, color=MUTED)
fig.tight_layout(rect=(0, 0.04, 1, 1), h_pad=2.2)
fig.savefig(f"{OUT}/picks.png", bbox_inches="tight"); plt.close(fig)

# ------------------------------------------------------------------ 3. CLIP's shape mistakes
cnt = collections.Counter()
n_wrong = 0
for r in pick:
    if r["type"] in ("shape", "colour+shape") and r["clip"] != r["target"]:
        o = scenes[r["scene"]]["objs"]
        a, b = o[r["target"]]["shape"], o[r["clip"]]["shape"]
        n_wrong += 1
        cnt["同じ形の別の物" if a == b else f"{JA[a]} → {JA[b]}"] += 1
top = cnt.most_common(4)
rest = n_wrong - sum(v for _, v in top)
rows = top + [("その他", rest)]
fig, ax = plt.subplots(figsize=(7, 3.6), dpi=200)
y = np.arange(len(rows))[::-1]
for yi, (lab, v) in zip(y, rows):
    col = C1 if lab in ("円柱 → カプセル", "カプセル → 円柱", "箱 → 円柱") else BASE
    ax.barh(yi, v, height=0.7, color=col)
    ax.text(v + 0.6, yi, f"{v}", va="center", fontsize=14, color=INK)
ax.set_yticks(y); ax.set_yticklabels([r[0] for r in rows], fontsize=15, color=INK)
ax.set_xlabel(f"CLIP の間違い {n_wrong} 回のうちの回数（正解 → 選んだ物）", fontsize=13, color=MUTED)
ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color("#bbbbbb")
ax.tick_params(colors=MUTED, labelsize=13)
ax.set_xlim(0, max(v for _, v in rows) * 1.15)
fig.tight_layout(); fig.savefig(f"{OUT}/clip_shapes.png", bbox_inches="tight"); plt.close(fig)
print("shape mistakes", n_wrong, rows)
