---
marp: true
theme: uncover
paginate: true
header: "visloc-rs"
footer: "@rsasaki0109"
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
    font-size: 22px;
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

---

# 自己紹介

- **佐々木 涼平**
- X: @rsasaki010 / GitHub: @rsasaki0109
- ロボティクス技術の社会活用が仕事
- 自己位置推定・SLAM の OSS をいろいろ作ってます

---

# visloc-rs とは

カメラ画像（+ IMU）から

**カメラ姿勢 → 3D 地図 → 3DGS → 地図上での位置推定**

まで、**全部 Rust** で

- C++ / OpenCV / CUDA ツールチェーン不要、`cargo build` だけ
- GPU は **wgpu** でどの GPU でも
- 入出力は **COLMAP 形式**
- MIT / Apache-2.0、約 55 万行

---

<!-- _class: small-text -->

# なぜフルスクラッチ？

- いつもの構成: COLMAP + gsplat + ORB-SLAM3 + ROS + …
  - **それぞれビルド地獄**、座標系もフォーマットもバラバラ
- 1 つの言語・1 つのリポジトリで **SfM → SLAM → 3DGS → 位置推定** が繋がると
  - ロボットに載せやすい
  - 中身を全部読める・直せる
  - ブラウザ (WASM) でも動く
- 既存手法（COLMAP, Basalt…）は **忠実に移植して数値で一致を確認** してから改良

---

<!-- _class: small-text -->

# 全体像

| 入力 | 処理 | 出力 |
|---|---|---|
| 写真 / 動画 / 360° | **SfM**（COLMAP incremental mapper 移植 + GPU SIFT） | カメラ姿勢・疎点群 |
| ステレオ + IMU | **VI-SLAM**（Basalt 移植 + ループ閉じ込み） | 軌跡・地図 |
| 姿勢付き画像 | **3DGS 学習**（wgpu / CUDA / CPU） | スプラット・メッシュ |
| 地図 + 新しい画像 | **地図ベース位置推定** | 地図座標の姿勢 |
| 上記すべて | **ROS 2 ノード / Nav2 / Python** | ロボットで使える |

---

<!-- _class: small-text -->

# SfM: COLMAP より速く、壊れにくく

![h:300](img/euroc_mh05_vs_colmap.gif)

- ETH3D 13 シーン: 精度は COLMAP 同等、mapper **28.4 s vs 200.7 s**
- EuRoC MH_05: **2.58 cm / 102 s** vs COLMAP 4.1 CUDA 193.7 cm / 764 s

---

<!-- _class: small-text -->

# VI-SLAM: Basalt の忠実移植 + α

![h:280](img/basalt_online_vs_orbslam3.png)

- 本家 Basalt と ATE が **全 11 シーケンスで 0.1% 以内** に一致
- オンラインマッパ込みで EuRoC 平均 **0.031 m**（ORB-SLAM3 0.035 m）、**11/11 リアルタイム**

---

# 森・夜・ドローン・水中でも

![h:380](img/hero_field_vislam.gif)

1 つの設定で 5 データセット **42 run、発散 0**

---

# Project Aria メガネで 1 km 街歩き

![h:360](img/hero_vislam_lamaria.gif)

LaMAria Score: **visloc-rs 50.0** / OpenVINS 49.9 / Basalt(上流設定) 7.7

---

<!-- _class: small-text -->

# 写真 → 3DGS → メッシュ をコマンド 1 発

![h:300](img/hero_reconstruction.gif)

- 5,822 枚 → 5,583 姿勢 → **470 万ガウシアン** → 590 万三角形、2.5 時間
- COLMAP も Python も不要（`gsplat_photos`）
- CUDA 学習: Mip-NeRF 360 **27.84 dB**（3DGS 論文 27.21 dB）

---

# 地図に対する位置推定

![h:360](img/hero_map_localization.gif)

別フライトの地図で **3,039 / 3,040 フレーム、1.9 cm**。ROS 2 で `map → odom`

---

# 3DGS の街でロボットを走らせる

![h:380](img/hero_real2sim_street.gif)

<span class="credit">360° 動画 → SfM + 3DGS → Nav2。Footage: OverMaps360 (OverTheReality), CC BY-NC 4.0</span>

---

<!-- _class: small-text -->

# まだ負けているところ

- COLMAP CUDA の方が精度が良い EuRoC シーケンスが 3/8
- ORB-SLAM3 が MH_04, MH_05 で勝つ
- LaMAria テストセットでは 6 位（Aria 純正 SLAM が上）
- LiDAR は非対応、Nav2 連携はまだ**シミュレーションのみ**

→ 数値はすべて公開データで再現可能な形で `docs/results.md` に

---

<!-- _class: small-text -->

# 試してみてください

- **ブラウザ**（インストール不要）: SfM / VIO / スプラットビューア
  - rsasaki0109.github.io/visloc-rs
- **Rust**: `cargo add visloc-rs`
- **Python**: `pip install visloc`
- **ROS 2**: VIO・地図位置推定ノード、Nav2 連携
- **バイナリ / Docker**: `gsplat_photos` などを Linux / Windows / macOS 向けに配布

---

<!-- _class: lead -->
<!-- _paginate: false -->

# Star・Issue・PR 歓迎です

## github.com/rsasaki0109/visloc-rs

実機で試したい方、データセットをお持ちの方、ぜひ声をかけてください
