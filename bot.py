import os, re, json, time, subprocess, requests, hashlib

TG = os.environ["TG"]
API = f"https://api.telegram.org/bot{TG}"
PROXY = "socks5h://127.0.0.1:40000"
COOKIES = "/tmp/c.txt" if os.path.exists("/tmp/c.txt") else None
RUN_SECONDS = float(os.environ.get("RUN_SECONDS", "13680"))
URL_RE = re.compile(r'https?://(?:www\.|m\.)?(?:youtube\.com/(?:watch\?v=|shorts/|live/|embed/)|youtu\.be/)[\w\-=&%.?/]+')
LRC_RE = re.compile(r'\[\d{1,2}:\d{2}(?:\.\d{1,3})?\]')
PER_PAGE = 16

RESULTS = {}


def log(*a):
    print(*a, flush=True)


def call(method, **params):
    try:
        return requests.post(f"{API}/{method}", data=params, timeout=75).json()
    except Exception as e:
        log("call", method, "EXC", repr(e))
        return {"ok": False, "description": str(e)}


def send_text(chat, text, markup=None):
    params = {"chat_id": chat, "text": text[:4096], "disable_web_page_preview": "true"}
    if markup:
        params["reply_markup"] = json.dumps(markup)
    return call("sendMessage", **params)


def edit_text(chat, mid, text, markup=None):
    params = {"chat_id": chat, "message_id": mid, "text": text[:4096], "disable_web_page_preview": "true"}
    if markup:
        params["reply_markup"] = json.dumps(markup)
    return call("editMessageText", **params)


def base_cmd():
    cmd = ["yt-dlp", "--proxy", PROXY, "--no-warnings", "--no-playlist"]
    if COOKIES:
        cmd += ["--cookies", COOKIES]
    return cmd


def fmt_dur(s):
    try:
        s = int(float(s))
        return f"{s // 60}:{s % 60:02d}"
    except Exception:
        return ""


def norm(t):
    return re.sub(r'[^a-z0-9]', '', (t or '').lower())


def clean_title(t):
    t = re.sub(r'[\(\[][^\)\]]*[\)\]]', '', t or '')
    t = re.sub(r'\b(official|video|audio|lyrics|lyric|hd|4k|hq|m\/v|music)\b', '', t, flags=re.I)
    return re.sub(r'\s+', ' ', t).strip(' -|')


def get_meta(url):
    try:
        r = subprocess.run(base_cmd() + ["--print", "%(title)s\t%(uploader)s", "--skip-download", url],
                           capture_output=True, text=True, timeout=120)
        parts = (r.stdout.strip().split("\t") + ["", ""])[:2]
        return parts[0].strip(), parts[1].strip()
    except Exception as e:
        log("meta EXC", repr(e))
        return "", ""


def download(target):
    out = "/tmp/melka_dl.%(ext)s"
    for f in os.listdir("/tmp"):
        if f.startswith("melka_dl."):
            os.remove(os.path.join("/tmp", f))
    r = subprocess.run(base_cmd() + ["-x", "--audio-format", "mp3", "--audio-quality", "192K", "-o", out, target],
                       capture_output=True, text=True, timeout=600)
    path = "/tmp/melka_dl.mp3"
    if not os.path.exists(path):
        raise RuntimeError((r.stderr or r.stdout or "download failed")[-300:])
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
        r = requests.post(f"{API}/sendAudio", data=data, files={"audio": f}, timeout=300).json()
    log("send_audio", chat, r.get("ok"), r.get("description", ""))
    return r


