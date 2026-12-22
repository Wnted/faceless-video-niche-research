"""Inauthentic-content guard: keep each channel's last 30 uploads from looking mass-produced.
Stdlib only. A fingerprint is a dict of 6 fields; a new one that matches any of the last 30 on >= 4 fields,
or whose title pattern already appears > 5 times, gets its free choices re-rolled (never blocks an upload)."""
import json, random, re

FIELDS = ("title_pattern", "hook_layout", "caption_look", "voice", "theme_format", "first_clip")
WINDOW, MIN_MATCH, MAX_SAME_TITLE, TRIES = 30, 4, 5, 10


def title_pattern(title):
    """Title with hashtags, nouns and numbers masked: first 3 words (digits -> #) + length bucket of 20 chars."""
    t = re.sub(r"#\w+|[{}]|[^\w\s']", " ", str(title or "").lower())
    t = re.sub(r"\d+", "#", t)
    words = t.split()
    return " ".join(words[:3]) + f"|L{len(str(title or '')) // 20}" if words else None


def fingerprint(title, hook_layout=None, caption_look=None, voice=None, theme_format=None, first_clip=None):
    return {"title_pattern": title_pattern(title), "hook_layout": _s(hook_layout), "caption_look": _s(caption_look),
            "voice": _s(voice), "theme_format": _s(theme_format), "first_clip": clip_id(first_clip)}


def clip_id(x):
    """The real clip id of a first clip ("px:123"): x itself, or the clip pinned for a search text (facts.hook_visual).
    A bare search text is not an id: two different words can show the same clip, so it counts as unknown."""
    x = getattr(x, "spec", None) or x
    return str(x).strip().lower() if x and re.match(r"^[a-z0-9]+:\S+$", str(x).strip(), re.I) else None


def _s(x): return None if x is None else str(x)


def matches(a, b):
    """Number of fields equal and known on both sides."""
    return sum(1 for f in FIELDS if a.get(f) is not None and a.get(f) == b.get(f))


def score(fp, hist):
    """(max field matches vs any of the last 30, how often the title pattern already appears)."""
    h = [x for x in hist[-WINDOW:] if x]
    same = sum(1 for x in h if fp.get("title_pattern") and x.get("title_pattern") == fp["title_pattern"])
    return (max((matches(fp, x) for x in h), default=0), same)


def too_similar(fp, hist):
    m, same = score(fp, hist)
    return m >= MIN_MATCH or same > MAX_SAME_TITLE


def reroll(make_fp, choices, current, hist, seed):
    """make_fp(pick) -> fingerprint, where pick maps each free-choice name to a value ("seed" may be one).
    choices: {name: [options]} or {name: None} for a derived seed. Returns (pick, fp, log).
    Up to 10 re-rolls with seeds derived from `seed`; if none is clean, the least similar candidate wins."""
    fp = make_fp(current)
    if not too_similar(fp, hist): return current, fp, []
    best = (score(fp, hist), current, fp)
    for i in range(1, TRIES + 1):
        r = random.Random(f"guard{seed}:{i}")
        pick = {k: (r.randrange(1 << 30) if opts is None else r.choice(opts)) for k, opts in choices.items()}
        f = make_fp(pick); s = score(f, hist)
        if s[0] < MIN_MATCH and s[1] <= MAX_SAME_TITLE:
            return pick, f, [f"guard: re-rolled {i}x, {_diff(current, pick)}"]
        if (s[0] + (s[1] > MAX_SAME_TITLE), s[1]) < (best[0][0] + (best[0][1] > MAX_SAME_TITLE), best[0][1]):
            best = (s, pick, f)
    return best[1], best[2], [f"guard: no clean combo in {TRIES} tries, used least similar ({best[0][0]}/6), {_diff(current, best[1])}"]


def _diff(a, b): return ", ".join(f"{k} {a.get(k)}->{b[k]}" for k in b if a.get(k) != b[k]) or "no change"


def load_history(made_path, videos_path):
    """Fingerprints of the channel's last uploads: state/made*.json first, state/videos*.json as fallback.
    first_clip = the clip that was really on screen, from state/clips_<channel>.json (older records only hold search words)."""
    try: shown = {str(e["script"]): e.get("first") for e in json.loads(made_path.with_name(made_path.name.replace("made", "clips", 1)).read_text()) if e.get("script")}
    except Exception: shown = {}
    for p in (made_path, videos_path):
        try: items = json.loads(p.read_text())
        except Exception: continue
        h = [{**x["fp"], "first_clip": clip_id(shown.get(str(x.get("script"))) or x["fp"].get("first_clip"))}
             for x in items if isinstance(x, dict) and x.get("fp")]
        if h: return h[-WINDOW:]
    return []
