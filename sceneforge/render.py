"""Scene rendering + ffmpeg assembly.

Timing model: every scene lasts exactly as long as its narration
sentence. With TTS audio the measured sentence duration drives the cut;
without audio, duration is estimated from word count. Scenes enter with
eased motion (slide / fade / pop / scale) and hand over with short
fade / wipe / slide transitions that never extend a sentence.
"""
import math
import os
import subprocess
import wave

from PIL import Image, ImageDraw

from . import draw as D
from .styles import get_style

PRESETS = {
    "1080p": (1920, 1080), "720p": (1280, 720), "1440p": (2560, 1440),
    "shorts": (1080, 1920), "square": (1080, 1080), "vertical": (1080, 1920),
}
TRANSITIONS = ("fade", "wipe", "slide", "cut")


def estimate_duration(text: str, wpm: int = 155) -> float:
    words = max(1, len(text.split()))
    return max(1.6, words / wpm * 60 + 0.25)


def audio_duration(path: str) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", path], capture_output=True, text=True)
    try:
        return float(out.stdout.strip())
    except ValueError:
        return 0.0


def _fit_font(draw, text, kind, size, max_width):
    """Shrink font until the longest word/line fits."""
    while size > 18:
        fnt = D.font(kind, size)
        if draw.textlength(text, font=fnt) <= max_width:
            return fnt, size
        size = int(size * 0.92)
    return D.font(kind, size), size


def _headline_block(img, scene, style, progress, top_ratio=0.16,
                    ink_override=None):
    w, h = img.size
    d = ImageDraw.Draw(img, "RGBA")
    vertical = h > w
    size = int(h * (0.054 if vertical else 0.088))
    fnt = D.font(style.headline_font, size)
    lines = D.wrap(d, scene.headline, fnt, w * 0.86)[:3]
    # Kicker pill pops in first.
    y = h * top_ratio
    if scene.kicker:
        kp = D.entrance(progress, delay=0.0, span=0.35)
        if kp > 0:
            ksize = max(20, int(size * 0.34))
            label = scene.kicker.upper()
            tw = d.textlength(label, font=D.font("sans", ksize))
            pw = (tw + ksize * 1.6) * max(0.2, D.clamp01(kp))
            ph = ksize * 1.8
            D.shadow_card(img, [w / 2 - pw / 2, y - ph - size * 0.28,
                                w / 2 + pw / 2, y - size * 0.28],
                          radius=max(1, int(ph / 2) - 1), fill=style.accent2,
                          shadow_alpha=80, blur=10, offset=(0, 5))
            d = ImageDraw.Draw(img, "RGBA")
            if kp > 0.55:
                d.text((w / 2, y - size * 0.28 - ph / 2), label,
                       font=D.font("sans", ksize), fill=style.panel,
                       anchor="mm")
    for li, line in enumerate(lines):
        # Per-line slide-up + fade entrance, staggered.
        p = D.entrance(progress, delay=0.05 + li * 0.09, span=0.5,
                       ease=D.ease_out)
        if p <= 0:
            y += size * 1.14
            continue
        slide = (1 - p) * h * 0.045
        alpha = int(255 * D.clamp01(p * 1.4))
        tw = d.textlength(line, font=fnt)
        ly = y + slide
        if li == 0 and style.name in ("vox", "newspaper", "gradientpop"):
            # Highlight bar sweeps in behind the first line.
            sweep = D.ease_out(D.clamp01((progress - 0.08) / 0.45))
            bw = (tw + 30) * sweep
            bar_col = style.accent if style.name != "newspaper" \
                else style.accent
            d.rounded_rectangle([w / 2 - bw / 2, ly + size * 0.06,
                                 w / 2 + bw / 2, ly + size * 1.04],
                                radius=int(size * 0.14),
                                fill=D.with_alpha(bar_col, alpha))
        ink = ink_override or style.ink
        if style.name == "gradientpop" and li == 0 and not ink_override:
            ink = (20, 20, 40)
        if style.name == "newspaper" and li == 0 and not ink_override:
            ink = style.panel
        # Soft text shadow for depth on every style.
        d.text((w / 2 + 3, ly + 4), line, font=fnt,
               fill=(0, 0, 0, int(alpha * 0.28)), anchor="ma")
        stroke = max(1, int(size * 0.045)) if style.dark else 0
        d.text((w / 2, ly), line, font=fnt,
               fill=D.with_alpha(ink, alpha), anchor="ma",
               stroke_width=stroke,
               stroke_fill=D.with_alpha(style.bg, alpha) if stroke else None)
        y += size * 1.14
    # Accent underline grows with the sentence.
    uw = w * 0.34 * D.ease_out(D.clamp01(progress * 2.2))
    if uw > 4:
        uh = max(6, size * 0.13)
        d.rounded_rectangle([w / 2 - uw / 2, y + size * 0.16,
                             w / 2 + uw / 2, y + size * 0.16 + uh],
                            radius=max(1, int(min(6, uw / 2 - 1, uh / 2 - 1))),
                            fill=style.accent2)
    return y


