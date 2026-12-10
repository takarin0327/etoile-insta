"""Étoile Moment インスタ自動投稿スクリプト

queue/ の中の「投稿フォルダ」を、予定時刻を過ぎたものから順に1件ずつ投稿し、
投稿できたフォルダは posted/ に移動します。

投稿フォルダの作り方:
  queue/20261210-1200_出産祝い/      ← 名前の先頭が予定日時（日本時間 YYYYMMDD-HHMM）
      caption.txt                    ← キャプション（ハッシュタグは5個まで）
      01.jpg, 02.jpg, ...            ← 画像（JPEGのみ・名前順に並ぶ・1〜10枚）
  リールの場合は画像の代わりに:
      video.mp4                      ← 動画1本（縦9:16推奨）
      cover.jpg                      ← 任意。カバー画像（なければ1.5秒目の画面）

必要な環境変数（GitHubの Secrets に入れる。ファイルには書かない）:
  IG_ACCESS_TOKEN   Metaの画面で生成したアクセストークン
  IG_USER_ID        インスタのアカウントID（setup_check.py で確認できます）
  IMAGE_BASE_URL    画像を公開しているURLの頭
                    例: https://raw.githubusercontent.com/<ユーザー名>/<リポジトリ名>/main
任意:
  VIDEO_BASE_URL    動画を公開しているURLの頭（GitHub Pages。未設定なら IMAGE_BASE_URL）
  GRAPH_HOST        既定 graph.facebook.com（旧Instagramログイン方式なら graph.instagram.com）
  GRAPH_VERSION     既定 v25.0
  DRY_RUN=1         投稿せずに、何を投稿するかだけ表示
"""
import json
import os
import shutil
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

JST = timezone(timedelta(hours=9))
ROOT = Path(__file__).resolve().parent
QUEUE = ROOT / "queue"
POSTED = ROOT / "posted"
SKIPPED = ROOT / "skipped"
STALE_HOURS = 3
MAX_HASHTAGS = 5
MAX_IMAGES = 10  # APIのカルーセル上限は10枚（アプリからの手動投稿は20枚まで可）


def env(name, default=None, required=True):
    v = os.environ.get(name, default)
    if required and not v:
        sys.exit(f"環境変数 {name} が設定されていません")
    return v


def api(method, path, params):
    host = env("GRAPH_HOST", "graph.facebook.com")
    ver = env("GRAPH_VERSION", "v25.0")
    params = dict(params, access_token=env("IG_ACCESS_TOKEN"))
    url = f"https://{host}/{ver}/{path}"
    data = urllib.parse.urlencode(params).encode()
    if method == "GET":
        req = urllib.request.Request(f"{url}?{data.decode()}")
    else:
        req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        raise RuntimeError(f"API エラー {e.code} ({path}): {body}") from None


def due_time(folder: Path):
    try:
        return datetime.strptime(folder.name[:13], "%Y%m%d-%H%M").replace(tzinfo=JST)
    except ValueError:
        return None


def validate(folder: Path):
    """画像カルーセル（JPEG 1〜10枚）か、リール（video.mp4 1本 + 任意で cover.jpg）"""
    caption = (folder / "caption.txt").read_text(encoding="utf-8").strip()
    files = [p for p in folder.iterdir() if p.is_file() and p.name != "caption.txt"]
    videos = sorted(p for p in files if p.suffix.lower() == ".mp4")
    errors = []
    if videos:
        images = videos
        others = [p.name for p in files if p not in videos and p.name != "cover.jpg"]
        if len(videos) > 1:
            errors.append("動画は1本だけにしてください")
        if others:
            errors.append(f"リールのフォルダに余分なファイルがあります: {others}")
    else:
        images = sorted(p for p in files if p.suffix.lower() in (".jpg", ".jpeg"))
        others = [p.name for p in files if p not in images]
        if not images:
            errors.append("JPEG画像がありません")
        if len(images) > MAX_IMAGES:
            errors.append(f"画像が{len(images)}枚あります（APIの上限は{MAX_IMAGES}枚）")
        if others:
            errors.append(f"JPEG以外のファイルがあります: {others}（PNGはJPEGに変換してください）")
    tags = [w for w in caption.split() if w.startswith("#")]
    if len(tags) > MAX_HASHTAGS:
        errors.append(f"ハッシュタグが{len(tags)}個あります（上限{MAX_HASHTAGS}個）")
    if len(caption) > 2200:
        errors.append("キャプションが2,200文字を超えています")
    return caption, images, errors


