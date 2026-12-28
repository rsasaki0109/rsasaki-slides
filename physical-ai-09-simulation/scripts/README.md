# 第9回の数字を再現する

GPU は要りません。第 7 回の `policies/`（flat0〜2、random0〜2）を使います。

```bash
pip install mujoco stable-baselines3 gymnasium matplotlib scipy
S7=../../physical-ai-07-locomotion/scripts
for s in 0 1 2; do
  python sim_gap.py $S7 sim_gap_result$s.json hand,rl_flat,rl_random $s     # 実験 1（人の設計は 1 回目だけ）
  python train_wide.py $S7 4e6 policies/wide$s $S7/policies/random$s        # 実験 2 の練習（1 本約 1 時間）
  WIDE=wide$s python sim_gap.py $S7 sim_gap_wide_result$s.json rl_wide
  WIDE=wide$s python eval_conditions.py $S7 conditions_wide_result$s.json   # 第 7 回の 13 条件でも試す
done
python plot_gap.py sim_gap_result?.json ../img/gap.png
ONLY=rl_random,rl_wide python plot_gap.py sim_gap_result?.json sim_gap_wide_result?.json ../img/gap_wide.png
MUJOCO_GL=egl python render_frames.py $S7 ../img/sim_frames.png
# 実験 3（KITTI raw 2011_09_30_drive_0018。用意するものは第 8 回の README と同じ）
SCAN_SOURCE=sim SIZES=100,300,1000,3000,10000,30000 python ../../physical-ai-08-classical-ml/scripts/pf.py <raw> poses_05.txt pf_sim_result.json
python plot_scans.py <raw> poses_05.txt
```

- 保存済みの `sim_gap_result1.json` と `2.json` には、人の設計は入っていません（1 回目と同じになるため）
- 各 20 回は、出だしの関節・傾き・速さを毎回少し変えます
- センサの遅れは、制御 1 回分（0.02 秒）です
