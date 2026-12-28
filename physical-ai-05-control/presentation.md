---
marp: true
theme: uncover
paginate: true
header: "フィジカル AI 勉強会 #5 制御編"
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

<div class="series"><small>フィジカル AI 勉強会 #5</small>制御編</div>

# 上手な制御は、自分の体の<br>遅さを知っている

## 2.2 km の道をシミュレーションの車で走らせ、3 つの制御を比べた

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

1. 制御は「決めた道」を「体の動き」に変える仕事
2. 3 つのやり方：PID・Pure Pursuit・MPC
3. 体は、すぐには動かない
4. 遅れが増えると、何が起きるか
5. 道の余裕（第 4 回）にどう収めるか

<!-- 20秒 / 累計 1:10 -->

---

<!-- _class: small-text -->

# 見る・決める・動かす（おさらい）

| | 見る（認識） | 決める（計画） | 動かす（制御） |
|---|---|---|---|
| 自動運転 | 車や車線を見つける | 走る道を決める | **ハンドル** |
| ロボット | 物の位置を測る | 掴む場所を決める | **モーター** |
| 人間 | 目・耳 | 脳で考える | **筋肉** |

- 今日は最後の箱：**決めた道を、実際の体の動きに変える**
- 制御は「今どれだけずれているか」を見て、動きを直し続ける
- どれだけ賢く決めても、体がついてこなければ意味がない

<span class="credit">今日の話は、大規模モデル以前のモジュール型（見る・決める・動かすを部品に分けて組む方式）の制御が前提</span>

<!-- 50秒 / 累計 2:00 -->

---

<!-- _class: small-text -->

# 3 つのやり方

| | 何を見てハンドルを切るか | 知っていること |
|---|---|---|
| **PID** | 今のずれ（とその合計、変化） | 何も知らない |
| **Pure Pursuit** | 少し先の道の点を狙う | 道の形 |
| **MPC** | 車の動きを 2.5 秒先まで計算し、一番よい切り方を選ぶ | 道の形と車の動き |

- PID：Proportional–Integral–Derivative（比例・積分・微分）。エアコンの温度調節にも使う、一番よくある制御
- Pure Pursuit（純追従）：ロボットや自動運転の経路追従の定番
- MPC：Model Predictive Control（モデル予測制御）。毎回、小さな最適化問題を解く

<span class="credit">MPC の最適化は OSS の OSQP（二次計画ソルバ）で解いた。式の組み立てを含めて 1 回 5〜15 ミリ秒（CPU）</span>

<!-- 60秒 / 累計 3:00 -->

---

# 体は、すぐには動かない

<div class="cols">
<div>

- 「切れ」と命令してから、タイヤが向きを変えるまでに **遅れ** がある
  - 測る → 計算 → モーター
- 自動運転の車では 0.1〜0.3 秒はよくある
- 人間も：見てから手が動くまで約 0.2 秒
- 遅れの間は、昔の命令のまま走る

</div>
<div>

![](img/steer_step.png)

</div>
</div>

<span class="credit">第 3 回のカメラ 1 台の距離推定は 1 枚 2.1 秒（CPU）。計算の遅さも、そのまま遅れになる</span>

<!-- 50秒 / 累計 3:50 / 時速 30 km で 0.2 秒は 1.7 m。その間は目をつぶって走っているのと同じ -->

---

<!-- _class: small-text -->

# 実験：本物の道を、シミュレーションの車で

<div class="cols" style="grid-template-columns: 1.4fr 1fr;">
<div>

- 道：**KITTI** の 2.2 km（住宅街）を「計画した道」にする
- 速さ：記録通り（平均 時速約 30 km）と、その 1.5 倍
- 車：自転車モデル（前後 2 輪で近似する定番の式）
- ハンドル：**遅れ** の後、0.1 秒かけて追いつく
- 調整：最初の 800 m、遅れ 0.1 秒。速さ 1 倍と 1.5 倍の **悪いほう** で選ぶ
- 評価：**残りの 1.4 km** で、遅れを 0〜0.3 秒に

</div>
<div>

![](img/route.png)

</div>
</div>

<span class="credit">KITTI odometry 05 の正解軌跡、raw 0018 の時刻。ホイールベース 2.7 m、ハンドルの速さに上限あり。計算 100 回/秒、命令は PID・Pure Pursuit 20 回/秒、MPC 10 回/秒。ずれ＝道に対する横方向の距離</span>

<!-- 60秒 / 累計 4:50 -->

---

