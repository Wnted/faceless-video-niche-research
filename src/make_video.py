"""Make one quiz video + metadata. Usage: python src/make_video.py [--out out] [--seed N]"""
import argparse, datetime as dt, json, random, re, sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import questions as Q
import render
import learn
import guard

ROOT = Path(__file__).resolve().parent.parent
VOICES = ["af_bella", "af_heart"]  # house voice + challenger (docs/quiz-design.md 2.10)
# {n} = number of questions, {k} = position of the hardest question. Filled per video so the hook
# never promises something the video doesn't have (no made-up stats, no "question 6" in a 5-question quiz).
# True by construction: checked by claims_lint.py.
HOOKS = ["Can you get {n} out of {n}?", "Question {k} is the hardest", "How many can you get?", "Can you get them all?",
         "Can you get question {k}?"]
# rounds are ordered by how visible the change is, so the last one is the hardest to see
FLAG_HOOKS = ["Can you find the wrong flag?", "Can you find all {n}?", "Find the odd flag!",
              "Round {n} is the hardest", "Spot the odd flag out!"]
COUNTS = ["4", "6"]  # count arm (learn.QUIZ_ARMS): 4 vs 6 rounds tests the 11-30 s length data
COUNT_FORMATS = ("trivia", "emoji")  # short rounds; the others keep their spec round count (quiz_formats.ROUNDS, flags 4)
PLANS = {4: [("easy", 1), ("medium", 2), ("hard", 1)], 5: [("easy", 2), ("medium", 2), ("hard", 1)],
         6: [("easy", 2), ("medium", 2), ("hard", 2)]}
EMOJI = ["🧠", "🤔", "🔥", "🎯", "✅"]
TAGS = {"General Knowledge": "generalknowledge", "Science": "science", "Geography": "geography",
        "History": "history", "Animals": "animals", "Movies": "movies", "Music": "music",
        "Sports": "sports", "Tech": "technology", "Mythology": "mythology", "Books": "books",
        "Art": "art", "Video Games": "gaming"}
EXTRA_TAGS = {"General Knowledge": ["general knowledge", "pub quiz"], "Science": ["science", "physics", "chemistry", "biology"],
              "Geography": ["geography", "countries", "capitals", "world map"], "History": ["history", "world history", "history facts"],
              "Animals": ["animals", "wildlife", "nature"], "Movies": ["movies", "film", "movie trivia"],
              "Music": ["music", "songs", "music trivia"], "Sports": ["sports", "football", "sports trivia"]}


def flag_title(hook):
    """Title of an odd-flag Short. The suffix only comes when the hook does not mention the flag itself (a video went out as
    "Find the odd flag! Find the odd flag")."""
    return (f"{hook} 🚩" if "flag" in hook.lower() else f"{hook.rstrip('.')}{'' if hook[-1] in '?!' else ':'} Odd Flag Quiz 🚩")[:100]


def prefixed(prefix, hook):
    """"Prefix: hook", or just the hook when it already repeats a word of the prefix ("Emoji Quiz: ... from the emojis")."""
    stem = lambda t: {w.rstrip("s") for w in re.findall(r"[a-z]+", t.lower()) if len(w) > 3}
    return hook if stem(prefix) & stem(hook) else f"{prefix}: {hook}"


def quiz_tags(name):
    n = name.lower()
    return [f"{n} quiz", f"{n} trivia", *EXTRA_TAGS.get(name, [n]), "quiz", "trivia", "brain teaser", "shorts"]


def topic_tag(topic):
    """Short hashtag word for a script topic: "space, Earth and extreme nature" -> "space", "the human body and
    everyday science" -> "humanbody". The old topic.replace(" ", "") gave "#space,Earthandextremenature" (the comma
    ends the hashtag) and "#everydayobjectsandtechnologyfacts", which cut the title off mid-tag."""
    head = re.split(r",| and | y | e | et | und |&", str(topic or "").strip(), maxsplit=1)[0]
    words = [w for w in re.findall(r"\w+", head.lower()) if w not in ("the", "la", "el", "le", "les", "die", "der", "das", "o", "a", "os", "as")]
    return "".join(words)[:18] or "facts"


def fit_title(base, tags, limit=100):
    """Title + whole hashtags only while they fit in `limit` chars (never a cut-off tag like "#shor")."""
    out = str(base).strip()[:limit]
    for t in dict.fromkeys(str(tags).split()):
        if len(out) + 1 + len(t) <= limit: out += " " + t
    return out


def facts_description(sc, tag, credit=""):
    """EN facts Short: one line about this video, the pages that were opened to check it, and who reads it. The claim is the about line;
    scripts from before 2026-12-22 have no claim or sources and use the hook."""
    seen, src = set(), []
    for x in sc.get("sources") or []:
        if x.get("checked") == "opened" and x.get("url") and x["url"] not in seen: seen.add(x["url"]); src.append(f"{x.get('name') or 'Source'}: {x['url']}")
    about = str(sc.get("claim") or sc["hook"]).strip().rstrip(".") + "."
    parts = [sc["title"], about, "Sources:\n" + "\n".join(src) if src else "", "The voice is AI narration.",
             f"#facts #{tag}facts #shorts\n{credit}".strip()]
    return "\n\n".join(p for p in parts if p).replace("<", "").replace(">", "")


def tts_factory(speed=1.15):  # v2.1: ~172 wpm (1.08 measured 162 wpm); spec range 150-180
    from kokoro_onnx import Kokoro
    import say_map, voice_check
    k = Kokoro(str(ROOT / "models/kokoro.onnx"), str(ROOT / "models/voices.bin"))
    def tts(text, voice, speed=speed):  # speed: per-call override (worksheet real_test hook must fit 1.2 s)
        if voice[0] == "j":  # espeak can't read kanji: misaki G2P -> phonemes
            import ja_g2p
            s, sr = k.create(ja_g2p.phonemes(text), voice=voice, speed=speed, is_phonemes=True)
        else:
            if voice[0] in "ab": voice_check.hear(text); text = say_map.say(text)  # hear: log words nobody checked; say: words espeak reads wrong; sound only, captions keep the real spelling
            s, sr = k.create(text, voice=voice, speed=speed, lang={"b": "en-gb", "e": "es", "p": "pt-br", "f": "fr-fr", "h": "hi"}.get(voice[0], "en-us"))
        s = np.asarray(s, np.float32)
        loud = np.flatnonzero(np.abs(s) > 0.01)  # -40 dBFS: Kokoro adds ~0.4 s of leading silence; trim to 30 ms
        if loud.size: s = s[max(0, loud[0] - int(0.03 * sr)): loud[-1] + int(0.03 * sr)]
        return s * 0.95
    return tts


