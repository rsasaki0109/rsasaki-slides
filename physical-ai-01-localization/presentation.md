---
marp: true
theme: uncover
paginate: true
header: "フィジカル AI 勉強会 #1 ローカリゼーション編"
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
  .win {
    color: #00876a;
    font-weight: bold;
  }
---

<!-- _class: lead -->
<!-- _paginate: false -->
<!-- _header: "" -->

<div class="series"><small>フィジカル AI 勉強会 #1</small>ローカリゼーション編</div>

# ロボットは<br>自分の居場所をどう知るか

## 2.2 km の公開データで、手がかりごとのズレを測ってみた

@rsasaki0109

<!-- 20秒 / 累計 0:20 -->

---

# 自己紹介

- **佐々木 涼平**（X / GitHub: @rsasaki0109）
- 仕事はロボティクス関係
- ロボティクス系のオープンソース開発が好き
  - lidar_slam（LiDAR で地図と位置を作る OSS）
  - visloc-rs（カメラで位置を推定する OSS）

<!-- 30秒 / 累計 0:50 -->

---

# 今日の話

1. なぜロボットに「居場所」が要るのか
2. 手がかりは 4 つ：GPS・IMU・LiDAR・カメラ
3. 公開データ 2.2 km で、実際にズレを測る
4. ズレを減らす工夫：点の時刻と、来た道の補正
5. 大規模モデルの時代にも要るのか

<!-- 20秒 / 累計 1:10 -->

---

# なぜ「居場所」が要るのか

- 従来型のロボットは **地図の上の座標** で動く
  - 「(12.3 m, 4.5 m) まで行け」「この線から 0.5 m 離れろ」
- 自分の座標を間違えると、正しい地図でも事故る
  - 1 m ズレれば、壁や歩道に 1 m めり込んだつもりで動く
- この「自分の座標を知る」がローカリゼーション（自己位置推定）

<span class="credit">今日の話は、大規模モデル以前のモジュール型ナビゲーション（地図・自己位置・経路計画を部品に分けて組む方式）が前提</span>

<!-- 60秒 / 累計 2:10 / AI の人向けに: 画像分類なら1枚ずつ独立。ロボットの位置は前の推定の上に積み上がるので、誤差が溜まる -->

---

<!-- _class: small-text -->

# 手がかりは 4 つ

| 手がかり | 何がわかる | 得意 | 苦手 |
|---|---|---|---|
| GPS | 地球上の絶対位置 | 誤差が溜まらない | トンネル・ビル街・屋内 |
| IMU（加速度とジャイロ） | 揺れ・回転・加速 | 一瞬の動きに強い、どこでも動く | 積分すると誤差が爆発 |
| LiDAR | 周りの形の 3D 点群 | 正確な距離、暗くても動く | 高価、形のない場所（長い廊下） |
| カメラ | 周りの見た目 | 安い、情報が多い | 暗さ・逆光、距離が直接出ない |

→ 1 つで万能なものはない。**組み合わせる**のが基本

<span class="credit">LiDAR = Light Detection and Ranging（光で距離を測るセンサ）/ IMU = Inertial Measurement Unit（慣性計測装置）</span>

<!-- 75秒 / 累計 3:25 -->

---

<!-- _class: small-text -->

# LiDAR は、光の往復時間で距離を測る

<div class="cols">
<div>

![](img/lidar_principle.png)

- 64 本の光を縦に並べ、**1 秒に 10 回転**
- 1 回転で **約 12.6 万点**
- 暗くても測れる。色はわからない

</div>
<div>

![](img/lidar_scan3d.png)

</div>
</div>

<span class="credit">KITTI の LiDAR は Velodyne HDL-64E。点の数は KITTI 05 の 401 回転の中央値（126,335 点）</span>

<!-- 60秒 / 累計 4:25 / 色は高さ。オレンジの点が車の屋根の LiDAR。車のまわりの丸い穴は、車体に遮られて光が届かない範囲 -->

---

<!-- _class: small-text -->

# 実験：公開データで本当に測る

<div class="cols">
<div>

- **KITTI**：ドイツの街を車で走った公開データ
- 05 番の走行：**2.2 km・約 5 分**、同じ交差点を何度も通る
- 正解の位置：高精度の GPS と IMU を組み合わせた装置（GPS/INS）
- ズレの測り方：軌跡を正解に重ね、**位置のズレを二乗平均**（APE：絶対位置誤差）

