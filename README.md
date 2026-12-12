# rsasaki-slides

Marp で作成したスライドを GitHub Pages で公開するリポジトリ。

## 公開スライド

| スライド | URL |
|---------|-----|
| オープンソース活動はいいぞ | [oss-is-good](https://rsasaki0109.github.io/rsasaki-slides/oss-is-good/) |
| 3DGS のロボティクス活用 | [3dgs-robotics](https://rsasaki0109.github.io/rsasaki-slides/3dgs-robotics/) |
| visloc-rs: VI-SLAM / SfM / 3DGS を Rust でフルスクラッチ | [visloc-rs](https://rsasaki0109.github.io/rsasaki-slides/visloc-rs/) |
| 3DGS のカメラ姿勢、LiDAR SLAM で作ると何が違う？ | [lidar-slam-3dgs](https://rsasaki0109.github.io/rsasaki-slides/lidar-slam-3dgs/) |

**スライド一覧:** https://rsasaki0109.github.io/rsasaki-slides/

## 仕組み

- `main` ブランチに push すると GitHub Actions が自動で HTML + PDF をビルド
- GitHub Pages にデプロイ
- 各フォルダの `presentation.md` が 1 つのスライドに対応

## ローカルプレビュー

```bash
# インストール
npm install -g @marp-team/marp-cli

# スライドサーバー起動（ライブリロード付き）
marp oss-is-good/presentation.md --server

# HTML 出力
marp oss-is-good/presentation.md --html --output oss-is-good/output.html

# PDF 出力
marp oss-is-good/presentation.md --html --pdf --output oss-is-good/output.pdf
```

## 新しいスライドの追加方法

```bash
# 1. フォルダを作成
mkdir -p my-new-talk/img

# 2. presentation.md を作成（frontmatter に marp: true を忘れずに）
cat > my-new-talk/presentation.md << 'EOF'
---
marp: true
theme: uncover
paginate: true
---

# タイトル
EOF

# 3. push すれば自動でビルド＆公開
git add my-new-talk/
git commit -m "Add my-new-talk slides"
git push
```

公開先: `https://rsasaki0109.github.io/rsasaki-slides/my-new-talk/`
