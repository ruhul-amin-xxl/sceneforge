import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from sceneforge.render import (estimate_duration, make_thumbnail,
                               render_frame)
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
                           "whiteboard"}
    assert get_style("dark").name == "darktech"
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


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print(f"ok {fn.__name__}")
    print(f"{len(fns)} tests passed")