def guarded(ch, arms, fp_of, choices, seed):
    """Re-roll free choices if this upload would look like one of the channel's last 30. Never blocks.
    Returns (arms, seed, fingerprint); arms is updated in place."""
    hist = guard.load_history(learn.sp("made", ch), learn.sp("videos", ch))
    cur = {**{k: arms[k] for k in choices if k in arms}, **({"seed": seed} if "seed" in choices else {})}
    pick, fp, log = guard.reroll(lambda p: fp_of({**cur, **p}), choices, cur, hist, seed)
    for l in log: print(f"[{ch}] {l}")
    seed = pick.get("seed", seed)
    arms.update({k: v for k, v in pick.items() if k != "seed"})
    return arms, seed, fp


def quiz_question(qs):
    """Quiz comment-question ending: the two hardest questions' answers as A / B pills ("Question k" if an answer is long)."""
    order = sorted(range(len(qs)), key=lambda i: (["easy", "medium", "hard"].index(qs[i].get("difficulty", "easy")), i))[-2:]
    a, b = sorted(order)
    pill = lambda i: f"Question {i + 1}"  # panel: answer words ("CELS / MACK") on the end card made no sense
    if pill(a).lower() == pill(b).lower(): return None
    return {"text": "Which one got you?", "a": pill(a), "b": pill(b)}


def unused_hooks(hooks, arms, recent):
    """Hooks not used with this category (None for formats without one) in the recent uploads; all hooks if none left.
    The guard's re-roll may only pick from these, so it can't bring back a title from the last 15 uploads."""
    used = {r.get("hook") for r in recent if r.get("category") == arms.get("category")}
    left = [h for h in hooks if h not in used or h == arms.get("hook")]
    return left or list(hooks)


