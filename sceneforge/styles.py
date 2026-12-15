"""Visual style definitions for SceneForge.

Each style is a palette + texture recipe. Styles are inspired by common
explainer-video looks (paper collage, stickman, minimal editorial, dark
tech, whiteboard) but every drawing routine is original code.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Style:
    name: str
    bg: tuple
    panel: tuple
    ink: tuple
    accent: tuple
    accent2: tuple
    caption_bg: tuple
    caption_ink: tuple
    caption_highlight: tuple
    texture: str  # halftone | paper | grid | plain | board
    headline_font: str  # sans | serif | mono


STYLES = {
    "vox": Style(
        name="vox", bg=(243, 236, 220), panel=(255, 253, 247),
        ink=(24, 24, 28), accent=(255, 219, 38), accent2=(214, 48, 49),
        caption_bg=(24, 24, 28), caption_ink=(255, 253, 247),
        caption_highlight=(255, 219, 38), texture="halftone",
        headline_font="sans"),
    "stickman": Style(
        name="stickman", bg=(250, 250, 248), panel=(255, 255, 255),
        ink=(30, 30, 34), accent=(255, 209, 102), accent2=(239, 71, 111),
        caption_bg=(30, 30, 34), caption_ink=(255, 255, 255),
        caption_highlight=(255, 209, 102), texture="plain",
        headline_font="sans"),
    "minimal": Style(
        name="minimal", bg=(245, 245, 244), panel=(255, 255, 255),
        ink=(28, 28, 30), accent=(37, 99, 235), accent2=(16, 185, 129),
        caption_bg=(28, 28, 30), caption_ink=(255, 255, 255),
        caption_highlight=(147, 197, 253), texture="paper",
        headline_font="serif"),
    "darktech": Style(
        name="darktech", bg=(10, 14, 24), panel=(18, 24, 40),
        ink=(235, 242, 255), accent=(34, 211, 238), accent2=(167, 139, 250),
        caption_bg=(4, 6, 12), caption_ink=(235, 242, 255),
        caption_highlight=(34, 211, 238), texture="grid",
        headline_font="mono"),
    "whiteboard": Style(
        name="whiteboard", bg=(252, 252, 250), panel=(255, 255, 255),
        ink=(35, 40, 48), accent=(220, 38, 38), accent2=(37, 99, 235),
        caption_bg=(35, 40, 48), caption_ink=(255, 255, 255),
        caption_highlight=(252, 211, 77), texture="board",
        headline_font="sans"),
}


def get_style(name: str) -> Style:
    key = name.strip().lower().replace("-", "").replace("_", "")
    aliases = {"voxhalftone": "vox", "dark": "darktech", "tech": "darktech",
               "board": "whiteboard", "stick": "stickman"}
    key = aliases.get(key, key)
    if key not in STYLES:
        raise ValueError(
            f"Unknown style {name!r}. Choose from: {', '.join(sorted(STYLES))}")
    return STYLES[key]
