"""Narrated facts video: voice + stock clips (Pexels/Pixabay) + bold word captions. Composited by ffmpeg.

Script JSON (written weekly by Claude into scripts/facts/queue/; rules in src/check_scripts.py):
 {"id": "...", "topic": "animals", "title": "...", "hook": "spoken first line",
  "hook_text": "ON-SCREEN HOOK", "hook_visual": "optional clip search for the first frame (the hook's claim)", "lines": [{"text": "...", "visual": "clip search", "visual2": "optional 2nd search"}],
  "cta": "optional, only spoken when build(cta=True)"}
Exact pictures (optional, src/clip_source.py): a line may carry "clips": ["px:123", "pb:456"], the script "hook_clips"; the
visual / visual2 searches are the fallback. Every pick is logged in state/clips_<channel>.json and drawn on a contact sheet.
Lines longer than ~4 s get 2-3 different clips (a cut every 2-3 s; a Short's hook stays on one); every clip has a slow zoom in or out.
"""
import datetime as dt
import math
import json, os, random, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path
import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFilter

import render as R
import clip_source as CS
import render_failures as RF
import visual_gate

ROOT = Path(__file__).resolve().parent.parent
QUEUE = ROOT / "scripts/facts/queue"  # default channel queue (kept for check_scripts.py)
STYLES = [((255, 230, 0), (0, 0, 0)), ((0, 255, 170), (0, 0, 0)), ((255, 90, 90), (0, 0, 0))]  # highlight, stroke
STYLES_PSYCH = [((190, 130, 255), (20, 0, 40)), ((0, 220, 255), (0, 15, 35)), ((255, 90, 200), (35, 0, 30))]  # facts_psych: violet / cyan / magenta


class Visual(str):
    """A search text that also knows the exact clips pinned for it: `spec` is the first (guard.py compares that id, not the
    words), `clips` all of them (a long-form that copies only this text still opens on the pinned clip)."""
    spec, clips = None, ()


def hook_visual(script):
    """Sound-off first frame: the hook clip shows the hook's claim (hook_visual), else the first line's visual."""
    v = Visual((script.get("hook_visual") or "").strip() or script["lines"][0]["visual"])
    v.clips = CS.hook_clips(script); v.spec = next(iter(v.clips), None)
    return v


def next_script(channel="facts", now=None, skip=()):
    """(path, script) for the next Short: 1) a timely script whose window is open, 2) a follow-up of a recent hit
    (no follow-up, of a recent or an old hit, within FOLLOW_GAP uploads of the last one), 3) facts only: the topic bucket furthest below its TOPIC_MIX weight, 4) file order
    (or the script's "order" number, see queue_order). Expired or not-yet-due
    scripts are never returned, nor (facts) a script without a second fact check or with drawings nobody scored (visual_gate.py), nor one of `skip` (failed in this run).
    A script whose render failed in an earlier run rests (render_failures.py), unless nothing else is left."""
    now = now or dt.datetime.now(dt.timezone.utc)
    files = [f for f in sorted((ROOT / "scripts" / channel / "queue").glob("*.json")) if f not in skip]
    scripts = [(f, json.loads(f.read_text(encoding="utf-8"))) for f in files]
    scripts.sort(key=queue_order)
    gates = {f: date_gate(sc, now) for f, sc in scripts}
    scripts = [fs for fs in scripts if gates[fs[0]] in ("due", "open")]
    unchecked = [f.name for f, sc in scripts if channel == "facts" and not second_checked(sc)]
    if unchecked:
        print(f"skipped, no second fact check: {', '.join(unchecked)}", file=sys.stderr)
        scripts = [fs for fs in scripts if fs[0].name not in unchecked]
    held = {f.name: why for f, sc in scripts if channel == "facts" and (why := visual_gate.hold(sc))}
    if held:
        print("skipped, " + "; ".join(f"{n}: {w}" for n, w in held.items()), file=sys.stderr)
        scripts = [fs for fs in scripts if fs[0].name not in held]
    if not scripts:
        raise SystemExit(f"{channel} queue empty - weekly Claude writer must refill scripts/{channel}/queue"
                         + (f" ({len(files) - len(unchecked) - len(held)} scripts are outside their post_from/post_until window, {len(unchecked)} wait for a second fact check, {len(held)} for a look at their drawings)" if files else ""))
    ends = {f.name: _utc(sc.get("post_until")) for f, sc in scripts}
    rest = {k for k, v in RF.failed_renders(ROOT, channel).items() if RF.resting(v, now, ends.get(k))}
    if rest: print(f"skipped, the render failed before: {', '.join(sorted(rest))}", file=sys.stderr)
    scripts = [fs for fs in scripts if fs[0].name not in rest] or scripts
    bare = {f.name for f, sc in scripts if channel == "facts" and visual_gate.unpicked(sc)}  # only when nothing else is left: searched clips often show the wrong thing
    if bare and len(bare) < len(scripts):
        print(f"waiting, stock clips not picked by eye: {len(bare)} scripts", file=sys.stderr); scripts = [fs for fs in scripts if fs[0].name not in bare]
    due = [fs for fs in scripts if gates[fs[0]] == "due"]
    if due:  # the window that closes first wins
        return min(due, key=lambda fs: (_utc(fs[1].get("post_until")) or dt.datetime.max.replace(tzinfo=dt.timezone.utc), fs[0].name))
    try:
        import hits
        recent = hits.recent_hit_keys(channel)
    except Exception:
        recent = set()
    # hit streak: follow-ups of a recent hit post first. Without a follow-up in the queue the topic weights still apply
    # (before 2026-12-22 any recent hit switched the topic mix off, so space Shorts ran back to back in file order).
    follow = [fs for fs in scripts if str(fs[1].get("follows", "")).strip().lower() in recent]
    if _followed_lately(channel):  # the gap also holds once the hit is no longer recent
        scripts = [fs for fs in scripts if not str(fs[1].get("follows", "")).strip()] or scripts
    elif follow:
        return follow[0]
    return _weighted_topic(channel, scripts) if channel in TOPIC_MIX else scripts[0]


FOLLOW_GAP = 3  # uploads between two hit follow-ups, so six lists about the same kind of thing do not run back to back


def _followed_lately(channel, n=FOLLOW_GAP):
    """True when one of the last n uploads was itself a follow-up of a hit (its script in done/ has "follows")."""
    try:
        v = json.loads((ROOT / "state" / f"videos_{channel}.json").read_text(encoding="utf-8"))
        v = sorted((r for r in v if isinstance(r, dict)), key=lambda r: str(r.get("published") or ""))[-n:]
        done = [ROOT / "scripts" / channel / "done" / f"{r['script']}.json" for r in v if r.get("script")]
        return any(str(json.loads(p.read_text(encoding="utf-8")).get("follows", "")).strip() for p in done if p.exists())
    except Exception:
        return False


