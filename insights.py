"""投稿ごとのインサイトを表示します（Actions →「Insights」→「Run workflow」）。"""
import json, os, sys, urllib.request, urllib.parse, urllib.error
token = os.environ["IG_ACCESS_TOKEN"]; ig = os.environ["IG_USER_ID"]
host = os.environ.get("GRAPH_HOST", "graph.facebook.com"); ver = os.environ.get("GRAPH_VERSION", "v25.0")

def get(path, **params):
    params["access_token"] = token
    try:
        with urllib.request.urlopen(f"https://{host}/{ver}/{path}?{urllib.parse.urlencode(params)}", timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return {"error": e.read().decode(errors="replace")[:300]}

print("ACCOUNT", json.dumps(get(ig, fields="username,followers_count,media_count"), ensure_ascii=False))
media = get(f"{ig}/media", fields="id,timestamp,media_type,like_count,comments_count,permalink,caption", limit=50)
if "error" in media:
    sys.exit(f"media取得エラー: {media['error']}")
for m in media.get("data", []):
    ins = get(f"{m['id']}/insights", metric="reach,views,saved,shares,total_interactions,profile_visits,follows")
    vals = {d["name"]: d["values"][0]["value"] for d in ins.get("data", [])} if "data" in ins else {"error": ins.get("error")}
    if "error" in vals:  # 一部の指標が使えない場合は基本の指標だけ
        ins = get(f"{m['id']}/insights", metric="reach,saved,shares,total_interactions")
        vals = {d["name"]: d["values"][0]["value"] for d in ins.get("data", [])} if "data" in ins else {"error": ins.get("error")}
    first = (m.get("caption") or "").split("\n")[0][:40]
    print("MEDIA", json.dumps({"time": m["timestamp"], "type": m["media_type"], "likes": m.get("like_count"),
                               "comments": m.get("comments_count"), **vals, "first_line": first,
                               "link": m.get("permalink")}, ensure_ascii=False))
