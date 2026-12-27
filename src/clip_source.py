"""Which picture goes with which line: exact clips by id ("specs"), with today's stock search as the fallback.

SPECS (strings a script writer puts on a line)
  px:<id>       one Pexels video            pb:<id>    one Pixabay video        (both implemented here)
  nasa:<id>     module nasa_media           blender:<name>  module blender_library
  card:<key>    module fact_cards           map:<key>       module map_scenes

WHERE SPECS GO (every field is optional; without them a video is made exactly as before, by search)
  line["clips"]        ["px:123", "pb:456"]  tried in order, one per cut; then the line's visual / visual2 search.
                       A line is cut every 2.4-3.6 s, so a line over ~4 s has 2-3 cuts: pin 2-3 clips or the rest is searched.
  script["hook_clips"] same, for the hook (first frame). Also accepted as lines[0]["hook_clips"], because
                       longform_explained.py / longform_sleep.py pass lines through untouched but not other script fields.
                       Without it (and without hook_visual) the hook uses line 1's clips.
  The spoken cta / question at the end reuses the last line's clips.
  A line that has clips never gets an automatic visual_3d shot.
  line["needs_visual"] "why"   nobody found a fitting picture (tried by hand): the search stays the fallback. Only for people and
                       check_scripts.py, the renderer ignores it.
  pin_arm(script)      "yes" / "no" for the upload record (arm "pinned"): recorded, never randomised.

INTERFACE
  resolve(spec, seconds, tmp, landscape) -> Path of a video file, or None. Never raises.
      seconds = how long the cut is (a shorter file is looped by ffmpeg), tmp = a directory the file must be written to,
      landscape = True 1920x1080, False 1080x1920 (other shapes are centre-cropped by the caller).

TO ADD A PROVIDER write the module named above with
      fetch(name, seconds, tmp, landscape) -> Path or None       (name = the text after the colon)
  and, before returning, tell the log and the credit line what it was:
      clip_source.note("nasa:PIA00342", creator="NASA/JPL", url="https://...", title="Neptune", source="NASA/JPL")
      source = the name for the "Video clips: ..." credit line in the description; leave it out if no credit is needed.
  Anything a script must define itself (card or map data) can be read from clip_source.CONTEXT["script"], the script
  that is being rendered. A missing module, an exception or None all mean: use the next spec, then the search.

LOG  state/clips_<channel>.json, a list with one entry per video:
      {"id", "script", "created", "first": spec of the first clip, "clips": [{spec, how, line, creator, url, query, t, ...}]}
      how = pinned | searched | 3d | gradient | loop (the hook clip again, at the end of a Short). The newest FULL videos keep "clips"; older ones only keep "ids".
  A search skips every id in the channel's last RECENT videos (if no other clip fits the words as well: the one used
  longest ago, marked "repeat" in the log, because a repeated clip is a smaller fault than a wrong picture),
  every id in data/clip_bans.json and every clip whose tags say it is AI-generated.
"""
import datetime as dt
import importlib, importlib.util, json, os, re, subprocess, sys, tempfile, time
from pathlib import Path
import numpy as np

import requests

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state"
BANS = ROOT / "data" / "clip_bans.json"
MODULES = {"nasa": "nasa_media", "blender": "blender_library", "card": "fact_cards", "map": "map_scenes"}
RECENT = 60          # a searched clip is not repeated within this many videos of a channel
FULL, KEEP = 12, 90  # videos logged in full / in all
# Both limits were checked by eye on 184 real candidate stills for 5 space scripts (2026-12-22), over the part a Short shows:
DARK = 14.5          # mean brightness (0-255) below this AND ...
PEAK = 100.0         # ... the brightest 3% below this = dark. The 9 unreadable stills had 0.2-14.3 and 2-89; Saturn on black,
                     # which reads fine, has a mean of only 13-17 but a peak of 139-183
SAME = 7.0           # mean difference (0-255) of two 24x24 grey pictures. Closest pair of DIFFERENT clips: 11.3
LIFT = 80.0          # space clips with a mean below this are brightened; daylight, ice and cloud clips would lose their highlights
MAX_REPICK = 2       # extra searches per cut
REPICK_BUDGET = 2    # extra searches per build(): each costs ~2 s, a Short may take at most 25% longer than before

