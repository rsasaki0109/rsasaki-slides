# 第4回の数字を再現する

## 用意するもの

| 置き場所 | 中身 |
|---|---|
| `raw/` | 第3回の [README](../../physical-ai-03-perception/scripts/README.md) の手順 2・3 で取った LiDAR と校正ファイル |
| `poses_05.txt` | KITTI odometry の正解の軌跡（[公式サイト](https://www.cvlibs.net/datasets/kitti/eval_odometry.php) の ground truth poses。登録が必要） |
| `kitti_raw/2011_09_30/` | `calib_imu_to_velo.txt`、`2011_09_30_drive_0018_extract/oxts`、`2011_09_30_drive_0018_sync/oxts` |
| `gt_tum.txt`、`run/odometry_tum.txt` | 第1回の [README](../../physical-ai-01-localization/configs/README.md) の 1・2 で作る正解と lidar_slam の軌跡 |
| `run_yaw5/odometry_tum.txt` など | 第2回の [README](../../physical-ai-02-calibration/configs/README.md) の `yaw5` / `yaw-5` |

## 手順

`pip install numpy scipy matplotlib` のあと、上のファイルを置いたフォルダで実行します（全部で 2 分ほど）。

```bash
S=scripts
python $S/build_map.py raw poses_05.txt map.npz          # 障害物の地図
python $S/lateral_clearance.py                            # 道の余裕 → lateral.npz、nscan.npy
python $S/drift.py gt_tum.txt lateral.npz kitti_raw \
    lidar_slam=run/odometry_tum.txt rko_lio=rko_tum.txt kiss_icp=kiss_tum.txt:velo \
    lidar_slam_yaw5=run_yaw5/odometry_tum.txt lidar_slam_yaw-5=run_yaw-5/odometry_tum.txt imu
python $S/stale_map.py map.npz raw poses_05.txt           # 地図の変化
python $S/plot_off_lane.py $S/drift_result.json img/off_lane.png
```

- `:velo` は、LiDAR の位置で書かれた軌跡（KISS-ICP）を IMU の位置に直す印です。
- `imu` は、どの出発点でも位置・向き・速度を正解に合わせてから、加速度と角速度だけで計算し直します。
- はみ出しは、ずれた側の余裕と比べます。自分が左にいると思い込んだ車は右へ寄るので、右の余裕と比べます。
