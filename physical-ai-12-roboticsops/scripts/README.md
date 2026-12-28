# 第12回の数字を再現する

lidar_slam 0.13.0（`pip install lidarslam`、または github.com/rsasaki0109/lidar_slam）と、KITTI raw の 2011_09_30_drive_0018（KITTI 05）・0027（KITTI 07）の rosbag を使います。bag の作り方と測り方は第 1 回と同じです。

```bash
python ops_runs.py base.yaml kitti05_bag out05 evaluate.py python python      # ops_kitti05.txt（12 回）
VARIANTS=repeat0,voxel0.9,voxel1.1,corr0.45,corr0.55,iter50,minrange1.5 \
  python ops_runs.py base.yaml kitti07_bag out07 evaluate.py python python    # ops_kitti07.txt（7 回）
(cd out05 && md5sum run_*/odometry_tum.txt)                                   # md5_kitti05.txt
python plot.py ops_kitti05.txt ops_kitti07.txt params.png
```

- `base.yaml` は第 1 回の設定（`centered_voxel_downsample: false`、`azimuth_spin: clockwise`、箱 1.0 m）で、同じものをこのフォルダに置いています
- `evaluate.py` は、正解（OXTS）に位置合わせして誤差を出すスクリプトです。evo の `evo_ape tum gt.txt odometry_tum.txt -a` と同じ値になります
- 残りの図は `plot_figures.py` で作りました（中のパスは手元の置き場所に合わせて変えてください）
- 1 回の時間は、計算機の空き具合で変わります。表の時間は、他の計算と同時に動かしたときの値です
