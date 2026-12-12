---
marp: true
theme: uncover
paginate: true
header: "3DGS のロボティクス活用"
footer: "@rsasaki0109"
style: |
  section {
    font-family: 'Noto Sans JP', 'Hiragino Sans', sans-serif;
    font-size: 28px;
  }
  section.lead h1 {
    font-size: 1.9em;
  }
  section.lead h2 {
    font-size: 1.1em;
    font-weight: normal;
  }
  section.small-text {
    font-size: 22px;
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

# 3DGS のロボティクス活用

## 地図・シミュレータ・意味理解 ― 自作 OSS で試して分かったこと

@rsasaki0109

---

# 自己紹介

- **佐々木 涼平**
- X: @rsasaki010 / GitHub: @rsasaki0109
- ロボティクス技術の社会活用が仕事
- 自己位置推定・SLAM の OSS をいろいろ作ってます
- 最近: **visloc-rs**（SfM / VI-SLAM / 3DGS を Rust でフルスクラッチ）

---

# 今日のメッセージ

3DGS は「きれいな絵」だけじゃない

ロボットにとっては

**① 地図** ・ **② シミュレータ** ・ **③ 意味を持った世界モデル**

になりうる

…ただし、そのまま使うとハマる

---

<!-- _class: small-text -->

# ロボットが欲しいもの × 3DGS

| ロボットが欲しいもの | 従来 | 3DGS で何が変わる |
|---|---|---|
| 自己位置推定用の地図 | 点群・特徴点地図 | 地図から**任意視点の画像**が作れる |
| 走らせて試す環境 | Gazebo 等を手で作る | **実写から**シミュ世界が作れる |
| 物体・場所の理解 | 別途 3D 物体検出 | ガウシアンに**ラベル・特徴**を載せられる |
| 人への見せ方 | 点群ビューア | フォトリアルなデジタルツイン |

---

<!-- _class: small-text -->

# 活用① 地図・SLAM

- **3DGS を地図表現にした SLAM**
  - SplaTAM, MonoGS (Gaussian Splatting SLAM), Photo-SLAM, GS-ICP SLAM …
- **3DGS 地図での再ローカライズ / 姿勢リファイン**
  - レンダリング画像と実画像を照合（GSLoc など）
- **自動運転**: Street Gaussians, DrivingGaussian … 動的物体を分離した街の再構成

<br>

→ 「位置推定の地図」と「見た目の地図」が **1 つ** になる

<span class="credit">※ 代表例であり網羅ではありません</span>

---

<!-- _class: small-text -->

# 活用② Real2Sim シミュレータ

- 実写から作ったガウシアン世界の中でロボットを動かす
  - **SplatSim**（マニピュレーションの sim2real）
  - **Vid2Sim**（動画から都市ナビゲーション学習環境）
  - **GaussGym**（脚ロボットの視覚ベース歩行学習）
  - **HUGSIM**（自動運転の閉ループ評価）
- うれしさ: **見た目のドメインギャップ** を縮める / 環境づくりの手間が激減

<span class="credit">※ 代表例であり網羅ではありません</span>

---

<!-- _class: small-text -->

# 活用③ 意味・言語・操作

- **LangSplat, Feature 3DGS**: ガウシアンに言語・特徴を持たせ「◯◯はどこ？」に答える
- **GaussianGrasper**: 言語指示 + 3DGS で把持
- 自作でも試した: **SAM 3 のラベルを各ガウシアンに投票**

![h:260](img/semantic_meetingroom.jpg)

<span class="credit">FIORD MeetingRoom_In (CC BY 4.0) / 左: 色, 中: クラス, 右: 物体</span>

---

<!-- _class: lead -->

# やってみた

## 自作 OSS **visloc-rs** で<br>「実写 → 3DGS → ロボットを走らせる」

---

# 360° 動画 → 3DGS 街シミュ → Nav2

![h:380](img/hero_real2sim_street.gif)

<span class="credit">Footage: OverMaps360 (OverTheReality), CC BY-NC 4.0</span>

---

<!-- _class: small-text -->

# 中身

1. 360° 動画から **SfM**（カメラの IMU でメートルスケール）
2. **3DGS** 学習 → シミュレータの「見た目」
3. 同じデータから **位置推定用の地図** と **占有格子**
4. ロボットのカメラ画像を 3DGS からレンダリング
5. visloc で地図に対して自己位置推定 → **Nav2** が走らせる

**121 m の街歩き動画 → CPU 4 コアで約 1 時間 45 分、コマンド 1 発**

ゴール **4/4**、114 m、画像の **93%** で位置推定成功、接触なし

---

# 人や車も 3DGS で入れられる

![h:400](img/real2sim_cars.gif)

<span class="credit">Footage: OverMaps360 (OverTheReality), CC BY-NC 4.0</span>

---

# Gazebo × 3DGS 地図

![h:400](img/hero_nav2_depot.gif)

<span class="credit">Gazebo Depot (CC BY 4.0) / ステレオ + IMU のみ、5 秒のカメラ遮断から再ローカライズ</span>

---

<!-- _class: lead -->

# ハマりどころ

---

<!-- _class: small-text -->

# ① 見た目は同じでも特徴量は違う

![h:250](img/gs_tum_real_vs_sim.jpg)

| 地図の作り方 | シミュ上で位置推定できた画像 | 誤差 RMSE |
|---|---:|---:|
| 実画像で作った地図 | **4 / 450** | 52 cm |
| 3DGS レンダ画像で作った地図 | **216 / 350** | 6.7 cm |

人間には同じに見えても、レンダは**少しぼやけて**コーナーが減る

<span class="credit">左: TUM RGB-D Pioneer の実画像, 右: 同じ姿勢の 3DGS レンダ (CC BY 4.0)</span>

---

<!-- _class: small-text -->

# ② 3DGS に「無いもの」を補う

| 無いもの | 困ること | 対処 |
|---|---|---|
| **スケール・重力方向** | SfM は大きさも上も不定 | IMU / 既知の軌跡で Sim(3) 合わせ |
| **衝突形状** | ロボットがすり抜ける | 床から 6–80 cm の不透明ガウシアン → 2D 占有格子 |
| **信頼できる範囲** | 撮影位置から離れると崩れる | 学習カメラから 1.5 m 超は「柵」にする |
| **動くもの** | 学習時の人・車が焼き付く | 背景と別にガウシアンで置く |

→ 「絵」を **ロボットの世界** にするには地味な後処理が要る

---

<!-- _class: small-text -->

# まとめ

- 3DGS はロボットにとって **地図・シミュ・意味** の 3 役をこなせる
- 特に **Real2Sim** は「実写 1 本 → 走れる世界」まで来ている
- ただし
  - **レンダと実画像のギャップ**（特徴量レベル）
  - **スケール・衝突・信頼範囲** は自分で足す必要あり
- ロボット屋こそ 3DGS を触るべき、3DGS 屋こそロボットに載せてほしい

---

<!-- _class: lead -->
<!-- _paginate: false -->

# ありがとうございました

## github.com/rsasaki0109/visloc-rs

ブラウザで試せます: rsasaki0109.github.io/visloc-rs