def quiz_guard(arms, fmt, hooks, seed, recent=()):
    """Only the title hook is re-rolled: voice / count / music / hook_style are A/B arms and must stay unbiased."""
    hooks = unused_hooks(hooks, arms, recent)
    def fp_of(p):
        hl = f"{p['hook']}|{arms.get('hook_style', 'challenge')}"
        if arms.get("ending") == "comment_q": hl = f"{hl}|cq"
        if arms.get("ws_loop", "off") != "off": hl = f"{hl}|{arms['ws_loop']}"
        return guard.fingerprint(f"{arms.get('category', fmt)} {p['hook']}", hook_layout=hl, caption_look=fmt,
                                 voice=arms.get("voice", ""), theme_format=render.FORMAT_THEME.get(fmt, fmt))
    arms, _, fp = guarded("quiz", arms, fp_of, {"hook": hooks}, seed)
    return fp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out"); ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--category", type=int, default=None)
    ap.add_argument("--format", choices=learn.QUIZ_FORMATS + learn.RETIRED_FORMATS, default=None)
    ap.add_argument("--channel", default="quiz")
    ap.add_argument("--pack", default=None, help="worksheet: force a pack id from data/worksheet_packs.json (local preview / smoke)")
    ap.add_argument("--ending", choices=["loop", "comment_q"], default=None, help="facts + quiz trivia: force the ending arm (smoke test)")
    ap.add_argument("--cap-size", choices=["big", "small"], default=None, help="facts: force the cap_size arm (smoke test)")
    ap.add_argument("--visual-3d", choices=["off", "on"], default=None, help="facts: force the visual_3d arm (Blender space clips)")
    ap.add_argument("--opening", choices=["std", "guess"], default=None, help="facts: force the opening arm on any script (smoke test only, never for an upload)")
    ap.add_argument("--tries", type=int, default=3, help="facts / motivation: how many scripts to try when a render fails (smoke test: 1, so it turns red)")
    ap.add_argument("--arm", action="append", default=[], metavar="DIM=VALUE",
                    help="quiz: force an A/B arm, e.g. --arm voice=af_bella --arm count=4 (smoke tests / reviews)")
    ap.add_argument("--pace", choices=["std", "tiktok"], default="std", help="quiz: tiktok = laid out for the TikTok app and checked for it; emoji / flags / fakeflag: seven fast levels in 22 s (tiktok_quiz.py), trivia / listfill / worksheet: tiktok_scenes.py")
    a = ap.parse_args()
    seed = a.seed if a.seed is not None else random.SystemRandom().randrange(1 << 30)
    rng = random.Random(seed)
    if a.channel in ("facts", "motivation", "facts_es", "facts_pt", "facts_fr", "facts_de", "facts_hi", "motivation_es", "facts_ja", "motivation_pt", "facts_psych"):
        return make_facts(a, seed, rng)
    if a.channel in ("quiz_es", "quiz_pt"):
        return make_quiz_lang(a, seed, rng)
    if a.pace == "tiktok":
        import tiktok_quiz
        return tiktok_quiz.make(a, seed, rng)
    made_p = learn.sp("made")
    made = json.loads(made_p.read_text()) if made_p.exists() else []
    ep = len(made) + 1
    import quiz_formats as QF
    # content tests first (learn.TESTS, fixed share until n were made), then the format prior; only when --format is not given.
    # Own rng, so the shared one gives the same video as before when no test is drawn.
    test = None if a.format or a.pack else learn.pick_test(made, random.Random(f"test:{seed}"))
    fmt = a.format or (learn.TESTS[test]["format"] if test else None) or ("worksheet" if a.pack else None) or learn.choose({"format": [f for f in learn.draw_formats(made) if QF.available(f)]}, rng,
                                   prior={"format": learn.FORMAT_PRIOR})["format"]
    out = ROOT / a.out; out.mkdir(exist_ok=True)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M")
    mp4 = out / f"quiz-{stamp}.mp4"
    recent = [m.get("arms", {}) for m in made[-15:]]
    forced = dict(x.split("=", 1) for x in a.arm)
    def ab_arms(arms, counted=True):
        """The four quiz A/B arms (learn.QUIZ_ARMS, docs/quiz-design.md section 4), --arm overrides last."""
        arms.update(learn.quiz_arms(rng))
        if not counted: arms.pop("count", None)
        arms.update({k: v for k, v in forced.items() if k in learn.QUIZ_ARMS and (counted or k != "count")})
        return arms
    def end_cta():
        """end_cta arm (render.END_CTAS): spoken + on-screen pointer to the long-form quizzes. Own rng so the shared one
        does not move (off = the same video as before the arm existed). Fail soft to off."""
        if forced.get("end_cta") in render.END_CTAS: return forced["end_cta"]
        try: return learn.choose({"end_cta": render.END_CTAS}, random.Random(f"end_cta:{seed}"))["end_cta"]
        except Exception as e: print("end_cta arm fell back to off:", str(e)[:100]); return "off"
    def fresh(spec, keys):
        """Same title twice in a row got 0 views (2026-12-17): re-pick hook/category combos used in the last 15 uploads."""
        for _ in range(12):
            arms = learn.choose(spec, rng)
            if not any(all(r.get(k) == arms.get(k) for k in keys) for r in recent): return arms
        return arms
    if fmt == "worksheet":  # docs/quiz-design.md section 0: the whole quiz on one paper worksheet, themed pack
        try:
            import worksheet as WS
            pack = WS.find_pack(a.pack) if a.pack else WS.choose_pack(rng, recent, prefix=learn.TESTS[test]["packs"] if test else None)
            arms = ab_arms({"category": pack["name"]}, False)
            # a test pack from the normal draw belongs to its test too, or the test would run past its n uploads
            if not a.pack: test = test or next((k for k, t in learn.TESTS.items() if t["packs"] and pack["id"].startswith(t["packs"])), None)
            arms["hook"] = rng.choice(pack["titles"])
            # ws_loop arm (worksheet only, docs/quiz-design.md section 0): "real_test" = row 10 stamp + spoken open loop.
            # Own rng: the shared one must not move, so ws_loop=off picks the same questions as before the arm existed.
            arms["ws_loop"] = forced.get("ws_loop") if forced.get("ws_loop") in WS.WS_LOOPS else \
                learn.choose({"ws_loop": WS.WS_LOOPS}, random.Random(f"ws_loop:{seed}"))["ws_loop"]
            # rows arm (worksheet only): 10 rows in 60-90 s vs 7 bigger ones in about 45 s. arms["hook"] stays the pack's title for 10.
            arms["rows"] = forced.get("rows") if forced.get("rows") in WS.ROWS else \
                learn.choose({"rows": WS.ROWS}, random.Random(f"rows:{seed}"))["rows"]
            # row1 test (learn.OPENING_TESTS): the first answer after the normal think time vs inside about 4 s. None = still queued.
            r1 = forced.get("row1") if forced.get("row1") in WS.ROW1 else learn.opening_arm("row1", random.Random(f"row1:{seed}"))
            if r1: arms["row1"] = r1
            n = int(arms["rows"])
            arms["end_cta"] = end_cta()
            fp = quiz_guard(arms, fmt, pack["titles"], seed, recent)
            qs = WS.pick_questions(pack, rng, n, opener=True)
            title = WS.for_rows(arms["hook"], n)
            dur = WS.build(title, qs, arms["voice"], mp4, tts_factory(), seed, music=arms["music"],
                           hook_style=arms["hook_style"], ws_loop=arms["ws_loop"], end_cta=arms["end_cta"], row1=arms.get("row1", "std"))
            title, desc, cap, tags = WS.meta(pack, title, qs)
            extra = {"questions": [q["q"] for q in qs], "answers": [q["a"] for q in qs]}
        except Exception as e:  # a new format must never block the upload
            if a.format == "worksheet": raise  # smoke test: show the real error
            print("worksheet failed, making a flag quiz instead:", repr(e)); fmt, test = "flags", None
    if fmt == "findit":  # one-round picture puzzle, 12-15 s (find_it.py)
        try:
            import find_it as FI
            k = sum((m.get("arms") or {}).get("format") == "findit" for m in made)
            p = FI.make(forced["puzzle"], seed) if forced.get("puzzle") in FI.KINDS else FI.nth(k, seed, {r.get("hook") for r in recent})
            arms = ab_arms({"hook": rng.choice(p["titles"]), "puzzle": p["kind"]}, False)
            arms.pop("hook_style")  # the prompt is always spoken and on screen
            fp = quiz_guard(arms, fmt, p["titles"], seed, recent)
            dur, qs, name, hook = QF.make(fmt, arms["hook"], arms["voice"], mp4, tts_factory(), seed, 0, rng, music=arms["music"], puzzle=p)
            title, desc, cap, tags = format_meta(fmt, hook, name, qs, rng)
            extra = {"questions": [p["say"]], "answers": [p["reason"]], "puzzle": {x: p[x] for x in ("kind", "seed", "px")}}
        except Exception as e:  # a new format must never block the upload
            if a.format: raise
            print("findit failed, making a flag quiz instead:", repr(e)); fmt, test = "flags", None
    elif fmt in QF.FORMATS:
        arms = ab_arms(fresh({"hook": QF.HOOKS[fmt]}, ["hook"]), fmt in COUNT_FORMATS)
        arms["end_cta"] = end_cta()
        fp = quiz_guard(arms, fmt, QF.HOOKS[fmt], seed, recent)
        try:
            dur, qs, name, hook = QF.make(fmt, arms["hook"], arms["voice"], mp4, tts_factory(), seed, 0, rng,
                                          n=arms.get("count"), music=arms["music"], hook_style=arms["hook_style"],
                                          end_cta=arms["end_cta"])
            title, desc, cap, tags = format_meta(fmt, hook, name, qs, rng)
            extra = {"questions": [q["q"] for q in qs]}
            if fmt == "genius": arms["category"] = name
        except Exception as e:
            if fmt not in ("listfill", "clues") or a.format: raise
            print(f"{fmt} failed, making a flag quiz instead:", repr(e))  # a new format must never block the upload
            fmt, test = "flags", None
    if fmt == "flags":
        import flags, odd_flags
        arms = ab_arms(fresh({"hook": FLAG_HOOKS}, ["hook"]), False)
        arms["end_cta"] = end_cta()
        fp = quiz_guard(arms, fmt, FLAG_HOOKS, seed, recent)
        n = 4; hook, voice = arms["hook"].format(n=n), arms["voice"]
        arms["flags_version"] = odd_flags.VERSION  # not a random arm: marks the new flag Shorts for comparing by hand
        dur, rounds = odd_flags.build(hook, voice, mp4, tts_factory(), seed, n=n, music=arms["music"], hook_style=arms["hook_style"],
                                  end_cta=arms["end_cta"])
        title = flag_title(hook)
        desc = ("Find the odd flag out in every round. The last round is the hardest. "
                f"{flags.ASK}\n\n#flags #geography #shorts")
        cap = f"{ended(hook)} {flags.ASK} 👇 #flags #geography #fyp"
        tags = ["flags", "flag quiz", "geography", "spot the difference", "puzzle", "brain teaser", "shorts"]
        extra = {"rounds": [f"{r['name']} ({r['kind']})" for r in rounds]}
    elif fmt not in QF.FORMATS and fmt != "worksheet":  # trivia (retired, only with --format trivia)
        names = {v: k for k, v in Q.CATEGORIES.items()}
        arms = ab_arms(fresh({"category": list(names), "hook": HOOKS, "ending": ["loop", "comment_q"]}, ["category", "hook"]))
        if a.ending: arms["ending"] = a.ending
        name = Q.CATEGORIES[a.category] if a.category else arms["category"]
        arms["category"] = name
        fp = quiz_guard(arms, fmt, HOOKS, seed, recent)
        n = int(arms["count"])
        import quiz_formats as QF2
        qs = QF2.medium_first(Q.pick(names[name], n, rng, PLANS[n]))  # open medium, hardest last
        k = max(i for i, q in enumerate(qs, 1) if q["difficulty"] == max((x["difficulty"] for x in qs), key=["easy", "medium", "hard"].index))
        hook, voice = arms["hook"].format(n=n, k=k), arms["voice"]
        cq = quiz_question(qs) if arms.get("ending") == "comment_q" else None
        arms["end_cta"] = "off" if cq else end_cta()  # the comment-question ending owns the last line
        kw = dict(fmt="trivia", music=arms["music"], hook_style=arms["hook_style"], end_cta=arms["end_cta"])
        try:
            dur = render.build(qs, name, hook, voice, mp4, tts_factory(), seed, ending=cq, **kw)
        except Exception as e:  # fail soft: comment-question ending broke -> today's loop ending
            if not cq: raise
            print("quiz ending comment_q failed, using loop:", str(e)[:160]); arms["ending"] = "loop"
            dur = render.build(qs, name, hook, voice, mp4, tts_factory(), seed, **kw)
        if arms.get("ending") == "comment_q" and not cq: arms["ending"] = "loop"
        tag = TAGS[name]; ask = cq["text"] if arms.get("ending") == "comment_q" else "Comment your score!"  # what the video says
        title = f"{prefixed(name + ' Quiz', hook)} {rng.choice(EMOJI)}"[:100]
        desc = (f"{name} trivia quiz: {n} questions from easy to hard. {ask}\n\n"
                f"#quiz #{tag} #shorts\n\n"
                "Questions from the Open Trivia Database (opentdb.com) / OpenTriviaQA, licensed CC BY-SA 4.0.")
        cap = f"{ended(hook)} {ask} 👇 #quiz #{tag} #fyp"
        tags = quiz_tags(name)
        extra = {"questions": [q["q"] for q in qs]}
    arms["format"] = fmt
    if test: arms["test"] = test  # weights.json then scores each content test
    meta = {"file": mp4.name, "title": title, "description": desc, "category": arms.get("category", "Flags" if fmt in ("flags", "fakeflag") else fmt),
            "seed": seed, "arms": arms, "fp": fp, "duration": round(dur, 1), "render_s": render.build.last_render_s,
            "tiktok_caption": cap, "tags": tags, **extra}
    (out / f"quiz-{stamp}.json").write_text(json.dumps(meta, indent=2))
    made.append({"ep": ep, "title": title, "arms": arms, "fp": fp, "created": dt.datetime.now(dt.timezone.utc).isoformat()})
    made_p.write_text(json.dumps(made, indent=1))
    print(json.dumps({"video": str(mp4), "duration": meta["duration"], "title": title}))


