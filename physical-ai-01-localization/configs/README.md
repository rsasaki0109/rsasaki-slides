# 数字の再現手順（KITTI 05 / 07）

05 番 = `2011_09_30_drive_0018`、07 番 = `2011_09_30_drive_0027`。データは [KITTI](https://www.cvlibs.net/datasets/kitti/raw_data.php)（CC BY-NC-SA 3.0）のもので、このリポジトリには入っていません。

## 1. 正解（GPS/INS）と IMU だけの軌跡

`2011_09_30_drive_0018_extract.zip` と `2011_09_30_calib.zip` を `kitti_raw/` に展開しておきます。

```bash
KITTI_RAW=kitti_raw python configs/gt_imu.py                      # 07 番は KITTI_DRIVE=0027
```

`configs/gt_tum.txt`（正解）と `configs/imu_only_tum.txt` ができます。

## 2. LiDAR

PyPI の lidarslam 0.12.0 には、点の時刻を向きから計算する機能（`lidar_timestamps.azimuth_spin`）がありません。ソースから入れます。ビルドには 1 プロセスで 6 GB ほどメモリを使います。

```bash
git clone --recursive https://github.com/rsasaki0109/lidar_slam
CMAKE_BUILD_PARALLEL_LEVEL=1 pip install ./lidar_slam/core kiss-icp rko_lio evo rosbags pillow scipy
python lidar_slam/scripts/fetch_kitti_raw_drive.py 2011_09_30 0018 kitti05 --voxel 0
# オドメトリ（1.80 m）
python -m lidarslam odometry kitti05/bag --out run --params configs/lidarslam_kitti.yaml
KITTI_RAW=kitti_raw python configs/evaluate.py lidar_slam=run/odometry_tum.txt
# ループ閉じ込みあり（1.64 m）
python -m lidarslam map kitti05/bag --out map \
    --odometry-params configs/lidarslam_kitti.yaml --backend-params configs/lidarslam_backend.yaml
```

RKO-LIO の設定は `rko_lio_kitti.yaml` です。

## 3. カメラ

- **visloc-rs**：[docs/kitti_multiseq_benchmark.md](https://github.com/rsasaki0109/visloc-rs/blob/main/docs/kitti_multiseq_benchmark.md) の「Accuracy profile for seq05 and seq07」。`vo_poses.txt` ができます。
- **ORB-SLAM3**：付属の `stereo_kitti` と `KITTI04-12.yaml`。`CameraTrajectory.txt` ができます。

どちらも同じ形式なので、同じスクリプトで IMU の軌跡に直し、LiDAR の地図と同じ時刻で採点します。

```bash
python scripts/visloc_to_tum.py vo_poses.txt \
    kitti_raw/2011_09_30/2011_09_30_drive_0018_sync/image_00/timestamps.txt \
    kitti_raw/2011_09_30 visloc_tum.txt
python scripts/score_camera.py configs/gt_tum.txt map/trajectory_optimized.tum \
    lidar_slam=map/trajectory_optimized.tum visloc=visloc_tum.txt
```

高さ込み・水平だけ・高さだけのズレが出ます。
