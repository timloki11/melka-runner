import os, re, json, time, subprocess, requests, hashlib, base64, difflib, uuid, threading
from concurrent.futures import ThreadPoolExecutor
from html import unescape as hunesc

TG = os.environ["TG"]
API = f"https://api.telegram.org/bot{TG}"
PROXY = "socks5h://127.0.0.1:40000"
COOKIES = "/tmp/c.txt" if os.path.exists("/tmp/c.txt") else None
RUN_SECONDS = float(os.environ.get("RUN_SECONDS", "13680"))
REPO = os.environ.get("GITHUB_REPOSITORY", "timloki11/melka-runner")
GH_TOKEN = os.environ.get("GH_TOKEN", "")
OWNER_ID = int(os.environ.get("OWNER_ID", "2018174141"))
CHANNEL = "@Melka_Store"
CHANNEL_URL = "https://t.me/Melka_Store"
CHANNEL_ID = -1002162470314
URL_RE = re.compile(r'https?://(?:www\.|m\.)?(?:youtube\.com/(?:watch\?v=|shorts/|live/|embed/)|youtu\.be/)[\w\-=&%.?/]+')
LRC_RE = re.compile(r'\[\d{1,2}:\d{2}(?:\.\d{1,3})?\]')
PER_PAGE = 12
SUPPORT = "💬 Support: @tim_melka"
LANGS = {}
RESULTS = {}
PENDING_TEXT = {}
JOIN_MSG = {}
JOIN_SENT = {}
CACHE = {}
LYR_CACHE = {}
UA = "melka-lyrics-bot/1.0 (github.com/timloki11)"
WORKERS = int(os.environ.get("WORKERS", "5"))
POOL = ThreadPoolExecutor(max_workers=WORKERS, thread_name_prefix="user")
_QLOCK = threading.Lock()
_RUNNING = {}        # chat -> current task tag
_QUEUES = {}         # chat -> [(tag, fn, args)]
_MAX_QUEUE = 12
_CACHE_DIRTY = threading.Event()
_CACHE_GUARD = threading.Lock()
_CACHE_WRITE_LOCK = threading.Lock()
_CACHE_THREAD = None
DENO_BIN = os.path.expanduser("~/.deno/bin")
if os.path.isdir(DENO_BIN) and DENO_BIN not in os.environ.get("PATH", ""):
    os.environ["PATH"] = DENO_BIN + os.pathsep + os.environ.get("PATH", "")

