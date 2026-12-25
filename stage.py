"""금고의 완성 슬라이드·캡션·스레드 글을 posts/<날짜>/ 로 모은다. 여러 번 돌려도 같다."""
import json, re, shutil, sys
from pathlib import Path
B = Path.home()/"Code/personal-vault/outputs/커플 묵상/인스타툰"
OUT = Path(__file__).parent/"posts"
sched = {k: v for k, v in json.loads((Path(__file__).parent/"schedule.json").read_text()).items() if not k.startswith("_")}
TH = (B/"시즌1/스레드 글.md").read_text()

def caption(n):
    t = (B/f"{n}화/캡션.md").read_text()
    m = re.search(r"^## 안[^\n]*\n(.*?)(?=^## |\Z)", t, re.S | re.M)
    body = m.group(1)
    body = re.split(r"^사실 확인", body, flags=re.M)[0]
    return body.strip()

def threads(n):
    m = re.search(rf"^## {n}화\n(.*?)(?=^## |\Z)", TH, re.S | re.M)
    parts = re.split(r"^### [^\n]*\n", m.group(1), flags=re.M)[1:]
    parts = [p.strip() for p in parts if p.strip()]
    return {"main": parts[0], "replies": parts[1:]}

if OUT.exists(): shutil.rmtree(OUT)
for day, n in sched.items():
    d = OUT/day; d.mkdir(parents=True)
    src = B/f"{n}화/완성"
    imgs = sorted(src.glob("[0-9][0-9].jpg"))
    assert 2 <= len(imgs) <= 10, (n, len(imgs))
    for p in imgs: shutil.copy(p, d/p.name)
    cap = caption(n); th = threads(n)
    assert len(cap) <= 2200 and cap.count("#") <= 30, n
    assert all(len(x) <= 500 for x in [th["main"], *th["replies"]]), n
    (d/"post.json").write_text(json.dumps({"episode": n, "ig_caption": cap, "threads": th}, ensure_ascii=False, indent=1))
    print(day, f"{n}화", len(imgs), "장", len(cap), "자", "답글", len(th["replies"]))
