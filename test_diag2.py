import os, subprocess, time

URL = "https://youtu.be/yvUEyMfnlio"
P = "socks5h://127.0.0.1:40000"
C = "/tmp/c.txt" if os.path.exists("/tmp/c.txt") else None

def probe(clients, cookie, proxy, label):
    cmd = ["yt-dlp", "--simulate", "--no-warnings", "--print", "%(id)s|%(title).40s"]
    if proxy:
        cmd += ["--proxy", P]
    if cookie and C:
        cmd += ["--cookies", C]
    if clients:
        cmd += ["--extractor-args", "youtube:player_client=" + clients]
    cmd.append(URL)
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=70)
    except Exception as e:
        print(f"{label}: TIMEOUT/EXC {e}")
        return False
    out = r.stdout.strip().replace("\n", " ")
    err = (r.stderr or "").strip().splitlines()
    e = err[-1][:90] if err else ""
    print(f"{label}: rc={r.returncode} out={out[:60]!r} err={e!r}")
    return r.returncode == 0 and bool(out)

print("version:", subprocess.run(["yt-dlp", "--version"], capture_output=True, text=True).stdout.strip())
MATRIX = [
    ("", False, True), ("", True, True),
    ("android_vr", False, True), ("android_vr", True, True),
    ("web_embedded", False, True), ("web_embedded", True, True),
    ("tv_embedded", False, True), ("tv_simply", False, True),
    ("mweb", False, True), ("android", False, True),
    ("ios", False, True), ("web_safari", False, True),
    ("", False, False), ("android_vr", False, False),
]
ok = []
for cl, ck, px in MATRIX:
    if probe(cl or "default", ck, px, f"client={cl or 'default'} ck={ck} proxy={px}"):
        ok.append((cl or "default", ck, px))
    time.sleep(1)
print("WORKING:", ok)
