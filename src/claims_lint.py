"""Finds invented statistics in quiz titles, hooks and tags ("Only 1% Can Pass", "Most people stop at number 6").

python src/claims_lint.py   -> lints the whole repo's quiz text, exits 1 on errors (also run by check_quiz.py)
A line passes when it is true by construction ("Can you get 10/10?", "Round 4 is the hardest" when rounds are ordered that
way) or when its item carries a "source" field. Questions and answers are not linted: "25% of 200" is maths.
"""
import ast, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
N = r"(?:\d+(?:[.,]\d+)?|\{\w+\})"
RULES = [("invented share", rf"\bonly\s+{N}\s*(?:%|percent\b)"),
         ("invented share", rf"\btop\s+{N}\s*(?:%|percent\b)"),
         ("invented share", rf"{N}\s*(?:%|percent)\s+of\b"),
         ("invented share", rf"\b{N}\s+(?:out of|in)\s+{N}\s+(?:people|adults|viewers|americans)\b"),
         ("invented share", rf"{N}\s*(?:%|percent)\s+(?:can(?:not|'t)?|fail|pass|miss|get|know|solve|quit|find|spot|score|stop)"),
         ("invented share", rf"\b(?:only|less than|fewer than|under|over|more than)\s+(?:{N}\s*(?:%|percent\b)|{N}\s+(?:out of|in)\s+{N})"),
         ("invented share", rf"\b(?:{N}|one)\s+(?:out of|in)\s+(?:{N}|ten|a\s+hundred|a\s+thousand|a\s+million)\s+(?:can(?:not|'t)?|fails?|pass(?:es)?|miss(?:es)?|gets?|knows?|solves?|finds?|spots?)\b"),
         ("claim about people", r"\b(?:most|few)\s+of\s+(?:you|us|them)\b"),
         ("claim about people", r"\b(?:doctors|teachers|adults|kids|geniuses|experts)\s+(?:pass|fail|miss|get)\b"),
         ("unmeasured average", r"\b(?:the\s+)?average\s+(?:score|person|viewer|player)\s+(?:is|gets?|scores?|fails?|misses)\b"),
         ("claim about people", r"\b(?:most|few|no)\s+(?:people|adults|americans|viewers|players|kids|teachers|doctors)\b"),
         ("claim about people", r"\b(?:nobody|no one|everyone|everybody)\s+(?:can|gets?|passes|fails|misses)\b"),
         ("only X can", r"\bonly\s+(?:(?:a|the|true|real|\w+)\s+){0,2}(?:genius(?:es)?|experts?|fans?|readers|americans|kids|foodies|lovers|buffs|people)\b"),
         ("unmeasured average", r"\b(?:smarter than|beat|above)\s+(?:the\s+)?average\b"),
         ("only X can (es/pt)", r"\bs(?:olo|ó|o)\s+(?:los\s+|os\s+)?g[eéê]nios\b")]
RX = [(name, re.compile(p, re.I)) for name, p in RULES]
# modules whose text strings end up in titles, hooks, tags, captions or speech of quiz videos
CODE = ["make_video.py", "quiz_formats.py", "find_it.py", "flags.py", "worksheet.py", "worksheet_long.py", "titles.py", "longform_quiz.py", "longform.py", "render.py"]
# Known lines in files another sprint item owns (quiz-longform-rebuild): printed as warnings until that item replaces them.
# Exact strings only, so a new claim in the same file still fails. Delete an entry once its line is gone.
PENDING = {"longform_quiz.py": {"Only Geniuses Score 40+", "Can You Beat the Average Score?", "Are You Smarter Than Average?",
                                "Solo los genios sacan más de 40", "only 1% can pass", "Beat the Average Score?",
                                "Smarter Than Average?", "Solo genios: más de 40"}}


def claims(text):
    """Names of the rules a line breaks (empty = fine)."""
    return [name for name, rx in RX if rx.search(str(text))]


def lint_items(items):
    """items: [(where, text, item or None)]. An item dict with a non-empty "source" may state its number."""
    return [f"{where}: {'/'.join(dict.fromkeys(c))} in {text!r}" for where, text, item in items
            if (c := claims(text)) and not (isinstance(item, dict) and str(item.get("source") or "").strip())]


def pack_items(packs):
    """Titles, names, hooks and tags of worksheet packs. A title may be a string or {"text", "source"}."""
    for p in packs:
        for key in ("name", "titles", "hooks", "tags"):
            for t in ([p.get(key)] if key == "name" else p.get(key) or []):
                yield (f"pack {p.get('id')} {key}", t["text"], t) if isinstance(t, dict) else (f"pack {p.get('id')} {key}", t, p)


def code_items(path):
    """Every text literal of a module except docstrings (f-strings with {x} for the values, as the viewer would see them)."""
    tree = ast.parse(Path(path).read_text(encoding="utf-8")); skip = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant): skip.add(id(n.value))  # docstrings
        if isinstance(n, ast.JoinedStr): skip |= {id(v) for v in n.values}
    for n in ast.walk(tree):
        if isinstance(n, ast.JoinedStr):
            yield Path(path).name + f":{n.lineno}", "".join(v.value if isinstance(v, ast.Constant) else "{x}" for v in n.values), None
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in skip:
            yield Path(path).name + f":{n.lineno}", n.value, None


def repo_errors():
    """(errors, warnings) over all quiz text in the repo."""
    packs = json.loads((ROOT / "data" / "worksheet_packs.json").read_text(encoding="utf-8"))["packs"]
    items, warn = list(pack_items(packs)), []
    for f in CODE:
        for it in code_items(ROOT / "src" / f):
            if it[1] in PENDING.get(f, ()): warn += lint_items([it])
            else: items.append(it)
    return lint_items(items), warn


if __name__ == "__main__":
    errs, warn = repo_errors()
    for w in warn: print("warning (owned by quiz-longform-rebuild):", w)
    for e in errs: print("error:", e)
    print(f"claims_lint: {len(errs)} errors, {len(warn)} known warnings")
    sys.exit(1 if errs else 0)
