import os, sys, traceback
os.environ.setdefault("TG", "0:test")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import bot
    p = bot.download("ytsearch1:teddy afro tewodros")
    print("GOT", p, os.path.getsize(p))
except Exception:
    traceback.print_exc()
    raise SystemExit(1)
