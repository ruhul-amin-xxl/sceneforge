"""Original Pillow drawing routines: gradients, textures, shadows,
rounded cards, stick figure, charts, captions. No browser, no image
model, no external assets -- every pixel is code.
"""
import math
import os
import random
import re

from PIL import Image, ImageDraw, ImageFilter, ImageFont

_FONT_DIRS = ["/usr/share/fonts/truetype/dejavu",
              "/usr/share/fonts/truetype/liberation",
              "/usr/share/fonts/truetype/noto",
              "/System/Library/Fonts", "C:/Windows/Fonts"]
_FONT_FILES = {
    "display": ["NotoSansDisplay-Black.ttf", "NotoSans-Black.ttf",
                "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"],
    "condensed": ["NotoSansDisplay-CondensedBold.ttf",
                  "NotoSans-CondensedBold.ttf", "DejaVuSans-Bold.ttf"],
    "sans": ["NotoSans-SemiBold.ttf", "NotoSans-Bold.ttf",
             "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"],
    "headline": ["NotoSansDisplay-SemiBold.ttf", "NotoSans-SemiBold.ttf",
                 "NotoSansDisplay-Bold.ttf", "DejaVuSans-Bold.ttf"],
    "caption": ["NotoSans-SemiBold.ttf", "NotoSansDisplay-SemiBold.ttf",
                "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"],
    "sans-regular": ["DejaVuSans.ttf", "LiberationSans-Regular.ttf",
                     "NotoSans-Regular.ttf"],
    "serif": ["NotoSerifDisplay-Black.ttf", "NotoSerif-Black.ttf",
              "DejaVuSerif-Bold.ttf", "LiberationSerif-Bold.ttf"],
    "mono": ["DejaVuSansMono-Bold.ttf", "LiberationMono-Bold.ttf"],
}
_cache = {}


def font(kind: str, size: int):
    size = max(8, int(size))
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


# ---------------------------------------------------------------- easing
def clamp01(t):
    return max(0.0, min(1.0, t))


def ease_out(t):
    t = clamp01(t)
    return 1 - (1 - t) ** 3


def ease_in_out(t):
    t = clamp01(t)
    return t * t * (3 - 2 * t)


def ease_out_back(t, overshoot=1.70158):
    t = clamp01(t)
    if t in (0.0, 1.0):
        return t
    return 1 + (overshoot + 1) * (t - 1) ** 3 + overshoot * (t - 1) ** 2


def ease_out_bounce(t):
    t = clamp01(t)
    n1, d1 = 7.5625, 2.75
    if t < 1 / d1:
        return n1 * t * t
    if t < 2 / d1:
        t -= 1.5 / d1
        return n1 * t * t + 0.75
    if t < 2.5 / d1:
        t -= 2.25 / d1
        return n1 * t * t + 0.9375
    t -= 2.625 / d1
    return n1 * t * t + 0.984375


def entrance(progress, delay=0.0, span=0.45, ease=ease_out_back):
    """0->1 entrance value for an element appearing at `delay`."""
    return ease(clamp01((progress - delay) / max(span, 0.01)))


# ------------------------------------------------------------- colour util
def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def panel_ink(style):
    """Readable text colour on style.panel (gradientpop ink is white
    on a white card, so fall back to near-black there)."""
    lum = lambda c: 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    if lum(style.panel) > 170 and lum(style.ink) > 170:
        return (24, 24, 34)
    if lum(style.panel) < 90 and lum(style.ink) < 90:
        return (245, 245, 250)
    return style.ink


def with_alpha(color, alpha):
    return tuple(color[:3]) + (int(alpha),)


# --------------------------------------------------------------- background
_bg_cache = {}


def _gradient(w, h, top, bottom, diagonal=True):
    small_w, small_h = 64, 64
    base = Image.new("RGB", (small_w, small_h))
    px = base.load()
    for y in range(small_h):
        for x in range(small_w):
            t = (x / small_w * 0.35 + y / small_h * 0.65) if diagonal \
                else y / small_h
            px[x, y] = mix(top, bottom, clamp01(t))
    return base.resize((w, h), Image.BILINEAR)


