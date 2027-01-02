"""게시하지 않는다: 인스타 «지금 뜨는 노래» 목록을 읽고, SONGS에 적은 노래가 영상에 붙는지만 본다. media_publish는 부르지 않는다."""
import json, os, time, urllib.error, urllib.parse, urllib.request
import post

T = os.environ["IG_TOKEN"]; B = "https://graph.facebook.com/v23.0/"
VIDEO = "https://designarrator.github.io/pome-dobe-autopost/posts/2027-01-02/reel.mp4"


def req(path, send=False, **p):
    p["access_token"] = T; q = urllib.parse.urlencode(p)
    r = urllib.request.Request(B + path, data=q.encode(), method="POST") if send else urllib.request.Request(B + path + "?" + q)
    try:
        with urllib.request.urlopen(r, timeout=40) as x: return json.load(x)
    except urllib.error.HTTPError as e: return json.loads(e.read().decode() or "{}")


def err(d):
    e = d.get("error") or {}
    return {k: e.get(k) for k in ("code", "error_subcode", "message", "error_user_msg") if e.get(k)}


u = post.ig_user(T); after = None; n = 0
for page in range(int(os.environ.get("PAGES") or 2)):
    d = req("ig_audio", audio_type="music", user_id=u, **({"after": after} if after else {}))
    if err(d): print("목록 |", err(d)); break
    for a in d.get("audio") or d.get("data") or []:
        n += 1
        print(f"목록 {n} | {a.get('title')} | {a.get('display_artist')} | {a.get('audio_id')} | {round((a.get('duration_in_ms') or 0) / 1000)}초")
    after = ((d.get("paging") or {}).get("cursors") or {}).get("after")
    if not after: break

left = {}
for a in (os.environ.get("SONGS") or "").replace(",", " ").split():
    if not a.isdigit(): print("시험", a, "| 번호가 아님"); continue
    c = req(f"{u}/media", send=True, media_type="REELS", video_url=VIDEO, caption="시험 (게시 안 함)", audio_configuration=json.dumps({"audio_id": a, "audio_volume": 100, "video_volume": 0}))
    print("시험", a, "| 통:", err(c) or "됨")
    if c.get("id"): left[a] = c["id"]
for _ in range(40):
    if not left: break
    time.sleep(6)
    for a in list(left):
        s = req(left[a], fields="status_code,status")
        if s.get("status_code") in ("FINISHED", "ERROR", "EXPIRED") or err(s): print("시험", a, "| 상태:", s.get("status_code"), err(s) or ""); left.pop(a)
if left: print("시험 | 시간 안에 안 끝난 것:", list(left))
