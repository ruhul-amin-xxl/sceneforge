# SceneForge

<div align="center">

**Sentence-synced explainer videos, rendered in pure Python.**
One scene per narration sentence — the cut lands exactly when the sentence
ends. No browser, no image model, no paid API, no stock footage.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](pyproject.toml)
[![Styles: 9](https://img.shields.io/badge/styles-11-ff2d95.svg)](#styles)
[![Cost: $0](https://img.shields.io/badge/cost-%240-brightgreen.svg)](#why-sceneforge)
[![Tests](https://img.shields.io/badge/tests-21%20passing-brightgreen.svg)](tests/test_sceneforge.py)

[![SceneForge 2.0 showcase](examples/thumbnail.jpg)](examples/sample.mp4)

▶️ **[Watch the showcase](examples/sample.mp4)** — a 50-second video *about
SceneForge, made with SceneForge* (Vox style, voiceover, karaoke captions,
−14.4 LUFS). Vertical version: [`examples/sample-shorts.mp4`](examples/sample-shorts.mp4)
(Gradient Pop, 9:16).

</div>

## Why SceneForge?

Most open-source explainer generators are agent skills that drive headless
Chrome, call paid image/video APIs, or need a cloud sandbox just to render.
SceneForge studied the best of them (see [Inspiration](#inspiration)) and
kept the ideas that matter, in one dependency-light package:

| Feature | SceneForge | Typical explainer skill |
|---|---|---|
| Render engine | Python + Pillow + ffmpeg | Headless Chrome / Remotion / cloud |
| Works offline | ✅ fully | ❌ often needs APIs |
| Cost per video | **$0** | API credits / subscriptions |
| Sentence-synced cuts | ✅ scene ends with the sentence | ⚠️ varies |
| Styles | **11 built in** (below) | 1 style per repo, usually |
| Motion | Eased entrances, transitions, counters, charts | ⚠️ varies |
| Captions | Karaoke word highlight, clean scrim captions (no box) | Burned-in, static |
| Shorts (9:16) + 16:9 + square | ✅ presets | ⚠️ often 16:9 only |
| Loudness | Two-pass loudnorm to −14 LUFS | Manual |
| Music bed | Built-in generated synth pad | Bring your own |
| Thumbnail | Generated in-style, bold display type | Separate tool |
| Script from topic | Offline outline + LLM prompt export | LLM required |
| Tests | ✅ 21 included | Rare |

## Styles

Eleven styles, each with its own palette, gradient, texture and typography.
Every style has a playable example video (about SceneForge, made with that
style) and a gallery thumbnail:

| Style | Look | Example |
|---|---|---|
| **vox** | Paper-collage halftone, yellow highlight headlines, torn-paper strip | [▶ vox.mp4](examples/styles/vox.mp4) |
| **stickman** | Animated stick figure (12 poses) on clean white | [▶ stickman.mp4](examples/styles/stickman.mp4) |
| **minimal** | Editorial serif, calm blue/green, paper grain | [▶ minimal.mp4](examples/styles/minimal.mp4) |
| **darktech** | Neon grid, mono type, glowing accents | [▶ darktech.mp4](examples/styles/darktech.mp4) |
| **whiteboard** | Marker-board frame, red/blue ink, faint grid | [▶ whiteboard.mp4](examples/styles/whiteboard.mp4) |
| **neon** | Cyberpunk glow, scanlines, starfield, horizon bloom | [▶ neon.mp4](examples/styles/neon.mp4) |
| **newspaper** | Broadsheet columns, rules, serif display, halftone corner | [▶ newspaper.mp4](examples/styles/newspaper.mp4) |
| **gradientpop** | Sunset gradient, confetti shapes, bold pop type | [▶ gradientpop.mp4](examples/styles/gradientpop.mp4) |
| **neonpop** | Neon × Gradient Pop mix: cyberpunk glow, scanlines + starfield over a sunset gradient with confetti | [▶ neonpop.mp4](examples/styles/neonpop.mp4) |

<div align="center">

<a href="examples/styles/vox.mp4"><img src="examples/gallery/vox.jpg" width="320" alt="Vox"></a>
<a href="examples/styles/stickman.mp4"><img src="examples/gallery/stickman.jpg" width="320" alt="Stickman"></a>
<a href="examples/styles/minimal.mp4"><img src="examples/gallery/minimal.jpg" width="320" alt="Minimal"></a>
<a href="examples/styles/darktech.mp4"><img src="examples/gallery/darktech.jpg" width="320" alt="Dark Tech"></a>
<a href="examples/styles/whiteboard.mp4"><img src="examples/gallery/whiteboard.jpg" width="320" alt="Whiteboard"></a>
<a href="examples/styles/neon.mp4"><img src="examples/gallery/neon.jpg" width="320" alt="Neon"></a>
<a href="examples/styles/newspaper.mp4"><img src="examples/gallery/newspaper.jpg" width="320" alt="Newspaper"></a>
<a href="examples/styles/gradientpop.mp4"><img src="examples/gallery/gradientpop.jpg" width="320" alt="Gradient Pop"></a>
<a href="examples/styles/neonpop.mp4"><img src="examples/gallery/neonpop.jpg" width="320" alt="Neon Pop"></a>

*Click a style to watch its example video.*

</div>

Scene types are inferred from each sentence — `title`, `stat` (animated
counter in a progress ring), `comparison` (sliding VS cards), `list`
(checklist cards with self-drawing checkmarks), `chart` (animated bars or
self-drawing line), `quote` (quote card + attribution), `stickman`
(12 poses: point, think, idea, shrug, celebrate, explain, walk, wave,
jump, run, facepalm, bow), `headline` — or set explicitly in JSON.
Scenes hand over with `fade`, `wipe`, `slide` or `cut` transitions that
never stretch a sentence, and every frame carries a chapter chip
(`03 / 09`) and a progress bar.

## Cinema scenes (v3)

Beauty first: a real subject in the frame, cinematic light, restrained
palette, left-aligned editorial typography, thin leader-line labels.
New `cinema` (documentary) and `cosmos` styles, plus scene kinds
`iso` (isometric cutaway room), `layers` (cutaway cable with light
pulses), `globe` (rotating shaded globe, route arc, pins), `scale`
(towers vs a human silhouette), `timeline`, `donut`, `ranking` and
`flow`. Frames render at 2x and downscale (supersampling) for smooth
edges, hand over with `zoom`/`whip` transitions, and
`sceneforge check script.json` runs readability QA in 16:9 and 9:16
before you render.

```bash
sceneforge check examples/cinema-showcase.json --style cinema
sceneforge render examples/cinema-showcase.json --style cinema \
    --preset 1080p --transition zoom
```

## Quickstart

Requirements: Python 3.9+, ffmpeg. Optional: `edge-tts` for free neural
voiceover.

```bash
pip install sceneforge            # or: pip install .
pip install "sceneforge[tts]"     # optional voiceover

# Script file -> video with voiceover
sceneforge render script.txt --style vox --preset 1080p --tts --thumbnail

# JSON script (full control per scene) -> Shorts, slide transitions
sceneforge render examples/sceneforge-showcase.json --style neon \
    --preset shorts --tts --transition slide

# Topic -> offline outline script -> video
sceneforge render --topic "why the sky is blue" --style darktech --out sky.mp4

# Want an LLM-written script? Print a ready-to-paste prompt
sceneforge prompt "the history of money" --minutes 8

# Thumbnail only
sceneforge thumbnail "INSIDE THE VAULT" --style cinema --subtitle "seven seconds"

# List styles
sceneforge styles
```

Bring your own voiceover instead of TTS: `--audio voiceover.mp3`.
No audio at all also works — scenes are timed by word count and the
generated music bed carries the video.

## Script format

Plain text (one scene per sentence):

```text
# Inside the Vault
Seven seconds inside the vault room, and nobody saw a thing.
The signal crossed the whole planet in milliseconds.
```

Or JSON for per-scene control:

```json
{"title": "Inside the Vault",
 "scenes": [
   {"text": "Seven seconds inside the vault room.",
    "headline": "SEVEN SECONDS IN ROOM B", "kind": "iso",
    "data": {"labels": ["Vault door", "Desk lamp"]}},
   {"text": "It sold an estimated 60 million copies.",
    "kind": "stat", "data": {"stat": "60M COPIES"}},
   {"text": "Views grew every week.", "kind": "chart",
    "data": {"chart": "line", "values": [3, 7, 12, 21],
             "labels": ["W1", "W2", "W3", "W4"]}}]}
```

The showcase script that produced the sample videos above is
[`examples/sceneforge-showcase.json`](examples/sceneforge-showcase.json);
the cinema showcase lives in
[`examples/cinema-showcase.json`](examples/cinema-showcase.json) with its
rendered video [`examples/cinema-showcase.mp4`](examples/cinema-showcase.mp4).

## Python API

```python
from sceneforge import parse_script, render_video, make_thumbnail

title, scenes = parse_script(open("script.json").read())
render_video(scenes, "out.mp4", style_name="neon", preset="shorts",
             transition="wipe")
make_thumbnail(title, "neon").save("thumb.jpg")
```

## How it works

1. **Parse** — script → scenes, one per sentence, kind inferred.
2. **Time** — with TTS, each sentence is synthesized separately and its
   measured duration drives the cut (plus a 0.18s breath). No dead air,
   no scene outliving its sentence.
3. **Draw** — every frame is original Pillow code: gradient + texture
   backgrounds (halftone, grid, newsprint, confetti, scanlines), soft
   shadows, rounded cards, eased entrances (slide / fade / pop / bounce),
   animated counters, bar + line charts, a 12-pose stick figure, and
   karaoke captions as clean text over a soft bottom scrim. Backgrounds and cards are cached,
   so rendering runs several times faster than real time.
4. **Assemble** — frames pipe into ffmpeg; voice + generated synth pad are
   compressed and two-pass loudnormed to −14 LUFS (YouTube standard).

## Inspiration

Feature ideas were studied from these open-source projects (all code here
is original; no code or assets were copied):

- [doorlessai/explainer-video](https://github.com/doorlessai/explainer-video)
  — many channel styles in code, captions, loudness targets
- [doorlessai/stickman-video-director](https://github.com/doorlessai/stickman-video-director)
  — stickman scenes, poses, faceless-channel workflow
- [Alisa0808/vox-director](https://github.com/Alisa0808/vox-director) and
  [CK42BB/vox-explainer-skill](https://github.com/CK42BB/vox-explainer-skill)
  — topic-to-Vox-video pipeline
- [sirioberati/YouTube-AI-Motion-Graphics](https://github.com/sirioberati/YouTube-AI-Motion-Graphics)
  — charts/diagrams synced to voice
- [BubbleBrainBB/BB-Video](https://github.com/BubbleBrainBB/BB-Video) and
  [iart-ai/explainer-video-skills](https://github.com/iart-ai/explainer-video-skills)
  — multi-style packs, storyboard-first flow
- [charlie947/motion-graphics-skills](https://github.com/charlie947/motion-graphics-skills)
  — "every frame is code" philosophy

## Roadmap

- [ ] Word-level caption timing from TTS word boundaries
- [ ] Code-typing scene kind
- [ ] Style packs as JSON (bring your own palette)
- [ ] Batch render queue for daily uploads

## License

MIT — see [LICENSE](LICENSE). Changes: [CHANGELOG.md](CHANGELOG.md).


## Watch the style examples

Playable inline:

https://github.com/user-attachments/assets/02dbf681-a714-47fb-a4cf-6788d36faa19

https://github.com/user-attachments/assets/cba7c255-4f08-4538-b1fa-77dbe949a165

https://github.com/user-attachments/assets/3fa1ea54-9358-44c4-b582-6888963daab7

https://github.com/user-attachments/assets/b30ade2e-6fa1-4317-8807-d49ee3a31537

https://github.com/user-attachments/assets/2be354b6-729c-4696-9e2f-2383db98a23f

https://github.com/user-attachments/assets/fa2447ce-f7eb-4689-a92d-7db20297ec05

https://github.com/user-attachments/assets/6275e6bf-af64-44b4-bc45-d79a5ba06338

https://github.com/user-attachments/assets/9844f325-f609-41d2-a0ca-8caeddfb9432

https://github.com/user-attachments/assets/cae3fbb4-9008-4297-a4de-1ed3095cd88e

https://github.com/user-attachments/assets/cddf5c81-0dab-478b-98ec-20073613d83a
