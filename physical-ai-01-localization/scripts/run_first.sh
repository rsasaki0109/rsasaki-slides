#!/bin/bash
cd "$(dirname "$0")"  # edit the bag / python paths below
jobs=()
for s in 05 07; do for v in 0.9 0.95 1.0 1.05 1.1; do
  jobs+=("PYTHONPATH=/home/user/work/az_site OMP_NUM_THREADS=1 /home/user/work/vslam/bin/python -m lidarslam odometry /home/user/work/loc/kitti${s}_bag/bag --params first_v$v.yaml --out first_${s}_v$v > log_first_${s}_v$v.txt 2>&1")
done; done
printf '%s\n' "${jobs[@]}" | xargs -P 4 -I{} bash -c '{}'
echo done > first.done
