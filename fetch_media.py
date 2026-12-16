"""指定した投稿の元動画・画像を media/ に保存します（Actions →「Fetch media」）。"""
import json, os, sys, urllib.request, urllib.parse
token = os.environ["IG_ACCESS_TOKEN"]; ver = "v25.0"
ids = os.environ["MEDIA_IDS"].split(",")
os.makedirs("media", exist_ok=True)
for mid in ids:
    q = urllib.parse.urlencode({"fields": "id,media_type,media_url,thumbnail_url,caption,timestamp", "access_token": token})
    with urllib.request.urlopen(f"https://graph.facebook.com/{ver}/{mid}?{q}", timeout=30) as r:
        m = json.load(r)
    print("MEDIA", mid, m.get("media_type"), m.get("timestamp"))
    for key, ext in (("media_url", ".mp4" if m.get("media_type") == "VIDEO" else ".jpg"), ("thumbnail_url", "_thumb.jpg")):
        if m.get(key):
            urllib.request.urlretrieve(m[key], f"media/{mid}{ext}")
    with open(f"media/{mid}.txt", "w") as f:
        f.write(m.get("caption") or "")
