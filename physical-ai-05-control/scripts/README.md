# 第5回の数字を再現する

## 用意するもの

| ファイル | 中身 |
|---|---|
| `poses_05.txt` | KITTI odometry の正解の軌跡（[公式サイト](https://www.cvlibs.net/datasets/kitti/eval_odometry.php) の ground truth poses。登録が必要） |
| `timestamps.txt` | KITTI raw `2011_09_30_drive_0018_sync/oxts/timestamps.txt` |

## 手順

```bash
pip install numpy scipy osqp matplotlib
python scripts/sim.py poses_05.txt timestamps.txt sim_result.json                # 調整と評価
python scripts/plot.py sim_result.json 1.0 img/delay.png                         # 遅れとずれの図
python scripts/robustness.py poses_05.txt timestamps.txt                         # robustness_result.txt
python scripts/pid_feedforward.py poses_05.txt timestamps.txt sim_result.json    # pid_feedforward_result.txt
```

- 「外れた」は、一度でも横に 4 m 以上ずれた場合です。スクリプトの `LOST` は 10 m 以上か、前に進めなくなった場合なので、
  4〜10 m のときは `max` の値で判断します。
- 調整は最初の 800 m、評価は残りの約 1.4 km で行います。
- 「控えめ」な MPC の重みは `(1, 10, 1000)` です。`robustness.py` の最後に出ます。
