# 第7回の数字を再現する

GPU は要りません。CPU 4 コアで、2 本同時の練習に約 80 分かかります。

```bash
pip install mujoco stable-baselines3 gymnasium matplotlib
for s in 0 1 2; do                                     # 乱数を変えて 3 回
  python train.py flat 8e6 policies/flat$s $s &        # 平地だけで練習
  python train.py random 8e6 policies/random$s $s      # 色々な条件で練習
  wait
done
python tune.py                                         # 人の設計の設定を平地で選ぶ → hand.json
for s in 0 1 2; do python evaluate.py policies/flat$s policies/random$s eval_result$s.json hand.json; done
python plot_falls.py ../img/falls.png eval_result?.json
MUJOCO_GL=egl python record_rollouts.py policies eval_result0.json rollouts.npz
python plot_figures.py rollouts.npz ../img
```

- 学習済みの歩き方は `policies/` にあります（flat0〜2、random0〜2）
- 評価の 20 回は、出だしの関節・傾き・速さを毎回少し変えます。変えないと、平らな地面では 20 回とも同じ動きになります
- 傾きのセンサは、坂の傾きも含めて感じます
- 練習中の転倒回数は、`train.py` が最後に表示します（平地だけ 457／264／428 回、色々な条件 1462／1413／551 回）
