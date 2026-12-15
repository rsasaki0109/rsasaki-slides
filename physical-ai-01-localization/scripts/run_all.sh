#!/bin/bash
# 20 runs (2 tools x 5 voxel sizes x 2 sequences), 4 at a time
cd "$(dirname "$0")"  # edit the bag / python paths below
jobs=()
for s in 05 07; do for v in 0.9 0.95 1.0 1.05 1.1; do
  jobs+=("OMP_NUM_THREADS=1 /home/user/work/venv/bin/rko_lio /home/user/work/loc/kitti${s}_bag/bag -c up_v$v.yaml --lidar /kitti/velo --imu /kitti/imu -o up_${s}_v$v > log_up_${s}_v$v.txt 2>&1")
  jobs+=("PYTHONPATH=/home/user/work/az_site OMP_NUM_THREADS=1 /home/user/work/vslam/bin/python -m lidarslam odometry /home/user/work/loc/kitti${s}_bag/bag --params ours_v$v.yaml --out ours_${s}_v$v > log_ours_${s}_v$v.txt 2>&1")
done; done
printf '%s\n' "${jobs[@]}" | xargs -P 4 -I{} bash -c '{}'
echo done > all.done
