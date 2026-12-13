---
marp: true
theme: uncover
paginate: true
header: "3DGS × ロボット"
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

# 綺麗な 3DGS を<br>ロボットが走れる世界にするには

## 360° 動画 1 本から ロボットが自律走行するまでにハマったこと

@rsasaki0109

<!-- 15秒 / 累計 0:15 -->

---

# 自己紹介

- **佐々木 涼平**（X: @rsasaki010 / GitHub: @rsasaki0109）
- 仕事はロボティクス関係
- ロボティクス系のオープンソース開発が好き
  - visloc-rs（カメラで位置推定・3DGS をする Rust の OSS）

<!-- 15秒 / 累計 0:30 -->

---

# 今日の話

1. 3DGS はロボットの何になる？
2. 360° 動画 → 3DGS → 自律走行を作った
3. ハマり①: 見た目は同じでも特徴量は違う
4. ハマり②: 3DGS に「無いもの」を補う

<!-- 10秒 / 累計 0:40 -->

---

# 3DGS はロボットの何になる？

- **地図**: 位置推定の地図と見た目の地図が 1 つに
- **シミュレータ**: 実写から、ロボットが走れる世界を作る
- **意味**: ガウシアンにラベルや言語特徴を持たせる

今日は **シミュレータ** を自分で作ってみた話

<span class="credit">例: 地図 SplaTAM, MonoGS / シミュレータ SplatSim, GaussGym / 意味 LangSplat（網羅ではありません）</span>

<!-- 30秒 / 累計 1:10 -->

---

# 360° 動画 → 3DGS → 自律走行

![h:400](img/hero_real2sim_street.gif)

<span class="credit">Nav2 = ROS 2 の自律移動ソフト / 自作 OSS visloc-rs / Footage: OverMaps360 (OverTheReality), CC BY-NC 4.0</span>

<!-- 35秒 / 累計 1:45 / 上が実写、下が 3DGS。後半はロボット視点 -->

---

<!-- _class: small-text -->

# 中身

1. 360° 動画から **SfM** でカメラ位置を推定（カメラ内蔵の IMU でメートルに）
2. **3DGS** を学習 → シミュレータの「見た目」
3. 同じデータから **位置推定用の地図** と **占有格子**
4. ロボットのカメラ画像を 3DGS から描画
5. 地図に対して自己位置推定 → **Nav2** が走らせる

**121 m の街歩き動画 → CPU 4 コアで約 1 時間 45 分、コマンド 1 発**
ゴール **4/4**、114 m、画像の **93%** で位置推定成功、接触なし

<span class="credit">SfM（Structure from Motion）= 写真からカメラ位置と 3D 点を推定 / IMU = 加速度・角速度センサ / 占有格子 = 通れる・通れないの 2D 地図</span>

<!-- 40秒 / 累計 2:25 / Nav2 は自己位置推定・経路計画・制御を座標でつなぐ従来型のモジュール構成 -->

---

<!-- _class: small-text -->

# ハマり①: 見た目は同じでも特徴量は違う

![h:230](img/real_vs_render_dice.png)

| 位置推定の地図を作った画像 | シミュレータで位置推定できた | 誤差 |
|---|---:|---:|
| 実画像 | **4 / 450** | 52 cm |
| 3DGS で描いた画像 | **216 / 350** | 6.7 cm |

描画は **少しぼやけて** 特徴点が減る → 地図は **3DGS の描画から作る**
<span class="credit">TUM RGB-D Pioneer (CC BY 4.0)</span>

<!-- 70秒 / 累計 3:35 / 誤差は位置推定できた画像での RMSE。実画像の地図だと、シミュレータの中ではほぼ迷子 -->

---

<!-- _class: small-text -->

# ハマり②: 3DGS に「無いもの」を補う

| 無いもの | 困ること | 対処 |
|---|---|---|
| **大きさ・上下** | SfM では不定 | IMU や既知の軌跡で合わせる |
| **衝突形状** | すり抜ける | 床上 6–80 cm のガウシアン → 占有格子 |
| **信頼範囲** | 離れると崩れる | 撮影位置から 1.5 m 超は「柵」に |
| **動くもの** | 人・車が焼き付く | 背景と別のガウシアンにする |

→ 「絵」を **ロボットの世界** にするには地味な後処理が要る

<!-- 60秒 / 累計 4:35 -->

---

<!-- _class: small-text -->

# まとめ

- 360° 動画 1 本から **Nav2 が走る 3DGS シミュレータ** まで作れる
- ただし、そのままでは使えない
  - **見た目が同じでも特徴量は違う**: 実画像の地図ではほぼ迷子（4 / 450）
  - **スケール・衝突・信頼範囲・動くもの** は自分で足す
- 注意: 位置推定の結果は TUM RGB-D の 1 シーケンス

<!-- 30秒 / 累計 5:05 -->

---

<!-- _class: lead -->
<!-- _paginate: false -->

## 結論

# 人間に綺麗な 3DGS と<br>ロボットが使える 3DGS は別物

**ロボットの目（特徴量）・大きさ・衝突** まで<br>合わせて初めてシミュレータになる

<span class="credit">座標でつなぐ従来型のナビゲーション（Nav2）での話</span>

<!-- 15秒 / 累計 5:20 -->

---

<!-- _class: lead -->
<!-- _paginate: false -->

# ありがとうございました

## github.com/rsasaki0109/visloc-rs

ブラウザで試せます: rsasaki0109.github.io/visloc-rs/splat/

<!-- 10秒 / 累計 5:30（7分枠に 1分 30秒の余裕） -->
