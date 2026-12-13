---
marp: true
theme: uncover
paginate: true
header: "3DGS × カメラ姿勢"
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

# 綺麗な 3DGS でも<br>ロボットの地図には使えないことがある

## カメラ姿勢のズレは、いつもの画質評価では見えない<br>── LiDAR SLAM・VI-SLAM・SfM で検証

@rsasaki0109

<!-- 15秒 / 累計 0:15 -->

---

# 自己紹介

- **佐々木 涼平**（X: @rsasaki010 / GitHub: @rsasaki0109）
- 仕事はロボティクス関係
- ロボティクス系のオープンソース開発が好き
  - lidar_slam / visloc-rs（SfM・VI-SLAM・3DGS を Rust で）

<!-- 15秒 / 累計 0:30 -->

---

# 今日の話

1. 今のロボットは 3DGS をどう使うか
2. 姿勢の出どころだけ変えて、同じ 3DGS を学習
3. ふつうの PSNR では見えないズレ
4. 学習中の姿勢最適化で直る？
5. じゃあどうする

<!-- 10秒 / 累計 0:40 -->

---

# 今のロボットは地図を座標で使う

![h:250](img/kitti_3dgs_drive_sim.gif)

ロボットを置いた位置から 3DGS を描画 → その絵だけで自己位置推定
（LiDAR SLAM の姿勢で作った KITTI 2.2 km を完走、**平均誤差 0.25 m**）
→ **「この位置から見るとこう見える」が正しい** ことが必要

<span class="credit">KITTI raw (CC BY-NC-SA 3.0) / RobotNativeEngine で走行</span>

<!-- 35秒 / 累計 1:15 / シミュレータも自己位置推定も、メートルの座標を渡して絵を描かせる。撮影した経路の上で綺麗に見えるだけでは足りない -->

---

# SfM の 3DGS を実際の位置から見ると

![h:390](img/hero_self_vs_true.png)

<span class="credit">KITTI raw 0018 (CC BY-NC-SA 3.0)</span>

<!-- 40秒 / 累計 1:55 / 評価用に外した写真。ふつうの評価（上）では 22 dB で綺麗。でもロボットが実際にいる位置から描くと（下）崩壊。自己位置推定もシミュレータもこの下の絵を見ることになる -->

---

<!-- _class: small-text -->

# 何をしたか

- KITTI raw 0018、カラー画像 **199 枚**（約 290 m、90° 右折 1 回）
- 同じ画像・同じ学習器で **カメラ姿勢の出どころだけ** 変える
  - 真値（GPS/INS）、**LiDAR + IMU**（lidar_slam）
  - **ステレオ + IMU**（VI-SLAM）、**カメラだけ SfM**（COLMAP）
- 8 枚に 1 枚（25 枚）は学習に使わず、2 通りで描画して評価
  - **自分の姿勢で描画** = ふつうの評価
  - **真の位置で描画** = ロボット・シミュレータが見る絵

<!-- 35秒 / 累計 2:30 / 真の位置 = GPS/INS の位置を、学習視点で合わせた相似変換 1 個で 3DGS の座標に移したもの -->

---

# ふつうの PSNR では差が見えない

| カメラ姿勢 | 軌跡誤差 | 自分の姿勢 | **真の位置** |
|---|---:|---:|---:|
| 真値 GPS/INS | – | 18.9 dB | 18.9 dB |
| LiDAR + IMU | 0.23 m | 19.5 dB | **15.1 dB** |
| ステレオ + IMU | 0.28 m | 19.5 dB | **14.8 dB** |
| SfM（マッチ 20 枚） | 1.8 m | 19.1 dB | **11.4 dB** |
| SfM（マッチ 10 枚） | 23 m | 19.0 dB | **8.4 dB** |

自分の姿勢では **全部 約 19 dB**、真値がむしろ最低
→ 3DGS は **姿勢のズレごと辻褄を合わせてしまう**

<span class="credit">PSNR = Peak Signal-to-Noise Ratio（ピーク信号対雑音比）: 描画画像と実写真の近さ。高いほど良い</span>

