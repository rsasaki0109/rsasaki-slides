"""How often would the car touch something, if it re-checked its pose against the
map every L metres? Combines drift.py's sideways error at the end of each L-metre
stretch with the room measured at that spot by lateral_clearance.py.

usage: off_lane.py gt_tum.txt lateral.npz sync_timestamps.txt name=path[:velo] ...
"""
import datetime as dt
import sys

import numpy as np

sys.argv, extra = sys.argv[:1] + [sys.argv[1]], sys.argv[2:]
lat_path, ts_path, specs = extra[0], extra[1], extra[2:]
exec(open(__file__.replace("off_lane.py", "drift.py")).read().split("tg, G_all = tum")[0])
lat = np.load(lat_path)
slack_by_frame = np.full(3000, np.nan)
slack_by_frame[lat["idx"]] = lat["slack"]
sync_t = np.array([dt.datetime.strptime(l.strip()[:26], "%Y-%m-%d %H:%M:%S.%f").replace(tzinfo=dt.timezone.utc).timestamp()
                   for l in open(ts_path)])
tg, G_all = tum(sys.argv[1])
for spec in specs:
    name, path = spec.split("=", 1)
    velo = path.endswith(":velo")
    tq, Q = tum(path[:-5] if velo else path)
    if velo:
        Q = Q @ T_velo_imu()
    gi, qi = associate(tg, tq)
    G, Q, t = G_all[gi], Q[qi], tq[qi]
    if len(t) > 5000:  # IMU-only at 100 Hz: thin to 10 Hz
        G, Q, t = G[::10], Q[::10], t[::10]
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[:, :3, 3], axis=0), axis=1))])
    row = []
    for L in [10, 25, 50, 100, 200, 400]:
        hit, n = 0, 0
        for i in range(0, len(G), 5):
            j = int(np.searchsorted(d, d[i] + L))
            if j >= len(G):
                break
            # every point of the stretch, not only its end
            for k in range(i, j + 1, 2):
                e = np.linalg.inv(np.linalg.inv(G[i]) @ G[k]) @ (np.linalg.inv(Q[i]) @ Q[k])
                f = int(np.argmin(np.abs(sync_t - t[k])))
                s = slack_by_frame[f]
                # no measurement, or the map says no room although the real car
                # drove there (overhanging branches etc.): skip
                if np.isnan(s) or not np.isfinite(s) or s < 0:
                    continue
                n += 1
                hit += abs(e[1, 3]) > s
        row.append(f"{L}m {100 * hit / max(n, 1):.1f}%")
    print(name, " ".join(row), flush=True)
