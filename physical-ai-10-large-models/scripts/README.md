# 第10回の数字を再現する

GPU は要りません。モデル（CLIP 約 0.6 GB、SmolVLM-500M 約 1 GB）は初回に Hugging Face から取ります。

```bash
pip install mujoco transformers torch pillow matplotlib
MUJOCO_GL=egl python scenes.py 200 scenes.npz                                  # 200 場面・1599 個の指示
python pick.py scenes.npz pick_result.json                                     # CLIP（約 2 分）
MUJOCO_GL=egl python measured.py scenes.npz pick_result.json measured_result.json   # 古典の計算と組み合わせ（約 30 秒）
python vlm.py scenes.npz vlm_result.json HuggingFaceTB/SmolVLM-500M-Instruct 20     # 対話型（約 1.5 時間）
python plot.py pick_result.json vlm_result.json scenes.npz ../img measured_result.json
python plot_figures.py scenes.npz pick_result.json vlm_result.json ../img
```

- 乱数の種は固定です。場面と CLIP の答えは、やり直しても同じになることを確かめました
- `pick_result.json` の `geometry` と `hybrid` は、場面の正解の値で計算したものです。スライドの「古典の計算」と「組み合わせ」は `measured_result.json` の値です
