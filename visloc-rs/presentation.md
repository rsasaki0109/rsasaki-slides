---
marp: true
theme: uncover
paginate: true
header: "visloc-rs"
footer: "@rsasaki0109 / 3DGS Meetup vol.3 LT"
style: |
  section {
    font-family: 'Noto Sans JP', 'Hiragino Sans', sans-serif;
    font-size: 28px;
  }
  section.lead h1 {
    font-size: 2.0em;
  }
  section.lead h2 {
    font-size: 1.1em;
    font-weight: normal;
  }
  section.small-text {
    font-size: 23px;
  }
  table {
    font-size: 0.78em;
  }
  .credit {
    font-size: 0.55em;
    color: #888;
  }
---

<!-- _class: lead -->
<!-- _paginate: false -->
<!-- _header: "" -->

# visloc-rs

## VI-SLAM / SfM / 3DGS を<br>Rust でフルスクラッチした OSS

@rsasaki0109

<!-- 15秒 / 累計 0:15 -->

---

# 自己紹介

- **佐々木 涼平**（X: @rsasaki010 / GitHub: @rsasaki0109）
- 仕事はロボティクス関係
- ロボティクス系のオープンソース開発が好き

<!-- 15秒 / 累計 0:30 -->

---

<!-- _class: small-text -->

# visloc-rs とは / なぜフルスクラッチ？

カメラ画像（+ IMU）→ **カメラ姿勢 → 3D 地図 → 3DGS → 地図上で位置推定**、**全部 Rust**

- いつもの構成: COLMAP + gsplat + ORB-SLAM3 + ROS + …
  → **それぞれビルド地獄**、座標系もフォーマットもバラバラ
- visloc-rs: C++ / OpenCV / CUDA ツールチェーン不要、Rust だけでビルド
  - GPU は **wgpu** でどの GPU でも、ブラウザ (WASM) でも動く
  - 入出力は **COLMAP 形式**、MIT / Apache-2.0
- 既存手法（COLMAP, Basalt）は **忠実に移植 → 数値一致を確認 → 改良**

<!-- 50秒 / 累計 1:20 -->

---

<!-- _class: small-text -->

# SfM: COLMAP より速く、壊れにくく

![h:300](img/euroc_mh05_vs_colmap.gif)

- ETH3D 13 シーン: 精度は COLMAP 同等、mapper **28.4 s vs 200.7 s**
- EuRoC MH_05: **2.58 cm / 102 s** vs COLMAP 4.1 CUDA 193.7 cm / 764 s

<!-- 40秒 / 累計 2:00 -->

---

<!-- _class: small-text -->

# VI-SLAM: Basalt の忠実移植 + α

![h:270](img/basalt_online_vs_orbslam3.png)

- 本家 Basalt と ATE が **全 11 シーケンスで 0.1% 以内** に一致
- オンラインマッパ込みで EuRoC 平均 **0.031 m**（ORB-SLAM3 0.035 m）、**11/11 リアルタイム**

<!-- 40秒 / 累計 2:40 -->

---

# 森・夜・ドローン・水中でも

![h:380](img/hero_field_vislam.gif)

1 つの設定で 5 データセット **42 run、発散 0**

<!-- 30秒 / 累計 3:10 -->

---

<!-- _class: small-text -->

# 写真 → 3DGS → メッシュ をコマンド 1 発

![h:300](img/hero_reconstruction.gif)

- 5,822 枚 → 5,583 姿勢 → **470 万ガウシアン** → 590 万三角形、2.5 時間
- COLMAP も Python も不要（`gsplat_photos`）
- CUDA 学習: Mip-NeRF 360 **27.84 dB**（3DGS 論文 27.21 dB）

<!-- 45秒 / 累計 3:55 -->

---

# 地図に対する位置推定

![h:360](img/hero_map_localization.gif)

別フライトの地図で **3,039 / 3,040 フレーム、1.9 cm**。ROS 2 で `map → odom`

<!-- 30秒 / 累計 4:25 -->

---

# 3DGS の街でロボットを走らせる

![h:380](img/hero_real2sim_street.gif)

<span class="credit">360° 動画 → SfM + 3DGS → Nav2。Footage: OverMaps360 (OverTheReality), CC BY-NC 4.0</span>

<!-- 35秒 / 累計 5:00 -->

---

<!-- _class: small-text -->

# まだ負けているところ

- COLMAP CUDA の方が精度が良い EuRoC シーケンスが 3/8
- ORB-SLAM3 が MH_04, MH_05 で勝つ
- LaMAria テストセットでは 6 位（Aria 純正 SLAM など 5 手法が上）
- LiDAR は非対応、Nav2 連携はまだ**シミュレーションのみ**

→ 数値はすべて公開データで再現できる形で `docs/results.md` に

<!-- 35秒 / 累計 5:35 -->

---

<!-- _class: lead -->
<!-- _paginate: false -->

# 試してみてください

## github.com/rsasaki0109/visloc-rs

ブラウザ（インストール不要）: rsasaki0109.github.io/visloc-rs/splat/（/sfm/・/slam/ も）
`cargo add visloc-rs` / `pip install visloc` / ROS 2 ノード / Docker

<!-- 25秒 / 累計 6:00（7分枠に 1分の余裕） -->