def _chapter_label(img, scene, style, index, total, progress):
    """Top-left chapter chip: 03 / 12 + kicker or kind."""
    w, h = img.size
    p = D.entrance(progress, span=0.4, ease=D.ease_out)
    if p <= 0:
        return
    size = max(20, int(h * 0.026))
    label = f"{index + 1:02d} / {total:02d}"
    d = ImageDraw.Draw(img, "RGBA")
    fnt = D.font("mono", size)
    tw = d.textlength(label, font=fnt)
    pw, ph = tw + size * 1.5, size * 1.9
    x0 = w * 0.035 - (1 - p) * w * 0.05
    y0 = h * 0.035
    fill = style.panel if not style.dark else style.caption_bg
    D.shadow_card(img, [x0, y0, x0 + pw, y0 + ph], radius=max(1, int(ph / 2) - 1),
                  fill=fill, shadow_alpha=70, blur=10, offset=(0, 4),
                  outline=D.with_alpha(style.accent2, 160), outline_width=2)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([x0 + size * 0.42, y0 + ph / 2 - size * 0.16,
               x0 + size * 0.74, y0 + ph / 2 + size * 0.16],
              fill=style.accent2)
    d.text((x0 + size * 0.95, y0 + ph / 2), label, font=fnt,
           fill=style.ink, anchor="lm")


