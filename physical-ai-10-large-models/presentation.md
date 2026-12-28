---
marp: true
theme: uncover
paginate: true
header: "フィジカル AI 勉強会 #10 大規模モデル編"
footer: "@rsasaki0109"
style: |
  section {
    font-family: 'Noto Sans JP', 'Hiragino Sans', sans-serif;
    font-size: 30px;
  }
  section.lead h1 {
    font-size: 1.6em;
  }
  section.lead h2 {
    font-size: 0.95em;
    font-weight: normal;
  }
  section.small-text {
    font-size: 26px;
  }
  table {
    font-size: 0.85em;
  }
  .series {
    display: inline-block;
    font-size: 0.9em;
    font-weight: bold;
    color: #fff;
    background: #1f6feb;
    padding: 0.15em 0.8em;
    border-radius: 0.4em;
    margin-bottom: 0.4em;
  }
  .series small {
    font-size: 0.6em;
    font-weight: normal;
    margin-right: 0.6em;
  }
  .cols {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.8em;
    align-items: center;
  }
  .cols img {
    width: 100%;
  }
  .credit {
    font-size: 0.5em;
    color: #888;
  }
---


<!-- _class: lead -->
<!-- _paginate: false -->
<!-- _header: "" -->

<div class="series"><small>フィジカル AI 勉強会 #10</small>大規模モデル編</div>

# 大規模モデルは「何を」に強く、<br>「どこを」は古典が確か

## 言葉で指示された物を選ぶ実験で、役割分担を確かめた

@rsasaki0109

<!-- 20秒 / 累計 0:20 -->

---

# 自己紹介

- **佐々木 涼平**（X / GitHub: @rsasaki0109）
- 仕事はロボティクス関係
- ロボティクス系のオープンソース開発が好き
  - lidar_slam（LiDAR で地図と位置を作る OSS）
  - visloc-rs（カメラで地図と位置を作る OSS）

<!-- 30秒 / 累計 0:50 -->

---

# 今日の話

1. ロボットの大規模モデルとは
2. 実験：「赤い箱を取って」の「赤い箱」を選ぶ
3. 画像と言葉のモデル（CLIP）は何が得意か
4. 小さな対話型モデルに聞くと
5. 古典と組み合わせる

<!-- 20秒 / 累計 1:10 -->

---

<!-- _class: small-text -->

# ロボットの大規模モデル

| | 見る（認識） | 決める（計画） | 動かす（制御） |
|---|---|---|---|
| これまで（第 1〜9 回） | 車・物を見つける | 道・掴む場所を計算 | PID・MPC・小さな学習 |
| 大規模モデル | 「何が見えるか」を言葉で | 「次に何をするか」を言葉で | 画像と言葉から関節の指示まで |

- 画像と言葉を一緒に学んだモデル（VLM）を、ロボットにつなぐ流れ
- 例：OpenVLA は 70 億個の数で、**97 万回分** のロボットの動きを学習
- 第 6 回の把持の学習は 3 万回、第 7 回の歩行は 800 万回の指示

<span class="credit">OpenVLA（Kim ら 2024、arXiv 2406.09246）は Open X-Embodiment（22 種のロボット・100 万回以上の動き、arXiv 2310.08864）から学習</span>

<!-- 60秒 / 累計 2:10 -->

---

<!-- _class: small-text -->

# 実験：言葉で指示された物を選ぶ

![h:250](img/scene.png)

- 机に 4 つの物（箱・円柱・球・カプセル、5 色、大きさいろいろ）。200 場面
- 指示は 6 種類：**色**「赤い物」／**形**「球」／**色＋形**「赤い箱」／**左右**「一番左」／**遠近**「一番手前」／**大きさ**「一番大きい」
- 正解は必ず 1 つ。当てずっぽうなら 25%

<span class="credit">MuJoCo で描画した画像。物の切り抜きは正解の領域を使った。scripts/scenes.py</span>

<!-- 60秒 / 累計 3:10 -->

---

<!-- _class: small-text -->

# 比べた 3 つの選び方

- **CLIP**：4 つの切り抜きから、指示の言葉に一番近いものを選ぶ
- **小さな対話型モデル**：番号付きの画像全体を見せて「どれ？」と聞く
- **古典の計算**：深度カメラの点から位置と大きさを測る。色は人が書いた決まりで名前にする（形は分からない）

![w:900](img/inputs.png)

<span class="credit">同じ場面を 3 通りで見る。CLIP は openai/clip-vit-base-patch16、対話型は SmolVLM-500M-Instruct（5 億個の数）。どちらも CPU</span>

<!-- 55秒 / 累計 4:05 -->

---

# 場所は計算、形の名前は CLIP が確か

![h:400](img/accuracy.png)

<span class="credit">対話型モデルは各種類 20 個、他は全 1599 個の指示で測定。深度のばらつきは 5 mm。scripts/measured.py</span>

<!-- 50秒 / 累計 4:55 -->

---

# 色と形は当たり、場所と大きさは外す

![h:420](img/picks.png)

<span class="credit">対話型モデルが答えた 120 個から、各種類の典型を 1 つずつ（全体の正解率は前のスライド）</span>

<!-- 40秒 / 累計 5:35 -->

---

<!-- _class: small-text -->

# CLIP は「何を」に強い

<div class="cols">
<div>

| 指示 | CLIP | 古典の計算 |
|---|---:|---:|
| 色 | 87% | **100%**（人が決まりを書く） |
| 形 | **75%** | − |
| 色＋形 | **81%** | − |
| 左右・遠近・大きさ | 21〜26% | **98〜100%** |

</div>
<div>

![](img/clip_shapes.png)

