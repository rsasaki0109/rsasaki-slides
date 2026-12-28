---
marp: true
theme: uncover
paginate: true
header: "フィジカル AI 勉強会 #3 認識編"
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

<div class="series"><small>フィジカル AI 勉強会 #3</small>認識編</div>

# 画像で距離を測るなら、<br>まだカメラ 2 台が強い

## 最新の AI と昔ながらの三角測量を、LiDAR で答え合わせした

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

1. 見る・決める・動かす、は誰でも同じ
2. ロボットが画像から読みたいのは「距離」
3. 距離の測り方は 2 通り：カメラ 2 台か、カメラ 1 台＋AI か
4. 2.2 km 分の画像で答え合わせした
5. それぞれの弱点
6. 今の現実解は「混ぜる」

<!-- 20秒 / 累計 1:10 -->

---

<!-- _class: small-text -->

# 見る・決める・動かす、は誰でも同じ

| | 見る（認識） | 決める（計画） | 動かす（制御） |
|---|---|---|---|
| 自動運転 | 車や車線を見つける | 止まる・車線変更 | ハンドル |
| ロボット | 物の位置を測る | 掴む場所を決める | モーター |
| 人間 | 目・耳 | 脳で考える | 筋肉 |
| AI エージェント | 画面や文章を読む | 手順を考える | ツール実行 |

- 前の箱の間違いは、後ろの箱で取り返せない
- 今日は **「見る」** の回：距離を間違えれば、正しく決めても、正しく動かしてもぶつかる

<span class="credit">認識・計画・制御の 3 つに分けるのは昔からのロボティクスの型。前々回の自己位置推定も「見る」の一部</span>

<!-- 60秒 / 累計 2:10 / 抽象度を上げると、車もロボットも人も AI も同じ形。違うのはセンサと体だけ -->

---

# 画像から読みたいものは 3 つ

| 知りたいこと | 呼び名 | 例 |
|---|---|---|
| 何があるか | 物体検出 | 車・人・自転車 |
| どこを走れるか | 領域分割 | 道路・歩道・壁 |
| **どれくらい遠いか** | **距離推定** | 前の車まで 20 m |

- ぶつからないために最後に要るのは **距離**
- 「車がいる」だけでは、ブレーキを踏むか決められない

<span class="credit">今日の話は、大規模モデル以前のモジュール型ナビゲーション（地図・自己位置・経路計画を部品に分けて組む方式）が前提</span>

<!-- 50秒 / 累計 3:00 / AI の人向けに: 画像認識のベンチマークは「何があるか」中心だが、ロボットは「どこにあるか」をメートルで欲しい -->

---

# 距離の測り方は 2 通り

- **カメラ 2 台（三角測量）**
  - 左右の画像で同じ点を探し、写る位置のずれから距離を計算
  - 人の両目と同じ。昔からある幾何の計算
- **カメラ 1 台＋AI**
  - 大量の画像で学んだ「見た目」から、1 枚で距離を答える
  - 最近の大規模に学習したモデル（基盤モデル）が得意とする分野

<span class="credit">三角測量は OpenCV の StereoSGBM（ステレオマッチングの定番実装）。AI は Depth Anything V2 の距離（メートル）を出す版、屋外向け・最小サイズ（2,500 万パラメータ）</span>

<!-- 60秒 / 累計 4:00 -->

---

# 左右の画像のずれが、距離になる

![h:400](img/stereo_shift.png)

<span class="credit">KITTI 05 の 100 枚目の道路標識。近い物ほど大きくずれ、遠い物ほどずれが小さい（遠いと 1 画素の読み違いが大きく効く）</span>

<!-- 45秒 / 累計 4:45 / 人の目も同じ。片目ずつ閉じると近くの指ほど大きく動く -->

---

# 実験：LiDAR で答え合わせ

- データ：前回までと同じ **KITTI** の 2.2 km（車の前向きカメラ 2 台）
- 10 枚おきに **277 枚**、両方の方法で距離を出す
- 答え：同時に測った **LiDAR**（光で距離を測るセンサ）
- 車や人は **YOLO**（物体検出の定番 OSS）で見つけ、その距離も比べる
- 計算は GPU なしの CPU（4 スレッド）

