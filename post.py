"""아직 안 올린 화 가운데 가장 앞의 것을 밤 9시~자정(한국 시간)에 하룻밤 한 화씩 올린다.
깃허브 예약은 몇 시간씩 늦게 돈다(2026-12-26~31 여섯 번 모두 5~10시간). 그래서 날짜로 고르지 않고 순서로 고른다.
schedule.json의 날짜는 «이날보다 먼저 올리지 않는다»는 뜻. 하루 밀리면 뒤 화도 하루씩 밀리고, 건너뛰는 화는 없다.
  post.py          시험 모드(아무것도 안 올림, 연결만 읽어 봄)
  post.py --wait   9시 전이고 3시간 안쪽이면 9시까지 기다린다
  post.py --live   AUTOPOST=on 일 때만 실제로 올린다
토큰은 환경 변수(깃허브 비밀값)에서만 읽는다: IG_TOKEN(통합 로그인 시스템 사용자 토큰) THREADS_TOKEN
인스타는 graph.facebook.com 방식(dahey.trip과 같음). 계정 id는 이 키(시스템 사용자)에 맡겨진 계정에서 pome.dobe를 찾아 쓴다.
"""
import json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).parent
IMG_BASE = os.environ.get("IMG_BASE", "https://designarrator.github.io/pome-dobe-autopost/posts")
IG = "https://graph.facebook.com/v23.0"
IG_NAME = os.environ.get("IG_USERNAME", "pome.dobe")
TH = "https://graph.threads.net/v1.0"
LIVE = "--live" in sys.argv and os.environ.get("AUTOPOST") == "on"
OPEN_HOUR = 21                 # 밤 9시부터 자정 전까지만 올린다
WAIT_MAX = 3 * 3600            # 이보다 일찍 온 실행은 안 기다리고 끝낸다(뒤 예약이 또 온다)

def now(): return datetime.now(timezone(timedelta(hours=9)))

def call(method, url, **params):
    data = urllib.parse.urlencode(params).encode()
    if method == "GET":
        req = urllib.request.Request(url + "?" + data.decode())
    else:
        req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"API 오류 {e.code}: {e.read().decode()[:500]}")

def wait(base, cid, token, field):
    for i in range(30):
        s = call("GET", f"{base}/{cid}", fields=field, access_token=token).get(field)
        if s in ("FINISHED", "PUBLISHED"): return
        # 스레드는 처음 10~40초 동안 ERROR로 보이다가 FINISHED가 된다(12/22 시험). 2분까지는 기다린다.
        if s == "EXPIRED" or (s == "ERROR" and i >= 12): raise SystemExit(f"컨테이너 실패 {cid} {s}")
        time.sleep(10)
    raise SystemExit(f"컨테이너 시간 초과 {cid}")

def ig_user(t):
    if os.environ.get("IG_USER_ID"): return os.environ["IG_USER_ID"]
    # 포트폴리오 목록은 business_management 권한이 있어야 읽힌다. 키에는 그 권한을 안 줬다.
    for r in call("GET", f"{IG}/me/assigned_instagram_accounts", fields="id,username", access_token=t).get("data", []):
        if r.get("username") == IG_NAME: return r["id"]
    raise SystemExit(f"이 키에 인스타 {IG_NAME}가 맡겨져 있지 않음")

def flat(s): return re.sub(r"\s", "", s or "")[:60]

def find(rows, field, text):
    """계정에 이미 같은 글이 있으면 그 id. 기록이 사라져도 두 번 올리지 않게 계정을 직접 본다."""
    return next((r["id"] for r in rows if flat(r.get(field)) == flat(text)), None)

def ig_recent(u, t): return call("GET", f"{IG}/{u}/media", fields="id,caption", limit=25, access_token=t).get("data", [])
def th_recent(t): return call("GET", f"{TH}/me/threads", fields="id,text", limit=25, access_token=t).get("data", [])

