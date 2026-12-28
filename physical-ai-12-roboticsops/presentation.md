---
marp: true
theme: uncover
paginate: true
header: "フィジカル AI 勉強会 #12 RoboticsOps 編"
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

<div class="series"><small>フィジカル AI 勉強会 #12</small>RoboticsOps 編</div>

# 1 つの走行で良くなった変更は、<br>別の走行で悪くなることがある

## 自分の OSS（lidar_slam）を 19 回動かして、変更の確かめ方を考えた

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

1. RoboticsOps とは
2. 同じ入力なら、同じ結果が出るか
3. 「影響しないはず」の設定を変えると
4. 別の走行で確かめると
5. 自分の OSS での回し方

<!-- 20秒 / 累計 1:10 -->

---

<!-- _class: small-text -->

# RoboticsOps：変え続けても壊さない仕組み

| | 見る（認識） | 決める（計画） | 動かす（制御） |
|---|---|---|---|
| 毎日変わるもの | センサ・取り付け・学習データ | 地図・設定 | 体・モーター・設定 |
| 確かめたいこと | 前より悪くなっていないか | 同じ入力で同じ答えか | 遅れ・速さが変わっていないか |

- コード・設定・データ・センサは、**毎日少しずつ変わる**
- 変えるたびに、「前より悪くなっていないか」を自動で確かめたい（回帰テスト）
- 今日は、自分の OSS の **lidar_slam** で、その確かめ方そのものを試す

<span class="credit">Ops（運用）を、ソフトウェアの DevOps・機械学習の MLOps になぞらえた言い方</span>

<!-- 50秒 / 累計 2:00 -->

---

<!-- _class: small-text -->

# 実験：lidar_slam を 19 回動かす

<div class="cols">
<div>

- 第 1 回と同じ **KITTI 05**（2.2 km）と、別の道 **KITTI 07**（0.7 km）
- 同じ設定で 6 回（1 スレッド × 3、4 スレッド × 3）
- 「影響しないはず」の小さな変更 6 つを、両方の道で
  - 点を間引く箱、対応を探す距離、近い点を捨てる距離、反復の上限
- 誤差は第 1 回と同じ測り方（正解は OXTS）

</div>
<div>

![](img/routes.png)

</div>
</div>

<span class="credit">lidar_slam のオドメトリ部（RKO-LIO を改造したもの）、第 1 回と同じ設定。1 回 1 分前後。scripts/ops_runs.py</span>

<!-- 50秒 / 累計 2:50 -->

---

<!-- _class: small-text -->

# 同じ入力なら、ビット単位で同じ結果

| KITTI 05 で動かした設定 | 誤差 | 出力の指紋 |
|---|---:|---|
| 1 スレッド × 3 回 | 1.795 m | 22810d18…（3 回とも） |
| 4 スレッド × 3 回 | 1.795 m | 22810d18…（3 回とも） |
| 反復の上限 50 回 | 1.802 m | 03f5768a… |

- 同じ設定の 6 回は、出力のファイルが **1 ビットも違わない**
- だから、変更の前後で **出力が変わったか** を、指紋の比較だけで確かめられる
- 「反復の上限 50 回」は、05 では指紋が変わり、**07 では同じ** だった。1 つの走行で同じでも、安心できない

<span class="credit">md5 は、ファイルの中身から計算する短い指紋。1 ビットでも違えば別の値になる。scripts/md5_kitti05.txt</span>

<!-- 60秒 / 累計 3:50 -->

---

# 小さな変更で、誤差が 9% 動く

![h:370](img/params.png)

<span class="credit">同じ設定の結果（05：1.80 m、07：0.37 m）からの変化。−は改善</span>

<!-- 50秒 / 累計 4:40 -->

---

<!-- _class: small-text -->

# 05 で良くなる変更が、07 では悪くなる

<div class="cols">
<div>

- 「対応を探す距離 0.55 m」は 05 で **−2%**、07 で **+3%**。0.45 m はその逆
- 05 だけ見て調整すると、07 を悪くする変更を採用してしまう
- どちらの道でも良くなるのは、6 つのうち 2 つ。「点を間引く箱 1.1 m」は **−9% と −8%**
- → 1 つの走行は、第 11 回でいう **「1 回の試行」**。1 回で採用を決めない

</div>
<div>

![](img/change_05_vs_07.png)

</div>
</div>

<span class="credit">数字は位置の誤差（APE の RMSE）の変化。−は改善</span>

<!-- 60秒 / 累計 5:40 -->

---

# 両方で良くなる変更が、採用の候補

![h:400](img/error_along_route.png)

<span class="credit">元の設定と「点を間引く箱 1.1 m」の、走った距離ごとの位置の誤差。2 本だけなので、まだ候補。他の走行でも確かめてから採用する</span>

