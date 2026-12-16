"""SceneForge command line interface.

Examples:
  sceneforge render script.txt --style vox --preset 1080p --tts
  sceneforge render script.json --style stickman --preset shorts
  sceneforge topic "why the sky is blue" --style darktech --out sky.mp4
  sceneforge prompt "the history of money" --minutes 8
  sceneforge thumbnail "INSIDE THE VAULT" --style cinema
  sceneforge styles
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

from .render import (PRESETS, TRANSITIONS, audio_duration,
                     estimate_duration, make_thumbnail, render_video)
from .script import llm_prompt, parse_script, topic_outline
from .styles import STYLES


def _concat_audio(parts, out_path, gap=0.18):
    """Join per-sentence TTS clips with a short natural pause."""
    with tempfile.TemporaryDirectory() as tmp:
        listing = os.path.join(tmp, "list.txt")
        silence = os.path.join(tmp, "gap.wav")
        subprocess.run(
            ["ffmpeg", "-y", "-f", "lavfi", "-i",
             "anullsrc=r=44100:cl=mono", "-t", str(gap), silence],
            check=True, capture_output=True)
        lines = []
        for part in parts:
            lines.append(f"file '{os.path.abspath(part)}'")
            lines.append(f"file '{silence}'")
        with open(listing, "w") as fh:
            fh.write("\n".join(lines))
        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", listing,
             "-ar", "44100", out_path], check=True, capture_output=True)
    return out_path


def cmd_render(args):
    if args.topic:
        title, scenes = topic_outline(args.topic, args.scenes)
    else:
        with open(args.script, encoding="utf-8") as fh:
            title, scenes = parse_script(fh.read(),
                                         "stickman" if args.style == "stickman" else "")
    if args.title:
        title = args.title
    if not scenes:
        sys.exit("No scenes found in script.")

    audio_path = args.audio
    if args.tts:
        from .tts import synthesize
        tmp = tempfile.mkdtemp(prefix="sceneforge-tts-")
        parts = []
        for i, scene in enumerate(scenes):
            clip = os.path.join(tmp, f"scene-{i:03d}.mp3")
            synthesize(scene.text, clip, voice=args.voice)
            scene.duration = audio_duration(clip) + 0.18
            parts.append(clip)
            print(f"  scene {i + 1}/{len(scenes)}: {scene.duration:.1f}s "
                  f"[{scene.kind}] {scene.headline}")
        audio_path = os.path.join(tmp, "voice.wav")
        _concat_audio(parts, audio_path)
    else:
        for scene in scenes:
            scene.duration = estimate_duration(scene.text, args.wpm)

    render_video(scenes, args.out, style_name=args.style,
                 preset=args.preset, fps=args.fps,
                 audio_path=audio_path, music=not args.no_music,
                 crf=args.crf, transition=args.transition,
                 supersample=args.supersample)
    total = sum(s.duration for s in scenes)
    print(f"Rendered {args.out}  ({len(scenes)} scenes, {total:.1f}s, "
          f"{args.style}, {args.preset})")
    if args.thumbnail and title:
        thumb = os.path.splitext(args.out)[0] + "-thumb.jpg"
        make_thumbnail(title, args.style).save(thumb, quality=92)
        print(f"Thumbnail {thumb}")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="sceneforge",
                                     description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    r = sub.add_parser("render", help="Render a script/topic to MP4")
    r.add_argument("script", nargs="?", help="Script .txt or .json file")
    r.add_argument("--topic", help="Build an outline script from a topic")
    r.add_argument("--scenes", type=int, default=8)
    r.add_argument("--title")
    r.add_argument("--style", default="vox",
                   choices=sorted(STYLES) + ["dark", "pop", "news", "cyberpunk", "mix", "documentary", "space"])
    r.add_argument("--preset", default="1080p", choices=sorted(PRESETS))
    r.add_argument("--out", default="sceneforge-out.mp4")
    r.add_argument("--tts", action="store_true",
                   help="Synthesize narration (edge-tts / espeak)")
    r.add_argument("--voice", default="en-US-GuyNeural")
    r.add_argument("--audio", help="Bring your own voiceover file")
    r.add_argument("--wpm", type=int, default=155)
    r.add_argument("--fps", type=int, default=30)
    r.add_argument("--crf", type=int, default=18)
    r.add_argument("--no-music", action="store_true")
    r.add_argument("--thumbnail", action="store_true")
    r.add_argument("--transition", default="fade", choices=list(TRANSITIONS),
                   help="Scene transition: fade, wipe, slide, cut, zoom or whip")
    r.add_argument("--supersample", type=int, default=2,
                   help="Render at Nx then downscale for smooth edges")
    r.set_defaults(func=cmd_render)

    c = sub.add_parser("check", help="Readability QA for a script")
    c.add_argument("script")
    c.add_argument("--style", default="cinema")
    def _check(a):
        from .qa import check_scenes
        with open(a.script, encoding="utf-8") as fh:
            _, scenes = parse_script(fh.read())
        issues = check_scenes(scenes, a.style)
        print("\n".join(issues) if issues else "OK: no readability issues")
        return 1 if issues else 0
    c.set_defaults(func=_check)

    p = sub.add_parser("prompt", help="Print an LLM prompt for a script")
    p.add_argument("topic")
    p.add_argument("--minutes", type=float, default=1.0)
    p.set_defaults(func=lambda a: print(llm_prompt(a.topic, a.minutes)))

    t = sub.add_parser("thumbnail", help="Generate a thumbnail JPG")
    t.add_argument("title")
    t.add_argument("--style", default="vox")
    t.add_argument("--subtitle", default="")
    t.add_argument("--out", default="thumbnail.jpg")
    t.set_defaults(func=lambda a: (
        make_thumbnail(a.title, a.style, subtitle=a.subtitle)
        .save(a.out, quality=92), print(f"Thumbnail {a.out}")))

    s = sub.add_parser("styles", help="List visual styles")
    s.set_defaults(func=lambda a: print("\n".join(sorted(STYLES))))

    args = parser.parse_args(argv)
    if args.command == "render" and not args.script and not args.topic:
        parser.error("render needs a script file or --topic")
    args.func(args)


if __name__ == "__main__":
    main()