def background(style, w, h, seed=7, t=0.0):
    """Rich coded background: gradient + style texture + soft blobs.
    Cached per (style,size,seed) -- animation is layered on top cheaply.
    """
    key = (style.name, w, h, seed)
    if key in _bg_cache:
        return _bg_cache[key].copy()
    img = _gradient(w, h, style.bg, style.gradient_end)
    d = ImageDraw.Draw(img, "RGBA")
    rng = random.Random(seed * 131 + len(style.name))
    tex = style.texture

    # Soft colour blobs (all styles, subtle) -- collage depth.
    blob = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    bd = ImageDraw.Draw(blob)
    for i in range(5):
        cx, cy = rng.uniform(0, w), rng.uniform(0, h)
        r = rng.uniform(0.16, 0.34) * max(w, h)
        col = style.accent if i % 2 == 0 else style.accent2
        bd.ellipse([cx - r, cy - r, cx + r, cy + r],
                   fill=with_alpha(col, 18 if not style.dark else 22))
    img.paste(Image.alpha_composite(
        img.convert("RGBA"),
        blob.filter(ImageFilter.GaussianBlur(max(20, w // 24)))).convert("RGB"),
        (0, 0))
    d = ImageDraw.Draw(img, "RGBA")

    if tex == "halftone":
        step = max(16, w // 72)
        for y in range(0, h, step):
            for x in range(0, w, step):
                r = 2.6 * (0.3 + 0.7 * (x + y) / max(w + h, 1))
                d.ellipse([x - r, y - r, x + r, y + r],
                          fill=with_alpha(style.ink, 30))
        # Torn-paper accent strip + red rule, collage style.
        strip = h - h // 11
        pts = [(0, strip + rng.randint(-6, 6))]
        for x in range(0, w + 1, max(40, w // 24)):
            pts.append((x, strip + rng.randint(-9, 9)))
        pts += [(w, h), (0, h)]
        d.polygon(pts, fill=with_alpha(style.accent, 255))
        d.line(pts[:-2], fill=with_alpha(style.accent2, 255),
               width=max(3, h // 220))
    elif tex in ("grid", "neon", "neonpop"):
        step = max(34, w // 34)
        glow = 46 if tex in ("neon", "neonpop") else 30
        for x in range(0, w, step):
            d.line([x, 0, x, h], fill=with_alpha(style.accent, glow), width=1)
        for y in range(0, h, step):
            d.line([0, y, w, y], fill=with_alpha(style.accent, glow), width=1)
        # Horizon glow + scanlines for neon.
        horizon = int(h * 0.78)
        for i in range(28):
            a = int(70 * (1 - i / 28))
            d.line([0, horizon + i * 3, w, horizon + i * 3],
                   fill=with_alpha(style.accent2, a), width=3)
        if tex in ("neon", "neonpop"):
            for y in range(0, h, 6):
                d.line([0, y, w, y], fill=(0, 0, 0, 26), width=1)
            for _ in range(140):
                x, y = rng.uniform(0, w), rng.uniform(0, h * 0.7)
                r = rng.uniform(0.8, 2.4)
                d.ellipse([x - r, y - r, x + r, y + r],
                          fill=(255, 255, 255, rng.randint(70, 200)))
        if tex == "neonpop":
            # Gradient-pop confetti + rings over the neon grid.
            for _ in range(34):
                x, y = rng.uniform(0, w), rng.uniform(0, h)
                r = rng.uniform(3, 10)
                col = rng.choice([style.accent, (255, 219, 38),
                                  (255, 255, 255), style.accent2])
                a = rng.randint(60, 150)
                shape = rng.randint(0, 2)
                if shape == 0:
                    d.ellipse([x - r, y - r, x + r, y + r],
                              fill=with_alpha(col, a))
                elif shape == 1:
                    d.ellipse([x - r, y - r / 2, x + r, y + r / 2], fill=with_alpha(col, a))
                else:
                    d.polygon([(x, y - r), (x + r, y + r), (x - r, y + r)],
                              fill=with_alpha(col, a))
            for i in range(3):
                r = max(w, h) * (0.30 + i * 0.13)
                d.ellipse([w * 1.02 - r, -r * 0.55, w * 1.02 + r, r * 0.45],
                          outline=(255, 255, 255, 70),
                          width=max(3, w // 320))
    elif tex == "newsprint":
        # Broadsheet columns + rules + halftone corner.
        margin = int(w * 0.045)
        d.rectangle([margin, margin, w - margin, h - margin],
                    outline=with_alpha(style.ink, 160), width=3)
        d.rectangle([margin + 7, margin + 7, w - margin - 7, h - margin - 7],
                    outline=with_alpha(style.ink, 90), width=1)
        for i in range(1, 4):
            x = margin + (w - 2 * margin) * i / 4
            d.line([x, margin + h * 0.16, x, h - margin - h * 0.06],
                   fill=with_alpha(style.ink, 42), width=1)
        for _ in range(2600):
            x, y = rng.uniform(0, w), rng.uniform(0, h)
            d.point((x, y), fill=with_alpha(style.ink, 22))
        step = max(14, w // 90)
        for y in range(0, h // 3, step):
            for x in range(w - w // 3, w, step):
                r = 2.0 * (x - (w - w // 3)) / max(w // 3, 1)
                if r > 0.4:
                    d.ellipse([x - r, y - r, x + r, y + r],
                              fill=with_alpha(style.ink, 44))
    elif tex == "pop":
        # Confetti shapes over the gradient.
        for _ in range(90):
            x, y = rng.uniform(0, w), rng.uniform(0, h)
            r = rng.uniform(4, 16)
            col = rng.choice([style.accent, (255, 255, 255), style.accent2])
            a = rng.randint(45, 130)
            shape = rng.randint(0, 2)
            if shape == 0:
                d.ellipse([x - r, y - r, x + r, y + r],
                          fill=with_alpha(col, a))
            elif shape == 1:
                d.ellipse([x - r, y - r / 2, x + r, y + r / 2], fill=with_alpha(col, a))
            else:
                d.polygon([(x, y - r), (x + r, y + r), (x - r, y + r)],
                          fill=with_alpha(col, a))
        for i in range(3):
            r = max(w, h) * (0.30 + i * 0.13)
            d.ellipse([w * 1.02 - r, -r * 0.55, w * 1.02 + r, r * 0.45],
                      outline=(255, 255, 255, 60), width=max(3, w // 320))
    elif tex in ("paper", "board", "plain"):
        for _ in range(1600):
            x, y = rng.uniform(0, w), rng.uniform(0, h)
            d.point((x, y), fill=with_alpha(style.ink, 16))
        if tex == "board":
            d.rounded_rectangle([16, 16, w - 16, h - 16], radius=18,
                                outline=with_alpha(style.ink, 90), width=4)
            d.rounded_rectangle([26, 26, w - 26, h - 26], radius=14,
                                outline=with_alpha(style.accent2, 55), width=2)
            # Faint marker grid.
            step = max(44, w // 26)
            for x in range(step, w, step):
                d.line([x, 30, x, h - 30],
                       fill=with_alpha(style.accent2, 18), width=1)
            for y in range(step, h, step):
                d.line([30, y, w - 30, y],
                       fill=with_alpha(style.accent2, 18), width=1)
        if tex == "plain":
            # Ground line + sun, storybook minimal.
            gy = h * 0.86
            d.line([w * 0.06, gy, w * 0.94, gy],
                   fill=with_alpha(style.ink, 70), width=max(3, h // 300))
            for x in range(int(w * 0.08), int(w * 0.94), max(28, w // 40)):
                d.line([x, gy, x - w * 0.012, gy + h * 0.022],
                       fill=with_alpha(style.ink, 45), width=2)

    elif tex in ("cinema", "cosmos"):
        # Cinematic: one soft key light, faint horizon, sparse stars.
        keylight = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        kd = ImageDraw.Draw(keylight)
        kd.ellipse([w * 0.42, -h * 0.55, w * 1.25, h * 0.75],
                   fill=with_alpha(style.accent, 34))
        img.paste(Image.alpha_composite(
            img.convert("RGBA"),
            keylight.filter(ImageFilter.GaussianBlur(max(30, w // 10)))).convert("RGB"),
            (0, 0))
        d = ImageDraw.Draw(img, "RGBA")
        stars = 160 if tex == "cosmos" else 22
        for _ in range(stars):
            x, y = rng.uniform(0, w), rng.uniform(0, h)
            r = rng.uniform(0.7, 2.0)
            d.ellipse([x - r, y - r, x + r, y + r],
                      fill=(255, 255, 255, rng.randint(25, 85)))
        if tex == "cosmos":
            for i in range(3):
                px, py = rng.uniform(w*0.6, w*0.95), rng.uniform(h*0.08, h*0.4)
                pr = rng.uniform(10, 34)
                col = [style.accent, style.accent2, (255, 150, 170)][i]
                d.ellipse([px-pr, py-pr, px+pr, py+pr], fill=with_alpha(col, 200))
                d.ellipse([px-pr*0.5, py-pr*0.7, px+pr*0.2, py],
                          fill=with_alpha((255,255,255), 60))
    # Vignette for depth (skip on bright paper styles at full strength).
    vig = Image.new("L", (w, h), 0)
    vd = ImageDraw.Draw(vig)
    vd.ellipse([-w * 0.25, -h * 0.25, w * 1.25, h * 1.25], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(max(30, w // 12)))
    dark = Image.new("RGB", (w, h), (0, 0, 0))
    strength = 0.25 if style.dark else 0.10
    img = Image.composite(img, Image.blend(img, dark, strength), vig)
    _bg_cache[key] = img
    return img.copy()


# ------------------------------------------------------------------- cards
_card_cache = {}


def shadow_card(img, box, radius, fill, shadow_alpha=90, blur=18,
                offset=(0, 10), outline=None, outline_width=2):
    """Rounded card with a soft drop shadow, composited onto img.
    Layers are cached -- most cards repeat every frame."""
    x0, y0, x1, y1 = [int(v) for v in box]
    radius = max(1, min(int(radius), (x1 - x0) // 2 - 1, (y1 - y0) // 2 - 1))
    pad = blur * 2 + max(abs(offset[0]), abs(offset[1])) + 4
    key = (x1 - x0, y1 - y0, radius, tuple(fill), shadow_alpha, blur,
           tuple(offset), tuple(outline) if outline else None, outline_width)
    cached = _card_cache.get(key)
    if cached is not None:
        img.paste(cached, (x0 - pad, y0 - pad), cached)
        return ImageDraw.Draw(img, "RGBA")
    layer = Image.new("RGBA", (x1 - x0 + pad * 2, y1 - y0 + pad * 2),
                      (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.rounded_rectangle(
        [pad + offset[0], pad + offset[1],
         pad + (x1 - x0) + offset[0], pad + (y1 - y0) + offset[1]],
        radius=radius, fill=(0, 0, 0, shadow_alpha))
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    ld = ImageDraw.Draw(layer)
    ld.rounded_rectangle([pad, pad, pad + (x1 - x0), pad + (y1 - y0)],
                         radius=radius, fill=with_alpha(fill, 255)
                         if len(fill) == 3 else fill,
                         outline=outline, width=outline_width)
    if len(_card_cache) < 512:
        _card_cache[key] = layer
    img.paste(layer, (x0 - pad, y0 - pad), layer)
    return ImageDraw.Draw(img, "RGBA")


def pill(img, cx, cy, text, style, size, fill=None, ink=None):
    """Centred label pill; returns (width, height)."""
    d = ImageDraw.Draw(img, "RGBA")
    fnt = font("sans", size)
    tw = d.textlength(text, font=fnt)
    pw, ph = tw + size * 1.5, size * 1.75
    shadow_card(img, [cx - pw / 2, cy - ph / 2, cx + pw / 2, cy + ph / 2],
                radius=max(1, int(ph / 2) - 1), fill=fill or style.accent2,
                shadow_alpha=70, blur=10, offset=(0, 5))
    d = ImageDraw.Draw(img, "RGBA")
    d.text((cx, cy), text, font=fnt, fill=ink or style.panel, anchor="mm")
    return pw, ph


def checkmark(d, cx, cy, r, color, progress=1.0, width=None):
    """Animated check: circle pops, tick draws itself."""
    width = width or max(3, int(r * 0.32))
    pop = ease_out_back(clamp01(progress * 1.6))
    rr = r * max(0.01, pop)
    d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=color)
    draw_p = clamp01((progress - 0.25) / 0.6)
    if draw_p <= 0:
        return
    p1 = (cx - r * 0.45, cy + r * 0.02)
    p2 = (cx - r * 0.12, cy + r * 0.38)
    p3 = (cx + r * 0.5, cy - r * 0.38)
    if draw_p < 0.45:
        t = draw_p / 0.45
        end = (p1[0] + (p2[0] - p1[0]) * t, p1[1] + (p2[1] - p1[1]) * t)
        d.line([p1, end], fill=(255, 255, 255), width=width)
    else:
        t = (draw_p - 0.45) / 0.55
        end = (p2[0] + (p3[0] - p2[0]) * t, p2[1] + (p3[1] - p2[1]) * t)
        d.line([p1, p2, end], fill=(255, 255, 255), width=width,
               joint="curve")


# -------------------------------------------------------------- stick figure
POSES = ("point", "think", "shrug", "celebrate", "explain", "wave",
         "walk", "run", "jump", "facepalm", "idea", "bow")


def stick_figure(d, cx, cy, scale, ink, pose="point", t=0.0, width=7,
                 accent=None):
    """Animated stick figure with squash, walk/run cycles, jump arc,
    idea bulb, facepalm and bow. t is scene-local seconds."""
    accent = accent or ink
    jump = 0.0
    squash = 1.0
    lean = 0.0
    if pose == "jump":
        phase = (t * 0.9) % 1.0
        jump = -math.sin(phase * math.pi) * scale * 0.34
        squash = 1.0 - 0.10 * math.cos(phase * math.pi * 2)
    elif pose == "celebrate":
        jump = -abs(math.sin(t * 5.2)) * scale * 0.10
    elif pose in ("walk", "run"):
        jump = -abs(math.sin(t * (7.5 if pose == "run" else 5.0))) \
            * scale * 0.045
        lean = scale * (0.10 if pose == "run" else 0.04)
    bob = math.sin(t * 3.2) * scale * 0.018 + jump
    head_r = scale * 0.16
    neck = (cx + lean, cy - scale * 0.34 * squash + bob)
    hip = (cx, cy + scale * 0.18 * squash + bob)
    head_cx = neck[0]
    if pose == "bow":
        bow_t = 0.5 + 0.5 * math.sin(t * 2.2)
        neck = (cx + scale * 0.30 * bow_t, neck[1] + scale * 0.20 * bow_t)
        head_cx = neck[0] + scale * 0.10 * bow_t
    # Soft ground shadow (shrinks while airborne).
    sh = scale * 0.42 * (1.0 + jump / max(scale, 1) * 0.7)
    d.ellipse([cx - sh, cy + scale * 0.60, cx + sh, cy + scale * 0.68],
              fill=with_alpha(ink, 34))
    # Head + face.
    d.ellipse([head_cx - head_r, neck[1] - head_r * 2.05,
               head_cx + head_r, neck[1] - head_r * 0.05],
              outline=ink, width=width)
    eye = head_r * 0.15
    happy = pose in ("celebrate", "jump", "idea", "wave")
    for ex in (-0.38, 0.38):
        exx, eyy = head_cx + ex * head_r, neck[1] - head_r * 1.18
        if happy:  # ^ ^ eyes
            d.arc([exx - eye * 1.5, eyy - eye, exx + eye * 1.5, eyy + eye * 1.6],
                  start=180, end=360, fill=ink, width=max(3, width - 3))
        elif pose == "facepalm":
            d.line([exx - eye, eyy, exx + eye, eyy], fill=ink,
                   width=max(3, width - 3))
        else:
            d.ellipse([exx - eye, eyy - eye, exx + eye, eyy + eye], fill=ink)
    if pose == "facepalm":
        d.arc([head_cx - head_r * 0.4, neck[1] - head_r * 0.75,
               head_cx + head_r * 0.4, neck[1] - head_r * 0.25],
              start=200, end=340, fill=ink, width=max(3, width - 3))
    else:
        d.arc([head_cx - head_r * 0.45, neck[1] - head_r * 1.08,
               head_cx + head_r * 0.45, neck[1] - head_r * 0.32],
              start=15, end=165, fill=ink, width=max(3, width - 2))
    if pose == "idea":
        # Glowing bulb above the head, pulsing rays.
        bx, by = head_cx + head_r * 1.25, neck[1] - head_r * 2.55
        pulse = 1.0 + 0.12 * math.sin(t * 6.0)
        br = head_r * 0.52 * pulse
        for i in range(8):
            ang = i * math.pi / 4 + t * 0.7
            x1, y1 = bx + math.cos(ang) * br * 1.35, by + math.sin(ang) * br * 1.35
            x2, y2 = bx + math.cos(ang) * br * 1.75, by + math.sin(ang) * br * 1.75
            d.line([x1, y1, x2, y2], fill=accent, width=max(3, width - 2))
        d.ellipse([bx - br, by - br, bx + br, by + br], fill=accent,
                  outline=ink, width=max(3, width - 2))
        d.rectangle([bx - br * 0.32, by + br * 0.85, bx + br * 0.32,
                     by + br * 1.25], fill=ink)
    # Torso.
    d.line([neck, hip], fill=ink, width=width)
    swing = math.sin(t * 4.2) * scale * 0.05
    gait = math.sin(t * (7.5 if pose == "run" else 5.0))
    arms = {
        "point": [(-0.42, 0.08), (0.58, -0.30 + swing / scale * 0.4)],
        "think": [(-0.40, 0.14), (0.16, -0.46)],
        "shrug": [(-0.50, -0.26 + swing / scale * 0.5),
                  (0.50, -0.26 - swing / scale * 0.5)],
        "celebrate": [(-0.46, -0.58 + swing / scale),
                      (0.46, -0.58 - swing / scale)],
        "explain": [(-0.50, -0.06 + swing / scale),
                    (0.50, -0.06 - swing / scale)],
        "wave": [(-0.40, 0.14), (0.44, -0.58 + swing / scale * 1.6)],
        "walk": [(-0.38, 0.10 - gait * 0.16), (0.38, 0.10 + gait * 0.16)],
        "run": [(-0.42, -0.02 - gait * 0.26), (0.42, -0.02 + gait * 0.26)],
        "jump": [(-0.52, -0.44), (0.52, -0.44)],
        "facepalm": [(-0.40, 0.14), (0.10, -0.52)],
        "idea": [(-0.40, 0.14), (0.52, -0.52)],
        "bow": [(-0.44, 0.34), (0.30, 0.40)],
    }.get(pose, [(-0.42, 0.08), (0.58, -0.30)])
    shoulder = (neck[0], neck[1] + scale * 0.08)
    for ax, ay in arms:
        hand = (shoulder[0] + ax * scale, shoulder[1] + ay * scale)
        elbow = ((shoulder[0] + hand[0]) / 2,
                 (shoulder[1] + hand[1]) / 2 + scale * 0.07)
        d.line([shoulder, elbow, hand], fill=ink, width=width, joint="curve")
        hr = max(3, width * 0.62)
        d.ellipse([hand[0] - hr, hand[1] - hr, hand[0] + hr, hand[1] + hr],
                  fill=ink)
    # Legs: gait cycle for walk/run, tucked for jump, sway otherwise.
    if pose in ("walk", "run"):
        amp = 0.34 if pose == "run" else 0.26
        for phase in (0.0, math.pi):
            s = math.sin(t * (7.5 if pose == "run" else 5.0) + phase)
            lift = max(0.0, math.cos(t * (7.5 if pose == "run" else 5.0)
                                       + phase)) * scale * 0.16
            foot = (hip[0] + s * scale * amp,
                    cy + scale * 0.62 + bob - lift)
            knee = ((hip[0] + foot[0]) / 2 + scale * 0.06,
                    (hip[1] + foot[1]) / 2)
            d.line([hip, knee, foot], fill=ink, width=width, joint="curve")
    elif pose == "jump":
        for lx in (-0.34, 0.34):
            foot = (hip[0] + lx * scale, hip[1] + scale * 0.30 + bob * 0.2)
            knee = ((hip[0] + foot[0]) / 2, (hip[1] + foot[1]) / 2
                    + scale * 0.10)
            d.line([hip, knee, foot], fill=ink, width=width, joint="curve")
    else:
        step = math.sin(t * 3.2) * scale * 0.035
        for lx, lift in ((-0.30, step), (0.30, -step)):
            foot = (hip[0] + lx * scale, cy + scale * 0.62 + lift)
            knee = ((hip[0] + foot[0]) / 2, (hip[1] + foot[1]) / 2)
            d.line([hip, knee, foot], fill=ink, width=width, joint="curve")


# ------------------------------------------------------------------- charts
def _chart_axes(d, x, y, w, h, style):
    for i in range(5):
        gy = y + h - h * i / 4
        d.line([x, gy, x + w, gy], fill=with_alpha(panel_ink(style), 36), width=1)
    d.line([x, y + h, x + w, y + h], fill=with_alpha(panel_ink(style), 130), width=3)


def bar_chart(d, x, y, w, h, values, labels, style, progress):
    """Staggered growing bars with value counters and rounded tops."""
    _chart_axes(d, x, y, w, h, style)
    peak = max(values) if values else 1
    slot = w / max(len(values), 1)
    fnt = font("sans", max(18, int(h * 0.085)))
    for i, (value, label) in enumerate(zip(values, labels)):
        p = ease_out_back(entrance(progress, delay=i * 0.10, span=0.55))
        bh = max(10.0, h * 0.82 * (value / peak) * clamp01(p))
        bx = x + i * slot + slot * 0.17
        bw = slot * 0.66
        color = style.accent if i % 2 == 0 else style.accent2
        # Shadow + gradient-ish two-tone bar.
        br = max(1, int(min(10, bh / 2 - 2, bw / 2 - 2)))
        d.rounded_rectangle([bx + 5, y + h - bh + 6, bx + bw + 5, y + h + 4],
                            radius=br, fill=(0, 0, 0, 55))
        d.rounded_rectangle([bx, y + h - bh, bx + bw, y + h],
                            radius=br, fill=color)
        d.rounded_rectangle([bx, y + h - bh, bx + bw * 0.42, y + h],
                            radius=max(1, int(min(br, bw * 0.21 - 1))),
                            fill=with_alpha((255, 255, 255), 52))
        shown = value * clamp01(p)
        d.text((bx + bw / 2, y + h - bh - 12),
               f"{shown:.0f}" if float(value).is_integer() else f"{shown:.1f}",
               font=fnt, fill=panel_ink(style), anchor="mb")
        if label:
            d.text((bx + bw / 2, y + h + 12), str(label), font=fnt,
                   fill=panel_ink(style), anchor="ma")


def line_chart(d, x, y, w, h, values, labels, style, progress):
    """Self-drawing line with area fill and popping point markers."""
    _chart_axes(d, x, y, w, h, style)
    if len(values) < 2:
        return
    peak, floor = max(values), min(min(values), 0)
    span = max(peak - floor, 1e-9)
    pts = []
    for i, v in enumerate(values):
        px = x + w * i / (len(values) - 1)
        py = y + h - h * 0.86 * (v - floor) / span - h * 0.04
        pts.append((px, py))
    draw_p = ease_in_out(clamp01(progress * 1.25))
    total_len = sum(math.dist(pts[i], pts[i + 1])
                    for i in range(len(pts) - 1))
    budget = total_len * draw_p
    drawn = [pts[0]]
    for i in range(len(pts) - 1):
        seg = math.dist(pts[i], pts[i + 1])
        if budget >= seg:
            drawn.append(pts[i + 1])
            budget -= seg
        else:
            t = budget / max(seg, 1e-9)
            drawn.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t,
                          pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t))
            break
    if len(drawn) >= 2:
        d.polygon(drawn + [(drawn[-1][0], y + h), (drawn[0][0], y + h)],
                  fill=with_alpha(style.accent, 70))
        d.line(drawn, fill=style.accent2, width=max(4, int(h * 0.014)),
               joint="curve")
    fnt = font("sans", max(18, int(h * 0.085)))
    for i, (px, py) in enumerate(pts):
        p = entrance(progress, delay=0.15 + i * 0.12, span=0.4)
        if p <= 0:
            continue
        r = h * 0.028 * clamp01(p)
        d.ellipse([px - r, py - r, px + r, py + r], fill=style.panel,
                  outline=style.accent2, width=max(3, int(h * 0.008)))
        if i < len(labels) and labels[i]:
            d.text((px, y + h + 12), str(labels[i]), font=fnt,
                   fill=panel_ink(style), anchor="ma")


# ------------------------------------------------------------- stat counter
_STAT_RE = re.compile(r"^(\D*?)(\d[\d,]*(?:\.\d+)?)(.*)$")


def animated_stat(text, progress):
    """Count numbers up: '60M COPIES' at p=0.5 -> '30M COPIES'.
    Non-numeric stats pass through unchanged."""
    m = _STAT_RE.match(str(text).strip())
    if not m:
        return str(text)
    prefix, number, suffix = m.groups()
    target = float(number.replace(",", ""))
    decimals = len(number.split(".")[1]) if "." in number else 0
    p = ease_out(clamp01(progress * 1.5))
    value = target * p
    if decimals:
        shown = f"{value:,.{decimals}f}"
    else:
        shown = f"{int(round(value)):,}"
    return f"{prefix}{shown}{suffix}"


# ----------------------------------------------------------------- captions
def caption_chunks(words, max_words=8):
    """Split narration into short spoken phrases. Breaks early at
    punctuation so a caption never straddles a clause boundary."""
    chunks, current = [], []
    for word in words:
        current.append(word)
        clause_end = word.rstrip("\"')]").endswith((",", ";", ":", "—", "-"))
        if len(current) >= max_words or (clause_end and len(current) >= 3):
            chunks.append(current)
            current = []
    if current:
        if chunks and len(current) <= 2:
            chunks[-1].extend(current)
        else:
            chunks.append(current)
    return chunks


def caption_layout(words, progress, measure, max_width, max_words=8):
    """Pick the phrase chunk on screen at `progress`.

    `measure(text) -> px` keeps this pure/testable. Returns
    (shown_words, start_index, active_index). Chunks shrink from the
    end only if a single phrase still exceeds max_width.
    """
    chunks = caption_chunks(words, max_words=max_words)
    active = min(len(words) - 1, int(progress * len(words)))
    start = 0
    for chunk in chunks:
        if start + len(chunk) > active:
            shown = list(chunk)
            while len(shown) > 2 and measure(" ".join(shown)) > max_width:
                shown.pop()
            return shown, start, active
        start += len(chunk)
    return list(chunks[-1]), len(words) - len(chunks[-1]), active


def _bottom_scrim(img, dark):
    """Soft gradient fade along the bottom edge so caption text stays
    readable over any scene -- no box, no border, no pill."""
    w, h = img.size
    scrim_h = int(h * 0.24)
    layer = Image.new("RGBA", (1, scrim_h))
    px = layer.load()
    base = (4, 6, 10) if dark else (250, 249, 246)
    peak = 150 if dark else 165
    for y in range(scrim_h):
        t = y / max(scrim_h - 1, 1)
        px[0, y] = base + (int(peak * t * t),)
    img.paste(Image.alpha_composite(
        img.crop((0, h - scrim_h, w, h)).convert("RGBA"),
        layer.resize((w, scrim_h))), (0, h - scrim_h))


def captions(img, scene, progress, style):
    """Explainer-style bottom captions: clean semibold text over a soft
    scrim. No pill, no border. Spoken words are full-strength, upcoming
    words are dimmed, and the active word takes the accent colour with
    a thin underline that sweeps as the word is spoken."""
    w, h = img.size
    words = scene.words
    if not words:
        return
    vertical = h > w
    size = max(26, int(h * (0.030 if vertical else 0.037)))
    fnt = font("caption", size)
    d = ImageDraw.Draw(img, "RGBA")
    max_width = w * (0.86 if vertical else 0.78)
    shown, start, active = caption_layout(
        words, progress, lambda s: d.textlength(s, font=fnt), max_width,
        max_words=6 if vertical else 8)
    # Shrink the type rather than the phrase if it still overflows.
    while size > 20 and d.textlength(" ".join(shown), font=fnt) > max_width:
        size = int(size * 0.94)
        fnt = font("caption", size)
    _bottom_scrim(img, style.dark)
    d = ImageDraw.Draw(img, "RGBA")
    space = d.textlength(" ", font=fnt)
    widths = [d.textlength(word, font=fnt) for word in shown]
    total = sum(widths) + space * (len(shown) - 1)
    # Phrase fades/rises in over its first moments, then rests.
    phrase_p = clamp01((progress * len(words) - start) / 1.6)
    fade = ease_out(phrase_p)
    rise = (1 - fade) * h * 0.012
    baseline = h - h * (0.055 if vertical else 0.062) + rise
    x = (w - total) / 2
    if style.dark:
        base_ink, active_ink = (248, 250, 252), style.accent
        shadow = (0, 0, 0)
    else:
        base_ink, active_ink = style.ink, style.accent2
        shadow = (255, 255, 255)
    word_frac = clamp01(progress * len(words) - active)
    for i, word in enumerate(shown):
        idx = start + i
        if idx == active:
            colour, alpha = active_ink, 255
        elif idx < active:
            colour, alpha = base_ink, 255
        else:
            colour, alpha = base_ink, 150
        alpha = int(alpha * fade)
        # Soft shadow only -- readability without a box.
        d.text((x, baseline + max(2, size * 0.06)), word, font=fnt,
               fill=with_alpha(shadow, int(alpha * 0.55)), anchor="ls")
        d.text((x, baseline), word, font=fnt,
               fill=with_alpha(colour, alpha), anchor="ls")
        if idx == active:
            uw = widths[i] * ease_out(word_frac)
            uy = baseline + size * 0.16
            ur = max(1, int(size * 0.035))
            d.rounded_rectangle(
                [x, uy, x + max(uw, 2 * ur + 2),
                 uy + max(3, int(size * 0.07))],
                radius=ur,
                fill=with_alpha(active_ink, int(230 * fade)))
        x += widths[i] + space