def ended(hook):
    """The hook as a full sentence, so a caption does not run on: "Round 4 is the hardest. How many did you find?"  """
    return hook if hook.rstrip()[-1:] in ".!?" else hook.rstrip() + "."


def format_meta(fmt, hook, name, qs, rng):
    """title, description, TikTok caption, tags for the quiz_formats.py formats. Both texts ask the question the video ends on."""
    import quiz_formats as QF
    ask = QF.ASK.get(fmt, "Comment your score!")
    if fmt == "emoji":
        cats = sorted({q["cat"] for q in qs})
        return (f"{prefixed('Emoji Quiz', hook)} {rng.choice(EMOJI)}"[:100],
                f"Guess the {' / '.join(cats)} from the emojis. {ask}\n\n#emojiquiz #quiz #shorts",
                f"{ended(hook)} {ask} 👇 #emojiquiz #quiz #fyp",
                ["emoji quiz"] + [f"guess the {c}" for c in cats] + ["emoji challenge", "quiz", "trivia", "brain teaser", "shorts"])
    if fmt == "thisorthat":
        return (f"{prefixed('This or That', hook)} 🤔"[:100],
                f"Pick one before the timer runs out. Every answer is fact-checked. {ask}\n\n#thisorthat #facts #quiz #shorts",
                f"{ended(hook)} {ask} 👇 #thisorthat #quiz #fyp",
                ["this or that", "which is bigger", "facts", "quiz", "trivia", "would you guess", "shorts"])
    if fmt == "listfill":
        thing = qs[0]["thing"]; k = "" if str(len(qs)) in hook else f"{len(qs)} "  # the number once per title
        return (f"Guess the {k}{thing.title()}: {hook} {rng.choice(EMOJI)}"[:100],
                f"Fill all {len(qs)} {thing} before the timer runs out. The hardest one is last. {ask}\n\n#quiz #{thing.replace(' ', '')} #shorts",
                f"{ended(hook)} {ask} 👇 #quiz #{thing.replace(' ', '')} #fyp",
                ["quiz", f"{thing} quiz", "guess the answer", "trivia", "brain teaser", "general knowledge", "shorts"])
    if fmt == "fakeflag":
        return (f"{hook} 🚩"[:100],
                f"One flag in every round is fake. Can you spot it? {ask}\n\n#flags #geography #shorts",
                f"{ended(hook)} {ask} 👇 #flags #geography #fyp",
                ["flags", "fake flag", "flag quiz", "geography", "spot the difference", "brain teaser", "shorts"])
    if fmt == "clues":
        return (f"{prefixed('Guess the Country', hook)} 🌍"[:100],
                f"Three clues per country, the easiest clue last. {ask}\n\n#geography #quiz #shorts",
                f"{ended(hook)} {ask} 👇 #geography #quiz #fyp",
                ["guess the country", "geography quiz", "country quiz", "quiz", "geography", "brain teaser", "shorts"])
    if fmt == "findit":
        import find_it
        return find_it.meta(qs[0].get("kind", "odd"), hook)
    tag = TAGS.get(name, "trivia")
    return (f"{hook} {name} 🧠"[:100],
            f"One hard {name} question, 5 seconds on the clock. Comment your answer!\n\n#quiz #{tag} #shorts\n\n"
            "Question from the Open Trivia Database (opentdb.com) / OpenTriviaQA, licensed CC BY-SA 4.0.",
            f"{ended(hook)} Comment your answer 👇 #quiz #{tag} #fyp", quiz_tags(name))