<!-- 55秒 / 累計 3:25 / 軌跡誤差は最良の相似変換で重ねた後の RMSE。0.23 m のズレでも真の位置では −4 dB -->

---

<!-- _class: small-text -->

# SfM のズレ方: スケールが途中で跳ぶ

![h:370](img/traj_scale.png)

右折で局所スケールが **×1.8** → 後からスケールを 1 個掛けても直らない
（掛けて LiDAR 点群で初期化しても真の位置で 8.3 / 11.4 dB）

<!-- 50秒 / 累計 4:15 / マッチ範囲の設定で 1.8 m〜24 m と大きくぶれる。IMU を推定の中に入れた VI-SLAM は 0.28 m で LiDAR とほぼ同等 -->

---

<!-- _class: small-text -->

# 学習中に姿勢も最適化したら？

visloc-rs に姿勢最適化を追加（各視点の姿勢を Adam で更新）して同じ学習

| カメラ姿勢 | 軌跡誤差 なし → あり | 真の位置 なし → あり |
|---|---:|---:|
| LiDAR + IMU | 0.23 → 0.37 m | 15.1 → 14.7 dB |
| SfM（マッチ 20 枚） | 1.8 → 1.9 m | 11.4 → 11.6 dB |
| SfM（マッチ 10 枚） | 23.1 → 23.0 m | 8.4 → 8.4 dB |

真値に **ランダムなズレ**（0.51 m / 1.6°）を足すと 0.44 m / 1.1° まで戻る
→ 局所的なズレは少し直るが、**スケールの跳びのような大域的な歪みは直らない**
<span class="credit">簡易な実装（平均位置経由の勾配）・7,000 step での結果</span>

<!-- 40秒 / 累計 4:55 / 写真の見た目を合わせるだけでは、どこが何メートルかの情報は戻らない -->

---

<!-- _class: small-text -->

# じゃあどうする

1. **評価は独立した姿勢で**: 学習外の視点を GPS/INS やモーキャプの位置で描く
   `gsplat_eval --ref-data <真値の COLMAP モデル>`（visloc-rs に追加した）
2. **姿勢は IMU を推定の中に**: ステレオ + IMU **0.28 m** ≈ LiDAR + IMU **0.23 m**
   後からスケールを合わせるのではなく、SLAM / VIO として一緒に解く
3. **使い道で評価を選ぶ**: 見た目だけならふつうの PSNR で十分、
   座標で使うロボット・シミュレータなら真の位置で
   （物や意味で動く将来のロボットなら、必要な正しさも変わるかも）

<!-- 40秒 / 累計 5:35 / 今の ROS などのスタックは地図を座標で使う。セマンティックに使うなら局所的な整合性で足りるかもしれないが、距離・センサ融合・物理はメートルが要る -->

---

<!-- _class: small-text -->

# まとめ

- 学習外視点の PSNR は **姿勢の良し悪しを映さない**（5 通りとも約 19 dB）
- 真の位置で描くと差が出る: **0.23 m のズレでも −4 dB**、SfM は 8〜11 dB
- SfM の誤差は **スケールの跳び**: 相似変換でも姿勢最適化でも直らない
- 注意: KITTI 1 区間 × 各 1 回、CPU 学習、真値の GPS/INS にも誤差あり

<!-- 30秒 / 累計 6:05 -->

---

<!-- _class: lead -->
<!-- _paginate: false -->

## 結論

# 見た目が綺麗な 3DGS でも<br>位置が正しいとは限らない

今のロボットの地図にするなら<br>**姿勢は IMU 込みで推定し、評価は真の位置で**

<span class="credit">座標で地図を使う今のロボットの話。意味で動く将来のロボットでは要件が変わるかもしれない</span>

<!-- 15秒 / 累計 6:20 -->

---

<!-- _class: lead -->
<!-- _paginate: false -->

# ありがとうございました

## github.com/rsasaki0109/lidar_slam<br>github.com/rsasaki0109/visloc-rs

検証の手順とスクリプト: lidar_slam `docs/readme-media.md`

<!-- 10秒 / 累計 6:30（7分枠に 30秒の余裕） -->
