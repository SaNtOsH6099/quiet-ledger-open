"""V2 builder: real clips + stills, sentence-synced captions, creative cuts/transitions."""
import os, subprocess, json, math, shutil
from gtts import gTTS

ROOT = os.path.dirname(__file__)
CLIPS = os.path.join(ROOT, "clips")
IMGS = os.path.join(ROOT, "images")
ASSETS = os.path.join(ROOT, "assets")
WORK = os.path.join(ROOT, "v2_work")
os.makedirs(WORK, exist_ok=True)
FONT = os.path.join(ROOT, "fonts", "PTSerif-Bold.ttf")
def ffpath(p):
    return p.replace("\\", "/").replace("C:", "C\\:")
FPS = 30
W, H = 1080, 1920

SENTENCES = [
    "Nine expert hikers.",
    "One tent, cut open from the inside.",
    "No one knows why they ran.",
    "February 1959. The Northern Urals.",
    "Nine students climbed into a storm at minus thirty.",
    "Searchers found the camp twenty-six days later.",
    "Boots left behind. A meal unfinished.",
    "Bare footprints leading into the trees, then gone.",
    "Two bodies at a Siberian pine.",
    "Three on the slope.",
    "Four in a ravine, under four metres of snow.",
    "The report called it a compelling natural force.",
    "In 2021, scientists modelled a small snow slab.",
    "It broke nine hours after the tent was cut.",
    "Science explains the injuries.",
    "It still doesn't explain why they ran.",
]
# source, motion, particle, opacity, transition-in
SHOTS = [
    ("archival_tent.jpg", "push",  "snow",   0.65, "fadewhite"),
    ("archival_tent.jpg", "whip",  "snow",   0.55, "fade"),
    ("case_file.jpg",     "pull",  "dust",   0.30, "fadewhite"),
    ("clips/snow.mp4",    "clip_zoom", "snow", 0.80, "wipeleft"),
    ("clips/snow.mp4",    "clip_zoom", "snow", 0.85, "slideup"),
    ("clips/forest.mp4",  "clip_pan", "snow", 0.70, "fade"),
    ("images/archival_tent.jpg", "tilt", "none", 0.0, "fadewhite"),
    ("images/footprints.jpg", "push_slow", "snow", 0.50, "wipeleft"),
    ("images/pines_1.jpg", "pull", "embers", 0.75, "fade"),
    ("images/pines_3.jpg", "pan_left", "snow", 0.60, "slideup"),
    ("clips/lake.mp4",    "clip_pan", "snow", 0.65, "fadewhite"),
    ("images/case_file.jpg", "push", "none", 0.0, "fade"),
    ("images/snowy_forest.jpg", "rotate", "snow", 0.55, "radial"),
    ("clips/crystals.mp4", "clip_zoom", "snow", 0.85, "fade"),
    ("images/memorial.jpg", "pull", "snow", 0.40, "fade"),
    ("images/fog_forest.jpg", "tilt", "snow", 0.45, "fadewhite"),
]

def ffprobe_dur(path):
    return float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", path]).decode().strip())

def run(cmd, desc=""):
    p = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise RuntimeError(desc + "\n" + p.stderr.decode("utf-8", "replace")[-1500:])
    return p

# ---------------------------------------------------------------- narration
print("generating sentence narration...", flush=True)
audio_files, durations = [], []
for i, sent in enumerate(SENTENCES, 1):
    mp3 = os.path.join(WORK, f"voice_{i:02d}.mp3")
    gTTS(sent, lang="en", tld="co.uk").save(mp3)
    audio_files.append(mp3)
    durations.append(ffprobe_dur(mp3))

gaps = [0.30]*len(SENTENCES)
for j in (3, 5, 8, 11, 14):
    gaps[j] = 0.62
# build mixed narration with exact delays
cmd = ["ffmpeg", "-y"]
for f in audio_files: cmd += ["-i", f]
parts, filt = [], []
t = 0.0
for i, d in enumerate(durations):
    filt.append(f"[{i}:a]adelay={int(t*1000)}|{int(t*1000)},volume=2.0[a{i}]")
    parts.append(f"[a{i}]")
    t += d + gaps[i]
