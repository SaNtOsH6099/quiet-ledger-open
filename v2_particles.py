"""High-quality looping particle overlays (black background, screen-blendable).
Generates 4-second 540x960 loops at 30fps: snow (3 depth layers + streaks) and embers.
"""
import os, math, random, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(__file__)
OUT = os.path.join(ROOT, "assets")
os.makedirs(OUT, exist_ok=True)
W, H, FPS, FRAMES = 540, 960, 30, 120
rnd = random.Random(2026)


def sprite(radius, blur, color):
    s = int(radius * 6) + 8
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = s // 2
    d.ellipse((c-radius, c-radius, c+radius, c+radius), fill=color)
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    return im


def make_snow():
    far = [dict(x=rnd.uniform(0, W), y=rnd.uniform(0, H), r=rnd.uniform(0.7, 1.5),
                sp=rnd.uniform(18, 55), dr=rnd.uniform(-8, 8), a=rnd.randint(55, 110),
                ph=rnd.uniform(0, 6.28)) for _ in range(90)]
    mid = [dict(x=rnd.uniform(0, W), y=rnd.uniform(0, H), r=rnd.uniform(1.6, 3.4),
                sp=rnd.uniform(60, 150), dr=rnd.uniform(-18, 18), a=rnd.randint(110, 190),
                ph=rnd.uniform(0, 6.28)) for _ in range(48)]
    near = [dict(x=rnd.uniform(0, W), y=rnd.uniform(0, H), r=rnd.uniform(6, 15),
                 sp=rnd.uniform(150, 300), dr=rnd.uniform(-30, 30), a=rnd.randint(12, 38),
                 ph=rnd.uniform(0, 6.28)) for _ in range(16)]
    streaks = [dict(x=rnd.uniform(0, W), y=rnd.uniform(0, H), ln=rnd.uniform(24, 80),
                    sp=rnd.uniform(180, 360), a=rnd.randint(35, 85)) for _ in range(14)]
    sprites = {}
    groups = [("far", far, (205, 225, 245)), ("mid", mid, (228, 240, 252)),
              ("near", near, (235, 245, 255))]
    tmp = []
    for fi in range(FRAMES):
        t = fi/FPS
        im = Image.new("RGB", (W, H), (0, 0, 0))
        d = ImageDraw.Draw(im)
        for s in streaks:
            y = (s["y"] + t*s["sp"]) % H
            x = (s["x"] - t*45) % W
            d.line((x, y, x-s["ln"]*0.35, y+s["ln"]*0.18), fill=(s["a"]//3, s["a"]//2, s["a"]), width=1)
        im = im.convert("RGBA")
        for gname, group, color in groups:
            for p in group:
                y = (p["y"] + t*p["sp"]) % H
                x = (p["x"] + math.sin(t*0.6+p["ph"])*abs(p["dr"]) + t*p["dr"]*0.35) % W
                key = (gname, round(p["r"], 1))
                if key not in sprites:
                    blur = 0 if gname == "far" else (0.8 if gname == "mid" else 5.5)
                    sprites[key] = sprite(p["r"], blur, color+(p["a"],))
                a = p["a"] if gname == "far" else int(p["a"]*(0.8+0.2*math.sin(t*3+p["ph"])))
                sp = sprites[key].copy()
                sp.putalpha(sp.getchannel("A").point(lambda v, mul=a/p["a"]: int(v*mul)))
                im.alpha_composite(sp, (int(x-sp.width/2), int(y-sp.height/2)))
        tmp.append(im.convert("RGB"))
    return tmp


def make_embers():
    parts = [dict(x=rnd.uniform(W*0.25, W*0.75), y=rnd.uniform(0, H),
                  r=rnd.uniform(1.2, 3.2), sp=rnd.uniform(35, 120),
                  dr=rnd.uniform(-22, 22), a=rnd.randint(120, 255), ph=rnd.uniform(0, 6.28))
             for _ in range(70)]
    glow = sprite(6, 3.2, (255, 150, 60, 180))
    tmp = []
    for fi in range(FRAMES):
        t = fi/FPS
        im = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        d = ImageDraw.Draw(im)
        for p in parts:
            y = (p["y"] - t*p["sp"]) % H
            x = (p["x"] + math.sin(t*1.1+p["ph"])*abs(p["dr"])) % W
            flick = int(p["a"]*(0.65+0.35*math.sin(t*7+p["ph"])))
            d.line((x, y+8, x, y+2), fill=(flick//3, flick//6, 0), width=2)
            g = glow.copy()
            g.putalpha(g.getchannel("A").point(lambda v, m=flick/255.0: int(v*m)))
            im.alpha_composite(g, (int(x-g.width/2), int(y-g.height/2)))
        tmp.append(im.convert("RGB"))
    return tmp


def encode(frames, name):
    raw = os.path.join(OUT, name + "_raw")
    os.makedirs(raw, exist_ok=True)
    for i, f in enumerate(frames):
        f.save(os.path.join(raw, f"{i:04d}.png"))
    out = os.path.join(OUT, name + ".mp4")
    cmd = ["ffmpeg", "-y", "-framerate", str(FPS), "-i", os.path.join(raw, "%04d.png"),
           "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
           "-t", str(FRAMES/FPS), out]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    print("saved", out, os.path.getsize(out))

encode(make_snow(), "particles_snow")
encode(make_embers(), "particles_embers")
