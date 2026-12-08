"""トークンが使えるか、投稿先のインスタアカウントが正しいかを確認します。
GitHub の Actions →「Setup check」→「Run workflow」で実行できます。
"""
import json, os, sys, urllib.request, urllib.parse, urllib.error

token = os.environ.get("IG_ACCESS_TOKEN") or sys.exit("Secrets に IG_ACCESS_TOKEN が登録されていません")
ig = os.environ.get("IG_USER_ID")
host = os.environ.get("GRAPH_HOST", "graph.facebook.com")
ver = os.environ.get("GRAPH_VERSION", "v25.0")


def get(path, **params):
    params["access_token"] = token
    url = f"https://{host}/{ver}/{path}?{urllib.parse.urlencode(params)}"
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            return True, json.load(r)
    except urllib.error.HTTPError as e:
        return False, e.read().decode(errors="replace")


ok, me = get("me")
print("トークン:", "OK" if ok else "NG", me)
ok2, accts = get("me/assigned_instagram_accounts", fields="id,username")
print("つながっているインスタ:", accts)
if not ig:
    sys.exit("Secrets に IG_USER_ID が登録されていません")
ok3, prof = get(ig, fields="id,username")
print("投稿先アカウント:", "OK" if ok3 else "NG", prof)
ok4, limit = get(f"{ig}/content_publishing_limit", fields="config,quota_usage")
print("投稿上限の使用状況:", limit)
if not (ok and ok3):
    sys.exit("確認に失敗しました。上のエラー内容を見てください")
print("\n✅ 準備OKです")