</div>
<div>

<img src="img/kitti05_frame.png" style="height: 420px; width: auto;">

</div>
</div>

<span class="credit">KITTI raw 2011_09_30_drive_0018（= odometry 05）, CC BY-NC-SA 3.0 / 評価は evo（SE(3) で位置合わせ）。右図は 180 枚目</span>

<!-- 50秒 / 累計 5:15 -->

---

# IMU だけだと

![bg right:55% fit](img/kitti05_imu_only.png)

正解の初期位置・速度から、加速度とジャイロだけで積分

| 経過 | 位置のズレ |
|---|---:|
| 10 秒 | 0.6 m |
| 60 秒 | 29 m |
| 120 秒 | 208 m |
| 最後 | 数 km 先 |

→ **短時間専用**。他の手がかりで毎回直す必要がある

<!-- 60秒 / 累計 6:15 / 加速度を2回積分するので、小さなバイアスが時間の2乗で効く -->

---

<!-- _class: small-text -->

# LiDAR で自分の動きを測る

<div class="cols">
<div>

1. 0.1 秒ごとに周りの 3D 点群が取れる
2. 前の点群と今の点群を **ぴったり重なるようにずらす**
3. ずらした量 ＝ その間に自分が動いた量
4. それを足し続けると軌跡になる

</div>
<div>

![](img/scan_align.png)

</div>
</div>

- 重ね合わせの定番が ICP（Iterative Closest Point：一番近い点同士を対応させ、ずらしては繰り返す）
- IMU を足すと、急な動きや形の乏しい場所に強くなる

<span class="credit">右図：KITTI 05 の 180 枚目と 185 枚目（0.5 秒差）の高さ 0.3〜2.5 m の点。ずらす量は lidar_slam の推定値</span>

<!-- 60秒 / 累計 7:15 -->

---

<!-- _class: small-text -->

# 比べた OSS（全部オープンソース）

| 名前 | 使う手がかり | 作者 |
|---|---|---|
| KISS-ICP | LiDAR のみ | ボン大学 |
| RKO-LIO | LiDAR＋IMU | ボン大学 |
| lidar_slam | LiDAR＋IMU（RKO-LIO を改造）＋ループ閉じ込み | 自分 |
| ORB-SLAM3 | ステレオカメラ＋ループ閉じ込み | サラゴサ大学 |
| visloc-rs | ステレオカメラ＋ループ閉じ込み | 自分 |

- 公平にするため：**同じデータ・同じ正解・同じ評価スクリプト**
- KISS-ICP・RKO-LIO は作者の既定設定。自作の 2 つは KITTI 向けに設定

<!-- 45秒 / 累計 8:00 -->

---

<!-- _class: small-text -->

# 結果：LiDAR＋IMU が強い

| 手法 | 05 番（2.2 km） | 07 番（0.7 km） |
|---|---:|---:|
| IMU だけ | 1600 m | 33 m |
| KISS-ICP（LiDAR） | 3.37 m | 0.62 m |
| RKO-LIO（LiDAR＋IMU） | 2.36 m | 0.56 m |
| **lidar_slam（LiDAR＋IMU）** | <span class="win">1.80 m</span> | <span class="win">0.37 m</span> |

→ 2.2 km 走って平均 2 m 前後。**全長の 0.1 %**

<span class="credit">APE（絶対位置誤差）の RMSE。正解は KITTI 付属の GPS/INS（OXTS）。RKO-LIO 0.4.3 / KISS-ICP 1.3.0 / lidar_slam はオドメトリ部（rko_lio フォーク）で計測</span>

<!-- 75秒 / 累計 9:15 -->

---

# 全体ではほぼ重なる

![h:470](img/kitti05_traj.png)

<!-- 30秒 / 累計 9:45 / 2.2 km の地図スケールだと全部重なって見える。差はゴールで見る -->

---

<!-- _class: small-text -->

# 終点で差が出る

![bg right:50% fit](img/kitti05_traj_zoom.png)

ゴールでの **水平方向** のズレ

| 手法 | ズレ |
|---|---:|
| KISS-ICP | 6.1 m |
| RKO-LIO | 2.1 m |
| lidar_slam | 1.9 m |
| ＋来た道で補正 | **0.6 m** |

