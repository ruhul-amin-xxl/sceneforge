import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from sceneforge.draw import POSES, animated_stat, ease_out_back
from sceneforge.render import (apply_transition, estimate_duration,
                               make_thumbnail, render_frame)
from sceneforge.script import (infer_kind, llm_prompt, make_headline,
                               parse_script, split_sentences, topic_outline)
from sceneforge.styles import STYLES, get_style


def test_split_sentences():
    out = split_sentences("One idea here. Another one follows! Is that true?")
    assert len(out) == 3


def test_infer_kinds():
    assert infer_kind("It sold 60 million copies in a month.") == "stat"
    assert infer_kind("Console vs PC is not even close.") == "comparison"
    assert infer_kind("Speed, power, and price all matter here today.") == "list"
    assert infer_kind("Nobody expected this ending.") == "headline"


def test_headline_short():
    assert len(make_headline(
        "This is a very long sentence that keeps going and going on"
    ).split()) <= 7


def test_parse_text_with_title():
    title, scenes = parse_script("# My Video\nFirst sentence here. "
                                 "Second sentence follows now.")
    assert title == "My Video"
    assert len(scenes) == 2


def test_parse_json():
    doc = json.dumps({"title": "T", "scenes": [
        {"text": "It hit 30 fps on a normal PC.", "kind": "stat",
         "headline": "30 FPS", "data": {"stat": "30 FPS"}},
        "A plain closing sentence for the video."]})
    title, scenes = parse_script(doc)
    assert title == "T" and scenes[0].kind == "stat"
    assert scenes[0].data["stat"] == "30 FPS"


def test_topic_outline():
    title, scenes = topic_outline("why the sky is blue", scenes=6)
    assert len(scenes) == 6 and title


def test_llm_prompt_mentions_json():
    assert "JSON" in llm_prompt("money", minutes=2)


def test_styles_and_aliases():
    assert set(STYLES) == {"vox", "stickman", "minimal", "darktech",
                           "whiteboard", "neon", "newspaper",
                           "gradientpop", "neonpop"}
    assert get_style("dark").name == "darktech"
    assert get_style("pop").name == "gradientpop"
    assert get_style("news").name == "newspaper"
    assert get_style("cyberpunk").name == "neon"
    assert get_style("neon-pop").name == "neonpop"
    assert get_style("mix").name == "neonpop"
    try:
        get_style("nope")
        raise AssertionError("should raise")
    except ValueError:
        pass


def test_estimate_duration():
    assert estimate_duration("short one") >= 1.6
    assert estimate_duration(" ".join(["word"] * 155)) > 55


def test_render_frame_all_styles_and_kinds():
    _, scenes = parse_script(
        "Console vs PC is the real fight here. "
        "It sold 60 million copies in twenty one days. "
        "Speed, power, and price all matter a lot today.")
    for style_name in STYLES:
        style = get_style(style_name)
        for scene in scenes:
            scene.duration = 3.0
            img = render_frame(scene, style, (640, 360), t=1.0)
            assert img.size == (640, 360)
            img_v = render_frame(scene, style, (360, 640), t=1.0)
            assert img_v.size == (360, 640)


def test_thumbnail():
    img = make_thumbnail("GTA 6 HAS NO PC VERSION", "vox",
                         subtitle="the honest truth")
    assert img.size == (1280, 720)

def test_animated_stat_counts_up():
    assert animated_stat("60M COPIES", 0.0) == "0M COPIES"
    assert animated_stat("60M COPIES", 1.0) == "60M COPIES"
    mid = animated_stat("60M COPIES", 0.5)
    assert 0 < int(mid.split("M")[0]) < 60
    assert animated_stat("$3.79B", 1.0) == "$3.79B"
    assert animated_stat("NO NUMBER", 0.5) == "NO NUMBER"


def test_easing_endpoints():
    assert ease_out_back(0.0) == 0.0
    assert abs(ease_out_back(1.0) - 1.0) < 1e-9
    assert ease_out_back(0.7) > 1.0  # overshoot


def test_transitions():
    from PIL import Image
    a = Image.new("RGB", (64, 36), (255, 0, 0))
    b = Image.new("RGB", (64, 36), (0, 0, 255))
    for kind in ("fade", "wipe", "slide", "cut"):
        out = apply_transition(a, b, kind, 0.5)
        assert out.size == (64, 36)
    assert apply_transition(a, b, "fade", 1.0).getpixel((0, 0)) == (0, 0, 255)
    assert apply_transition(None, b, "fade", 0.5) is b


def test_all_poses_render():
    _, scenes = parse_script("A plain closing sentence for the video.")
    scene = scenes[0]
    scene.kind = "stickman"
    scene.duration = 3.0
    for pose in POSES:
        scene.pose = pose
        img = render_frame(scene, get_style("stickman"), (480, 270), t=1.2)
        assert img.size == (480, 270)


def test_chart_and_quote_kinds_render():
    doc = json.dumps({"title": "T", "scenes": [
        {"text": "Views grew every single week.", "kind": "chart",
         "headline": "GROWTH",
         "data": {"values": [3, 7, 12, 21], "labels": ["W1", "W2", "W3", "W4"]}},
        {"text": "Views grew every single week.", "kind": "chart",
         "headline": "GROWTH",
         "data": {"chart": "line", "values": [3, 7, 12, 21],
                  "labels": ["W1", "W2", "W3", "W4"]}},
        {"text": "Every frame is code.", "kind": "quote",
         "headline": "EVERY FRAME IS CODE",
         "data": {"attribution": "SceneForge"}}]})
    _, scenes = parse_script(doc)
    for style_name in STYLES:
        for scene in scenes:
            scene.duration = 3.0
            img = render_frame(scene, get_style(style_name), (640, 360), t=1.5)
            assert img.size == (640, 360)


def test_thumbnails_all_styles():
    for style_name in STYLES:
        img = make_thumbnail("SCENEFORGE 2.0 IS HERE", style_name,
                             subtitle="9 styles, zero dollars")
        assert img.size == (1280, 720)



def test_neonpop_mixes_neon_and_gradientpop():
    style = get_style("neonpop")
    assert style.texture == "neonpop" and style.dark
    # Sunset gradient end (gradientpop) + neon mint/pink accents.
    assert style.gradient_end[0] > 200 and style.gradient_end[1] < 130
    assert style.accent == get_style("neon").accent
    assert style.accent2 == get_style("neon").accent2
    _, scenes = parse_script("Neon meets sunset pop in one style.")
    scenes[0].duration = 3.0
    img = render_frame(scenes[0], style, (640, 360), t=1.0)
    assert img.size == (640, 360)
    # Background is not flat: gradient + confetti/grid variation.
    colours = img.convert("RGB").getcolors(maxcolors=1000000)
    assert colours is None or len(colours) > 200


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print(f"ok {fn.__name__}")
    print(f"{len(fns)} tests passed")
