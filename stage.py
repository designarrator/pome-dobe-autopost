"""금고의 완성 슬라이드·캡션·스레드 글을 posts/<날짜>/ 로 모은다. 여러 번 돌려도 같다."""
import json, re, shutil, sys
from pathlib import Path
B = Path.home()/"Code/personal-vault/outputs/커플 묵상/인스타툰"
OUT = Path(__file__).parent/"posts"
sched = {k: v for k, v in json.loads((Path(__file__).parent/"schedule.json").read_text()).items() if not k.startswith("_")}
TH = (B/"시즌1/스레드 글.md").read_text()

def caption(n):
    if n == 0: return (B/"스레드 소개/인스타 캡션.md").read_text().strip()   # 파일 전체가 캡션
    t = (B/f"{n}화/캡션.md").read_text()
    m = re.search(r"^## 안[^\n]*\n(.*?)(?=^## |\Z)", t, re.S | re.M)
    body = m.group(1)
    body = re.split(r"^사실 확인", body, flags=re.M)[0]
    return body.strip()

# 완성본이 «n화/완성» 01~이 아닌 것만 적는다. 0은 소개글.
PICS = {0: [B/"스레드 소개"/x for x in ("표지 시안/표지_C.jpg", "소개_02.jpg", "소개_03.jpg")],
        1: sorted((B/"1화/강아지판/완성8판").glob("[0-9][0-9].jpg"))}

def threads(n):
    if n == 0:   # 0번 칸에는 비평 메모도 있어서 «본글»만 뗀다
        return {"main": re.search(r"^## 0\..*?^### 본글[^\n]*\n(.*?)(?=^##)", TH, re.S | re.M).group(1).strip(), "replies": []}
    m = re.search(rf"^## {n}화\n(.*?)(?=^## |\Z)", TH, re.S | re.M)
    parts = re.split(r"^### [^\n]*\n", m.group(1), flags=re.M)[1:]
    parts = [p.strip() for p in parts if p.strip()]
    return {"main": parts[0], "replies": parts[1:]}

if OUT.exists(): shutil.rmtree(OUT)
for day, n in sched.items():
    d = OUT/day; d.mkdir(parents=True)
    imgs = PICS.get(n) or sorted((B/f"{n}화/완성").glob("[0-9][0-9].jpg"))
    assert 2 <= len(imgs) <= 20, (n, len(imgs))   # 인스타·스레드 API 둘 다 한 글에 20장까지(2027-01-01 메타 문서)
    for i, p in enumerate(imgs, 1): shutil.copy(p, d/f"{i:02}.jpg")
    cap = caption(n); th = threads(n)
    assert len(cap) <= 2200 and cap.count("#") <= 30, n
    assert all(len(x) <= 500 for x in [th["main"], *th["replies"]]), n
    post = {"episode": n, "ig_caption": cap, "threads": th}
    # «n화/릴스/올리기.json»이 있으면 인스타는 릴스로, 없으면 사진 묶음으로 올린다. 스레드는 늘 사진.
    # {"video": "ep2_reel.mp4", "audio_id": "…", "song": "노래 제목", "cover_ms": 표지로 쓸 순간}
    reel = B/f"{n}화/릴스/올리기.json"
    if reel.exists():
        post["reel"] = r = json.loads(reel.read_text()); assert r["audio_id"].isdigit() and r["cover_ms"] >= 0, n
        shutil.copy(reel.parent/r.pop("video"), d/"reel.mp4")
    (d/"post.json").write_text(json.dumps(post, ensure_ascii=False, indent=1))
    print(day, f"{n}화", "릴스+" if reel.exists() else "", len(imgs), "장", len(cap), "자", "답글", len(th["replies"]))
