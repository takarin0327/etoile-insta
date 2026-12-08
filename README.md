# インスタ自動投稿（Étoile Moment）

## しくみ
1. `queue/` に投稿フォルダを入れる（例 `queue/20261210-1200_出産祝い/`）
   - フォルダ名の先頭 = 投稿予定の日本時間（YYYYMMDD-HHMM）
   - `caption.txt` = キャプション、`01.jpg` `02.jpg` … = 画像（JPEGのみ、1〜10枚、名前順）
2. GitHub Actions が30分ごとに確認し、予定時刻を過ぎたものを1回に1件だけ投稿
3. 投稿したフォルダは `posted/` に移動し、`posted.json` に投稿IDを記録

## 準備（1回だけ）
- このフォルダを **公開（public）リポジトリ** としてGitHubに置く（画像をURLで渡すため。トークンは入れない）
- リポジトリの Settings → Secrets and variables → Actions に次の2つを登録
  - `IG_ACCESS_TOKEN`：Metaの画面で生成したトークン
  - `IG_USER_ID`：`setup_check.py` で表示されるID
- Actions タブ →「Instagram autopost」→「Run workflow」で `dry_run=1` にして試運転

## 注意
- APIのカルーセル上限は **10枚**（運用メモの「最大20枚」はアプリからの手動投稿の場合）
- ハッシュタグ6個以上・JPEG以外の画像があると、そのフォルダは投稿せずに止まります
- トークンや `.env` は絶対にコミットしない

## 動作確認
Actions タブ →「Setup check」→「Run workflow」で、トークンと投稿先アカウントを確認できます（投稿はしません）。

## リール（動画）
投稿フォルダに `video.mp4`（1本）と `caption.txt`、任意で `cover.jpg` を入れます。画像は入れません。
動画は GitHub Pages（https://takarin0327.github.io/etoile-insta/）から渡します。Settings → Pages で「main / (root)」を公開しておく必要があります。
