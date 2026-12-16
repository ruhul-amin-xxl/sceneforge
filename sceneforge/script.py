"""Script parsing: turn text/JSON into sentence-synced scenes.

Core rule (learned from real channel work): one scene per narration
sentence, and the scene ends exactly when the sentence ends. Scene type
is inferred from the sentence content unless explicitly set.
"""
import json
import re
from dataclasses import dataclass, field

SCENE_TYPES = ("headline", "stat", "comparison", "list", "quote",
               "stickman", "chart", "title", "outro",
               "iso", "layers", "globe", "scale", "timeline",
               "donut", "ranking", "flow")

_NUMBER = re.compile(
    r"(\$?\d[\d,]*(?:\.\d+)?\s*(?:%|fps|million|billion|thousand|k|m|b|x|"
    r"hours?|minutes?|seconds?|days?|years?|copies|players|users)?)",
    re.IGNORECASE)
_SENTENCE = re.compile(r"[^.!?]+[.!?]+|[^.!?]+$")


@dataclass
class Scene:
    text: str
    kind: str = "headline"
    headline: str = ""
    kicker: str = ""
    pose: str = "point"
    data: dict = field(default_factory=dict)
    duration: float = 0.0  # filled by timing

    @property
    def words(self):
        return self.text.split()


def split_sentences(text: str):
    parts = [p.strip() for p in _SENTENCE.findall(text.replace("\n", " "))]
    return [p for p in parts if len(p.split()) >= 2]


def infer_kind(sentence: str) -> str:
    s = sentence.lower()
    if any(w in s for w in ("timeline", "over the years", "history of")):
        return "timeline"
    if any(w in s for w in ("around the world", "global", "countries",
                            "map", "route")):
        return "globe"
    if any(w in s for w in ("ranking", "ranked", "top five", "top 5")):
        return "ranking"
    if " vs " in s or " versus " in s or "compared to" in s:
        return "comparison"
    if _NUMBER.search(sentence) and any(
            w in s for w in ("%", "million", "billion", "fps", "sold",
                             "copies", "hours", "players")):
        return "stat"
    if sentence.count(",") >= 2 and len(sentence.split()) > 7:
        return "list"
    if '"' in sentence or "\u201c" in sentence:
        return "quote"
    return "headline"


def make_headline(sentence: str, max_words: int = 7) -> str:
    """Short punchy on-screen headline derived from a sentence."""
    cleaned = re.sub(r"[^A-Za-z0-9$%.,' -]", "", sentence).strip(" .")
    words = cleaned.split()
    if len(words) <= max_words:
        return cleaned.upper()
    # Prefer the clause before a comma/dash if it is punchy enough.
    for sep in (" — ", " - ", ", "):
        if sep in cleaned:
            head = cleaned.split(sep)[0].split()
            if 3 <= len(head) <= max_words:
                return " ".join(head).upper()
    return " ".join(words[:max_words]).upper()


def extract_stat(sentence: str):
    m = _NUMBER.search(sentence)
    return m.group(1).strip() if m else ""


def scene_from_sentence(sentence: str, index: int = 0,
                        default_kind: str = "") -> Scene:
    kind = default_kind or infer_kind(sentence)
    poses = ["point", "think", "idea", "shrug", "celebrate", "explain",
             "walk", "wave", "jump", "run", "facepalm", "bow"]
    scene = Scene(text=sentence, kind=kind,
                  headline=make_headline(sentence),
                  pose=poses[index % len(poses)])
    if kind == "stat":
        scene.data["stat"] = extract_stat(sentence)
    if kind == "comparison":
        parts = re.split(r"\s+(?:vs\.?|versus)\s+", sentence, flags=re.I)
        if len(parts) == 2:
            scene.data["left"] = make_headline(parts[0], 4)
            scene.data["right"] = make_headline(parts[1], 4)
    if kind == "list":
        items = [i.strip(" .") for i in sentence.split(",") if i.strip()]
        scene.data["items"] = [make_headline(i, 5) for i in items[:4]]
    return scene


def parse_script(source: str, default_kind: str = ""):
    """Accept plain text, or JSON: {"title":..., "scenes":[{...}]}."""
    source = source.strip()
    if source.startswith("{"):
        doc = json.loads(source)
        scenes = []
        for i, raw in enumerate(doc.get("scenes", [])):
            if isinstance(raw, str):
                scenes.append(scene_from_sentence(raw, i, default_kind))
                continue
            scene = scene_from_sentence(raw["text"], i,
                                        raw.get("kind", default_kind))
            scene.headline = raw.get("headline", scene.headline).upper()
            scene.kicker = raw.get("kicker", "")
            scene.pose = raw.get("pose", scene.pose)
            scene.data.update(raw.get("data", {}))
            scenes.append(scene)
        return doc.get("title", ""), scenes
    title = ""
    lines = [ln.strip() for ln in source.splitlines() if ln.strip()]
    if lines and lines[0].startswith("#"):
        title = lines[0].lstrip("# ").strip()
        lines = lines[1:]
    sentences = split_sentences(" ".join(lines))
    return title, [scene_from_sentence(s, i, default_kind)
                   for i, s in enumerate(sentences)]


def topic_outline(topic: str, scenes: int = 8):
    """Offline script scaffold from a topic (no API key needed).

    Produces a retention-shaped outline: hook, stakes, evidence,
    counterpoint, payoff. Replace bracketed prompts with real facts,
    or feed the printed LLM prompt to any model for a full script.
    """
    beats = [
        f"Here is the truth about {topic} that nobody tells you.",
        f"Most people get {topic} completely wrong, and it costs them.",
        f"To understand {topic}, you first need to see how it started.",
        f"The numbers behind {topic} are bigger than you think.",
        f"But there is a catch with {topic} that changes everything.",
        f"Experts disagree about {topic}, and both sides have a point.",
        f"So what should you actually do about {topic}?",
        f"That is the real story of {topic}, and now you know it.",
    ]
    chosen = beats[:max(3, min(scenes, len(beats)))]
    return topic.title(), [scene_from_sentence(s, i)
                           for i, s in enumerate(chosen)]


def llm_prompt(topic: str, minutes: float = 1.0) -> str:
    words = int(minutes * 150)
    return (
        f"Write a {words}-word explainer script about: {topic}\n"
        "Rules: one idea per sentence; hook in the first sentence; "
        "concrete numbers where true; no filler; end with a payoff. "
        "Return JSON: {\"title\": \"...\", \"scenes\": [{\"text\": "
        "\"one sentence\", \"headline\": \"MAX 7 WORDS\", \"kind\": "
        "\"headline|stat|comparison|list|quote|stickman\"}]}")