# Spanish / Brazilian Portuguese trivia (quiz_es, quiz_pt): questions from the verified local bank data/questions_<lang>.json
ES_CATS = {"Geografía": ["geografia", "paises", "capitales"], "Historia": ["historia", "historiauniversal"],
           "Ciencia": ["ciencia", "fisica", "quimica", "biologia"], "Animales": ["animales", "naturaleza"],
           "Cultura general": ["culturageneral", "preguntas"]}
ES_HOOKS = ["¿Puedes acertar {n} de {n}?", "La pregunta {k} es la más difícil", "¿Cuántas puedes acertar?",
            "¿Puedes acertarlas todas?", "¿Aciertas la pregunta {k}?"]
PT_CATS = {"Geografia": ["geografia", "paises", "capitais"], "História": ["historia", "historiadobrasil"],
           "Ciência": ["ciencia", "fisica", "quimica", "biologia"], "Animais": ["animais", "natureza"],
           "Conhecimentos Gerais": ["conhecimentosgerais", "perguntas"]}
PT_HOOKS = ["Você acerta {n} de {n}?", "A pergunta {k} é a mais difícil", "Quantas você consegue acertar?",
            "Você acerta todas?", "Você acerta a pergunta {k}?"]
QUIZ_LANGS = {
    "quiz_es": dict(lang="es", cats=ES_CATS, hooks=ES_HOOKS, voices=["ef_dora", "em_alex", "em_santa"],
                    title="Quiz de {c}: {hook} {e}", extra="cultura general",
                    desc=("Quiz de {c}: {n} preguntas de fácil a difícil. ¡Comenta cuántas acertaste!\n\n"
                          "Síguenos para un quiz nuevo cada día.\n\n#quiz #trivia #{tag} #preguntasyrespuestas #shorts"),
                    cap="{hook} ¡Comenta cuántas acertaste! 👇 #quiz #trivia #{tag}",
                    tags=["quiz de {c}", "quiz", "trivia", "preguntas y respuestas", "cultura general"]),
    "quiz_pt": dict(lang="pt", cats=PT_CATS, hooks=PT_HOOKS, voices=["pf_dora", "pm_alex", "pm_santa"],
                    title="Quiz de {c}: {hook} {e}",
                    desc=("Quiz de {c}: {n} perguntas, da fácil à difícil. Comenta quantas você acertou!\n\n"
                          "Siga para um quiz novo todo dia.\n\n#quiz #trivia #{tag} #perguntaserespostas #shorts"),
                    cap="{hook} Comenta quantas você acertou 👇 #quiz #trivia #{tag}",
                    tags=["quiz de {c}", "quiz", "trivia", "perguntas e respostas", "quiz em português", "conhecimentos gerais"]),
}


def make_quiz_lang(a, seed, rng):
    ch = a.channel; cf = QUIZ_LANGS[ch]; cats = cf["cats"]
    made_p = learn.sp("made", ch)
    made = json.loads(made_p.read_text()) if made_p.exists() else []
    ep = len(made) + 1
    out = ROOT / a.out; out.mkdir(exist_ok=True)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M"); mp4 = out / f"{ch}-{stamp}.mp4"
    arms = learn.choose({"category": list(cats), "hook": cf["hooks"], "count": COUNTS,
                         "voice": cf["voices"]}, rng, ch)
    name, n = arms["category"], int(arms["count"])
    qs = Q.pick_file(cf["lang"], name, n, rng, PLANS[n])
    k = max(i for i, q in enumerate(qs, 1) if q["difficulty"] == max((x["difficulty"] for x in qs), key=["easy", "medium", "hard"].index))
    hook = arms["hook"].format(n=n, k=k)
    dur = render.build(qs, name, hook, arms["voice"], mp4, tts_factory(1.05), seed, lang=cf["lang"], fmt="trivia")
    tag = cats[name][0]
    title = cf["title"].format(c=name.lower(), hook=hook, e=rng.choice(EMOJI))[:100]
    desc = cf["desc"].format(c=name.lower(), n=n, tag=tag)
    cap = cf["cap"].format(hook=hook, tag=tag)
    tags = [t.format(c=name.lower()) for t in cf["tags"]] + cats[name] + ["shorts"]
    arms["format"] = "trivia"
    meta = {"file": mp4.name, "title": title, "description": desc, "category": name, "seed": seed, "arms": arms,
            "duration": round(dur, 1), "tiktok_caption": cap, "tags": tags, "questions": [q["q"] for q in qs]}
    (out / f"{ch}-{stamp}.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    made.append({"ep": ep, "title": title, "arms": arms, "created": dt.datetime.now(dt.timezone.utc).isoformat()})
    made_p.write_text(json.dumps(made, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"video": str(mp4), "duration": meta["duration"], "title": title}, ensure_ascii=False))


def make_sim(a, seed, made, made_p, path, sc):
    """One finished simulated what-if Short (docs/sim-shorts.md) in place of the normal facts Short. Nothing is rendered here. False on any fault: the
    slot then gets its normal Short."""
    ch, mp4 = a.channel, None
    try:
        import facts, shutil, sim_core, sim_shorts
        voice, ready = sc["voice"], sim_core.READY / sc["render"]["file"]
        arms = {"format": "sim", "sim_voice": voice, "topic": sc["topic"]}  # not "voice": these views must not steer the voice choice of normal Shorts
        fp = guard.fingerprint(sc["title"], hook_layout="sim_card", caption_look="sim", voice=voice, theme_format="sim")
        out = ROOT / a.out; out.mkdir(exist_ok=True)
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M"); mp4 = out / f"{ch}-{stamp}.mp4"
        shutil.copyfile(ready, mp4); sim_shorts.sheet(mp4, mp4.with_name(mp4.stem + "-sheet.jpg"))
        title = fit_title(sc["title"], "#whatif #shorts")
        meta = {"file": mp4.name, "title": title, "description": sim_shorts.description(sc), "category": sc["topic"], "seed": seed, "arms": arms, "fp": fp,
                "duration": sc["render"]["seconds"], "tiktok_caption": f"{sc['title']} #whatif #facts #simulation", "tags": ["what if", "simulation", "facts", "3d animation", "shorts"], "script": sc["id"]}
        text = json.dumps(meta, indent=2)
    except Exception as e:
        print("simulated Short failed, making the normal one:", repr(e)[:300])
        if mp4:
            for f in (mp4, mp4.with_name(mp4.stem + "-sheet.jpg")): f.unlink(missing_ok=True)
        return False
    mp4.with_suffix(".json").write_text(text)
    made.append({"ep": len(made) + 1, "title": title, "arms": arms, "fp": fp, "script": sc["id"], "created": dt.datetime.now(dt.timezone.utc).isoformat()})
    made_p.write_text(json.dumps(made, indent=1)); facts.mark_done(path); ready.unlink(missing_ok=True)   # the job commits this only after the upload worked
    print(json.dumps({"video": str(mp4), "duration": meta["duration"], "title": title})); print(f"description:\n{meta['description']}")
    return True


