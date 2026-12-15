import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bot

p = json.loads(os.environ.get("PAYLOAD") or "{}")
chat = int(p["chat"])
title = p.get("title") or ""
artist = p.get("artist") or ""
target = p.get("target") or ""
key = p.get("key") or ""
smid = int(p.get("smid") or 0)

bot.load_langs()
bot.load_cache()
bot.log("dl start", chat, repr(title)[:60], target[:90])
mk = {"inline_keyboard": [[{"text": bot.tr(chat, "lyrics_btn"),
                           "callback_data": f"y:{key}:0"}]]}
bot.finish_download(chat, title, artist, target, bot.ckey(artist, title, target), mk, smid)
bot.log("dl done")
