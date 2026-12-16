# Changelog

## Unreleased

- **Captions redesigned:** the heavy bottom pill (thick border, yellow
  spoken words, pop highlight) is gone. Captions are now clean semibold
  text over a soft bottom scrim -- spoken words full-strength, upcoming
  words dimmed, active word in the accent colour with a thin sweeping
  underline. Phrases break at clause punctuation.
- **Quieter frame furniture:** chapter counter is plain small type (no
  chip), progress bar is a hairline with no end dot, headlines use a
  semibold editorial weight, kicker/rule colours restrained, background
  stars/blobs/vignette toned down, globe shading smoother.

## 3.0.0 — 2026-12-16

The beauty release. Studying polished explainer output showed the gap
was not features — it was composition: a real subject, cinematic
light, negative space, editorial type. So v3 rebuilds the look.

### Added
- **Cinema scenes:** `iso` isometric cutaway room (vault door, desk
  lamp light cone, figure, evidence markers), `layers` cutaway cable
  with travelling light pulses, `globe` rotating shaded globe with
  route arc and pins, `scale` towers vs human silhouette, `timeline`,
  `donut`, `ranking`, `flow` — all with leader-line labels.
- **2 new styles (11 total):** `cinema` (documentary slate) and
  `cosmos` (flat-vector space). Aliases: `documentary`, `space`.
- **Editorial typography:** left-aligned title-case headlines,
  letterspaced kickers, thin accent rules for cinema scenes.
- **Supersampling:** render at 2x, downscale with Lanczos for smooth
  edges (`--supersample`, default 2).
- **Transitions:** `zoom` and `whip` join fade/wipe/slide/cut.
- **Readability QA:** `sceneforge check script.json` renders settled
  frames in 16:9 + 9:16 and flags missing data / long headlines.
- Cinema showcase example + rendered video.

### Changed
- Neonpop confetti calmed down (less noise, same identity).
- Examples are topic-neutral.

### Tests
- 21 tests (was 18): cinema scenes in both aspects and 3 styles,
  new styles/transitions, QA checker.

## 2.1.0 — 2026-12-15

### Added
- **New mixed style `neonpop` (9 total):** Neon × Gradient Pop —
  cyberpunk glow grid, scanlines, starfield and horizon bloom over a
  sunset violet-to-coral gradient with pop confetti and rings, bold
  display type, yellow karaoke highlight. Aliases: `neon-pop`, `mix`,
  `sunsetneon`. Example video + gallery thumbnail included.

## 2.0.0 — 2026-12-15

The polish release: richer motion, three new styles, and a showcase
video about SceneForge itself, rendered with SceneForge.

### Added
- **3 new styles (8 total):** `neon` (cyberpunk glow, scanlines,
  starfield), `newspaper` (broadsheet columns + serif display),
  `gradientpop` (sunset gradient + confetti). Aliases: `cyberpunk`,
  `news`, `pop`.
- **Richer backgrounds:** diagonal gradients, soft colour blobs,
  vignette, torn-paper strip (vox), horizon bloom (darktech/neon),
  newsprint columns + halftone corner, confetti shapes (gradientpop),
  marker grid (whiteboard). Backgrounds are cached for fast renders.
- **Motion system:** easing library (out, in-out, back-overshoot,
  bounce), staggered slide/fade/pop entrances for headlines, kicker
  pills, cards and list rows; highlight-bar sweep; growing underline.
- **Scene transitions:** `fade`, `wipe`, `slide`, `cut`
  (`--transition` CLI flag, `transition=` in the Python API). Transitions
  run inside the incoming sentence, so timing never stretches.
- **Animated stat counters** (`60M COPIES` counts up) inside a progress
  ring, with an optional label pill.
- **Charts:** staggered bar chart with value counters and sheen, plus a
  self-drawing **line chart** (`"chart": "line"`) with area fill and
  popping markers — both on shadow cards with gridlines.
- **Comparison cards** slide in from opposite sides; VS badge bounces in.
- **Checklist cards** with self-drawing animated checkmarks.
- **Quote cards** with giant quote mark and attribution pill.
- **Chapter chip** (`03 / 09`) and progress bar with end dot on every
  frame.
- **Stickman 2.0:** 12 poses (added walk, run, jump, facepalm, idea with
  glowing bulb, bow), gait cycles, squash-and-stretch, ground shadow,
  happy/facepalm faces, hands.
- **Captions:** bottom pill with shadow + outline, sliding active-word
  highlight with pop, read words tinted, rise-in entrance, auto-fit
  chunking for vertical.
- **Thumbnails:** huge display type, alternating highlight bars, hard
  offset shadow, auto-shrink, subtitle pill.
- **Examples:** showcase script + video about SceneForge
  (`examples/sample.mp4`, `examples/sample-shorts.mp4`), one playable
  example video per style (`examples/styles/*.mp4`, 720p, <5MB each for
  GitHub inline playback), and a style gallery (`examples/gallery/`).
- Soft drop shadows + rounded cards everywhere (cached layers, so
  rendering stays several times faster than real time).

### Changed
- Headline typography upgraded to display/black weights where available.
- README rebuilt: hero, badges, style gallery, per-style example links,
  updated comparison table.

### Tests
- 17 tests (was 11): animated counters, easing, transitions, all 12
  poses, bar/line charts + quote in all 8 styles, thumbnails in all
  styles.

## 1.0.0 — 2026-12-15

- First release: 5 styles (vox, stickman, minimal, darktech,
  whiteboard), sentence-synced scenes, karaoke captions, 16:9 / 9:16 /
  square presets, two-pass −14 LUFS loudnorm, generated synth-pad music
  bed, thumbnail generator, topic outline + LLM prompt export, 11 tests.
