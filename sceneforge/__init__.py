"""SceneForge — sentence-synced explainer videos, rendered in pure code.

One scene per narration sentence. Eight styles (vox, stickman, minimal,
darktech, whiteboard, neon, newspaper, gradientpop), karaoke captions, 16:9 + 9:16 Shorts presets,
-14 LUFS loudness, thumbnail generation. No browser, no image model,
no paid API required.
"""
from .render import (TRANSITIONS, apply_transition, make_thumbnail,
                     render_frame, render_video)
from .script import llm_prompt, parse_script, topic_outline
from .styles import STYLES, get_style

__version__ = "3.0.0"
__all__ = ["STYLES", "get_style", "parse_script", "topic_outline",
           "llm_prompt", "render_video", "render_frame", "make_thumbnail",
           "apply_transition", "TRANSITIONS", "__version__"]
