"""Long-form title arm `lt_title` (2026-12-19): the long-form bandit (learn.py, *_long channels, scored on watch
minutes) learns which title template earns the most. English quiz + facts only; other languages keep their title."""
import learn

QUIZ = {"num": "{n} Trivia Questions - {hook} | General Knowledge Quiz #{ep}",  # the old title = default
        "challenge": "{n} Questions: Can You Get Them All Right? General Knowledge Quiz #{ep}",  # {n} may be "90+"
        "test": "How Smart Are You? {n} Question General Knowledge Test #{ep}"}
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


def pick(templates: dict, rng, channel: str, **kw) -> tuple:
    """(arm key, title <= 100 chars). Fail soft: any error gives the default (first) template."""
    keys = list(templates)
    try:
        key = learn.choose({"lt_title": keys}, rng, channel=channel)["lt_title"]
        return key, templates[key].format(**kw)[:100]
    except Exception as e:
        print("lt_title: fallback to default:", e)
        return keys[0], templates[keys[0]].format(**kw)[:100]
