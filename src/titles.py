"""Long-form title arm `lt_title` (2026-12-19): the long-form bandit (learn.py, *_long channels, scored on watch
minutes) learns which title template earns the most. English quiz + facts only; other languages keep their title."""
import learn

# One theme per episode, no episode number, nothing about what other people score. {p} = points (the last
# round counts double), {g} = 80% of them; in QUIZ_MIX, without points, {g} = 80% of {n}.
QUIZ = {"easyhard": "{theme} Quiz: {n} Questions and Answers{span}",  # default. {span} = EASY_HARD: true, the rounds follow quiz_theme.CURVE
        "canyou": "{theme} Quiz: Can You Score {g} of {p} Points?",
        "howmuch": "How Much Do You Know About {about}? {n} Question Quiz"}
# The old mixed episode (the bank has no unused theme left, or the long arm). It keeps the questions' source difficulty, so it
# never says "easy to hard".
QUIZ_MIX = {"mix": "Mixed Trivia Quiz: {n} Questions With Answers",
            "mixcan": "Mixed Trivia Quiz: Can You Get {g} of {n} Right?"}
# Facts (2026-12-20, docs/winners.md): curiosity question about one concrete thing / topic titles, no "sound fake" or
# "you didn't know" hooks, no fact count (the old {n} was just script lines). {k} = chapters = questions answered.
# "lead" needs {q} (a chapter title that is a question): longform_facts drops it when no chapter has one.
FACTS = {"lead": "{q} + {more} More Curious Questions Answered | #{ep}",
         "topic": "{k} {hook} | #{ep}",
         "minutes": "{mins} Minutes of {hook} | #{ep}"}
AVOID = ("sound fake", "sounds fake", "didn't know", "didnt know", "did not know", "never knew")  # docs/winners.md


def clean_count(n: int) -> str:
    """Count for a title, never more than the real one: 96 -> "90+", 100 -> "100", 7 -> "7"."""
    return str(n) if n < 20 or n % 10 == 0 else f"{n // 10 * 10}+"


def avoid_free(text: str) -> bool:
    return not any(a in str(text).lower() for a in AVOID)


EASY_HARD = ", Easy to Hard"  # themes with their own curve (an all-hard episode) pass another span


def pick(templates: dict, rng, channel: str, **kw) -> tuple:
    """(arm key, title <= 100 chars). Fail soft: any error gives the default (first) template."""
    keys = list(templates); kw.setdefault("span", EASY_HARD)
    if "about" in kw: kw["about"] = kw["about"].replace(" And ", " and ").replace(" Tv", " TV")  # callers use str.title()
    try:
        key = learn.choose({"lt_title": keys}, rng, channel=channel)["lt_title"]
        return key, templates[key].format(**kw)[:100]
    except Exception as e:
        print("lt_title: fallback to default:", e)
        return keys[0], templates[keys[0]].format(**kw)[:100]
