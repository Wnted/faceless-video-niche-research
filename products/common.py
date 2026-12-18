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


def load_facts():
    """All fact scripts (done, queue, parked), deduped by title, grouped by chapter."""
    seen, seen_lines, groups = set(), set(), {c[0]: [] for c in CHAPTERS}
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
        if len(body) < 2:
            continue
        groups[chapter_of(d.get("topic"))].append(
            {"title": title, "hook": clean(d.get("hook")), "hook_text": clean(d.get("hook_text")), "body": body})
    return groups