filt.append("".join(parts) + f"amix=inputs={len(audio_files)}:duration=longest:normalize=0,alimiter=limit=0.95[narr]")
cmd += ["-filter_complex", ";".join(filt), "-map", "[narr]", "-t", f"{t:.2f}",
        os.path.join(WORK, "voice.wav")]
run(cmd, "narration mix")
print("total duration", round(t, 2), flush=True)

# ambient: very low wind + drone, ducked under voice
run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anoisesrc=color=pink:amplitude=0.5:duration=60",
     "-af", "lowpass=f=420,volume=0.05", "-t", f"{t:.2f}", os.path.join(WORK, "wind.wav")], "wind")
run(["ffmpeg", "-y", "-f", "lavfi", "-i", "sine=frequency=50:duration=60",
     "-af", "volume=0.022,tremolo=f=0.9:d=0.3", "-t", f"{t:.2f}", os.path.join(WORK, "drone.wav")], "drone")
run(["ffmpeg", "-y", "-i", os.path.join(WORK, "voice.wav"),
     "-i", os.path.join(WORK, "wind.wav"), "-i", os.path.join(WORK, "drone.wav"),
     "-filter_complex", "[0:a]volume=1.0[n];[1:a]volume=0.35[w];[2:a]volume=0.45[d];"
                        "[n][w][d]amix=inputs=3:duration=longest:normalize=0[mix]",
     "-map", "[mix]", "-t", f"{t:.2f}", os.path.join(WORK, "final_audio.wav")], "final audio")

