import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bot

for raw, artist in (("Teddy Afro", ""), ("Teddy Afro Fiyorina", "Teddy Afro"), ("Fiyorina", "Teddy Afro")):
    for pe in (False, True):
        hit = bot.resolve_lyrics(raw, artist, "", False, prefer_eth=pe)
        if not hit:
            print(repr(raw), artist, "pe", pe, "-> None")
            continue
        lyr = hit.get("lyrics") or ""
        print(repr(raw), artist, "pe", pe, "->", hit.get("src"), hit.get("title"), "|",
              hit.get("artist"), "| eth", round(bot.eth_ratio(lyr), 2), "translit", hit.get("translit"))
        print("   ", lyr[:160].replace("\n", " / "))