NOTES = {}     # spec -> {"creator", "url", "title", "source"}
PATHS = {}     # str(path) -> spec
CONTEXT = {"script": None}
REPEATS = set()  # specs a search had to take although the channel used them recently
SOURCES = []   # credit names used by this process (one process = one video), in order


def is_spec(s):
    return isinstance(s, str) and bool(re.match(r"^(px|pb|nasa|blender|card|map):\S", s.strip()))


def specs(v):
    """A "clips" value as a clean list (a single string is fine; anything that is not a spec is dropped)."""
    v = [v] if isinstance(v, str) else v if isinstance(v, (list, tuple)) else []
    return [s.strip() for s in v if is_spec(s)]


def pin_state(script):
    """(all lines, lines with exact clips, lines with neither clips nor a needs_visual reason). The hook counts as a line."""
    if script.get("chapters"): script = {"lines": [l for c in script["chapters"] for l in c.get("lines", [])]}  # long-form: hook = its first line
    ls = script.get("lines") or []
    rows = [(hook_clips(script), "")] + [(specs(l.get("clips")), str(l.get("needs_visual") or "").strip()) for l in ls]
    return len(rows), sum(bool(c) for c, _ in rows), sum(not c and not why for c, why in rows)


def pin_arm(script):
    """"yes" when the hook and at least 85% of the lines use hand-picked clips. A label for the upload record, not a test arm."""
    n, k, _ = pin_state(script)
    if script.get("chapters"): script = {"lines": [l for c in script["chapters"] for l in c.get("lines", [])]}
    return "yes" if hook_clips(script) and k >= 0.85 * n else "no"


def key(spec):
    """("px", 123): the tuple facts.py keeps in its `used` set."""
    p, _, n = spec.partition(":")
    return p, int(n) if p in ("px", "pb") and n.isdigit() else n


def note(spec, creator="", url="", title="", source=None):
    NOTES[spec] = {"creator": creator or "", "url": url or "", "title": title or "", "source": source or ""}


def register(path, spec):
    """Remember which clip a downloaded file is, so callers of facts.pexels_clip can log it."""
    PATHS[str(path)] = spec
    return path


def spec_of(path):
    return PATHS.get(str(path)) if path else None


# ---------- providers ----------

def slug_title(url):
    return re.sub(r"[-_]+", " ", re.sub(r"-?\d+/?$", "", str(url or "").rstrip("/").split("/")[-1])).strip()


def note_px(v):
    u = v.get("user") or {}
    note(f"px:{v['id']}", u.get("name", ""), v.get("url", ""), slug_title(v.get("url")), "Pexels")


def note_pb(h):
    note(f"pb:{h['id']}", h.get("user", ""), h.get("pageURL", ""), h.get("tags", ""), "Pixabay")


def px_files(files, landscape):
    """Pexels files, best first: right orientation near 1920 px, else (a landscape clip pinned on a Short) near 2560 px,
    because only a centre strip of it is used."""
    fs = [f for f in files if f.get("height") and f.get("link")]
    fit = [f for f in fs if (f["height"] >= (f.get("width") or 0)) != landscape]
    want = 1920 if fit else 2560
    return sorted(fit or fs, key=lambda f: abs(max(f["height"], f.get("width") or 0) - want))


WAITED = [0.0]  # seconds this run has waited for a provider that said "too many requests"
WAIT_MAX = 900  # ... and the most it may wait in total


def polite_get(url, sleep=time.sleep, tries=6, **kw):
    """requests.get that waits when a provider answers 429 or 5xx (Pixabay allows about 100 questions a minute: a long video has
    more pins than that in a row). Waits as long as the provider asks, else 5, 10, 20 ... s, at most 65 s a time."""
    for i in range(tries):
        r = requests.get(url, **kw)
        if (r.status_code != 429 and r.status_code < 500) or i == tries - 1 or WAITED[0] >= WAIT_MAX: return r
        ask = next((v for v in (r.headers.get("Retry-After"), r.headers.get("X-RateLimit-Reset")) if str(v or "").isdigit()), None)
        sec = min(65, max(1, int(ask) + 1) if ask else 5 * 2 ** i); WAITED[0] += sec
        print(f"HTTP {r.status_code}, waiting {sec} s"); sleep(sec)
    return r


