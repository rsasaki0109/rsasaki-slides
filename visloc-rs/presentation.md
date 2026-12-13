---
marp: true
theme: uncover
paginate: true
header: "visloc-rs"
footer: "@rsasaki0109 / 3DGS Meetup vol.3 LT"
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
  .credit {
    font-size: 0.5em;
    color: #888;
  }
---

<!-- _class: lead -->
<!-- _paginate: false -->
<!-- _header: "" -->

# ビルド地獄なしで<br>写真から 3DGS まで

## カメラの位置推定から 3DGS まで<br>Rust でフルスクラッチした visloc-rs

@rsasaki0109

<!-- 15秒 / 累計 0:15 -->

---

# 自己紹介

- **佐々木 涼平**（X: @rsasaki010 / GitHub: @rsasaki0109）
- 仕事はロボティクス関係
- ロボティクス系のオープンソース開発が好き

<!-- 15秒 / 累計 0:30 -->

---

# 今日の話

1. なぜフルスクラッチ？
2. 3DGS の土台: カメラ姿勢
3. 写真 → 3DGS → メッシュ
4. 3DGS を地図・シミュレータに
5. まだ負けているところ

<!-- 10秒 / 累計 0:40 -->

---

<!-- _class: small-text -->

# なぜフルスクラッチ？

- いつもの構成: COLMAP + gsplat + ORB-SLAM3 + ROS + …
  → **それぞれビルド地獄**、座標系もフォーマットもバラバラ
- visloc-rs: カメラ画像（+ IMU）→ 姿勢 → 3DGS → 位置推定を **全部 Rust で**
  - C++ / OpenCV / CUDA ツールチェーン不要、`cargo` だけでビルド
  - GPU は **wgpu** でどの GPU でも、**ブラウザ (WASM)** でも動く
  - 入出力は **COLMAP 形式**、MIT / Apache-2.0
- 既存手法（COLMAP, Basalt）は **忠実に移植 → 数値一致を確認 → 改良**

<span class="credit">COLMAP = 定番の SfM（写真→カメラ位置）/ gsplat = 3DGS 学習 / ORB-SLAM3・Basalt = SLAM（位置と地図を同時推定）</span>

<!-- 45秒 / 累計 1:25 -->

---

<!-- _class: small-text -->

![bg left:36% fit](img/hero_field_vislam.gif)

# 3DGS の土台: カメラ姿勢

3DGS の質は姿勢で決まる（ズレると崩れる）

- **SfM**: COLMAP と同等の精度で
  **約 7 倍速い**（ETH3D 13 シーン）
- **VI-SLAM**: 本家 Basalt と **0.1% 以内** で一致、
  ORB-SLAM3 並み（EuRoC 0.031 m）
- 森・夜・ドローン・水中で
  **42 run、発散 0**

<span class="credit">VI-SLAM = カメラ + IMU（加速度・角速度センサ）の SLAM</span>

<!-- 50秒 / 累計 2:15 / 左は 5 データセットのフィールド走行。SfM の mapper は 28.4 s vs COLMAP 200.7 s。VI-SLAM は全 11 シーケンス、リアルタイム、ORB-SLAM3 は 0.035 m -->

---

<!-- _class: small-text -->

# 写真 → 3DGS → メッシュ をコマンド 1 発

![h:330](img/hero_reconstruction.gif)

- 5,822 枚 → 5,583 姿勢 → **470 万ガウシアン** → 590 万三角形、2.5 時間
- COLMAP も Python も不要（`gsplat_photos`）
- CUDA 学習で Mip-NeRF 360 **27.84 dB**（3DGS 論文 27.21 dB）

<!-- 45秒 / 累計 3:00 -->

---

# 3DGS を地図に: 位置推定

![h:390](img/hero_map_localization.gif)

別フライトの地図で **3,039 / 3,040 フレーム、誤差 1.9 cm**

<!-- 30秒 / 累計 3:30 / ROS 2 で map → odom を出せる -->

---

# 3DGS をシミュレータに

![h:400](img/hero_real2sim_street.gif)

<span class="credit">360° 動画 → SfM + 3DGS → Nav2。Footage: OverMaps360 (OverTheReality), CC BY-NC 4.0</span>

<!-- 35秒 / 累計 4:05 / 上が実写、下が 3DGS。Nav2 がロボットを走らせている -->

---

<!-- _class: small-text -->

# まだ負けているところ

- COLMAP CUDA の方が精度が良い EuRoC シーケンスが 3/8
- ORB-SLAM3 が MH_04, MH_05 で勝つ
- LaMAria テストセットでは 6 位（Aria 純正 SLAM など 5 手法が上）
- LiDAR は非対応、Nav2 連携はまだ **シミュレーションのみ**

→ 数値はすべて公開データで再現できる形で `docs/results.md` に

<!-- 35秒 / 累計 4:40 -->

---

<!-- _class: lead -->
<!-- _paginate: false -->

## 結論

# 写真から 3DGS まで<br>`cargo` だけで動く

**C++ / CUDA なし**・**ブラウザでも動く**<br>**COLMAP 形式**で既存ツールとつながる

<!-- 20秒 / 累計 5:00 -->

---

<!-- _class: lead -->
<!-- _paginate: false -->

# 試してみてください

## github.com/rsasaki0109/visloc-rs

ブラウザ（インストール不要）: rsasaki0109.github.io/visloc-rs/splat/

`cargo add visloc-rs`・`pip install visloc`・ROS 2・Docker

<!-- 20秒 / 累計 5:20（7分枠に 1分 40秒の余裕） -->