def image_url(path: Path):
    if path.suffix.lower() == ".mp4":
        base = (os.environ.get("VIDEO_BASE_URL") or env("IMAGE_BASE_URL")).rstrip("/")
    else:
        base = env("IMAGE_BASE_URL").rstrip("/")
    rel = path.relative_to(ROOT).as_posix()
    return f"{base}/{urllib.parse.quote(rel)}"


def wait_ready(container_id, tries=10):
    for _ in range(tries):
        status = api("GET", container_id, {"fields": "status_code"}).get("status_code")
        if status == "FINISHED":
            return
        if status in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"コンテナ {container_id} の状態が {status} です")
        time.sleep(30)
    raise RuntimeError(f"コンテナ {container_id} の準備が{tries * 30 // 60}分以内に終わりませんでした")


def publish(folder: Path, caption, images):
    ig = env("IG_USER_ID")
    if images[0].suffix.lower() == ".mp4":
        params = {"media_type": "REELS", "video_url": image_url(images[0]),
                  "caption": caption, "share_to_feed": "true"}
        cover = folder / "cover.jpg"
        if cover.exists():
            params["cover_url"] = image_url(cover)
        else:
            params["thumb_offset"] = "1500"
        cid = api("POST", f"{ig}/media", params)["id"]
        wait_ready(cid, tries=30)   # 動画は処理に時間がかかるので最大15分待つ
        return api("POST", f"{ig}/media_publish", {"creation_id": cid})["id"]
    if len(images) == 1:
        cid = api("POST", f"{ig}/media", {"image_url": image_url(images[0]), "caption": caption})["id"]
    else:
        children = []
        for img in images:
            children.append(api("POST", f"{ig}/media",
                                {"image_url": image_url(img), "is_carousel_item": "true"})["id"])
        for c in children:
            wait_ready(c)
        cid = api("POST", f"{ig}/media", {"media_type": "CAROUSEL",
                                          "children": ",".join(children),
                                          "caption": caption})["id"]
    wait_ready(cid)
    return api("POST", f"{ig}/media_publish", {"creation_id": cid})["id"]


def main():
    now = datetime.now(JST)
    dry = os.environ.get("DRY_RUN") == "1"
    QUEUE.mkdir(exist_ok=True)
    folders = sorted(f for f in QUEUE.iterdir() if f.is_dir())
    due = [f for f in folders if due_time(f) and due_time(f) <= now]
    for f in folders:
        if not due_time(f):
            print(f"スキップ（フォルダ名の先頭が YYYYMMDD-HHMM になっていません）: {f.name}")
    if not due:
        print(f"{now:%Y-%m-%d %H:%M} 時点で投稿予定のものはありません")
        return
    # 予定から3時間以上過ぎたものは、まとめて連投しないよう skipped/ に回す
    stale = [f for f in due if now - due_time(f) > timedelta(hours=STALE_HOURS)]
    for f in stale:
        if not dry:
            SKIPPED.mkdir(exist_ok=True)
            shutil.move(str(f), str(SKIPPED / f.name))
        print(f"予定から{STALE_HOURS}時間以上過ぎたので投稿せず skipped/ に移しました: {f.name}")
    due = [f for f in due if f not in stale]
    if not due:
        return
    # 連投を避けるため、1回の実行で投稿するのは1件だけ（古いものから）
    folder = due[0]
    caption, images, errors = validate(folder)
    if errors:
        sys.exit(f"{folder.name} は投稿できません:\n- " + "\n- ".join(errors))
    print(f"投稿します: {folder.name}（{'リール動画' if images[0].suffix.lower() == '.mp4' else f'画像{len(images)}枚'}）")
    for img in images:
        print("  ", image_url(img))
    if dry:
        print("DRY_RUN のため投稿はしません")
        return
    media_id = publish(folder, caption, images)
    POSTED.mkdir(exist_ok=True)
    shutil.move(str(folder), str(POSTED / folder.name))
    (POSTED / folder.name / "posted.json").write_text(
        json.dumps({"media_id": media_id, "posted_at": datetime.now(JST).isoformat()},
                   ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"投稿しました: media_id={media_id}")


if __name__ == "__main__":
    main()
