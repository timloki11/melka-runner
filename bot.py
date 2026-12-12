import os, re, json, time, subprocess, requests, hashlib, base64

TG = os.environ["TG"]
API = f"https://api.telegram.org/bot{TG}"
PROXY = "socks5h://127.0.0.1:40000"
COOKIES = "/tmp/c.txt" if os.path.exists("/tmp/c.txt") else None
RUN_SECONDS = float(os.environ.get("RUN_SECONDS", "13680"))
REPO = os.environ.get("GITHUB_REPOSITORY", "timloki11/melka-runner")
GH_TOKEN = os.environ.get("GH_TOKEN", "")
CHANNEL = "@Melka_Store"
CHANNEL_URL = "https://t.me/Melka_Store"
URL_RE = re.compile(r'https?://(?:www\.|m\.)?(?:youtube\.com/(?:watch\?v=|shorts/|live/|embed/)|youtu\.be/)[\w\-=&%.?/]+')
LRC_RE = re.compile(r'\[\d{1,2}:\d{2}(?:\.\d{1,3})?\]')
PER_PAGE = 12
SUPPORT = "💬 Support: @tim_melka"
LANGS = {}
RESULTS = {}
PENDING_TEXT = {}
CACHE = {}

TXT = {
    "en": {
        "choose": "🌐 Choose your language / ቋንቋ ይምረጡ / Afaan filadhaa",
        "welcome": "🎵 Send a song or artist name for lyrics + download, or send a YouTube link for the MP3.",
        "howto": ("🤖 How to use:\n"
                  "• Send a song or artist name → lyrics + ⬇️ Download button\n"
                  "• Send a YouTube link → MP3 directly\n"
                  "• /language → change language"),
        "searching": "🔎 Searching…",
        "found": "🎵 {n} songs — page {p}/{q}. Tap one:",
        "downloading": "⬇️ Downloading your song…",
        "no_results": "No results for “{q}”. Downloading directly…",
        "no_lyrics": "Lyrics not available for this one, but you can still download it.",
        "expired": "That result expired. Send the name again.",
        "download_btn": "⬇️ Download Song",
        "back_btn": "◀ Back to list",
        "prev": "◀ Prev",
        "next": "Next ▶",
        "failed": "❌ Couldn't get that song.",
        "lang_set": "✅ Language set to English.",
        "changed": "🌐 Pick a new language:",
        "join": "📢 Join our channel to use the bot, then tap ✅ Check.\nቻናላችንን ይቀላቀሉ ከዚያ ✅ Check ይጫኑ።\nChaanaala keenya seeniitii ✅ Check tuqi.",
        "join_btn": "📢 Join Channel",
        "check_btn": "✅ Check",
        "not_joined": "❌ You haven't joined yet. Join the channel and tap ✅ Check.",
        "verified": "✅ Verified! Welcome.",
    },
    "am": {
        "choose": "🌐 ቋንቋ ይምረጡ / Choose language / Afaan filadhaa",
        "welcome": "🎵 የዘፈን ስም ወይም የዘፈን ባለቤት ስም ይላኩ — ግጥምና ማውረድ። ወይም የYouTube ሊንክ ይላኩ — MP3።",
        "howto": ("🤖 እንዴት እንደሚጠቀሙ፦\n"
                  "• የዘፈን ወይም የዘፈን ባለቤት ስም ይላኩ → ግጥም + ⬇️ ማውረድ\n"
                  "• የYouTube ሊንክ ይላኩ → በቀጥታ MP3\n"
                  "• /language → ቋንቋ ይቀይሩ"),
        "searching": "🔎 በመፈለግ ላይ…",
        "found": "🎵 {n} ዘፈኖች — ገጽ {p}/{q}። አንዱን ይምረጡ፦",
        "downloading": "⬇️ ዘፈንዎን በማውረድ ላይ…",
        "no_results": "“{q}” ምንም አልተገኘም። በቀጥታ በማውረድ ላይ…",
        "no_lyrics": "ለዚህ ግጥም አልተገኘም፣ ግን ማውረድ ይችላሉ።",
        "expired": "ያ ውጤት አልፏል። ስሙን እንደገና ይላኩ።",
        "download_btn": "⬇️ ዘፈን አውርድ",
        "back_btn": "◀ ወደ ዝርዝር",
        "prev": "◀ ቀዳሚ",
        "next": "ቀጣይ ▶",
        "failed": "❌ ያንን ዘፈን ማግኘት አልተቻለም።",
        "lang_set": "✅ ቋንቋ ወደ አማርኛ ተቀይሯል።",
        "changed": "🌐 አዲስ ቋንቋ ይምረጡ፦",
        "join": "📢 ቦቱን ለመጠቀም ቻናላችንን ይቀላቀሉ፣ ከዚያ ✅ Check ይጫኑ።\nJoin our channel then tap ✅ Check.",
        "join_btn": "📢 ቻናል ይቀላቀሉ",
        "check_btn": "✅ አረጋግጥ",
        "not_joined": "❌ ገና አልተቀላቀሉም። ይቀላቀሉ እና ✅ አረጋግጥ ይጫኑ።",
        "verified": "✅ ተረጋግጧል! እንኳን ደህና መጡ።",
    },
    "om": {
        "choose": "🌐 Afaan filadhaa / Choose language / ቋንቋ ይምረጡ",
        "welcome": "🎵 Maqaa faarfannaa yookaan maqaa weellisaa ergaa — barruulee fi buufannaa. Yookaan liinkii YouTube ergaa — MP3.",
        "howto": ("🤖 Akkamitti fayyadamuu:\n"
                  "• Maqaa faarfannaa yookaan weellisaa ergaa → barruu + ⬇️ buufannaa\n"
                  "• Liinkii YouTube ergaa → MP3 kallattiin\n"
                  "• /language → afaan jijjiiri"),
        "searching": "🔎 Barbaadaa jira…",
        "found": "🎵 Faarfannawwan {n} — fuula {p}/{q}. Tokko filadhaa:",
        "downloading": "⬇️ Faarfannaa keessan buufachaa jira…",
        "no_results": "“{q}” hin argamne. Kallattiin buufachaa jira…",
        "no_lyrics": "Barruun isa kanaaf hin argamne, garuu buufachuu dandeessu.",
        "expired": "Bu'aanni sun darbeera. Maqaa irra deebi'ii ergaa.",
        "download_btn": "⬇️ Faarfannaa buufadhu",
        "back_btn": "◀ Gara tarreeffamaa",
        "prev": "◀ Dura",
        "next": "Itti aanu ▶",
        "failed": "❌ Faarfannaa sana argachuu hin dandeenye.",
        "lang_set": "✅ Afaan Afaan Oromootti jijjiirameera.",
        "changed": "🌐 Afaan haaraa filadhaa:",
        "join": "📢 Bot kana fayyadamuuf chaanaala keenya seenaa, sana booda ✅ Check tuqi.\nJoin our channel then tap ✅ Check.",
        "join_btn": "📢 Chaanaala seeni",
        "check_btn": "✅ Mirkaneessi",
        "not_joined": "❌ Amma hin seenne. Seeniitii ✅ Mirkaneessi tuqi.",
        "verified": "✅ Mirkaneefame! Baga nagaan dhuftan.",
    },
}


