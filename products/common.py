"""Shared bits for the product builders (books, quiz packs, shirt designs).

Only original content goes into paid products: the hand-written fact scripts and src/quiz_bank.py.
Never the Open Trivia DB questions (CC BY-SA would force the product under the same license).
"""
import glob, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "products" / "out"
FONTS = ROOT / "assets" / "fonts"
sys.path.insert(0, str(ROOT / "src"))

# Fact topics folded into book chapters
CHAPTERS = [
    ("Everyday Things", ("everyday", "food", "technology")),
    ("Your Body and Brain", ("body", "brain")),
    ("Animals and the Ocean", ("animal", "ocean")),
    ("Space and Wild Earth", ("space", "earth", "nature")),
    ("History and Forbidden Places", ("history", "forbidden")),
]


def chapter_of(topic):
    t = (topic or "").lower()
    for name, keys in CHAPTERS:
        if any(k in t for k in keys):
            return name
    return CHAPTERS[0][0]


def clean(s):
    return re.sub(r"\s+", " ", s or "").strip()


# Same fact told in different words by different scripts (fact check 2026-12-18). Each cluster appears once per
# book: the entry with the most matching lines (the dedicated script) keeps it, list entries drop their one-liner.
TOPIC_CLUSTERS = [
    r"octopus(es)?\b.*heart|three hearts|blue blood", r"jellyfish.*(baby|back into|immortal)|immortal jellyfish",
    r"mantis shrimp", r"tardigrade|water bear", r"greenland shark", r"hummingbird.*backward|fly backwards",
    r"without a (space ?)?suit|space suit", r"lightning.*(hotter|degrees|surface of the sun)",
    r"(40|forty) (to|and) (45|50|fifty).*(second)", r"tambora|1816|summer never came",
    r"moon.*(drift|centimet|away from earth)", r"challenger deep|mariana", r"blind spot",
    r"(2|two) percent of your (body )?weight|(20|twenty) percent of your (energy|oxygen|calories)", r"tickl",
    r"stomach.*(lining|replace|mucus|digest)|lining.*stomach", r"(300|three hundred) bones|\b206\b",
    r"saturn.*(dense|float|bathtub)", r"snake island|golden lancehead", r"lascaux", r"surtsey",
    r"ketchup.*(medicine|pharmac|pill|indigestion|doctor)", r"(chili|capsaicin).*bird|bird.*(chili|capsaicin)",
    r"carrot.*(purple|orange|yellow)|(purple|orange).*carrot",
]


def _cluster(text):
    t = text.lower()
    return next((i for i, rx in enumerate(TOPIC_CLUSTERS) if re.search(rx, t)), None)


def load_facts():
    """All fact scripts (done, queue, parked), deduped by title, line and topic cluster, grouped by chapter."""
    seen, seen_lines, entries = set(), set(), []
    for f in sorted(glob.glob(str(ROOT / "scripts" / "facts" / "*" / "*.json"))):
        d = json.loads(Path(f).read_text(encoding="utf-8"))
        title = clean(d.get("title"))
        if not title or title.lower() in seen:
            continue
        seen.add(title.lower())
        body = []
        for l in d.get("lines", []):
            t = clean(l.get("text"))
            key = re.sub(r"[^a-z0-9]", "", t.lower())[:45]
            if t and key not in seen_lines:  # same fact in two scripts: keep it once per book
                seen_lines.add(key); body.append(t)
        entries.append({"title": title, "hook": clean(d.get("hook")), "hook_text": clean(d.get("hook_text")),
                        "body": body, "topic": d.get("topic")})
    # owner of each cluster = entry with the most lines on it (ties: title on it, then first seen)
    owner = {}
    for i, e in enumerate(entries):
        counts = {}
        for t in e["body"]:
            c = _cluster(t)
            if c is not None: counts[c] = counts.get(c, 0) + 1
        for c, n in counts.items():
            score = (n, _cluster(e["title"] + " " + e["hook"]) == c, -i)
            if c not in owner or score > owner[c][0]: owner[c] = (score, i)
    groups = {c[0]: [] for c in CHAPTERS}
    for i, e in enumerate(entries):
        body = [t for t in e["body"] if (c := _cluster(t)) is None or owner[c][1] == i]
        if len(body) < 2:
            continue
        groups[chapter_of(e.pop("topic"))].append(dict(e, body=body))
    return groups