def _fetch(urls, tmp, stem):
    import facts
    for i, u in enumerate(urls[:2]):
        r = polite_get(u, timeout=60)
        out = Path(tmp) / f"{stem}-{i}.mp4"
        if r.ok and len(r.content) > 20000:
            out.write_bytes(r.content)
            if facts._probe_ok(out): return out
            out.unlink(missing_ok=True)
    return None


def _px(name, seconds, tmp, landscape):
    k = os.environ.get("PEXELS_API_KEY")
    if not k or not name.isdigit(): return None
    r = polite_get(f"https://api.pexels.com/videos/videos/{name}", headers={"Authorization": k}, timeout=20)
    if not r.ok: print(f"pinned clip px:{name}: HTTP {r.status_code}"); return None
    v = r.json()
    if not v.get("video_files"): return None
    note_px(v)
    return _fetch([f["link"] for f in px_files(v["video_files"], landscape)], tmp, f"px{name}")


def _pb(name, seconds, tmp, landscape):
    k = os.environ.get("PIXABAY_API_KEY")
    if not k or not name.isdigit(): return None
    r = polite_get("https://pixabay.com/api/videos/", params={"key": k, "id": name}, timeout=20)
    if not r.ok: print(f"pinned clip pb:{name}: HTTP {r.status_code}"); return None
    hits = [h for h in r.json().get("hits", []) if str(h.get("id")) == name]
    if not hits: return None
    note_pb(hits[0]); vs = hits[0]["videos"]
    return _fetch([vs[s]["url"] for s in ("medium", "small", "large") if (vs.get(s) or {}).get("url")], tmp, f"pb{name}")


PROVIDERS = {"px": _px, "pb": _pb}  # other prefixes load lazily from MODULES


def resolve(spec, seconds, tmp, landscape):
    """Video file for one spec, or None (unknown provider, deleted id, no key, missing module, any error)."""
    try:
        if not is_spec(spec): return None
        p, _, name = spec.strip().partition(":")
        fn = PROVIDERS.get(p)
        if fn is None:
            try: fn = importlib.import_module(MODULES[p]).fetch
            except ModuleNotFoundError as e:
                if e.name != MODULES[p]: raise  # the module exists but one of ITS imports is missing: say so
                return None
        out = fn(name.strip(), seconds, tmp, landscape)
        return register(out, spec.strip()) if out and Path(out).exists() else None
    except Exception as e:
        print("clip spec failed:", spec, re.sub(r"key=[^&\s]+", "key=*", str(e))[:160])  # a request URL can hold the key
        return None


def reserve(script):
    """Keys of every clip pinned anywhere in a script: a search must not take a clip that a later line has pinned."""
    all_ = specs(script.get("hook_clips"))
    for l in script.get("lines", []): all_ += specs(l.get("clips")) + specs(l.get("hook_clips"))
    return {key(s) for s in all_}


def pinned(clips, seconds, tmp, used, landscape, reuse=False):
    """First spec of `clips` not used yet in this video that resolves. reuse=True (first cut of a line): when every
    clip of the line was already shown (by the hook), show one again rather than searching for a random one."""
    clips = specs(clips); left = [c for c in clips if ("pin", c) not in used]
    for c in left + ([c for c in clips if c not in left] if reuse else []):
        out = resolve(c, seconds, tmp, landscape)
        if out: used.update((("pin", c), key(c))); return out
        print("pinned clip not available:", c)
    return None


def length(path):
    """Seconds of a video file, 0.0 when it cannot be read."""
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)], capture_output=True, text=True, timeout=30)
        return float(r.stdout)
    except Exception: return 0.0