class TooLong(BaseException):
    """A render hit its time limit. Not an Exception: the fail-soft code inside a render must not swallow it."""


RENDER_LIMIT_S = 11 * 60  # per try, normal: 1 to 3 minutes
RENDER_TOTAL_S = 27 * 60  # all tries of a run: with the 11 minutes apt may take, the upload and Save state still fit in the 45 of the job


def make_facts(a, seed, rng, limit=RENDER_LIMIT_S):
    """One Short from the queue. A script whose render fails or hangs is skipped for the next one (up to a.tries scripts) and
    remembered in state/render_failed_<channel>.json. When every try fails, the fault is not in the scripts: the run fails, nothing is noted."""
    import signal, time
    import facts
    begin = time.monotonic(); out, failed, tries = ROOT / a.out, {}, getattr(a, "tries", 3)
    def stop(*_): raise TooLong(f"render took longer than {secs} s")
    while True:
        secs = min(limit, max(60, round(RENDER_TOTAL_S - (time.monotonic() - begin))))
        try: path, sc = facts.next_script(a.channel, skip=tuple(failed))
        except SystemExit:
            if failed: raise err
            raise
        had = set(out.glob("*")); old = signal.signal(signal.SIGALRM, stop); signal.alarm(secs)
        try: make_fact(a, seed, rng, path, sc); break
        except (Exception, TooLong) as e:
            signal.alarm(0); err = e if isinstance(e, Exception) else RuntimeError(str(e))
            import traceback; traceback.print_exc()
            failed[path] = f"{type(e).__name__}: {e}"
            print(f"::warning::{a.channel} script {path.name} could not be rendered: {' '.join(failed[path].split())[:200]}")
            if len(failed) >= tries: raise err
            for f in set(out.glob("*")) - had: f.unlink()  # half a video must not be uploaded with the next one
            facts.CS.SOURCES.clear(); seed = rng.randrange(1 << 30)  # its clips are not in the next video's credit line
        finally: signal.alarm(0); signal.signal(signal.SIGALRM, old)
    if failed: facts.RF.note_failed(ROOT, a.channel, failed)


