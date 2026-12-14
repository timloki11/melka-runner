import os, sys, subprocess, traceback
os.environ.setdefault("TG", "0:test")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bot

q = os.environ.get("Q") or "samuel tesfa michael yekebe"
try:
    res = bot.yt_search(q, 5)
    print("YT:", res)
    if not res:
        print("--- raw search diagnostics ---")
        for cl in ("default", "web_safari", "tv", "ios"):
            r = subprocess.run(["yt-dlp", "--flat-playlist", "--no-warnings",
                                "--proxy", bot.PROXY, "--cookies", bot.COOKIES or "/tmp/c.txt",
                                "--extractor-args", f"youtube:player_client={cl}",
                                "--print", "%(title)s\t%(id)s", f"ytsearch3:{q}"],
                               capture_output=True, text=True)
            print(cl, "rc", r.returncode, "out", r.stdout.strip()[:120].replace("\n", " | "))
            print(cl, "err", (r.stderr or "").strip().splitlines()[-1][:200] if r.stderr.strip() else "")
        raise SystemExit(2)
    title, vid = res[0]
    url = "https://youtu.be/" + vid
    print("PICK:", title, url)

    h1 = bot.resolve_lyrics(title, "", url, force_yt=True)
    print("FORCE-YT:", (h1 or {}).get("src"), "len", len((h1 or {}).get("lyrics") or ""))
    if h1:
        print("HEAD:", h1["title"], "|", h1["artist"])
        print(h1["lyrics"][:300].replace("\n", " / "))

    bot.LYR_CACHE.clear()
    h2 = bot.resolve_lyrics(title, "", url)
    print("AUTO:", (h2 or {}).get("src"), "len", len((h2 or {}).get("lyrics") or ""))
    if h2:
        print("HEAD:", h2["title"], "|", h2["artist"])
        print(h2["lyrics"][:300].replace("\n", " / "))
except SystemExit:
    raise
except Exception:
    traceback.print_exc()
    raise SystemExit(1)