→ 車線 1 本分の差。
地図を座標で使うなら効く

<span class="credit">高さも含めると RKO-LIO 3.0 m、lidar_slam 3.5 m、来た道で補正すると 2.7 m</span>

<!-- 45秒 / 累計 10:30 -->

---

# 1 回転の間にも、車は進む

<div class="cols">
<div>

- LiDAR は 0.1 秒かけて 1 周する
- その間に車は **約 0.8 m** 進む
- 最初と最後の点は、違う場所から測っている
- 1 枚の写真のように扱うと、点群がゆがむ

</div>
<div>

![](img/scan_time.png)

</div>
</div>

<span class="credit">KITTI 05 の 190 枚目（時速 28 km、この走行の平均）。高さ 0.3〜2.5 m の点を、測った時刻で色分け。KITTI の LiDAR は真後ろから時計回りに回る</span>

<!-- 45秒 / 累計 11:15 / 写真のシャッターが 0.1 秒開いている間に車が動く、と同じ -->

---

<!-- _class: small-text -->

# 点の時刻を補うと、本家に勝つ

- KITTI は点の時刻がない → **向きから時刻を計算** する（lidar_slam の機能）

| | 05 位置のズレ | 05 ドリフト | 07 位置のズレ | 07 ドリフト |
|---|---:|---:|---:|---:|
| RKO-LIO（本家） | 2.36 m | 0.80% | 0.56 m | 0.62% |
| lidar_slam | **1.80 m** | **0.74%** | **0.37 m** | **0.49%** |

- マス目の大きさを変えた **5 回とも**、ズレ・ドリフトが本家より小さい
- 本家も時刻入りのデータなら良くなる（05：2.25 m / 0.63%）

<span class="credit">ドリフト＝100〜800 m 走るごとのズレの割合（KITTI の指標）。設定 azimuth_spin: clockwise、centered_voxel_downsample: false。マス目 0.9〜1.1 m。向きを逆にすると 1.33% に悪化</span>

<!-- 60秒 / 累計 12:15 -->

---

<!-- _class: small-text -->

# 来た道に気づいて直す

- それでもズレは少しずつ溜まる
- 「前に来た場所だ」と気づいたら、軌跡のつじつまを合わせる（ループ閉じ込み）

<div class="cols" style="grid-template-columns: 1.6fr 1fr">
<div>

| lidar_slam（05 番） | ズレ |
|---|---:|
| ループ閉じ込みなし | 2.53 m |
| あり（正しい 5 か所） | **2.06 m** |
| あり（1 か所を取り違えた場合） | 3.00 m |

</div>
<div>

<img src="img/loop_map.png" style="height: 290px; width: auto;">

</div>
</div>

→ **そっくりな別の場所を「来た道」と取り違えると、なしより悪化**

<span class="credit">取り違えた所は点群の一致度がむしろ良く（実際は 5 m 離れた場所）、判定のしきい値では防げない</span>

<!-- 60秒 / 累計 13:15 / 「なし」の 2.53 m は地図作成コマンド（lidarslam map）の生軌跡。オドメトリ単体の 2.51 m と実行経路が違うため僅差 -->

---

<!-- _class: small-text -->

# 近い点どうしで合わせると、ズレ 3 割減

- ゴール付近は高さが 4 m ずれ、箱ごとの分布で合わせる方式では重ならない
- 近い点どうしを対応させて寄せる方式なら → 戻った道に気づける

| lidar_slam（05 番） | 気づけた所 | ズレ |
|---|---:|---:|
| ループ閉じ込みなし | – | 2.53 m |
| 分布で合わせる（NDT） | 5 か所 | 2.06 m |
| 近い点どうし（small_gicp） | 17 か所（すべて正しい） | 1.73 m |
| ＋点の時刻の補正 | 18 か所（すべて正しい） | **1.64 m** |

→ **合わせ方の選び方で、気づける場所の数が変わる**

<span class="credit">lidar_slam の既定は small_gicp（OSS）。07 番は 0.34 m（本家のオドメトリ 0.56 m）。lidar_slam PR #770</span>

