import os, sys, time, traceback
os.environ.setdefault("TG", "0:test")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bot

cases = [
    ("Samuel Tesfamichael Yekebere", "https://youtu.be/yvUEyMfnlio"),
]
for raw, url in cases:
    t0 = time.time()
    try:
        h = bot.resolve_lyrics(raw, "", url)
    except Exception:
        traceback.print_exc()
        continue
    dt = round(time.time() - t0, 1)
    if h:
        print(f"[{dt}s] {raw!r} -> {h.get('src')} len={len(h.get('lyrics') or '')} eth={bot.eth_count(h.get('lyrics'))}")
        print("HEAD:", h.get("title"), "|", h.get("artist"))
        print(h["lyrics"][:250].replace("\n", " / "))
    else:
        print(f"[{dt}s] {raw!r} -> NONE (no reliable lyrics)")