def log(*a):
    print(*a, flush=True)


def tr(chat, key, **kw):
    lang = get_lang(chat) or "en"
    s = TXT.get(lang, TXT["en"]).get(key) or TXT["en"][key]
    return s.format(**kw) if kw else s


def load_langs():
    try:
        with open("langs.json", "r", encoding="utf-8") as f:
            LANGS.update(json.load(f))
    except Exception:
        pass


def save_langs():
    try:
        with open("langs.json", "w", encoding="utf-8") as f:
            json.dump(LANGS, f, ensure_ascii=False)
    except Exception:
        pass
    if not GH_TOKEN:
        return
    api = f"https://api.github.com/repos/{REPO}/contents/langs.json"
    hdr = {"Authorization": f"Bearer {GH_TOKEN}", "Accept": "application/vnd.github+json"}
    try:
        cur = requests.get(api, headers=hdr, timeout=20).json()
        sha = cur.get("sha") if isinstance(cur, dict) else None
        content = base64.b64encode(json.dumps(LANGS, ensure_ascii=False).encode()).decode()
        body = {"message": "langs", "content": content, "branch": "main"}
        if sha:
            body["sha"] = sha
        requests.put(api, headers=hdr, json=body, timeout=20)
    except Exception as e:
        log("save_langs EXC", repr(e))