TXT = {
    "en": {
        "choose": "🌐 Choose your language / ቋንቋ ይምረጡ / Afaan filadhaa",
        "welcome": "🎵 Send a song or artist name for lyrics + download, or send a YouTube link for the MP3.",
        "howto": ("🤖 How to use:\n"
                  "• Send a song or artist name → lyrics + ⬇️ Download button\n"
                  "• Send a YouTube link → MP3 directly\n"
                  "• /language → change language"),
        "searching": "🔎 Searching…",
        "lyr_fetch": "🔎 Looking for lyrics…",
        "yt_btn": "🔄 Lyrics from video comments",
        "found": "🎵 {n} songs — page {p}/{q}. Tap one:",
        "downloading": "⬇️ Downloading your song…",
        "no_results": "No results for “{q}”. Downloading directly…",
        "no_lyrics": "Lyrics not available for this one, but you can still download it.",
        "expired": "That result expired. Send the name again.",
        "download_btn": "⬇️ Download Song",
        "lyrics_btn": "📝 Get Lyrics",
        "back_btn": "◀ Back to list",
        "prev": "◀ Prev",
        "next": "Next ▶",
        "failed": "❌ Couldn't get that song.",
        "lang_set": "✅ Language set to English.",
        "changed": "🌐 Pick a new language:",
        "join": "📢 Join our channel to use the bot. You'll be verified automatically.\nቦቱን ለመጠቀም ቻናላችንን ይቀላቀሉ። በራስ-ሰር ይረጋገጣል።\nBot kana fayyadamuuf chaanaala keenya seenaa. Ofumaan mirkanaa'a.",
        "join_btn": "📢 Join Channel",
        "check_btn": "✅ Check",
        "not_joined": "❌ You haven't joined yet. Join the channel and tap ✅ Check.",
        "verified": "✅ Verified! Welcome.",
        "joined": "✅ Thank you for joining! Welcome 🎉\nSend a song name, an artist name, or a YouTube link.",
        "left": "📢 You left the channel. Join again to keep using the bot.",
        "lang_btn": "🌐 Change Language",
        "restart_btn": "🔄 Restart Bot",
        "restarted": "🔄 Bot restarted.",
    },
    "am": {
        "choose": "🌐 ቋንቋ ይምረጡ / Choose language / Afaan filadhaa",
        "welcome": "🎵 የሙዚቃ ስም ወይም የሙዚቃ ባለቤት ስም ይላኩ — ግጥምና ማውረድ። ወይም የYouTube ሊንክ ይላኩ — MP3።",
        "howto": ("🤖 እንዴት እንደሚጠቀሙ፦\n"
                  "• የሙዚቃ ወይም የሙዚቃ ባለቤት ስም ይላኩ → ግጥም + ⬇️ ማውረድ\n"
                  "• የYouTube ሊንክ ይላኩ → በቀጥታ MP3\n"
                  "• /language → ቋንቋ ይቀይሩ"),
        "searching": "🔎 በመፈለግ ላይ…",
        "lyr_fetch": "🔎 ግጥም በመፈለግ ላይ…",
        "yt_btn": "🔄 ከቪዲዮ አስተያየቶች ግጥም",
        "found": "🎵 {n} ሙዚቃዎች — ገጽ {p}/{q}። አንዱን ይምረጡ፦",
        "downloading": "⬇️ ሙዚቃዎን በማውረድ ላይ…",
        "no_results": "“{q}” ምንም አልተገኘም። በቀጥታ በማውረድ ላይ…",
        "no_lyrics": "ለዚህ ግጥም አልተገኘም፣ ግን ማውረድ ይችላሉ።",
        "expired": "ያ ውጤት አልፏል። ስሙን እንደገና ይላኩ።",
        "download_btn": "⬇️ ሙዚቃ አውርድ",
        "lyrics_btn": "📝 ግጥም አግኝ",
        "back_btn": "◀ ወደ ዝርዝር",
        "prev": "◀ ቀዳሚ",
        "next": "ቀጣይ ▶",
        "failed": "❌ ያንን ሙዚቃ ማግኘት አልተቻለም።",
        "lang_set": "✅ ቋንቋ ወደ አማርኛ ተቀይሯል።",
        "changed": "🌐 አዲስ ቋንቋ ይምረጡ፦",
        "join": "📢 ቦቱን ለመጠቀም ቻናላችንን ይቀላቀሉ። በራስ-ሰር ይረጋገጣል።\nJoin our channel to use the bot. You'll be verified automatically.",
        "join_btn": "📢 ቻናል ይቀላቀሉ",
        "check_btn": "✅ አረጋግጥ",
        "not_joined": "❌ ገና አልተቀላቀሉም። ይቀላቀሉ እና ✅ አረጋግጥ ይጫኑ።",
        "verified": "✅ ተረጋግጧል! እንኳን ደህና መጡ።",
        "joined": "✅ ስለተቀላቀሉ እናመሰግናለን! እንኳን ደህና መጡ 🎉\nየሙዚቃ ስም፣ የሙዚቃ ባለቤት ወይም የYouTube ሊንክ ይላኩ።",
        "left": "📢 ከቻናሉ ወጥተዋል። ቦቱን ለመጠቀም እንደገና ይቀላቀሉ።",
        "lang_btn": "🌐 ቋንቋ ቀይር",
        "restart_btn": "🔄 ቦት እንደገና ጀምር",
        "restarted": "🔄 ቦቱ እንደገና ተጀምሯል።",
    },
    "om": {
        "choose": "🌐 Afaan filadhaa / Choose language / ቋንቋ ይምረጡ",
        "welcome": "🎵 Maqaa faarfannaa yookaan maqaa weellisaa ergaa — barruulee fi buufannaa. Yookaan liinkii YouTube ergaa — MP3.",
        "howto": ("🤖 Akkamitti fayyadamuu:\n"
                  "• Maqaa faarfannaa yookaan weellisaa ergaa → barruu + ⬇️ buufannaa\n"
                  "• Liinkii YouTube ergaa → MP3 kallattiin\n"
                  "• /language → afaan jijjiiri"),
        "searching": "🔎 Barbaadaa jira…",
        "lyr_fetch": "🔎 Barruu barbaadaa jira…",
        "yt_btn": "🔄 Barruu yaalii viidiyoo irraa",
        "found": "🎵 Faarfannawwan {n} — fuula {p}/{q}. Tokko filadhaa:",
        "downloading": "⬇️ Faarfannaa keessan buufachaa jira…",
        "no_results": "“{q}” hin argamne. Kallattiin buufachaa jira…",
        "no_lyrics": "Barruun isa kanaaf hin argamne, garuu buufachuu dandeessu.",
        "expired": "Bu'aanni sun darbeera. Maqaa irra deebi'ii ergaa.",
        "download_btn": "⬇️ Faarfannaa buufadhu",
        "lyrics_btn": "📝 Barruu argadhu",
        "back_btn": "◀ Gara tarreeffamaa",
        "prev": "◀ Dura",
        "next": "Itti aanu ▶",
        "failed": "❌ Faarfannaa sana argachuu hin dandeenye.",
        "lang_set": "✅ Afaan Afaan Oromootti jijjiirameera.",
        "changed": "🌐 Afaan haaraa filadhaa:",
        "join": "📢 Bot kana fayyadamuuf chaanaala keenya seenaa. Ofumaan mirkanaa'a.\nJoin our channel to use the bot. You'll be verified automatically.",
        "join_btn": "📢 Chaanaala seeni",
        "check_btn": "✅ Mirkaneessi",
        "not_joined": "❌ Amma hin seenne. Seeniitii ✅ Mirkaneessi tuqi.",
        "verified": "✅ Mirkaneefame! Baga nagaan dhuftan.",
        "joined": "✅ Saba seenaaniif galatoomaa! Baga nagaan dhuftan 🎉\nMaqaa faarfannaa, maqaa weellisaa yookaan liinkii YouTube ergaa.",
        "left": "📢 Chaanaala keessaa baateetta. Bot kana fayyadamuuf irra deebi'ii seeni.",
        "lang_btn": "🌐 Afaan jijjiiri",
        "restart_btn": "🔄 Bot irra deebi'i",
        "restarted": "🔄 Bot irra deebi'ee jalqabeera.",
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
    _CACHE_DIRTY.set()
    global _CACHE_THREAD
    with _CACHE_GUARD:
        if _CACHE_THREAD is None:
            _CACHE_THREAD = threading.Thread(target=_cache_writer, daemon=True)
            _CACHE_THREAD.start()


def _cache_writer():
    while True:
        _CACHE_DIRTY.wait()
        time.sleep(1.5)          # coalesce bursts of writes
        _CACHE_DIRTY.clear()
        with _CACHE_WRITE_LOCK:
            _flush_cache()


def _flush_cache():
    try:
        with open("cache.json", "w", encoding="utf-8") as f:
            json.dump(dict(CACHE), f, ensure_ascii=False)
    except Exception:
        pass
    if not GH_TOKEN:
        return
    api = f"https://api.github.com/repos/{REPO}/contents/cache.json"
    hdr = {"Authorization": f"Bearer {GH_TOKEN}", "Accept": "application/vnd.github+json"}
    try:
        cur = requests.get(api, headers=hdr, timeout=20).json()
        sha = cur.get("sha") if isinstance(cur, dict) else None
        content = base64.b64encode(json.dumps(dict(CACHE), ensure_ascii=False).encode()).decode()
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


TICKERS = {}


def _bar(p, n=10):
    k = max(0, min(n, int(p * n)))
    return "▓" * k + "░" * (n - k)


def start_ticker(chat, mid, label, expect=100):
    """live countdown on a status message until it is replaced/deleted"""
    if not mid:
        return
    ev = threading.Event()
    TICKERS[(chat, mid)] = ev

    def run():
        t0 = time.time()
        while not ev.wait(6):
            el = time.time() - t0
            if el > 900:
                break
            left = expect - el
            tail = f"~{int(left)}s" if left > 3 else "…"
            txt = f"{label}\n\n{_bar(el / expect if expect else 0.5)}  {int(el) // 60}:{int(el) % 60:02d}  {tail}"
            if not edit_text(chat, mid, txt).get("ok"):
                break
        TICKERS.pop((chat, mid), None)

    threading.Thread(target=run, daemon=True).start()


def stop_ticker(chat, mid):
    ev = TICKERS.pop((chat, mid), None)
    if ev:
        ev.set()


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


def delete_msg(chat, mid):
    if not mid:
        return
    try:
        call("deleteMessage", chat_id=chat, message_id=mid)
    except Exception as e:
        log("del EXC", repr(e)[:120])


CMDS = [("start", "🎵 Start"), ("restart", "🔄 Restart bot"),
        ("language", "🌐 Change language"), ("help", "❓ Help")]


def set_commands():
    """populate the '/' menu in Telegram (per-language scopes are ignored by the API)"""
    r = call("setMyCommands", commands=json.dumps(
        [{"command": c, "description": d} for c, d in CMDS]))
    log("setMyCommands", r.get("ok"))


def menu_markup(chat):
    return {"inline_keyboard": [
        [{"text": tr(chat, "lang_btn"), "callback_data": "lg"}],
        [{"text": tr(chat, "restart_btn"), "callback_data": "rst"}],
    ]}


def show_welcome(chat, mid=None):
    text = tr(chat, "howto")
    mk = menu_markup(chat)
    if mid and edit_text(chat, mid, text, mk).get("ok"):
        return
    send_text(chat, text, mk)


def show_join(chat):
    now = time.time()
    if now - JOIN_SENT.get(chat, 0) < 60:
        return
    JOIN_SENT[chat] = now
    markup = {"inline_keyboard": [
        [{"text": tr(chat, "join_btn"), "url": CHANNEL_URL}],
    ]}
    r = send_text(chat, tr(chat, "join"), markup)
    mid = (r.get("result") or {}).get("message_id")
    if mid:
        JOIN_MSG[chat] = mid


def show_lang(chat, changed=False, mid=None):
    text = tr(chat, "changed") if changed else tr(chat, "choose")
    markup = {"inline_keyboard": [
        [{"text": "English", "callback_data": "lang:en"}],
        [{"text": "አማርኛ", "callback_data": "lang:am"}],
        [{"text": "Afaan Oromoo", "callback_data": "lang:om"}],
    ]}
    if mid and edit_text(chat, mid, text, markup).get("ok"):
        return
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
    return re.sub(r'[^a-z0-9\u1200-\u137F]', '', (t or '').lower())


NOISE_RE = re.compile(
    r'\b(official|officiel|video|audio|lyrics?|lyrical|lyric\s*video|hd|4k|8k|hq|m/?v|music|'
    r'song|songs|new|full|remix|prod|by|topic|visuali[sz]er|exclusive|premiere|clip|live|cover|'
    r'version|edit|feat|ft|remaster(?:ed)?|mp3|mp4|m4a|wav|download|ethiopian|ethiopia|amharic|'
    r'oromo|oromoo|tigray|tigrinya|somalia|eritrea|album|playlist|video\s*song)\b', re.I)


def norm(t):
    return re.sub(r'[^a-z0-9\u1200-\u137F]', '', (t or '').lower())


def strip_noise(t):
    t = re.sub(r'[\(\[\{][^\)\]\}]*[\)\]\}]', ' ', t or '')
    t = re.sub(r'\b(?:ft|feat|featuring)\.?\s+', ' ', t, flags=re.I)
    t = re.sub(r'\.(mp3|mp4|m4a|wav)\b', ' ', t, flags=re.I)
    t = re.sub(r'[_/|\\]+', ' - ', t)
    t = NOISE_RE.sub(' ', t)
    t = re.sub(r'\b(19|20)\d{2}\b', ' ', t)
    t = re.sub(r'\s*\.\s*', ' ', t)
    t = re.sub(r'\s+', ' ', t)
    return t.strip(' -–—.,:;!"\'')


def clean_title(t):
    return strip_noise(t)


STOP = {"the", "a", "an", "and", "of", "in", "on", "for", "to", "my", "me", "you", "i",
        "na", "fi", "ke", "is", "it", "be", "with", "at", "no", "that", "this"}


def toks(t):
    return {w for w in re.findall(r'[a-z0-9\u1200-\u137F]+', (t or '').lower())
            if w not in STOP and len(w) > 1}


def sim(a, b):
    A, B = toks(a), toks(b)
    if not A or not B:
        return 0.0
    hit = 0
    for x in A:
        for y in B:
            if x == y or (len(x) >= 4 and len(y) >= 4 and (x.startswith(y) or y.startswith(x))):
                hit += 1
                break
    return hit / max(1, min(len(A), len(B)))


def ratio(a, b):
    try:
        return difflib.SequenceMatcher(None, norm(a), norm(b)).ratio()
    except Exception:
        return 0.0


def match_score(query, title, artist=""):
    s = sim(query, f"{title} {artist}")
    r = ratio(query, f"{title} {artist}")
    return max(s, 0.55 * s + 0.45 * r)


def variants(raw, artist=""):
    """generate candidate lyric-search queries from a messy title"""
    out = []
    base = strip_noise(raw) or (raw or "")

    def add(s):
        s = re.sub(r'\s+', ' ', s or '').strip(' -–—|:,;')
        if len(s) < 3 or not norm(s):
            return
        if s.lower() not in [o.lower() for o in out]:
            out.append(s)

    if artist:
        add(f"{artist} {base}")
    add(base)
    parts = [p.strip() for p in re.split(r'\s*[-–—|/]\s*', base) if p.strip()]
    if artist:
        for p in parts:
            add(f"{artist} {p}")
    for i in range(len(parts)):
        for j in range(len(parts)):
            if i != j:
                add(f"{parts[i]} {parts[j]}")
    for p in parts:
        add(p)
    w = base.split()
    if len(w) >= 3:
        add(" ".join(w[:3]))
        add(" ".join(w[:2]))
    return out[:8]


def anchor_names(raw, artist=""):
    """candidate artist names to anchor an artist-only lyric search"""
    names = []
    if artist:
        names.append(artist)
    base = strip_noise(raw) or (raw or "")
    parts = [p.strip() for p in re.split(r'\s*[-–—|/]\s*', base) if p.strip()]
    cands = parts if len(parts) > 1 else [base]
    for c in cands:
        w = c.split()
        if len(w) >= 2:
            names.append(" ".join(w[:2]))
        if len(w) >= 3:
            names.append(" ".join(w[:3]))
        names.append(c)
    out = []
    for n in names:
        n = n.strip()
        if len(n) >= 4 and n.lower() not in [o.lower() for o in out]:
            out.append(n)
    return out[:4]


def artist_tracks(raw, artist=""):
    """LRCLIB tracks by a guessed artist (works when title has junk words)"""
    res = []
    for a in anchor_names(raw, artist):
        for it in lrclib_query(a):
            if sim(a, it["artist"]) >= 0.7 or (artist and sim(a, it["artist"]) >= 0.7):
                res.append(it)
    return res


def lrclib_query(q):
    try:
        r = requests.get("https://lrclib.net/api/search", params={"q": q}, timeout=12,
                         headers={"User-Agent": UA})
        items = r.json()
    except Exception as e:
        log("lrclib EXC", repr(e))
        return []
    if not isinstance(items, list):
        return []
    out = []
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
        out.append({"title": title, "artist": artist, "lyrics": lyrics,
                    "dur": it.get("duration") or 0, "yturl": ""})
    return out


def lyrics_ovh(artist, title):
    try:
        r = requests.get(f"https://api.lyrics.ovh/v1/{requests.utils.quote(artist)}/"
                         f"{requests.utils.quote(title)}", timeout=12, headers={"User-Agent": UA})
        j = r.json()
        t = (j.get("lyrics") or "").strip()
        return t if len(t) > 60 else ""
    except Exception:
        return ""


def lyrist(artist, title):
    try:
        r = requests.get(f"https://lyrist.vercel.app/api/{requests.utils.quote(title)}/"
                         f"{requests.utils.quote(artist)}", timeout=12, headers={"User-Agent": UA})
        j = r.json()
        t = (j.get("lyrics") or "").strip()
        return t if len(t) > 60 else ""
    except Exception:
        return ""


def genius_lyrics(q):
    try:
        r = requests.get("https://genius.com/api/search/multi", params={"q": q, "per_page": 5},
                         timeout=12, headers={"User-Agent": UA})
        secs = (r.json().get("response") or {}).get("sections") or []
    except Exception as e:
        log("genius search EXC", repr(e))
        return None
    hits = []
    for s in secs:
        if s.get("type") not in ("song", "top_hit"):
            continue
        for h in s.get("hits") or []:
            res = h.get("result") or {}
            if res.get("_type") != "song":
                continue
            if res.get("url") and res.get("lyrics_state") == "complete":
                hits.append(res)
    for res in hits[:3]:
        artist = ((res.get("primary_artist") or {}).get("name") or "").strip()
        title = (res.get("title") or "").strip()
        if match_score(q, title, artist) < 0.5:
            continue
        try:
            page = requests.get(res["url"], timeout=15, headers={"User-Agent": UA}).text
        except Exception:
            continue
        blocks = re.findall(r'data-lyrics-container="true"[^>]*>(.*?)</div>', page, re.S)
        if not blocks:
            blocks = re.findall(r'class="Lyrics__Container[^"]*"[^>]*>(.*?)</div>', page, re.S)
        txt = "\n".join(blocks)
        txt = re.sub(r'<br\s*/?>', '\n', txt)
        txt = re.sub(r'<[^>]+>', '', txt)
        txt = hunesc(txt)
        txt = re.sub(r'\n{3,}', '\n\n', txt).strip()
        if len(txt) > 60:
            return title or q, artist, txt
    return None


def _yt_json(url, proxy, cookies, client="default"):
    cmd = ["yt-dlp", "-J", "--skip-download", "--no-warnings", "--write-comments",
           "--extractor-args", f"youtube:player_client={client};max_comments=60,all,0;comment_sort=top"]
    if proxy:
        cmd += ["--proxy", PROXY]
    if COOKIES and cookies:
        cmd += ["--cookies", COOKIES]
    cmd.append(url)
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    except Exception as e:
        log("ytinfo EXC", repr(e)[:120])
        return None
    if not r.stdout.strip().startswith("{"):
        tail = (r.stderr or "").strip().splitlines()
        log("ytinfo fail", "proxy" if proxy else "direct", (tail[-1] if tail else "")[:160])
        return None
    try:
        return json.loads(r.stdout)
    except Exception:
        return None


ETH_RE = re.compile(r'[\u1200-\u137F]')


def eth_count(t):
    return len(ETH_RE.findall(t or ""))


SPAM = ("i love", "love it", "love this", "god bless", "bless you", "awesome",
        "amazing", "so nice", "keep it up", "proud of", "pray for", "subhanallah",
        "mashallah", "my fav", "favourite", "favorite", "song ever", "goosebump",
        "who else", "who is listening", "like if", "subscribe", "first comment",
        "nice song", "best song", "big fan", "thank you", "thanks")


def _lyrics_like(t, expect_eth=False):
    """true only if the text is structured like a lyric sheet, not a comment"""
    t = (t or "").strip()
    if len(t) < (110 if expect_eth else 150):
        return False
    low = t.lower()
    if any(b in low for b in ("http://", "https://", "t.me/", "instagram", "whatsapp",
                              "@")):
        return False
    if any(b in low for b in SPAM):
        return False
    lines = [l.strip() for l in t.splitlines() if l.strip()]
    if len(lines) < 8:
        return False
    avg = sum(len(l) for l in lines) / len(lines)
    if avg > 42:
        return False
    if expect_eth:
        eth = eth_count(t)
        if eth < len(t) * 0.45:
            return False
    return True


def eth_ratio(t):
    return eth_count(t) / max(1, len(t or ""))


def yt_lyrics(url, expect_eth=None, prefer_eth=False):
    """lyrics posted in the video description or top comments"""
    data = None
    end = time.time() + 120
    for client in ("default", "android_vr", "web_embedded", "mweb"):
        for proxy, ck in ((True, True), (True, False), (False, False)):
            if ck and not COOKIES:
                continue
            if time.time() > end:
                break
            data = _yt_json(url, proxy, ck, client)
            if data:
                break
            time.sleep(1)
        if data or time.time() > end:
            break
    if not data:
        return None
    title = (data.get("title") or "").strip()
    artist = (data.get("uploader") or data.get("channel") or "").replace(" - Topic", "").strip()
    desc = (data.get("description") or "").strip()
    texts = [(c.get("text") or "") for c in (data.get("comments") or [])]
    native = eth_count(" ".join([title, desc] + texts)) >= 30 or prefer_eth
    if expect_eth is None:
        expect_eth = native

    def pick(want_eth):
        best = None
        for c in data.get("comments") or []:
            t = (c.get("text") or "").strip()
            if not _lyrics_like(t, want_eth):
                continue
            lines = len([l for l in t.splitlines() if l.strip()])
            eth = eth_count(t)
            score = lines * 3 + min(len(t), 4000) / 80 + min(eth, 2000) / 30 + min(c.get("like_count") or 0, 300) / 60
            if best is None or score > best[0]:
                best = (score, t)
        return best

    best = pick(expect_eth)
    translit = False
    if best is None and expect_eth:
        best = pick(False)          # latin transliteration fallback
        translit = bool(best)
    if best:
        log("yt-comments lyrics", repr(title)[:50], "len", len(best[1]), "eth", eth_count(best[1]))
        return {"title": title, "artist": artist, "lyrics": best[1], "dur": 0,
                "yturl": url, "score": 0.85, "src": "yt-comments", "translit": translit}
    if _lyrics_like(desc, expect_eth):
        log("yt-desc lyrics", repr(title)[:50], "len", len(desc))
        return {"title": title, "artist": artist, "lyrics": desc, "dur": 0,
                "yturl": url, "score": 0.8, "src": "yt-desc"}
    return None


def yt_lyrics_search(raw, skip_url="", budget=45, prefer_eth=False):
    """look for a dedicated lyrics video of the same song and read its comments"""
    base = strip_noise(raw) or (raw or "")
    end = time.time() + budget
    seen = set()
    for q in (f"{base} lyrics", f"{base} amharic lyrics", f"{base} ግጥም"):
        if time.time() > end:
            break
        for title, vid in yt_search(q, 6):
            if time.time() > end or len(seen) >= 3:
                break
            u = "https://youtu.be/" + vid
            if u == skip_url or u in seen:
                continue
            seen.add(u)
            hit = yt_lyrics(u, prefer_eth=prefer_eth)
            if hit:
                log("yt-lyrics-video hit", repr(title)[:50])
                return hit
    return None


def resolve_lyrics(raw, artist="", url="", force_yt=False, prefer_eth=False):
    """try every provider with many query shapes; return best item or None"""
    ck = (norm(raw) + "|" + norm(artist) + "|" + norm((url or "")[-11:])
          + ("|f" if force_yt else "") + ("|e" if prefer_eth else ""))
    if ck in LYR_CACHE:
        return LYR_CACHE[ck]
    deadline = time.time() + 25
    best = None
    if force_yt and url:
        hit = yt_lyrics(url, prefer_eth=prefer_eth) or yt_lyrics_search(raw, url)
        if hit:
            best = hit

    def consider(pool, q):
        nonlocal best
        for it in pool:
            if not it.get("lyrics"):
                continue
            s = match_score(raw, it["title"], it["artist"])
            if prefer_eth and eth_ratio(it["lyrics"]) < 0.10:
                s *= 0.5          # native script wins when the user reads Amharic
            if best is None or s > best["score"]:
                best = dict(it, score=s, src="lrclib")

    if artist and not (force_yt and best):
        consider(artist_tracks(raw, artist), f"{artist} {strip_noise(raw)}")
    if (not best or best["score"] < 0.75) and not (force_yt and best):
        for q in variants(raw, artist)[:3]:
            if time.time() > deadline:
                break
            consider(lrclib_query(q), q)
            if best and best["score"] >= 0.8:
                break
    tover = sim(raw, best["title"]) if best else 0.0
    trusted = bool(best) and (tover >= 0.6 or (best["score"] >= 0.9 and tover > 0))
    if url and not trusted:
        hit = yt_lyrics(url, prefer_eth=prefer_eth)
        if hit:
            best = hit
        else:
            hit = yt_lyrics_search(raw, url, prefer_eth=prefer_eth)
            if hit:
                best = hit
    if best and best.get("src") == "lrclib" and not trusted:
        best = None
    if not best or best["score"] < 0.5:
        base = strip_noise(raw) or (raw or "")
        parts = [p.strip() for p in re.split(r'\s*[-–—|/]\s*', base) if p.strip()]
        pairs = []
        if artist:
            pairs.append((artist, base))
        for i in range(len(parts)):
            for j in range(len(parts)):
                if i != j:
                    pairs.append((parts[i], parts[j]))
        w = base.split()
        if len(w) >= 3:
            pairs.append((" ".join(w[:2]), " ".join(w[2:])))
        for a, t in pairs[:4]:
            if not a or not t or time.time() > deadline:
                continue
            got = lyrics_ovh(a, t) or lyrist(a, t)
            if got:
                if not best or best["score"] < 0.5:
                    best = {"title": t, "artist": a, "lyrics": got, "dur": 0,
                            "yturl": "", "score": 0.45, "src": "ovh"}
                break
    if not best and time.time() < deadline:
        for q in variants(raw, artist)[:2]:
            g = genius_lyrics(q)
            if g:
                best = {"title": g[0], "artist": g[1], "lyrics": g[2], "dur": 0,
                        "yturl": "", "score": 0.4, "src": "genius"}
                break
    if best and best.get("score", 0) < 0.4:
        best = None
    if best and prefer_eth and eth_ratio(best["lyrics"]) < 0.10:
        best["translit"] = True
    if len(LYR_CACHE) > 400:
        LYR_CACHE.clear()
    LYR_CACHE[ck] = best
    log("resolve", repr(raw)[:60], "->", (best or {}).get("src"), round((best or {}).get("score", 0), 2))
    return best


def search_lyrics(query):
    out, seen = [], set()

    def add(items):
        for it in items:
            k = norm(it["title"])
            if not k or k in seen:
                continue
            seen.add(k)
            out.append(it)

    add(artist_tracks(query))
    for q in variants(query)[:2]:
        add(lrclib_query(q))
    for it in out:
        it["_s"] = match_score(query, it["title"], it["artist"])
    out.sort(key=lambda x: -x["_s"])
    keep = [it for it in out if it["_s"] >= 0.45]
    return keep


def get_meta(url):
    for client in ("default", "android_vr", "web_embedded", "tv_embedded", "mweb"):
        for proxy, ck in ((True, True), (True, False), (False, False)):
            if ck and not COOKIES:
                continue
            cmd = ["yt-dlp", "--print", "%(title)s\t%(uploader)s", "--skip-download",
                   "--no-warnings", "--extractor-args", f"youtube:player_client={client}"]
            if proxy:
                cmd += ["--proxy", PROXY]
            if ck:
                cmd += ["--cookies", COOKIES]
            cmd.append(url)
            try:
                r = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
            except Exception as e:
                log("meta EXC", repr(e)[:120])
                continue
            out = r.stdout.strip()
            if "\t" in out:
                parts = (out.split("\t") + ["", ""])[:2]
                return parts[0].strip(), parts[1].strip()
            tail = (r.stderr or "").strip().splitlines()
            log("meta fail", client, (tail[-1] if tail else "")[:150])
    return "", ""


def _try_dl(target, use_proxy, client="default", use_cookies=True):
    tag = uuid.uuid4().hex[:10]
    out = f"/tmp/melka_dl_{tag}.%(ext)s"
    cmd = ["yt-dlp", "--no-warnings", "--no-playlist", "--no-mtime",
           "--socket-timeout", "20", "--retries", "3", "--fragment-retries", "3",
           "-f", "ba/b"]
    if use_proxy:
        cmd += ["--proxy", PROXY]
    if COOKIES and use_cookies:
        cmd += ["--cookies", COOKIES]
    if "youtube" in target or target.startswith("ytsearch"):
        cmd += ["--extractor-args", f"youtube:player_client={client}"]
    cmd += ["-x", "--audio-format", "mp3", "--audio-quality", "192K", "-o", out, target]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    path = f"/tmp/melka_dl_{tag}.mp3"
    if os.path.exists(path) and os.path.getsize(path) > 50000:
        return path, ""
    for f in os.listdir("/tmp"):
        if f.startswith(f"melka_dl_{tag}."):
            try:
                os.remove(os.path.join("/tmp", f))
            except Exception:
                pass
    tail = (r.stderr or r.stdout or "").strip().splitlines()
    msg = " / ".join(tail[-2:])[:220]
    log("dl fail", client, "proxy" if use_proxy else "direct", "ck" if use_cookies else "nock",
        "|", msg)
    return None, msg


CLIENTS = ("default", "android_vr", "web_embedded", "tv_embedded", "tv_simply", "mweb")
FAST_CLIENTS = ("default", "android_vr", "mweb")


def proxy_alive():
    try:
        r = subprocess.run(["curl", "-sS", "-m", "10", "-o", "/dev/null", "-w", "%{http_code}",
                            "--proxy", PROXY, "https://www.youtube.com/robots.txt"],
                           capture_output=True, text=True, timeout=15)
        return (r.stdout or "").strip() not in ("", "000")
    except Exception as e:
        log("proxy check EXC", repr(e)[:100])
        return False


def yt_probe():
    """does YouTube actually serve this WARP egress? (robots.txt is not enough)"""
    cmd = ["yt-dlp", "--print", "title", "--skip-download", "--no-warnings",
           "--socket-timeout", "15", "--proxy", PROXY,
           "--extractor-args", "youtube:player_client=default"]
    if COOKIES:
        cmd += ["--cookies", COOKIES]
    cmd.append("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
        return bool((r.stdout or "").strip())
    except Exception as e:
        log("probe EXC", repr(e)[:100])
        return False


def heal_proxy(tries=3):
    """re-register WARP until YouTube stops answering 'confirm you're not a bot'"""
    for i in range(tries):
        log("heal_proxy: re-registering WARP", i + 1)
        for args in (["disconnect"], ["registration", "delete"], ["registration", "new"],
                     ["mode", "proxy"], ["proxy", "port", "40000"], ["connect"]):
            try:
                subprocess.run(["sudo", "warp-cli", "--accept-tos"] + args,
                               capture_output=True, text=True, timeout=30)
            except Exception as e:
                log("heal EXC", repr(e)[:100])
            time.sleep(1.5)
        time.sleep(8)
        if proxy_alive() and yt_probe():
            log("heal_proxy: clean ip on try", i + 1)
            return True
    log("heal_proxy: still flagged")
    return False


def _dl_pass(cand, clients, state, budget):
    end = time.time() + budget
    for client in clients:
        for use_proxy, use_ck in ((True, True), (True, False)):
            if use_ck and not COOKIES:
                continue
            if time.time() > end:
                return None
            try:
                p, tail = _try_dl(cand, use_proxy, client, use_ck)
            except Exception as e:
                state["err"] = repr(e)[:200]
                log("dl EXC", client, repr(e)[:160])
                continue
            if p:
                log("dl ok", client, "proxy" if use_proxy else "direct", cand[:60])
                return p
            if tail:
                state["err"] = tail
                low = tail.lower()
                if "not a bot" in low or "403" in low or "429" in low:
                    state["flagged"] = True
            time.sleep(1)
    return None


def download(target, title="", artist=""):
    cands = [target]
    if title or artist:
        fb = "ytsearch1:" + ((artist + " " + title).strip() or title)
        if fb != target:
            cands.append(fb)
    state = {"err": "", "flagged": False}
    healed_at = 0.0
    for ci, cand in enumerate(cands):
        if ci == 0 and not proxy_alive():
            if not heal_proxy(2):
                raise RuntimeError("queueing retry (rotating ip)")
            healed_at = time.time()
        p = _dl_pass(cand, FAST_CLIENTS if ci == 0 else CLIENTS, state, 110)
        if p:
            return p
        if state.get("flagged") or not proxy_alive():
            if time.time() - healed_at > 60:
                if not heal_proxy(2):
                    break
                healed_at = time.time()
            state["flagged"] = False
            p = _dl_pass(cand, FAST_CLIENTS, state, 90)
            if p:
                return p
        if state.get("flagged"):
            break
    raise RuntimeError("all attempts failed (" + (state["err"] or "no output")[:180] + ")")


def send_audio(chat, path, title, artist, markup=None):
    data = {"chat_id": chat, "title": title or "Full Song"}
    cap = f"🎧 {title}" if title else "🎧 Full Song"
    if artist:
        cap += f" — {artist}"
        data["performer"] = artist
    data["caption"] = with_support(cap)
    if markup:
        data["reply_markup"] = json.dumps(markup)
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


def yt_search(query, n=25):
    attempts = []
    for client in ("default", "android_vr", "web_embedded", "tv_embedded", "tv_simply", "mweb"):
        attempts.append((client, True, True))
        attempts.append((client, True, False))
    attempts.append(("default", False, False))
    for client, proxy, ck in attempts:
        if ck and not COOKIES:
            continue
        cmd = ["yt-dlp", "--flat-playlist", "--no-warnings", "--no-playlist",
               "--print", "%(title)s\t%(id)s", f"ytsearch{n}:{query}",
               "--extractor-args", f"youtube:player_client={client}"]
        if proxy:
            cmd += ["--proxy", PROXY]
        if ck:
            cmd += ["--cookies", COOKIES]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        except Exception as e:
            log("yt_search EXC", repr(e)[:120])
            continue
        out = []
        for line in r.stdout.strip().splitlines():
            if "\t" in line:
                t, i = line.split("\t", 1)
                if i.strip():
                    out.append((t.strip(), i.strip()))
        if out:
            if client != "default" or not proxy or not ck:
                log("yt_search ok", client, "proxy" if proxy else "direct", "ck" if ck else "nock")
            return out
        tail = (r.stderr or "").strip().splitlines()
        log("yt_search fail", client, "proxy" if proxy else "direct", (tail[-1] if tail else "")[:150])
    return []


def search_all(query):
    with ThreadPoolExecutor(max_workers=2) as ex:
        fl = ex.submit(search_lyrics, query)
        fy = ex.submit(yt_search, query, 25)
        items = fl.result()
        ytraw = fy.result()
    seen = {norm(it["title"]) for it in items}
    bad = ('album', 'playlist', 'compilation', 'full', ' mix', 'mixtape', 'interview')
    qtok = [t for t in toks(query) if len(t) >= 3]
    yt = []
    for raw, vid in ytraw:
        if any(b in raw.lower() for b in bad):
            continue
        ct = clean_title(raw)
        k = norm(ct)
        if not k or k in seen or len(ct) < 2:
            continue
        seen.add(k)
        low = ct.lower()
        sc = match_score(query, ct, "")
        if qtok and not any(t in low for t in qtok) and sc < 0.3:
            continue
        yt.append({"title": ct, "artist": "", "lyrics": "", "dur": 0,
                   "yturl": f"https://youtu.be/{vid}", "raw": raw, "_ys": sc})
    yt.sort(key=lambda x: -x["_ys"])
    items.extend(yt)
    return items


def ckey(artist, title, target):
    m = re.search(r'youtu\.be/([\w-]{6,})', target or '')
    if m:
        return "v:" + m.group(1)
    return "q:" + norm((artist or "") + " " + (title or ""))


def send_audio_fileid(chat, fid, title, artist, markup=None):
    data = {"chat_id": chat, "audio": fid, "title": title or "Full Song"}
    cap = f"🎧 {title}" if title else "🎧 Full Song"
    if artist:
        cap += f" — {artist}"
        data["performer"] = artist
    data["caption"] = with_support(cap)
    if markup:
        data["reply_markup"] = json.dumps(markup)
    try:
        return requests.post(f"{API}/sendAudio", data=data, timeout=120).json()
    except Exception as e:
        log("fileid EXC", repr(e))
        return {"ok": False}


def do_download(chat, title, artist, target=None):
    target = target or f"ytsearch1:{(artist + ' ' + title).strip()}"
    key = ckey(artist, title, target)
    lk = hashlib.md5((str(chat) + "|yl|" + (target or "") + "|" + (title or "")).encode()).hexdigest()[:10]
    if len(RESULTS) > 800:
        RESULTS.pop(next(iter(RESULTS)), None)
    URL_RE_L = re.compile(r'https?://', re.I)
    RESULTS[lk] = [{"title": title or "", "artist": artist or "", "lyrics": "", "dur": 0,
                    "yturl": target if URL_RE_L.match(target or "") else "",
                    "raw": title or "", "_s": 1}]
    mk = {"inline_keyboard": [[{"text": tr(chat, "lyrics_btn"), "callback_data": f"y:{lk}:0"}]]}
    fid = CACHE.get(key)
    if fid:
        call("sendChatAction", chat_id=chat, action="upload_voice")
        r = send_audio_fileid(chat, fid, title, artist, markup=mk)
        log("cache send", chat, r.get("ok"))
        if r.get("ok"):
            return
        CACHE.pop(key, None)
    st = send_text(chat, tr(chat, "downloading"))
    smid = (st.get("result") or {}).get("message_id")
    start_ticker(chat, smid, tr(chat, "downloading"), expect=40)
    # fast path: this runner already has WARP up, so no workflow spin-up
    tried = False
    if _inline_ok():
        tried = True
        try:
            if finish_download(chat, title, artist, target, key, mk, smid, announce=False):
                return
        finally:
            _inline_done()
        _flag_bad_ip()
    if dispatch_download(chat, title, artist, target, lk, smid):
        return
    if not tried and time.time() >= YT_BAD_UNTIL:
        finish_download(chat, title, artist, target, key, mk, smid)
        return
    stop_ticker(chat, smid)
    if smid:
        call("deleteMessage", chat_id=chat, message_id=smid)
    send_text(chat, tr(chat, "failed"))


GH_HDR = None
INLINE_LIMIT = int(os.environ.get("INLINE_DL", "2"))
_DL_N = 0
_DL_LOCK = threading.Lock()
YT_BAD_UNTIL = 0.0
_HEALING = threading.Event()


def _inline_ok():
    global _DL_N
    with _DL_LOCK:
        if (_DL_N >= INLINE_LIMIT or time.time() < YT_BAD_UNTIL
                or not proxy_alive()):
            return False
        _DL_N += 1
        return True


def _inline_done():
    global _DL_N
    with _DL_LOCK:
        _DL_N -= 1


def _flag_bad_ip():
    """poller's long-lived WARP ip got flagged: pause inline, rotate WARP in background"""
    global YT_BAD_UNTIL
    YT_BAD_UNTIL = time.time() + 600

    def work():
        global YT_BAD_UNTIL
        if _HEALING.is_set():
            return
        _HEALING.set()
        try:
            if heal_proxy(3):
                YT_BAD_UNTIL = 0.0
            else:
                YT_BAD_UNTIL = time.time() + 600
        finally:
            _HEALING.clear()

    threading.Thread(target=work, daemon=True).start()


def _gh_hdr():
    global GH_HDR
    if GH_HDR is None:
        GH_HDR = {"Authorization": f"Bearer {GH_TOKEN}",
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "melka"}
    return GH_HDR


def dispatch_download(chat, title, artist, target, lk, smid):
    """run each download on its own runner (own WARP IP) so users never queue"""
    if not GH_TOKEN:
        return False
    payload = {"chat": chat, "title": title, "artist": artist, "target": target,
               "key": lk, "smid": smid or 0}
    try:
        r = requests.post(f"https://api.github.com/repos/{REPO}/dispatches",
                          headers=_gh_hdr(), timeout=20,
                          json={"event_type": "dl", "client_payload": payload})
        log("dispatch dl", r.status_code, lk)
        return r.status_code in (200, 204)
    except Exception as e:
        log("dispatch EXC", repr(e)[:150])
        return False


def finish_download(chat, title, artist, target, key, mk, smid=None, announce=True):
    path = None
    ok = False
    try:
        call("sendChatAction", chat_id=chat, action="upload_voice")
        path = download(target, title, artist)
        log("downloaded", path, os.path.getsize(path))
        r = send_audio(chat, path, title, artist, markup=mk)
        if r.get("ok"):
            ok = True
            try:
                CACHE[key] = r["result"]["audio"]["file_id"]
                save_cache()
            except Exception:
                pass
        elif announce:
            send_text(chat, "❌ " + str(r.get("description", "send failed")))
    except Exception as e:
        log("download EXC", repr(e))
        if announce:
            send_text(chat, tr(chat, "failed"))
            try:
                if chat != OWNER_ID:
                    send_text(OWNER_ID, f"⚠️ Download failed\nfrom: {chat}\ntitle: {title}\nartist: {artist}\ntarget: {str(target)[:140]}\nerr: {str(e)[:280]}")
            except Exception:
                pass
    finally:
        if ok or announce:
            stop_ticker(chat, smid)
        if smid and (ok or announce):
            call("deleteMessage", chat_id=chat, message_id=smid)
        if path:
            try:
                os.remove(path)
            except Exception:
                pass
    return ok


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


def _load_lyrics(chat, it, force=False):
    if force:
        it["lyrics"] = ""
        it["tried"] = False
    if not it.get("lyrics", "").strip() and not it.get("tried"):
        it["tried"] = True
        raw = it.get("raw") or (it.get("title", "") + " " + it.get("artist", "")).strip()
        hit = resolve_lyrics(raw, it.get("artist") or "", it.get("yturl") or "", force,
                             prefer_eth=get_lang(chat) == "am")
        if hit and hit.get("lyrics"):
            it["lyrics"] = hit["lyrics"]
            it["translit"] = bool(hit.get("translit"))
            if not it.get("artist") and hit.get("artist"):
                it["artist"] = hit["artist"]
            if not it.get("title") and hit.get("title"):
                it["title"] = hit["title"]
            log("lyrics", hit.get("src"), "for", repr(it.get("title", ""))[:50])


def _lyrics_text(chat, it):
    title = it.get("title") or "YouTube"
    artist = it.get("artist") or ""
    if norm(artist) == norm(title):
        artist = ""
    header = f"🎵 {title}" + (f" — {artist}" if artist else "")
    body = (it.get("lyrics") or "").strip()
    if body and it.get("translit"):
        body = "🔤 Transliteration\n\n" + body
    body = body or tr(chat, "no_lyrics")
    if not (it.get("lyrics") or "").strip() and it.get("yturl"):
        body += "\n\n▶️ " + it["yturl"]
    maxlen = 4096 - len(header) - 60 - len(SUPPORT)
    if len(body) > maxlen:
        body = body[:maxlen] + "\n…"
    return f"{header}\n\n{body}"


def show_lyrics(chat, key, idx, mid=None, force=False):
    items = RESULTS.get(key, [])
    if idx >= len(items):
        send_text(chat, tr(chat, "expired"))
        return
    it = items[idx]
    if force or (not it.get("lyrics", "").strip() and not it.get("tried")):
        if mid:
            edit_text(chat, mid, tr(chat, "lyr_fetch"))
        start_ticker(chat, mid, tr(chat, "lyr_fetch"), expect=25)
    _load_lyrics(chat, it, force)
    stop_ticker(chat, mid)
    back_page = idx // PER_PAGE
    rows = [[{"text": tr(chat, "download_btn"), "callback_data": f"d:{key}:{idx}"}]]
    if it.get("yturl") and not (it.get("lyrics") or "").strip():
        rows.append([{"text": tr(chat, "yt_btn"), "callback_data": f"r:{key}:{idx}"}])
    rows.append([{"text": tr(chat, "back_btn"), "callback_data": f"p:{key}:{back_page}"}])
    markup = {"inline_keyboard": rows}
    text = _lyrics_text(chat, it)
    r = edit_text(chat, mid, text, markup) if mid else send_text(chat, text, markup)
    if mid and not r.get("ok"):
        send_text(chat, text, markup)


def show_lyrics_box(chat, key, idx, mid=None, force=False, audio_mid=None):
    """standalone lyrics message opened from the 'Get Lyrics' button under an MP3"""
    items = RESULTS.get(key, [])
    if idx >= len(items):
        send_text(chat, tr(chat, "expired"))
        return
    it = items[idx]
    if audio_mid:
        it["audio_mid"] = audio_mid
    if not mid:
        st = send_text(chat, tr(chat, "lyr_fetch"))
        mid = (st.get("result") or {}).get("message_id")
    elif force or (not it.get("lyrics", "").strip() and not it.get("tried")):
        edit_text(chat, mid, tr(chat, "lyr_fetch"))
    if force or (not it.get("lyrics", "").strip() and not it.get("tried")):
        start_ticker(chat, mid, tr(chat, "lyr_fetch"), expect=25)
        _load_lyrics(chat, it, force)
        stop_ticker(chat, mid)
    rows = []
    if it.get("yturl") and not (it.get("lyrics") or "").strip():
        rows.append([{"text": tr(chat, "yt_btn"), "callback_data": f"yr:{key}:{idx}"}])
    markup = {"inline_keyboard": rows} if rows else None
    text = _lyrics_text(chat, it)
    r = edit_text(chat, mid, text, markup) if mid else send_text(chat, text, markup)
    if mid and not r.get("ok"):
        send_text(chat, text, markup)
    if (it.get("lyrics") or "").strip():
        am = audio_mid or it.get("audio_mid")
        if am:
            call("editMessageReplyMarkup", chat_id=chat, message_id=am,
                 reply_markup=json.dumps({"inline_keyboard": []}))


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
    if text.startswith("/start") or text.startswith("/restart"):
        if not get_lang(chat):
            show_lang(chat)
        else:
            show_welcome(chat)
        return
    if text.startswith("/help"):
        show_welcome(chat)
        return
    if not text:
        return
    if not get_lang(chat):
        PENDING_TEXT[chat] = text
        show_lang(chat)
        return
    msg = send_text(chat, tr(chat, "searching"))
    mid = (msg.get("result") or {}).get("message_id")
    start_ticker(chat, mid, tr(chat, "searching"), expect=20)
    items = search_all(text)
    stop_ticker(chat, mid)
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
            old = JOIN_MSG.pop(chat, None)
            delete_msg(chat, mid)
            if old and old != mid:
                delete_msg(chat, old)
            send_text(chat, tr(chat, "joined"))
            if not get_lang(chat):
                show_lang(chat)
            else:
                show_welcome(chat)
        else:
            send_text(chat, tr(chat, "not_joined"))
        return
    if data == "lg":
        show_lang(chat, changed=True, mid=mid)
        return
    if data == "rst":
        PENDING_TEXT.pop(chat, None)
        if not passes(chat):
            delete_msg(chat, mid)
            show_join(chat)
            return
        delete_msg(chat, mid)
        send_text(chat, tr(chat, "restarted"))
        if not get_lang(chat):
            show_lang(chat)
        else:
            show_welcome(chat)
        return
    if not passes(chat):
        show_join(chat)
        return
    if data.startswith("lang:"):
        code = data.split(":", 1)[1]
        if code in ("en", "am", "om"):
            set_lang(chat, code)
            delete_msg(chat, mid)
            pend = PENDING_TEXT.pop(chat, None)
            if pend:
                handle_text(chat, pend)
            else:
                show_welcome(chat)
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
    elif kind == "r":
        show_lyrics(chat, key, idx, mid=mid, force=True)
    elif kind == "y":
        show_lyrics_box(chat, key, idx, mid=None, audio_mid=mid)
    elif kind == "yr":
        show_lyrics_box(chat, key, idx, mid=mid, force=True)
    elif kind == "d":
        items = RESULTS.get(key, [])
        if idx >= len(items):
            send_text(chat, tr(chat, "expired"))
            return
        it = items[idx]
        target = it.get("yturl") or f"ytsearch1:{(it['artist'] + ' ' + it['title']).strip()}"
        do_download(chat, it["title"], it["artist"], target=target)


def handle_chat_member(cm):
    ch = cm.get("chat") or {}
    uname = (ch.get("username") or "").lower()
    if ch.get("id") != CHANNEL_ID and uname != CHANNEL.lstrip("@").lower():
        return
    user = ((cm.get("new_chat_member") or {}).get("user") or {})
    uid = user.get("id")
    if not uid or user.get("is_bot"):
        return
    old = (cm.get("old_chat_member") or {}).get("status")
    new = (cm.get("new_chat_member") or {}).get("status")
    inside = ("creator", "administrator", "member", "restricted")
    if new in inside and old not in inside:
        log("join event", uid, old, "->", new)
        JOIN_SENT.pop(uid, None)
        delete_msg(uid, JOIN_MSG.pop(uid, None))
        send_text(uid, tr(uid, "joined"))
        if get_lang(uid):
            show_welcome(uid)
        else:
            show_lang(uid)
    elif old in inside and new in ("left", "kicked"):
        log("leave event", uid, old, "->", new)
        markup = {"inline_keyboard": [
            [{"text": tr(uid, "join_btn"), "url": CHANNEL_URL}],
        ]}
        r = send_text(uid, tr(uid, "left"), markup)
        mid = (r.get("result") or {}).get("message_id")
        if mid:
            JOIN_MSG[uid] = mid


def submit(chat, tag, fn, *a):
    """one worker per chat: parallel across users, ordered within a user"""
    with _QLOCK:
        if _RUNNING.get(chat) == tag:
            log("dedupe", chat, tag)
            return
        q = _QUEUES.get(chat)
        if q is not None:
            if any(t == tag for t, _, _ in q):
                log("dedupe", chat, tag)
                return
            if len(q) >= _MAX_QUEUE:
                log("queue full, drop", chat, tag)
                return
            q.append((tag, fn, a))
            return
        _RUNNING[chat] = tag
        _QUEUES[chat] = []
    POOL.submit(_drain, chat, tag, fn, a)


def _drain(chat, tag, fn, a):
    while True:
        try:
            fn(*a)
        except Exception as e:
            log("handle EXC", repr(e))
        with _QLOCK:
            q = _QUEUES.get(chat) or []
            if not q:
                _RUNNING.pop(chat, None)
                _QUEUES.pop(chat, None)
                return
            tag, fn, a = q.pop(0)
            _RUNNING[chat] = tag


def main():
    load_langs()
    load_cache()
    deadline = time.time() + RUN_SECONDS
    offset = 0
    log("start", time.strftime("%H:%M:%S"), "run_seconds", RUN_SECONDS, "users", len(LANGS))
    log("delhook", call("deleteWebhook", drop_pending_updates="false").get("ok"))
    set_commands()
    log("polling")
    while time.time() < deadline:
        try:
            r = requests.get(f"{API}/getUpdates", params={
                "timeout": 50, "offset": offset,
                "allowed_updates": json.dumps(["message", "callback_query", "chat_member"])}, timeout=70).json()
        except Exception as e:
            log("poll EXC", repr(e))
            time.sleep(3)
            continue
        for u in r.get("result", []):
            offset = u["update_id"] + 1
            cm = u.get("chat_member")
            if cm:
                ch = cm.get("chat") or {}
                uid = ((cm.get("new_chat_member") or {}).get("user") or {}).get("id") \
                    or ((cm.get("old_chat_member") or {}).get("user") or {}).get("id")
                if not uid:
                    continue
                if ch.get("id") != CHANNEL_ID and (ch.get("username") or "").lower() != CHANNEL.lstrip("@").lower():
                    continue
                submit(uid, "cm:%s" % cm.get("date"), handle_chat_member, cm)
                continue
            cb = u.get("callback_query")
            msg = (cb or {}).get("message") or u.get("message")
            if not msg:
                continue
            chat = msg["chat"]["id"]
            try:
                if cb:
                    call("answerCallbackQuery", callback_query_id=cb["id"])
                    data = cb.get("data") or ""
                    submit(chat, data, handle_callback, chat, data, msg.get("message_id"))
                else:
                    text = msg.get("text", "")
                    submit(chat, "t:" + hashlib.md5(text.encode()).hexdigest()[:10],
                           handle_text, chat, text)
            except Exception as e:
                log("handle EXC", repr(e))
    log("draining")
    t0 = time.time()
    while time.time() - t0 < 150:
        with _QLOCK:
            if not _RUNNING:
                break
        time.sleep(2)
    POOL.shutdown(wait=False, cancel_futures=True)
    log("done")


if __name__ == "__main__":
    main()