</div>
</div>

- 色・形の名前は **教えなくても** 分かる。形の間違いは円柱・カプセル・箱の混同
- 5 色だけなら、「赤はこの範囲」と人が書いた決まりの方が確か
- 切り抜きだけ見ているので、**どこにあるか・どれより大きいか** は分からない

<span class="credit">深度から測った位置のずれは中央値 16 mm（手前の面しか見えないため）。大きさは 201 個中 196 個が正解</span>

<!-- 60秒 / 累計 6:35 -->

---

<!-- _class: small-text -->

# 対話型モデルは左右なら少し分かるが、遅い

| 指示 | 対話型モデル | CLIP |
|---|---:|---:|
| 色「赤い物」 | 90% | 87% |
| 形・色＋形 | 65%・55% | **75%・81%** |
| 左右「一番左」 | **75%** | 21% |
| 遠近・大きさ | 45%・30% | 25%・26% |

- 画像全体を見るので、左右はある程度分かる
- それでも遠近・大きさは当てずっぽうに近く、形は CLIP より苦手
- 1 つの指示に **約 40 秒**（CPU）。CLIP は 1 場面 0.5 秒

<span class="credit">各種類 20 個だけなので、75% でも 95% の幅は 53〜89%（第 11 回）。5 億個の数の小さなモデルでの結果</span>

<!-- 55秒 / 累計 7:30 -->

---

<!-- _class: small-text -->

# 組み合わせると、どちらよりも良い

| 指示 | CLIP だけ | 組み合わせ |
|---|---:|---:|
| 色 | 87% | **100%**（古典の計算） |
| 形 | 75% | 75%（CLIP） |
| 色＋形 | 81% | **84%**（色で絞ってから CLIP） |
| 左右・遠近・大きさ | 21〜26% | **98〜100%**（古典の計算） |

- 測れる言葉（色・場所・大きさ）は古典の計算へ、**形の名前は CLIP へ**
- 選んだ物を掴む所は、今回は動かしていない（第 6 回のルールの把持につなぐ想定）
- 大きなモデルを、**分からない所だけ** に使う

<span class="credit">言葉の振り分けは単純なキーワード（leftmost・closest・biggest など）</span>

<!-- 55秒 / 累計 8:25 -->

---

# データの量の差

- 第 6 回の把持の学習：シミュレーションで 3 万回（CPU で数分）
- 第 7 回の歩行の学習：800 万回の指示（ロボットの時間で 44 時間）
- OpenVLA：実機の動き **97 万回分**、22 種のロボットのデータを集めて学習
- 大規模モデルの強さは、**誰かが集めた膨大なデータ** を借りられること
- → 自分で集められない「何を」の知識こそ、借りる価値がある

<span class="credit">Open X-Embodiment は 21 の研究機関が集めたデータ（arXiv 2310.08864）</span>

<!-- 55秒 / 累計 9:20 -->

---

# 試したのは、単純な物と小さなモデル

- 指示は英語で、決まった言い方だけ。言い換えや日本語は試していない
- 物の切り抜きは正解の領域を使った
- 色は、はっきり違う 5 色だけ。人が決まりを書けない言葉（「マグカップ」など）は試していない
- 場面はシミュレーションの単純な物だけ。本物の散らかった机ではない
- 対話型モデルは 5 億個の数の小さなもの。大きなモデルなら左右も答えられる可能性が高い
- 実際に掴む所までは、今回は動かしていない

<!-- 55秒 / 累計 10:15 -->

---

# これからどうなるか

- 大きな対話型モデルは、左右や大きさも答え始めている
- それでも **cm 単位の位置** や **掴める力** は、測って計算する方が確か（第 2・6 回）
- 「何を」は大規模モデル、「どこを・どう動かす」は測って計算、という分担がしばらく続きそう
- → 大規模モデルの答えも、第 11 回のやり方で **何回・何で試したか** を確かめる

<span class="credit">ここは予想</span>

<!-- 50秒 / 累計 11:05 -->

---

# まとめ

- CLIP は、教えなくても色・形の名前で物を選べる（75〜87%）
- 切り抜きを見るだけでは、左右・遠近・大きさは当てずっぽう
- 小さな対話型モデルは左右 75%、遠近・大きさは当てずっぽうに近い
- 色・場所・大きさは計算、形の名前だけ CLIP に聞くと一番良い

<!-- 45秒 / 累計 11:50 -->

---

<!-- _class: lead -->

# 結論

## 大規模モデルは **何を** を、借りたデータで知っている
## **どこを・どう動かす** は、測って計算する古典がまだ確か

<!-- 30秒 / 累計 12:20 -->

---

<!-- _class: small-text -->

# 試してみてください

```bash
pip install mujoco transformers torch pillow matplotlib
cd scripts
MUJOCO_GL=egl python scenes.py 200 scenes.npz      # 場面を作る（数十秒）
python pick.py scenes.npz pick.json                  # CLIP（CPU で約 2 分）
MUJOCO_GL=egl python measured.py scenes.npz pick.json measured.json   # 古典の計算と組み合わせ
python vlm.py scenes.npz vlm.json HuggingFaceTB/SmolVLM-500M-Instruct 20   # 対話型（約 1.5 時間）
python plot.py pick.json vlm.json scenes.npz ../img measured.json
python plot_figures.py scenes.npz pick.json vlm.json ../img   # 追加の図（モデルは動かさない）
```

- github.com/huggingface/transformers（CLIP・SmolVLM を動かす OSS）

<!-- 30秒 / 累計 12:50 -->

---

<!-- _class: lead -->

# ありがとうございました

<!-- 残り時間は質疑 -->
