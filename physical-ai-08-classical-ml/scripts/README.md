# 第8回の数字を再現する

CPU だけで動きます。KITTI raw の 2011_09_30_drive_0018（KITTI 05）と 0027（KITTI 07）を使います。

```bash
pip install numpy scipy scikit-learn matplotlib
cd scripts
python kf.py <0018_sync>/oxts kf_result.json                              # kf_result.txt
OUTAGES=25-40,50-80 python kf.py <0027>/oxts kf27.json                    # kf_drive0027_result.txt
python pf.py <velodyne_points と calib のあるフォルダ> poses_05.txt pf_result.json   # pf_result.txt（約 15 分）
python small_data.py <第 6 回の exp_train.json> small_data_result.json    # small_data_result.txt（約 20 分）
python plot.py ..
python plot_figures.py <0018_sync>/oxts <pf.py と同じフォルダ> poses_05.txt
```

- `<0027>` は sync 版でも extract 版（100 Hz）でも動きます。上の結果は extract 版です
- velodyne は 10 フレームごと（0, 10, 20, …）の 276 個を使います
- 第 6 回の `exp_train.json` は `python ../../physical-ai-06-manipulation/scripts/experiments.py exp.json` で作れます
- 乱数の種は固定です。計算時間だけは、動かすたびに変わります