class Held:
    """The hand-picked clips one video has shown so far. A cut without a clip of its own shows one of them again, closer in and
    further on, because a search takes a clip that does not fit about 3 times out of 4 (698 searches judged by eye, December 2026)."""
    SEEN = 4.0  # the picks were judged on frames of the first 4 s: later on the subject may be gone (the Moon went behind a cloud)
    ROW = 6.5   # a line without a clip of its own does not keep one going longer than this many seconds, as long as there is another one

    def __init__(self, segs):
        self.pins = [specs(s.get("clips")) for s in segs]; self.files, self.sec, self.cuts, self.last, self.run = {}, {}, {}, None, 0.0

    def show(self, clip, sec):
        """A cut of `sec` s of this clip goes on screen: (start in the clip, zoom). The first time 0 and 1."""
        s = spec_of(clip); at, n = self.sec.get(s, 0.0), self.cuts.get(s, 0)
        self.run = sec + (self.run if s == self.last else 0.0); self.last = s
        self.files[s] = clip; self.sec[s] = at + sec; self.cuts[s] = n + 1
        if not n: return 0.0, 1.0
        if lettered(s): return (at if at + sec <= length(clip) else 0.0), 1.0  # just goes on
        free = max(0.0, min(length(clip), self.SEEN) - sec)
        return ((min(at, free), 1.25), (free / 2, 1.12), (0.0, 1.0))[(n - 1) % 3]

    def nearest(self, si, seconds, tmp, landscape):
        """The clip for a cut of line `si` that has none left: one of the line's own (not the one on screen, if it has two), else that of
        the nearest line (the one before first; not one that has run for long or was on screen 3 times). None when nothing loads."""
        order = [(i != si and c == self.last and self.run + seconds > self.ROW, self.cuts.get(c, 0) >= 3 and i != si, abs(i - si), i > si,
                  c == self.last, self.cuts.get(c, 0), c) for i, cs in enumerate(self.pins) for c in cs]
        for *_, c in sorted(order):
            clip = self.files.get(c) or resolve(c, seconds, tmp, landscape)
            if clip: return clip
        return None


def lettered(spec):
    """Pictures with words in them (the artist's concept plate, cards, maps): closer in would cut the words off."""
    return str(spec or "").partition(":")[0] in ("nasa", "card", "map")


def hook_clips(script):
    ls = script.get("lines") or [{}]
    # long-forms copy only facts.hook_visual(script), a string that carries the pins of the script it came from
    own = specs(script.get("hook_clips")) or specs(ls[0].get("hook_clips")) or specs(getattr(script.get("hook_visual"), "clips", None))
    return own or ([] if str(script.get("hook_visual") or "").strip() else specs(ls[0].get("clips")))


# ---------- what a search may use ----------

AI = re.compile(r"\bai[\s_-]*(generated|generative|created|made|art|artwork|image|video|animation)\b|\bgenerative[\s_-]*ai\b"
                r"|\b(generated|made|created)[\s_-]*(by|with)[\s_-]*(ai|artificial intelligence)\b|\bartificial intelligence generated\b"
                r"|\bmidjourney\b|\bstable diffusion\b", re.I)


KEYED = re.compile(r"\b(green|blue)[\s_-]?screen\b|\bchroma[\s_-]?key", re.I)

# Drawn clips look cheap between real footage. Plain "animation" and "3d" stay allowed: good space clips carry those tags.
DRAWN = re.compile(r"\b(vectors?|cartoons?|clip[\s_-]?arts?|illustrat(ions?|ed)|flat[\s_-]design|icons?|2d[\s_-]animat(ions?|ed)|motion[\s_-]graphics?)\b", re.I)


def unfit(text, ai_flag=None):
    """A search may not use it: tagged as AI-generated, shot on a green/blue key background, or (facts channels) drawn."""
    t = str(text or "")
    return ai_tagged(t, ai_flag) or bool(KEYED.search(t)) or (channel().startswith("facts") and bool(DRAWN.search(t)))


def ai_tagged(text, flag=None):
    return flag is True or bool(AI.search(str(text or "").replace("-", " ")))


def bans():
    """{spec: reason} from data/clip_bans.json (a plain list of specs works too)."""
    try: b = json.loads(BANS.read_text(encoding="utf-8"))
    except Exception: return {}
    if isinstance(b, dict): b = b.get("bans", b)
    return {str(k): str(v) for k, v in b.items()} if isinstance(b, dict) else {str(k): "" for k in b}