# 遅れが倍で、ぎりぎりの設定は外れる

![h:370](img/delay.png)

<span class="credit">評価区間 1.4 km、実際の速さ。縦軸は横ずれの 95 パーセンタイル（対数目盛り）。道を外れた＝一度でも横に 4 m 以上</span>

<!-- 60秒 / 累計 5:50 -->

---

# ぎりぎりの設定は、蛇行して外れる

![w:1150](img/corner_paths.png)

<span class="credit">遅れ 0.2 秒、実際の速さで 1800 m 付近の角を走った跡（上から見た図）。灰色＝計画した道。最大＝この区間の一番大きい横ずれ</span>

<!-- 50秒 / 累計 6:40 / PID は角の手前から揺れ始め、角を出た所で 7.5 m。遅れを知らない MPC は評価区間のほぼ全体で左右 10 m 近く揺れている -->

---

<!-- _class: small-text -->

# 遅れを知ると、正確さと丈夫さが両立する

| ハンドルの遅れ | 0 秒 | 0.1 秒（調整） | 0.2 秒 | 0.3 秒 |
|---|---:|---:|---:|---:|
| PID | 1.0 m | 1.0 m | 外れた | 外れた |
| Pure Pursuit | 6 cm | 5 cm | 外れた | 外れた |
| MPC（遅れを知らない） | 2 cm | 4 cm | 外れた | 外れた |
| MPC（遅れを知らない・控えめ） | 9 cm | 12 cm | 18 cm | 28 cm |
| **MPC（遅れを知っている）** | **2 cm** | **3 cm** | **3 cm** | **3 cm** |

- 遅れを知らないと、**正確さか丈夫さの片方** しか選べない
- 控えめ＝ハンドルをゆっくり切る設定。速さ 1.5 倍では 0.3 秒で外れる
- 遅れを知っている MPC は、速さ 1.5 倍・0.3 秒でも 12 cm

<span class="credit">横ずれの 95 パーセンタイル、評価区間、実際の速さ。外れた＝一度でも横に 4 m 以上。「知らない」（上の行）と「知っている」 は重みも同じで、違いは車の式に遅れを入れたかどうかだけ</span>

<!-- 70秒 / 累計 7:50 -->

---

# PID のずれは、道の先を知らないせい

- PID は、ずれてから直す。カーブに入ると、いつも遅れて切る
- **カーブの曲がり具合から先にハンドルを足す**（フィードフォワード）と
  - 1.0 m → **0.14 m**（遅れ 0.1 秒）
- でも、遅れ 0.2 秒では外れる
- → **道を知る** と正確になる。**体を知る** と崩れなくなる

<span class="credit">同じ PID の設定に、その地点の曲がり具合に合うハンドル角を足した。調整の範囲を広げると PID は 0.6 m、先に足す形は 0.10 m になるが、遅れ 0.2 秒で外れるのは同じ。scripts/pid_feedforward.py</span>

<!-- 60秒 / 累計 8:50 -->

---

<!-- _class: small-text -->

# Pure Pursuit も、先を長く見れば崩れない

| 狙う点までの距離（時速 30 km で） | 遅れ 0.1 秒 | 0.2 秒 | 0.3 秒 |
|---|---:|---:|---:|
| 約 5 m（調整で選ばれた） | 5 cm | 外れた | 外れた |
| 約 9 m | 19 cm | 15 cm | 12 cm |
| 約 14 m | 64 cm | 53 cm | 45 cm |

<div class="cols">
<div>

![](img/lookahead.png)

</div>
<div>

- 先を長く見ると遅れに強いが、カーブで **ショートカット** してずれる
- 「一番正確な設定」だけ選ぶと、**ぎりぎりの設定** になる
- → 基準に「遅れが増えても大丈夫か」を入れる

</div>
</div>

<span class="credit">横ずれの 95 パーセンタイル。狙う点は上から 2 m＋0.4 秒分、4 m＋0.6 秒分、6 m＋0.9 秒分の先。図は遅れ 0.2 秒</span>

<!-- 70秒 / 累計 10:00 -->

---

<!-- _class: small-text -->

# 遅れは、多めに見積もるほうが安全

| MPC が思っている遅れ ＼ 本当の遅れ | 0.1 秒 | 0.2 秒 | 0.3 秒 |
|---|---:|---:|---:|
| 0.1 秒 | **3 cm** | 4 cm | 外れた |
| 0.2 秒 | 3 cm | **3 cm** | 6 cm |
| 0.3 秒 | 8 cm | 6 cm | **3 cm** |

