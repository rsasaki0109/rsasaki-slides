---
marp: true
theme: uncover
paginate: true
header: "3DGS のロボティクス活用"
footer: "@rsasaki0109 / 3DGS Meetup vol.3 LT"
style: |
  section {
    font-family: 'Noto Sans JP', 'Hiragino Sans', sans-serif;
    font-size: 28px;
  }
  section.lead h1 {
    font-size: 1.9em;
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

# 3DGS のロボティクス活用

## 地図・シミュレータ・意味理解 ― 自作 OSS で試して分かったこと

@rsasaki0109

<!-- 15秒 / 累計 0:15 -->

---

# 自己紹介

- **佐々木 涼平**（X: @rsasaki010 / GitHub: @rsasaki0109）
- ロボティクス技術の社会活用が仕事
- 自己位置推定・SLAM の OSS をいろいろ作ってます
- 最近: **visloc-rs**（SfM / VI-SLAM / 3DGS を Rust でフルスクラッチ）

<!-- 20秒 / 累計 0:35 -->

---

# 今日のメッセージ

3DGS は「きれいな絵」だけじゃない

ロボットにとっては

**① 地図** ・ **② シミュレータ** ・ **③ 意味を持った世界モデル**

…ただし、そのまま使うとハマる

<!-- 25秒 / 累計 1:00 -->

---

<!-- _class: small-text -->

# 3 つの使い道

| 使い道 | 何がうれしい | 代表例 |
|---|---|---|
| **① 地図・SLAM** | 位置推定の地図と「見た目の地図」が 1 つに | SplaTAM, MonoGS, Photo-SLAM / GSLoc |
| **② Real2Sim** | 実写から走れる世界、見た目のギャップ減 | SplatSim, Vid2Sim, GaussGym, HUGSIM |
| **③ 意味・言語・操作** | ガウシアンにラベル・言語特徴 | LangSplat, Feature 3DGS, GaussianGrasper |

自動運転でも Street Gaussians など街の再構成が盛ん

<span class="credit">※ 代表例であり網羅ではありません</span>

<!-- 55秒 / 累計 1:55 -->

---

# 360° 動画 → 3DGS → Nav2

![h:400](img/hero_real2sim_street.gif)

<span class="credit">やってみた（自作 OSS visloc-rs） / Footage: OverMaps360 (OverTheReality), CC BY-NC 4.0</span>

<!-- 35秒 / 累計 2:30 / 上が実写、下が 3DGS。後半はロボット視点 -->

---

<!-- _class: small-text -->

# 中身

1. 360° 動画から **SfM**（カメラの IMU でメートルスケール）
2. **3DGS** 学習 → シミュレータの「見た目」
3. 同じデータから **位置推定用の地図** と **占有格子**
4. ロボットのカメラ画像を 3DGS からレンダリング
5. 地図に対して自己位置推定 → **Nav2** が走らせる

**121 m の街歩き動画 → CPU 4 コアで約 1 時間 45 分、コマンド 1 発**
ゴール **4/4**、114 m、画像の **93%** で位置推定成功、接触なし

<!-- 40秒 / 累計 3:10 -->

---

<!-- _class: small-text -->

# ハマり①: 見た目は同じでも特徴量は違う

![h:240](img/gs_tum_real_vs_sim.jpg)

| 地図の作り方 | シミュ上で位置推定できた画像 | 誤差 RMSE |
|---|---:|---:|
| 実画像で作った地図 | **4 / 450** | 52 cm |
| 3DGS レンダ画像で作った地図 | **216 / 350** | 6.7 cm |

人間には同じに見えても、レンダは**少しぼやけて**コーナーが減る

<span class="credit">TUM RGB-D Pioneer: 左 実画像 / 右 同じ姿勢の 3DGS レンダ (CC BY 4.0)</span>

<!-- 60秒 / 累計 4:10 -->

---

<!-- _class: small-text -->

# ハマり②: 3DGS に「無いもの」を補う

| 無いもの | 困ること | 対処 |
|---|---|---|
| **スケール・重力方向** | SfM は大きさも上も不定 | IMU / 既知の軌跡で Sim(3) 合わせ |
| **衝突形状** | ロボットがすり抜ける | 床から 6–80 cm の不透明ガウシアン → 2D 占有格子 |
| **信頼できる範囲** | 撮影位置から離れると崩れる | 学習カメラから 1.5 m 超は「柵」にする |
| **動くもの** | 学習時の人・車が焼き付く | 背景と別のガウシアンとして置く |

→ 「絵」を **ロボットの世界** にするには地味な後処理が要る

<!-- 60秒 / 累計 5:10 -->

---

<!-- _class: small-text -->

# まとめ

- 3DGS はロボットにとって **地図・シミュ・意味** の 3 役をこなせる
- 特に **Real2Sim** は「実写 1 本 → 走れる世界」まで来ている
- ただし
  - **レンダと実画像のギャップ**（特徴量レベル）
  - **スケール・衝突・信頼範囲** は自分で足す
- ロボット屋こそ 3DGS を、3DGS 屋こそロボットを触ってほしい

<!-- 40秒 / 累計 5:50 -->

---

<!-- _class: lead -->
<!-- _paginate: false -->

# ありがとうございました

## github.com/rsasaki0109/visloc-rs

ブラウザで試せます: rsasaki0109.github.io/visloc-rs

<!-- 10秒 / 累計 6:00（7分枠に 1分の余裕） -->
