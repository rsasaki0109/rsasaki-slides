"""lidar_slam odometry with the LiDAR clock shifted against the IMU clock.

Same as `python -m lidarslam odometry`, but messages are read in the order of the shifted clocks. In file
order a late LiDAR clock makes scans queue up for IMU data, and the driver drops what does not fit in its
queue: the error would then come from the lost scans, not from the clock.

usage: python run_clock_offset.py <bag> <config.yaml> <out_dir>
"""
import heapq
import sys
import yaml
from lidarslam import odometry

bag, config, out = sys.argv[1:4]
params = yaml.safe_load(open(config))
offset_ns = int(params.get('lidar_timestamps.offset_seconds', 0.0) * 1e9)


class ShiftedLog(odometry.SensorLog):
    def records(self, topics):
        heap, n, hold = [], 0, abs(offset_ns)
        for r in super().records(topics):
            key = r.log_time_ns + (offset_ns if r.topic == params['lidar_topic'] else 0)
            heapq.heappush(heap, (key, n, r))
            n += 1
            while heap and heap[0][0] <= r.log_time_ns - hold:
                yield heapq.heappop(heap)[2]
        while heap:
            yield heapq.heappop(heap)[2]


odometry.SensorLog = ShiftedLog
print(odometry.run(bag, params, out))
