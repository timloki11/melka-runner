import os, sys, time, traceback
os.environ.setdefault("TG", "0:test")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bot

print("CLIENTS:", bot.CLIENTS)
try:
    t0 = time.time()
    p = bot.download("ytsearch1:teddy afro tewodros")
    print("DL OK", p, os.path.getsize(p), round(time.time() - t0, 1))
except Exception as e:
    print("DL FAIL", repr(e)[:300])

for raw, url in (("Samuel Tesfamichael Yekebere", "https://youtu.be/yvUEyMfnlio"),):
    t0 = time.time()
    h = bot.resolve_lyrics(raw, "", url)
    dt = round(time.time() - t0, 1)
    if h:
        text = h.get("lyrics") or ""
        print(f"LYR [{dt}s] src={h.get('src')} len={len(text)} eth={bot.eth_count(text)}")
        print("HEAD:", h.get("title"), "|", h.get("artist"))
        print(text[:300].replace("\n", " / "))
    else:
        print(f"LYR [{dt}s] NONE")
