"""指定した投稿の元動画・画像を media/ に保存します（Actions →「Fetch media」）。"""
import json, os, sys, urllib.request, urllib.parse
token = os.environ["IG_ACCESS_TOKEN"]; ver = "v25.0"
codes = os.environ["MEDIA_IDS"].split(",")  # 投稿URLの /reel/XXXX/ の XXXX
ig = os.environ["IG_USER_ID"]
os.makedirs("media", exist_ok=True)
q = urllib.parse.urlencode({"fields": "id,media_type,media_url,thumbnail_url,caption,timestamp,permalink", "limit": 50, "access_token": token})
with urllib.request.urlopen(f"https://graph.facebook.com/{ver}/{ig}/media?{q}", timeout=30) as r:
    items = json.load(r)["data"]
for m in items:
    mid = next((c for c in codes if f"/{c}/" in m.get("permalink", "")), None)
    if not mid:
        continue
    print("MEDIA", mid, m.get("media_type"), m.get("timestamp"))
    for key, ext in (("media_url", ".mp4" if m.get("media_type") == "VIDEO" else ".jpg"), ("thumbnail_url", "_thumb.jpg")):
        if m.get(key):
            urllib.request.urlretrieve(m[key], f"media/{mid}{ext}")
    with open(f"media/{mid}.txt", "w") as f:
        f.write(m.get("caption") or "")