def queue_order(fs):
    """File order, unless the script has an optional "order" number: it then sits where a file with that id would.
    "order": 157.5 = right after 157.json. Dated scripts and hit follow-ups still go first."""
    o = fs[1].get("order", fs[0].stem)
    try: n = float(o)
    except (TypeError, ValueError): n = float("inf")
    return n, fs[0].name


def second_checked(sc):
    """True when a second session opened the sources (fact_check pass 2 or higher; rules in src/check_scripts.py)."""
    p = (sc.get("fact_check") or {}).get("pass")
    return isinstance(p, int) and p >= 2


def _utc(v):
    """'2026-12-24', '2026-12-24T18:00' or a full ISO time -> aware UTC datetime (no zone = UTC); None when empty."""
    if not v: return None
    d = dt.datetime.fromisoformat(str(v).strip().replace("Z", "+00:00"))
    return d.replace(tzinfo=dt.timezone.utc) if d.tzinfo is None else d.astimezone(dt.timezone.utc)


def date_gate(sc, now):
    """Optional post_from / post_until (UTC): open = no gate, due = inside the window (from <= now < until),
    early = before it, expired = after it, bad = unreadable date (never posted; check_scripts.py reports it)."""
    try:
        a, b = _utc(sc.get("post_from")), _utc(sc.get("post_until"))
        if b and re.fullmatch(r"\d{4}-\d\d-\d\d", str(sc["post_until"]).strip()): b += dt.timedelta(days=1)  # a bare date counts to its end
    except ValueError:
        return "bad"
    if not a and not b: return "open"
    if a and now < a: return "early"
    return "expired" if b and now >= b else "due"


# Share of facts Shorts per topic bucket. Jacob asked for a mix on 2026-12-20, so space never runs alone.
# Maps take 30% from the other buckets, only while map scripts are queued. An empty bucket's share goes to the rest.
TOPIC_MIX = {"facts": {"space": 0.50, "body": 0.35, "other": 0.15}}
MAP_SHARE = 0.30
MIX_WINDOW = 20  # the pick looks at the last 20 uploads


def topic_bucket(topic):
    """Bucket of a script's topic field: map, space, body (body + what-if) or other (everyday objects, food, history)."""
    t = str(topic or "").lower()
    if re.search(r"\bmaps?\b", t): return "map"
    if "space" in t: return "space"
    if re.search(r"\b(body|brain)\b|what[ -]?if", t): return "body"
    return "other"


def topic_weights(channel, available):
    """Weights of the buckets that have a script, scaled to sum to 1."""
    w = dict(TOPIC_MIX[channel])
    if "map" in available:
        w = {k: v * (1 - MAP_SHARE) for k, v in w.items()}; w["map"] = MAP_SHARE
    w = {k: v for k, v in w.items() if k in available}
    total = sum(w.values())
    return {k: v / total for k, v in w.items()}


def _last_topic(channel, n=MIX_WINDOW):
    """Topic buckets of the last n uploads, oldest first ([] when the state file is missing)."""
    try:
        v = json.loads((ROOT / "state" / f"videos_{channel}.json").read_text(encoding="utf-8"))
        v = v if isinstance(v, list) else list(v.values())
        v = [r for r in v if isinstance(r, dict) and (r.get("arms") or {}).get("topic")]
        v.sort(key=lambda r: str(r.get("published") or ""))
        return [topic_bucket(r["arms"]["topic"]) for r in v[-n:]]
    except Exception:
        return []


def _weighted_topic(channel, scripts):
    """First script (file order) of the bucket that is furthest below its share of the recent uploads, never the bucket of the
    last upload while another one has a script (one bucket therefore gets at most half)."""
    first = {}
    for fs in scripts: first.setdefault(topic_bucket(fs[1].get("topic")), fs)
    w, recent = topic_weights(channel, first), _last_topic(channel)
    gap = {k: w[k] * (len(recent) + 1) - recent.count(k) for k in w if len(w) == 1 or recent[-1:] != [k]}
    return first[max(gap, key=lambda k: (round(gap[k], 6), w[k]))]


def mark_done(path):
    done = path.parent.parent / "done"
    done.mkdir(parents=True, exist_ok=True); shutil.move(str(path), done / path.name)


def _probe_ok(path):
    """True if ffprobe finds a decodable video stream with a duration (corrupt/truncated downloads made ffmpeg fail with "Invalid data found")."""
    import subprocess
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_name,width:format=duration",
                            "-of", "csv=p=0", str(path)], capture_output=True, text=True, timeout=30)
        return r.returncode == 0 and not r.stderr.strip() and "," in r.stdout and float(r.stdout.split()[-1].split(",")[-1] or 0) > 0.5
    except Exception:
        return False


def _download(url, tmp, used):
    out = Path(tmp) / f"clip{len(used)}.mp4"
    for _ in range(2):  # one refetch, then give up on this file
        r = CS.polite_get(url, timeout=60)
        if r.ok and len(r.content) > 20000:
            out.write_bytes(r.content)
            if _probe_ok(out): return out
    print("bad clip skipped:", url[:80])
    out.unlink(missing_ok=True)
    return None


def _pexels(query, dur, tmp, used, rng, landscape, key):
    r = requests.get("https://api.pexels.com/videos/search", headers={"Authorization": key}, timeout=20,
                     params={"query": query, "orientation": "landscape" if landscape else "portrait", "size": "medium", "per_page": 30}).json()
    vids = [v for v in r.get("videos", []) if ("px", v["id"]) not in used and v["duration"] >= min(dur, 4) and not CS.unfit(CS.slug_title(v.get("url")))]
    v = CS.choose(vids, lambda v: f"px:{v['id']}", rng)  # skips banned ids and the channel's last 60 videos
    if not v: return None
    used.add(("px", v["id"])); CS.note_px(v)
    files = sorted((f for f in v["video_files"] if f.get("height") and (f["height"] >= f.get("width", 0)) != landscape),
                   key=lambda f: abs(max(f["height"], f.get("width", 0)) - 1920))
    clip = _download(files[0]["link"], tmp, used) if files else None
    return CS.register(clip, f"px:{v['id']}") if clip else None


