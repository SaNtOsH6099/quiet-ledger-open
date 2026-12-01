import os, subprocess, json, sys

HERE = os.path.dirname(__file__)
VID = os.path.join(HERE, "output.mp4")
REV = os.path.join(HERE, "review")
os.makedirs(REV, exist_ok=True)

if not os.path.exists(VID):
    print("output.mp4 not found"); sys.exit(1)

info = subprocess.check_output([
    "ffprobe","-v","error","-show_entries",
    "format=duration,size:stream=codec_name,width,height,r_frame_rate,codec_type",
    "-of","json", VID
]).decode()
data = json.loads(info)
print(json.dumps(data, indent=2))

for t in [0.5, 5.0, 10.0, 18.0, 25.0, 31.0, 35.0, 40.0, 46.0, 51.0, 54.0]:
    out = os.path.join(REV, f"t{int(t):02d}.png")
    subprocess.run(["ffmpeg","-y","-ss",str(t),"-i",VID,"-frames:v","1",out],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("frame", t, os.path.getsize(out) if os.path.exists(out) else "MISSING")