# ---------------------------------------------------------------- segments
print("rendering segments...", flush=True)
parts_files = []
for i, sent in enumerate(SENTENCES):
    src_name, motion, part, pop, trans = SHOTS[i]
    dur = durations[i] + gaps[i]
    src = src_name if src_name.startswith("clips/") else os.path.join(IMGS, os.path.basename(src_name))
    if not os.path.exists(src):
        src = os.path.join(IMGS, "snowy_forest.jpg")
        motion = "push"
    cap = os.path.join(WORK, f"cap_{i:02d}.txt")
    words = sent.split(" ")
    lines, cur = [], ""
    for w in words:
        if len(cur) + len(w) + 1 <= 34:
            cur = (cur + " " + w).strip()
        else:
            lines.append(cur); cur = w
    if cur: lines.append(cur)
    open(cap, "w", encoding="utf-8").write("\n".join(lines))

    zbase = 1.0
    if motion == "push":
        z = f"min(zoom+0.0016,1.32)"; x = "(iw-ow)/2"; y = "(ih-oh)/2"
    elif motion == "push_slow":
        z = f"min(zoom+0.0008,1.18)"; x = "(iw-ow)/2"; y = "(ih-oh)/2"
    elif motion == "pull":
        z = "max(zoom-0.0012,1.0)"; x = "(iw-ow)/2"; y = "(ih-oh)/2"
    elif motion == "whip":
        z = "min(zoom+0.0022,1.4)"; x = "(iw-ow)*(0.85-0.7*on/30)"; y = "(ih-oh)/2"
    elif motion == "tilt":
        z = "1.12"; x = "(iw-ow)/2"; y = "(ih-oh)*(0.75-0.5*on/30)"
    elif motion == "pan_left":
        z = "1.14"; x = "(iw-ow)*(0.85-0.7*on/30)"; y = "(ih-oh)/2"
    elif motion == "rotate":
        z = "min(zoom+0.001,1.2)"; x = "(iw-ow)/2"; y = "(ih-oh)/2"
    elif motion == "clip_pan":
        z = "1.12+0.06*sin(on/30*1.2)"; x = "(iw-ow)*(0.62+0.25*sin(on/30*0.7))"; y = "(ih-oh)/2"
    elif motion == "clip_zoom":
        z = "min(1.05+on/30*0.004,1.3)"; x = "(iw-ow)/2"; y = "(ih-oh)/2"
    else:
        z = "1.08"; x = "(iw-ow)/2"; y = "(ih-oh)/2"

    if os.path.basename(src).endswith((".mp4", ".webm", ".mpg")):
        pre = f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}"
    else:
        pre = f"scale={W*2}:{H*2}:force_original_aspect_ratio=increase,crop={W*2}:{H*2}"
    if motion == "rotate":
        pre += ",rotate=0.025*sin(t*0.9)"
    zoom = (f"zoompan=z='{z}':x='{x}':y='{y}':d=1:s={W}x{H}:fps={FPS}")

    grade = ("eq=contrast=1.24:brightness=-0.015:saturation=0.86:gamma=0.96,"
             "unsharp=5:5:0.9:5:5:0.25,vignette=PI/5.5,noise=alls=5:allf=t+u")
    if src_name.startswith("clips/") or motion in ("push", "pull", "whip", "tilt", "pan_left", "rotate"):
        grade = "eq=contrast=1.18:brightness=-0.01:saturation=0.82:gamma=0.97," + grade

    cap_filter = (f"drawtext=fontfile='{ffpath(FONT)}':textfile='{ffpath(cap)}':fontcolor=white@0.97:"
                  f"fontsize=42:shadowcolor=black@0.9:shadowx=3:shadowy=3:"
                  f"x=(w-text_w)/2:y=h*0.71:line_spacing=6")

    fc = f"[0:v]{pre},{zoom},{grade},{cap_filter},format=yuv420p[v]"
    cmd = ["ffmpeg", "-y"]
    if src_name.startswith("clips/") or os.path.basename(src).endswith((".mp4", ".webm", ".mpg")):
        cmd += ["-i", src]
    else:
        cmd += ["-loop", "1", "-i", src]
    if part != "none" and pop > 0:
        pf = os.path.join(ASSETS, "particles_snow.mp4" if part == "snow" else "particles_embers.mp4")
        cmd += ["-stream_loop", "-1", "-i", pf]
        fc = (f"[1:v]scale={W}:{H},setpts=PTS*{'0.75' if part=='snow' else '1.0'},"
              f"colorkey=black:0.12:0.02,colorchannelmixer=aa={pop}[p];"
              f"[0:v]{pre},{zoom},{grade}[b];[b][p]overlay=0:0:format=auto:shortest=1,"
              f"{cap_filter},format=yuv420p[v]")
    cmd += ["-filter_complex", fc, "-map", "[v]", "-t", f"{dur:.3f}",
            "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
            "-an", os.path.join(WORK, f"seg_{i:02d}.mp4")]
    run(cmd, f"segment {i}")
    parts_files.append(os.path.join(WORK, f"seg_{i:02d}.mp4"))
    print("  segment", i, round(dur, 2), "s", flush=True)

# ---------------------------------------------------------------- assemble with transitions
print("assembling with transitions...", flush=True)
T = 0.14
transitions = [SHOTS[i][4] for i in range(1, len(SENTENCES))]
cmd = ["ffmpeg", "-y"]
for f in parts_files: cmd += ["-i", f]
audio_idx = len(parts_files)
cmd += ["-i", os.path.join(WORK, "final_audio.wav")]
durs = [durations[i] + gaps[i] for i in range(len(SENTENCES))]
prev = "[0:v]"
offset = durs[0] - T
labels = []
for i in range(1, len(parts_files)):
    out = f"[v{i}]"
    labels.append(f"{prev}[{i}:v]xfade=transition={transitions[i-1]}:duration={T}:offset={offset:.3f}{out}")
    prev = out
    offset += durs[i] - T
filt = ";".join(labels)
cmd += ["-filter_complex", filt, "-map", prev, "-map", f"{audio_idx}:a",
        "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest", os.path.join(ROOT, "output_v2.mp4")]
run(cmd, "assembly")
print("DONE", os.path.join(ROOT, "output_v2.mp4"), os.path.getsize(os.path.join(ROOT, "output_v2.mp4")))
