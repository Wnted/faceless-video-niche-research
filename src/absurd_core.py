"""Absurd 3D stories: the script rules, the switch, and the rule to continue or stop. Standard library only. Format "absurd", OFF in data/absurd_shorts.json.

A script (scripts/absurd/queue/abs-NNN.json) is pure nonsense told seriously, so it has no facts and no sources. Each line has
  text   what the voice says ("" = a silent shot, then "hold" is its length)      say   other spelling for the voice only
  shots  [[name of a function in src/absurd_scenes.py, start as a share of the line]]     hold  seconds the picture stays after the words
  cap    height of the caption in pixels of 1920, for a shot that needs the usual place itself
  A script with "bpm" is the fast kind, cut to the music: its extra fields are in src/absurd_beat.py.
  sfx    [[time as a share of the spoken line, effect of src/absurd_sfx.py or src/sfx.py, volume]]"""
import datetime, hashlib, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUEUE, READY, SWITCH = ROOT / "scripts/absurd/queue", ROOT / "scripts/absurd/ready", ROOT / "data/absurd_shorts.json"
FIRST = 3   # size of the test
LABEL = "Absurd fiction. Nothing in this video is true."


def scenes():
    """Names of all shots that exist, read from the source because the file only runs inside Blender."""
    return [n for f in ("absurd_scenes.py", "absurd_energy.py") for n in re.findall(r'^@shot\("(\w+)"', (ROOT / "src" / f).read_text(encoding="utf-8"), re.M)]


def check(s):
    """List of errors in a script."""
    e = [f"missing {k}" for k in ("id", "title", "voice", "lines", "tags") if not s.get(k)]
    if e: return e
    text = " ".join(l["text"] for l in s["lines"]); w = len(text.split()); shots = [x[0] for l in s["lines"] for x in l.get("shots") or []]; known = set(scenes())
    fast = bool(s.get("bpm"))   # the fast kind, src/absurd_beat.py
    if not (70 if fast else 90) <= w <= 150: e.append(f"{w} words (want {70 if fast else 90} to 150)")
    if fast:
        sec = lambda b: b * 60 / s["bpm"]; cuts = [(x[0], sec(l["beats"]) * (y - x[1])) for l in s["lines"] for x, y in zip(l["shots"], [z[1] for z in l["shots"][1:]] + [1])]
        e += [f"shot {n} is {d:.1f} s, want 2 at most" for n, d in cuts if d > 2.05] + ([] if 28 <= sec(sum(l["beats"] for l in s["lines"])) <= 40 else ["want 28 to 40 s"]) + ([] if s.get("music") and s["music"][0][0] == 0 and s["music"][0][1] else ["the music must start at once"])
    if len(set(shots)) < 15: e.append(f"{len(set(shots))} different shots (want 15 or more)")
    if len(set(shots)) != len(shots): e.append("a shot is used twice")
    e += [f"unknown shot {x}" for x in shots if x not in known]
    if len(s["lines"][0]["text"].split()) > 9: e.append("the first line has more than 9 words: the impossible thing must land within 3 seconds")
    if re.search("[\u2013\u2014]", json.dumps(s, ensure_ascii=False)): e.append("no em or en dashes")
    for i, l in enumerate(s["lines"]):
        if not l.get("shots") or l["shots"][0][1] != 0: e.append(f"line {i} has no shot at its start")
        if not l["text"] and not (l.get("hold") or l.get("beats")): e.append(f"line {i} is silent and has no length")
        if [x[1] for x in l.get("shots") or []] != sorted({x[1] for x in l.get("shots") or []}): e.append(f"line {i}: shots out of order")
    return e


def render_key(s):
    """Changes with everything a viewer sees or hears of the script and with the code of the pictures."""
    return digest([s.get(k) for k in ("voice", "title", "seed", "lines")] + [s[k] for k in ("bpm", "music") if s.get(k)], code=True)


def digest(x, code=False):
    return hashlib.sha1((json.dumps(x, sort_keys=True) + ("".join((ROOT / "src" / f).read_text(encoding="utf-8") for f in ("absurd_scenes.py", "absurd_energy.py", "absurd_kit.py")) if code else "")).encode()).hexdigest()[:16]


def ready_error(s, folder=None):
    """Why the finished video of a script may not be posted, or None. render = {"file", "sha256", "text", "seconds", "looked", "heard"}; the
    finished file counts, so later changes of the shared kit do not make a video that was looked at unusable; a changed script does."""
    r = s.get("render") or {}; f = Path(folder or READY) / str(r.get("file") or "none")
    if not r.get("file") or not f.is_file(): return "no finished video"
    if r.get("text") != text_key(s): return "the script changed after the render"
    if hashlib.sha256(f.read_bytes()).hexdigest() != r.get("sha256"): return "the video file is not the one that was looked at"
    for k, m in (("looked", "nobody looked at the video"), ("heard", "nobody listened to the video"), ("approved", "the lead has not approved it")):
        if not str(r.get(k) or "").strip(): return m
    return None


