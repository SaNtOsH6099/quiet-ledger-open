import os, math, random, subprocess, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(__file__)
IMG = os.path.join(HERE, "images")
AUD = os.path.join(HERE, "audio")
OUT = os.path.join(HERE, "output.mp4")
W, H, FPS, DUR = 1080, 1920, 30, 55.0
NF = int(DUR * FPS)
FONT = os.path.join(os.path.dirname(__file__), "fonts", "PTSerif-Bold.ttf")
FONT2 = FONT

random.seed(1959)
np.random.seed(1959)

# ---------------------------------------------------------------- assets
def load_photo(name, overscan=1.18):
    im = Image.open(os.path.join(IMG, name)).convert("RGB")
    target = W / H
    w, h = im.size
    if w / h > target:
        nw = int(h * target); im = im.crop(((w - nw)//2, 0, (w + nw)//2, h))
    else:
        nh = int(w / target); im = im.crop((0, (h - nh)//2, w, (h + nh)//2))
    return im.resize((int(W*overscan), int(H*overscan)), Image.Resampling.LANCZOS)

def make_layers(im):
    bg = im.filter(ImageFilter.GaussianBlur(3.0))
    fg = im.copy().convert("RGBA")
    a = np.asarray(im.convert("L"), dtype=np.float32)
    mask = np.clip((a - 150.0) / 85.0, 0.0, 1.0) * 0.75
    fg.putalpha(Image.fromarray((mask*255).astype(np.uint8), "L"))
    return bg, im, fg

PHOTOS = {}
for n in ["archival_tent.jpg", "case_file.jpg", "pines_3.jpg", "pines_1.jpg",
          "footprints.jpg", "snowy_forest.jpg", "fog_forest.jpg", "memorial.jpg", "map.png"]:
    p = os.path.join(IMG, n)
    if os.path.exists(p):
        im = load_photo(n)
        PHOTOS[n] = make_layers(im)

BW, BH = int(W*1.18), int(H*1.18)

def crop_layer(layer, zoom, dx, dy):
    cw, ch = BW/zoom, BH/zoom
    cx = (BW-cw)/2 + dx; cy = (BH-ch)/2 + dy
    return layer.transform((W,H), Image.Transform.EXTENT,
                           (cx,cy,cx+cw,cy+ch), Image.Resampling.BICUBIC)

# ---------------------------------------------------------------- grade
_vy, _vx = np.mgrid[0:H, 0:W].astype(np.float32)
_cx, _cy = W/2.0, H/2.0
_vig = 1.0 - 0.55*np.clip((((_vx-_cx)/_cx)**2 + ((_vy-_cy)/_cy)**2) / 1.9, 0, 1)
_vig = _vig.astype(np.float32)
GRAINS = []
for _ in range(8):
    g = np.random.randint(0, 255, (H//3, W//3), dtype=np.uint8)
    GRAINS.append(np.asarray(Image.fromarray(g, "L").resize((W, H), Image.Resampling.BILINEAR), dtype=np.float32) - 128.0)

def grade(arr, warm=0.0, strength=1.0):
    a = arr.astype(np.float32)
    a[:,:,0] *= 0.94 + warm*0.30
    a[:,:,1] *= 0.99 + warm*0.06
    a[:,:,2] *= 1.09 - warm*0.18
    a *= (0.86 + 0.22*np.clip(a/255.0,0,1))
    a *= _vig[...,None]
    return np.clip(a, 0, 255).astype(np.uint8)

def grain(a, idx, strength=1.0):
    g = GRAINS[idx % len(GRAINS)]
    return np.clip(a.astype(np.float32) + g[..., None]*strength, 0, 255).astype(np.uint8)

# ---------------------------------------------------------------- particles
def make_particles(kind, count, seed):
    rnd = random.Random(seed)
    out = []
    for _ in range(count):
        if kind == "snow":
            out.append(dict(x=rnd.uniform(0,W), y=rnd.uniform(0,H), r=rnd.uniform(1.2,4.5),
                            sp=rnd.uniform(45,190), dr=rnd.uniform(-35,35), a=rnd.uniform(90,220), ph=rnd.uniform(0,6.28)))
        elif kind == "embers":
            out.append(dict(x=rnd.uniform(W*0.32,W*0.68), y=rnd.uniform(H*0.45,H), r=rnd.uniform(1.0,2.8),
                            sp=rnd.uniform(30,110), dr=rnd.uniform(-14,14), a=rnd.uniform(120,255), ph=rnd.uniform(0,6.28)))
        else:
            out.append(dict(x=rnd.uniform(0,W), y=rnd.uniform(0,H), r=rnd.uniform(0.8,2.6),
                            sp=rnd.uniform(3,18), dr=rnd.uniform(-8,8), a=rnd.uniform(40,120), ph=rnd.uniform(0,6.28)))
    return out

def draw_particles(base, parts, t, kind):
    layer = Image.new("RGBA", (W,H), (0,0,0,0))
    d = ImageDraw.Draw(layer)
    for p in parts:
        y = (p["y"] + (t * p["sp"] * (1 if kind != "embers" else -1))) % H
        x = (p["x"] + math.sin(t*0.7 + p["ph"])*p["dr"]*1.6 + t*p["dr"]*0.12) % W
        a = int(p["a"] * (0.7 + 0.3*math.sin(t*2 + p["ph"])))
        r = p["r"]
        if kind == "embers":
            col = (255, 150, 70, a)
        elif kind == "dust":
            col = (200, 205, 210, a)
        else:
            col = (235, 244, 255, a)
        d.ellipse((x-r, y-r, x+r, y+r), fill=col)
    return Image.alpha_composite(base.convert("RGBA"), layer).convert("RGB")

# ---------------------------------------------------------------- text
def text_layer(lines, size, pos="center", spacing=1.25):
    lay = Image.new("RGBA", (W,H), (0,0,0,0))
    d = ImageDraw.Draw(lay)
    maxw = int(W*0.80)
    def wrap(text, font):
        words = text.split(" ")
        out, cur = [], ""
        for w in words:
            test = (cur + " " + w).strip()
            if d.textbbox((0,0), test, font=font)[2] <= maxw or not cur:
                cur = test
            else:
                out.append(cur); cur = w
        if cur: out.append(cur)
        return out
    entries = []
    for i, ln in enumerate(lines):
        f = ImageFont.truetype(FONT, size if i==0 else int(size*0.62))
        for w in wrap(ln, f):
            entries.append((w, f, d.textbbox((0,0), w, font=f)[3]))
    total = sum(h for _,_,h in entries)*spacing
    y = H*0.72 if pos=="lower" else (H*0.5 if pos=="center" else H*0.20)
    y -= total/2
    for ln, f, hh in entries:
        bb = d.textbbox((0,0), ln, font=f)
        x = (W-(bb[2]-bb[0]))/2
        d.text((x+2,y+2), ln, font=f, fill=(0,0,0,190))
        d.text((x,y), ln, font=f, fill=(238,244,250,255))
        y += hh*spacing
    return lay

SHOTS = [
 dict(a=0.00,b=3.60, kind="photo", asset="archival_tent.jpg", z0=1.16,z1=1.34,
      shift=(0,-4), fgshift=(16,0), part="snow", npart=110, warm=0.0,
      text=["NINE HIKERS. ONE TENT."], tsize=58, tpos="upper"),
 dict(a=3.60,b=8.10, kind="photo", asset="case_file.jpg", z0=1.02,z1=1.10,
      shift=(0,-10), fgshift=(2,0), part="dust", npart=45, warm=0.10,
      text=["CUT FROM THE INSIDE"], tsize=56, tpos="center"),
 dict(a=8.10,b=12.20, kind="photo", asset="pines_3.jpg", z0=1.00,z1=1.08,
      shift=(-12,0), fgshift=(22,-3), part="snow", npart=90, warm=0.0,
      text=["KHOLAT SYAKHL", "MOUNTAIN OF THE DEAD"], tsize=58, tpos="lower"),
 dict(a=12.20,b=17.09, kind="photo", asset="snowy_forest.jpg", z0=1.04,z1=1.14,
      shift=(14,0), fgshift=(-20,2), part="snow", npart=140, warm=0.0,
      text=["1–2 FEBRUARY 1959"], tsize=52, tpos="center"),
 dict(a=17.09,b=22.00, kind="photo", asset="archival_tent.jpg", z0=1.00,z1=1.14,
      shift=(6,0), fgshift=(18,0), part="snow", npart=70, warm=0.04,
      text=["BOOTS LEFT BEHIND.", "A MEAL UNFINISHED."], tsize=46, tpos="lower"),
 dict(a=22.00,b=29.06, kind="photo", asset="footprints.jpg", z0=1.02,z1=1.22,
      shift=(0,8), fgshift=(0,26), part="snow", npart=100, warm=0.0,
      text=["BARE FOOTPRINTS.", "INTO THE TREES."], tsize=50, tpos="lower"),
 dict(a=29.06,b=33.20, kind="photo", asset="pines_1.jpg", z0=1.02,z1=1.10,
      shift=(-6,0), fgshift=(14,0), part="embers", npart=34, warm=0.55,
      text=["TWO WERE FOUND AT THE PINE"], tsize=46, tpos="lower"),
 dict(a=33.20,b=37.62, kind="photo", asset="fog_forest.jpg", z0=1.00,z1=1.10,
      shift=(0,-14), fgshift=(0,-24), part="snow", npart=60, warm=0.0,
      text=["FOUR MORE —", "UNDER FOUR METRES OF SNOW"], tsize=48, tpos="center"),
 dict(a=37.62,b=43.00, kind="photo", asset="case_file.jpg", z0=1.06,z1=1.02,
      shift=(10,0), fgshift=(0,0), part="dust", npart=40, warm=0.10,
      text=["A COMPELLING NATURAL FORCE"], tsize=50, tpos="center"),
 dict(a=43.00,b=49.42, kind="diagram", text=["A SMALL SLAB. A NINE-HOUR DELAY."], tsize=50, tpos="center"),
 dict(a=49.42,b=53.20, kind="photo", asset="memorial.jpg", z0=1.12,z1=1.00,
      shift=(0,4), fgshift=(-6,0), part="snow", npart=50, warm=0.0,
      text=[], tsize=40, tpos="center"),
 dict(a=53.20,b=55.00, kind="end", text=["DYATLOV PASS, 1959", "SOURCES: BBC  ·  NATURE  ·  ICRF"], tsize=52, tpos="center"),
]

for s in SHOTS:
    s["txt"] = text_layer(s["text"], int(s["tsize"]*0.78), s["tpos"])
    if s["kind"] == "photo":
        s["parts"] = make_particles(s["part"], s["npart"], int(s["a"]*100))
        s["layers"] = PHOTOS.get(s["asset"])

def render_photo(s, local, dur):
    p = max(0.0, min(1.0, local/dur))
    e = p*p*(3-2*p)
    bg, mid, fg = s["layers"]
    zoom = s["z0"] + (s["z1"]-s["z0"])*e
    dxb = s["shift"][0]*e*1.0; dyb = s["shift"][1]*e*1.0
    dxm = s["shift"][0]*e*0.35; dym = s["shift"][1]*e*0.35
    dxf = s["fgshift"][0]*e; dyf = s["fgshift"][1]*e
    b = crop_layer(bg, zoom-0.02, dxb, dyb)
    m = crop_layer(mid, zoom, dxm, dym)
    f = crop_layer(fg, zoom+0.01, dxf, dyf)
    out = Image.alpha_composite(b.convert("RGBA"), m.convert("RGBA"))
    out = Image.alpha_composite(out, f)
    arr = grade(np.asarray(out.convert("RGB")), warm=s["warm"])
    arr = draw_particles(Image.fromarray(arr), s["parts"], local, s["part"])
    arr = grain(np.asarray(arr), int(local*FPS), strength=0.16)
    im = Image.fromarray(arr).convert("RGBA")
    if s["text"]:
        fade = min(1.0, local/0.55, (dur-local)/0.5)
        if fade > 0:
            t = s["txt"].copy()
            t.putalpha(t.getchannel("A").point(lambda v: int(v*fade)))
            im = Image.alpha_composite(im, t)
    return im.convert("RGB")

def render_diagram(s, local, dur):
    p = max(0.0, min(1.0, local/dur))
    im = Image.new("RGB", (W,H), (6,14,28))
    d = ImageDraw.Draw(im)
    # sky gradient
    for y in range(0, H, 8):
        v = int(10 + 26*(y/H))
        d.rectangle((0,y,W,y+8), fill=(6,18+v//2,32+v))
    # mountain silhouette
    pts=[(0,1180),(180,1020),(340,1090),(540,880),(760,980),(930,830),(1080,950),(1080,1920),(0,1920)]
    d.polygon(pts, fill=(10,26,44))
    # cross-section slab
    cy = 1290
    d.polygon([(90,cy+130),(W-90,cy+130),(W-90,cy+40),(90,cy+40)], fill=(64,104,140))
    d.polygon([(90,cy+40),(W-90,cy+40),(W-90,cy+10),(90,cy+10)], fill=(150,190,215))
    d.polygon([(90,cy+10),(W-90,cy+10),(W-90,cy-50),(90,cy-50)], fill=(206,228,240))
    # wind streaks
    for i in range(26):
        x = (i*97 + local*260) % (W+300) - 150
        y = 720 + (i*53)%420
        ln = 90 + (i*17)%120
        d.line((x,y,x+ln,y-14), fill=(52,88,116), width=2)
    # fracture line grows
    fp = min(1.0, p*2.4)
    ex = 90 + int((W-180)*fp)
    d.line((90,cy+38,ex,cy+38), fill=(255,176,92), width=6)
    if fp > 0.75:
        d.ellipse((ex-9,cy+29,ex+9,cy+47), outline=(255,196,120), width=3)
    # accumulation
    add = int(60*p)
    d.polygon([(W-290,cy-50),(W-90,cy-50),(W-90,cy-50-add),(W-290,cy-10-add)], fill=(228,240,248))
    # caption
    lay = s["txt"].copy()
    fade = min(1.0, local/0.6, (dur-local)/0.5)
    lay.putalpha(lay.getchannel("A").point(lambda v:int(v*fade)))
    im = Image.alpha_composite(im.convert("RGBA"), lay).convert("RGB")
    return Image.fromarray(grade(np.asarray(im)))

def render_end(s, local, dur):
    p = max(0.0,min(1.0,local/dur))
    im = Image.new("RGB",(W,H),(4,8,16))
    lay = s["txt"].copy()
    fade = min(1.0,local/0.4,(dur-local)/0.35)
    lay.putalpha(lay.getchannel("A").point(lambda v:int(v*fade)))
    im = Image.alpha_composite(im.convert("RGBA"),lay).convert("RGB")
    return im

def render_shot(i, local):
    s = SHOTS[i]
    dur = s["b"]-s["a"]
    if s["kind"] == "photo": return render_photo(s, local, dur)
    if s["kind"] == "diagram": return render_diagram(s, local, dur)
    return render_end(s, local, dur)

# ---------------------------------------------------------------- assemble audio
def build_audio():
    meta = json.load(open(os.path.join(AUD,"segments.json"),encoding="utf-8"))
    cmd = ["ffmpeg","-y"]
    for m in meta: cmd += ["-i", m["file"]]
    parts=[]; filt=[]
    for i,m in enumerate(meta):
        delay = int(m["delay"]*1000)
        filt.append(f"[{i}:a]adelay={delay}|{delay}[a{i}]")
        parts.append(f"[a{i}]")
    filt.append("".join(parts)+f"amix=inputs={len(meta)}:duration=longest:normalize=0[narr]")
    cmd += ["-filter_complex",";".join(filt),"-map","[narr]","-ar","48000","-ac","2",os.path.join(AUD,"narration.wav")]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    subprocess.run(["ffmpeg","-y","-f","lavfi","-i","anoisesrc=color=pink:amplitude=0.5:duration=55",
                    "-af","lowpass=f=650,volume=0.16","-ar","48000","-ac","2",os.path.join(AUD,"wind.wav")],
                   check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    subprocess.run(["ffmpeg","-y","-f","lavfi","-i","sine=frequency=48:duration=55",
                    "-af","volume=0.045,tremolo=f=0.8:d=0.4","-ar","48000","-ac","2",os.path.join(AUD,"drone.wav")],
                   check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    subprocess.run(["ffmpeg","-y","-i",os.path.join(AUD,"narration.wav"),
                    "-i",os.path.join(AUD,"wind.wav"),"-i",os.path.join(AUD,"drone.wav"),
                    "-filter_complex","[0:a]volume=1.15[n];[1:a]volume=0.55[w];[2:a]volume=0.7[d];[n][w][d]amix=inputs=3:duration=longest:normalize=0[mix]",
                    "-map","[mix]","-t","55","-ar","48000","-ac","2",os.path.join(AUD,"final.wav")],
                   check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

# ---------------------------------------------------------------- main
def main():
    meta = json.load(open(os.path.join(AUD,"segments.json"),encoding="utf-8"))
    # assign delays from measured durations
    t=0.0
    m2=[]
    for m in meta:
        m["delay"]=t; m2.append(m); t += m["duration"]+0.35
    json.dump(m2,open(os.path.join(AUD,"segments.json"),"w",encoding="utf-8"),indent=2)
    build_audio()

    cmd = ["ffmpeg","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
           "-i",os.path.join(AUD,"final.wav"),
           "-c:v","libx264","-preset","fast","-crf","20","-pix_fmt","yuv420p",
           "-c:a","aac","-b:a","192k","-shortest", OUT]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    FADE = 6
    for fi in range(NF):
        t = fi/FPS
        idx = 0
        for i,s in enumerate(SHOTS):
            if s["a"] <= t < s["b"]: idx=i; break
        else: idx=len(SHOTS)-1
        s = SHOTS[idx]
        local = t - s["a"]
        frame = render_shot(idx, local)
        # crossfade at shot start
        if idx > 0 and local < FADE/FPS and s["kind"]!="end":
            prev = SHOTS[idx-1]
            pl = (prev["b"]-prev["a"]) - (FADE/FPS - local)
            f0 = render_shot(idx-1, max(0,pl))
            k = local/(FADE/FPS)
            frame = Image.blend(f0, frame, k)
        # flashes
        if fi < 2:
            frame = Image.blend(frame, Image.new("RGB",(W,H),(210,224,240)), 0.75)
        if abs(t-33.30) < 1/FPS:
            frame = Image.blend(frame, Image.new("RGB",(W,H),(230,238,248)), 0.55)
        if t > DUR-0.35:
            k=(DUR-t)/0.35
            frame = Image.blend(Image.new("RGB",(W,H),(0,0,0)), frame, max(0,k))
        proc.stdin.write(frame.tobytes())
        if fi % 150 == 0: print("frame", fi, "/", NF, flush=True)
    proc.stdin.close()
    proc.wait()
    print("video saved", OUT, os.path.getsize(OUT) if os.path.exists(OUT) else "MISSING")

if __name__ == "__main__":
    main()
