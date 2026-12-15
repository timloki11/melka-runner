import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bot

url = "https://youtu.be/IcchYWg28LQ"
t0 = time.time()
p = bot.download(url, "Mela Mela Remix", "Kassmasse")
print("downloaded", p, os.path.getsize(p), "in", round(time.time() - t0), "s")

from faster_whisper import WhisperModel
t1 = time.time()
m = WhisperModel("small", device="cpu", compute_type="int8")
print("model loaded in", round(time.time() - t1), "s")
t2 = time.time()
segs, info = m.transcribe(p, language="am", beam_size=1, vad_filter=True)
out = []
for s in segs:
    out.append(s.text.strip())
txt = "\n".join(out)
print("transcribed in", round(time.time() - t2), "s | chars", len(txt))
print("----")
print(txt[:1500])
