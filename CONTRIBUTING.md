# Contributing to SceneForge

Thanks for helping! SceneForge is pure Python + Pillow + ffmpeg — no
browser, no paid APIs. Please keep it that way.

## Setup

```bash
git clone https://github.com/ruhul-amin-xxl/sceneforge
cd sceneforge
pip install -e ".[tts]"
python tests/test_sceneforge.py
```

## Guidelines

- Original code only — do not copy code or assets from other projects.
- New styles go in `sceneforge/styles.py`; new scene kinds in
  `sceneforge/render.py` with a test frame render.
- Keep the core rule: one scene per sentence, cut on sentence end.
- Run the tests before opening a PR, and include a sample frame or
  short render for visual changes.
