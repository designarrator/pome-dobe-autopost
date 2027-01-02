"""올리기 장치 검사. 인터넷·시계·기다림을 전부 가짜로 바꿔 임시 사본에서 돌린다(실제 계정·저장소에 닿지 않음).
python3 test_post.py            # 이 폴더의 post.py
POST_PY=/다른/post.py python3 test_post.py   # 다른 판을 같은 검사로
"""
import contextlib, datetime as dt, io, json, os, runpy, shutil, sys, tempfile, time, unittest, urllib.parse, urllib.request
from pathlib import Path
from unittest import mock

SRC = Path(__file__).parent
POST = Path(os.environ.get("POST_PY", SRC/"post.py"))
KST = dt.timezone(dt.timedelta(hours=9))
REAL = dt.datetime

class Resp(io.BytesIO):
    status = 200

class World:
    """가짜 인스타·스레드 + 가짜 시계."""
    def __init__(s):
        s.dir = Path(tempfile.mkdtemp()); s.now = None; s.n = 0; s.box = {}; s.ig = []; s.th = []; s.replies = []; s.fail = None; s.slept = 0; s.state = lambda url: "FINISHED"
        shutil.copy(POST, s.dir/"post.py")
        s.plan({"2026-12-31": 2, **{f"2027-01-{i:02}": i + 2 for i in range(1, 9)}})
    def plan(s, sched):
        """실제 일정이 바뀌어도 검사가 안 흔들리게 가짜 일정·글을 쓴다."""
        shutil.rmtree(s.dir/"posts", ignore_errors=True)
        (s.dir/"schedule.json").write_text(json.dumps({"_설명": "가짜", **sched}))
        for day, n in sched.items():
            d = s.dir/"posts"/day; d.mkdir(parents=True)
            post = {"episode": n, "threads": {"main": f"본글 {n}화", "replies": [f"{n}화 답글 {i}" for i in range(4)] if n else []}}
            if n: post["ig_caption"] = f"캡션 {n}화"
            (d/"post.json").write_text(json.dumps(post))
            for i in (1, 2): (d/f"{i:02}.jpg").write_bytes(b"x")
    def urlopen(s, req, timeout=None):
        url = req.full_url; path = urllib.parse.urlparse(url).path; m = req.get_method()
        q = dict(urllib.parse.parse_qsl(req.data.decode() if req.data else urllib.parse.urlparse(url).query))
        if s.fail and s.fail(m, url, q): raise urllib.error.HTTPError(url, 500, "가짜 오류", {}, io.BytesIO(b"fake"))
        def ok(x): return Resp(json.dumps(x).encode())
        if m == "HEAD": return Resp(b"")
        if m == "GET":
            if path.endswith("/me/assigned_instagram_accounts"): return ok({"data": [{"id": "IGU", "username": "pome.dobe"}]})
            if path.endswith("/media"): return ok({"data": [{"id": i, "caption": c} for i, c in reversed(s.ig)]})
            if path.endswith("/threads"): return ok({"data": [{"id": i, "text": c} for i, c in reversed(s.th)]})
            if path.endswith("/me"): return ok({"id": "THU", "username": "pome.dobe"})
            st = s.state(url); return ok({"status_code": st, "status": st, "username": "pome.dobe", "data": []})
        s.n += 1; i = f"id{s.n}"
        if path.endswith("publish"):
            c = s.box[q["creation_id"]]
            if "graph.facebook" in url: s.ig.append((i, c["caption"]))
            elif "reply_to_id" in c: s.replies.append(c["text"])
            else: s.th.append((i, c["text"]))
        else: s.box[i] = q
        return ok({"id": i})
    def run(s, when, *args, on=True):
        s.now = REAL.strptime(when, "%Y-%m-%d %H:%M").replace(tzinfo=KST); w = s
        class Clock(REAL):
            @classmethod
            def now(cls, tz=None): return w.now.astimezone(tz) if tz else w.now.replace(tzinfo=None)
        def sleep(x): s.slept += x; s.now += dt.timedelta(seconds=x)
        env = {"IG_TOKEN": "가짜", "THREADS_TOKEN": "가짜", "AUTOPOST": "on" if on else "off"}
        out = io.StringIO(); code = 0
        with mock.patch.object(dt, "datetime", Clock), mock.patch.object(urllib.request, "urlopen", s.urlopen), \
             mock.patch.object(time, "sleep", sleep), mock.patch.dict(os.environ, env), \
             mock.patch.object(sys, "argv", ["post.py", *(args or ("--live",))]), contextlib.redirect_stdout(out):
            try: runpy.run_path(str(s.dir/"post.py"), run_name="__main__")
            except SystemExit as e: code = e.code or 0
        s.out = out.getvalue(); return code
    def eps(s, ch):
        """올라간 글이 몇 화인지"""
        key = {"ig": lambda p: p.get("ig_caption"), "th": lambda p: p["threads"]["main"]}[ch]
        by = {key(p): p["episode"] for p in (json.loads(f.read_text()) for f in (s.dir/"posts").glob("*/post.json"))}
        return [by[c] for _, c in getattr(s, ch)]