def choose(items, spec_fn, rng, top=6, prefer=None):
    """One of the first `top` search results that is allowed: not banned, and not in the channel's last RECENT videos.
    prefer(item) = nice to have (the right orientation); a fresh clip without it beats a repeat with it.
    `items` must all fit the words equally well: if all were used recently, the one used longest ago is shown again
    (better than a clip that fits worse, or an empty background). None if nothing is left."""
    ban = bans(); items = [i for i in items if spec_fn(i) not in ban]
    if not items: return None
    seen = recent()
    fresh = [i for i in items if spec_fn(i) not in seen]
    if fresh: return rng.choice(([i for i in fresh if prefer(i)] if prefer else [])[:top] or fresh[:top])
    old = min(items, key=lambda i: seen[spec_fn(i)]); REPEATS.add(spec_fn(old))
    print("clip repeated, no other fits as well:", spec_fn(old))
    return old


# ---------- picture checks (warnings only) ----------

def look(path, landscape=False):
    """(mean brightness 0-255, 24x24 grey picture, brightness of the brightest 3%) of the part that will be on screen.
    One frame at 1 s; a dark one is checked again at 3 s, because many clips fade in. None if it cannot be read."""
    crop = "crop='min(iw,ih*16/9)':'min(ih,iw*9/16)'" if landscape else "crop='min(iw,ih*9/16)':'min(ih,iw*16/9)'"
    best = None
    for at in ("1", "3", "0"):
        try:
            r = subprocess.run(["ffmpeg", "-v", "error", "-ss", at, "-i", str(path), "-an", "-frames:v", "1", "-vf", f"{crop},scale=96:96:flags=area,format=gray",
                                "-f", "rawvideo", "-"], capture_output=True, timeout=30)
        except Exception: continue
        if len(r.stdout) != 9216: continue
        a = np.frombuffer(r.stdout, np.uint8).reshape(96, 96).astype(np.float32)
        lk = float(a.mean()), a.reshape(24, 4, 24, 4).mean((1, 3)), float(np.percentile(a, 97))
        if best is None or lk[0] > best[0]: best = lk
        if not dark(best[0], best[2]) or at == "3": break
    return best


def dark(mean, peak): return mean < DARK and peak < PEAK


def fault(lk, prev):
    """"dark" / "same" (as the clip before it) / None."""
    if lk is None: return None
    if dark(lk[0], lk[2]): return "dark"
    if prev is not None and float(np.abs(lk[1] - prev[1]).mean()) < SAME: return "same"
    return None


def vet(clip, prev, search, budget, landscape=False):
    """Re-pick a searched clip that is near-black or looks like the previous one. budget = [searches left in this build].
    Keeps the best try, so a cut is never lost. Returns (clip, look, warning or None)."""
    lk = look(clip, landscape); bad = fault(lk, prev); best = (clip, lk, bad)
    for _ in range(MAX_REPICK):
        if not bad or budget[0] <= 0: break
        budget[0] -= 1; c2 = search()
        if not c2: break
        l2 = look(c2, landscape); bad = fault(l2, prev)
        print(f"clip re-picked ({best[2]}): {spec_of(best[0])} -> {spec_of(c2)}{' still ' + bad if bad else ''}")
        rank = lambda x: (x[2] is None, x[1][0] if x[1] else 0)
        best = max(best, (c2, l2, bad), key=rank)
    return best


def space_grade(grade, topic, lk=None):
    """Space footage is dark already: lift it instead of darkening it further (black stays black, gamma raises the mids).
    lk = look() of the clip: one that is bright anyway keeps the normal grade. Filters after the eq are left alone."""
    if "space" not in str(topic or "").lower() or not str(grade).startswith("eq=") or (lk and lk[0] >= LIFT): return grade
    eq, comma, rest = grade.partition(",")
    kv = dict(p.split("=") for p in eq[3:].split(":"))
    kv["brightness"] = f"{max(0.0, float(kv.get('brightness', 0))):.3f}"; kv.setdefault("gamma", "1.2")
    return "eq=" + ":".join(f"{k}={v}" for k, v in kv.items()) + comma + rest


# ---------- log ----------

def channel():
    """Channel of this run: CLIP_CHANNEL, else --channel, else facts (every other long-form script renders for facts)."""
    a = sys.argv
    return os.environ.get("CLIP_CHANNEL") or (a[a.index("--channel") + 1] if "--channel" in a[:-1] else None) or "facts"