def get_lang(chat):
    return LANGS.get(str(chat))


def set_lang(chat, code):
    LANGS[str(chat)] = code
    save_langs()


def load_cache():
    try:
        with open("cache.json", "r", encoding="utf-8") as f:
            CACHE.update(json.load(f))
    except Exception:
        pass


def save_cache():
    try:
        with open("cache.json", "w", encoding="utf-8") as f:
            json.dump(CACHE, f, ensure_ascii=False)
    except Exception:
        pass
    if not GH_TOKEN:
        return
    api = f"https://api.github.com/repos/{REPO}/contents/cache.json"
    hdr = {"Authorization": f"Bearer {GH_TOKEN}", "Accept": "application/vnd.github+json"}
    try:
        cur = requests.get(api, headers=hdr, timeout=20).json()
        sha = cur.get("sha") if isinstance(cur, dict) else None
        content = base64.b64encode(json.dumps(CACHE, ensure_ascii=False).encode()).decode()
        body = {"message": "cache", "content": content, "branch": "main"}
        if sha:
            body["sha"] = sha
        requests.put(api, headers=hdr, json=body, timeout=20)
    except Exception as e:
        log("save_cache EXC", repr(e))


def call(method, **params):
    try:
        return requests.post(f"{API}/{method}", data=params, timeout=75).json()
    except Exception as e:
        log("call", method, "EXC", repr(e))
        return {"ok": False, "description": str(e)}


def with_support(text):
    return text if SUPPORT in text else f"{text.rstrip()}\n\n{SUPPORT}"


def send_text(chat, text, markup=None):
    params = {"chat_id": chat, "text": with_support(text)[:4096], "disable_web_page_preview": "true"}
    if markup:
        params["reply_markup"] = json.dumps(markup)
    return call("sendMessage", **params)


def edit_text(chat, mid, text, markup=None):
    params = {"chat_id": chat, "message_id": mid, "text": with_support(text)[:4096], "disable_web_page_preview": "true"}
    if markup:
        params["reply_markup"] = json.dumps(markup)
    return call("editMessageText", **params)


def clip(s, n):
    return s if len(s) <= n else s[: n - 1] + "…"


def is_member(chat):
    try:
        r = requests.get(f"{API}/getChatMember", params={"chat_id": CHANNEL, "user_id": chat}, timeout=20).json()
        if not r.get("ok"):
            log("getChatMember ERR", r.get("description"))
            return None
        return r["result"]["status"] in ("creator", "administrator", "member", "restricted")
    except Exception as e:
        log("member EXC", repr(e))
        return None


def passes(chat):
    m = is_member(chat)
    if m is None:
        return True  # API error -> don't lock users out; log for admin
    return m


def show_join(chat):
    markup = {"inline_keyboard": [
        [{"text": tr(chat, "join_btn"), "url": CHANNEL_URL}],
        [{"text": tr(chat, "check_btn"), "callback_data": "chk"}],
    ]}
    send_text(chat, tr(chat, "join"), markup)


def show_lang(chat, changed=False):
    text = tr(chat, "changed") if changed else tr(chat, "choose")
    markup = {"inline_keyboard": [
        [{"text": "English", "callback_data": "lang:en"}],
        [{"text": "አማርኛ", "callback_data": "lang:am"}],
        [{"text": "Afaan Oromoo", "callback_data": "lang:om"}],
    ]}
    send_text(chat, text, markup=markup)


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


def _try_dl(target, use_proxy):
    out = "/tmp/melka_dl.%(ext)s"
    for f in os.listdir("/tmp"):
        if f.startswith("melka_dl."):
            os.remove(os.path.join("/tmp", f))
    cmd = ["yt-dlp", "--no-warnings", "--no-playlist"]
    if use_proxy:
        cmd += ["--proxy", PROXY]
    if COOKIES:
        cmd += ["--cookies", COOKIES]
    cmd += ["-x", "--audio-format", "mp3", "--audio-quality", "192K", "-o", out, target]
    subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    path = "/tmp/melka_dl.mp3"
    return path if os.path.exists(path) else None