def _pixabay(query, dur, tmp, used, rng, landscape, key):
    """Pixabay videos are mostly landscape; for Shorts prefer portrait hits, else the center crop is used."""
    r = CS.polite_get("https://pixabay.com/api/videos/", timeout=20,
                     params={"key": key, "q": query[:100], "per_page": 30, "safesearch": "true"}).json()
    hits = [h for h in r.get("hits", []) if ("pb", h["id"]) not in used and h.get("duration", 0) >= min(dur, 4)
            and not CS.unfit(h.get("tags"), h.get("isAiGenerated")) and f"pb:{h['id']}" not in CS.bans()]
    if not hits: return None
    def portrait(h): v = h["videos"].get("large") or h["videos"]["medium"]; return v.get("height", 0) > v.get("width", 1)
    words = {w for w in query.lower().split() if len(w) > 2}
    def match(h): return len(words & {w for t in h.get("tags", "").lower().split(",") for w in t.split()})
    hits.sort(key=match, reverse=True)  # QA #4: clips tagged with the query's words first, so the clip shows what the line says
    best = match(hits[0]); hits = [h for h in hits if match(h) == best] if best else hits
    h = CS.choose(hits, lambda h: f"pb:{h['id']}", rng, prefer=lambda h: portrait(h) != landscape)  # never a worse match just to avoid a repeat
    used.add(("pb", h["id"])); CS.note_pb(h)
    for size in ("medium", "small", "large"):  # medium = 1080p; large is often 4K and ten 4K decoders OOM the runner
        v = h["videos"].get(size) or {}
        if v.get("url"):
            clip = _download(v["url"], tmp, used)
            if clip: return CS.register(clip, f"pb:{h['id']}")
    return None


def pexels_clip(query, dur, tmp, used, rng, landscape=False):
    """Stock clip for a line: Pexels (PEXELS_API_KEY) then Pixabay (PIXABAY_API_KEY). None -> gradient background."""
    for fn, env in ((_pexels, "PEXELS_API_KEY"), (_pixabay, "PIXABAY_API_KEY")):
        key = os.environ.get(env)
        if not key: continue
        for _ in range(3):  # a bad download marks that id used, so the retry picks another clip
            try:
                n = len(used); clip = fn(query, dur, tmp, used, rng, landscape, key)
                if clip: return clip
                if len(used) == n: break  # no hits at all: no point asking again
            except Exception as e:
                print(env, "failed:", query, e); break
    return None


CAP_SIZES = ["big", "small"]  # facts A/B arm: big = 92 px UPPERCASE highlight (default); small = 58 px sentence case, white, 2-4 words


BIG_MIN, SMALL_MIN = 78, 50  # captions never get smaller than this (px): a chunk that does not fit gets fewer words instead


def fits(words, size, maxw, upper=False):
    f = R.font("Black", size)
    return sum(f.getlength((w.upper() if upper else w) + " ") for w in words) <= maxw


def big_chunks(words, maxw):
    """At most 3 words per caption, as many as fit at BIG_MIN px (cap_size "big"); only a long single word may shrink further."""
    out = []
    for w in words:
        if out and len(out[-1]) < 3 and fits(out[-1] + [w], BIG_MIN, maxw, True): out[-1].append(w)
        else: out.append([w])
    return out


def small_chunks(words, maxw=760):
    """2-4 words per caption chunk, breaking after punctuation (cap_size "small"); fewer when they do not fit at SMALL_MIN px."""
    out, cur = [], []
    for w in words:
        if cur and not fits(cur + [w], SMALL_MIN, maxw): out.append(cur); cur = []
        cur.append(w)
        if len(cur) >= 4 or (len(cur) >= 2 and w[-1:] in ",.;:!?"):
            out.append(cur); cur = []
    if cur:
        if len(cur) == 1 and out and len(out[-1]) < 4 and fits(out[-1] + cur, SMALL_MIN, maxw): out[-1].append(cur[0])
        elif len(cur) == 1 and out and len(out[-1]) > 1 and fits([out[-1][-1], cur[0]], SMALL_MIN, maxw): out.append([out[-1].pop(), cur[0]])  # never a lone last word
        else: out.append(cur)
    return out


def caption_png(words, hi, style, path, cx=500, maxw=960, look=0, weight="Black", sep=" ", size="big"):
    """Caption chunk; word index `hi` highlighted. Japanese: weight="JP-Black", sep="" (no spaces). look 0 heavy stroke, 1 boxed highlight word, 2 two-tone with soft shadow.
    size="small": 58 px sentence case, white fill, 4 px black stroke + 3 px drop shadow, no highlight (look ignored)."""
    im = Image.new("RGBA", (1000, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if size == "small":
        f = R.font(weight, 58)
        while d.textlength(sep.join(words), font=f) > maxw and f.size > (SMALL_MIN if len(words) > 1 else 36): f = R.font(weight, f.size - 4)
        line = sep.join(words); x = cx - d.textlength(line, font=f) / 2
        d.text((x + 3, 133), line, font=f, fill=(0, 0, 0, 210), anchor="lm", stroke_width=4, stroke_fill=(0, 0, 0, 210))
        d.text((x, 130), line, font=f, fill=(255, 255, 255), anchor="lm", stroke_width=4, stroke_fill=(0, 0, 0))
        im.save(path); return
    f = R.font(weight, 92); text = [w.upper() for w in words]; low = 44 if sep == "" or len(words) == 1 else BIG_MIN
    while sum(d.textlength(w + sep, font=f) for w in text) > maxw and f.size > low: f = R.font(weight, max(low, f.size - 6))
    x0 = cx - sum(d.textlength(w + sep, font=f) for w in text) / 2
    if look == 2:  # soft blurred shadow under the text
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sh); x = x0
        for w in text: sd.text((x + 4, 138), w, font=f, fill=(0, 0, 0, 200), anchor="lm"); x += sd.textlength(w + sep, font=f)
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6))); d = ImageDraw.Draw(im)
    x = x0
    for i, w in enumerate(text):
        tw = d.textlength(w, font=f)
        if look == 1:
            if i == hi: d.rounded_rectangle((x - 14, 130 - f.size * 0.62, x + tw + 14, 130 + f.size * 0.62), 22, fill=style[0])
            d.text((x, 130), w, font=f, fill=(0, 0, 0) if i == hi else (255, 255, 255), anchor="lm",
                   stroke_width=0 if i == hi else 6, stroke_fill=(0, 0, 0))
        elif look == 2:
            d.text((x, 130), w, font=f, fill=style[0] if i == hi else (235, 235, 235), anchor="lm", stroke_width=2, stroke_fill=(0, 0, 0))
        else:
            d.text((x, 130), w, font=f, fill=style[0] if i == hi else (255, 255, 255), anchor="lm", stroke_width=9, stroke_fill=style[1])
        x += d.textlength(w + sep, font=f)
    im.save(path)


TITLE_BARS = ["hook_card", "none", "persistent"]  # A/B arm: hook card ~2.5 s (today) / no hook card / hook card then title on top all video


