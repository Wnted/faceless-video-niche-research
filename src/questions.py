"""Fetch fresh multiple-choice trivia questions, never repeating one.

Primary source: Open Trivia Database (opentdb.com, CC BY-SA 4.0).
Fallback: OpenTriviaQA on GitHub (CC BY-SA 4.0).
"""
import hashlib, json, random, re, time, urllib.parse
from pathlib import Path
import requests

STATE = Path(__file__).resolve().parent.parent / "state" / "used_questions.json"

# OpenTDB category id -> display name (only categories that read well aloud)
CATEGORIES = {  # broad-appeal only; niche categories (games, books, art) gave obscure questions
    9: "General Knowledge", 17: "Science", 22: "Geography", 23: "History",
    27: "Animals", 11: "Movies", 12: "Music", 21: "Sports",
}
FALLBACK = {  # category name -> OpenTriviaQA file
    "General Knowledge": "general", "Science": "science-technology", "Geography": "geography",
    "History": "history", "Animals": "animals", "Movies": "movies", "Music": "music",
    "Sports": "sports", "Tech": "science-technology", "Mythology": "religion-faith",
    "Books": "literature", "Art": "general", "Video Games": "video-games",
}
BAD = re.compile(r"(all of (these|the above)|none of (these|the above)|both|following|pictured|image|this picture|which of these is not|\bNOT\b|_{3,})", re.I)


def _key(q: str) -> str:
    return hashlib.sha1(re.sub(r"\W", "", q.lower()).encode()).hexdigest()[:12]


def load_used() -> set:
    return set(json.loads(STATE.read_text())) if STATE.exists() else set()


def save_used(used: set) -> None:
    STATE.parent.mkdir(exist_ok=True)
    STATE.write_text(json.dumps(sorted(used)))


def _ok(q, answers) -> bool:
    return (len(q) <= 115 and not BAD.search(q + " " + " ".join(answers)) and all(0 < len(a) <= 30 for a in answers)
            and len(set(a.lower() for a in answers)) == 4)


def _opentdb(cat_id: int, difficulty: str, n: int) -> list:
    url = (f"https://opentdb.com/api.php?amount=50&category={cat_id}"
           f"&difficulty={difficulty}&type=multiple&encode=url3986")
    for _ in range(3):
        r = requests.get(url, timeout=20)
        data = r.json()
        if data.get("response_code") == 5:  # rate limit
            time.sleep(6); continue
        out = []
        for it in data.get("results", []):
            u = urllib.parse.unquote
            q, right = u(it["question"]), u(it["correct_answer"])
            wrong = [u(x) for x in it["incorrect_answers"]]
            out.append({"q": q, "answer": right, "options": [right] + wrong, "difficulty": difficulty})
        return out
    return []


def _fallback(cat_name: str) -> list:
    url = f"https://raw.githubusercontent.com/uberspot/OpenTriviaQA/master/categories/{FALLBACK[cat_name]}"
    txt = requests.get(url, timeout=30).content.decode("latin-1")
    out = []
    for block in txt.split("#Q ")[1:]:
        lines = [l.strip() for l in block.strip().splitlines() if l.strip()]
        q = lines[0]
        ans = next((l[2:] for l in lines if l.startswith("^ ")), None)
        opts = [l[2:] for l in lines if re.match(r"^[A-D] ", l)]
        if ans and len(opts) == 4 and ans in opts:
            out.append({"q": q, "answer": ans, "options": opts, "difficulty": "medium"})
    return out


def pick(cat_id: int, n: int = 8, rng=random, plan=None) -> list:
    """Return n unused questions ordered easy -> hard."""
    used, name = load_used(), CATEGORIES[cat_id]
    plan = plan or [("easy", 3), ("medium", 3), ("hard", 2)]
    chosen = []
    try:
        for i, (diff, k) in enumerate(plan):
            if i: time.sleep(5.5)  # OpenTDB allows 1 request / 5 s
            pool = [x for x in _opentdb(cat_id, diff, 50) if _ok(x["q"], x["options"]) and _key(x["q"]) not in used]
            rng.shuffle(pool)
            chosen += pool[:k]
    except Exception as e:  # network / API failure -> fallback
        print("opentdb failed:", e)
    if len(chosen) < n:
        pool = [x for x in _fallback(name) if _ok(x["q"], x["options"]) and _key(x["q"]) not in used
                and _key(x["q"]) not in {_key(c["q"]) for c in chosen}]
        rng.shuffle(pool)
        chosen += pool[: n - len(chosen)]
    if len(chosen) < n:
        raise RuntimeError(f"only {len(chosen)} fresh questions for {name}")
    for c in chosen:
        rng.shuffle(c["options"])
        used.add(_key(c["q"]))
    save_used(used)
    return chosen[:n]


def pick_bank(items, keyf, n, rng=random):
    """n unused items from a hand-written bank (quiz_bank.py); the bank recycles once it runs dry."""
    used = load_used()
    pool = [x for x in items if _key(keyf(x)) not in used]
    if len(pool) < n:  # bank exhausted: forget this bank's history, keep everything else
        used -= {_key(keyf(x)) for x in items}; pool = list(items)
    chosen = rng.sample(pool, n)
    used |= {_key(keyf(x)) for x in chosen}
    save_used(used)
    return chosen
