# Dyatlov Pass — 9:16 short documentary

A 55-second vertical documentary about the 1959 Dyatlov Pass incident, built from
public-domain archival evidence, freely licensed photography, procedural parallax,
particles, and a generated ambient soundtrack.

## Output
- `output.mp4` — 1080×1920, 30 fps, ~55 s, H.264 + AAC

## Files
- `script.md` — narration, beat sheet, fact-check, sources
- `scenes.md` — shot-by-shot plan (asset, motion, particles, text, sound for every shot)
- `narration.txt` — final narration
- `audio/` — narration segments, mixed soundtrack
- `images/` — downloaded source photography
- `render_video.py` — the full animation + encode pipeline
- `test_frames.py` / `testframes/` — one QC frame per shot
- `qc.py` — checks the final MP4 and extracts review frames

## Re-render
```
python build_audio_segments.py
python render_video.py
```
Requires Python 3.12, Pillow, numpy, gTTS, FFmpeg on PATH.

## Image credits / licenses
| File | Source | License |
|---|---|---|
| `archival_tent.jpg` | Wikimedia Commons, "Dyatlov Pass incident 02" (Soviet investigators, 1959) | Public domain |
| `case_file.jpg` | Wikimedia Commons, "Dyatlov.Volume 1.Page 384" | Public domain |
| `memorial.jpg` | Wikimedia Commons, tomb at Mikhailovskoe Cemetery (D. Nikishin) | Public domain |
| `pines_3.jpg`, `pines_1.jpg` | Wikimedia Commons, "Snow on pines in Tuntorp" (W.carter) | CC BY-SA 4.0 |
| `footprints.jpg` | Wikimedia Commons, "Footprints in snow in Vermont" | CC BY-SA 4.0 |
| `snowy_forest.jpg`, `fog_forest.jpg` | Wikimedia Commons (Unsplash, Emily Morter) | CC0 |
| `map.png` | Wikimedia Commons (Merikanto) | CC BY-SA 4.0 |

Scientific diagram in shot 10 is drawn procedurally; no external image used.

## Factual basis
See `script.md`. Key sources: BBC News, Gaume & Puzrin (2021, *Communications Earth &
Environment*), the Russian Investigative Committee, Wikipedia.

**Note:** the exact reason the hikers left the tent half-dressed remains unexplained;
the film says so explicitly rather than presenting the avalanche model as settled fact.
