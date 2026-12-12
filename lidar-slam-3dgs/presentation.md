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

## 同じ写真・同じ学習器で Visual SfM と比べてみた

@rsasaki0109

<!-- 15秒 / 累計 0:15 -->

---

# 自己紹介

- **佐々木 涼平**（X: @rsasaki010 / GitHub: @rsasaki0109）
- ロボティクス技術の社会活用が仕事
- **lidar_slam**（旧 lidar_slam_ros2）作者
  - rosbag → Autoware で走れる地図、ブラウザでも動く

<!-- 15秒 / 累計 0:30 -->

---

# 問い

3DGS のカメラ姿勢、ふつうは **COLMAP（Visual SfM）**

でもロボットや車には **LiDAR + IMU** が載っている

**LiDAR SLAM の軌跡をそのまま使ったら？**

- 画質は上がる？下がる？
- 何が変わる？

<!-- 30秒 / 累計 1:00 -->

---

<!-- _class: small-text -->

# パイプライン（COLMAP 不要）

1. **LiDAR SLAM**（RKO-LIO + graph_based_slam）で rosbag から軌跡
2. LiDAR–カメラ外部校正 + 時刻合わせで **各画像に姿勢**
3. SLAM 地図の点群を **3DGS の初期ガウシアン** に
4. gsplat で学習 → `.ply`

<br>

ポイント: カメラ画像は **姿勢推定に使っていない**（LiDAR + IMU のみ）

<!-- 40秒 / 累計 1:40 -->

---

<!-- _class: small-text -->

# 検証の条件

- **KITTI raw 0018**、左カラー画像 **199 枚**（約 291 m）
- 違いは **カメラ姿勢と初期点群だけ**
  - LiDAR SLAM 側: SLAM 軌跡 + LiDAR 地図点群
  - SfM 側: COLMAP（pycolmap 4.2.1、SIFT・逐次マッチ、内部パラメータ固定）+ SfM 疎点群
- 学習は同じ: visloc-rs `gsplat_train`、7,000 step
- **8 枚に 1 枚（25 枚）を評価用に除外**
- 判定ルールは実行前に決めた: **PSNR 差 0.5 dB 以内なら「同じ画質」**

<!-- 40秒 / 累計 2:20 -->

---

# 結果

![h:430](img/slam_vs_sfm_3dgs.gif)

<span class="credit">KITTI raw (CC BY-NC-SA 3.0)</span>

<!-- 40秒 / 累計 3:00 / 上: 実写、中: SLAM 姿勢、下: SfM 姿勢。右の軌跡を見せる -->

---

<!-- _class: small-text -->

# 画質は同じ、違うのは「世界座標」

| | LiDAR SLAM 姿勢 | SfM 姿勢 |
|---|---:|---:|
| 評価用 PSNR / SSIM（25 枚） | 19.16 dB / 0.677 | 18.78 dB / 0.667 |
| 登録できた画像 | 199 / 199 | 199 / 199 |
| **スケール** | **メートル** | 不定（×19.3 で m） |
| **重力方向** | **揃っている** | バラバラ |
| 最良の Sim(3) で重ねた後の軌跡差 | 基準 | **RMSE 4.2 m、最大 16.9 m**、回転最大 36° |
| 姿勢を得る追加時間 | 0 | 55 秒 |

**見た目だけなら SfM で十分。ロボットに使うなら SfM の世界は歪んでいる**

<!-- 60秒 / 累計 4:00 -->

---

<!-- _class: small-text -->

# LiDAR ならではの上乗せ

**初期化**（別データ: Livox + カメラ、30 視点）

| 初期ガウシアン | PSNR |
|---|---:|
| ランダム | 約 15 dB |
| **LiDAR 地図点群** | 約 20.5 dB（**+5.5 dB**） |
| LiDAR + densification | 約 24.8 dB |

**LiDAR 深度で教師あり学習**: 評価視点の深度誤差 **21 m → 0.38 m**

代わりに PSNR −1 dB（近接・高重複な別シーンでは −0.2 dB）

<!-- 45秒 / 累計 4:45 -->

---

# メートルの 3DGS = シミュレータになる

![h:300](img/kitti_3dgs_drive_sim.gif)

KITTI 2.2 km を 3DGS 化し、レンダ画像の位置推定だけで完走
**平均誤差 0.25 m**（車輪オドメトリのみだと 389 m ずれる）

<span class="credit">KITTI raw (CC BY-NC-SA 3.0) / RobotNativeEngine で走行</span>

<!-- 45秒 / 累計 5:30 -->

---

<!-- _class: small-text -->

# まとめ

- 同じ写真・同じ学習器なら **画質は SfM と同等**
- 差は **メートル・重力・幾何** → ロボット / シミュ / 計測に効く
- LiDAR 点群初期化は **+5.5 dB**、LiDAR 深度教師で **幾何が崩れない**
- 注意
  - 外部校正と時刻同期がずれると即ボケる
  - 今回は **1 区間 × 1 回** の比較（統計はこれから）

<!-- 40秒 / 累計 6:10 -->

---

<!-- _class: lead -->
<!-- _paginate: false -->

# ありがとうございました

## github.com/rsasaki0109/lidar_slam

ブラウザで試せます: rsasaki0109.github.io/lidar_slam

<!-- 10秒 / 累計 6:20（7分枠に 40秒の余裕） -->
