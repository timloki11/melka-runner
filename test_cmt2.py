import os, sys, re
os.environ.setdefault("TG", "0:test")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bot

urls = ["https://youtu.be/yvUEyMfnlio", "https://youtu.be/4YXftsvDzZQ", "https://youtu.be/ahrwtNnuTVc"]
for u in urls:
    d = None
    for proxy, ck in ((True, True), (True, False), (False, False)):
        if ck and not bot.COOKIES:
            continue
        d = bot._yt_json(u, proxy, ck)
        if d:
            break
    print("=" * 60)
    print("URL", u, "TITLE", (d or {}).get("title"))
    if not d:
        print("no data")
        continue
    cs = d.get("comments") or []
    rows = []
    for c in cs:
        t = (c.get("text") or "").strip()
        if len(t) < 100:
            continue
        lines = [l.strip() for l in t.splitlines() if l.strip()]
        eth = bot.eth_count(t)
        avg = (sum(len(l) for l in lines) / len(lines)) if lines else 0
        rows.append((len(lines), round(avg), eth, len(t), c.get("like_count") or 0, t))
    rows.sort(key=lambda r: -r[0])
    for lines, avg, eth, ln, likes, t in rows[:6]:
        print(f"lines={lines} avg={avg} eth={eth} len={ln} likes={likes}")
        print("   ", t[:220].replace("\n", " / "))
