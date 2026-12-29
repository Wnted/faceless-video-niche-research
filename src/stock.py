#!/usr/bin/env python3
"""The true stock: on which day does each live series of the YouTube channels run out of finished material? No AI, no network.

  python src/stock.py          -> a table: series, usable pieces, first empty day
  python src/stock.py --json   -> the same as JSON

It walks through the calendar slot by slot with the rules of the real pickers (facts.next_script, longform_explained.pick, longform_sleep.next_episode,
longform_quiz.main), so scripts that are used, wait for a second fact check or a look at their drawings, or are bound to a date do not count as stock.
Used by health.py (daily report) and daily_check.py (the GitHub message). TikTok quiz: python src/tiktok_daily.py stock.
"""
import contextlib, datetime as dt, io, json, random, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
HORIZON = 400   # days to look ahead
UTC = dt.timezone.utc


def _json(p, default):
    p = ROOT / p
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def _scripts(folder): return [json.loads(p.read_text(encoding="utf-8")) for p in sorted((ROOT / folder).glob("*.json"))]


def slots(workflow, now, days=HORIZON):
    """The planned times of a workflow after now, read from its cron lines (minute hour * * weekdays). GitHub starts them hours late, the day is what counts."""
    text = (ROOT / ".github/workflows" / workflow).read_text(encoding="utf-8")
    line = re.search(r"^\s*schedule:\s*\[(.*?)\]", text, re.M); out = []
    for c in re.findall(r'cron:\s*"([^"]+)"', line.group(1) if line else ""):
        m, h, dom, mon, dow = c.split()
        if dom != "*" or mon != "*": raise ValueError(f"{workflow}: cannot read the cron {c}")
        want = None if dow == "*" else {int(x) % 7 for x in dow.split(",")}
        for n in range(days + 1):
            d = now.date() + dt.timedelta(n); t = dt.datetime(d.year, d.month, d.day, int(h), int(m), tzinfo=UTC)
            if t > now and (want is None or d.isoweekday() % 7 in want): out.append(t)
    return sorted(out)


def walk(times, scripts, gate):
    """(usable, first slot without a script or None). A dated script goes first, like in the real pickers: the window that closes first."""
    left, used = list(scripts), 0
    ends = lambda s: str(s.get("post_until") or "9999")
    for t in times:
        g = [(gate(s, t), i) for i, s in enumerate(left)]
        due, free = [i for x, i in g if x == "due"], [i for x, i in g if x == "open"]
        if not due and not free: return used, t
        left.pop(min(due, key=lambda i: ends(left[i])) if due else free[0]); used += 1
    return used, None


def facts_shorts(now):
    import facts, visual_gate
    ok = [s for s in _scripts("scripts/facts/queue") if facts.second_checked(s) and not visual_gate.hold(s) and not visual_gate.unpicked(s)]
    return walk(slots("produce-facts.yml", now), ok, facts.date_gate)


def explained(now):
    import facts, visual_gate
    used = set(_json("state/longform_explained.json", {}).get("used", []))
    ok = [s for s in _scripts("scripts/longform_explained/queue") if s["id"] not in used and ("fact_check" not in s or facts.second_checked(s)) and not visual_gate.unpicked_long(s)]
    return walk(slots("longform-explained.yml", now), ok, facts.date_gate)


def sleep(now):
    import longform_sleep as S
    used = S.used_episodes(); eps = []
    for e in S.episodes():
        words = sum(len(l["text"].split()) for c in e["chapters"] for l in c["lines"])
        if e["id"] not in used and words >= S.EP_WORDS and (S.SLEEP_DIR / "clips" / f"{e['id']}.json").exists(): eps.append(e)
    n = 0
    for t in slots("longform-sleep.yml", now):
        if not eps: return n, t
        if eps[0].get("not_before", "") > str(t.date()): return n, t   # the real picker waits for this one and posts nothing
        eps.pop(0); n += 1
    return n, None


