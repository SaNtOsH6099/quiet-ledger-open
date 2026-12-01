import os, json, subprocess
from gtts import gTTS

HERE = os.path.dirname(__file__)
AUD = os.path.join(HERE, "audio")
os.makedirs(AUD, exist_ok=True)

paras = [p.strip() for p in open(os.path.join(HERE, "narration.txt"), encoding="utf-8").read().split("\n\n") if p.strip()]
meta = []
for i, p in enumerate(paras, 1):
    path = os.path.join(AUD, f"seg_{i:02d}.mp3")
    gTTS(p, lang="en", tld="co.uk").save(path)
    dur = float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", path
    ]).decode().strip())
    meta.append({"i": i, "text": p, "file": path, "duration": round(dur, 3)})
    print(i, round(dur, 2), p[:60])

json.dump(meta, open(os.path.join(AUD, "segments.json"), "w", encoding="utf-8"), indent=2)