<!-- 45秒 / 累計 14:00 / 取り違え 0 か所は正解の軌跡と 1 か所ずつ照合して確認。同じ入力の再実行でも 1.83 m -->

---

<!-- _class: small-text -->

# カメラだけでも、ズレは 1 m 以内

- ステレオカメラ（左右 2 台）なら距離もわかる
- 3 つとも **ループ閉じ込みあり**。正解と採点も同じ

| ループ閉じ込みあり | 05 番 全体 | 05 番 水平だけ | 07 番 全体 | 07 番 水平だけ |
|---|---:|---:|---:|---:|
| lidar_slam（LiDAR＋IMU） | 1.64 m | **0.36 m** | **0.34 m** | **0.28 m** |
| ORB-SLAM3（カメラだけ） | 0.94 m | 0.93 m | 0.52 m | 0.48 m |
| visloc-rs（カメラだけ） | **0.85 m** | 0.80 m | 0.41 m | 0.37 m |

→ **水平は LiDAR が一番正確**。05 番の LiDAR のズレは、ほとんどが高さ

<span class="credit">APE（絶対位置誤差）の RMSE。正解は KITTI 付属の GPS/INS（OXTS）。同じ時刻（05 番 1,125 点、07 番 377 点）で比較。ORB-SLAM3 は付属の KITTI 用設定で 5 回の中央値（07 番は 1 回だけ 5.27 m に失敗）。visloc-rs は SuperPoint/LightGlue の特徴点（事前に CPU で抽出）、設定はこの 2 本で調整</span>

<!-- 60秒 / 累計 15:00 -->

---

# 大規模モデルの時代にも要る？

- 言葉で指示して動くロボット（VLA：視覚・言語・行動モデル）は、座標を使わず **見た目から直接** 動くものもある
  - 「赤いドアの前まで行って」
- それでも
  - 倉庫・道路では「どこにいるか」を説明・監査できる必要がある
  - 学習データづくりやシミュレータでは、正しい位置が要る
- → 使われ方は変わるかもしれない。**測れる精度** の価値は残りそう

<!-- 75秒 / 累計 16:15 / ここは予想。シリーズ後半の大規模モデル編で掘る -->

---

# まとめ

- 居場所の手がかりは GPS・IMU・LiDAR・カメラ。**組み合わせ** が基本
- IMU だけだと 2 分で 200 m ズレる
- LiDAR＋IMU なら 2.2 km で平均 2 m 前後
- 点の時刻を補うと、本家よりズレが小さい（2.36 → 1.80 m）
- ループ閉じ込みは取り違えると逆効果。合わせ方で 2.53 → 1.64 m
- ステレオカメラだけでもズレは 1 m 以内。水平は LiDAR が一番正確
- 公開データと OSS で、誰でも同じ数字を再現できる

<!-- 45秒 / 累計 17:00 -->

---

<!-- _class: lead -->

## 結論

# 居場所は 1 つのセンサでは決まらない<br>組み合わせて、正解と比べて測る

モジュール型のロボットでは、測れた精度がそのまま安全につながる

<!-- 30秒 / 累計 17:30 -->

---

<!-- _class: small-text -->

# 試してみてください

```bash
git clone --recursive https://github.com/rsasaki0109/lidar_slam
CMAKE_BUILD_PARALLEL_LEVEL=1 pip install ./lidar_slam/core evo
# KITTI raw を rosbag に（lidar_slam 付属スクリプト）
python lidar_slam/scripts/fetch_kitti_raw_drive.py \
    2011_09_30 0018 kitti05 --voxel 0
python -m lidarslam odometry kitti05/bag --out run \
    --params configs/lidarslam_kitti.yaml
python configs/evaluate.py lidar_slam=run/odometry_tum.txt
```

- 正解の作り方・カメラの採点まで：このスライドの configs/README.md
- github.com/rsasaki0109/lidar_slam
- github.com/rsasaki0109/visloc-rs
- github.com/PRBonn/kiss-icp ・ github.com/PRBonn/rko_lio
- github.com/UZ-SLAMLab/ORB_SLAM3

<!-- 30秒 / 累計 18:00 -->

---

<!-- _class: lead -->
<!-- _paginate: false -->

# ありがとうございました

次回：センサ・キャリブレーション編<br>「ロボットの目と耳は、ずれている」

<!-- 残り時間は質疑 -->
