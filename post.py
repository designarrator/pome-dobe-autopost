"""오늘(한국 시간) 올릴 화를 인스타·스레드에 올린다.
기본은 시험 모드(아무것도 안 올림). AUTOPOST=on 이고 --live 일 때만 실제로 올린다.
토큰은 환경 변수(깃허브 비밀값)에서만 읽는다: IG_TOKEN(통합 로그인 시스템 사용자 토큰) THREADS_TOKEN
인스타는 graph.facebook.com 방식(dahey.trip과 같음). 계정 id는 포트폴리오 Palo & Alto에서 pome.dobe를 찾아 쓴다.
"""
import json, os, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).parent
IMG_BASE = os.environ.get("IMG_BASE", "https://designarrator.github.io/pome-dobe-autopost/posts")
IG = "https://graph.facebook.com/v23.0"
BIZ = os.environ.get("META_BUSINESS_ID", "129853015467516")  # Palo & Alto
IG_NAME = os.environ.get("IG_USERNAME", "pome.dobe")
TH = "https://graph.threads.net/v1.0"
LIVE = "--live" in sys.argv and os.environ.get("AUTOPOST") == "on"
day = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--date=")),
           datetime.now(timezone(timedelta(hours=9))).strftime("%Y-%m-%d"))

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
    for _ in range(30):
        s = call("GET", f"{base}/{cid}", fields=field, access_token=token).get(field)
        if s in ("FINISHED", "PUBLISHED"): return
        if s in ("ERROR", "EXPIRED"): raise SystemExit(f"컨테이너 실패 {cid} {s}")
        time.sleep(10)
    raise SystemExit(f"컨테이너 시간 초과 {cid}")

def ig_user(t):
    if os.environ.get("IG_USER_ID"): return os.environ["IG_USER_ID"]
    for edge in ("owned_instagram_accounts", "instagram_accounts"):
        try: rows = call("GET", f"{IG}/{BIZ}/{edge}", fields="id,username", access_token=t).get("data", [])
        except SystemExit: continue
        for r in rows:
            if r.get("username") == IG_NAME: return r["id"]
    raise SystemExit(f"포트폴리오에서 인스타 {IG_NAME}를 못 찾음")

def post_instagram(urls, caption):
    t = os.environ["IG_TOKEN"]; u = ig_user(t)
    kids = [call("POST", f"{IG}/{u}/media", image_url=x, is_carousel_item="true", access_token=t)["id"] for x in urls]
    for k in kids: wait(IG, k, t, "status_code")
    c = call("POST", f"{IG}/{u}/media", media_type="CAROUSEL", children=",".join(kids), caption=caption, access_token=t)["id"]
    wait(IG, c, t, "status_code")
    return call("POST", f"{IG}/{u}/media_publish", creation_id=c, access_token=t)["id"]

def post_threads(urls, th):
    t = os.environ["THREADS_TOKEN"]; u = os.environ.get("THREADS_USER_ID") or call("GET", f"{TH}/me", fields="id", access_token=t)["id"]
    kids = [call("POST", f"{TH}/{u}/threads", media_type="IMAGE", image_url=x, is_carousel_item="true", access_token=t)["id"] for x in urls]
    for k in kids: wait(TH, k, t, "status")
    c = call("POST", f"{TH}/{u}/threads", media_type="CAROUSEL", children=",".join(kids), text=th["main"], access_token=t)["id"]
    wait(TH, c, t, "status")
    prev = first = call("POST", f"{TH}/{u}/threads_publish", creation_id=c, access_token=t)["id"]
    for r in th["replies"]:
        time.sleep(20)
        c = call("POST", f"{TH}/{u}/threads", media_type="TEXT", text=r, reply_to_id=prev, access_token=t)["id"]
        wait(TH, c, t, "status")
        prev = call("POST", f"{TH}/{u}/threads_publish", creation_id=c, access_token=t)["id"]
    return first

d = ROOT/"posts"/day
if not (d/"post.json").exists():
    print(day, "올릴 것 없음"); sys.exit(0)
post = json.loads((d/"post.json").read_text())
urls = [f"{IMG_BASE}/{day}/{p.name}" for p in sorted(d.glob("[0-9][0-9].jpg"))]
log = ROOT/"posted"/f"{day}.json"
done = json.loads(log.read_text()) if log.exists() else {}
print(f"{day} {post['episode']}화 · 사진 {len(urls)}장 · 캡션 {len(post['ig_caption'])}자 · 스레드 답글 {len(post['threads']['replies'])}개")
print("모드:", "실제로 올림" if LIVE else "시험(안 올림)", "· 이미 올린 곳:", list(done) or "없음")
if not LIVE:
    for x in urls[:1]:
        try: print("사진 주소 확인:", urllib.request.urlopen(urllib.request.Request(x, method="HEAD"), timeout=20).status, x)
        except Exception as e: print("사진 주소 아직 안 열림:", x, e)
    # 토큰이 있으면 읽기만 해서 연결을 확인한다(올리지 않음)
    if os.environ.get("IG_TOKEN"):
        try:
            t = os.environ["IG_TOKEN"]; u = ig_user(t)
            print("인스타 연결:", call("GET", f"{IG}/{u}", fields="username", access_token=t).get("username"),
                  "· 오늘 올린 수", call("GET", f"{IG}/{u}/content_publishing_limit", access_token=t).get("data"))
        except SystemExit as e: print("인스타 연결 실패:", e)
    if os.environ.get("THREADS_TOKEN"):
        try: print("스레드 연결:", call("GET", f"{TH}/me", fields="username", access_token=os.environ["THREADS_TOKEN"]).get("username"))
        except SystemExit as e: print("스레드 연결 실패:", e)
    sys.exit(0)
log.parent.mkdir(exist_ok=True)
if "instagram" not in done:
    done["instagram"] = post_instagram(urls, post["ig_caption"]); log.write_text(json.dumps(done))
    print("인스타 올림", done["instagram"])
if "threads" not in done:
    done["threads"] = post_threads(urls, post["threads"]); log.write_text(json.dumps(done))
    print("스레드 올림", done["threads"])