def make_fact(a, seed, rng, path, sc):
    import facts
    ch = a.channel
    made_p = learn.sp("made", ch)
    made = json.loads(made_p.read_text()) if made_p.exists() else []
    ep = len(made) + 1
    if ch == "facts":  # simulated what-if test (docs/sim-shorts.md): off unless data/sim_shorts.json says so; dated scripts and hit follow-ups go first
        import sim_core
        sim = None if sc.get("post_until") or sc.get("follows") else sim_core.pick(made)
        if sim and make_sim(a, seed, made, made_p, *sim): return
    if not (sc.get("post_until") or sc.get("follows")):  # absurd 3D stories (docs/absurd-shorts.md): off unless data/absurd_shorts.json says so for this channel
        try:
            import absurd_core
            story = absurd_core.pick(made, ch)
            if story: import absurd_shorts
        except Exception as e: story = None; print("absurd stories skipped:", repr(e)[:300])
        if story and absurd_shorts.make(a, seed, made, made_p, *story): return
    voices = {"motivation": ["am_adam", "bm_george", "am_michael"], "facts_es": ["ef_dora", "em_alex", "em_santa"],
              "facts_pt": ["pf_dora", "pm_alex", "pm_santa"],
              "facts_fr": ["ff_siwis"],
              "facts_de": ["de_DE-thorsten-high"],  # Piper (kokoro has no German)
              "facts_psych": ["af_heart", "af_bella", "am_fenrir"],
              "facts_hi": ["hf_alpha", "hf_beta", "hm_omega", "hm_psi"],
              "motivation_es": ["em_alex", "em_santa"],
              "facts_ja": ["jf_alpha", "jf_gongitsune", "jm_kumo"],
              "motivation_pt": ["pm_alex", "pm_santa"]}.get(
        ch, ["am_michael", "bf_emma", "am_adam"])
    arms = learn.choose({"voice": voices, "style": ["0", "1", "2"]}, rng, ch)
    arms["topic"] = sc.get("topic", "general")
    if ch == "facts":  # A/B: hook card vs none vs persistent title (11 of 16 winners had no hook card)
        arms["title_bar"] = learn.choose({"title_bar": facts.TITLE_BARS}, rng, ch)["title_bar"]
    if ch == "facts" and facts.labeled(sc) >= 2:  # A/B: on-screen number/name chips (only scripts that have labels)
        arms["labels"] = learn.choose({"labels": ["off", "on"]}, rng, ch)["labels"]
    if ch == "facts" and facts.ending_ok(sc):  # A/B: loop ending vs spoken A-or-B comment question (long-shape scripts only)
        arms["ending"] = a.ending or learn.choose({"ending": facts.ENDINGS}, rng, ch)["ending"]
    if ch == "facts":  # A/B: caption size (big caps = today; small sentence case = what 7 of 10 winners use)
        arms["cap_size"] = a.cap_size or learn.choose({"cap_size": facts.CAP_SIZES}, rng, ch)["cap_size"]
    if ch == "facts" and "space" in str(sc.get("topic", "")).lower() and facts.has_3d(sc):  # A/B: Blender 3D space shots vs stock only
        arms["visual_3d"] = getattr(a, "visual_3d", None) or learn.choose({"visual_3d": ["off", "on"]}, rng, ch)["visual_3d"]
    if ch == "facts": arms["pinned"] = facts.CS.pin_arm(sc)  # hand-picked clips or search: recorded for the reports, never randomised
    if ch == "facts":  # first-seconds test (learn.OPENING_TESTS): today's start vs "Real or fake?", only on scripts that fit both
        op = getattr(a, "opening", None) or (learn.opening_arm("opening", random.Random(f"opening:{seed}")) if facts.guess_ok(sc) else None)
        if op: arms["opening"] = op
    def fp_of(p):
        cap, hook = facts.looks(p["seed"])
        if arms.get("cap_size") == "small": cap = "small"
        if arms.get("labels") == "on": cap = f"{cap}+labels"
        if arms.get("title_bar", "hook_card") != "hook_card": hook = f"{hook}|{arms['title_bar']}"
        if arms.get("ending") == "comment_q": hook = f"{hook}|cq"
        if arms.get("opening") == "guess": hook = f"{hook}|guess"
        return guard.fingerprint(sc["title"], hook_layout=hook, caption_look=cap, voice=p["voice"], theme_format=p["style"],
                                 first_clip=facts.hook_visual(sc))
    arms, seed, fp = guarded(ch, arms, fp_of, {"voice": voices, "style": ["0", "1", "2"], "seed": None}, seed)
    out = ROOT / a.out; out.mkdir(exist_ok=True)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M"); mp4 = out / f"{ch}-{stamp}.mp4"
    t = topic_tag(sc["topic"])
    if ch == "motivation":  # dark cinematic grade, slower deep voice, no numbered badge
        dur = facts.build(sc, arms["voice"], int(arms["style"]), mp4, tts_factory(0.95), seed, badge=None,
                          grade="eq=brightness=-0.12:saturation=0.75:contrast=1.1")
        title = fit_title(sc["title"], " ".join(f"#{x}" for x in (t, "motivation", "stoicism", "shorts")))
        desc = (f"{sc['title']}\n\nFollow for daily stoic wisdom and discipline.\n\n"
                " ".join(dict.fromkeys(f"#{x}" for x in ("motivation", t, "stoicism", "discipline", "mindset", "selfimprovement", "shorts"))) + f"\n{facts.credit()}")
        cap = f"{sc['title']} #motivation #stoicism #mindset #fyp"
        tags = list(dict.fromkeys(["motivation", "stoicism", sc["topic"], "discipline", "mindset", "self improvement", "shorts"]))
    elif ch == "motivation_pt":  # Brazilian Portuguese stoicism: same dark grade + slow deep voice, Portuguese metadata
        dur = facts.build(sc, arms["voice"], int(arms["style"]), mp4, tts_factory(0.95), seed, badge=None,
                          grade="eq=brightness=-0.12:saturation=0.75:contrast=1.1")
        title = fit_title(sc["title"], f"#estoicismo #shorts")
        cr = facts.credit().replace("Video clips:", "Clipes de vídeo:").replace(" and ", " e ")
        desc = (f"{sc['title']}\n\nSiga para receber sabedoria estoica todos os dias.\n\n"
                f"#estoicismo #{t} #motivacao #disciplina #mentalidade #shorts\n{cr}")
        cap = f"{sc['title']} #estoicismo #motivacao #disciplina #fyp"
        tags = ["estoicismo", "motivação", sc["topic"], "disciplina", "mentalidade", "filosofia", "marco aurélio", "shorts"]
    elif ch == "motivation_es":  # Spanish stoic Shorts: same dark grade + spoken cta as motivation, deep es voices
        dur = facts.build(sc, arms["voice"], int(arms["style"]), mp4, tts_factory(0.95), seed, badge=None,
                          grade="eq=brightness=-0.12:saturation=0.75:contrast=1.1")
        title = fit_title(sc["title"], f"#estoicismo #motivacion #shorts")
        cr = facts.credit().replace("Video clips:", "Clips de video:").replace(" and ", " y ")
        desc = (f"{sc['title']}\n\nSíguenos para sabiduría estoica cada día.\nFuente: {sc.get('source', 'estoicos clásicos')}\n\n"
                f"#estoicismo #{t} #motivacion #disciplina #mentalidad #superacionpersonal #shorts\n{cr}")
        cap = f"{sc['title']} #estoicismo #motivacion #disciplina #mentalidad"
        tags = ["estoicismo", "motivación", sc["topic"], "disciplina", "mentalidad", "Marco Aurelio", "Séneca", "shorts"]
    elif ch == "facts_es":  # Spanish facts Shorts (visual search terms stay English for Pexels/Pixabay)
        dur = facts.build(sc, arms["voice"], int(arms["style"]), mp4, tts_factory(1.05), seed, badge=None, cta=False)
        title = fit_title(sc["title"], f"#datoscuriosos #shorts")
        cr = facts.credit().replace("Video clips:", "Clips de video:").replace(" and ", " y ")
        desc = (f"{sc['title']}\n\nSíguenos para un dato curioso nuevo cada día.\n\n"
                f"#datoscuriosos #sabiasque #curiosidades #{t} #shorts\n{cr}")
        cap = f"{sc['title']} 🤯 #datoscuriosos #sabiasque #curiosidades"
        tags = ["datos curiosos", "sabías que", "curiosidades", sc["topic"], "datos", "shorts"]
    elif ch == "facts_pt":  # Brazilian Portuguese facts Shorts (visual search terms stay English)
        dur = facts.build(sc, arms["voice"], int(arms["style"]), mp4, tts_factory(1.05), seed, badge=None, cta=False)
        title = fit_title(sc["title"], f"#curiosidades #shorts")
        cr = facts.credit().replace("Video clips:", "Clipes de vídeo:").replace(" and ", " e ")
        desc = (f"{sc['title']}\n\nSiga para uma curiosidade nova todo dia.\n\n"
                f"#curiosidades #vocesabia #fatoscuriosos #{t} #shorts\n{cr}")
        cap = f"{sc['title']} 🤯 #curiosidades #vocesabia #fatoscuriosos"
        tags = ["curiosidades", "você sabia", "fatos curiosos", sc["topic"], "fatos", "shorts"]
    elif ch == "facts_fr":  # French facts Shorts (France/Canada/Belgium; visual search terms stay English)
        dur = facts.build(sc, arms["voice"], int(arms["style"]), mp4, tts_factory(1.05), seed, badge=None, cta=False)
        title = fit_title(sc["title"], f"#lesaviezvous #shorts")
        cr = facts.credit().replace("Video clips:", "Vidéos :").replace(" and ", " et ")
        desc = (f"{sc['title']}\n\nAbonne-toi pour une nouvelle anecdote chaque jour.\n\n"
                f"#lesaviezvous #culturegenerale #anecdote #{t} #shorts\n{cr}")
        cap = f"{sc['title']} 🤯 #lesaviezvous #culturegenerale #anecdote"
        tags = ["le saviez-vous", "anecdotes", "culture générale", sc["topic"], "faits", "shorts"]
    elif ch == "facts_de":  # German facts Shorts: Piper voice (kokoro has no German), visual search terms stay English
        import piper_tts
        dur = facts.build(sc, arms["voice"], int(arms["style"]), mp4, piper_tts.factory(1.08), seed, badge=None, cta=False)
        title = fit_title(sc["title"], f"#fakten #shorts")
        cr = facts.credit().replace("Video clips:", "Videoclips:").replace(" and ", " und ") + "\nStimme: Thorsten-Voice (CC0)"
        desc = (f"{sc['title']}\n\nFolge für jeden Tag einen neuen Fakt.\n\n"
                f"#fakten #wusstestdu #wissen #{t} #shorts\n{cr}")
        cap = f"{sc['title']} 🤯 #fakten #wusstestdu #wissen"
        tags = ["fakten", "wusstest du", "wissen", "interessante fakten", sc["topic"], "shorts"]
    elif ch == "facts_psych":  # psychology facts: own voices, violet/cyan caption palette, moodier grade, source in description
        dur = facts.build(sc, arms["voice"], int(arms["style"]), mp4, tts_factory(1.0), seed, badge=None, cta=False,
                          grade="eq=brightness=-0.09:saturation=0.85:contrast=1.08", styles=facts.STYLES_PSYCH)
        title = fit_title(sc["title"], f"#psychology #shorts")
        src = f"\n\nSource: {sc['source']}" if sc.get("source") else ""
        desc = (f"{sc['title']}\n\nFollow for a new psychology fact every day. Every video is based on published research.{src}\n\n"
                f"#psychology #psychologyfacts #{t} #humanbehavior #shorts\n{facts.credit()}")
        cap = f"{sc['title']} 🧠 #psychology #psychologyfacts #didyouknow"
        tags = ["psychology", "psychology facts", sc["topic"], "human behavior", "did you know", "shorts"]
    elif ch == "facts_hi":  # Hindi facts Shorts: Devanagari font for captions + hook (Inter has no Hindi glyphs)
        from PIL import features
        if not features.check("raqm"): print("WARNING: Pillow has no raqm, Hindi text may render wrong")
        render.FONT_OVERRIDE = "NotoSansDevanagari-Black.ttf"
        dur = facts.build(sc, arms["voice"], int(arms["style"]), mp4, tts_factory(1.0), seed, badge=None, cta=False)
        title = fit_title(sc["title"], f"#facts #hindi #shorts")
        cr = facts.credit()
        desc = (f"{sc['title']}\n\nरोज़ एक नया रोचक तथ्य देखने के लिए फ़ॉलो करें।\n\n"
                f"#facts #hindifacts #रोचकतथ्य #amazingfacts #{t} #shorts\n{cr}")
        cap = f"{sc['title']} 🤯 #facts #hindifacts #रोचकतथ्य"
        tags = ["hindi facts", "रोचक तथ्य", "amazing facts", "facts in hindi", sc["topic"], "shorts"]
    elif ch == "facts_ja":  # Japanese facts Shorts: Noto Sans JP captions, misaki phonemes (visual terms stay English)
        dur = facts.build(sc, arms["voice"], int(arms["style"]), mp4, tts_factory(1.0), seed, badge=None, cta=False, lang="ja")
        title = fit_title(sc["title"], f"#雑学 #shorts")
        cr = facts.credit().replace("Video clips:", "映像素材:").replace(" and ", "、")
        desc = (f"{sc['title']}\n\n毎日ひとつ、思わず人に話したくなる雑学をお届けします。\n\n"
                f"#雑学 #豆知識 #トリビア #{t} #shorts\n{cr}")
        cap = f"{sc['title']} 🤯 #雑学 #豆知識 #トリビア"
        tags = ["雑学", "豆知識", "トリビア", sc["topic"], "知らなかった", "shorts"]
    else:
        # Shorts: no spoken CTA, no "FACT n/N" pill (long-form keeps both via longform_facts.py)
        kw = dict(badge=None, cta=False, cap_size=arms.get("cap_size", "big"), title_bar=arms.get("title_bar", "hook_card"),
                  labels=arms.get("labels", "off"), visual_3d=arms.get("visual_3d", "off"), opening=arms.get("opening", "std"))
        try:
            dur = facts.build(sc, arms["voice"], int(arms["style"]), mp4, tts_factory(1.05), seed, ending=arms.get("ending", "loop"), **kw)
        except Exception as e:  # fail soft: a broken comment-question ending or opening falls back to today's loop ending and start
            if arms.get("ending") != "comment_q" and kw["opening"] == "std": raise
            print("ending / opening arm failed, using loop + std:", str(e)[:160]); kw["opening"] = "std"
            if "ending" in arms: arms["ending"] = "loop"
            if "opening" in arms: arms["opening"] = "std"
            dur = facts.build(sc, arms["voice"], int(arms["style"]), mp4, tts_factory(1.05), seed, **kw)
        if arms.get("visual_3d") == "on" and not facts.LAST_3D:  # Blender missing/failed: the viewer saw stock only
            print("visual_3d on but no 3D clip was used: recording the arm as off"); arms["visual_3d"] = "off"
        title = fit_title(sc["title"], f"#{t}facts #shorts")
        desc = facts_description(sc, t, facts.credit())
        cap = f"{sc['title']} 🤯 #facts #{t}facts #didyouknow"
        tags = ["facts", sc["topic"], "did you know", "shorts"]
    meta = {"file": mp4.name, "title": title, "description": desc, "category": sc["topic"], "seed": seed, "arms": arms,
            "fp": fp, "duration": round(dur, 1), "tiktok_caption": cap, "tags": tags, "script": sc["id"]}
    if ch == "facts" and getattr(facts, "LAST_3D", None): meta["scenes_3d"] = sorted({f"{v['scene']}:{v.get('planet', '')}".rstrip(":") for v in facts.LAST_3D.values()})
    (out / f"{ch}-{stamp}.json").write_text(json.dumps(meta, indent=2))
    made.append({"ep": ep, "title": title, "arms": arms, "fp": fp, "script": sc["id"], "created": dt.datetime.now(dt.timezone.utc).isoformat()})
    made_p.write_text(json.dumps(made, indent=1)); facts.mark_done(path)
    print(json.dumps({"video": str(mp4), "duration": meta["duration"], "title": title}))
    if ch == "facts": print(f"description:\n{desc}")  # sources are readable in the run log


if __name__ == "__main__":
    main()
