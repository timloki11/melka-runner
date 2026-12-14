import os, sys, traceback
os.environ.setdefault("TG", "0:test")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bot

q = os.environ.get("Q", "samuel tesfa michael yekebe")
try:
    res = bot.yt_search(q, 5)
    print("YT:", res)
    if not res:
        raise SystemExit(2)
    title, vid = res[0]
    url = "https://youtu.be/" + vid
    print("PICK:", title, url)

    h1 = bot.resolve_lyrics(title, "", url, force_yt=True)
    print("FORCE-YT:", (h1 or {}).get("src"), "len", len((h1 or {}).get("lyrics") or ""))
    if h1:
        print("---", h1["title"], "|", h1["artist"])
        print(h1["lyrics"][:400])

    bot.LYR_CACHE.clear()
    h2 = bot.resolve_lyrics(title, "", url)
    print("AUTO:", (h2 or {}).get("src"), "len", len((h2 or {}).get("lyrics") or ""))
    if h2:
        print("---", h2["title"], "|", h2["artist"])
        print(h2["lyrics"][:400])
except Exception:
    traceback.print_exc()
    raise SystemExit(1)
