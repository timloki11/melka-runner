import os, sys, re, json, subprocess
os.environ.setdefault("TG", "0:test")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bot

url = os.environ.get("URL") or "https://youtu.be/yvUEyMfnlio"
data = None
for proxy, ck in ((True, True), (True, False), (False, False)):
    if ck and not bot.COOKIES:
        continue
    data = bot._yt_json(url, proxy, ck)
    if data:
        break
print("DATA:", bool(data))
if not data:
    raise SystemExit(2)
print("TITLE:", data.get("title"))
print("UPLOADER:", data.get("uploader"))
desc = data.get("description") or ""
print("DESC len:", len(desc), "eth:", len(re.findall(r'[\u1200-\u137F]', desc)))
print("DESC head:", desc[:300].replace("\n", " / "))
cs = data.get("comments") or []
print("COMMENTS:", len(cs))
rows = []
for c in cs:
    t = (c.get("text") or "").strip()
    if not t:
        continue
    lines = len([l for l in t.splitlines() if l.strip()])
    eth = len(re.findall(r'[\u1200-\u137F]', t))
    rows.append((eth, lines, len(t), c.get("like_count") or 0, t))
rows.sort(key=lambda r: -r[0])
for eth, lines, ln, likes, t in rows[:12]:
    print(f"eth={eth} lines={lines} len={ln} likes={likes} :: {t[:100].replace(chr(10),' / ')}")