def search_lyrics(query):
    try:
        r = requests.get("https://lrclib.net/api/search", params={"q": query}, timeout=30,
                         headers={"User-Agent": "melka-lyrics-bot/1.0 (github.com/timloki11)"})
        items = r.json()
    except Exception as e:
        log("lrclib EXC", repr(e))
        return []
    if not isinstance(items, list):
        return []
    out, seen = [], set()
    for it in items:
        if it.get("instrumental"):
            continue
        plain = (it.get("plainLyrics") or "").strip()
        synced = it.get("syncedLyrics") or ""
        lyrics = plain or LRC_RE.sub("", synced).strip()
        title = (it.get("trackName") or "").strip()
        artist = (it.get("artistName") or "").replace(" - Topic", "").strip()
        if not title:
            continue
        k = norm(title)
        if k in seen:
            continue
        seen.add(k)
        out.append({"title": title, "artist": artist, "lyrics": lyrics, "dur": it.get("duration") or 0, "yturl": ""})
    return out


def yt_search(query, n=25):
    try:
        r = subprocess.run(base_cmd() + ["--flat-playlist", "--print", "%(title)s\t%(id)s", f"ytsearch{n}:{query}"],
                           capture_output=True, text=True, timeout=150)
        out = []
        for line in r.stdout.strip().splitlines():
            if "\t" in line:
                t, i = line.split("\t", 1)
                if i.strip():
                    out.append((t.strip(), i.strip()))
        return out
    except Exception as e:
        log("yt_search EXC", repr(e))
        return []


def search_all(query):
    items = search_lyrics(query)
    seen = {norm(it["title"]) for it in items}
    bad = ('album', 'playlist', 'compilation', 'full', ' mix', 'mixtape', 'interview')
    for raw, vid in yt_search(query, 25):
        if any(b in raw.lower() for b in bad):
            continue
        ct = clean_title(raw)
        k = norm(ct)
        if not k or k in seen or len(ct) < 2:
            continue
        seen.add(k)
        items.append({"title": ct, "artist": "", "lyrics": "", "dur": 0, "yturl": f"https://youtu.be/{vid}"})
    return items


def do_download(chat, title, artist, target=None):
    send_text(chat, "⬇️ Downloading your song…")
    call("sendChatAction", chat_id=chat, action="upload_voice")
    try:
        target = target or f"ytsearch1:{(artist + ' ' + title).strip()}"
        path = download(target)
        log("downloaded", path, os.path.getsize(path))
        r = send_audio(chat, path, title, artist)
        if not r.get("ok"):
            send_text(chat, "❌ " + str(r.get("description", "send failed")))
    except Exception as e:
        log("download EXC", repr(e))
        send_text(chat, ("❌ Couldn't get that song.\n" + str(e))[:300])


