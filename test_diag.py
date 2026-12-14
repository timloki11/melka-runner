import os, subprocess, bot, time

url = "https://youtu.be/yvUEyMfnlio"
P = bot.PROXY
C = bot.COOKIES

def run(label, args, timeout=120):
    cmd = ["yt-dlp"] + args
    if C:
        cmd += ["--cookies", C]
    cmd.append(url)
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    err = (r.stderr or "").strip().splitlines()
    print(label, "rc", r.returncode, "outlen", len(r.stdout), "err", (err[-1] if err else "")[:120])

print("cookies:", C)
run("A meta-nocomments", ["-J", "--skip-download", "--no-warnings", "--proxy", P])
time.sleep(5)
run("B meta-comments", ["-J", "--skip-download", "--no-warnings", "--write-comments",
                        "--extractor-args", "youtube:max_comments=10,all,0", "--proxy", P])
time.sleep(5)
run("C meta-nocomments-tv", ["-J", "--skip-download", "--no-warnings", "--proxy", P,
                             "--extractor-args", "youtube:player_client=tv"])
time.sleep(5)
try:
    p = bot.download("ytsearch1:teddy afro tewodros")
    print("D download ok", p, os.path.getsize(p))
except Exception as e:
    print("D download FAIL", repr(e)[:200])
