# 第11回の数字を再現する

```bash
pip install numpy scipy matplotlib mujoco stable-baselines3 gymnasium
python protocol.py ../../physical-ai-06-manipulation/scripts/exp_result.json protocol_result.json   # protocol_result.txt
python plot.py protocol_result.json ../img/trials.png
S7=../../physical-ai-07-locomotion/scripts
python long_run.py $S7 long_run_result0.json 1000 0                               # 1 回目の練習と、人の設計
CTRLS=rl_flat,rl_random python long_run.py $S7 long_run_result1.json 1000 1       # 2 回目の練習
CTRLS=rl_flat,rl_random python long_run.py $S7 long_run_result2.json 1000 2       # 3 回目の練習
python plot_figures.py                                                            # 残りの図
```

- `long_run.py` は 30・40・50 N で押します（環境変数 `PUSH` で変更）。最初の 20 回は、第 7 回と同じ乱数です
- 乱数の種は固定です
