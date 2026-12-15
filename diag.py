import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bot

p = None
for attempt in range(4):
    for url in ("https://youtu.be/IcchYWg28LQ", "https://youtu.be/yg7e72M5jlU"):
        try:
            t0 = time.time()
            p = bot.download(url, "Mela Mela", "Kassmasse")
            print("downloaded", url, p, os.path.getsize(p), "in", round(time.time() - t0), "s")
            break
        except Exception as e:
            print("attempt", attempt, url, "fail", repr(e)[:160])
    if p:
        break
    bot.heal_proxy()
    time.sleep(10)
if not p:
    print("DOWNLOAD FAILED")
    sys.exit(1)

from faster_whisper import WhisperModel
import subprocess, wave, numpy as np
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", p, "-ar", "16000", "-ac", "1", "/tmp/a.wav"], check=True)
with wave.open("/tmp/a.wav") as w:
    audio = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768.0
t1 = time.time()
m = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=4)
print("model loaded in", round(time.time() - t1), "s")
t2 = time.time()
segs, info = m.transcribe(audio, language="am", beam_size=1, vad_filter=True)
out = [s.text.strip() for s in segs]
txt = "\n".join([x for x in out if x])
print("transcribed in", round(time.time() - t2), "s | chars", len(txt))
print("---- BEGIN")
print(txt[:2000])
print("---- END")