def log_path(ch=None):
    return STATE / f"clips_{ch or channel()}.json"


def load(ch=None):
    try: return [x for x in json.loads(log_path(ch).read_text(encoding="utf-8")) if isinstance(x, dict) and x.get("id")]
    except Exception: return []


def ids(entry):
    return [c["spec"] for c in entry.get("clips", []) if c.get("spec")] or list(entry.get("ids", []))


_run = {}  # this process's video: {"id": ...}


def recent(ch=None):
    """{spec: position} of the clips in the channel's last RECENT videos; a higher position = used later."""
    out = {}
    for i, e in enumerate(load(ch)[-RECENT:]):
        for s in ids(e): out[s] = i
    return out


def out_dir():
    a = sys.argv
    if "--out" in a[:-1]: return ROOT / a[a.index("--out") + 1]
    return ROOT / "out" if Path(a[0]).stem.startswith("longform") else None  # a long-form renders its parts in a temp directory


def video_id(out_path):
    """A Short's file name; for a long-form (parts rendered into a temp directory) the program name + start time."""
    p = Path(out_path); d = out_dir()
    if d is None or p.resolve().parent == d.resolve(): return p.stem
    if "id" not in _run:
        _run["id"] = f"{Path(sys.argv[0]).stem}-{dt.datetime.now(dt.timezone.utc):%Y%m%d-%H%M%S}"
    return _run["id"]


def save(out_path, script, rows):
    """Add the clips of one build() to the channel's log. Never raises."""
    try:
        p = log_path(); vid, part = video_id(out_path), Path(out_path).stem
        hist = load(); e = next((x for x in hist if x["id"] == vid), None)
        if e is None:
            e = {"id": vid, "script": script.get("id"), "created": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "clips": []}
            hist.append(e)
        e["clips"] = [c for c in e.get("clips", []) if c.get("part") != part]  # a second try of the same part replaces it
        e["clips"] += [{"part": part, **r} for r in rows]
        e["first"] = next((c["spec"] for c in e["clips"] if c.get("spec")), None)
        for old in hist[:-FULL]:
            if "clips" in old: old["ids"] = list(dict.fromkeys(ids(old))); del old["clips"]
        p.parent.mkdir(exist_ok=True)
        p.write_text(json.dumps(hist[-KEEP:], indent=1, ensure_ascii=False), encoding="utf-8")
    except Exception as ex:
        print("clip log skipped:", str(ex)[:160])


def row(clip, how, line, t, query=None, warn=None):
    """One log line for a cut."""
    s = spec_of(clip); n = NOTES.get(s, {}); src = n.get("source")
    if src and src not in SOURCES: SOURCES.append(src)
    r = {"spec": s, "how": how, "line": " ".join(str(line).split())[:220], "t": round(t, 2), "creator": n.get("creator", ""), "url": n.get("url", "")}
    if n.get("title"): r["shows"] = n["title"][:90]
    if how == "searched": r["query"] = query
    if how == "searched" and s in REPEATS: r["repeat"] = True
    if warn: r["warn"] = warn
    return r


def finish(out_path, script, rows, sheet=True):
    """After a render: print the picks, save the log, draw the contact sheet next to the video. Never raises."""
    for r in rows:
        print(f"clip {r['t']:7.2f}s {r['how']:8} {r['spec'] or '-':16} {r['line'][:60]}" + (f"  WARNING {r['warn']}" if r.get("warn") else ""))
    save(out_path, script, rows)
    if not sheet or not rows: return None
    try:
        p = Path(out_path); d = out_dir()
        same = d is None or p.resolve().parent == d.resolve()
        dest = p.with_name(p.stem + "-sheet.jpg") if same else d / f"clips-{p.stem}-sheet.jpg"
        if not dest.parent.is_dir(): return None
        spec = importlib.util.spec_from_file_location("contact_sheet", ROOT / "tools" / "contact_sheet.py")
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        m.clip_sheet(p, dest, rows, title=str(script.get("title") or script.get("hook_text") or p.stem))
        return dest
    except Exception as ex:
        print("contact sheet skipped:", str(ex)[:160]); return None
