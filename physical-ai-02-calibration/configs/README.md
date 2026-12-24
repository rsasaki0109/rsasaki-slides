# 第2回の数字を再現する

自己位置推定に使う lidar_slam の入れ方と KITTI 05 番（`kitti05/bag`）の用意は、
[第1回の README](../../physical-ai-01-localization/configs/README.md) と同じです。設定ファイルも第1回と同じものです。

```bash
CONFIGS=$PWD/configs            # このフォルダ
mkdir -p runs clock

# 1. ずれを入れた設定ファイルを作る（base.yaml が正しい取り付け）
cd runs
python $CONFIGS/make_perturbed_configs.py

# 2. 正しい取り付けと、ずらした取り付けで走らせる（1 本 2〜4 分）
for n in base yaw1 yaw-1 yaw5 yaw-5 tx1.0 tx-1.0; do
  python -m lidarslam odometry ../kitti05/bag --params $n.yaml --out run_$n
done

# 3. 終点が何 m 動いたかを出す（正解の軌跡は使わない）
python $CONFIGS/evaluate_end_shift.py yaw1 yaw-1 yaw5 yaw-5 tx1.0 tx-1.0

# 4. 時計のずれ（メッセージを、ずらした時計の順に読む）
cp -r run_base ../clock/
for n in dt0.5 dt-0.5 dt1.0; do
  python $CONFIGS/run_clock_offset.py ../kitti05/bag $n.yaml ../clock/run_$n
done
cd ../clock && python $CONFIGS/evaluate_end_shift.py dt0.5 dt-0.5 dt1.0
```

- 符号：`yaw` は＋が左、`pitch` は＋が下向き、`tx` / `ty` / `tz` は前・左・上、`dt` は＋で LiDAR の時計が進む。
- 時計のずれを `python -m lidarslam odometry` でそのまま測ると、LiDAR の点群が IMU を待つ列からあふれて捨てられ、
  時計のずれより大きく崩れます。`run_clock_offset.py` はこれを避けます。
- KITTI 05 番の IMU は 156 秒付近で 1.6 秒ぶんの記録が抜けています。＋1 秒のずれで大きく動くのは、ここからです。

グラフは `scripts/plot_charts.py runs clock` と `scripts/plot_trajectories.py runs` で描きます。

## ずれを見つける（Calibrex）

```bash
pip install calibrex
calibrex check kitti05/bag --tf configs/calibrex_frames_kitti.yaml --max-duration-s 120 --pairs imu-lidar
```

`calibrex_frames_kitti.yaml` の `velodyne` の `rotation_quat_xyzw` を `runs/yaw5.yaml` などの
`extrinsic_lidar2base_quat_xyzw_xyz` の最初の 4 つに置き換えると、ずらした取り付けを調べられます。