class T(unittest.TestCase):
    def setUp(s): s.w = World()
    def tearDown(s): shutil.rmtree(s.w.dir)
    def both(s, want): s.assertEqual((s.w.eps("ig"), s.w.eps("th")), (want, want))

    def test_새벽에_늦게_돌면_안_올리고_다음_밤에_2화부터(s):
        s.w.run("2027-01-01 04:06"); s.both([])
        s.w.run("2027-01-01 21:05"); s.both([2])
        s.w.run("2027-01-02 21:05"); s.both([2, 3])
    def test_하룻밤에_한_화만(s):
        for t in ("21:05", "21:40", "23:50"): s.w.run(f"2026-12-31 {t}")
        s.both([2])
    def test_며칠_꺼져_있어도_순서대로_하루_한_화(s):
        for d in ("03", "04", "05"): s.w.run(f"2027-01-{d} 21:10"); s.w.run(f"2027-01-{d} 22:10")
        s.both([2, 3, 4])
    def test_예정일_전에는_안_올림(s):
        s.w.run("2026-12-30 21:05"); s.both([])
    def test_일찍_오면_9시까지_기다림(s):
        s.assertEqual(s.w.run("2026-12-31 18:30", "--wait"), 0)
        s.assertEqual(s.w.now.strftime("%H:%M"), "21:00"); s.both([])
    def test_너무_일찍_오면_안_기다리고_끝냄(s):
        s.w.run("2026-12-31 12:00", "--wait"); s.assertEqual(s.w.slept, 0); s.both([])
    def test_9시_전에는_live여도_안_올림(s):
        s.w.run("2026-12-31 18:30"); s.both([])
    def test_자정_넘겨_끝나도_다음_밤을_안_거름(s):
        s.w.run("2026-12-31 23:59"); s.both([2])
        s.w.run("2027-01-01 21:05"); s.both([2, 3])
    def test_답글에서_끊기면_본글을_다시_안_올리고_이어서(s):
        n = []
        def fail(m, url, q):
            if q.get("reply_to_id"): n.append(1); return len(n) == 2
        s.w.fail = fail
        s.assertNotEqual(s.w.run("2026-12-31 21:05"), 0)
        s.w.run("2026-12-31 21:40"); s.both([2])
        want = json.loads((s.w.dir/"posts/2026-12-31/post.json").read_text())["threads"]["replies"]
        s.assertEqual(s.w.replies, want)
    def test_올린_기록을_잃어도_두_번_안_올림(s):
        s.w.run("2026-12-31 21:05"); shutil.rmtree(s.w.dir/"posted")
        s.w.run("2026-12-31 21:40"); s.both([2])
    def test_인스타가_고장나도_스레드는_올리고_실패로_끝남(s):
        s.w.fail = lambda m, url, q: "graph.facebook" in url
        s.assertNotEqual(s.w.run("2026-12-31 21:05"), 0)
        s.assertEqual((s.w.eps("ig"), s.w.eps("th")), ([], [2]))
        s.w.fail = None; s.w.run("2027-01-01 21:05")
        s.assertEqual((s.w.eps("ig"), s.w.eps("th")), ([2], [2, 3]))
    def test_처음에_ERROR로_보여도_기다려서_올림(s):
        seen = {}
        def state(url):
            k = url.split("?")[0]; seen[k] = seen.get(k, 0) + 1
            return "ERROR" if "threads" in url and seen[k] <= 4 else "FINISHED"
        s.w.state = state
        s.assertEqual(s.w.run("2027-01-01 21:05"), 0); s.both([2])
    def test_계속_ERROR면_실패로_끝남(s):
        s.w.state = lambda url: "ERROR"
        s.assertEqual(s.w.run("2027-01-01 21:05"), 1); s.both([])
    def test_소개글은_스레드에만_1화보다_먼저_같은_밤에(s):
        s.w.plan({"2026-12-31": 0, "2027-01-01": 1, "2027-01-02": 2, "_2027-01-03": 3})
        s.w.run("2027-01-01 21:05"); s.w.run("2027-01-01 22:00")
        s.assertEqual((s.w.eps("ig"), s.w.eps("th")), ([1], [0, 1]))
        s.w.run("2027-01-02 21:05"); s.assertEqual((s.w.eps("ig"), s.w.eps("th")), ([1, 2], [0, 1, 2]))
        for d in ("03", "04"): s.w.run(f"2027-01-{d} 21:05")     # _ 붙은 3화는 확인 전이라 안 올라감
        s.assertEqual((s.w.eps("ig"), s.w.eps("th")), ([1, 2], [0, 1, 2]))
    def test_인스타_소개글은_나중에_넣으면_다음_밤에_2화_앞으로(s):
        s.w.plan({"2026-12-31": 0, "2027-01-01": 1, "2027-01-02": 2, "2027-01-03": 3})
        s.w.run("2027-01-01 21:05"); s.assertEqual((s.w.eps("ig"), s.w.eps("th")), ([1], [0, 1]))
        f = s.w.dir/"posts/2026-12-31/post.json"
        f.write_text(json.dumps({**json.loads(f.read_text()), "ig_caption": "캡션 소개"}))
        for t in ("01-01 22:00", "01-01 23:50", "01-02 04:00"): s.w.run(f"2027-{t}")     # 1화가 나간 밤에는 안 나감
        s.assertEqual((s.w.eps("ig"), s.w.eps("th")), ([1], [0, 1]))
        for t in ("21:05", "21:40"): s.w.run(f"2027-01-02 {t}")
        s.assertEqual((s.w.eps("ig"), s.w.eps("th")), ([1, 0, 2], [0, 1, 2]))
        s.w.run("2027-01-03 21:05"); s.assertEqual((s.w.eps("ig"), s.w.eps("th")), ([1, 0, 2, 3], [0, 1, 2, 3]))
    def test_소개글이_실패하면_1화를_먼저_올리지_않음(s):
        s.w.plan({"2026-12-31": 0, "2027-01-01": 1})
        s.w.fail = lambda m, url, q: m == "POST" and "threads" in url
        s.assertEqual(s.w.run("2027-01-01 21:05"), 1); s.assertEqual((s.w.eps("ig"), s.w.eps("th")), ([1], []))
        s.w.fail = None; s.w.run("2027-01-01 21:40"); s.assertEqual((s.w.eps("ig"), s.w.eps("th")), ([1], [0, 1]))
    def reel(s, day="2026-12-31"):
        f = s.w.dir/"posts"/day/"post.json"
        f.write_text(json.dumps({**json.loads(f.read_text()), "reel": {"audio_id": "123", "song": "가짜 노래", "cover_ms": 2500}}))
    def test_릴스로_정한_화는_인스타만_릴스_스레드는_사진(s):
        s.reel(); s.assertEqual(s.w.run("2026-12-31 21:05"), 0); s.both([2])
        ig = [q for q in s.w.box.values() if "caption" in q]; s.assertEqual(len(ig), 1); q = ig[0]
        s.assertEqual((q["media_type"], q["thumb_offset"], q["caption"]), ("REELS", "2500", "캡션 2화"))
        s.assertTrue(q["video_url"].endswith("/posts/2026-12-31/reel.mp4"))
        s.assertEqual(json.loads(q["audio_configuration"]), {"audio_id": "123", "audio_volume": 100, "video_volume": 0})
        s.assertEqual([x["media_type"] for x in s.w.box.values() if "text" in x and "reply_to_id" not in x], ["CAROUSEL"])
        s.w.run("2026-12-31 21:40"); s.both([2])                                  # 같은 밤에 두 번 안 올림
        s.w.run("2027-01-01 21:05"); s.both([2, 3])                               # 다음 화는 사진 그대로
        s.assertEqual([x["media_type"] for x in s.w.box.values() if "caption" in x], ["REELS", "CAROUSEL"])
    def test_릴스_기록을_잃어도_두_번_안_올림(s):
        s.reel(); s.w.run("2026-12-31 21:05"); shutil.rmtree(s.w.dir/"posted"); s.w.run("2026-12-31 21:40"); s.both([2])
    def test_노래가_안_붙으면_사진으로_안_바꾸고_실패_다음_실행이_다시(s):
        s.reel(); s.w.fail = lambda m, url, q: "audio_configuration" in q
        s.assertEqual(s.w.run("2026-12-31 21:05"), 1); s.assertEqual((s.w.eps("ig"), s.w.eps("th")), ([], [2]))
        s.w.fail = None; s.assertEqual(s.w.run("2026-12-31 21:25"), 0); s.both([2])
    def test_릴스_시험_모드는_읽기만(s):
        s.reel(); s.w.run("2026-12-31 21:05", "--check"); s.assertEqual(s.w.n, 0); s.assertIn("릴스로 올림 · 노래 가짜 노래", s.w.out)
    def test_스위치가_꺼져_있으면_안_올림(s):
        s.w.run("2026-12-31 21:05", on=False); s.both([]); s.assertEqual(s.w.n, 0)
    def test_시험_모드는_읽기만(s):
        s.w.run("2026-12-31 21:05", "--check"); s.both([]); s.assertEqual(s.w.n, 0)

if __name__ == "__main__": unittest.main(verbosity=1)
