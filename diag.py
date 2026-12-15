import os, sys, json, re, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bot

RAW = os.environ.get("RAW") or "Kassmasse Feat. Protoje - መላ መላ | Mela Mela Remix (Visualizer) — Meedo Records"
print("RAW:", RAW)
print("strip_noise:", repr(bot.strip_noise(RAW)))
print("variants:", bot.variants(RAW, "Meedo Records"))
print("sim(title,title):", bot.sim(RAW, RAW))

print("\n=== yt_search exact title")
cands = bot.yt_search(RAW, 8)
for t, v in cands:
    print("  ", v, t)

url = ""
if cands:
    url = "https://youtu.be/" + cands[0][1]
print("picked:", url, bot.sim(RAW, cands[0][0]) if cands else "")

print("\n=== comments of picked video")
d = bot._yt_json(url, True, True)
if not d:
    print("  no data")
else:
    print("  title:", d.get("title"))
    print("  uploader:", d.get("uploader"), "| dur", d.get("duration"))
    print("  desc len:", len(d.get("description") or ""))
    comments = d.get("comments") or []
    print("  comments:", len(comments))
    texts = [(c.get("text") or "") for c in comments]
    expect = bot.eth_count(" ".join([RAW] + texts)) >= 30
    print("  expect_eth:", expect)
    for i, c in enumerate(comments[:15]):
        t = (c.get("text") or "").strip()
        lines = [l for l in t.splitlines() if l.strip()]
        avg = (sum(len(l) for l in lines) / len(lines)) if lines else 0
        eth = bot.eth_count(t)
        low = t.lower()
        why = []
        if len(t) < (110 if expect else 150):
            why.append("short")
        for b in ("http://", "https://", "t.me/", "instagram", "whatsapp", "@"):
            if b in low:
                why.append("link:" + b)
        for b in bot.SPAM:
            if b in low:
                why.append("spam:" + b)
        if len(lines) < 8:
            why.append("lines<8(%d)" % len(lines))
        if avg > 42:
            why.append("avg%.0f" % avg)
        if expect and eth < len(t) * 0.45:
            why.append("eth%.0f%%" % (100 * eth / max(1, len(t))))
        ok = bot._lyrics_like(t, expect)
        print("   #%d len=%d lines=%d eth=%d likes=%s ok=%s %s" %
              (i, len(t), len(lines), eth, (c.get("like_count") or 0), ok, ",".join(why)))
        if ok:
            print("      >>", t[:200].replace("\n", " / "))
    print("  desc lyrics-like:", bot._lyrics_like(d.get("description") or "", expect))

print("\n=== yt_lyrics(picked)")
hit = bot.yt_lyrics(url)
print("  hit:", bool(hit), len(hit["lyrics"]) if hit else 0)

print("\n=== yt_lyrics_search(title only)")
for q in ("Kassmasse መላ መላ lyrics", "Kassmasse Mela Mela lyrics", "ካስማሰ መላ መላ ግጥም"):
    print(" query:", q)
    for t, v in bot.yt_search(q, 5):
        print("   ", v, t)
