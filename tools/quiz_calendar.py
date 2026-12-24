#!/usr/bin/env python3
"""Which quiz takes which slot: runs the real src/longform_quiz.py main() for every Wednesday and Saturday slot, without voice, pictures,
network or upload, on a copy of the state. Prints one line per slot and every question that comes back within 60 days, also in other words
and also from the seasonal quizzes that are already out.

Usage: python tools/quiz_calendar.py [--from 2026-12-26] [--to 2027-02-28] [--late 4] [--fail 2026-12-30,2027-01-13]
--late: hours after 14:00 UTC at which the run really starts. --fail: dates on which the pub quiz render breaks.
"""
import argparse, contextlib, datetime as dt, io, json, re, shutil, sys, tempfile
from pathlib import Path
from unittest import mock
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
STATE = ["made_quiz_native.json", "used_questions.json", "used_questions_original.json", "used_pub_quiz.json", "seen_long_quiz.json"]


def name(q, key=""):
    """A question as a viewer knows it, read from what is on screen (not from the state files)."""
    n = lambda s: re.sub(r"[^a-z0-9]+", " ", str(s).lower()).strip()
    em = q.get("emoji") or (q.get("img") or {}).get("emoji")
    if em: return "emoji " + em.replace("\ufe0f", "") + " " + n(q.get("a") or q["answer"])
    if q.get("items"): return "odd " + " ".join(sorted(q["items"]))
    if q.get("img"): return f"{n(q['a'])} {sorted(q['img'].items())}"
    return f"{n(q['q'])} | {n(q.get('a') or q['answer'])}"  # a claim counts as the question it was written from


def simulate(start, end, late=4.0, fail=(), seed=1, state=ROOT / "state"):
    """[{date, kind, title, qs, videos}] per slot."""
    import learn, longform_quiz as LQ, make_video, pub_quiz as P, questions as Q, quiz_theme as QT, thumbs, worksheet_long as WL
    tmp = Path(tempfile.mkdtemp()); (tmp / "state").mkdir(); (tmp / "out").mkdir(); n = [0]; asked = []; out = []; now = [None]
    for f in STATE:
        if (state / f).exists(): shutil.copy(state / f, tmp / "state" / f)
    quiet = lambda text, voice, **k: np.zeros(int(Q_SR * (0.25 + 0.33 * len(str(text).split()))), np.float32); Q_SR = P.SR

    def opentdb(cat, diff, k):  # the mixed episode asks the internet: here every question is a new one
        n[0] += 50; return [{"q": f"Net question {n[0] + i}?", "answer": f"a{i}", "options": [f"a{i}", "b", "c", "d"], "difficulty": diff} for i in range(50)]

    def build(rounds, hook, voice, path, tts, seed, theme, timing_only=False, **k):
        if not timing_only: Path(path).write_bytes(b"x"); asked.append([q for _, r in rounds for q in r])
        return 13.0 * sum(len(r) for _, r in rounds) + 30, [(0, "x")]

    def themed(rounds, theme, hook, voice, path, *a): Path(path).write_bytes(b"x"); asked.append([q for r in rounds for q in r["qs"]]); return 700.0, [(0, "x")]
    def sheets(sh, hook, voice, path, *a, **k): Path(path).write_bytes(b"x"); asked.append([q for _, qs in sh for q in qs]); return 800.0, [(0, "x")]
    def pub(rounds, voice, path, tts, seed):
        if now[0].date().isoformat() in fail or (now[0] - dt.timedelta(hours=14)).date().isoformat() in fail: raise RuntimeError("simulated fault")
        segs, _, ch, total = P.timeline(rounds, voice, tts); Path(path).write_bytes(b"x"); asked.append([q for r in rounds for q in r["rows"]]); return total, ch, segs

    page = mock.Mock(); special = {k: dict(v) for k, v in LQ.SEASON_SPECS.items()}
    patches = [mock.patch.object(Q, "STATE", tmp / "state" / "used_questions.json"), mock.patch.object(Q, "DATA", ROOT / "data"), mock.patch.object(Q, "_opentdb", opentdb),
               mock.patch.object(Q.time, "sleep", lambda s: None), mock.patch.object(learn, "sp", lambda a, b: tmp / "state" / f"{a}_{b}.json"),
               mock.patch.object(LQ, "ROOT", tmp), mock.patch.object(LQ, "build", build), mock.patch.object(QT, "build", themed), mock.patch.object(WL, "build", sheets),
               mock.patch.object(WL, "page", lambda *a, **k: page), mock.patch.object(WL, "picture_ok", lambda qs: True), mock.patch.object(P, "build", pub),
               mock.patch.object(P, "thumbnail", lambda p, pair: Path(p).write_bytes(b"x")), mock.patch.object(thumbs, "try_subject", lambda *a, **k: "quiz_grid"),
               mock.patch.object(thumbs, "safe_make", lambda *a, **k: True), mock.patch.object(make_video, "tts_factory", lambda *a, **k: quiet),
               mock.patch.object(WL, "day_now", lambda: now[0].date()), mock.patch.dict("os.environ", {"DRY": "", "TEST": ""})]
    patches += [mock.patch.dict(sp, {"thumb": lambda p, *a, **k: Path(p).write_bytes(b"x")}) for sp in LQ.SEASON_SPECS.values() if "thumb" in sp]
    # the banks of the seasons are read from the real data folder although ROOT points to the copy
    (tmp / "data").symlink_to(ROOT / "data"); (tmp / "assets").symlink_to(ROOT / "assets")
    with contextlib.ExitStack() as st:
        for p in patches: st.enter_context(p)
        day = start
        while day <= end:
            if day.weekday() in (2, 5):
                now[0] = dt.datetime(day.year, day.month, day.day, 14, tzinfo=dt.timezone.utc) + dt.timedelta(hours=late); asked.clear(); log = io.StringIO()
                for f in (tmp / "out").glob("*"): f.unlink()
                with mock.patch.object(sys, "argv", ["longform_quiz.py", "--seed", str(seed + day.toordinal()), "--now", now[0].isoformat(timespec="minutes")[:16]]), \
                        contextlib.redirect_stdout(log), contextlib.redirect_stderr(log): LQ.main()
                made = json.loads((tmp / "state" / "made_quiz_native.json").read_text()); arms = made[-1]["arms"]
                kind = arms.get("special") or (arms.get("quiz_theme") and f"theme {arms['quiz_theme']}") or arms.get("lq_len")
                out.append(dict(date=day, kind=kind, title=made[-1]["title"], qs=[name(q) for q in asked[-1]], videos=len(list((tmp / "out").glob("*.json"))), log=log.getvalue()))
            day += dt.timedelta(days=1)
    shutil.rmtree(tmp); return out