def post_instagram(urls, post, rec, save):
    t = os.environ["IG_TOKEN"]; u = ig_user(t)
    rec["id"] = find(ig_recent(u, t), "caption", post["ig_caption"])
    if rec["id"]: rec["done"] = True; save(); print("인스타에 이미 있음, 안 올림"); return
    if post.get("reel"):   # 릴스: 영상에는 소리가 없고 노래는 인스타가 붙인다. 노래가 안 붙으면 사진으로 바꾸지 않고 실패로 끝낸다.
        r = post["reel"]
        c = call("POST", f"{IG}/{u}/media", media_type="REELS", video_url=r["url"], caption=post["ig_caption"], share_to_feed="true",
                 thumb_offset=r["cover_ms"], audio_configuration=json.dumps({"audio_id": r["audio_id"], "audio_volume": 100, "video_volume": 0}), access_token=t)["id"]
    else: c = carousel(u, t, urls, post["ig_caption"])
    wait(IG, c, t, "status_code")
    rec["id"] = call("POST", f"{IG}/{u}/media_publish", creation_id=c, access_token=t)["id"]
    rec["done"] = True; save()

def carousel(u, t, urls, caption):
    kids = [call("POST", f"{IG}/{u}/media", image_url=x, is_carousel_item="true", access_token=t)["id"] for x in urls]
    for k in kids: wait(IG, k, t, "status_code")
    return call("POST", f"{IG}/{u}/media", media_type="CAROUSEL", children=",".join(kids), caption=caption, access_token=t)["id"]

def post_threads(urls, post, rec, save):
    t = os.environ["THREADS_TOKEN"]; th = post["threads"]
    u = os.environ.get("THREADS_USER_ID") or call("GET", f"{TH}/me", fields="id", access_token=t)["id"]
    if not rec.get("id"):
        rec["id"] = find(th_recent(t), "text", th["main"])
        if rec["id"]: rec["done"] = True; save(); print("스레드에 이미 있음, 안 올림(답글이 다 있는지는 눈으로 확인)"); return
        kids = [call("POST", f"{TH}/{u}/threads", media_type="IMAGE", image_url=x, is_carousel_item="true", access_token=t)["id"] for x in urls]
        for k in kids: wait(TH, k, t, "status")
        c = call("POST", f"{TH}/{u}/threads", media_type="CAROUSEL", children=",".join(kids), text=th["main"], access_token=t)["id"]
        wait(TH, c, t, "status")
        rec["id"] = call("POST", f"{TH}/{u}/threads_publish", creation_id=c, access_token=t)["id"]
        rec["replies"] = []; save()
    # 답글은 하나 올릴 때마다 적어 둔다. 끊기면 다음 실행이 그다음 답글부터 잇는다.
    for r in th["replies"][len(rec["replies"]):]:
        time.sleep(20)
        c = call("POST", f"{TH}/{u}/threads", media_type="TEXT", text=r, reply_to_id=(rec["replies"] or [rec["id"]])[-1], access_token=t)["id"]
        wait(TH, c, t, "status")
        rec["replies"].append(call("POST", f"{TH}/{u}/threads_publish", creation_id=c, access_token=t)["id"]); save()
    rec["done"] = True; save()

CHANNELS = {"instagram": ("인스타", post_instagram), "threads": ("스레드", post_threads)}

def log_of(n): return ROOT/"posted"/f"{n}화.json"
def load(n): return json.loads(log_of(n).read_text()) if log_of(n).exists() else {}

def pick(ch, tonight):
    """이 채널에서 오늘 밤 올릴 (날짜, 화). 없으면 None. 채널마다 따로 세서 한쪽이 고장나도 다른 쪽은 간다.
    0은 소개글: 하룻밤 한 화에 안 들어가서 같은 밤에 다음 화가 이어진다.
    스레드는 1화 앞(1/1), 인스타는 2화 앞(1/2 다혜 Go)에 올린다."""
    eps = sorted((d, n) for d, n in json.loads((ROOT/"schedule.json").read_text()).items() if not d.startswith("_"))
    eps = [(d, n) for d, n in eps if {"instagram": "ig_caption", "threads": "threads"}[ch] in content(d)[0]]
    recs = {n: load(n).get(ch, {}) for _, n in eps}
    if any(n and r.get("done") and r.get("night") == tonight for n, r in recs.items()): return None
    return next(((d, n) for d, n in eps if d <= tonight and not recs[n].get("done")), None)