- 0.1 秒の間違いなら、どちらでも数 cm
- 0.2 秒 **少なめ** だと道を外れる。0.2 秒 **多め** なら 8 cm
- 速さ 1.5 倍だと、0.1 秒 少なめで 2 m 前後、多めなら 7〜42 cm
- 代わりに、多めに見積もるとハンドルを細かく動かし続ける（乗り心地が悪い）

<span class="credit">実際の速さの横ずれ 95 パーセンタイル。速さ 1.5 倍の少なめは 1.7〜2.1 m。ハンドルの動く速さの平均は約 0.03 → 約 0.25 rad/秒（実際の速さ）</span>

<!-- 60秒 / 累計 11:00 -->

---

# 制御のずれも、道の余裕を食う

- 第 4 回：この道の余裕は中央値 2 m、1 割の地点で **0.9 m 未満**
- 余裕を食うものは 2 つ
  - 自分の位置のずれ：地図と見比べてから 50 m で 0.4 m
  - 制御のずれ：今日の結果
- PID の 1 m は、それだけで狭い所の余裕を使い切る
- 遅れを知っている MPC なら数 cm → 余裕のほとんどを **位置のずれ** に回せる

<span class="credit">位置のずれは第 4 回の lidar_slam の横方向 95 パーセンタイル。2 つのずれを単純に足せるとは限らないが、目安になる</span>

<!-- 60秒 / 累計 12:00 -->

---

# 試したのは、シミュレーションだけ

- 本物の車では試していない
- 車の式は簡単（タイヤが滑らない前提）。速い車や急ハンドルでは合わない
- 自分の位置は正確に分かる前提（第 4 回のずれは入れていない）
- 速さは記録通りに固定し、ハンドルだけを制御
- 1 本の道、各方式 1 つの作り方。設定の探し方で結果は変わりうる

<span class="credit">設定の探し方：PID 72 通り、Pure Pursuit 18 通り、MPC 12 通りの総当たり</span>

<!-- 50秒 / 累計 12:50 -->

---

# 大規模モデルの時代にも要るのか

- 画像から直接動きを出すモデル（VLA など）は、1 回の計算が遅い
- そこで **数秒先までの動きをまとめて出す**（action chunking）方式が使われている
- これは「遅れを見越して先の動きを決める」MPC と同じ考え方
- → モデルが変わっても、**自分の遅れを知る** 問題は残りそう

<span class="credit">VLA：Vision-Language-Action（画像と言葉から動きを出すモデル）。ここは予想。シリーズ後半の大規模モデル編で掘る</span>

<!-- 45秒 / 累計 13:35 -->

---

# まとめ

- 制御は「決めた道」を「体の動き」に変える最後の箱
- 遅れ 0.1 秒で調整すると、Pure Pursuit も MPC も数 cm で道に沿う
- その設定のまま遅れが 0.2 秒になると、遅れを知らない制御は **道を外れる**
- 控えめな設定なら外れにくいが、ずれは 10〜30 cm に増える
- 遅れを知っている MPC は、0.3 秒でも 3 cm
- 遅れは **多めに** 見積もる。調整は **遅れが増えても大丈夫か** で選ぶ

<!-- 45秒 / 累計 14:20 -->

---

<!-- _class: lead -->

# 結論

## 制御の上手さは、式の賢さより **自分の遅さを知っているか** で決まる

## 道を知ると正確になり、体を知ると崩れなくなる

<!-- 30秒 / 累計 14:50 -->

---

<!-- _class: small-text -->

# 試してみてください

```bash
git clone https://github.com/rsasaki0109/rsasaki-slides
cd rsasaki-slides/physical-ai-05-control
pip install numpy scipy osqp matplotlib
# 正解の軌跡 poses_05.txt と timestamps.txt の用意は scripts/README.md
python scripts/sim.py poses_05.txt timestamps.txt sim_result.json   # 調整と評価
python scripts/plot.py sim_result.json 1.0 delay.png                # 図
python scripts/robustness.py poses_05.txt timestamps.txt            # 控えめな設定、遅れの見積もり
python scripts/pid_feedforward.py poses_05.txt timestamps.txt sim_result.json
```

- github.com/osqp/osqp（MPC の最適化に使ったソルバ）
- github.com/rsasaki0109/lidar_slam

<!-- 30秒 / 累計 15:20 -->

---

<!-- _class: lead -->

# ありがとうございました

<!-- 残り時間は質疑 -->
