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


MAX_Q_CHARS, MAX_Q_WORDS = 70, 12  # docs/quiz-design.md 2.2: big type needs short questions (was 115 chars)


# v2.2 (panel): unverifiable estimate stats ("approximately how many pencils are sold") and running-time trivia
STAT = re.compile(r"\b(approximately|roughly|estimated|on average|annually|per year|how long (was|is|did))\b", re.I)


def _ok(q, answers, max_chars=MAX_Q_CHARS, max_words=MAX_Q_WORDS) -> bool:
    return (not STAT.search(q) and len(q) <= max_chars and len(q.split()) <= max_words and not BAD.search(q + " " + " ".join(answers))
            and all(0 < len(a) <= 30 for a in answers) and len(set(a.lower() for a in answers)) == 4)


def easy_to_hard(qs):
    """Order easy -> hard: difficulty first, then question + answer length as a proxy inside one difficulty."""
    rank = {"easy": 0, "medium": 1, "hard": 2}
    return sorted(qs, key=lambda x: (rank.get(x.get("difficulty"), 1), len(x["q"]) + len(str(x.get("answer", "")))))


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
            out.append({"q": q, "answer": ans, "options": opts, "difficulty": "medium", "unchecked": True})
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
    return easy_to_hard(chosen[:n])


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


# ---- our own bank, one theme per episode (data/original_trivia.json; only sets that passed every check are in it) ----
def load_original() -> list:
    """The bank in renderer format: difficulty in words, plus theme, why, source, image_key, common_wrong and why_short, the
    spoken line from data/quiz_why_short.json (left out when the bank's why line has changed since it was written)."""
    bank = json.loads((DATA / "original_trivia.json").read_text(encoding="utf-8"))
    p = DATA / "quiz_why_short.json"; short = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    out = []
    for it in bank:
        q = dict(it, difficulty={1: "easy", 2: "medium", 3: "hard"}[it["difficulty"]], options=list(it["options"]))
        s = short.get(it["id"])
        if s and s["why"] == hashlib.sha1(it["why"].encode()).hexdigest()[:10]: q["why_short"] = s["short"]
        out.append(q)
    return out


def _original_state() -> Path:
    """Its own file: check_original_trivia.py reports a bank question found in used_questions.json as copied from OpenTDB."""
    return STATE.with_name("used_questions_original.json")


def used_original() -> set:
    p = _original_state(); return set(json.loads(p.read_text())) if p.exists() else set()


def theme_pool(used=None) -> dict:
    """{theme: [unused questions]} from the original bank; {} when the file is missing or broken, so callers fall back."""
    try: bank = load_original()
    except (OSError, ValueError, KeyError, TypeError) as e:
        print("original bank unreadable:", str(e)[:200]); return {}
    live = used is None; used, pool = used_original() if live else used, {}
    try:  # live only: a question that a seasonal quiz of the last 60 days asked in other words waits
        import worksheet_long as WL
        out = WL.season_asked() if live else []
        if out: bank = [q for q in bank if not any(WL.same_question((q["q"], q["answer"]), x) for x in out)]
    except Exception as e: print("seasonal quizzes not compared:", str(e)[:200])
    for q in bank:
        if _key(q["q"]) not in used: pool.setdefault(q["theme"], []).append(q)
    return pool


def mark_used(qs) -> None:
    p = _original_state(); p.parent.mkdir(exist_ok=True)
    p.write_text(json.dumps(sorted(used_original() | {_key(q["q"]) for q in qs})))


# ---- local, pre-verified question banks (data/questions_<lang>.json), e.g. the Spanish quiz_es channel ----
DATA = STATE.parent.parent / "data"
BAD_ES = re.compile(r"\b(todas las anteriores|ninguna de las anteriores|ambas|siguientes|imagen|foto)\b|_{3,}", re.I)
BAD_PT = re.compile(r"\b(todas as (anteriores|alternativas)|nenhuma das (anteriores|alternativas)|ambas|seguintes|imagem|foto)\b|_{3,}", re.I)


def load_bank(lang: str) -> list:
    """[{cat, difficulty, q, answer, wrong:[3]}] -> renderer format {q, answer, options, difficulty, cat}."""
    out = []
    for it in json.loads((DATA / f"questions_{lang}.json").read_text(encoding="utf-8")):
        out.append({"q": it["q"], "answer": it["answer"], "options": [it["answer"], *it["wrong"]],
                    "difficulty": it["difficulty"], "cat": it["cat"]})
    return out


def check_bank(lang: str) -> list:
    """Problems that would break rendering or make a bad question (empty list = OK)."""
    bank, seen, errs = load_bank(lang), set(), []
    for x in bank:
        k = _key(x["q"])
        if k in seen: errs.append("duplicate: " + x["q"])
        seen.add(k)
        if not _ok(x["q"], x["options"], 115, 99) or (BAD_PT if lang == "pt" else BAD_ES).search(x["q"] + " " + " ".join(x["options"])):
            errs.append("format: " + x["q"])
        if x["difficulty"] not in ("easy", "medium", "hard"): errs.append("difficulty: " + x["q"])
    return errs


def pick_file(lang: str, cat: str, n: int, rng=random, plan=None) -> list:
    """n unused questions of category cat from the local bank, ordered easy -> hard.
    When a category runs dry its used list is reset (oldest repeats beat a failed upload)."""
    st = STATE.with_name(f"used_questions_{lang}.json")
    used = set(json.loads(st.read_text())) if st.exists() else set()
    bank = [x for x in load_bank(lang) if x["cat"] == cat]
    plan = plan or [("easy", 2), ("medium", 2), ("hard", 1)]
    def fresh(d): return [x for x in bank if x["difficulty"] == d and _key(x["q"]) not in used]
    if any(len(fresh(d)) < k for d, k in plan):
        print(f"[{lang}] {cat}: bank exhausted, recycling questions - add more to data/questions_{lang}.json")
        used -= {_key(x["q"]) for x in bank}
    chosen = []
    for d, k in plan:
        pool = fresh(d); rng.shuffle(pool); chosen += pool[:k]
    if len(chosen) < n:
        raise RuntimeError(f"only {len(chosen)} questions for {cat} in questions_{lang}.json")
    for c in chosen:
        rng.shuffle(c["options"]); used.add(_key(c["q"]))
    st.write_text(json.dumps(sorted(used)))
    return easy_to_hard(chosen[:n])


if __name__ == "__main__":  # python src/questions.py es|pt  -> validate data/questions_es.json
    import sys, collections
    lang = sys.argv[1] if len(sys.argv) > 1 else "es"
    errs = check_bank(lang)
    print("\n".join(errs) or "ok")
    print(collections.Counter((x["cat"], x["difficulty"]) for x in load_bank(lang)))
    sys.exit(1 if errs else 0)
