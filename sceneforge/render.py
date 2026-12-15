"""Scene rendering + ffmpeg assembly.

Timing model: every scene lasts exactly as long as its narration
sentence. With TTS audio the measured sentence duration drives the cut;
without audio, duration is estimated from word count.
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


def _headline_block(img, scene, style, progress, top_ratio=0.16):
    w, h = img.size
    d = ImageDraw.Draw(img, "RGBA")
    vertical = h > w
    size = int(h * (0.052 if vertical else 0.085))
    fnt = D.font(style.headline_font, size)
    lines = D.wrap(d, scene.headline, fnt, w * 0.84)
    slide = (1 - D.ease_out(min(1.0, progress * 3))) * h * 0.04
    y = h * top_ratio + slide
    if scene.kicker:
        kf = D.font("mono", max(20, int(size * 0.34)))
        d.text((w / 2, y - size * 0.55), scene.kicker.upper(), font=kf,
               fill=style.accent2, anchor="ma")
    for line in lines[:3]:
        tw = d.textlength(line, font=fnt)
        # Highlight bar behind the first line, collage style.
        if line == lines[0] and style.name == "vox":
            d.rectangle([w / 2 - tw / 2 - 14, y + size * 0.08,
                         w / 2 + tw / 2 + 14, y + size * 1.02],
                        fill=style.accent)
        d.text((w / 2, y), line, font=fnt, fill=style.ink, anchor="ma")
        y += size * 1.12
    # Accent underline grows with the sentence.
    uw = w * 0.34 * D.ease_out(min(1.0, progress * 2))
    d.rounded_rectangle([w / 2 - uw / 2, y + size * 0.18,
                         w / 2 + uw / 2, y + size * 0.30],
                        radius=6, fill=style.accent2)
    return y


def render_frame(scene, style, size, t, index=0, total=1):
    w, h = size
    progress = min(1.0, t / scene.duration) if scene.duration else 0
    img = D.background(style, w, h, seed=11 + index)
    d = ImageDraw.Draw(img, "RGBA")
    vertical = h > w
    kind = scene.kind

    if kind == "title":
        _headline_block(img, scene, style, progress, top_ratio=0.34)
    elif kind == "stat" and scene.data.get("stat"):
        _headline_block(img, scene, style, progress, top_ratio=0.13)
        big = D.font(style.headline_font, int(h * (0.11 if vertical else 0.20)))
        pop = 0.92 + 0.08 * D.ease_out(min(1.0, progress * 2.5))
        stat = str(scene.data["stat"]).upper()
        d.text((w / 2, h * (0.52 if vertical else 0.58)), stat, font=big,
               fill=style.accent2, anchor="mm",
               stroke_width=max(2, int(h * 0.004 * pop)),
               stroke_fill=style.ink)
    elif kind == "comparison" and scene.data.get("left"):
        _headline_block(img, scene, style, progress, top_ratio=0.12)
        cy = h * (0.52 if vertical else 0.60)
        bw, bh = w * 0.38, h * (0.16 if vertical else 0.30)
        for i, key in enumerate(("left", "right")):
            x0 = w * (0.06 if i == 0 else 0.56)
            grow = max(0.15, D.ease_out(
                min(1.0, max(0.0, progress * 2 - i * 0.35))))
            d.rounded_rectangle([x0, cy - bh / 2, x0 + bw * grow, cy + bh / 2],
                                radius=max(2, min(22, int(bw * grow / 2))),
                                fill=(style.accent if i == 0
                                      else style.accent2) + (235,))
            fnt = D.font("sans", int(h * (0.034 if vertical else 0.05)))
            for j, line in enumerate(D.wrap(d, scene.data[key], fnt, bw * 0.86)[:3]):
                d.text((x0 + bw / 2, cy - bh * 0.28 + j * h * 0.055), line,
                       font=fnt, fill=style.panel, anchor="ma")
        vs = D.font("sans", int(h * 0.06))
        d.ellipse([w / 2 - h * 0.055, cy - h * 0.055,
                   w / 2 + h * 0.055, cy + h * 0.055], fill=style.ink)
        d.text((w / 2, cy), "VS", font=vs, fill=style.panel, anchor="mm")
    elif kind == "list" and scene.data.get("items"):
        y = _headline_block(img, scene, style, progress, top_ratio=0.11)
        fnt = D.font("sans", int(h * (0.036 if vertical else 0.052)))
        y += h * 0.05
        for i, item in enumerate(scene.data["items"]):
            appear = D.ease_out(min(1.0, max(0.0, progress * 2.2 - i * 0.3)))
            if appear <= 0:
                continue
            x = w * 0.16 + (1 - appear) * w * 0.05
            d.ellipse([x, y, x + h * 0.045, y + h * 0.045], fill=style.accent2)
            d.text((x + h * 0.022, y + h * 0.004), str(i + 1),
                   font=D.font("sans", int(h * 0.032)), fill=style.panel,
                   anchor="ma")
            d.text((x + h * 0.07, y - h * 0.004), item, font=fnt,
                   fill=style.ink)
            y += h * (0.075 if vertical else 0.105)
    elif kind == "chart" and scene.data.get("values"):
        _headline_block(img, scene, style, progress, top_ratio=0.11)
        D.bar_chart(d, w * 0.14, h * 0.38, w * 0.72, h * 0.38,
                    [float(v) for v in scene.data["values"]],
                    scene.data.get("labels", []), style, progress)
    elif kind == "quote":
        _headline_block(img, scene, style, progress, top_ratio=0.30)
        qf = D.font("serif", int(h * 0.22))
        d.text((w * 0.10, h * 0.16), "\u201c", font=qf, fill=style.accent2)
    else:  # headline / stickman / outro
        _headline_block(img, scene, style, progress,
                        top_ratio=0.13 if vertical else 0.15)
        if style.name == "stickman" or kind == "stickman":
            scale = h * (0.30 if vertical else 0.42)
            D.stick_figure(d, w / 2, h * (0.58 if vertical else 0.62),
                           scale, style.ink, pose=scene.pose, t=t,
                           width=max(6, int(h * 0.009)))
        else:
            # Animated accent shapes keep the frame alive.
            cx, cy = w / 2, h * (0.60 if vertical else 0.64)
            r = h * 0.13 * (1 + 0.05 * math.sin(t * 2.4))
            d.ellipse([cx - r, cy - r, cx + r, cy + r],
                      outline=style.accent2, width=max(5, int(h * 0.008)))
            for i in range(3):
                ang = t * 0.9 + i * 2.094
                ox, oy = cx + math.cos(ang) * r * 1.35, cy + math.sin(ang) * r * 0.55
                d.ellipse([ox - h * 0.018, oy - h * 0.018,
                           ox + h * 0.018, oy + h * 0.018], fill=style.accent)

    # Scene counter + progress bar.
    bar_h = max(5, int(h * 0.008))
    d.rectangle([0, 0, w * ((index + progress) / max(total, 1)), bar_h],
                fill=style.accent2)
    D.captions(img, scene, progress, style)
    return img


def make_thumbnail(title, style_name="vox", size=(1280, 720),
                   subtitle=""):
    style = get_style(style_name)
    w, h = size
    img = D.background(style, w, h, seed=99)
    d = ImageDraw.Draw(img, "RGBA")
    fnt = D.font(style.headline_font, int(h * 0.155))
    lines = D.wrap(d, title.upper(), fnt, w * 0.88)[:3]
    y = h * 0.5 - len(lines) * h * 0.085
    for line in lines:
        tw = d.textlength(line, font=fnt)
        d.rectangle([w / 2 - tw / 2 - 16, y + h * 0.012,
                     w / 2 + tw / 2 + 16, y + h * 0.155], fill=style.accent)
        d.text((w / 2, y), line, font=fnt, fill=style.ink, anchor="ma")
        y += h * 0.17
    if subtitle:
        sf = D.font("sans", int(h * 0.055))
        d.text((w / 2, y + h * 0.03), subtitle.upper(), font=sf,
               fill=style.accent2, anchor="ma")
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
                 fps=30, audio_path=None, music=True, crf=18):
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
        for index, scene in enumerate(scenes):
            frames = max(1, int(round(scene.duration * fps)))
            for f in range(frames):
                frame = render_frame(scene, style, size, f / fps,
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