def past(state=ROOT / "state"):
    """The seasonal quizzes that are out already, as slots: every question of their bank."""
    import worksheet_long as WL
    made = [m for m in json.loads((state / "made_quiz_native.json").read_text()) if str(m.get("special")).split("-")[0] in WL.SEASON_BANKS]
    return [dict(date=dt.date.fromisoformat(m["created"][:10]), kind=m["special"], qs=[name(q) for q in WL.season_bank(m["special"].split("-")[0])]) for m in made]


def repeats(slots, days=60):
    """[(question, first date, second date, the first wording)] for every question asked twice within `days` days or in one quiz, also in
    other words (worksheet_long.same_question: the same answer and the same or very telling words)."""
    from worksheet_long import same_question
    last, out = [], []; pair = lambda q: tuple(q.split(" | ", 1)) if " | " in q else None  # pictures and emojis: only the very same one
    for s in slots:
        for q in s["qs"]:
            out += [(q, d, s["date"], old) for old, d in last if (s["date"] - d).days <= days and (q == old or pair(q) and pair(old) and same_question(pair(q), pair(old)))]
            last.append((q, s["date"]))
    return out


def main():
    ap = argparse.ArgumentParser(); d = dt.date.fromisoformat
    ap.add_argument("--from", dest="start", type=d, default=d("2026-12-26")); ap.add_argument("--to", type=d, default=d("2027-02-28"))
    ap.add_argument("--late", type=float, default=4.0); ap.add_argument("--fail", default=""); ap.add_argument("--seed", type=int, default=1); a = ap.parse_args()
    slots = simulate(a.start, a.to, a.late, tuple(x for x in a.fail.split(",") if x), a.seed)
    for s in slots: print(f"{s['date']:%a %d %b %Y}  {s['kind']:<16} {len(s['qs']):>3} questions  {s['videos']} video  {s['title']}")
    rep = [r for r in repeats(past() + slots) if r[2] >= a.start]; print(f"{len(slots)} slots, {len(rep)} questions back within 60 days"); [print("  ", *r) for r in rep]


if __name__ == "__main__": main()
