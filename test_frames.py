import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import render_video as r

out = os.path.join(os.path.dirname(__file__), "testframes")
os.makedirs(out, exist_ok=True)
for i, s in enumerate(r.SHOTS, 1):
    frame = r.render_shot(i-1, min(1.0, (s["b"]-s["a"])*0.45))
    frame.save(os.path.join(out, f"shot_{i:02d}.png"))
    print("ok", i, s["kind"])
print("done")
