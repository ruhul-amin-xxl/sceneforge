"""Visual style definitions for SceneForge.

Each style is a palette + gradient + texture recipe. Styles are inspired
by common explainer-video looks (paper collage, stickman, editorial,
dark tech, whiteboard, neon, broadsheet newspaper, gradient pop) but
every drawing routine is original code.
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
    texture: str  # halftone|paper|grid|plain|board|neon|newsprint|pop|neonpop
    headline_font: str  # display|sans|serif|mono|condensed
    bg2: tuple = ()  # gradient end colour (defaults to bg)
    dark: bool = False

    @property
    def gradient_end(self):
        return self.bg2 or self.bg


STYLES = {
    "vox": Style(
        name="vox", bg=(246, 238, 219), bg2=(232, 214, 178),
        panel=(255, 253, 247), ink=(24, 24, 28), accent=(255, 219, 38),
        accent2=(214, 48, 49), caption_bg=(24, 24, 28),
        caption_ink=(255, 253, 247), caption_highlight=(255, 219, 38),
        texture="halftone", headline_font="display"),
    "stickman": Style(
        name="stickman", bg=(250, 250, 248), bg2=(238, 242, 245),
        panel=(255, 255, 255), ink=(30, 30, 34), accent=(255, 209, 102),
        accent2=(239, 71, 111), caption_bg=(30, 30, 34),
        caption_ink=(255, 255, 255), caption_highlight=(255, 209, 102),
        texture="plain", headline_font="display"),
    "minimal": Style(
        name="minimal", bg=(247, 247, 245), bg2=(233, 237, 240),
        panel=(255, 255, 255), ink=(28, 28, 30), accent=(37, 99, 235),
        accent2=(16, 185, 129), caption_bg=(28, 28, 30),
        caption_ink=(255, 255, 255), caption_highlight=(147, 197, 253),
        texture="paper", headline_font="serif"),
    "darktech": Style(
        name="darktech", bg=(8, 12, 22), bg2=(16, 10, 38),
        panel=(18, 24, 42), ink=(235, 242, 255), accent=(34, 211, 238),
        accent2=(167, 139, 250), caption_bg=(4, 6, 12),
        caption_ink=(235, 242, 255), caption_highlight=(34, 211, 238),
        texture="grid", headline_font="mono", dark=True),
    "whiteboard": Style(
        name="whiteboard", bg=(252, 252, 250), bg2=(240, 244, 246),
        panel=(255, 255, 255), ink=(35, 40, 48), accent=(220, 38, 38),
        accent2=(37, 99, 235), caption_bg=(35, 40, 48),
        caption_ink=(255, 255, 255), caption_highlight=(252, 211, 77),
        texture="board", headline_font="sans"),
    "neon": Style(
        name="neon", bg=(6, 4, 18), bg2=(28, 4, 44),
        panel=(16, 10, 34), ink=(245, 240, 255), accent=(0, 255, 200),
        accent2=(255, 45, 149), caption_bg=(8, 4, 22),
        caption_ink=(245, 240, 255), caption_highlight=(0, 255, 200),
        texture="neon", headline_font="display", dark=True),
    "newspaper": Style(
        name="newspaper", bg=(241, 236, 225), bg2=(228, 219, 198),
        panel=(250, 247, 238), ink=(20, 18, 16), accent=(178, 34, 34),
        accent2=(38, 64, 110), caption_bg=(20, 18, 16),
        caption_ink=(250, 247, 238), caption_highlight=(252, 211, 77),
        texture="newsprint", headline_font="serif"),
    "gradientpop": Style(
        name="gradientpop", bg=(255, 122, 89), bg2=(124, 58, 237),
        panel=(255, 255, 255), ink=(255, 255, 255), accent=(255, 219, 38),
        accent2=(20, 20, 40), caption_bg=(20, 16, 48),
        caption_ink=(255, 255, 255), caption_highlight=(255, 219, 38),
        texture="pop", headline_font="display", dark=True),
    # Cinema documentary: deep slate, restrained cyan/red, no noise.
    "cinema": Style(
        name="cinema", bg=(10, 16, 26), bg2=(22, 34, 52),
        panel=(20, 30, 46), ink=(238, 243, 248), accent=(94, 200, 235),
        accent2=(255, 70, 85), caption_bg=(6, 10, 18),
        caption_ink=(238, 243, 248), caption_highlight=(255, 209, 38),
        texture="cinema", headline_font="display", dark=True),
    # Cosmos flat-vector: deep space, warm star, pastel planets.
    "cosmos": Style(
        name="cosmos", bg=(16, 18, 48), bg2=(42, 24, 78),
        panel=(28, 30, 66), ink=(245, 244, 255), accent=(255, 209, 102),
        accent2=(118, 230, 200), caption_bg=(10, 10, 34),
        caption_ink=(245, 244, 255), caption_highlight=(255, 209, 102),
        texture="cosmos", headline_font="display", dark=True),
    # Neon x Gradient Pop mix: cyberpunk glow over a sunset gradient.
    "neonpop": Style(
        name="neonpop", bg=(24, 6, 52), bg2=(255, 94, 77),
        panel=(32, 12, 58), ink=(255, 248, 255), accent=(0, 255, 200),
        accent2=(255, 45, 149), caption_bg=(18, 6, 40),
        caption_ink=(255, 248, 255), caption_highlight=(255, 219, 38),
        texture="neonpop", headline_font="display", dark=True),
}


def get_style(name: str) -> Style:
    key = name.strip().lower().replace("-", "").replace("_", "").replace(" ", "")
    aliases = {"voxhalftone": "vox", "dark": "darktech", "tech": "darktech",
               "board": "whiteboard", "stick": "stickman",
               "news": "newspaper", "paper": "newspaper",
               "pop": "gradientpop", "gradient": "gradientpop",
               "cyberpunk": "neon", "glow": "neon",
               "neonpop": "neonpop", "mix": "neonpop",
               "sunsetneon": "neonpop", "documentary": "cinema",
               "fern": "cinema", "space": "cosmos", "kurz": "cosmos"}
    key = aliases.get(key, key)
    if key not in STYLES:
        raise ValueError(
            f"Unknown style {name!r}. Choose from: {', '.join(sorted(STYLES))}")
    return STYLES[key]