def content(d):
    post = json.loads((ROOT/"posts"/d/"post.json").read_text())
    if post.get("reel"): post["reel"]["url"] = f"{IMG_BASE}/{d}/reel.mp4"
    return post, [f"{IMG_BASE}/{d}/{p.name}" for p in sorted((ROOT/"posts"/d).glob("[0-9][0-9].jpg"))]

def live():
    t = now(); tonight = t.strftime("%Y-%m-%d"); failed = False
    if t.hour < OPEN_HOUR: print(f"{t:%m/%d %H:%M} 밤 9시~자정이 아니라 안 올림"); return 0
    for ch, (name, send) in CHANNELS.items():
        n = 0
        while n == 0:   # 소개글(0)을 올렸으면 다음 화까지 이어서
            got = pick(ch, tonight)
            if not got: print(name, "오늘 밤 올릴 것 없음"); break
            d, n = got; post, urls = content(d); log = load(n); rec = log.setdefault(ch, {})
            def save():
                rec["night"] = tonight; log_of(n).parent.mkdir(exist_ok=True)
                log_of(n).write_text(json.dumps(log, ensure_ascii=False, indent=1))
            try: send(urls, post, rec, save); print(f"{name} {n}화 끝", rec["id"])
            except (Exception, SystemExit) as e: failed = True; print(f"{name} {n}화 실패: {e}"); break
    return 1 if failed else 0

def check():
    """아무것도 안 올리고 읽기만 한다."""
    tonight = now().strftime("%Y-%m-%d")
    for ch, (name, _) in CHANNELS.items():
        got = pick(ch, tonight)
        if not got: print(name, "오늘 밤 올릴 것 없음"); continue
        post, urls = content(got[0])
        print(f"{name} 다음 차례 {got[1]}화 · 사진 {len(urls)}장 · 캡션 {len(post.get('ig_caption', ''))}자 · 스레드 답글 {len(post['threads']['replies'])}개")
        try: print("  사진 주소:", urllib.request.urlopen(urllib.request.Request(urls[0], method="HEAD"), timeout=20).status)
        except Exception as e: print("  사진 주소 아직 안 열림:", urls[0], e)
        if ch == "instagram" and post.get("reel"):
            r = post["reel"]; print("  릴스로 올림 · 노래", r.get("song"), r["audio_id"])
            try: print("  영상 주소:", urllib.request.urlopen(urllib.request.Request(r["url"], method="HEAD"), timeout=20).status)
            except Exception as e: print("  영상 주소 아직 안 열림:", r["url"], e)
    bad = False
    for key, name, read in (("IG_TOKEN", "인스타", lambda t: ig_recent(ig_user(t), t)), ("THREADS_TOKEN", "스레드", th_recent)):
        if not os.environ.get(key): print(name, "토큰 없음"); continue
        try: print(name, "연결됨 · 최근 글", len(read(os.environ[key])), "개 읽음")
        except (Exception, SystemExit) as e: bad = True; print(name, "연결 실패:", e)
    return 1 if bad else 0

def wait_open():
    t = now(); left = (t.replace(hour=OPEN_HOUR, minute=0, second=0, microsecond=0) - t).total_seconds()
    tonight = t.strftime("%Y-%m-%d")
    if 0 < left <= WAIT_MAX and any(pick(ch, tonight) for ch in CHANNELS):
        print(f"{t:%H:%M} 도착, 9시까지 {left/60:.0f}분 기다림", flush=True); time.sleep(left + 5)

if __name__ == "__main__":
    sys.exit(wait_open() if "--wait" in sys.argv else live() if LIVE else check())