<!-- 40秒 / 累計 6:20 -->

---

# 変更の確かめ方（自分の OSS の場合）

![w:1120](img/release_checks.png)

<span class="credit">lidar_slam の開発記録（bench_report）と GitHub Actions（real-data-e2e：毎晩、main：release-readiness の APE 0.10 m）。動かす環境もイメージの指紋（sha256）で固定している</span>

<!-- 60秒 / 累計 7:20 -->

---

<!-- _class: small-text -->

# 学習したロボットでは、もっと難しい

| | lidar_slam | 学習した歩き方（第 7・9 回） |
|---|---|---|
| 同じ入力で同じ結果 | ビット単位で同じ | 練習をやり直すと別の歩き方になる |
| 1 回の確認にかかる時間 | 1 分 | 練習に 1 時間、確かめるのに数十分 |
| 「影響しないはず」の変更 | 誤差が最大 9% 動く | 立ち止まる歩き方になることもある（第 9 回） |

- 学習するロボットは、**練習のやり直し自体がばらつく**
- だから、データ・設定・乱数・できた方策を **全部セットで残す** 必要がある

<span class="credit">第 7・9 回の学習は乱数 1 回分だけ。このシリーズでも、練習のやり直しのばらつきは測れていない</span>

<!-- 60秒 / 累計 8:20 -->

---

# 確かめた走行は、まだ 2 本だけ

- 確かめたのは **オドメトリ部だけ**。地図の作り直し（ループ閉じ込み）は入れていない
- 走行は 2 本だけ。2〜3% の差が、他の走行でも同じ向きになるかは分からない
- 本物の現場で壊れる原因（センサの故障・時刻のずれ・取り付けの変化）は試していない
  - 取り付けのずれは第 2 回で扱った

<!-- 45秒 / 累計 9:05 -->

---

# 大規模モデルの時代にも要るのか

- 大規模モデルは、入れ替えるたびに **全部の振る舞いが少しずつ変わる**
- 同じ入力で同じ答えが出るとも限らない
- だからこそ、**決まったテストを、決まった基準で、毎回** 回す仕組みが要る
- → 今日の 4 つ（指紋・事前の基準・毎晩・止める閾値）は、そのまま使える

<span class="credit">ここは予想</span>

<!-- 45秒 / 累計 9:50 -->

---

# まとめ

- lidar_slam は、同じ入力ならスレッド数を変えてもビット単位で同じ結果
- 「影響しないはず」の設定の変更で、位置の誤差は最大 9% 動いた
- KITTI 05 で良くなる変更が、KITTI 07 では悪くなることがあった
- 変更は、複数の走行で、先に決めた基準で採用する

<!-- 45秒 / 累計 10:35 -->

---

<!-- _class: small-text -->

# シリーズ全体を振り返る

| 回 | 分かったこと |
|---|---|
| 1〜2 | 居場所はセンサの組み合わせで決まり、センサのずれは測って合わせる |
| 3〜4 | 距離は 2 台のカメラ、迷わないためには地図と見比べ続ける |
| 5〜7 | 自分の遅さを知る制御、掴む余裕は 2 cm、歩き方は練習の幅で決まる |
| 8〜10 | 式で書ければ学習データは要らない、シミュレータは模型、大規模モデルは「何を」に強い |
| 11〜12 | 成功率は測り方とセット、変更は複数の走行で確かめる |

- どの回も、**測って比べると、思い込みと違う所が見つかった**

<!-- 60秒 / 累計 11:35 -->

---

<!-- _class: lead -->

# 結論

## 1 つの走行・1 回の試行で、変更を採用しない
## 同じ結果が出る仕組みを作り、先に決めた基準で、複数の場面で確かめる

<!-- 30秒 / 累計 12:05 -->

---

<!-- _class: small-text -->

# 試してみてください

```bash
# lidar_slam（github.com/rsasaki0109/lidar_slam）を入れて、KITTI raw を rosbag に（第 1 回）
python scripts/ops_runs.py base.yaml kitti05_bag/bag out05 evaluate.py python python
VARIANTS=repeat0,voxel1.1,corr0.45 python scripts/ops_runs.py base.yaml kitti07_bag/bag out07 evaluate.py python python
md5sum out05/run_*/odometry_tum.txt         # 出力が同じかを指紋で比べる
python scripts/plot.py scripts/ops_kitti05.txt scripts/ops_kitti07.txt params.png
```

- github.com/rsasaki0109/lidar_slam（自分の OSS）
- github.com/MichaelGrupp/evo（軌跡の誤差を測る OSS）

<!-- 30秒 / 累計 12:35 -->

---

<!-- _class: lead -->

# ありがとうございました

<!-- 残り時間は質疑 -->
