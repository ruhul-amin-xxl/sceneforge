# SceneForge

**Sentence-synced explainer videos, rendered in pure Python.**
One scene per narration sentence — the cut lands exactly when the sentence
ends. No browser, no image model, no paid API, no stock footage.

![Sample thumbnail](examples/thumbnail.jpg)

▶️ Sample render: [`examples/sample.mp4`](examples/sample.mp4) (35s, Vox style,
real voiceover, karaoke captions, −14.6 LUFS)

## Why SceneForge?

Most open-source explainer generators are agent skills that drive headless
Chrome, call paid image/video APIs, or need a cloud sandbox just to render.
SceneForge studied the best of them (see [Inspiration](#inspiration)) and
kept the ideas that matter, in one dependency-light package:

| Feature | SceneForge | Typical explainer skill |
|---|---|---|
| Render engine | Python + Pillow + ffmpeg | Headless Chrome / Remotion / cloud |
| Works offline | ✅ fully | ❌ often needs APIs |
| Cost per video | $0 | API credits / subscriptions |
| Sentence-synced cuts | ✅ scene ends with the sentence | ⚠️ varies |
| Styles | 5 built in (below) | 1 style per repo, usually |
| Captions | Karaoke word highlight, bottom-anchored | Burned-in, static |
| Shorts (9:16) + 16:9 + square | ✅ presets | ⚠️ often 16:9 only |
| Loudness | Two-pass loudnorm to −14 LUFS | Manual |
| Music bed | Built-in generated synth pad | Bring your own |
| Thumbnail | Generated in-style | Separate tool |
| Script from topic | Offline outline + LLM prompt export | LLM required |
| Tests | ✅ included | Rare |

## Styles

- **vox** — paper-collage halftone, yellow highlight headlines, red accents
- **stickman** — animated stick figure (point, think, shrug, celebrate,
  explain, wave) on clean white
- **minimal** — editorial serif, calm blue/green
- **darktech** — neon grid, mono type, glowing accents
- **whiteboard** — marker-board frame, red/blue ink

Scene types are inferred from each sentence — `stat` (big number),
`comparison` (VS panels), `list` (numbered reveal), `chart` (animated bars),
`quote`, `stickman`, `headline` — or set explicitly in JSON.

## Quickstart

Requirements: Python 3.9+, ffmpeg. Optional: `edge-tts` for free neural
voiceover.

```bash
pip install sceneforge            # or: pip install .
pip install "sceneforge[tts]"     # optional voiceover

# Script file -> video with voiceover
sceneforge render script.txt --style vox --preset 1080p --tts --thumbnail

# JSON script (full control per scene) -> Shorts
sceneforge render examples/gta6-no-pc.json --style stickman --preset shorts --tts

# Topic -> offline outline script -> video
sceneforge render --topic "why the sky is blue" --style darktech --out sky.mp4

# Want an LLM-written script? Print a ready-to-paste prompt
sceneforge prompt "the history of money" --minutes 8

# Thumbnail only
sceneforge thumbnail "GTA 6 HAS NO PC VERSION" --style vox --subtitle "the honest truth"
```

Bring your own voiceover instead of TTS: `--audio voiceover.mp3`.
No audio at all also works — scenes are timed by word count and the
generated music bed carries the video.

## Script format

Plain text (one scene per sentence):

```text
# Why GTA 6 Has No PC Version Yet
GTA 6 launched on consoles first, and PC players are still waiting.
It sold an estimated 60 million copies in just twenty one days.
```

Or JSON for per-scene control:

```json
{"title": "Why GTA 6 Has No PC Version Yet",
 "scenes": [
   {"text": "Console vs PC is a business decision.",
    "headline": "WHY CONSOLES FIRST", "kind": "comparison",
    "data": {"left": "CONSOLE FIRST", "right": "PC LATER"}},
   {"text": "Unofficial builds run at 20 to 40 fps.",
    "kind": "stat", "data": {"stat": "20-40 FPS"}}]}
```

## Python API

```python
from sceneforge import parse_script, render_video, make_thumbnail

title, scenes = parse_script(open("script.json").read())
render_video(scenes, "out.mp4", style_name="vox", preset="shorts")
make_thumbnail(title, "vox").save("thumb.jpg")
```

## How it works

1. **Parse** — script → scenes, one per sentence, kind inferred.
2. **Time** — with TTS, each sentence is synthesized separately and its
   measured duration drives the cut (plus a 0.18s breath). No dead air,
   no scene outliving its sentence.
3. **Draw** — every frame is original Pillow code: halftone textures,
   animated stick figure, growing VS panels, bar charts, karaoke captions.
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
- [ ] More scene kinds: timeline, map pins, code typing
- [ ] Style packs as JSON (bring your own palette)
- [ ] Batch render queue for daily uploads

## License

MIT — see [LICENSE](LICENSE).