def download(target):
    err = ""
    for use_proxy in (True, False, True):
        try:
            p = _try_dl(target, use_proxy)
            if p:
                return p
            err = "no output"
        except Exception as e:
            err = repr(e)
        time.sleep(2)
    raise RuntimeError("download failed: " + err)


def send_audio(chat, path, title, artist):
    data = {"chat_id": chat, "title": title or "Full Song"}
    cap = f"🎧 {title}" if title else "🎧 Full Song"
    if artist:
        cap += f" — {artist}"
        data["performer"] = artist
    data["caption"] = with_support(cap)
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


def ckey(artist, title, target):
    m = re.search(r'youtu\.be/([\w-]{6,})', target or '')
    if m:
        return "v:" + m.group(1)
    return "q:" + norm((artist or "") + " " + (title or ""))


def send_audio_fileid(chat, fid, title, artist):
    data = {"chat_id": chat, "audio": fid, "title": title or "Full Song"}
    cap = f"🎧 {title}" if title else "🎧 Full Song"
    if artist:
        cap += f" — {artist}"
        data["performer"] = artist
    data["caption"] = with_support(cap)
    try:
        return requests.post(f"{API}/sendAudio", data=data, timeout=120).json()
    except Exception as e:
        log("fileid EXC", repr(e))
        return {"ok": False}


def do_download(chat, title, artist, target=None):
    target = target or f"ytsearch1:{(artist + ' ' + title).strip()}"
    key = ckey(artist, title, target)
    fid = CACHE.get(key)
    if fid:
        call("sendChatAction", chat_id=chat, action="upload_voice")
        r = send_audio_fileid(chat, fid, title, artist)
        log("cache send", chat, r.get("ok"))
        if r.get("ok"):
            return
        CACHE.pop(key, None)
    st = send_text(chat, tr(chat, "downloading"))
    smid = (st.get("result") or {}).get("message_id")
    try:
        call("sendChatAction", chat_id=chat, action="upload_voice")
        path = download(target)
        log("downloaded", path, os.path.getsize(path))
        r = send_audio(chat, path, title, artist)
        if r.get("ok"):
            try:
                CACHE[key] = r["result"]["audio"]["file_id"]
                save_cache()
            except Exception:
                pass
        else:
            send_text(chat, "❌ " + str(r.get("description", "send failed")))
    except Exception as e:
        log("download EXC", repr(e))
        send_text(chat, f"{tr(chat, 'failed')}\n{str(e)[:200]}")
    finally:
        if smid:
            call("deleteMessage", chat_id=chat, message_id=smid)


