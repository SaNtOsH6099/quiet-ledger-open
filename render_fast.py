import os, sys, json, math, random, time, subprocess
import numpy as np
import cv2

sys.path.insert(0, os.path.dirname(__file__))
import render_video as base

W, H, FPS, DUR = base.W, base.H, base.FPS, base.DUR
NF = int(DUR * FPS)
HERE = os.path.dirname(__file__)
AUD = base.AUD
OUT = os.path.join(HERE, "output.mp4")

SHOTS = base.SHOTS
GRID_Y, GRID_X = np.mgrid[0:H, 0:W].astype(np.float32)
CX, CY = W/2.0, H/2.0

# ------------------------------------------------------------------ prepare
def prepare(s):
    if s["kind"] != "photo":
        return None
    bg_i, mid_i, fg_i = s["layers"]
    warm = s["warm"]
    def bake(im):
        a = np.asarray(im).astype(np.float32)
        a[:, :, 0] *= 0.94 + warm*0.30
        a[:, :, 1] *= 0.99 + warm*0.06
        a[:, :, 2] *= 1.09 - warm*0.18
        a *= (0.86 + 0.22*np.clip(a/255.0, 0, 1))
        vig = cv2.resize(base._vig, (im.size[0], im.size[1]))
        a *= vig[..., None]
        return np.clip(a, 0, 255).astype(np.uint8)
    bg = bake(bg_i)
    mid = bake(mid_i)
    fg = np.array(fg_i.convert("RGB"))
    fg_a = np.array(fg_i.getchannel("A")).astype(np.float32)
    lum = np.asarray(mid_i.convert("L"), dtype=np.float32)
    mid_a = np.clip((lum - 55.0) / 115.0, 0, 1) * 255.0
    fg_a = np.clip(fg_a / 255.0 * 0.85, 0, 1)
    mid_a = mid_a.astype(np.float32) / 255.0
    # text crop
    txt = np.array(s["txt"])
    ta = txt[:, :, 3]
    ys, xs = np.nonzero(ta)
    box = None
    if len(xs):
        box = (xs.min(), ys.min(), xs.max()+1, ys.max()+1)
    return dict(bg=bg, mid=mid, mid_a=mid_a, fg=fg, fg_a=fg_a,
                txt=txt[:, :, :3].copy(), txt_a=ta.astype(np.float32)/255.0, box=box)

PRE = {i: prepare(s) for i, s in enumerate(SHOTS)}

# pre-baked grain frames (uint8, centred around 128)
GRAIN = []
rng = np.random.default_rng(1959)
for _ in range(10):
    GRAIN.append(rng.integers(0, 256, (H, W, 3), dtype=np.uint8))

# particles copied from base
for s in SHOTS:
    if s["kind"] == "photo" and "parts" not in s:
        s["parts"] = base.make_particles(s["part"], s["npart"], int(s["a"]*100))


def remap_arr(src, zoom, dx, dy):
    mx = CX + (GRID_X - CX)/zoom + dx
    my = CY + (GRID_Y - CY)/zoom + dy
    return cv2.remap(src, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                     borderValue=(8, 16, 28))


def draw_particles_fast(out, s, t):
    kind = s["part"]
    for p in s["parts"]:
        y = int((p["y"] + t*p["sp"]*(1 if kind != "embers" else -1)) % H)
        x = int((p["x"] + math.sin(t*0.7 + p["ph"])*p["dr"]*1.6 + t*p["dr"]*0.12) % W)
        r = int(max(1, p["r"]))
        if kind == "embers":
            col = (70, 150, 255)
        elif kind == "dust":
            col = (205, 205, 200)
        else:
            col = (255, 244, 230)
        cv2.circle(out, (x, y), r, col, -1, cv2.LINE_AA)
    return out


