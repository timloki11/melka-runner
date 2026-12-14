import os, sys, time
os.environ.setdefault("TG", "0:test")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bot

h = bot.resolve_lyrics("Samuel Tesfamichael Yekebere", "", "https://youtu.be/yvUEyMfnlio")
print("SRC:", (h or {}).get("src"), "len", len((h or {}).get("lyrics") or ""))
if h:
    for line in h["lyrics"].splitlines():
        print("L:", line)

h2 = bot.resolve_lyrics("Aster Abebe - Samuelin Enka", "", "https://youtu.be/xxxx")
print("AUTO2:", (h2 or {}).get("src"), len((h2 or {}).get("lyrics") or ""))
