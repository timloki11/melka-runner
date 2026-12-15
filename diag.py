import os, sys, json, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bot

RAW = "Kassmasse Feat. Protoje - መላ መላ | Mela Mela Remix (Visualizer) — Meedo Records"
print("strip_noise:", repr(bot.strip_noise(RAW)))
print("variants:", bot.variants(RAW, "Meedo Records"))

print("\n=== LRCLIB")
for q in bot.variants(RAW, "Meedo Records")[:4]:
    hits = bot.lrclib_query(q)
    print("  q=", q, "->", len(hits), [h.get("title") for h in hits[:3]])
print("  artist_tracks('Kassmasse'):", len(bot.artist_tracks("Kassmasse", "Kassmasse")))
for it in bot.artist_tracks("Kassmasse", "Kassmasse")[:5]:
    print("    ", it.get("title"), "|", it.get("artist"))

print("\n=== lyrics videos")
for vid in ("lf9RqfVNuAg", "9-2PwwlnA3k", "lIp_zRqqBek", "yg7e72M5jlU"):
    u = "https://youtu.be/" + vid
    d = bot._yt_json(u, True, True)
    if not d:
        print(" ", vid, "NO DATA")
        continue
    desc = (d.get("description") or "")
    cmts = d.get("comments") or []
    texts = [(c.get("text") or "") for c in cmts]
    expect = bot.eth_count(" ".join([d.get("title") or "", desc] + texts)) >= 30
    print(" ", vid, "|", (d.get("title") or "")[:60], "| dur", d.get("duration"))
    print("     desc len", len(desc), "eth", bot.eth_count(desc), "expect", expect,
          "lyrics_like", bot._lyrics_like(desc, expect))
    lines = [l for l in desc.splitlines() if l.strip()]
    print("     desc lines", len(lines), "avg", (sum(len(l) for l in lines) // max(1, len(lines))))
    for l in lines[:6]:
        print("       |", l[:80])
    passed = 0
    for c in cmts:
        t = (c.get("text") or "").strip()
        if bot._lyrics_like(t, expect):
            passed += 1
            if passed == 1:
                print("     COMMENT HIT len", len(t), "lines", len(t.splitlines()))
                print("       ", t[:240].replace("\n", " / "))
    print("     comment hits:", passed, "of", len(cmts))