def title_png(text, path, color, cx=460, maxw=820):
    """Persistent title (title_bar "persistent"): max 2 lines, 56 px Black, white with the last word in `color`, top-centred."""
    im = Image.new("RGBA", (1000, 160), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    words = text.split(); size = 56
    while True:
        f = R.font("Black", size); lines, cur = [], []
        for w in words:
            if cur and d.textlength(" ".join(cur + [w]), font=f) > maxw: lines.append(cur); cur = []
            cur.append(w)
        lines.append(cur)
        if len(lines) <= 2 or size <= 36: break
        size -= 4
    if len(lines) == 2:  # balance the two lines (no lone last word)
        k = min(range(1, len(words)), key=lambda k: max(d.textlength(" ".join(words[:k]), font=f), d.textlength(" ".join(words[k:]), font=f)))
        lines = [words[:k], words[k:]]
    lines = lines[:2]
    for li, ln in enumerate(lines):
        y = 40 + li * f.size * 1.15; x = cx - d.textlength(" ".join(ln), font=f) / 2
        for wi, w in enumerate(ln):
            last = li == len(lines) - 1 and wi == len(ln) - 1
            d.text((x, y), w, font=f, fill=color if last else (255, 255, 255), anchor="lm", stroke_width=5, stroke_fill=(0, 0, 0))
            x += d.textlength(w + " ", font=f)
    im.save(path)


def label_png(text, path, scale=1.0):
    """On-screen fact chip (labels arm "on"): white rounded pill, 48 px Black, black text; scale for the 0.15 s pop-in."""
    f = R.font("Black", max(20, round(48 * scale))); im = Image.new("RGBA", (1000, 140), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    text = text.upper(); w = d.textlength(text, font=f); px, ph = 34 * scale, 44 * scale
    d.rounded_rectangle((460 - w / 2 - px, 70 - ph, 460 + w / 2 + px, 70 + ph), int(ph), fill=(255, 255, 255))
    d.text((460, 70), text, font=f, fill=(0, 0, 0), anchor="mm")
    im.save(path)


ENDINGS = ["loop", "comment_q"]  # A/B arm: loop back into the hook (today) / spoken A-or-B question + two pills at 0.45 H
LONG_PATTERNS = ("fix_chain", "story", "stories")


def question(script):
    """Valid writer field "question" {"text"?, "a", "b"} (pills max 18 chars each) or None."""
    q = script.get("question")
    if not isinstance(q, dict): return None
    a, b = str(q.get("a", "")).strip(), str(q.get("b", "")).strip()
    if not a or not b or len(a) > 18 or len(b) > 18: return None
    return {"text": str(q.get("text") or "Which one would you pick?").strip(), "a": a, "b": b}


def ending_ok(script):
    """The ending arm only runs on long-shape scripts (fix_chain / stories, or 90+ words) that carry a question."""
    if not question(script): return False
    n = len(script.get("hook", "").split()) + sum(len(l.get("text", "").split()) for l in script.get("lines", []))
    return script.get("pattern") in LONG_PATTERNS or n >= 90


OPENINGS = ["std", "guess"]  # opening test (learn.OPENING_TESTS): today's start / "Real or fake?" on the hook, answered before line 1
GUESS_OK = ROOT / "data/opening_guess.json"  # ids of scripts whose hook is a plain fact, read one by one: no what-ifs, no maybes, no dated sky events
GUESS_ASK, GUESS_ANSWER = "Real or fake?", "It's real."


def guess_ok(script):
    """The opening test only runs on scripts where both openings are true: the hook as written is a checked fact (id listed in
    GUESS_OK with the exact hook, so an edited hook drops out) and at least one source was opened."""
    try: ok = json.loads(GUESS_OK.read_text(encoding="utf-8"))["hooks"]
    except Exception as e: print("opening_guess.json unreadable:", str(e)[:100]); return False
    return ok.get(str(script.get("id"))) == script.get("hook") and any(x.get("checked") == "opened" for x in script.get("sources") or [])


def guess_png(path):
    """Opening "guess": REAL | FAKE pills with "or" between them, on screen while the hook is spoken."""
    im = Image.new("RGBA", (1000, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(im); f = R.font("Black", 64); cx = 460
    for x0, text, col in ((cx - 350, "REAL", (22, 163, 74)), (cx + 60, "FAKE?", (220, 38, 38))):
        d.rounded_rectangle((x0, 15, x0 + 290, 135), 40, fill=col, outline=(255, 255, 255), width=6)
        d.text((x0 + 145, 75), text, font=f, fill=(255, 255, 255), anchor="mm")
    d.text((cx, 75), "OR", font=R.font("Black", 44), fill=(255, 255, 255), anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0))
    im.save(path)


def stamp_png(path, scale=1.0):
    """Opening "guess": the REAL stamp that answers the question, tilted, green on white."""
    im = Image.new("RGBA", (640, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(im); g = (22, 163, 74)
    d.rounded_rectangle((20, 20, 620, 240), 36, fill=(255, 255, 255), outline=g, width=16)
    d.text((385, 130), "REAL", font=R.font("Black", 140), fill=g, anchor="mm")
    d.line([(75, 135), (115, 178), (185, 85)], fill=g, width=26, joint="curve")
    im = im.resize((round(640 * scale), round(260 * scale)), Image.LANCZOS).rotate(7, expand=True, resample=Image.BICUBIC)
    out = Image.new("RGBA", (1000, 460), (0, 0, 0, 0)); out.alpha_composite(im, (460 - im.width // 2, 230 - im.height // 2)); out.save(path)


def choice_png(text, tag, path, color):
    """One A/B pill (ending "comment_q"): 470 px wide, dark fill, coloured letter badge, white 50 px Black text."""
    im = Image.new("RGBA", (480, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((5, 20, 475, 180), 40, fill=(15, 15, 20, 235), outline=color, width=6)
    d.ellipse((25, 60, 105, 140), fill=color); d.text((65, 100), tag, font=R.font("Black", 52), fill=(255, 255, 255), anchor="mm")
    words, lines, size = text.upper().split(), [], 50
    while size >= 30:
        f = R.font("Black", size); lines, cur = [], ""
        for w in words:
            t = f"{cur} {w}".strip()
            if d.textlength(t, font=f) <= 320 or not cur: cur = t
            else: lines.append(cur); cur = w
        lines.append(cur)
        if len(lines) <= 2 and max(d.textlength(l, font=f) for l in lines) <= 320: break
        size -= 4
    d.multiline_text((290, 100), "\n".join(lines), font=f, fill=(255, 255, 255), anchor="mm", align="center", spacing=4)
    im.save(path)


def labeled(script):
    """Number of lines with a "label" chip; the labels arm only runs on scripts with 2+."""
    return sum(1 for l in script.get("lines", []) if str(l.get("label", "")).strip())


def badge_png(text, path, color):
    f = R.font("Black", 54); im = Image.new("RGBA", (1000, 140), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    w = d.textlength(text, font=f)
    d.rounded_rectangle((500 - w / 2 - 40, 20, 500 + w / 2 + 40, 120), 50, fill=color)
    d.text((500, 70), text, font=f, fill=(0, 0, 0), anchor="mm"); im.save(path)


def hook_png(text, path, cx=500, maxw=940, layout=0, lang="en"):
    """layout 0 centered, 1 left aligned, 2 boxed banner."""
    im = Image.new("RGBA", (1000, 600), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    mw = maxw if layout != 2 else maxw - 60
    if lang == "ja":
        import ja_g2p
        f, lines = R.wrap(d, text, "JP-Black", 112 if layout == 0 else 96, mw, 3, units=[u for u, _ in ja_g2p.units(text)], sep="")
    else:
        f, lines = R.wrap(d, text.upper(), "Black", 104 if layout == 0 else 88, mw, 4)
    if layout == 0:
        R.center_text(d, lines, f, cx, 20, (255, 255, 255), stroke=10, stroke_fill=(0, 0, 0))
    elif layout == 1:
        left = cx - maxw / 2
        for i, ln in enumerate(lines): d.text((left, 20 + i * f.size * 1.18), ln, font=f, fill=(255, 255, 255), anchor="la", stroke_width=8, stroke_fill=(0, 0, 0))
    else:
        w = max(d.textlength(ln, font=f) for ln in lines); h = len(lines) * f.size * 1.18
        d.rounded_rectangle((cx - w / 2 - 30, 5, cx + w / 2 + 30, 35 + h), 28, fill=(0, 0, 0, 215))
        R.center_text(d, lines, f, cx, 20, (255, 255, 255), stroke=0)
    im.save(path)


def _jitter(grade, rng):
    """Shift brightness/saturation/contrast of an eq grade by a few percent."""
    kv = dict(p.split("=") for p in grade[3:].split(":")) if grade.startswith("eq=") else {}
    for k, base, amp in (("brightness", 0.0, 0.02), ("saturation", 1.0, 0.05), ("contrast", 1.0, 0.03)):
        kv[k] = f"{float(kv.get(k, base)) + rng.uniform(-amp, amp):.3f}"
    return "eq=" + ":".join(f"{k}={v}" for k, v in kv.items())


def looks(seed):
    """(caption look, hook layout) the video for this seed will use; same stream as build()."""
    vr = random.Random(f"look{seed}")
    return vr.randrange(3), vr.randrange(3)


def master(wav):
    """Bring the finished mix to -14 LUFS in place: measured two-pass loudnorm + limiter, as render.master_audio does (the single
    pass ended at -15 to -16). Returns the -af arguments ffmpeg still needs: none, or the old single pass when this failed."""
    def measure(p):
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(p), "-af", ln + ":print_format=json", "-f", "null", "-"], capture_output=True, text=True, timeout=600).stderr
        return json.loads(r[r.rindex("{"): r.rindex("}") + 1])
    ln = "loudnorm=I=-14:TP=-1:LRA=11"; out = Path(wav).with_name("mastered.wav")
    try:
        m = measure(wav)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-af", f"{ln}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
                        f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample=48000,alimiter=limit=0.89:level=false",
                        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(out)], check=True, timeout=600)
        print(f"loudness: {m['input_i']} -> {measure(out)['input_i']} LUFS"); out.replace(wav); return []
    except Exception as e:
        print("two-pass loudness skipped:", str(e)[-120:]); return ["-af", R.LOUDNORM]


def loop_s(dur):
    """Seconds at the end of the last line that show the hook clip again (1.5-2.5 s; a very short line gives all of it)."""
    return dur if dur <= 2.5 else min(2.0, dur - 1.0)


def stretch(clip, need, always=False):
    """How much slower a clip must play to last `need` s without starting again: 1.0 when it is long enough, can't be read or
    would need more than 1.6x (always=True: a rendered 3D shot, slowed whatever it takes)."""
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(clip)], capture_output=True, text=True, timeout=30)
        x = need / float(r.stdout)
        return x if x > 1 and (always or x <= 1.6) else 1.0
    except Exception:
        return 1.0


def build(script, voice, style_idx, out_path, tts, seed, badge="FACT", grade="eq=brightness=-0.06:saturation=1.15", size=(1080, 1920),
          cta=True, lang="en", styles=None, cap_size="big", title_bar="hook_card", labels="off",
          captions=True, whoosh=True, ending="loop", gap=0.25, hook_card=True, fast=False, visual_3d="off", opening="std"):
    """badge=None hides the 'FACT n/N' pill; cta=False drops the spoken call to action (Shorts).
    lang="ja": Noto Sans JP captions chunked by characters. Optional "hook_say"/line "say" = TTS reading override.
    captions=False / whoosh=False: no word captions / no cut whoosh (sleep compilations). gap = silence after each line (s).
    hook_card=False: no hook/title card at all, also in landscape (continuation parts of a long sleep chapter).
    fast=True (sleep long-form): one clip per line up to ~10 s (longer lines get 10 s cuts), zoompan at 1x instead of
    on a 2x upscale (the 4K zoompan was most of the render time), x264 veryfast. ~3-4x faster; slow calm zooms only.
    ending="comment_q" (portrait, needs a valid "question"): spoken A-or-B question last, two pills at 0.45 H, no captions.
    labels="on": a line's "label" (<= 3 words) shows as a white pill at 0.30 H for that line (portrait only).
    title_bar: "hook_card" (default), "none" (no hook card), "persistent" (hook card, then the title on top until the end).
    cap_size="small" (portrait, non-ja): 58 px sentence-case white captions, 2-4 words per chunk, centred at 0.72 H.
    visual_3d="on" (portrait): segments whose visual matches a Blender scene (src/blender3d.py: black hole, Saturn, Earth's
    core, ...) open with a rendered 3D clip instead of a stock clip: the hook + at most 2 lines, <= B3D_BUDGET s of rendering.
    Portrait hooks stay on ONE clip (3D or stock); > 5 s they cut to the same clip closer in. ending="loop": the last ~2 s show
    that clip again, so the replay starts where the video ended. Any Blender failure falls back to the stock clip.
    opening="guess" (portrait, English): "Real or fake?" is asked right after the hook, REAL / FAKE pills are up from frame 0, and
    "It's real." with a stamp answers it before line 1. Only for scripts that pass guess_ok()."""
    W, H = size; land = W > H; X = (W - 1000) // 2  # overlays are 1000 px wide
    rng = random.Random(seed); styles = styles or STYLES; style = styles[style_idx % len(styles)]
    vr = random.Random(f"look{seed}")  # separate stream: anti-template variety never shifts clip picks
    cap_look, hook_look = looks(seed); vr.randrange(3); vr.randrange(3); cap_pos = vr.uniform(0.55, 0.65)
    cut_len = vr.choice((2.4, 3.0, 3.6)); pan = vr.choice((0.0, 0.0, -0.15, 0.15))  # cut length (s), horizontal zoom anchor
    grade = _jitter(grade, vr)
    tmp = tempfile.mkdtemp()
    segs = [{"text": script["hook"], "say": script.get("hook_say"), "visual": str(hook_visual(script)), "clips": CS.hook_clips(script), "kind": "hook"}]
    segs += [{**l, "kind": "fact", "n": i} for i, l in enumerate(script["lines"], 1)]
    guess = opening == "guess" and not land and lang == "en"
    if guess:
        segs[0]["text"] = f"{segs[0]['text']} {GUESS_ASK}"; segs[1]["text"] = f"{GUESS_ANSWER} {segs[1]['text']}"
        for x, new in ((segs[0], f"{segs[0].get('say') or ''} {GUESS_ASK}"), (segs[1], f"{GUESS_ANSWER} {segs[1].get('say') or ''}")):
            if x.get("say"): x["say"] = new.strip()
    if cta and script.get("cta"):
        segs.append({"text": script["cta"], "visual": script["lines"][-1]["visual"], "clips": script["lines"][-1].get("clips"), "kind": "cta"})
    cq = question(script) if ending == "comment_q" and not land else None
    if cq:  # comment-question ending: "{text} A, {a}. Or B, {b}?" over the last line's clip
        segs.append({"text": f"{cq['text']} A, {cq['a']}. Or B, {cq['b']}?", "visual": script["lines"][-1].get("visual2") or script["lines"][-1]["visual"],
                     "clips": script["lines"][-1].get("clips"), "kind": "question"})
    audio, t, used, overlays = [], 0.0, CS.reserve(script), []
    for s in segs:
        a = tts(s.get("say") or s["text"], voice); d = len(a) / R.SR
        s["start"], s["dur"] = t, d + gap
        audio.append((t, a)); t += s["dur"]
    tail = 0.4 if land else 0.0  # QA #5: Shorts end right after the last word so the replay loops into the hook
    if not land: segs[-1]["dur"] -= 0.15; t -= 0.15
    total = t + tail
    # audio: voice + quiet pad + whoosh on cuts
    mix = R.pad(total + 1, np.random.default_rng(seed)) * 0.7
    if whoosh:
        for s in segs[1:]: audio.append((s["start"] - 0.1, R.whoosh(vol=0.08)))
    if guess:  # the ding of the quiz reveals, on the stamp
        try:
            import sfx
            x = sfx.load("correct"); audio.append((segs[1]["start"], np.interp(np.arange(0, len(x) / R.SR_MIX, 1 / R.SR), np.arange(len(x)) / R.SR_MIX, x).astype(np.float32) * 0.25))
        except Exception as e: print("guess ding skipped:", str(e)[:100])
    for at, a in audio:
        i = int(max(0, at) * R.SR); e = min(len(mix), i + len(a)); mix[i:e] += a[: e - i]
    wav = Path(tmp) / "a.wav"; R.write_wav(wav, mix[: int(total * R.SR)])
    global LAST_3D, B3D_LAND_LEFT
    # landscape (long-form chapters): 1 shot per chapter, from the episode-wide B3D_LAND_LEFT budget
    # a line with pinned clips keeps them: no automatic 3D shot
    LAST_3D = plan_3d([{**s, "kind": "pinned"} if CS.specs(s.get("clips")) else s for s in segs], 1 if land else B3D_MAX) if visual_3d == "on" and (not land or B3D_LAND_LEFT > 30) else {}
    b3d_spent = 0.0  # Blender render seconds this video (B3D_BUDGET)
    # visuals: a line over ~4 s is split into 2-3 pieces (different clips), each with a slow zoom
    inputs, filters, k, first_clip = [], [], 0, None
    global LAST_CLIPS
    LAST_CLIPS = []; CS.CONTEXT["script"] = script; prev, budget = None, [CS.REPICK_BUDGET]
    held = CS.Held(segs)  # the hand-picked clips shown so far
    hook_clip = None  # portrait: the one clip of the hook (clip, how, look); shown again at the very end (ending "loop")
    for si, s in enumerate(segs):
        dur = s["dur"] + (tail if si == len(segs) - 1 else 0); hook = s["kind"] == "hook"; one = hook and not land and not fast
        back = loop_s(dur) if hook_clip and ending == "loop" and si == len(segs) - 1 else 0.0; dur -= back
        if fast: n = max(1, math.ceil(dur / 10.0))
        elif hook and land: n = min(6, max(1, math.ceil(dur / 3.0)))
        else: n = 1 if dur <= (5.0 if one else 4.2) else min(3, max(2, math.ceil(dur / cut_len)))
        queries = [s["visual"], s.get("visual2") or s["visual"], s["visual"]]
        queries += [s["visual"]] * max(0, n - len(queries))
        cuts = [(pi * dur / n, dur / n) for pi in range(n)] if dur else []
        if back: cuts.append((dur, back))
        for pi, (at, pd) in enumerate(cuts):
            loop = bool(back) and pi == len(cuts) - 1; again = hook_clip if loop or (one and pi) else None
            need = dur if one else pd; clip = lk = None; x0, c = 0.0, 1.0; how, query, warn = "gradient", s["visual"], None
            if again: clip, how, lk, slow = again
            elif pi == 0 and si in LAST_3D:
                cap = min(B3D_BUDGET, B3D_LAND_LEFT) if land else B3D_BUDGET
                if b3d_spent < cap:
                    import blender3d
                    t3 = time.time()
                    sec = math.ceil(need * 2) / 2
                    if one and sec * B3D_RATE > cap - b3d_spent: sec = 3.0  # too long for the budget: a short shot, slowed below
                    clip = blender3d.render(LAST_3D[si], sec, Path(tmp) / f"b3d{k}.mp4", seed=seed + si,
                                            timeout=cap - b3d_spent, landscape=land)  # hard cap: B3D_BUDGET s of Blender per video
                    b3d_spent += time.time() - t3
                    if land: B3D_LAND_LEFT -= time.time() - t3
                if not clip: LAST_3D[si] = None  # fell back to stock
                else: how = "3d"; CS.register(clip, "3d:" + ":".join(str(v) for v in (LAST_3D[si]["scene"], LAST_3D[si].get("planet")) if v))
            if not clip:  # exact clips named by the script, in order (clip_source.py), then today's search
                clip = CS.pinned(s.get("clips"), need, tmp, used, land, reuse=pi == 0)
                if clip: how = "pinned"
            if not clip:  # no pin left for this cut: a picked clip again beats a search
                clip = held.nearest(si, need, tmp, land)
                if clip: how = "held"
            if how in ("pinned", "held") and not again: x0, c = held.show(clip, need)
            if not clip:
                # no hits: retry with the term's last word, then the script topic, before the gradient
                qs = [queries[pi]] + ([s["visual"] + " closeup"] if pi else []) + [q for q in (queries[pi].split()[-1], script.get("topic")) if q and q != queries[pi]]
                for query in qs:
                    clip = pexels_clip(query, need, tmp, used, rng, land)
                    if clip: break
                if clip:
                    how = "searched"  # near-black or same as the clip before: search again, at most twice, never blocks
                    clip, lk, warn = CS.vet(clip, prev, lambda: pexels_clip(query, need, tmp, used, rng, land), budget, land)
            if clip:
                if how != "searched" and not again: lk = CS.look(clip, land); warn = CS.fault(lk, prev)  # a pinned clip is only reported
                if how == "held" and warn == "same": warn = None  # the same clip again on purpose, closer in
                prev = lk or prev
                if not again: slow = stretch(clip, need, how == "3d") if one else 1.0
                if one and not again: hook_clip = clip, how, lk, slow
                if again and one: x0, c = at, 1.0 if CS.lettered(CS.spec_of(clip)) else 1 + 0.25 * pi  # a hook that must cut stays on its clip: closer in, going on where it was
                inputs += ["-stream_loop", "-1", "-t", f"{(x0 + pd) / slow:.3f}", "-i", str(clip)]
                if first_clip is None: first_clip = clip
            else:
                bg = Path(tmp) / f"bg{k}.png"; R.gradient((20, 20, 40), (60, 30, 90), np.random.default_rng(k)).save(bg)
                inputs += ["-loop", "1", "-t", f"{pd:.3f}", "-i", str(bg)]; x0, slow = 0.0, 1.0
            LAST_CLIPS.append(CS.row(clip, "loop" if loop else how, s["text"], s["start"] + at, query, warn))
            g = grade if fast or not clip else CS.space_grade(grade, script.get("topic"), lk)  # dark space clips only; sleep stays dim
            frames = int(pd * 30) + 1; rate = 0.0006 * rng.uniform(0.8, 1.3)
            if fast: rate *= 0.5  # longer cuts: same total drift, calmer
            z = f"1+{rate:.5f}*on" if rng.random() < 0.6 else f"{1 + rate * frames:.4f}-{rate:.5f}*on"  # zoom in or out
            up = ":(iw-ow)/2:(ih-oh)*0.35" if how == "held" and c > 1 else ""  # closer in on the upper part: heads and skies, captions lie below
            filters.append(f"[{k}:v]" + (f"setpts=PTS*{slow:.4f}," if slow > 1 else "")
                           + f"scale={int(W * c)}:{int(H * c)}:force_original_aspect_ratio=increase,crop={W}:{H}{up},fps=30,"
                           + ("tpad=stop_mode=clone:stop_duration=0.2," if slow > 1 else "")
                           + f"setsar=1,{g},scale=out_range=tv,trim=start={x0:.3f}:duration={pd:.3f},setpts=PTS-STARTPTS,"
                           + ("" if fast else f"scale={2 * W}:{2 * H},")
                           + f"zoompan=z='{z}':x='iw/2-iw/zoom/2+{pan}*iw*(1-1/zoom)':y='ih/2-ih/zoom/2':d=1:s={W}x{H}:fps=30,"
                           f"setsar=1[v{k}]")
            k += 1
    filters.append("".join(f"[v{i}]" for i in range(k)) + f"concat=n={k}:v=1:a=0[base]")
    n_in = k
    def add_png(path, x, y, a, b):
        nonlocal n_in
        inputs.extend(["-i", str(path)]); overlays.append((n_in, x, y, a, b)); n_in += 1
    hook_end = max(2.5, segs[0]["start"] + segs[0]["dur"])
    if guess: hook_end = segs[1]["start"]  # the card makes room for the answer
    if labels == "on" and not land: hook_end = segs[1]["start"] if len(segs) > 1 else hook_end  # never over the first label pill
    if land and not fast: hook_end = min(hook_end, 4.0)  # a long spoken hook: the card makes room for the pictures
    if hook_card and (land or title_bar != "none"):  # title_bar "none": frame 1 = clip + first caption only
        hp = Path(tmp) / "hook.png"; hook_png(script["hook_text"], hp, *((500, 940, 0) if land else (460, 800, hook_look)), lang=lang); add_png(hp, X, 140 if land else 330, 0, hook_end)
    if title_bar == "persistent" and not land and lang != "ja" and script.get("title"):
        tp = Path(tmp) / "title.png"; title_png(script["title"], tp, style[0]); add_png(tp, X, 150, hook_end, total + 1)
    if guess:
        gp = Path(tmp) / "guess.png"; guess_png(gp); add_png(gp, X, 170, 0, segs[1]["start"])
        for j, (sc_, a_, b_) in enumerate(((1.35, 0, .05), (1.12, .05, .1), (1.0, .1, 1.3))):  # slams down on "It's real."
            sp_ = Path(tmp) / f"stamp{j}.png"; stamp_png(sp_, sc_); add_png(sp_, X, int(0.38 * H) - 230, segs[1]["start"] + a_, segs[1]["start"] + b_)
    nfacts = len(script["lines"]); small = cap_size == "small" and not land and lang != "ja"
    for s in segs:
        if s["kind"] == "fact" and badge:
            bp = Path(tmp) / f"b{s['n']}.png"; badge_png(f"{badge} {s['n']}/{nfacts}", bp, style[0])
            add_png(bp, X, 50 if land else 260, s["start"], s["start"] + s["dur"])
        if labels == "on" and s["kind"] == "fact" and not land and str(s.get("label", "")).strip():
            steps = (0.8, 0.87, 0.94, 1.0)  # pop-in 0.8 -> 1 over 0.15 s
            t_l = s["start"] + (1.3 if guess and s["n"] == 1 else 0)  # after the REAL stamp
            for j, sc_ in enumerate(steps):
                lp = Path(tmp) / f"l{s['n']}_{j}.png"; label_png(str(s["label"]).strip(), lp, sc_)
                a_ = t_l + j * 0.05; b_ = t_l + (j + 1) * 0.05 if j < len(steps) - 1 else s["start"] + s["dur"]
                add_png(lp, X, int(0.30 * H) - 70, a_, b_)
        if s["kind"] == "question":  # pills A / B side by side at 0.45 H, at least the last 2 s
            a_ = max(s["start"], total - max(2.0, s["dur"]))
            for j, (tag, txt, col) in enumerate((("A", cq["a"], (40, 120, 255)), ("B", cq["b"], (255, 60, 60)))):
                cp = Path(tmp) / f"q{tag}.png"; choice_png(txt, tag, cp, col)
                add_png(cp, (W // 2 - 490) + j * 500, int(0.45 * H) - 100, a_, total + 1)
            continue
        if not captions: continue  # sleep compilations: no on-screen words
        if lang == "ja":  # no spaces: rough bunsetsu units, <= 8 characters per caption, timed by kana length
            import ja_g2p
            chunks = ja_g2p.chunks(ja_g2p.units(s["text"])); cw, sep = "JP-Black", ""
        else:
            words = s["text"].split(); cw, sep = "Black", " "
            if small: chunks = [[(w, len(w) + 1) for w in c] for c in small_chunks(words)]
            else: chunks = [[(w, len(w) + 1) for w in c] for c in big_chunks(words, 960 if land else 760)]
        speak = s["dur"] - 0.25; tot = sum(m for c in chunks for _, m in c); t0 = s["start"]
        for c, ch in enumerate(chunks):
            if small:  # no highlighted word: one overlay for the whole chunk
                wd = speak * sum(m for _, m in ch) / tot
                p = Path(tmp) / f"c{len(overlays)}.png"; caption_png([u for u, _ in ch], -1, style, p, 440, 760, weight=cw, sep=sep, size="small")
                add_png(p, X, int(0.72 * H) - 130, t0, t0 + wd); t0 += wd; continue
            for wi, (w, m) in enumerate(ch):
                wd = speak * m / tot
                p = Path(tmp) / f"c{len(overlays)}.png"; caption_png([u for u, _ in ch], wi, style, p, *((500, 960, 0) if land else (440, 760, cap_look)), weight=cw, sep=sep)
                add_png(p, X, H - 300 if land else int(cap_pos * H) - 130, t0, t0 + wd); t0 += wd
    chain, last = [], "base"
    for j, (idx, x, y, a, b) in enumerate(overlays):
        chain.append(f"[{last}][{idx}:v]overlay={x}:{y}:enable='between(t,{a:.3f},{b:.3f})'[o{j}]"); last = f"o{j}"
    fg = Path(tmp) / "graph.txt"; fg.write_text(";".join(filters + chain))
    cmd = ["ffmpeg", "-y", "-loglevel", "error", *inputs, "-i", str(wav), "-filter_complex_script", str(fg),
           "-map", f"[{last}]", "-map", f"{n_in}:a", "-c:v", "libx264", "-preset", "veryfast" if fast else "medium", "-crf", "21",
           "-pix_fmt", "yuv420p", "-color_range", "tv", *master(wav), "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(out_path)]
    subprocess.run(cmd, check=True)
    global LAST_SOURCES, LAST_FRAME
    LAST_FRAME = None
    if first_clip:  # clean stock frame (no captions/hook card) of the hook clip, for long-form thumbnails
        LAST_FRAME = clean_frame(first_clip, Path(tempfile.gettempdir()) / f"clean-{seed}.jpg")
    shutil.rmtree(tmp, ignore_errors=True)
    CS.finish(out_path, script, LAST_CLIPS, sheet=not fast)  # log + contact sheet (sleep episodes make their own sheet)
    LAST_SOURCES = {c["spec"].split(":")[0] for c in LAST_CLIPS if c["spec"]}
    LAST_3D = {i: sp for i, sp in LAST_3D.items() if sp}
    return total


LAST_SOURCES = set()  # clip sources ("px" Pexels, "pb" Pixabay) used by the last build()
LAST_CLIPS = []  # one row per cut of the last build() (clip_source.row): which clip, why, over which words
LAST_3D = {}  # segment index -> Blender scene spec actually used by the last build() (visual_3d "on")
B3D_RATE = 15  # Blender seconds per clip second, measured ~11 for the heaviest scene (src/blender_scenes.py)
B3D_MAX, B3D_BUDGET = 3, 300  # visual_3d: hook + 2 lines at most; <= 5 min of Blender (install + renders) per video
B3D_LAND_LEFT = 600  # landscape (long-form): Blender seconds left for the whole episode (longform_facts resets it)


def has_3d(script):
    """True if visual_3d "on" would put at least one Blender shot in this script (the arm is only offered then, so
    "on" and "off" Shorts come from the same pool of scripts)."""
    try:
        segs = [{"text": script.get("hook", ""), "visual": hook_visual(script), "kind": "hook"}]
        segs += [{**l, "kind": "fact"} for l in script.get("lines", [])]
        return bool(plan_3d(segs))
    except Exception:
        return False


def plan_3d(segs, max_shots=None):
    """{segment index: scene spec} for visual_3d "on": the hook if it matches, then lines, B3D_MAX in all, distinct scenes first."""
    try:
        import blender3d
    except Exception:
        return {}
    picks, seen, visuals = {}, {}, set()
    for si, s in enumerate(segs):
        if s["kind"] not in ("hook", "fact"): continue
        spec = blender3d.match(s.get("visual"), s.get("text", ""))
        vis = str(s.get("visual", "")).strip().lower()
        if not spec or vis in visuals: continue  # same search as an earlier 3D shot (line 1 often repeats the hook's)
        key_ = (spec["scene"], spec.get("planet"))
        if seen.get(key_, 0) >= (2 if spec["scene"] == "planet_spin" else 1): continue  # the same 3D shot twice looks cheap
        if seen.get(key_): spec["shot"] = "close"  # 2nd shot of a planet: close pass over the limb instead of the whole planet
        picks[si] = spec; seen[key_] = seen.get(key_, 0) + 1; visuals.add(vis)
        if len(picks) >= (max_shots or B3D_MAX): break
    return picks
LAST_FRAME = None  # clean frame (jpg) of the last build()'s first stock clip, or None


def clean_frame(clip, out):
    """Still of a clip at 1 s, or its first frame when it is shorter; None when it has none. Never raises.
    ffmpeg 6 ends without an error when there is no frame at 1 s, ffmpeg 8 with one: both must go on to 0 s."""
    out.unlink(missing_ok=True); err = ""
    for at in ("1", "0"):
        try:
            err = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", at, "-i", str(clip), "-frames:v", "1", str(out)],
                                 capture_output=True, text=True, timeout=60).stderr
            if out.exists() and out.stat().st_size: return out
        except Exception as e: err = str(e)
    print("clean frame skipped:", err.strip()[-120:]); return None


def credit():
    """Stock footage credit line for the description, naming the sources actually used."""
    names = [n for k, n in (("pb", "Pixabay"), ("px", "Pexels")) if k in LAST_SOURCES or n in CS.SOURCES]  # CS.SOURCES: every part of a long-form, not only the last
    names += [n for n in CS.SOURCES if n not in ("Pixabay", "Pexels")]  # NASA etc., noted by the clip providers
    return f"Video clips: {' and '.join(names)}." if names else ""
