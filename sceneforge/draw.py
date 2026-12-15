"""Original Pillow drawing routines: textures, stick figure, charts,
captions. No browser, no image model, no external assets."""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFont

_FONT_DIRS = ["/usr/share/fonts/truetype/dejavu",
              "/usr/share/fonts/truetype/liberation",
              "/usr/share/fonts/truetype/noto",
              "/System/Library/Fonts", "C:/Windows/Fonts"]
_FONT_FILES = {
    "sans": ["DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf",
             "NotoSans-Bold.ttf", "Arial Bold.ttf"],
    "sans-regular": ["DejaVuSans.ttf", "LiberationSans-Regular.ttf",
                     "NotoSans-Regular.ttf"],
    "serif": ["DejaVuSerif-Bold.ttf", "LiberationSerif-Bold.ttf"],
    "mono": ["DejaVuSansMono-Bold.ttf", "LiberationMono-Bold.ttf"],
}
_cache = {}


def font(kind: str, size: int):
    key = (kind, size)
    if key in _cache:
        return _cache[key]
    for name in _FONT_FILES.get(kind, _FONT_FILES["sans"]):
        for directory in _FONT_DIRS:
            path = os.path.join(directory, name)
            if os.path.exists(path):
                _cache[key] = ImageFont.truetype(path, size)
                return _cache[key]
    _cache[key] = ImageFont.load_default()
    return _cache[key]


def wrap(draw, text, fnt, max_width):
    words, lines, current = text.split(), [], ""
    for word in words:
        trial = f"{current} {word}".strip()
        if draw.textlength(trial, font=fnt) <= max_width or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def ease_out(t):
    return 1 - (1 - t) ** 3