<span class="credit">KITTI raw 2011_09_30 drive 0018（odometry 05 番）。カラーカメラ 2 台、間隔 0.54 m。LiDAR 1 回転分を画像に重ね、1 枚あたり約 2 万点で比較</span>

<!-- 60秒 / 累計 5:45 -->

---

<!-- _class: small-text -->

# 三角測量が、どの距離でも正確

| | カメラ 2 台 | カメラ 1 台＋AI |
|---|---:|---:|
| 誤差（10 m 以内の物） | **0.07 m** | 0.71 m |
| 誤差（20–40 m） | **0.78 m** | 3.6 m |
| 誤差（40–80 m） | **2.6 m** | 8.9 m |
| 誤差 10% 以内だった画素 | **78%** | 46% |
| 距離を出せた画素 | 88% | **100%** |
| 1 枚の計算時間（CPU） | **0.17 秒** | 2.1 秒 |

- 近くでは 10 倍、遠くでも 3〜5 倍、三角測量のほうが正確
- AI は全部の画素に答えを出す。三角測量は約 1 割が「測れない」

<span class="credit">誤差は、距離を出せた画素の |推定 − 答え| の中央値。割合は LiDAR の答えがある画素が分母で、測れない画素は 10% 以内に数えない</span>

<!-- 75秒 / 累計 7:00 -->

---

# 離れるほど、差が開く

![h:400](img/error_vs_distance.png)

<span class="credit">5 m ごとの誤差の中央値。どちらも遠くほど悪くなるが、AI は 15 m 以内でも 0.6〜2 m 外す</span>

<!-- 45秒 / 累計 7:45 -->

---

<!-- _class: small-text -->

# 前の車までの距離も、三角測量が正確

| 車までの本当の距離 | 延べ台数 | カメラ 2 台 | カメラ 1 台＋AI |
|---|---:|---:|---:|
| 15 m 未満 | 157 | **0.19 m** | 0.85 m |
| 15–30 m | 114 | **0.58 m** | 2.0 m（1 割は 5.9 m 以上） |
| 30 m 以上 | 43 | **1.3 m** | 5.5 m |

- 時速 50 km で止まるには、だいたい 25 m 要る
- その距離で、AI は 2 m 前後、悪いと 6 m 外す

<span class="credit">YOLO11n が自信 0.5 以上で見つけた車・トラック。枠の中央半分の距離の中央値を比べた。同じ車も写るたびに数える。止まる距離は新潟県警察「速度管理指針」（反応 0.75 秒、乾いた路面）の 24.5 m</span>

<!-- 60秒 / 累計 8:45 -->

---

# 48 m 先の車を、AI は 59 m と答えた

![h:470](img/frame500.png)

<!-- 45秒 / 累計 9:30 / 奥の 48 m の車を AI は 59 m と言う -->

---

<!-- _class: small-text -->

# 三角測量の弱点：画像の端

<div class="cols">
<div>

- 10% 以上外した割合
  - 端にかかる車：**27%**
  - それ以外：**3%**
- 左端の近い物は、右のカメラに写りきらない
- 端で切れた車は、枠に背景が混ざる
- それでも AI（端 58%、それ以外 53%）より外さない

</div>
<div>

![](img/image_edge.png)

</div>
</div>

<span class="credit">右図：YOLO が見つけた車 延べ 314 台の枠の中心（背景は 500 枚目）。左右の端にかかる車は 64 台。背景が混ざると、LiDAR の答えもずれる。StereoSGBM が左端も計算するよう、画像の左に余白を足した</span>

<!-- 60秒 / 累計 10:30 -->

---

<!-- _class: small-text -->

# AI の弱点：レンズを変えると距離が半分に

- 同じ画像の中央を 2 倍に拡大して AI に渡した（望遠レンズに替えた状態）

<div class="cols" style="grid-template-columns: 1.45fr 1fr">
<div>

| | 10% 以内 | 推定÷答え |
|---|---:|---:|
| AI（元の画像） | 41% | 1.09 |
| AI（2 倍に拡大） | **1%** | **0.56** |
| 倍率で割り戻す | 30% | 1.12 |
| カメラ 2 台 | 83% | 1.01 |

</div>
<div>

![](img/zoom_ratio.png)

</div>
</div>

- 大きく写る → 近いと思い込む。**どんなカメラか** を AI は知らない
- 三角測量は、レンズの値を入れ直せば変わらない

