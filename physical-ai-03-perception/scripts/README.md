# 第3回の数字を再現する

GPU は要りません。ダウンロードは約 1 GB、計算は CPU 3 スレッドで 30 分ほどです。

```bash
git clone https://github.com/rsasaki0109/rsasaki-slides
cd rsasaki-slides/physical-ai-03-perception

# 1. 必要なもの
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install transformers ultralytics opencv-python-headless remotezip matplotlib

# 2. KITTI raw 2011_09_30_drive_0018 から、10 枚おきに画像 2 台分と LiDAR を取る
#    （引数は 保存先・間隔・分割の番号・分割の数。4 つに分けて同時に取ると速い）
for i in 0 1 2 3; do python scripts/fetch.py raw 10 $i 4 & done; wait

# 3. 校正ファイル
curl -O https://s3.eu-central-1.amazonaws.com/avg-kitti/raw_data/2011_09_30_calib.zip
unzip -j 2011_09_30_calib.zip -d raw

# 4. 距離を出して、LiDAR と比べる
OMP_NUM_THREADS=3 python scripts/evaluate.py raw out
python scripts/analyze.py out
```

- グラフは `python scripts/plot.py out raw img` と `python scripts/plot_figures.py out raw img` で描きます
  （日本語フォントに IPA ゴシックを使います）。
- OpenCV の StereoSGBM は、左端の「最大ずれ」ぶんの列（今回は 192 画素）を計算しません。
  `evaluate.py` は、左右の画像の左側に同じ幅の余白を足して、画像全体を計算します。
- KITTI のデータは CC BY-NC-SA 3.0 です。