def background(style, w, h, seed=7):
    img = Image.new("RGB", (w, h), style.bg)
    d = ImageDraw.Draw(img, "RGBA")
    rng = random.Random(seed)
    if style.texture == "halftone":
        step = max(18, w // 64)
        for y in range(0, h, step):
            for x in range(0, w, step):
                r = 2.2 * (0.4 + 0.6 * (x + y) / max(w + h, 1))
                d.ellipse([x - r, y - r, x + r, y + r],
                          fill=style.ink + (26,))
        d.rectangle([0, h - h // 9, w, h], fill=style.accent + (255,))
    elif style.texture == "grid":
        step = max(36, w // 32)
        for x in range(0, w, step):
            d.line([x, 0, x, h], fill=style.accent + (28,), width=1)
        for y in range(0, h, step):
            d.line([0, y, w, y], fill=style.accent + (28,), width=1)
        d.ellipse([w * 0.68, -h * 0.35, w * 1.25, h * 0.35],
                  fill=style.accent2 + (36,))
    elif style.texture in ("paper", "board"):
        for _ in range(900):
            x, y = rng.uniform(0, w), rng.uniform(0, h)
            d.point((x, y), fill=style.ink + (14,))
        if style.texture == "board":
            d.rectangle([14, 14, w - 14, h - 14],
                        outline=style.ink + (70,), width=3)
    return img


def stick_figure(d, cx, cy, scale, ink, pose="point", t=0.0, width=7):
    """Animated stick figure. Poses: point, think, shrug, celebrate,
    explain, wave. t is scene-local seconds."""
    bob = math.sin(t * 3.2) * scale * 0.02
    head_r = scale * 0.16
    neck = (cx, cy - scale * 0.34 + bob)
    hip = (cx, cy + scale * 0.18 + bob)
    d.ellipse([cx - head_r, neck[1] - head_r * 2.05,
               cx + head_r, neck[1] - head_r * 0.05],
              outline=ink, width=width)
    eye = head_r * 0.16
    for ex in (-0.38, 0.38):
        exx, eyy = cx + ex * head_r, neck[1] - head_r * 1.15
        d.ellipse([exx - eye, eyy - eye, exx + eye, eyy + eye], fill=ink)
    d.arc([cx - head_r * 0.45, neck[1] - head_r * 1.05,
           cx + head_r * 0.45, neck[1] - head_r * 0.35],
          start=15, end=165, fill=ink, width=max(3, width - 2))
    d.line([neck, hip], fill=ink, width=width)
    swing = math.sin(t * 4.0) * scale * 0.05
    arms = {
        "point": [(-0.42, 0.08), (0.55, -0.28)],
        "think": [(-0.40, 0.12), (0.18, -0.42)],
        "shrug": [(-0.48, -0.22), (0.48, -0.22)],
        "celebrate": [(-0.45, -0.55), (0.45, -0.55)],
        "explain": [(-0.48, -0.05), (0.48, -0.05)],
        "wave": [(-0.40, 0.12), (0.42, -0.55 + swing / scale)],
    }.get(pose, [(-0.42, 0.08), (0.55, -0.28)])
    shoulder = (cx, neck[1] + scale * 0.08)
    for ax, ay in arms:
        hand = (cx + ax * scale, shoulder[1] + ay * scale)
        elbow = ((shoulder[0] + hand[0]) / 2,
                 (shoulder[1] + hand[1]) / 2 + scale * 0.07)
        d.line([shoulder, elbow, hand], fill=ink, width=width,
               joint="curve")
    step = math.sin(t * 3.2) * scale * 0.04
    for lx, lift in ((-0.30, step), (0.30, -step)):
        foot = (cx + lx * scale, cy + scale * 0.62 + lift)
        knee = ((hip[0] + foot[0]) / 2, (hip[1] + foot[1]) / 2)
        d.line([hip, knee, foot], fill=ink, width=width, joint="curve")


def bar_chart(d, x, y, w, h, values, labels, style, progress):
    peak = max(values) if values else 1
    slot = w / max(len(values), 1)
    fnt = font("sans", max(18, int(h * 0.09)))
    for i, (value, label) in enumerate(zip(values, labels)):
        bh = h * 0.78 * (value / peak) * ease_out(min(1.0, progress * 1.4))
        bx = x + i * slot + slot * 0.18
        bw = slot * 0.64
        color = style.accent if i % 2 == 0 else style.accent2
        d.rounded_rectangle([bx, y + h - bh, bx + bw, y + h],
                            radius=8, fill=color)
        d.text((bx + bw / 2, y + h + 10), str(label), font=fnt,
               fill=style.ink, anchor="ma")
        d.text((bx + bw / 2, y + h - bh - 12), f"{value:g}", font=fnt,
               fill=style.ink, anchor="mb")


def captions(img, scene, progress, style):
    """Bottom subtitle captions with karaoke word highlight."""
    w, h = img.size
    d = ImageDraw.Draw(img, "RGBA")
    size = max(30, int(h * 0.042)) if w > h else max(40, int(h * 0.034))
    fnt = font("sans", size)
    words = scene.words
    if not words:
        return
    active = min(len(words) - 1, int(progress * len(words)))
    # Chunk into lines of ~6 words; show the chunk containing `active`.
    chunk = 6
    start = (active // chunk) * chunk
    shown = words[start:start + chunk]
    widths = [d.textlength(word + " ", font=fnt) for word in shown]
    total = sum(widths)
    pad_x, pad_y = size * 0.7, size * 0.45
    box_w = min(w * 0.92, total + pad_x * 2)
    box_h = size + pad_y * 2
    x0 = (w - box_w) / 2
    y0 = h - box_h - h * 0.055
    d.rounded_rectangle([x0, y0, x0 + box_w, y0 + box_h],
                        radius=int(size * 0.35),
                        fill=style.caption_bg + (225,))
    x = x0 + (box_w - total) / 2
    for i, word in enumerate(shown):
        color = (style.caption_highlight if start + i == active
                 else style.caption_ink)
        d.text((x, y0 + pad_y), word, font=fnt, fill=color)
        x += widths[i]
