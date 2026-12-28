# 第6回の数字を再現する

データのダウンロードは要りません。CPU だけで動きます（4 コアで 10 分ほど）。

```bash
pip install mujoco scikit-learn scipy matplotlib
cd scripts
python experiments.py exp.json            # 約 6 万回の把持。途中の結果は exp_trials.json / exp_train.json に残る
python analyze.py exp.json                # analyze_result.txt
python strip_rule.py                      # strip_rule_result.txt（直したルール）
python plot_tolerance.py exp.json ../img/tolerance.png
python plot_figures.py exp.json ../img    # 日本語フォントに IPA ゴシックを使う
MUJOCO_GL=egl python render_scene.py ../img/scene.png
```

乱数の種は固定です。MuJoCo や scikit-learn の版が違うと、成功率が少し変わることがあります。