<span class="credit">中央の同じ画素で比較。「推定 ÷ 答え」は中央値（1 なら正しい）。焦点距離を入力に取る AI（Metric3D など）は試していない</span>

<!-- 75秒 / 累計 11:45 / カメラを交換したら、AI の距離は検証し直し -->

---

# 比べた AI は、小さいモデル 1 つだけ

- 不利：一番小さいモデルを CPU で動かした
  - 大きいモデルや、GPU での速度は測っていない
  - 2 台の画像を使う AI（学習した三角測量）も試していない
- 有利：この AI は KITTI の街を CG で再現したデータで仕上げてある
- 答えの LiDAR も 1 回転分で、物の縁では食い違う
- → 「AI は使えない」ではなく、**距離の精度ではまだ幾何に分がある**

<span class="credit">Depth Anything V2 Metric Outdoor は Virtual KITTI 2 で調整されたモデル。誤差 90 パーセンタイルは縁の食い違いを含む</span>

<!-- 60秒 / 累計 12:45 -->

---

# 今の現実解：役割を分けて混ぜる

- AI：**見つける**、**対応を取る**のが得意
- 幾何：**メートルで測る**のが得意
- 今日の実験そのものが例：車を YOLO で見つけ、距離は三角測量で測った
- 自作の visloc-rs も同じ考え方
  - 学習した特徴点で左右・前後の画像を対応づけ、位置は三角測量で計算
  - KITTI 05 の 2.2 km を、位置のズレ 0.85 m で走り切る

<span class="credit">visloc-rs は SuperPoint＋LightGlue（学習した特徴点の検出と対応づけの OSS）を使用。位置のズレは第1回と同じ測り方（軌跡を正解に重ね、位置のズレを二乗平均。ループ閉じ込みあり）</span>

<!-- 60秒 / 累計 13:45 -->

---

# 大規模モデルの時代にも要るのか

- 画像から直接動きを出すモデル（VLA）は、見る・決める・動かすを 1 つにまとめたもの
- 距離は表に出てこないが、中で間違えればやはりぶつかる
- カメラを替えたら性能が落ちる、は同じように起きうる
- → **答え合わせできる仕組み** の価値は残りそう

<span class="credit">VLA = Vision-Language-Action（画像と言葉から動作を出すモデル）。ここは予想。シリーズ後半の大規模モデル編で掘る</span>

<!-- 45秒 / 累計 14:30 -->

---

# まとめ

- 見る・決める・動かすは誰でも同じ形。**見る** の間違いは後ろで取り返せない
- ロボットが画像から最後に欲しいのは **距離**
- 2.2 km で答え合わせすると、三角測量は AI より **3〜10 倍正確**
- 三角測量は約 1 割が「測れない」。画像の端も苦手
- AI は全部答えるが、**レンズが変わると距離が半分** になった
- 見つけるのは AI、測るのは幾何、と混ぜるのが今の現実解

<!-- 45秒 / 累計 15:15 -->

---

<!-- _class: lead -->

# 結論

## 距離の正確さでは、まだ **カメラ 2 台の三角測量** が強い

## AI の距離は、カメラを替えたら必ず答え合わせする

<!-- 30秒 / 累計 15:45 -->

---

<!-- _class: small-text -->

# 試してみてください

```bash
git clone https://github.com/rsasaki0109/rsasaki-slides
cd rsasaki-slides/physical-ai-03-perception
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install transformers ultralytics opencv-python-headless remotezip
python scripts/fetch.py raw 10 0 1    # KITTI の画像と LiDAR、約 1 GB
curl -O https://s3.eu-central-1.amazonaws.com/avg-kitti/raw_data/2011_09_30_calib.zip
unzip -j 2011_09_30_calib.zip -d raw
python scripts/evaluate.py raw out    # CPU で約 20 分
python scripts/analyze.py out
```

- github.com/DepthAnything/Depth-Anything-V2 ・ github.com/ultralytics/ultralytics
- github.com/opencv/opencv ・ github.com/rsasaki0109/visloc-rs

<span class="credit">詳しい手順は scripts/README.md。Depth Anything V2 Small は Apache-2.0、Ultralytics YOLO は AGPL-3.0</span>

<!-- 30秒 / 累計 16:15 -->

---

<!-- _class: lead -->

# ありがとうございました

<!-- 残り時間は質疑 -->