def render_fast_photo(i, local):
    s = SHOTS[i]
    p = PRE[i]
    dur = s["b"] - s["a"]
    t = max(0.0, min(1.0, local/dur))
    e = t*t*(3-2*t)
    zoom = s["z0"] + (s["z1"]-s["z0"])*e
    dxb, dyb = s["shift"][0]*e, s["shift"][1]*e
    dxm, dym = s["shift"][0]*e*0.35, s["shift"][1]*e*0.35
    dxf, dyf = s["fgshift"][0]*e, s["fgshift"][1]*e
    bg = remap_arr(p["bg"], zoom-0.02, dxb, dyb)
    mid = remap_arr(p["mid"], zoom, dxm, dym)
    ma = remap_arr((p["mid_a"]*255).astype(np.uint8), zoom, dxm, dym).astype(np.float32)/255.0
    fg = remap_arr(p["fg"], zoom+0.01, dxf, dyf)
    fa = remap_arr((p["fg_a"]*255).astype(np.uint8), zoom+0.01, dxf, dyf).astype(np.float32)/255.0
    ma = ma[..., None]; fa = fa[..., None]
    out = bg*(1-ma) + mid*ma
    out = out*(1-fa) + fg*fa
    out = np.clip(out, 0, 255).astype(np.uint8)
    out = draw_particles_fast(out, s, local)
    out = cv2.addWeighted(out, 1.0, GRAIN[int(local*FPS) % len(GRAIN)], 0.05, 0)
    # text (only bounding box)
    if p["box"] is not None:
        fade = min(1.0, local/0.55, (dur-local)/0.5)
        if fade > 0:
            x0,y0,x1,y1 = p["box"]
            a = (p["txt_a"][y0:y1, x0:x1] * fade)[..., None]
            tcol = p["txt"][y0:y1, x0:x1]
            reg = out[y0:y1, x0:x1].astype(np.float32)
            out[y0:y1, x0:x1] = np.clip(reg*(1-a) + tcol*a, 0, 255).astype(np.uint8)
    return out


def render_shot_fast(i, local):
    s = SHOTS[i]
    if s["kind"] == "photo":
        return render_fast_photo(i, local)
    im = base.render_shot(i, local)
    return np.array(im)[:, :, ::-1].copy()  # RGB -> BGR


def build_audio():
    meta = json.load(open(os.path.join(AUD, "segments.json"), encoding="utf-8"))
    t = 0.0
    for m in meta:
        m["delay"] = t
        t += m["duration"] + 0.35
    json.dump(meta, open(os.path.join(AUD, "segments.json"), "w", encoding="utf-8"), indent=2)
    base.build_audio()


def render_frame(fi):
    t = fi/FPS
    idx = len(SHOTS)-1
    for i, s in enumerate(SHOTS):
        if s["a"] <= t < s["b"]:
            idx = i
            break
    s = SHOTS[idx]
    local = t - s["a"]
    frame = render_shot_fast(idx, local)
    if idx > 0 and local < 6/FPS:
        prev = SHOTS[idx-1]
        pl = (prev["b"]-prev["a"]) - (6/FPS - local)
        f0 = render_shot_fast(idx-1, max(0, pl))
        k = local/(6/FPS)
        frame = cv2.addWeighted(f0, 1-k, frame, k, 0)
    if fi < 2:
        frame = cv2.addWeighted(frame, 0.25, np.full_like(frame, 245), 0.75, 0)
    if abs(t-33.30) < 1/FPS:
        frame = cv2.addWeighted(frame, 0.45, np.full_like(frame, 248), 0.55, 0)
    if t > DUR-0.35:
        k = max(0, (DUR-t)/0.35)
        frame = cv2.addWeighted(np.zeros_like(frame), 1-k, frame, k, 0)
    return frame


def main():
    build_audio()
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", os.path.join(AUD, "final.wav"),
           "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-shortest", OUT]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    start = time.time()
    for fi in range(NF):
        proc.stdin.write(render_frame(fi).tobytes())
        if fi % 150 == 0:
            print("frame", fi, "/", NF, "elapsed", round(time.time()-start, 1), flush=True)
    proc.stdin.close()
    proc.wait()
    print("DONE", OUT, os.path.getsize(OUT) if os.path.exists(OUT) else "MISSING",
          "total", round(time.time()-start, 1), "s")


if __name__ == "__main__":
    main()
