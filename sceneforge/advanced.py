"""Cinema-grade scene painters (v3).

Design language, learned by studying polished explainer channels:
a real subject in the frame (isometric room, layered cable, globe,
towers), cinematic light and shadow, restrained palette, generous
negative space, left-aligned editorial typography, thin leader-line
labels. Fewer, more beautiful scenes beat many noisy ones.
All drawing is original Pillow code; no assets, no browser.
"""
import math
import random

from PIL import Image, ImageDraw, ImageFilter

from . import draw as D


# ------------------------------------------------------------ typography
def letterspaced(d, xy, text, fnt, fill, tracking=6, anchor="la"):
    x, y = xy
    widths = [d.textlength(ch, font=fnt) for ch in text]
    total = sum(widths) + tracking * max(0, len(text) - 1)
    if anchor == "ma":
        x -= total / 2
    elif anchor == "ra":
        x -= total
    for ch, cw in zip(text, widths):
        d.text((x, y), ch, font=fnt, fill=fill, anchor="la")
        x += cw + tracking
    return total


def editorial_headline(img, scene, style, progress, x_ratio=0.07,
                       top_ratio=0.14, max_w_ratio=0.42):
    """Left-aligned documentary type: letterspaced kicker, large
    title-case headline with staggered mask-rise, thin accent rule."""
    w, h = img.size
    vertical = h > w
    if vertical:
        x_ratio, max_w_ratio, top_ratio = 0.08, 0.84, 0.10
    d = ImageDraw.Draw(img, "RGBA")
    x = w * x_ratio
    y = h * top_ratio
    if scene.kicker:
        kp = D.ease_out(D.clamp01(progress * 3))
        ksize = max(18, int(h * 0.021))
        letterspaced(d, (x, y), scene.kicker.upper(),
                     D.font("sans", ksize),
                     D.with_alpha(style.ink, int(150 * kp)),
                     tracking=max(3, ksize // 4))
        y += ksize * 1.9
    title = scene.headline.title() if scene.headline.isupper() \
        else scene.headline
    size = int(h * (0.052 if vertical else 0.072))
    fnt = D.font("headline", size)
    lines = D.wrap(d, title, fnt, w * max_w_ratio)[:4]
    while size > 30 and len(lines) > 3:
        size = int(size * 0.9)
        fnt = D.font("headline", size)
        lines = D.wrap(d, title, fnt, w * max_w_ratio)[:4]
    for li, line in enumerate(lines):
        p = D.ease_out(D.clamp01((progress - 0.06 - li * 0.10) / 0.45))
        if p <= 0:
            y += size * 1.08
            continue
        rise = (1 - p) * size * 0.55
        alpha = int(255 * D.clamp01(p * 1.5))
        d.text((x, y + rise), line, font=fnt,
               fill=D.with_alpha(style.ink, alpha), anchor="la")
        y += size * 1.08
    rule = w * 0.055 * D.ease_out(D.clamp01((progress - 0.25) / 0.4))
    if rule > 3:
        d.rectangle([x, y + size * 0.22, x + rule, y + size * 0.22 + 4],
                    fill=style.accent)
    return y


def leader_label(d, tx, ty, lx, ly, text, style, size, align="left",
                 progress=1.0):
    """Thin leader line from a point on the subject to a small label."""
    p = D.ease_out(D.clamp01(progress))
    if p <= 0:
        return
    ex = tx + (lx - tx) * p
    ey = ty + (ly - ty) * p
    d.line([tx, ty, ex, ey], fill=D.with_alpha(style.ink, 110), width=1)
    r = 4
    d.ellipse([tx - r, ty - r, tx + r, ty + r], fill=style.accent2,
              outline=style.ink, width=1)
    if p > 0.75:
        fnt = D.font("sans", size)
        anchor = "la" if align == "left" else "ra"
        d.text((lx, ly - size * 1.25), text, font=fnt, fill=style.ink,
               anchor=anchor)
        tw = d.textlength(text, font=fnt)
        x0 = lx if align == "left" else lx - tw
        d.line([x0, ly - size * 0.18, x0 + tw, ly - size * 0.18],
               fill=D.with_alpha(style.ink, 70), width=1)


def _glow(img, cx, cy, r, color, alpha=90):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.ellipse([cx - r, cy - r, cx + r, cy + r],
               fill=D.with_alpha(color, alpha))
    img.paste(Image.alpha_composite(
        img.convert("RGBA"),
        layer.filter(ImageFilter.GaussianBlur(max(12, int(r * 0.55))))),
        (0, 0))
    return ImageDraw.Draw(img, "RGBA")


def _shade(color, f):
    return tuple(max(0, min(255, int(c * f))) for c in color[:3])


# --------------------------------------------------------- isometric room
def iso_room(img, scene, style, progress, t):
    """Isometric cutaway room: tiled floor, walls, vault door, desk,
    lamp light cone, standing figure, evidence markers. Camera drifts
    slowly (parallax) and the room builds in with staggered rises."""
    w, h = img.size
    vertical = h > w
    editorial_headline(img, scene, style, progress, max_w_ratio=0.30)
    d = _glow(img, w * 0.68, h * 0.42, h * 0.42, style.accent, 46)
    # Isometric axes.
    cx = w * (0.52 if vertical else 0.68) + math.sin(t * 0.35) * w * 0.006
    cy = h * (0.60 if vertical else 0.58) + math.cos(t * 0.3) * h * 0.004
    u = (w * 0.027) if not vertical else (w * 0.052)  # tile unit
    rise = D.ease_out(D.clamp01(progress * 1.6))

    def iso(x, y, z=0.0):
        return (cx + (x - y) * u * 0.866,
                cy + (x + y) * u * 0.5 - z * u)

    floor = [iso(-6, -4), iso(6, -4), iso(6, 4), iso(-6, 4)]
    # Soft ground shadow.
    sh = [(x, y + u * 0.55) for x, y in floor]
    d.polygon(sh, fill=(0, 0, 0, 90))
    # Slab sides.
    for i in (1, 2):
        a, b = floor[i], floor[(i + 1) % 4]
        d.polygon([a, b, (b[0], b[1] + u * 0.5), (a[0], a[1] + u * 0.5)],
                  fill=_shade(style.panel, 0.55))
    d.polygon(floor, fill=D.mix(style.panel, (190, 202, 218), 0.40))
    # Floor tiles.
    for gx in range(-6, 7):
        d.line([iso(gx, -4), iso(gx, 4)],
               fill=D.with_alpha(style.ink, 36), width=1)
    for gy in range(-4, 5):
        d.line([iso(-6, gy), iso(6, gy)],
               fill=D.with_alpha(style.ink, 36), width=1)
    wall_h = 4.6 * rise
    wall = D.mix(style.panel, (128, 144, 166), 0.42)
    wall2 = D.mix(style.panel, (92, 108, 134), 0.46)
    # Back walls (left + right) with panel lines.
    d.polygon([iso(-6, -4), iso(6, -4), iso(6, -4, wall_h),
               iso(-6, -4, wall_h)], fill=wall2)
    d.polygon([iso(-6, -4), iso(-6, 4), iso(-6, 4, wall_h),
               iso(-6, -4, wall_h)], fill=wall)
    for gx in range(-5, 6, 2):
        d.line([iso(gx, -4), iso(gx, -4, wall_h)],
               fill=D.with_alpha(style.ink, 42), width=1)
    d.line([iso(-6, -4, wall_h), iso(6, -4, wall_h)],
           fill=D.with_alpha(style.ink, 90), width=2)
    d.line([iso(-6, -4, wall_h), iso(-6, 4, wall_h)],
           fill=D.with_alpha(style.ink, 90), width=2)
    # Window glow on left wall.
    win = [iso(-6, -2.6, 1.2), iso(-6, 0.4, 1.2), iso(-6, 0.4, 3.9),
           iso(-6, -2.6, 3.9)]
    d.polygon(win, fill=D.with_alpha(style.accent, 70))
    d.line(win + [win[0]], fill=D.with_alpha(style.ink, 120), width=2)
    # Vault block + round door (front face approximated as ellipse).
    vx, vy = 0.4, -3.2
    top = [iso(vx - 1.5, vy), iso(vx + 1.5, vy), iso(vx + 1.5, vy + 1.1),
           iso(vx - 1.5, vy + 1.1)]
    vh = 3.6 * rise
    d.polygon([top[3], top[2], (top[2][0], top[2][1] - vh * u),
               (top[3][0], top[3][1] - vh * u)], fill=_shade(wall, 0.82))
    d.polygon([(x, y - vh * u) for x, y in top], fill=_shade(wall, 1.08))
    dcx, dcy = iso(vx, vy + 1.12, vh * 0.52)
    dr = u * 1.25
    d.ellipse([dcx - dr * 0.78, dcy - dr, dcx + dr * 0.78, dcy + dr],
              fill=_shade(wall2, 0.7), outline=D.with_alpha(style.ink, 160),
              width=3)
    d.ellipse([dcx - dr * 0.55, dcy - dr * 0.72, dcx + dr * 0.55,
               dcy + dr * 0.72], outline=style.accent2, width=3)
    for i in range(6):
        ang = i * math.pi / 3 + t * 0.25
        d.line([dcx, dcy, dcx + math.cos(ang) * dr * 0.5,
                dcy + math.sin(ang) * dr * 0.66],
               fill=D.with_alpha(style.ink, 170), width=3)
    d.ellipse([dcx - 7, dcy - 7, dcx + 7, dcy + 7], fill=style.accent2)
    # Red laser line at vault base, pulsing.
    pulse = 0.6 + 0.4 * math.sin(t * 5)
    a, b = iso(vx - 1.5, vy + 1.35, 0.25), iso(vx + 1.5, vy + 1.35, 0.25)
    d.line([a, b], fill=D.with_alpha((255, 45, 70), int(220 * pulse)),
           width=3)
    # Desk + lamp + light cone.
    dx, dy = 3.6, -1.4
    dtop = [iso(dx - 1.3, dy - 0.7, 1.05), iso(dx + 1.3, dy - 0.7, 1.05),
            iso(dx + 1.3, dy + 0.7, 1.05), iso(dx - 1.3, dy + 0.7, 1.05)]
    d.polygon([dtop[3], dtop[2], (dtop[2][0], dtop[2][1] + u * 0.95),
               (dtop[3][0], dtop[3][1] + u * 0.95)], fill=_shade(wall2, 0.6))
    d.polygon(dtop, fill=_shade(wall, 0.95))
    lx, ly = iso(dx + 0.7, dy - 0.2, 2.0)
    d.line([iso(dx + 0.7, dy - 0.2, 1.05), (lx, ly)],
           fill=D.with_alpha(style.ink, 200), width=3)
    cone = [(lx, ly), iso(dx - 0.6, dy + 0.9), iso(dx + 1.6, dy + 1.1)]
    d.polygon(cone, fill=D.with_alpha((255, 205, 120), 52))
    d.ellipse([lx - 16, ly - 12, lx + 16, ly + 12], fill=(255, 214, 140))
    d = _glow(img, lx, ly, u * 1.5, (255, 200, 110), 70)
    # Standing figure silhouette.
    fx, fy = iso(-3.4, 0.6)
    fh = u * 2.5
    d.ellipse([fx - u * 0.42, fy + u * 0.08, fx + u * 0.42, fy + u * 0.24],
              fill=(0, 0, 0, 70))
    d.line([fx, fy - fh * 0.72, fx, fy - fh * 0.28],
           fill=(18, 20, 28), width=max(5, int(u * 0.30)))
    d.line([fx, fy - fh * 0.28, fx - u * 0.28, fy],
           fill=(18, 20, 28), width=max(4, int(u * 0.24)))
    d.line([fx, fy - fh * 0.28, fx + u * 0.28, fy],
           fill=(18, 20, 28), width=max(4, int(u * 0.24)))
    d.ellipse([fx - u * 0.22, fy - fh, fx + u * 0.22, fy - fh * 0.76],
              fill=(228, 220, 210))
    # Evidence markers.
    for i, (mx, my) in enumerate([(-1.6, 1.8), (1.2, 2.6), (4.2, 2.2)]):
        mp = D.entrance(progress, delay=0.35 + i * 0.18, span=0.4)
        if mp <= 0:
            continue
        px, py = iso(mx, my)
        s = u * 0.42 * D.clamp01(mp)
        d.polygon([(px, py - s), (px + s * 0.8, py), (px - s * 0.8, py)],
                  fill=(255, 209, 38), outline=(20, 20, 20), width=1)
        d.text((px, py - s * 0.32), str(i + 1),
               font=D.font("sans", max(13, int(u * 0.4))),
               fill=(20, 20, 20), anchor="mm")
    labels = scene.data.get("labels") or []
    size = max(19, int(h * 0.024))
    if len(labels) > 0:
        leader_label(d, dcx, dcy - dr, dcx - w * 0.16, dcy - dr - h * 0.10,
                     str(labels[0]), style, size, "right",
                     D.clamp01((progress - 0.4) / 0.4))
    if len(labels) > 1:
        leader_label(d, lx, ly, lx + w * 0.10, ly - h * 0.09,
                     str(labels[1]), style, size, "left",
                     D.clamp01((progress - 0.55) / 0.4))


# ------------------------------------------------------------ layered cable
def layers(img, scene, style, progress, t):
    """Cutaway layers diagram: concentric bands peeling open, inner
    fibres with travelling light pulses, leader-line labels."""
    w, h = img.size
    vertical = h > w
    editorial_headline(img, scene, style, progress,
                       top_ratio=0.12, max_w_ratio=0.9 if vertical else 0.5)
    d = _glow(img, w * 0.58, h * 0.55, h * 0.40, style.accent, 40)
    cx = w * (0.50 if vertical else 0.56)
    cy = h * (0.62 if vertical else 0.58)
    R = h * (0.20 if vertical else 0.235)
    labels = scene.data.get("labels") or ["Outer jacket", "Steel armor",
                                          "Copper shield", "Glass fibres"]
    bands = [(1.00, (226, 232, 240)), (0.80, (120, 132, 150)),
             (0.62, (184, 110, 66)), (0.44, (26, 30, 40))]
    # Tube body extending right (perspective bands).
    tube_len = w * 0.30
    for i, (rf, col) in enumerate(bands):
        p = D.ease_out(D.clamp01((progress - i * 0.10) / 0.5))
        r = R * rf * max(0.05, p)
        # Side shading: vertical gradient strips.
        steps = 26
        for s in range(steps):
            yy = cy - r + 2 * r * s / steps
            f = 0.55 + 0.65 * math.sin(math.pi * (s + 0.5) / steps)
            d.line([cx, yy, cx + tube_len, yy - tube_len * 0.16],
                   fill=_shade(col, f), width=max(2, int(2 * r / steps) + 1))
        d.ellipse([cx - r * 0.34, cy - r, cx + r * 0.34, cy + r],
                  fill=_shade(col, 0.92),
                  outline=D.with_alpha(style.ink, 90), width=2)
        if i == 1:  # armor ridges
            for k in range(18):
                ang = k / 18 * 2 * math.pi
                x1 = cx + math.cos(ang) * r * 0.30
                y1 = cy + math.sin(ang) * r * 0.94
                d.ellipse([x1 - 5, y1 - 5, x1 + 5, y1 + 5],
                          fill=_shade(col, 1.25))
    # Fibres fanning left with light pulses.
    fibre_cols = [(255, 209, 38), (94, 234, 212), (96, 165, 250),
                  (251, 146, 60), (226, 232, 240)]
    for i, col in enumerate(fibre_cols):
        spread = (i - 2) * R * 0.34
        pts = []
        for s in range(41):
            f = s / 40
            x = cx - f * w * (0.34 if not vertical else 0.40)
            y = cy + spread * (0.25 + f * 1.5) + math.sin(f * 3 + i) * 6
            pts.append((x, y))
        p = D.ease_out(D.clamp01((progress - 0.25 - i * 0.05) / 0.5))
        n = max(2, int(len(pts) * p))
        d.line(pts[:n], fill=col, width=max(4, int(h * 0.008)),
               joint="curve")
        pulse_f = (t * 0.45 + i * 0.19) % 1.0
        idx = min(n - 1, int(pulse_f * (len(pts) - 1)))
        px, py = pts[idx]
        d.ellipse([px - 9, py - 9, px + 9, py + 9], fill=(255, 255, 255))
        d.ellipse([px - 20, py - 20, px + 20, py + 20],
                  fill=D.with_alpha(col, 70))
    size = max(19, int(h * 0.024))
    spots = [(cx + tube_len * 0.55, cy - R * 0.92, 0.10, -0.13),
             (cx + R * 0.2, cy - R * 0.72, 0.16, -0.20),
             (cx, cy + R * 0.55, -0.05, 0.16),
             (cx - w * 0.20, cy - R * 0.5, -0.10, -0.16)]
    for i, (tx, ty, dxr, dyr) in enumerate(spots[:len(labels)]):
        leader_label(d, tx, ty, tx + w * dxr, ty + h * dyr,
                     str(labels[i]), style, size,
                     "left" if dxr >= 0 else "right",
                     D.clamp01((progress - 0.45 - i * 0.12) / 0.35))


# ------------------------------------------------------------------- globe
def globe(img, scene, style, progress, t):
    """Shaded rotating wireframe globe with orbit ring, route arc and
    pulsing pins — documentary map feel without map assets."""
    w, h = img.size
    vertical = h > w
    editorial_headline(img, scene, style, progress)
    cx = w * (0.50 if vertical else 0.67)
    cy = h * (0.63 if vertical else 0.56)
    R = h * (0.21 if vertical else 0.30) * \
        (0.9 + 0.1 * D.ease_out(D.clamp01(progress * 1.8)))
    d = _glow(img, cx, cy, R * 1.5, style.accent, 55)
    # Sphere shading: concentric offset discs.
    for i in range(64, 0, -1):
        f = i / 64
        col = D.mix(_shade(style.accent, 0.25),
                    D.mix(style.accent, (255, 255, 255), 0.55), 1 - f)
        off = (1 - f) * R * 0.42
        d.ellipse([cx - R * f - off * 0.4, cy - R * f - off * 0.5,
                   cx + R * f - off * 0.4, cy + R * f - off * 0.5], fill=col)
    d.ellipse([cx - R, cy - R, cx + R, cy + R],
              outline=D.with_alpha(style.ink, 170), width=2)
    # Graticule: latitudes + rotating longitudes.
    for lat in (-60, -30, 0, 30, 60):
        ry = R * math.cos(math.radians(lat))
        yy = cy + R * math.sin(math.radians(lat))
        d.arc([cx - ry, yy - ry * 0.22, cx + ry, yy + ry * 0.22],
              start=0, end=180, fill=D.with_alpha(style.ink, 90), width=1)
    rot = t * 0.35
    for k in range(6):
        phase = rot + k * math.pi / 3
        rx = abs(math.cos(phase)) * R
        alpha = 60 + int(90 * abs(math.sin(phase)))
        if rx > 3:
            d.ellipse([cx - rx, cy - R, cx + rx, cy + R],
                      outline=D.with_alpha(style.ink, alpha), width=1)
    # Orbit ring + satellite dot.
    ring = [cx - R * 1.45, cy - R * 0.42, cx + R * 1.45, cy + R * 0.42]
    d.arc(ring, start=15, end=345, fill=D.with_alpha(style.ink, 110),
          width=2)
    ang = t * 0.8
    sx = cx + math.cos(ang) * R * 1.45
    sy = cy + math.sin(ang) * R * 0.42
    d.ellipse([sx - 8, sy - 8, sx + 8, sy + 8], fill=style.accent2,
              outline=style.ink, width=2)
    # Pins + route arc.
    pins = scene.data.get("pins") or [(-0.45, -0.30), (0.10, -0.55),
                                      (0.52, 0.05)]
    pts = [(cx + px * R, cy + py * R) for px, py in pins]
    if len(pts) >= 2:
        arc_pts = []
        for s in range(41):
            f = s / 40
            # Quadratic bezier through raised midpoint.
            mx = (pts[0][0] + pts[-1][0]) / 2
            my = min(pts[0][1], pts[-1][1]) - R * 0.55
            x = (1 - f) ** 2 * pts[0][0] + 2 * (1 - f) * f * mx \
                + f ** 2 * pts[-1][0]
            y = (1 - f) ** 2 * pts[0][1] + 2 * (1 - f) * f * my \
                + f ** 2 * pts[-1][1]
            arc_pts.append((x, y))
        n = max(2, int(41 * D.ease_out(D.clamp01((progress - 0.3) / 0.55))))
        d.line(arc_pts[:n], fill=style.accent2, width=4, joint="curve")
    labels = scene.data.get("labels") or []
    size = max(19, int(h * 0.024))
    for i, (px, py) in enumerate(pts):
        p = D.entrance(progress, delay=0.3 + i * 0.18, span=0.4)
        if p <= 0:
            continue
        pulse = 1 + 0.35 * math.sin(t * 4 - i)
        r = 10 * D.clamp01(p)
        d.ellipse([px - r * pulse, py - r * pulse, px + r * pulse,
                   py + r * pulse], outline=D.with_alpha(style.accent2, 140),
                  width=2)
        d.ellipse([px - r * 0.55, py - r * 0.55, px + r * 0.55,
                   py + r * 0.55], fill=style.accent2, outline=style.ink,
                  width=2)
        if i < len(labels):
            leader_label(d, px, py, px + w * 0.07, py - h * 0.08,
                         str(labels[i]), style, size, "left",
                         D.clamp01((progress - 0.5 - i * 0.15) / 0.35))


# -------------------------------------------------------------- scale towers
def scale(img, scene, style, progress, t):
    """Physical scale comparison: two towers with lit windows, a human
    silhouette for scale, height labels. Values drive real heights."""
    w, h = img.size
    vertical = h > w
    editorial_headline(img, scene, style, progress,
                       top_ratio=0.11, max_w_ratio=0.9 if vertical else 0.55)
    d = ImageDraw.Draw(img, "RGBA")
    values = [float(v) for v in (scene.data.get("values") or [1, 10])]
    labels = scene.data.get("labels") or ["Small", "Huge"]
    ground = h * 0.80
    d.line([w * 0.06, ground, w * 0.94, ground],
           fill=D.with_alpha(style.ink, 160), width=3)
    peak = max(values) or 1
    max_h = h * (0.48 if vertical else 0.56)
    xs = [w * 0.34, w * 0.66] if not vertical else [w * 0.30, w * 0.68]
    rng = random.Random(42)
    for i, (value, label) in enumerate(zip(values[:2], labels[:2])):
        p = D.ease_out(D.clamp01((progress - i * 0.22) / 0.6))
        th = max_h * (value / peak) ** 0.62 * p  # compressed, still honest order
        twd = w * (0.13 if not vertical else 0.20)
        x0 = xs[i] - twd / 2
        col = style.accent if i == 0 else style.accent2
        # 3D-ish tower: front + side + roof.
        depth = twd * 0.34
        d.polygon([(x0 + twd, ground - th), (x0 + twd + depth,
                   ground - th - depth * 0.55),
                   (x0 + twd + depth, ground - depth * 0.55),
                   (x0 + twd, ground)], fill=_shade(col, 0.55))
        d.polygon([(x0, ground - th), (x0 + depth, ground - th - depth * 0.55),
                   (x0 + twd + depth, ground - th - depth * 0.55),
                   (x0 + twd, ground - th)], fill=_shade(col, 1.18))
        d.rectangle([x0, ground - th, x0 + twd, ground], fill=_shade(col, 0.85))
        # Lit windows reveal with height.
        rows = max(2, int(th / (h * 0.045)))
        for r in range(rows):
            for c in range(4):
                if rng.random() < 0.45:
                    wx = x0 + twd * (0.14 + c * 0.22)
                    wy = ground - th + (r + 0.5) * th / rows
                    d.rectangle([wx, wy - 5, wx + twd * 0.11, wy + 5],
                                fill=D.with_alpha((255, 226, 150), 220))
        size = max(21, int(h * 0.030))
        shown = value * p
        txt = f"{shown:,.0f}" if float(value).is_integer() else f"{shown:.1f}"
        d.text((xs[i] + depth / 2, ground - th - depth * 0.55 - h * 0.055),
               txt, font=D.font("display", int(size * 1.5)),
               fill=style.ink, anchor="mm")
        d.text((xs[i] + depth / 2, ground + h * 0.028), str(label).upper(),
               font=D.font("sans", size), fill=D.with_alpha(style.ink, 200),
               anchor="ma")
    # Human silhouette between towers.
    hx, hh = w * 0.50, h * 0.085
    d.ellipse([hx - hh * 0.16, ground - hh, hx + hh * 0.16,
               ground - hh * 0.68], fill=style.ink)
    d.line([hx, ground - hh * 0.68, hx, ground - hh * 0.30],
           fill=style.ink, width=max(5, int(hh * 0.14)))
    d.line([hx, ground - hh * 0.30, hx - hh * 0.18, ground],
           fill=style.ink, width=max(4, int(hh * 0.11)))
    d.line([hx, ground - hh * 0.30, hx + hh * 0.18, ground],
           fill=style.ink, width=max(4, int(hh * 0.11)))
    d.text((hx, ground + h * 0.028), "YOU", font=D.font("sans", max(18, int(h * 0.024))),
           fill=D.with_alpha(style.ink, 170), anchor="ma")


# ----------------------------------------------------------------- timeline
def timeline(img, scene, style, progress, t):
    """Elegant horizontal timeline: drawing line, glowing nodes,
    alternating year + label, no boxes shouting."""
    w, h = img.size
    vertical = h > w
    editorial_headline(img, scene, style, progress,
                       top_ratio=0.12, max_w_ratio=0.9 if vertical else 0.6)
    d = ImageDraw.Draw(img, "RGBA")
    events = scene.data.get("events") or [
        {"year": "2019", "label": "It begins"},
        {"year": "2021", "label": "First breakthrough"},
        {"year": "2024", "label": "Everyone notices"},
        {"year": "2026", "label": "Today"}]
    y = h * (0.58 if vertical else 0.60)
    x0, x1 = w * 0.10, w * 0.90
    draw_p = D.ease_in_out(D.clamp01((progress - 0.1) / 0.7))
    d.line([x0, y, x1, y], fill=D.with_alpha(style.ink, 40), width=2)
    d.line([x0, y, x0 + (x1 - x0) * draw_p, y], fill=style.accent2, width=3)
    n = len(events)
    for i, ev in enumerate(events):
        x = x0 + (x1 - x0) * (i / max(n - 1, 1))
        p = D.entrance(progress, delay=0.15 + i * (0.55 / max(n, 1)),
                       span=0.4)
        if p <= 0:
            continue
        r = h * 0.016 * D.clamp01(p) * (1 + 0.12 * math.sin(t * 3 - i))
        d.ellipse([x - r * 2.1, y - r * 2.1, x + r * 2.1, y + r * 2.1],
                  fill=D.with_alpha(style.accent2, 55))
        d.ellipse([x - r, y - r, x + r, y + r], fill=style.accent2,
                  outline=style.ink, width=2)
        up = i % 2 == 0
        ty = y - h * 0.075 if up else y + h * 0.075
        d.line([x, y, x, ty + (h * 0.045 if up else -h * 0.045)],
               fill=D.with_alpha(style.ink, 110), width=2)
        year_size = max(24, int(h * 0.040))
        d.text((x, ty - (year_size * 1.15 if up else 0)),
               str(ev.get("year", "")), font=D.font("display", year_size),
               fill=style.ink, anchor="ma" if not up else "ma")
        label_size = max(18, int(h * 0.024))
        ly = ty - (year_size * 1.15 - label_size * 1.5) if up \
            else ty + year_size * 1.25
        for li, line in enumerate(D.wrap(
                d, str(ev.get("label", "")), D.font("sans", label_size),
                w * 0.19)[:2]):
            d.text((x, ly + li * label_size * 1.25), line,
                   font=D.font("sans", label_size),
                   fill=D.with_alpha(style.ink, 205), anchor="ma")


# -------------------------------------------------------------------- donut
def donut(img, scene, style, progress, t):
    """Donut chart with sweeping segments, centre total, side legend
    with percentages counting up."""
    w, h = img.size
    vertical = h > w
    editorial_headline(img, scene, style, progress)
    d = ImageDraw.Draw(img, "RGBA")
    values = [float(v) for v in (scene.data.get("values") or [55, 30, 15])]
    labels = scene.data.get("labels") or ["A", "B", "C"]
    total = sum(values) or 1
    cx = w * (0.50 if vertical else 0.40)
    cy = h * (0.55 if vertical else 0.58)
    R = h * (0.17 if vertical else 0.24)
    cols = [style.accent2, style.accent,
            D.mix(style.accent, style.accent2, 0.5),
            D.mix(style.ink, style.accent, 0.4)]
    start = -90.0
    sweep_total = 360 * D.ease_out(D.clamp01(progress * 1.5))
    drawn = 0.0
    for i, value in enumerate(values):
        seg = 360 * value / total
        visible = max(0.0, min(seg - 2, sweep_total - drawn))
        if visible > 1:
            d.arc([cx - R, cy - R, cx + R, cy + R], start=start,
                  end=start + visible, fill=cols[i % len(cols)],
                  width=int(R * 0.34))
        start += seg
        drawn += seg
    centre = scene.data.get("centre") or f"{total:,.0f}"
    d.text((cx, cy - R * 0.16), str(centre),
           font=D.font("display", int(R * 0.52)), fill=style.ink, anchor="mm")
    if scene.data.get("centre_label"):
        d.text((cx, cy + R * 0.30), str(scene.data["centre_label"]).upper(),
               font=D.font("sans", max(17, int(R * 0.15))),
               fill=D.with_alpha(style.ink, 180), anchor="mm")
    lx = w * (0.14 if vertical else 0.62)
    ly = h * (0.76 if vertical else 0.42)
    size = max(21, int(h * 0.030))
    for i, (value, label) in enumerate(zip(values, labels)):
        p = D.entrance(progress, delay=0.25 + i * 0.16, span=0.45,
                       ease=D.ease_out)
        if p <= 0:
            ly += size * 2.1
            continue
        slide = (1 - p) * w * 0.03
        d.ellipse([lx + slide, ly, lx + slide + size * 0.62,
                   ly + size * 0.62], fill=cols[i % len(cols)])
        pct = value / total * 100 * D.ease_out(D.clamp01(progress * 1.5))
        d.text((lx + slide + size * 1.0, ly - size * 0.12),
               f"{label}   {pct:.0f}%", font=D.font("sans", size),
               fill=style.ink, anchor="la")
        ly += size * 2.1


# ------------------------------------------------------------------ ranking
def ranking(img, scene, style, progress, t):
    """Refined horizontal ranking bars: rank number, name, thin bar,
    value at the tip. Documentary, not dashboard."""
    w, h = img.size
    vertical = h > w
    editorial_headline(img, scene, style, progress,
                       top_ratio=0.11, max_w_ratio=0.9 if vertical else 0.6)
    d = ImageDraw.Draw(img, "RGBA")
    values = [float(v) for v in (scene.data.get("values") or [90, 70, 45])]
    labels = scene.data.get("labels") or ["First", "Second", "Third"]
    peak = max(values) or 1
    x0 = w * (0.10 if vertical else 0.14)
    x1 = w * (0.90 if vertical else 0.86)
    y = h * (0.36 if vertical else 0.40)
    row = h * (0.105 if vertical else 0.125)
    size = max(22, int(h * 0.032))
    for i, (value, label) in enumerate(zip(values[:5], labels[:5])):
        p = D.ease_out(D.clamp01((progress - 0.12 - i * 0.14) / 0.55))
        col = style.accent2 if i == 0 else D.mix(style.accent, style.ink, 0.25)
        d.text((x0, y), f"{i + 1:02d}", font=D.font("mono", size),
               fill=D.with_alpha(style.accent2, 230), anchor="la")
        d.text((x0 + size * 2.2, y), str(label), font=D.font("sans", size),
               fill=style.ink, anchor="la")
        shown = value * p
        txt = f"{shown:,.0f}" if float(value).is_integer() else f"{shown:.1f}"
        d.text((x1, y), txt, font=D.font("display", size),
               fill=style.ink, anchor="ra")
        by = y + size * 1.45
        d.rounded_rectangle([x0, by, x1, by + max(7, int(h * 0.011))],
                            radius=5, fill=D.with_alpha(style.ink, 40))
        bw = (x1 - x0) * (value / peak) * p
        if bw > 8:
            d.rounded_rectangle([x0, by, x0 + bw, by + max(7, int(h * 0.011))],
                                radius=5, fill=col)
            d.ellipse([x0 + bw - 7, by - 3, x0 + bw + 7,
                       by + max(7, int(h * 0.011)) + 3], fill=col,
                      outline=style.ink, width=1)
        y += row


# --------------------------------------------------------------------- flow
def flow(img, scene, style, progress, t):
    """Process diagram: glass nodes connected by drawing arrows with a
    travelling pulse. Steps from data.steps."""
    w, h = img.size
    vertical = h > w
    editorial_headline(img, scene, style, progress,
                       top_ratio=0.11, max_w_ratio=0.9 if vertical else 0.6)
    steps = [str(s) for s in (scene.data.get("steps")
                              or ["Input", "Process", "Output"])]
    n = len(steps)
    cy = h * (0.58 if vertical else 0.60)
    margin = w * 0.10
    slot = (w - margin * 2) / max(n, 1)
    node_w, node_h = slot * 0.78, h * (0.15 if vertical else 0.20)
    centres = []
    for i, step in enumerate(steps):
        cx = margin + slot * (i + 0.5)
        centres.append(cx)
        p = D.entrance(progress, delay=0.12 + i * 0.20, span=0.5)
        if p <= 0:
            continue
        lift = (1 - D.clamp01(p)) * h * 0.04
        x0, y0 = cx - node_w / 2, cy - node_h / 2 + lift
        D.shadow_card(img, [x0, y0, x0 + node_w, y0 + node_h],
                      radius=int(h * 0.028),
                      fill=D.with_alpha(style.panel, 235),
                      shadow_alpha=85, blur=16, offset=(0, 9),
                      outline=D.with_alpha(style.accent2, 150),
                      outline_width=2)
        d = ImageDraw.Draw(img, "RGBA")
        d.ellipse([cx - h * 0.026, y0 + h * 0.030, cx + h * 0.026,
                   y0 + h * 0.082], fill=style.accent2)
        d.text((cx, y0 + h * 0.056), str(i + 1),
               font=D.font("sans", max(18, int(h * 0.028))),
               fill=style.panel, anchor="mm")
        size = max(20, int(h * 0.030))
        lines = D.wrap(d, step, D.font("sans", size), node_w * 0.86)[:2]
        ly = y0 + node_h * 0.52
        for line in lines:
            d.text((cx, ly), line, font=D.font("sans", size),
                   fill=D.panel_ink(style), anchor="ma")
            ly += size * 1.2
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(n - 1):
        p = D.ease_out(D.clamp01((progress - 0.30 - i * 0.20) / 0.4))
        if p <= 0:
            continue
        x_start = centres[i] + node_w / 2 + w * 0.008
        x_end = centres[i + 1] - node_w / 2 - w * 0.008
        x_now = x_start + (x_end - x_start) * p
        d.line([x_start, cy, x_now, cy], fill=style.accent2, width=4)
        if p > 0.85:
            d.polygon([(x_end, cy), (x_end - 16, cy - 9),
                       (x_end - 16, cy + 9)], fill=style.accent2)
        pulse_f = (t * 0.7 + i * 0.3) % 1.0
        px = x_start + (x_end - x_start) * pulse_f
        d.ellipse([px - 6, cy - 6, px + 6, cy + 6], fill=(255, 255, 255))


PAINTERS = {
    "iso": iso_room, "room": iso_room, "layers": layers,
    "cable": layers, "globe": globe, "map": globe, "scale": scale,
    "timeline": timeline, "donut": donut, "ranking": ranking,
    "flow": flow, "diagram": flow,
}
