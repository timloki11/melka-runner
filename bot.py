import os, re, json, time, subprocess, requests

TG = os.environ["TG"]
API = f"https://api.telegram.org/bot{TG}"
PROXY = "socks5h://127.0.0.1:40000"
COOKIES = "/tmp/c.txt" if os.path.exists("/tmp/c.txt") else None
URL_RE = re.compile(r'https?://(?:www\.|m\.)?(?:youtube\.com/(?:watch\?v=|shorts/|live/|embed/)|youtu\.be/)[\w\-=&%.?/]+')


def call(method, **params):
    try:
        return requests.post(f"{API}/{method}", data=params, timeout=75).json()
    except Exception as e:
        return {"ok": False, "description": str(e)}


def send_text(chat, text):
    return call("sendMessage", chat_id=chat, text=text, disable_web_page_preview="true")


def base_cmd():
    cmd = ["yt-dlp", "--proxy", PROXY, "--no-warnings", "--no-playlist"]
    if COOKIES:
        cmd += ["--cookies", COOKIES]
    return cmd


def get_meta(url):
    try:
        r = subprocess.run(base_cmd() + ["--print", "%(title)s\t%(uploader)s", "--skip-download", url],
                           capture_output=True, text=True, timeout=120)
        parts = (r.stdout.strip().split("\t") + ["", ""])[:2]
        return parts[0].strip(), parts[1].strip()
    except Exception:
        return "", ""


def download(url):
    out = "/tmp/melka_dl.%(ext)s"
    for f in os.listdir("/tmp"):
        if f.startswith("melka_dl.") and f.endswith(".mp3"):
            os.remove(os.path.join("/tmp", f))
    r = subprocess.run(base_cmd() + ["-x", "--audio-format", "mp3", "--audio-quality", "192K", "-o", out, url],
                       capture_output=True, text=True, timeout=900)
    path = "/tmp/melka_dl.mp3"
    if not os.path.exists(path):
        raise RuntimeError((r.stderr or r.stdout or "download failed")[-250:])
    return path


def send_audio(chat, path, title, artist):
    data = {"chat_id": chat, "title": title or "Full Song"}
    cap = f"🎧 {title}" if title else "🎧 Full Song"
    if artist:
        cap += f" — {artist}"
        data["performer"] = artist
    data["caption"] = cap
    try:
        dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                              "-of", "default=nw=1:nk=1", path], capture_output=True, text=True).stdout.strip()
        if dur:
            data["duration"] = str(int(float(dur)))
    except Exception:
        pass
    with open(path, "rb") as f:
        return requests.post(f"{API}/sendAudio", data=data, files={"audio": f}, timeout=300).json()


def handle(chat, text):
    text = text or ""
    m = URL_RE.search(text)
    if not m:
        if "/start" in text or "/help" in text or text.strip() == "":
            send_text(chat, "👋 Send me a YouTube link and I'll send the MP3 back instantly (192k).")
        return
    url = m.group(0)
    send_text(chat, "⬇️ Downloading your song…")
    try:
        call("sendChatAction", chat_id=chat, action="upload_voice")
        title, artist = get_meta(url)
        path = download(url)
        r = send_audio(chat, path, title, artist)
        if not r.get("ok"):
            send_text(chat, "❌ " + str(r.get("description", "send failed")))
    except Exception as e:
        send_text(chat, ("❌ Couldn't get that song.\n" + str(e))[:300])


def main():
    deadline = time.time() + 3.8 * 3600
    offset = 0
    call("deleteWebhook", drop_pending_updates="true")
    while time.time() < deadline:
        try:
            r = requests.get(f"{API}/getUpdates", params={
                "timeout": 50, "offset": offset,
                "allowed_updates": json.dumps(["message", "callback_query"])}, timeout=70).json()
        except Exception:
            time.sleep(3)
            continue
        for u in r.get("result", []):
            offset = u["update_id"] + 1
            cb = u.get("callback_query")
            msg = (cb or {}).get("message") or u.get("message")
            if not msg:
                continue
            chat = msg["chat"]["id"]
            text = msg.get("text", "")
            if cb:
                call("answerCallbackQuery", callback_query_id=cb["id"])
                text += " " + (cb.get("data") or "")
            handle(chat, text)


if __name__ == "__main__":
    main()
