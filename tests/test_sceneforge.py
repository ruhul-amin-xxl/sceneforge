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
                           "gradientpop", "neonpop", "cinema", "cosmos"}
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
    img = make_thumbnail("INSIDE THE VAULT", "vox",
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
                             subtitle="11 styles, zero dollars")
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


# --- v3 cinema scenes -------------------------------------------------
def test_cinema_scenes_render_both_aspects():
    from sceneforge.script import Scene
    from sceneforge.render import render_frame
    from sceneforge.styles import get_style
    kinds = {
        "iso": {"labels": ["Vault door", "Desk lamp"]},
        "layers": {"labels": ["Jacket", "Armor", "Shield", "Fibres"]},
        "globe": {"labels": ["A", "B", "C"]},
        "scale": {"values": [12, 840], "labels": ["House", "Tower"]},
        "timeline": {"events": [{"year": "2019", "label": "Start"},
                                {"year": "2026", "label": "Today"}]},
        "donut": {"values": [62, 24, 14], "labels": ["A", "B", "C"]},
        "ranking": {"values": [90, 70, 45], "labels": ["A", "B", "C"]},
        "flow": {"steps": ["Input", "Process", "Output"]},
    }
    for kind, data in kinds.items():
        scene = Scene(text="A beautiful documentary scene here now.",
                      kind=kind, headline="BEAUTIFUL SCENE",
                      kicker="01 / Test", data=data, duration=4.0)
        for style_name in ("cinema", "cosmos", "neonpop"):
            for size in ((1280, 720), (720, 1280)):
                img = render_frame(scene, get_style(style_name), size,
                                   3.2, 0, 6)
                assert img.size == size


def test_new_styles_and_transitions():
    from sceneforge.render import TRANSITIONS, apply_transition
    from sceneforge.styles import get_style
    assert get_style("cinema").name == "cinema"
    assert get_style("documentary").name == "cinema"
    assert get_style("cosmos").name == "cosmos"
    assert "zoom" in TRANSITIONS and "whip" in TRANSITIONS
    from PIL import Image
    a = Image.new("RGB", (320, 180), (10, 10, 20))
    b = Image.new("RGB", (320, 180), (200, 200, 220))
    assert apply_transition(a, b, "zoom", 0.5).size == (320, 180)
    assert apply_transition(a, b, "whip", 0.5).size == (320, 180)


def test_qa_check_flags_missing_data():
    from sceneforge.qa import check_scenes
    from sceneforge.script import parse_script
    _, scenes = parse_script(
        '{"scenes": [{"text": "A chart scene here.", "kind": "donut"}]}')
    assert any("values" in issue for issue in check_scenes(scenes))
    _, good = parse_script(open("examples/cinema-showcase.json").read())
    assert check_scenes(good) == []


def test_caption_chunks_break_at_clauses():
    from sceneforge.draw import caption_chunks
    words = "Seven seconds inside the vault room, and nobody saw a thing.".split()
    chunks = caption_chunks(words)
    assert chunks[0][-1] == "room,"
    assert all(len(c) <= 8 for c in chunks)
    assert [w for c in chunks for w in c] == words


def test_caption_layout_active_phrase_and_width():
    from sceneforge.draw import caption_layout
    words = "The signal crosses the whole planet in milliseconds today".split()
    shown, start, active = caption_layout(
        words, 0.55, measure=lambda s: len(s) * 10, max_width=10000)
    assert shown[start - start] is not None
    assert start <= active < start + len(shown)
    # A narrow frame shrinks the shown phrase instead of overflowing.
    shown, start, active = caption_layout(
        words, 0.1, measure=lambda s: len(s) * 10, max_width=120)
    assert len(" ".join(shown)) * 10 <= 120 or len(shown) == 2