def text_key(s): return hashlib.sha1(json.dumps([s.get(k) for k in ("voice", "title", "lines")], sort_keys=True).encode()).hexdigest()[:16]


# ---------------------------------------------------------------- the test (OFF until the lead sets "on": true)
def switch():
    try: d = json.loads(SWITCH.read_text(encoding="utf-8"))
    except Exception: return {"on": False}
    return d if isinstance(d, dict) else {"on": False}


def pick(made, channel="facts", cfg=None, queue=None, folder=None, videos=None):
    """_pick, or None on any fault in it: a broken file of this test must never cost the slot its normal Short."""
    try: return _pick(made, channel, cfg, queue, folder, videos)
    except Exception as x: print("no absurd Short, picking one failed:", repr(x)[:300]); return None


def _pick(made, channel, cfg, queue, folder, videos):
    """(path, script) when the next Short of this channel should be an absurd story, else None. made = state/made_<channel>.json records."""
    cfg = cfg or switch()
    if cfg.get("on") is not True or (cfg.get("channel") or None) != channel: return None
    fmts = [str((m.get("arms") or {}).get("format") or "") for m in made if isinstance(m, dict)]
    if fmts.count("absurd") >= int(cfg.get("max", 3)): return None
    if fmts.count("absurd") >= FIRST:  # after the first three the written rule decides here too
        word, why = verdict(past_views(channel) if videos is None else videos); n = fmts.count("absurd")
        if not (word == "CONTINUE" or word == "MORE" and n < 2 * FIRST or word == "WAIT" and n > FIRST and n < 2 * FIRST): print(f"no absurd Short, the rule says {word}: {why}"); return None
    since = next((i for i, f in enumerate(reversed(fmts)) if f == "absurd"), None)
    if since is not None and since < int(cfg.get("gap", 6)): return None
    for p in sorted(Path(queue or QUEUE).glob("*.json")):
        try: s = json.loads(p.read_text(encoding="utf-8")); bad = check(s) or [x for x in [ready_error(s, folder)] if x]
        except Exception as x: s, bad = None, [repr(x)]
        if not bad: return p, s
        print(f"absurd script {p.name} skipped: {bad[0]}")
    return None


def past_views(channel): return json.loads((ROOT / f"state/videos_{channel}.json").read_text(encoding="utf-8"))


def verdict(videos):
    """(word, reason) of the written rule in docs/absurd-shorts.md: median views after 24 h of the absurd Shorts against all other Shorts of the
    channel published from the first absurd one on. videos = state/videos_<channel>.json."""
    from statistics import median
    rows = sorted((v for v in videos if isinstance(v, dict) and v.get("published")), key=lambda v: v["published"]); mine = lambda v: (v.get("arms") or {}).get("format") == "absurd"
    first = next((v["published"] for v in rows if mine(v)), None)
    if not first: return "WAIT", "no absurd Short is out"
    a, b = ([v["views_24h"] for v in rows if v["published"] >= first and mine(v) == m and v.get("views_24h") is not None] for m in (True, False))
    if len(a) < 3 or len(b) < 6: return "WAIT", f"{len(a)} of 3 absurd and {len(b)} of 6 other Shorts have their 24 h views"
    ma, mb = median(a), median(b); line = f"{len(a)} absurd: median {ma:.0f} views in 24 h, {len(b)} others: {mb:.0f}"
    if len(a) < 6 and mb / 2 <= ma < 1.25 * mb and max(a) >= 1.25 * mb: return "MORE", line + ", one was clearly above: three more, then decide"
    return ("CONTINUE" if ma >= 1.25 * mb else "STOP"), line


if __name__ == "__main__":  # python src/absurd_core.py checks every script; --verdict: the rule; --heard | --looked | --approved abs-001 "name"
    import sys
    if "--verdict" in sys.argv:
        if not switch().get("channel"): sys.exit("no channel is set in data/absurd_shorts.json")
        print(*verdict(past_views(switch()["channel"])), sep=": "); sys.exit()
    if sys.argv[1:2] in (["--heard"], ["--looked"], ["--approved"]):
        p = QUEUE / f"{sys.argv[2]}.json"; s = json.loads(p.read_text(encoding="utf-8")); who = sys.argv[3].strip()
        if not who or not s.get("render"): sys.exit("a name and a finished video are needed")
        s["render"][sys.argv[1][2:]] = f"{who}, {datetime.date.today().isoformat()}"; p.write_text(json.dumps(s, indent=1, ensure_ascii=False) + "\n", encoding="utf-8"); print(p.name, "saved"); sys.exit()
    bad = 0
    for p in sorted(QUEUE.glob("*.json")):
        s = json.loads(p.read_text(encoding="utf-8")); er = check(s); bad += bool(er); print(f"{p.name} {'ERROR ' + '; '.join(er) if er else 'ok'}  {s['title']}  (video: {ready_error(s) or 'ready'})")
    sys.exit(bool(bad))
