---
marp: true
theme: uncover
paginate: true
header: "フィジカル AI 勉強会 #4 ナビゲーション編"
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

<div class="series"><small>フィジカル AI 勉強会 #4</small>ナビゲーション編</div>

# 地図は、見比べ続けないと<br>役に立たない

## 2.2 km の道で「地図を見ずに何 m 走れるか」を測った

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

1. ナビゲーションは「見る」と「決める」のつなぎ目
2. 地図があっても迷う理由
3. 道には、どれだけ余裕があるか
4. 自分の位置は、走るほどずれる
5. 何 m ごとに地図と見比べればよいか

<!-- 20秒 / 累計 1:10 -->

---

<!-- _class: small-text -->

# 見る・決める・動かす（前回のおさらい）

| | 見る（認識） | 決める（計画） | 動かす（制御） |
|---|---|---|---|
| 自動運転 | 車や車線を見つける | 止まる・車線変更 | ハンドル |
| ロボット | 物の位置を測る | 掴む場所を決める | モーター |
| 人間 | 目・耳 | 脳で考える | 筋肉 |

- ナビゲーション＝**地図の上で、自分の位置から目的地までの道を決める**
- 「見る」で得た自分の位置が、「決める」の出発点になる
- 前の箱の間違いは、後ろの箱で取り返せない

<span class="credit">今日の話は、大規模モデル以前のモジュール型ナビゲーション（地図・自己位置・経路計画を部品に分けて組む方式）が前提</span>

<!-- 50秒 / 累計 2:00 -->

---

# 地図があっても迷う理由

- **自分の位置がずれる**：地図は正しくても、自分が地図のどこにいるか間違える
- **地図が古い**：工事、駐車車両、季節で、周りが変わる
- **余裕が足りない**：狭い道では、少しのずれではみ出す

→ 今日は 1 つ目と 3 つ目が中心。2 つ目は最後に少し

<!-- 45秒 / 累計 2:45 / カーナビで「道は合っているのに、1 本隣の道にいることになっている」のが 1 つ目 -->

---

<!-- _class: small-text -->

# 実験：本物の道と、本物のずれ

<div class="cols" style="grid-template-columns: 1.3fr 1fr">
<div>

- データ：これまでと同じ **KITTI** の 2.2 km（住宅街）
- 地図：車の **LiDAR**（光で距離を測るセンサ）277 回分から、障害物の地図を作る
- 車：幅 1.8 m。実際に走った道を「計画した道」とする
- ずれ：第 1 回で比べた自己位置推定 OSS の **実際の** ずれを使う
- 問い：地図と見比べたあと、横のずれが道の余裕を超えるまでに何 m 走れるか

</div>
<div>

![](img/map_build.png)

</div>
</div>

<span class="credit">KITTI raw 2011_09_30 drive 0018（odometry 05 番）。地図は地面から 0.3〜2 m の高さの点、0.2 m の格子、別々の 3 回以上の計測で写った所だけ（走る車の跡を除くため）</span>

<!-- 60秒 / 累計 3:45 -->

---

# 道の余裕は、だいたい 2 m

![h:420](img/map_room.png)

<span class="credit">余裕＝近いほうの障害物までの距離 − 車幅の半分 0.9 m。中央値 2.0 m、1 割の地点で 0.9 m 未満。左右の空きは中央値 7.7 m</span>

<!-- 60秒 / 累計 4:45 -->

---

<!-- _class: small-text -->

# 自分の位置は、走るほどずれる

| 地図と見比べてから | 10 m | 50 m | 100 m | 200 m | 400 m |
|---|---:|---:|---:|---:|---:|
| lidar_slam（LiDAR＋IMU） | **0.12 m** | **0.39 m** | **0.62 m** | **1.2 m** | **1.9 m** |
| RKO-LIO（LiDAR＋IMU） | 0.16 m | 0.52 m | 0.95 m | 2.5 m | 4.9 m |
| KISS-ICP（LiDAR のみ） | 0.15 m | 0.51 m | 1.1 m | 2.7 m | 5.9 m |
| IMU だけ | 0.21 m | 1.4 m | 5.0 m | 27 m | 121 m |

- LiDAR を使えば、100 m 走っても横に 1 m 前後
- IMU（加速度とジャイロ）だけでも 10 m なら大差ない。その先で急にずれる

<span class="credit">横方向（進行方向と直角）のずれの 95 パーセンタイル。KITTI 05 の全区間で、区間の始めに位置と向きを正解に合わせた（IMU だけは速度も）。LiDAR の 3 つは第 1 回と同じ実行結果</span>

<!-- 60秒 / 累計 5:45 -->

---

# 正しく付けた LiDAR なら、外れにくい

![h:390](img/off_lane.png)

<span class="credit">ずれた側の余裕を超えた地点の割合。車が通れたのに余裕がマイナスの 1.8% の地点（地図の誤り）は除外</span>

<!-- 45秒 / 累計 6:30 -->

---

<!-- _class: small-text -->

# LiDAR なら、100 m ごとの確認で十分

| 地図と見比べる間隔 | 50 m | 100 m | 200 m | 400 m |
|---|---:|---:|---:|---:|
| lidar_slam | **0.1%** | **0.1%** | **0.8%** | **2.5%** |
| RKO-LIO | **0.1%** | 0.5% | 2.0% | 9.3% |
| KISS-ICP | **0.1%** | 0.5% | 2.7% | 14% |
| IMU だけ | 0.7% | 5.6% | 22% | 48% |

