---
marp: true
theme: uncover
paginate: true
header: "フィジカル AI 勉強会 #2 センサ・キャリブレーション編"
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

<div class="series"><small>フィジカル AI 勉強会 #2</small>センサ・キャリブレーション編</div>

# ロボットの目と耳は、<br>ずれている

## 取り付けと時計を、わざとずらして測ってみた

@rsasaki0109

<!-- 20秒 / 累計 0:20 -->

---

# 自己紹介

- **佐々木 涼平**（X / GitHub: @rsasaki0109）
- 仕事はロボティクス関係
- ロボティクス系のオープンソース開発が好き
  - lidar_slam（LiDAR で地図と位置を作る OSS）
  - Calibrex（センサの取り付けがずれていないか調べる OSS）

<!-- 30秒 / 累計 0:50 -->

---

# 今日の話

1. センサを組み合わせるには「対応表」が要る
2. 何がずれるのか：位置・向き・時刻
3. 2.2 km の公開データに、わざとずれを入れた
4. 一番効くのは「向き」
5. ずれは、データから見つけられる

<!-- 20秒 / 累計 1:10 -->

---

# 組み合わせには対応表が要る

<div class="cols">
<div>

- 居場所は **LiDAR＋IMU** を組み合わせて推定（前回）
- センサは別々の場所・向きに付いている
- 時計も別々
- この対応（位置・向き・時刻）を求めるのが **キャリブレーション**

</div>
<div>

![](img/kitti_rig.png)

</div>
</div>

<span class="credit">右図：KITTI の車を上から見た配置（公開されている対応表の値）。IMU = Inertial Measurement Unit（加速度とジャイロ）。前提は、地図・自己位置・経路計画を部品に分けて組む方式</span>

<!-- 60秒 / 累計 2:10 / AI の人向けに: 画像と言語のマルチモーダルなら同じ画像を見ればよいが、ロボットのセンサは物理的に別の場所にある -->

---

# ずれるものは 3 つ

| 何が | 例 | どこで起きるか |
|---|---|---|
| 位置 | センサが 30 cm 後ろに付いている | 設計図と実物の差 |
| 向き | 1° 右を向いて付いている | ネジの締め方、ぶつけた後 |
| 時刻 | 時計が 50 ms 遅れている | センサごとの時計、通信の遅れ |

→ どれが、どのくらい効くのか？ **測ってみた**

<span class="credit">位置と向きをまとめて外部パラメータ（extrinsic）と呼ぶ。カメラの焦点距離などの内部パラメータは今回は扱わない</span>

<!-- 45秒 / 累計 2:55 -->

---

# ずれると、点が物からはみ出す

![h:400](img/projection_errors.png)

<span class="credit">KITTI のカメラ画像に LiDAR の点を重ねた（赤ほど近い）。今日の実験は LiDAR と IMU だが、ずれ方は同じ</span>

<!-- 45秒 / 累計 3:40 / 向き 1 度で車の輪郭から点が左にはみ出す。位置 1 m では近い物だけずれる。時刻 0.1 秒では、車が動いた分だけ全体がずれる -->

---

# 実験：正しい値をわざとずらす

- データ：前回と同じ **KITTI** の 2.2 km（車、LiDAR＋IMU）
- 推定：自作 OSS の lidar_slam（LiDAR＋IMU で位置を推定）
- やること：設定ファイルの取り付け位置・向き・時刻を少しずつずらす
- 測り方：**スタート地点だけ** 正解と合わせ、1 km 地点と終点のずれを見る
  - ロボットは出発点しか知らない、という状況

<span class="credit">KITTI raw 2011_09_30 drive 0018（odometry 05 番）。正解は GPS/INS（OXTS）。ずらし方は 21 通り、1 本 2 分前後</span>

<!-- 60秒 / 累計 4:40 / 前回は全体を一番合う向きに回して比べた。今回は回さない。向きのずれは、全体を回すと消えてしまうから -->

---

<!-- _class: small-text -->

# 一番効くのは「向き」

![h:380](img/end_error_bars.png)

→ **1 m の位置ずれより、1° の向きずれが効く**

<span class="credit">向き = 上から見た回転（ヨー）、傾き = 前後の傾き（ピッチ）。「なし」でも 17 m ずれるのは、スタートだけ合わせると途中の誤差が残るため</span>

<!-- 75秒 / 累計 5:55 -->

---

# 向きのずれは、進む方向を曲げる

![h:400](img/kitti05_yaw_error.png)

<span class="credit">上から見た軌跡、スタート地点だけ正解に合わせた。1° ずれると 100 m ごとに約 1.7 m 横にずれる</span>

<!-- 60秒 / 累計 6:55 / センサが「まっすぐ前に進んだ」と言っても、ロボットは 5° 斜めに進んだと思い込む。カニ歩きの地図ができる -->

---

# 位置と時刻は意外と効かない

<div class="cols">
<div>

