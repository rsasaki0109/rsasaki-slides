import sys, os
from remotezip import RemoteZip
out = sys.argv[1]; stride = int(sys.argv[2]); part = int(sys.argv[3]); parts = int(sys.argv[4])
z = RemoteZip('https://s3.eu-central-1.amazonaws.com/avg-kitti/raw_data/2011_09_30_drive_0018/2011_09_30_drive_0018_sync.zip')
names = set(i.filename for i in z.infolist())
pre = '2011_09_30/2011_09_30_drive_0018_sync/'
for k in list(range(0, 2761, stride))[part::parts]:
    for sub, ext in [('image_02', 'png'), ('image_03', 'png'), ('velodyne_points', 'bin')]:
        n = f'{pre}{sub}/data/{k:010d}.{ext}'
        dst = os.path.join(out, sub, f'{k:010d}.{ext}')
        if n not in names or os.path.exists(dst):
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst + '.part', 'wb') as f:
            f.write(z.read(n))
        os.rename(dst + '.part', dst)
    print(k, flush=True)
