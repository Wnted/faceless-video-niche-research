"""Long-form title arm `lt_title` (2026-12-19): the long-form bandit (learn.py, *_long channels, scored on watch
minutes) learns which title template earns the most. English quiz + facts only; other languages keep their title."""
import learn

QUIZ = {"num": "{n} Trivia Questions - {hook} | General Knowledge Quiz #{ep}",  # the old title = default
        "challenge": "Can You Get All {n} Right? General Knowledge Quiz #{ep}",
        "test": "How Smart Are You? {n} Question General Knowledge Test #{ep}"}
FACTS = {"std": "{n} {hook} | Compilation #{ep}",  # the old title = default
         "curio": "{n} Facts You Never Knew Until Now | {hook} #{ep}",
         "minutes": "{mins} Minutes of {hook} | #{ep}"}


def pick(templates: dict, rng, channel: str, **kw) -> tuple:
    """(arm key, title <= 100 chars). Fail soft: any error gives the default (first) template."""
    keys = list(templates)
    try:
        key = learn.choose({"lt_title": keys}, rng, channel=channel)["lt_title"]
        return key, templates[key].format(**kw)[:100]
    except Exception as e:
        print("lt_title: fallback to default:", e)
        return keys[0], templates[keys[0]].format(**kw)[:100]