def render_frame(scene, style, size, t, index=0, total=1):
    w, h = size
    progress = min(1.0, t / scene.duration) if scene.duration else 0
    img = D.background(style, w, h, seed=11 + index)
    d = ImageDraw.Draw(img, "RGBA")
    vertical = h > w
    kind = scene.kind

    if kind == "title":
        _headline_block(img, scene, style, progress, top_ratio=0.36)
        # Animated ring + orbiting dots under the title.
        cx, cy = w / 2, h * (0.66 if not vertical else 0.62)
        r = h * 0.115 * (1 + 0.06 * math.sin(t * 2.6))
        d = ImageDraw.Draw(img, "RGBA")
        d.ellipse([cx - r, cy - r, cx + r, cy + r],
                  outline=style.accent2, width=max(5, int(h * 0.009)))
        for i in range(3):
            ang = t * 1.4 + i * 2.094
            ox, oy = cx + math.cos(ang) * r * 1.45, cy + math.sin(ang) * r * 0.6
            d.ellipse([ox - h * 0.016, oy - h * 0.016,
                       ox + h * 0.016, oy + h * 0.016], fill=style.accent)
    elif kind == "stat" and scene.data.get("stat"):
        _headline_block(img, scene, style, progress, top_ratio=0.13)
        cy = h * (0.54 if vertical else 0.60)
        # Progress ring behind the counting number.
        ring_r = h * (0.135 if vertical else 0.175)
        bbox = [w / 2 - ring_r, cy - ring_r, w / 2 + ring_r, cy + ring_r]
        d = ImageDraw.Draw(img, "RGBA")
        d.ellipse(bbox, outline=D.with_alpha(style.ink, 40),
                  width=max(8, int(h * 0.016)))
        sweep = 360 * D.ease_out(D.clamp01(progress * 1.5))
        if sweep > 2:
            d.arc(bbox, start=-90, end=-90 + sweep, fill=style.accent2,
                  width=max(8, int(h * 0.016)))
        stat = D.animated_stat(str(scene.data["stat"]).upper(), progress)
        pop = 0.86 + 0.14 * D.ease_out_back(D.clamp01(progress * 2.2))
        big_size = int(h * (0.105 if vertical else 0.185) * pop)
        fnt, big_size = _fit_font(d, stat, style.headline_font, big_size,
                                  w * 0.80)
        d.text((w / 2 + 4, cy + 5), stat, font=fnt,
               fill=(0, 0, 0, 70), anchor="mm")
        d.text((w / 2, cy), stat, font=fnt, fill=style.accent2, anchor="mm",
               stroke_width=max(2, int(h * 0.004)),
               stroke_fill=style.ink if not style.dark else style.panel)
        if scene.data.get("stat_label"):
            D.pill(img, w / 2, cy + ring_r + h * 0.042,
                   str(scene.data["stat_label"]).upper(), style,
                   max(22, int(h * 0.030)))
    elif kind == "comparison" and scene.data.get("left"):
        _headline_block(img, scene, style, progress, top_ratio=0.12)
        cy = h * (0.54 if vertical else 0.62)
        bw, bh = w * 0.395, h * (0.17 if vertical else 0.32)
        for i, key in enumerate(("left", "right")):
            # Cards slide in from opposite sides with overshoot.
            p = D.entrance(progress, delay=i * 0.14, span=0.55)
            if p <= 0:
                continue
            slide = (1 - D.clamp01(p)) * w * 0.16 * (-1 if i == 0 else 1)
            x0 = w * (0.045 if i == 0 else 0.56) + slide
            col = style.accent if i == 0 else style.accent2
            D.shadow_card(img, [x0, cy - bh / 2, x0 + bw, cy + bh / 2],
                          radius=int(h * 0.028), fill=col,
                          shadow_alpha=100, blur=16, offset=(0, 9))
            d = ImageDraw.Draw(img, "RGBA")
            # Inner sheen + big side label.
            d.rounded_rectangle([x0 + 10, cy - bh / 2 + 10,
                                 x0 + bw - 10, cy - bh / 2 + bh * 0.30],
                                radius=int(h * 0.02),
                                fill=(255, 255, 255, 46))
            fnt = D.font("display", int(h * (0.036 if vertical else 0.054)))
            lines = D.wrap(d, scene.data[key], fnt, bw * 0.86)[:3]
            ly = cy - len(lines) * h * 0.032
            text_col = style.ink if (i == 0 and style.name in
                                     ("vox", "gradientpop", "neon")) \
                else style.panel
            if style.name == "neon" and i == 0:
                text_col = (6, 20, 16)
            for line in lines:
                d.text((x0 + bw / 2, ly), line, font=fnt, fill=text_col,
                       anchor="ma")
                ly += h * (0.045 if vertical else 0.064)
        # VS badge pops with bounce.
        vp = D.ease_out_bounce(D.clamp01((progress - 0.30) / 0.5))
        if vp > 0:
            vr = h * 0.062 * max(0.05, vp)
            d = ImageDraw.Draw(img, "RGBA")
            d.ellipse([w / 2 - vr, cy - vr + 6, w / 2 + vr, cy + vr + 6],
                      fill=(0, 0, 0, 80))
            d.ellipse([w / 2 - vr, cy - vr, w / 2 + vr, cy + vr],
                      fill=style.ink, outline=style.panel,
                      width=max(3, int(h * 0.006)))
            if vp > 0.5:
                d.text((w / 2, cy), "VS",
                       font=D.font("display", int(h * 0.058)),
                       fill=style.panel, anchor="mm")
    elif kind == "list" and scene.data.get("items"):
        y = _headline_block(img, scene, style, progress, top_ratio=0.11)
        fnt = D.font("sans", int(h * (0.037 if vertical else 0.052)))
        y += h * 0.055
        row_h = h * (0.082 if vertical else 0.115)
        for i, item in enumerate(scene.data["items"][:5]):
            p = D.entrance(progress, delay=i * 0.16, span=0.5)
            if p <= 0:
                y += row_h
                continue
            slide = (1 - D.clamp01(p)) * w * 0.07
            x0 = w * (0.10 if vertical else 0.17) + slide
            x1 = w * (0.90 if vertical else 0.83) + slide
            card_h = row_h * 0.80
            D.shadow_card(img, [x0, y, x1, y + card_h],
                          radius=max(1, int(card_h / 2) - 1),
                          fill=style.panel if not style.dark
                          else style.caption_bg,
                          shadow_alpha=75, blur=12, offset=(0, 6),
                          outline=D.with_alpha(style.accent2, 110),
                          outline_width=2)
            d = ImageDraw.Draw(img, "RGBA")
            check_p = D.clamp01((progress - i * 0.16 - 0.12) / 0.45)
            D.checkmark(d, x0 + card_h * 0.62, y + card_h / 2,
                        card_h * 0.30,
                        style.accent2 if i % 2 == 0 else style.accent,
                        progress=check_p)
            d.text((x0 + card_h * 1.25, y + card_h / 2), item, font=fnt,
                   fill=D.panel_ink(style) if not style.dark
                   else style.ink, anchor="lm")
            y += row_h
    elif kind == "chart" and scene.data.get("values"):
        _headline_block(img, scene, style, progress, top_ratio=0.11)
        # Chart sits on a shadow card.
        cx0, cy0 = w * 0.09, h * (0.34 if vertical else 0.32)
        cx1, cy1 = w * 0.91, h * (0.80 if vertical else 0.84)
        p = D.entrance(progress, span=0.45, ease=D.ease_out)
        lift = (1 - p) * h * 0.03
        D.shadow_card(img, [cx0, cy0 + lift, cx1, cy1 + lift],
                      radius=int(h * 0.03),
                      fill=style.panel if not style.dark else style.panel,
                      shadow_alpha=90, blur=18, offset=(0, 10))
        d = ImageDraw.Draw(img, "RGBA")
        chart_fn = D.line_chart if scene.data.get("chart") == "line" \
            else D.bar_chart
        chart_fn(d, cx0 + w * 0.05, cy0 + h * 0.05 + lift,
                 (cx1 - cx0) - w * 0.10, (cy1 - cy0) - h * 0.14,
                 [float(v) for v in scene.data["values"]],
                 scene.data.get("labels", []), style, progress)
    elif kind == "quote":
        # Quote card with giant mark, serif text, attribution pill.
        p = D.entrance(progress, span=0.55)
        scale = 0.94 + 0.06 * D.clamp01(p)
        cw, ch = w * 0.80 * scale, h * (0.46 if vertical else 0.52) * scale
        cx0, cy0 = w / 2 - cw / 2, h * 0.30
        D.shadow_card(img, [cx0, cy0, cx0 + cw, cy0 + ch],
                      radius=int(h * 0.035),
                      fill=style.panel if not style.dark else style.panel,
                      shadow_alpha=100, blur=20, offset=(0, 12),
                      outline=D.with_alpha(style.accent, 160), outline_width=3)
        d = ImageDraw.Draw(img, "RGBA")
        qf = D.font("serif", int(h * 0.20))
        d.text((cx0 + cw * 0.06, cy0 - h * 0.015), "\u201c", font=qf,
               fill=style.accent2)
        _headline_block(img, scene, style, progress,
                        top_ratio=0.40 if vertical else 0.42,
                        ink_override=D.panel_ink(style))
        if scene.data.get("attribution"):
            D.pill(img, w / 2, cy0 + ch + h * 0.055,
                   str(scene.data["attribution"]).upper(), style,
                   max(22, int(h * 0.030)))
    else:  # headline / stickman / outro
        _headline_block(img, scene, style, progress,
                        top_ratio=0.13 if vertical else 0.15)
        d = ImageDraw.Draw(img, "RGBA")
        if style.name == "stickman" or kind == "stickman":
            scale = h * (0.30 if vertical else 0.42)
            # Entrance: figure hops in from below.
            hop = (1 - D.ease_out_bounce(D.clamp01(progress * 2.4))) \
                * h * 0.10
            D.stick_figure(d, w / 2, h * (0.58 if vertical else 0.62) + hop,
                           scale, style.ink, pose=scene.pose, t=t,
                           width=max(6, int(h * 0.009)),
                           accent=style.accent2)
        else:
            cx, cy = w / 2, h * (0.62 if vertical else 0.65)
            # Concentric pulsing rings + orbiting dots + centre disc.
            for i in range(3):
                r = h * (0.075 + i * 0.045) * (1 + 0.04 * math.sin(t * 2.4 - i))
                d.ellipse([cx - r, cy - r, cx + r, cy + r],
                          outline=D.with_alpha(
                              style.accent2, 200 - i * 55),
                          width=max(4, int(h * 0.007)))
            r0 = h * 0.055 * (1 + 0.07 * math.sin(t * 3.0))
            d.ellipse([cx - r0, cy - r0 + 5, cx + r0, cy + r0 + 5],
                      fill=(0, 0, 0, 70))
            d.ellipse([cx - r0, cy - r0, cx + r0, cy + r0],
                      fill=style.accent)
            for i in range(4):
                ang = t * 1.1 + i * math.pi / 2
                rr = h * 0.165
                ox, oy = cx + math.cos(ang) * rr, cy + math.sin(ang) * rr * 0.52
                dr = h * 0.017
                d.ellipse([ox - dr, oy - dr, ox + dr, oy + dr],
                          fill=style.accent2 if i % 2 else style.accent)

    _chapter_label(img, scene, style, index, total, progress)
    # Progress bar: track + gradient-ish fill + end dot.
    d = ImageDraw.Draw(img, "RGBA")
    bar_h = max(6, int(h * 0.009))
    d.rectangle([0, 0, w, bar_h], fill=D.with_alpha(style.ink, 42))
    fill_w = w * ((index + progress) / max(total, 1))
    if fill_w > 2:
        d.rectangle([0, 0, fill_w, bar_h], fill=style.accent2)
        d.rectangle([0, 0, fill_w, bar_h // 2],
                    fill=D.with_alpha((255, 255, 255), 70))
        dr = bar_h * 1.15
        d.ellipse([fill_w - dr, bar_h / 2 - dr, fill_w + dr, bar_h / 2 + dr],
                  fill=style.accent, outline=style.ink, width=2)
    D.captions(img, scene, progress, style)
    return img


def apply_transition(prev, current, kind, p):
    """Blend previous scene's last frame into current over p in 0..1.
    Runs inside the new sentence, so scene timing never stretches."""
    if prev is None or kind == "cut" or p >= 1.0:
        return current
    p = D.ease_in_out(D.clamp01(p))
    w, h = current.size
    if kind == "fade":
        return Image.blend(prev, current, p)
    if kind == "wipe":
        x = int(w * p)
        out = prev.copy()
        if x > 0:
            out.paste(current.crop((0, 0, x, h)), (0, 0))
        d = ImageDraw.Draw(out, "RGBA")
        d.rectangle([max(0, x - 4), 0, x + 4, h], fill=(255, 255, 255, 200))
        return out
    if kind == "slide":
        offset = int(w * (1 - p))
        out = Image.new("RGB", (w, h))
        out.paste(prev, (-int(w * p), 0))
        out.paste(current, (offset, 0))
        return out
    return current


def make_thumbnail(title, style_name="vox", size=(1280, 720),
                   subtitle=""):
    """Bold style-matched thumbnail: huge display type, highlight bars,
    hard shadow, accent badge. Built to be read at phone size."""
    style = get_style(style_name)
    w, h = size
    img = D.background(style, w, h, seed=99)
    d = ImageDraw.Draw(img, "RGBA")
    size_px = int(h * 0.165)
    lines = D.wrap(d, title.upper(), D.font(style.headline_font, size_px),
                   w * 0.88)[:3]
    # Auto-shrink if a line is too wide.
    while size_px > 40 and any(
            d.textlength(ln, font=D.font(style.headline_font, size_px))
            > w * 0.90 for ln in lines):
        size_px = int(size_px * 0.93)
        lines = D.wrap(d, title.upper(),
                       D.font(style.headline_font, size_px), w * 0.88)[:3]
    fnt = D.font(style.headline_font, size_px)
    block_h = len(lines) * size_px * 1.12
    y = h * 0.50 - block_h / 2
    for li, line in enumerate(lines):
        tw = d.textlength(line, font=fnt)
        # Highlight bar (alternating accent) + hard offset shadow.
        bar = style.accent if li % 2 == 0 else style.accent2
        d.rounded_rectangle([w / 2 - tw / 2 - 22 + 8, y + size_px * 0.04 + 9,
                             w / 2 + tw / 2 + 22 + 8, y + size_px * 1.06 + 9],
                            radius=int(size_px * 0.16),
                            fill=(0, 0, 0, 110))
        d.rounded_rectangle([w / 2 - tw / 2 - 22, y + size_px * 0.04,
                             w / 2 + tw / 2 + 22, y + size_px * 1.06],
                            radius=int(size_px * 0.16), fill=bar)
        ink = style.ink
        if bar == style.accent2 and style.name not in ("gradientpop",):
            ink = style.panel
        if style.name == "gradientpop" and li % 2 == 1:
            ink = (255, 255, 255)
        if style.name == "neon" and li % 2 == 0:
            ink = (6, 20, 16)
        d.text((w / 2, y), line, font=fnt, fill=ink, anchor="ma",
               stroke_width=max(1, int(size_px * 0.03)),
               stroke_fill=ink)
        y += size_px * 1.12
    if subtitle:
        D.pill(img, w / 2, min(h * 0.90, y + h * 0.075),
               subtitle.upper(), style, max(26, int(h * 0.052)),
               fill=style.ink if not style.dark else style.accent2,
               ink=style.panel)
    return img


def synth_pad(path, seconds, sample_rate=44100):
    """Quiet copyright-free synth pad bed (original generated audio)."""
    import struct
    frames = int(seconds * sample_rate)
    chords = [(110.0, 164.8, 220.0), (98.0, 146.8, 196.0),
              (87.3, 130.8, 174.6), (98.0, 123.5, 164.8)]
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        buf = bytearray()
        for i in range(frames):
            t = i / sample_rate
            chord = chords[int(t // 4) % len(chords)]
            fade = min(1.0, t / 1.5, max(0.0, (seconds - t) / 1.5))
            val = sum(math.sin(2 * math.pi * f * t) for f in chord) / 3
            val *= 0.10 * fade * (0.85 + 0.15 * math.sin(2 * math.pi * 0.1 * t))
            buf += struct.pack("<h", int(max(-1, min(1, val)) * 32767))
        wf.writeframes(bytes(buf))
    return path




def synth_pad(path, seconds, sample_rate=44100):
    """Quiet copyright-free synth pad bed (original generated audio)."""
    import struct
    frames = int(seconds * sample_rate)
    chords = [(110.0, 164.8, 220.0), (98.0, 146.8, 196.0),
              (87.3, 130.8, 174.6), (98.0, 123.5, 164.8)]
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        buf = bytearray()
        for i in range(frames):
            t = i / sample_rate
            chord = chords[int(t // 4) % len(chords)]
            fade = min(1.0, t / 1.5, max(0.0, (seconds - t) / 1.5))
            val = sum(math.sin(2 * math.pi * f * t) for f in chord) / 3
            val *= 0.10 * fade * (0.85 + 0.15 * math.sin(2 * math.pi * 0.1 * t))
            buf += struct.pack("<h", int(max(-1, min(1, val)) * 32767))
        wf.writeframes(bytes(buf))
    return path



def _loudnorm_filter(audio_inputs):
    """Two-pass loudnorm: measure the mix first, then apply linear
    correction so output lands on -14 LUFS instead of drifting low."""
    import json as _json
    import re as _re
    cmd = ["ffmpeg", "-hide_banner"]
    for path, _vol in audio_inputs:
        cmd += ["-i", path]
    if len(audio_inputs) == 2:
        graph = ("[0:a]volume=1.0[v];[1:a]volume=0.55[p];"
                 "[v][p]amix=inputs=2:duration=first:dropout_transition=0,"
                 "acompressor=threshold=-24dB:ratio=6:attack=5:release=120,loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json[a]")
    else:
        graph = "[0:a]acompressor=threshold=-24dB:ratio=6:attack=5:release=120,loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json[a]"
    cmd += ["-filter_complex", graph, "-map", "[a]", "-f", "null", "-"]
    out = subprocess.run(cmd, capture_output=True, text=True).stderr
    m = _re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", out, _re.S)
    if not m:
        return "acompressor=threshold=-24dB:ratio=6:attack=5:release=120,loudnorm=I=-14:TP=-1.5:LRA=11"
    d = _json.loads(m.group(0))
    return ("acompressor=threshold=-24dB:ratio=6:attack=5:release=120,loudnorm=I=-14:TP=-1.5:LRA=11"
            f":measured_I={d['input_i']}:measured_TP={d['input_tp']}"
            f":measured_LRA={d['input_lra']}"
            f":measured_thresh={d['input_thresh']}"
            f":offset={d['target_offset']}:linear=true")

def render_video(scenes, out_path, style_name="vox", preset="1080p",
                 fps=30, audio_path=None, music=True, crf=18,
                 transition="fade", transition_seconds=0.35):
    style = get_style(style_name)
    size = PRESETS[preset]
    for scene in scenes:
        if not scene.duration:
            scene.duration = estimate_duration(scene.text)
    total = sum(s.duration for s in scenes)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)

    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{size[0]}x{size[1]}", "-r", str(fps), "-i", "-"]
    inputs = []
    if audio_path:
        cmd += ["-i", audio_path]
        inputs.append("voice")
    pad_path = None
    if music:
        pad_path = out_path + ".pad.wav"
        synth_pad(pad_path, total + 0.5)
        cmd += ["-i", pad_path]
        inputs.append("pad")

    if inputs:
        audio_inputs = []
        if audio_path:
            audio_inputs.append((audio_path, 1.0))
        if pad_path:
            audio_inputs.append((pad_path, 0.55))
        loud = _loudnorm_filter(audio_inputs)
        if inputs == ["voice", "pad"]:
            filt = ("[1:a]volume=1.0[v];[2:a]volume=0.55[p];"
                    "[v][p]amix=inputs=2:duration=first:"
                    f"dropout_transition=0,{loud}[a]")
        else:
            filt = f"[1:a]{loud}[a]"
        cmd += ["-filter_complex", filt, "-map", "0:v", "-map", "[a]"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", str(crf),
            "-preset", "medium", "-r", str(fps),
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-t", f"{total:.3f}", "-movflags", "+faststart", out_path]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.PIPE)
    try:
        prev_frame = None
        trans_frames = max(1, int(round(transition_seconds * fps)))
        for index, scene in enumerate(scenes):
            frames = max(1, int(round(scene.duration * fps)))
            for f in range(frames):
                frame = render_frame(scene, style, size, f / fps,
                                     index, len(scenes))
                if prev_frame is not None and f < trans_frames:
                    frame = apply_transition(
                        prev_frame, frame, transition,
                        (f + 1) / trans_frames)
                if f == frames - 1:
                    prev_frame = render_frame(
                        scene, style, size, (frames - 1) / fps,
                        index, len(scenes))
                proc.stdin.write(frame.tobytes())
        proc.stdin.close()
    except BrokenPipeError:
        pass
    err = proc.stderr.read().decode(errors="ignore")
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg failed:\n{err[-2000:]}")
    if pad_path and os.path.exists(pad_path):
        os.remove(pad_path)
    return out_path