- 100 m は、この車の速さ（平均 時速 28 km）で **約 13 秒**
- 地図と LiDAR の形を見比べる自己位置推定は、これを毎秒やっている
- 問題は **見比べられない区間**：地図にない場所、形の特徴がない場所
  - LiDAR も効かないと、IMU だけでつなげるのは 50 m ほど

<span class="credit">数字は、はみ出す地点の割合（区間の途中もすべて数える）</span>

<!-- 75秒 / 累計 7:45 -->

---

# 取り付けが 5° ずれると、すぐ外れる

<div class="cols">
<div>

- 第 2 回：LiDAR の向きを 5° ずらして付けた lidar_slam
- 同じように重ねると、**25 m で約 1 割、50 m で 3 割近く** がはみ出す
- 10 m 走っただけで横に約 1 m ずれる
- → 地図があっても、**センサの付け方** で迷う

</div>
<div>

![](img/yaw5_drift.png)

</div>
</div>

<span class="credit">第 2 回の「向き 5°」と同じ実行結果。左に 5° で 8.7%・30%、右に 5° で 10.5%・25%。図は左。正しい取り付けは 50 m で 0.1%</span>

<!-- 50秒 / 累計 8:35 / 見るの段のずれが、決めるの段で道を外れる形で出てくる -->

---

<!-- _class: small-text -->

# 数分では、地図の古さは見えない

- この道は、同じ通りを 1〜4 分後にもう一度通る
<div class="cols">
<div>

- 1 回目の地図と 2 回目の LiDAR を比べた
  - 違っていた所：**5.9〜7.8%**
  - 同じ回の中で比べても：**4.6〜6.8%**（測り方の誤差）
- → 差は 1 ポイントほど。数分では誤差と見分けられない

</div>
<div>

![](img/stale_split.png)

</div>
</div>

- 地図が古くなるのは日・月の単位（工事、駐車、季節）。今回は見られない

<span class="credit">もう一方の回の LiDAR が 1 m 以上奥まで通り抜けた障害物格子の割合。約 600 m²。どちらも 1 回おきの計測、組み合わせ 4 通り</span>

<!-- 60秒 / 累計 9:35 / 同じ回の中の差（測り方の誤差）と比べないと、変化を見誤る -->

---

# 見たのは、1 本の道の横ずれだけ

- 地図だけを見て走る想定
  - 実際のロボットは、今見えている障害物を避けながら走る（「見る」の仕事）
  - だから「はみ出す」は「ぶつかる」ではなく、**避ける仕事が増える** 地点
- 前後のずれは見ていない。曲がり角を間違える原因になる
- 1 本の道、1 台の車、住宅街だけ

<span class="credit">車の中心はカメラの位置で近似。地図は 10 回に 1 回の計測から作った</span>

<!-- 60秒 / 累計 10:35 -->

---

# 大規模モデルの時代にも要るのか

- 地図を使わず、画像から直接ハンドルを出すモデルも出てきた
- それでも「今、道のどこにいるか」を中で持たないと、道を外れる
- 地図を持つ方式でも、持たない方式でも、**ずれをどこで直すか** は同じ問題
- → 「何 m ごとに確かめれば安全か」を測る考え方は残りそう

<span class="credit">ここは予想。シリーズ後半の大規模モデル編で掘る</span>

<!-- 45秒 / 累計 11:20 -->

---

# まとめ

- ナビゲーションは、地図の上の自分の位置から始まる
- この道の余裕は中央値 2 m、1 割の地点で 0.9 m 未満
- LiDAR の自己位置推定でも、走るほどずれる（100 m で横に 1 m 前後）
- LiDAR なら、**100 m ごとに地図と見比べれば** はみ出すのは 0.5% 以下
- IMU だけでつなげるのは 50 m ほど。100 m だと 6% がはみ出す
- 取り付けが 5° ずれると、25 m で約 1 割がはみ出す

<!-- 45秒 / 累計 12:05 -->

---

<!-- _class: lead -->

# 結論

## 地図は「持つ」ものではなく **見比べ続ける** もの

## 見比べられない区間の長さが、迷うかどうかを決める

<!-- 30秒 / 累計 12:35 -->

---

<!-- _class: small-text -->

# 試してみてください

```bash
git clone https://github.com/rsasaki0109/rsasaki-slides
cd rsasaki-slides/physical-ai-04-navigation
# 用意するもの（データ、第 1 回の実行結果）は scripts/README.md
python scripts/build_map.py raw poses_05.txt map.npz    # LiDAR から障害物の地図
python scripts/lateral_clearance.py                     # 道の余裕
python scripts/drift.py gt_tum.txt lateral.npz kitti_raw \
    lidar_slam=run/odometry_tum.txt imu                 # 横のずれと、はみ出し
python scripts/stale_map.py map.npz raw poses_05.txt    # 地図の変化
```

- github.com/rsasaki0109/lidar_slam
- github.com/PRBonn/kiss-icp ・ github.com/PRBonn/rko_lio

<!-- 30秒 / 累計 13:05 -->

---

<!-- _class: lead -->

# ありがとうございました

<!-- 残り時間は質疑 -->
