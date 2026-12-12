---
marp: true
theme: uncover
paginate: true
header: "LiDAR SLAM × 3DGS"
footer: "@rsasaki0109 / 3DGS Meetup vol.3 LT"
style: |
  section {
    font-family: 'Noto Sans JP', 'Hiragino Sans', sans-serif;
    font-size: 28px;
  }
  section.lead h1 {
    font-size: 1.7em;
  }
  section.lead h2 {
    font-size: 1.0em;
    font-weight: normal;
  }
  section.small-text {
    font-size: 23px;
  }
  table {
    font-size: 0.8em;
  }
  .credit {
    font-size: 0.55em;
    color: #888;
  }
---

<!-- _class: lead -->
<!-- _paginate: false -->
<!-- _header: "" -->

# 3DGS のカメラ姿勢、<br>LiDAR SLAM で作ると何が違う？

## 「スケール」以外で、実際に検証してわかったこと

@rsasaki0109

<!-- 15秒 / 累計 0:15 -->

---

# 自己紹介

- **佐々木 涼平**（X: @rsasaki010 / GitHub: @rsasaki0109）
- 仕事はロボティクス関係
- ロボティクス系のオープンソース開発が好き

<!-- 15秒 / 累計 0:30 -->

---

# 問い

「カメラだけの SfM はスケール不定」は **みんな知っている**

知りたいのはその先

- IMU で **後からスケールを合わせれば** SfM で十分？
- 姿勢の誤差は 3DGS の **どこに出る**？

<!-- 30秒 / 累計 1:00 -->

---

<!-- _class: small-text -->

# 検証の条件

- **KITTI raw 0018**、左カラー画像 **199 枚**（約 290 m、90° 右折 1 回）
- 同じ画像・同じ学習器で **カメラ姿勢だけ** 4 通り
  - 真値: GPS/INS（OXTS）
  - **LiDAR + IMU**: lidar_slam（オドメトリのみ）→ 外部校正で画像姿勢
  - **ステレオ + IMU**: visloc-rs VI-SLAM
  - **カメラだけ SfM**: COLMAP（pycolmap 4.2、逐次マッチ、内部パラメータ固定）
- 初期点群: LiDAR 点群（SfM は普段どおり自身の疎点群）
- 学習: visloc-rs `gsplat_train` 7,000 step、**8 枚に 1 枚（25 枚）は学習に使わず評価**
- 評価を 2 通り: **自分の姿勢で描画**（ふつうの評価）／**真の位置で描画**（ロボット・シミュレータの使い方）

<!-- 45秒 / 累計 1:45 / 真の位置 = 真値の位置を相似変換 1 個でその地図に合わせたもの -->

---

<!-- _class: small-text -->

# 知見①: SfM のスケールは途中で変わる

![h:350](img/traj_scale.png)

右折で局所スケールが **×1.8 跳ぶ** → 後から IMU で「スケール 1 個」掛けても直らない
最良の相似変換で重ねた誤差: LiDAR+IMU **0.23 m**、ステレオ+IMU **0.28 m**、SfM **1.8〜24 m**（マッチ範囲の設定次第）

<!-- 60秒 / 累計 2:45 / IMU は後付けでなく最適化の中に入れて初めて効く。VI-SLAM は LiDAR とほぼ同等 -->

---

<!-- _class: small-text -->

# 知見②: ふつうの PSNR では差が見えない

| カメラ姿勢 | 軌跡誤差 | 自分の姿勢で描画 | **真の位置で描画** | 深度が LiDAR と ±5% 一致 |
|---|---:|---:|---:|---:|
| 真値 GPS/INS | – | 18.9 dB | 18.9 dB | 43% |
| LiDAR + IMU | 0.23 m | 19.5 dB | **15.1 dB** | 48% |
| ステレオ + IMU | 0.28 m | 19.5 dB | **14.8 dB** | 49% |
| SfM（マッチ 20 枚） | 1.8 m | 19.1 dB | **11.4 dB** | 25% |
| SfM（マッチ 10 枚） | 23 m | 19.0 dB | **8.4 dB** | 7% |

- 自分の姿勢での PSNR は **全部 約 19 dB**（真値姿勢がむしろ最低）
- 真の位置で描くと差が出る: **0.23 m のズレでも −4 dB**
- SfM に後からスケールを掛け LiDAR 点群で初期化しても真の位置で 8.3 / 11.4 dB → **原因は初期点群でなく姿勢**

<!-- 60秒 / 累計 3:45 / 3DGS は姿勢のズレごと辻褄を合わせてしまう。評価 25 視点の平均 -->

---

# 見た目で比べると

![h:420](img/renders.png)

<span class="credit">KITTI raw (CC BY-NC-SA 3.0)</span>

<!-- 35秒 / 累計 4:20 / SfM は自分の姿勢だと綺麗、真の位置だと崩壊 -->

---

<!-- _class: small-text -->

# LiDAR ならではの上乗せ

**初期化**（別データ: Livox + カメラ、30 視点、学習視点の PSNR）

| 初期ガウシアン | PSNR |
|---|---:|
| ランダム | 約 15 dB |
| **LiDAR 地図点群** | 約 20.5 dB（**+5.5 dB**） |
| LiDAR + densification | 約 24.8 dB |

**LiDAR 深度で教師あり学習**: 学習外 6 視点の深度誤差 **21 m → 0.38 m**

代わりに PSNR −1 dB（近接・高重複な別シーンでは −0.2 dB）

<!-- 35秒 / 累計 4:55 -->

---

# メートルの 3DGS = シミュレータになる

![h:300](img/kitti_3dgs_drive_sim.gif)

KITTI 2.2 km を 3DGS 化し、レンダ画像の位置推定だけで完走
**平均誤差 0.25 m**（車輪オドメトリのみだと 389 m ずれる）

<span class="credit">KITTI raw (CC BY-NC-SA 3.0) / RobotNativeEngine で走行</span>

<!-- 35秒 / 累計 5:30 -->

---

<!-- _class: small-text -->

# まとめ

- 自分の姿勢での PSNR は **姿勢の良し悪しを映さない**（5 通りとも約 19 dB）
- カメラだけ SfM は **スケールが途中で跳ぶ** → 後からスケール 1 個では直らない
- IMU は **最適化の中に入れれば効く**: ステレオ + IMU 0.28 m ≈ LiDAR + IMU 0.23 m
- ロボット・シミュレータに使うなら **真の位置で描いて評価**（0.23 m でも −4 dB）
- 注意: KITTI 1 区間 × 1 回、学習中の姿勢補正なし、真値の GPS/INS にも誤差あり

<!-- 40秒 / 累計 6:10 -->

---

<!-- _class: lead -->
<!-- _paginate: false -->

# ありがとうございました

## github.com/rsasaki0109/lidar_slam

LiDAR SLAM はブラウザでも動きます: rsasaki0109.github.io/lidar_slam

<!-- 10秒 / 累計 6:20（7分枠に 40秒の余裕） -->
