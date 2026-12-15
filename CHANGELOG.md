# Changelog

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
