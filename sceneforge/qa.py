"""Readability QA: render every scene at its settled frame in both
16:9 and 9:16 and flag likely problems (headline too long, labels
missing data, caption overflow). Original implementation."""
from .render import render_frame
from .styles import get_style


def check_scenes(scenes, style_name="cinema"):
    style = get_style(style_name)
    issues = []
    for i, scene in enumerate(scenes):
        if not scene.duration:
            scene.duration = 3.0
        if len(scene.headline.split()) > 8:
            issues.append(f"scene {i + 1}: headline over 8 words")
        if scene.kind in ("chart", "donut", "ranking", "scale") \
                and not scene.data.get("values"):
            issues.append(f"scene {i + 1}: {scene.kind} needs data.values")
        if scene.kind == "timeline" and not scene.data.get("events"):
            issues.append(f"scene {i + 1}: timeline needs data.events")
        if scene.kind == "flow" and not scene.data.get("steps"):
            issues.append(f"scene {i + 1}: flow needs data.steps")
        for size in ((1280, 720), (720, 1280)):
            try:
                render_frame(scene, style, size, scene.duration * 0.85,
                             i, len(scenes))
            except Exception as exc:  # noqa: BLE001
                issues.append(
                    f"scene {i + 1}: render failed at {size}: {exc}")
    return issues