def quizzes(now):
    """(themes, pub): the long quiz calendar walked once, with the real choice of questions on a copy of what was used (a pub quiz and a themed quiz
    share one bank). The long arm draws from our own bank too; when 8 x 12 questions are not left it falls back to a
    standard themed episode, and only when no theme is left does the quiz need questions from a free website."""
    import long_uploads, longform_quiz as LQ, pub_quiz as P, questions as Q, quiz_theme as QT
    made = list(_json("state/made_quiz_native.json", [])); long_ok = long_uploads.allowed("quiz"); used, bank = P.load_used(), Q.used_original()
    keys = lambda rounds: {Q._key(r["q"]) for rd in rounds for r in rd["rows"] if rd["key"] in ("quick", "truth", "final")}
    themes, pub = [0, None], [0, None]
    for t in slots("longform-quiz.yml", now):
        ep, away, arm = len(made) + 1, (t.date() - P.FIRST).days, "other"
        season = LQ.season_due(t, made)
        turn = away >= 0 and away % P.EVERY == 0 and not any(P.is_pub(m) and m["created"][:10] == str(t.date()) for m in made)
        if turn and not P.capacity(used, bank)[1]: pub[1] = pub[1] or t; turn = False
        if turn and not (season and LQ.season_left(season, t) < 7):
            nr = 1 + sum(P.is_pub(m) for m in made); rounds = P.planned(nr, used, bank) or P.draw_rounds(random.Random(nr), None, used, bank)
            used |= {r["key"] for rd in rounds for r in rd["rows"]}; bank |= keys(rounds); pub[0] += 1; arm = P.KIND
        elif season: made.append({"created": t.isoformat(), "arms": {"lq_len": season}, "special": LQ.SEASON_SPECS[season]["tag"](t)}); continue
        elif not (ep % 3 == 0 or ep % 6 == 4 or ep % 12 == 7) and not themes[1]:   # else a worksheet or picture episode: made from pictures, never empty
            own = None
            if long_ok and ep % 2 == 0:
                try:
                    own = LQ.own_mixed_rounds(random.Random(f"long:{ep}"), LQ.LENGTHS["long"]["rounds"], LQ.LENGTHS["long"]["per_round"], used=bank)
                except RuntimeError:
                    own = None
            if own is not None:
                bank |= {Q._key(q["q"]) for _, qs in own for q in qs}; themes[0] += 1; arm = "long"
            else:
                ready = QT.next_themes(bank)
                if not ready: themes[1] = t
                else: bank |= {Q._key(q["q"]) for r in QT.pick_rounds(ready[0], random.Random(ep), used=bank) for q in r["qs"]}; themes[0] += 1
        made.append({"created": t.isoformat(), "arms": {"lq_len": arm}})
        if themes[1] and pub[1]: break
    return tuple(themes), tuple(pub)


def own_quiz(now): return quizzes(now)[0]


def pub_quizzes(now): return quizzes(now)[1]


SERIES = [("Facts Shorts", facts_shorts), ("Facts long videos", explained), ("Facts sleep videos", sleep), ("Long quiz, own questions", own_quiz), ("Pub quiz", pub_quizzes)]


def table(now=None):
    """[{name, pieces, empty: 'YYYY-MM-DD' or None, days}] ; a series that cannot be counted carries "error" instead, never a made-up number."""
    now = now or dt.datetime.now(UTC); out = []
    for name, fn in SERIES:
        try:
            with contextlib.redirect_stdout(io.StringIO()): n, t = fn(now)
            out.append({"name": name, "pieces": n, "empty": f"{t:%Y-%m-%d}" if t else None, "days": (t.date() - now.date()).days if t else HORIZON})
        except Exception as e: out.append({"name": name, "error": f"{type(e).__name__}: {str(e)[:150]}"})
    return out


if __name__ == "__main__":
    rows = table()
    if "--json" in sys.argv: print(json.dumps(rows, indent=1))
    else:
        for r in rows: print(f"{r['name']:26}" + (f"NOT COUNTED ({r['error']})" if "error" in r else f"{r['pieces']:4} usable   first empty day {r['empty'] or 'none within ' + str(HORIZON) + ' days'}"))
    sys.exit(any("error" in r for r in rows))