- 位置：前後 1 m でも終点の差は 1 m 以内
- 時刻：**0.2 秒** まで影響なし、**0.5 秒** で崩れる
- ただし出力の時刻もずれる（時速 36 km・0.1 秒で 1 m）
- 手持ちやドローンでは効きやすい

</div>
<div>

![](img/time_offset.png)

</div>
</div>

<span class="credit">時刻は出力の時刻を戻して評価。上下 30 cm では 2 m。車は平面をゆっくり曲がるので、位置のずれが見えにくい</span>

<!-- 60秒 / 累計 7:55 -->

---

# ずれは、データから見つけられる

- LiDAR で測った回転と、IMU のジャイロで測った回転は一致するはず
- 合わなければ、向きがずれている
- 自作 OSS の **Calibrex** で、ずらした設定を調べさせた

| 入れたずれ | Calibrex が測ったずれ | 判定 |
|---|---:|---|
| なし | 0.05° | 合格 |
| 向き 1° | 0.95° | 合格 |
| 向き 2° | 1.95° | 注意 |
| 向き 5° | 4.95° | **不合格** |

<span class="credit">calibrex check、最初の 120 秒で約 3.5 分。傾き 1° / 2° も 1.02° / 2.02° と測れた</span>

<!-- 75秒 / 累計 9:10 / 正解（GPS）を使わずに、センサどうしを比べるだけで見つけている -->

---

# 正直に：1° のずれも「合格」になる

<div class="cols">
<div>

- 量は 0.05° の精度で測れている
- でも合格ラインは **1.5°**
- 1° でも終点は 17 → 21 m に悪化
- **どこまで許すかは用途で決める**

</div>
<div>

![](img/calibrex_check.png)

</div>
</div>

<span class="credit">1.5° は点群の歪み補正なし（KITTI の設定）での下限。位置（x, y, z）は平らな道の動きでは決まらず「判定しない」と表示される</span>

<!-- 60秒 / 累計 10:10 -->

---

# 他の OSS と比べると

- LiDAR と IMU のずれを求める既存 OSS：**LI-Init**（香港大学）
- 手持ちで 15 分歩いたデータで、両方の答えを使い、学習に使わなかった区間で答え合わせ

| | 回転速度の食い違い（小さいほど良い） |
|---|---:|
| Calibrex | **0.012 rad/s** |
| 設計値のまま | 0.030 rad/s |
| LI-Init | 0.148 rad/s |

<span class="credit">RTK-SLAM データセット stadtgarten_seq2（Livox MID360）。判定基準は結果を見る前に固定して公開。LI-Init は既定パラメータで 1 回だけ実行。車のデータでは LI-Init は答えを返さず、Calibrex も向きの一部は「判定できない」</span>

<!-- 60秒 / 累計 11:10 / これは Calibrex リポジトリの公開ベンチマーク（判定基準を先に固定する方式）の数字。LI-Init の設定を詰め切れていない可能性はある -->

---

# 大規模モデルの時代にも要るのか

- 画像から直接動きを出すモデルでも、カメラの位置が変われば見え方が変わる
- 学習時と違う付け方をすれば、性能が落ちうる
- → 「ずれ」の問題は、形を変えて残りそう
- **測れる・見つけられる** ことの価値は残りそう

<span class="credit">ここは予想。シリーズ後半の大規模モデル編で掘る</span>

<!-- 60秒 / 累計 12:10 -->

---

# まとめ

- センサを組み合わせるには、位置・向き・時刻の対応表が要る
- 2.2 km で試すと、**1° の向きずれ** が 1 m の位置ずれより効いた
- 時刻のずれは 0.2 秒までは平気、0.5 秒で崩れた（この条件では）
- ずれはセンサどうしを比べて見つけられる。ただし「合格」の幅は用途で決める
- 公開データと OSS で、誰でも同じ数字を再現できる

<!-- 45秒 / 累計 12:55 -->

---

<!-- _class: lead -->

# 結論

## 取り付けの **向き** は、位置より効く

## ずれはデータから見つけられる。許す幅は自分で決める

<!-- 30秒 / 累計 13:25 -->

---

<!-- _class: small-text -->

# 試してみてください

```bash
pip install lidarslam calibrex evo
# KITTI 05 の用意は前回（#1）のスライドと同じ
# 取り付けをずらした設定を作る（このスライドの configs/）
python configs/make_perturbed_configs.py
python -m lidarslam odometry kitti05/bag --params yaw5.yaml --out run_yaw5 \
    --lidar-topic /kitti/velo --imu-topic /kitti/imu
python configs/evaluate_start_aligned.py yaw5
# ずれを見つける
calibrex check kitti05/bag --tf configs/calibrex_frames_kitti.yaml \
    --max-duration-s 120 --pairs imu-lidar
```

- github.com/rsasaki0109/lidar_slam ・ github.com/rsasaki0109/Calibrex
- github.com/hku-mars/LiDAR_IMU_Init

<!-- 30秒 / 累計 13:55 -->

---

<!-- _class: lead -->

# ありがとうございました

<!-- 残り時間は質疑 -->