def picker_markup(key, page):
    items = RESULTS.get(key, [])
    pages = max(1, (len(items) + PER_PAGE - 1) // PER_PAGE)
    page = max(0, min(page, pages - 1))
    start = page * PER_PAGE
    chunk = items[start:start + PER_PAGE]
    rows, row = [], []
    for j, it in enumerate(chunk):
        idx = start + j
        lbl = it["title"] + (f" ({fmt_dur(it['dur'])})" if it.get("dur") and fmt_dur(it.get("dur")) else "")
        row.append({"text": lbl[:34], "callback_data": f"s:{key}:{idx}"})
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    nav = []
    if page > 0:
        nav.append({"text": "◀ Prev", "callback_data": f"p:{key}:{page - 1}"})
    nav.append({"text": f"{page + 1}/{pages}", "callback_data": "n"})
    if page < pages - 1:
        nav.append({"text": "Next ▶", "callback_data": f"p:{key}:{page + 1}"})
    rows.append(nav)
    return {"inline_keyboard": rows}, page, pages


def show_picker(chat, key, page, mid=None):
    items = RESULTS.get(key, [])
    if not items:
        send_text(chat, "That search expired. Send the name again.")
        return
    markup, page, pages = picker_markup(key, page)
    text = f"🎵 {len(items)} songs — page {page + 1}/{pages}. Tap one:"
    r = edit_text(chat, mid, text, markup) if mid else send_text(chat, text, markup)
    if mid and not r.get("ok"):
        send_text(chat, text, markup)


def show_lyrics(chat, key, idx, mid=None):
    items = RESULTS.get(key, [])
    if idx >= len(items):
        send_text(chat, "That result expired. Send the name again.")
        return
    it = items[idx]
    header = f"🎵 {it['title']}" + (f" — {it['artist']}" if it["artist"] else "")
    body = it["lyrics"].strip() or "Lyrics not available for this one, but you can still download it."
    maxlen = 4096 - len(header) - 60
    if len(body) > maxlen:
        body = body[:maxlen] + "\n…"
    back_page = idx // PER_PAGE
    markup = {"inline_keyboard": [
        [{"text": "⬇️ Download Song", "callback_data": f"d:{key}:{idx}"}],
        [{"text": "◀ Back to list", "callback_data": f"p:{key}:{back_page}"}],
    ]}
    text = f"{header}\n\n{body}"
    r = edit_text(chat, mid, text, markup) if mid else send_text(chat, text, markup)
    if mid and not r.get("ok"):
        send_text(chat, text, markup)


def handle_text(chat, text):
    text = (text or "").strip()
    m = URL_RE.search(text)
    if m:
        title, artist = get_meta(m.group(0))
        do_download(chat, title, artist, target=m.group(0))
        return
    if text.startswith("/start") or text.startswith("/help"):
        send_text(chat, "🎵 Send a song or artist name for lyrics + download, "
                        "or send a YouTube link for the MP3 directly.")
        return
    if not text:
        return
    msg = send_text(chat, "🔎 Searching…")
    mid = (msg.get("result") or {}).get("message_id")
    items = search_all(text)
    if items:
        key = hashlib.md5(text.lower().encode()).hexdigest()[:10]
        RESULTS[key] = items
        if len(items) == 1:
            show_lyrics(chat, key, 0, mid=mid)
        else:
            show_picker(chat, key, 0, mid=mid)
    else:
        if mid:
            edit_text(chat, mid, f"No results for “{text}”. Downloading directly…")
        else:
            send_text(chat, f"No results for “{text}”. Downloading directly…")
        do_download(chat, text, "", target=f"ytsearch1:{text}")


def handle_callback(chat, data, mid=None):
    parts = data.split(":")
    kind = parts[0]
    if kind == "n":
        return
    if len(parts) < 3:
        return
    key = parts[1]
    idx = int(parts[2])
    if kind == "p" or kind == "b":
        show_picker(chat, key, idx, mid=mid)
    elif kind == "s":
        show_lyrics(chat, key, idx, mid=mid)
    elif kind == "d":
        items = RESULTS.get(key, [])
        if idx >= len(items):
            send_text(chat, "That song expired. Send the name again.")
            return
        it = items[idx]
        target = it.get("yturl") or f"ytsearch1:{(it['artist'] + ' ' + it['title']).strip()}"
        do_download(chat, it["title"], it["artist"], target=target)


def main():
    deadline = time.time() + RUN_SECONDS
    offset = 0
    log("start", time.strftime("%H:%M:%S"), "run_seconds", RUN_SECONDS)
    log("delhook", call("deleteWebhook", drop_pending_updates="false").get("ok"))
    log("polling")
    while time.time() < deadline:
        try:
            r = requests.get(f"{API}/getUpdates", params={
                "timeout": 50, "offset": offset,
                "allowed_updates": json.dumps(["message", "callback_query"])}, timeout=70).json()
        except Exception as e:
            log("poll EXC", repr(e))
            time.sleep(3)
            continue
        for u in r.get("result", []):
            offset = u["update_id"] + 1
            cb = u.get("callback_query")
            msg = (cb or {}).get("message") or u.get("message")
            if not msg:
                continue
            chat = msg["chat"]["id"]
            try:
                if cb:
                    call("answerCallbackQuery", callback_query_id=cb["id"])
                    handle_callback(chat, cb.get("data") or "", mid=msg.get("message_id"))
                else:
                    handle_text(chat, msg.get("text", ""))
            except Exception as e:
                log("handle EXC", repr(e))
    log("done")


if __name__ == "__main__":
    main()