def picker_markup(chat, key, page):
    items = RESULTS.get(key, [])
    pages = max(1, (len(items) + PER_PAGE - 1) // PER_PAGE)
    page = max(0, min(page, pages - 1))
    start = page * PER_PAGE
    rows = []
    for j, it in enumerate(items[start:start + PER_PAGE]):
        idx = start + j
        d = fmt_dur(it.get("dur"))
        label = it["title"] + (f"  ·  {d}" if d else "")
        rows.append([{"text": clip(label, 44), "callback_data": f"s:{key}:{idx}"}])
    nav = []
    if page > 0:
        nav.append({"text": tr(chat, "prev"), "callback_data": f"p:{key}:{page - 1}"})
    nav.append({"text": f"{page + 1}/{pages}", "callback_data": "n"})
    if page < pages - 1:
        nav.append({"text": tr(chat, "next"), "callback_data": f"p:{key}:{page + 1}"})
    rows.append(nav)
    return {"inline_keyboard": rows}, page, pages


def show_picker(chat, key, page, mid=None):
    items = RESULTS.get(key, [])
    if not items:
        send_text(chat, tr(chat, "expired"))
        return
    markup, page, pages = picker_markup(chat, key, page)
    text = tr(chat, "found", n=len(items), p=page + 1, q=pages)
    r = edit_text(chat, mid, text, markup) if mid else send_text(chat, text, markup)
    if mid and not r.get("ok"):
        send_text(chat, text, markup)


def show_lyrics(chat, key, idx, mid=None):
    items = RESULTS.get(key, [])
    if idx >= len(items):
        send_text(chat, tr(chat, "expired"))
        return
    it = items[idx]
    header = f"🎵 {it['title']}" + (f" — {it['artist']}" if it["artist"] else "")
    body = it["lyrics"].strip() or tr(chat, "no_lyrics")
    maxlen = 4096 - len(header) - 60 - len(SUPPORT)
    if len(body) > maxlen:
        body = body[:maxlen] + "\n…"
    back_page = idx // PER_PAGE
    markup = {"inline_keyboard": [
        [{"text": tr(chat, "download_btn"), "callback_data": f"d:{key}:{idx}"}],
        [{"text": tr(chat, "back_btn"), "callback_data": f"p:{key}:{back_page}"}],
    ]}
    text = f"{header}\n\n{body}"
    r = edit_text(chat, mid, text, markup) if mid else send_text(chat, text, markup)
    if mid and not r.get("ok"):
        send_text(chat, text, markup)


def handle_text(chat, text):
    text = (text or "").strip()
    low = text.lower()
    if not passes(chat):
        show_join(chat)
        return
    if text.startswith("/language") or text.startswith("/lang"):
        show_lang(chat, changed=True)
        return
    m = URL_RE.search(text)
    if m:
        title, artist = get_meta(m.group(0))
        do_download(chat, title, artist, target=m.group(0))
        return
    if text.startswith("/start"):
        if not get_lang(chat):
            show_lang(chat)
        else:
            send_text(chat, tr(chat, "howto"))
        return
    if text.startswith("/help"):
        send_text(chat, tr(chat, "howto"))
        return
    if not text:
        return
    if not get_lang(chat):
        PENDING_TEXT[chat] = text
        show_lang(chat)
        return
    msg = send_text(chat, tr(chat, "searching"))
    mid = (msg.get("result") or {}).get("message_id")
    items = search_all(text)
    if items:
        key = hashlib.md5((str(chat) + low).encode()).hexdigest()[:10]
        RESULTS[key] = items
        if len(items) == 1:
            show_lyrics(chat, key, 0, mid=mid)
        else:
            show_picker(chat, key, 0, mid=mid)
    else:
        text_no = tr(chat, "no_results", q=text)
        if mid:
            edit_text(chat, mid, text_no)
        else:
            send_text(chat, text_no)
        do_download(chat, text, "", target=f"ytsearch1:{text}")


def handle_callback(chat, data, mid=None):
    if data == "chk":
        m = is_member(chat)
        if m:
            send_text(chat, tr(chat, "verified"))
            if not get_lang(chat):
                show_lang(chat)
            else:
                send_text(chat, tr(chat, "howto"))
        else:
            send_text(chat, tr(chat, "not_joined"))
        return
    if not passes(chat):
        show_join(chat)
        return
    if data.startswith("lang:"):
        code = data.split(":", 1)[1]
        if code in ("en", "am", "om"):
            set_lang(chat, code)
            send_text(chat, tr(chat, "lang_set"))
            pend = PENDING_TEXT.pop(chat, None)
            if pend:
                handle_text(chat, pend)
            else:
                send_text(chat, tr(chat, "howto"))
        return
    parts = data.split(":")
    kind = parts[0]
    if kind == "n" or len(parts) < 3:
        return
    key = parts[1]
    idx = int(parts[2])
    if kind in ("p", "b"):
        show_picker(chat, key, idx, mid=mid)
    elif kind == "s":
        show_lyrics(chat, key, idx, mid=mid)
    elif kind == "d":
        items = RESULTS.get(key, [])
        if idx >= len(items):
            send_text(chat, tr(chat, "expired"))
            return
        it = items[idx]
        target = it.get("yturl") or f"ytsearch1:{(it['artist'] + ' ' + it['title']).strip()}"
        do_download(chat, it["title"], it["artist"], target=target)


def main():
    load_langs()
    load_cache()
    deadline = time.time() + RUN_SECONDS
    offset = 0
    log("start", time.strftime("%H:%M:%S"), "run_seconds", RUN_SECONDS, "users", len(LANGS))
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
