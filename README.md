# Dyatlov Pass — 9:16 short documentary (v2)

Final deliverable: **`output.mp4`** — 1080×1920, 30 fps, ~58 s, H.264 + AAC.

## What changed in v2
- Real licensed video clips mixed with archival stills (not just zooms on photos)
- 16 sentence-synced caption cards with drop shadows; the full script is on screen
- Narration re-mixed louder with ambient ducked underneath
- Varied motion recipes: push, pull, whip, tilt, pan, rotate, clip pans/zooms
- Real transitions between shots: fade, fade-white, wipe-left, slide-up, radial
- Higher-quality particles: three depth layers of soft snowflakes, wind streaks,
  out-of-focus bokeh flakes, and glowing embers
- Punchier grade with unsharp masking and subtle grain (no haze layer)

## Files kept (nothing else)
- `output.mp4` — final video
- `v2_build.py` — rebuilds the entire v2 video from sources
- `v2_particles.py` — regenerates the high-quality particle loops
- `clips/` — four normalized licensed video clips used by the edit
- `assets/` — particle loop videos
- `images/` — archival and location stills
- `fonts/PTSerif-Bold.ttf` — bundled cross-platform caption font (SIL OFL)
- `script.md`, `scenes.md` — script, fact-check, original shot plan
- `.github/workflows/` — render + scheduled cleanup workflows
- `cleanup_artifacts.py` — remote artifact/run expiry

## Rebuild
```
python v2_particles.py   # only if particle loops need regenerating
python v2_build.py       # regenerates everything, writes output_v2.mp4
```
Requires Python 3.12 + Pillow, numpy, gTTS, and FFmpeg on PATH.

## Sources / licenses
- Archival tent + investigation file: Wikimedia Commons, public domain
- Memorial: Wikimedia Commons, public domain
- Snow pines / footprints: Wikimedia Commons, CC BY-SA 4.0
- Snowy forest / fog forest: Wikimedia Commons (Unsplash), CC0
- Video clips: Wikimedia Commons — Snowfall, Snow crystals / winter forest,
  Walk in a winter forest, Lake Okanagan winter (CC BY / CC BY-SA / CC0)
- Font: PT Serif Bold, SIL Open Font License

Factual sources: BBC News, Gaume & Puzrin 2021 (*Communications Earth & Environment*),
Russian Investigative Committee. The unresolved reason the hikers fled is stated
explicitly rather than presented as solved.
