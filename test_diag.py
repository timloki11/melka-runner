import os, sys, time, subprocess, traceback
os.environ.setdefault("TG", "0:test")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bot

q = os.environ.get("Q") or "sarah reves"
print("=== SEARCH yt:", q)
res = bot.yt_search(q, 5)
for t, v in res:
    print("YT:", repr(t), v)
print("=== search_all cache items:")
items = bot.search_all(q)
for i, it in enumerate(items[:8]):
    print(i, it.get("src"), repr(it.get("title")), "|", repr(it.get("artist")), "| yturl=", it.get("yturl"), "| lyrlen=", len(it.get("lyrics") or ""))

print("=== raw yt-dlp format probe on top video, each working client:")
for t, v in res[:2]:
    url = "https://youtu.be/" + v
    for cl in bot.CLIENTS:
        cmd = ["yt-dlp", "--no-warnings", "-F", "--proxy", bot.PROXY, "--cookies", bot.COOKIES or "/tmp/c.txt",
               "--extractor-args", f"youtube:player_client={cl}"]
        if not os.path.exists(bot.COOKIES or "/tmp/c.txt"):
            cmd = [c for c in cmd if c not in ("--cookies", bot.COOKIES or "/tmp/c.txt")]
        cmd.append(url)
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
        except Exception as e:
            print(cl, "EXC", repr(e)[:150]); continue
        lines = (r.stdout or "").strip().splitlines()
        fmts = [l for l in lines[-6:]]
        err = (r.stderr or "").strip().splitlines()
        print(f"[{v}] {cl}: rc={r.returncode} out_tail={fmts[-2:] if fmts else ''} err={(err[-1] if err else '')[:160]}")
        time.sleep(1)

print("=== download attempt (ytsearch1):")
try:
    p = bot.download("ytsearch1:" + q)
    print("DL OK", p, os.path.getsize(p))
except Exception as e:
    print("DL FAIL", repr(e)[:400])
print("=== download attempt direct top url:")
if res:
    try:
        p = bot.download("https://youtu.be/" + res[0][1])
        print("DL2 OK", p, os.path.getsize(p))
    except Exception as e:
        print("DL2 FAIL", repr(e)[:400])
