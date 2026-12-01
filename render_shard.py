"""Render one shard of frames for the GitHub Actions matrix build."""
import os, sys, subprocess
import render_fast as r

shard = int(sys.argv[1]) if len(sys.argv) > 1 else 0
SHARDS = 20
PER = (r.NF + SHARDS - 1) // SHARDS
start, end = shard*PER, min((shard+1)*PER, r.NF)

os.makedirs("segments", exist_ok=True)
out = f"segments/segment_{shard}.mp4"
cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
       "-s", f"{r.W}x{r.H}", "-r", str(r.FPS), "-i", "-",
       "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
       "-an", out]
p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
for fi in range(start, end):
    p.stdin.write(r.render_frame(fi).tobytes())
p.stdin.close()
p.wait()
print("shard", shard, "frames", start, end, "saved", out, os.path.getsize(out))
