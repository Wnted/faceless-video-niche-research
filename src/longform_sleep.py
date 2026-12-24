"""Sleep long-forms for the facts channel (lf_len arm option "sleep"; longform_facts.py is "std").

Written episodes: scripts/sleep/*.md, one calm 60+ min topic each, used once, lowest `order` first. File format:
    # Name of the story
    order: 2                      lower runs first (default 50)
    not_before: 2026-12-25        no automatic upload before this UTC day; the queue waits for it, nothing jumps ahead
    title: Promise | {length} Space Documentary for Sleep     {length} = the real duration ("1 Hour"); this is the YouTube title
    alt_title: ...                swapped in by funnel.py if the video flops
    thumb_text: SOME END HERE     2-3 words, the consequence, not the title
    thumb_subject: black_hole     the one object on the thumbnail: a picture in assets/thumb_subjects (or px:/pb: clip), see thumbs.py
    intro: Two or three spoken sentences.
    intro_visual: milky way timelapse
    tags: stars, astronomy
    sources: then one "- Name, page: https://..." per line (goes into the description)
    ## Chapter
    visuals: term a, term b       search terms for the paragraphs below, until the next visuals: line
    Paragraphs ...
All fields are optional (see defaults()). scripts/sleep/clips/<file name>.json holds the hand-approved clips (see Clips);
an episode without that file is never uploaded on its own (stock search put a soldier and a paella in the ocean episode).
--mix: the old compilation of done + parked Shorts, 60-90 min; never automatic. No unused episode = exit 0, no video.
Writes out/sleep-<stamp>.mp4/.jpg/.json for upload_youtube.py; state/longform_sleep.json keeps the made list.
--test: 2 chapters, no state.  --episode ID: that episode, used or not (with --unused: only if it was never uploaded).  --min-sec / --max-sec: length window of the mix.
"""
import argparse, collections, datetime as dt, json, random, re, subprocess, sys, tempfile, time, zlib
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import facts, thumbs, render as R, clip_source as CS
from longform_facts import cached

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state" / "longform_sleep.json"
MIN_SEC, MAX_SEC = 3600, 5400
VOICES = ["bf_emma", "am_michael", "af_heart"]
GRADE = "eq=brightness=-0.14:saturation=0.8:contrast=1.02"
INTRO = "Get comfortable and relax. Here are {k} calm stories about the world around you. Close your eyes whenever you like."


SLEEP_DIR = ROOT / "scripts" / "sleep"
GAP = 1.4  # seconds of quiet after each line in a sleep episode
EP_WORDS = 6000  # a written episode under ~40 min (about 147 words a minute) is not worth a sleep upload
PART = 6  # lines per ffmpeg render: facts.build opens every clip at once, so a 30-line chapter in one call runs out of memory


HEADERS = ("order", "not_before", "title", "alt_title", "thumb_text", "thumb_subject", "intro", "intro_visual", "tags", "sources")


def load_episode(path):
    """Parse an episode file (format: module docstring). Paragraphs are split into lines of 1-2 sentences; each line
    takes the next search term of the `visuals:` line above it. "name" = the '# ' heading, "title" = the YouTube title."""
    ep, cur, field = {"id": path.stem, "name": "", "chapters": []}, None, None
    for raw in path.read_text(encoding="utf-8").splitlines():
        ln = raw.strip()
        if ln.startswith("## "):
            cur = {"title": ln[3:].strip(), "groups": []}; ep["chapters"].append(cur)
        elif cur is None:
            m = re.match(r"([a-z_]+):\s*(.*)$", ln)
            if ln.startswith("# "): ep["name"] = ln[2:].strip()
            elif m and m[1] in HEADERS: field = m[1]; ep[field] = m[2].strip()
            elif ln and field: ep[field] = f"{ep[field]}\n{ln}".strip()  # continuation line (sources list, long intro)
        elif ln.lower().startswith("visuals:"):
            cur["groups"].append(([v.strip() for v in ln.split(":", 1)[1].split(",") if v.strip()], []))
        elif ln:
            if not cur["groups"]: cur["groups"].append(([], []))
            cur["groups"][-1][1].append(ln)
    chapters = []
    for c in ep["chapters"]:
        lines, vis0 = [], next((v for v, _ in c["groups"] if v), ["calm night sky"])
        for vis, paras in c["groups"]:
            texts, buf = [], ""
            for x in (x for p in paras for x in re.split(r"(?<=[.!?])\s+", p) if x):  # pair short sentences: clips of 6-15 s
                buf = (buf + " " + x).strip()
                if len(buf) > 110:
                    texts.append(buf); buf = ""
            if buf:
                texts.append(buf)
            vis = vis or vis0
            lines += [{"text": t, "visual": vis[i % len(vis)]} for i, t in enumerate(texts)]
        if len(lines) < 2:
            continue
        chapters.append({"topic": "calm", "title": c["title"], "hook": c["title"].rstrip(".?!") + ".",
                         "hook_text": c["title"].upper(), "hook_visual": lines[0]["visual"], "lines": lines})
    ep["chapters"] = chapters
    return defaults(ep)


def defaults(ep):
    """Fill the optional header fields with neutral values and parse order / tags / sources."""
    name = ep["name"] or re.sub(r"^\d+-", "", ep["id"]).replace("-", " ").capitalize()
    ep["name"] = name
    try: ep["order"] = int(ep.get("order", 50))
    except ValueError: print(f"::warning::{ep['id']}: order is not a number"); ep["order"] = 50
    ep["title"] = ep.get("title") or f"{name} | {{length}} Documentary for Sleep"
    ep["alt_title"] = ep.get("alt_title") or ""
    ep["thumb_text"] = ep.get("thumb_text") or thumbs.short_text(name, 4).strip(" ,.:;")
    ep["thumb_subject"] = ep.get("thumb_subject") or ""
    ep["intro"] = " ".join((ep.get("intro") or f"{name}. A story told slowly, in {len(ep['chapters'])} chapters.").split())
    ep["intro_visual"] = ep.get("intro_visual") or (ep["chapters"][0]["hook_visual"] if ep["chapters"] else "calm night sky")
    ep["tags"] = [t.strip() for t in ep.get("tags", "").split(",") if t.strip()]
    ep["sources"] = [x.strip().lstrip("-* ").strip() for x in ep.get("sources", "").splitlines() if x.strip()]
    return ep


def length_word(sec):
    """Length for a title, from the real duration: "45 Minute", "1 Hour", "2 Hour". Rounded to 5 min below 55 min."""
    if sec < 55 * 60:
        return f"{round(sec / 300) * 5} Minute"
    half = round(sec / 1800) / 2
    return f"{half:g} Hour"


def episodes():
    """All usable episodes, lowest order first, then file name."""
    eps = [load_episode(p) for p in SLEEP_DIR.glob("*.md")]
    return sorted((e for e in eps if e["chapters"]), key=lambda e: (e["order"], e["id"]))


def used_episodes():
    return {m.get("episode") for m in (json.loads(STATE.read_text()).get("made", []) if STATE.exists() else [])} - {None}


def next_episode(today=None, test=False):
    """First unused episode that may go out today. test = ignore the date and the clips file (never uploaded)."""
    used, today = used_episodes(), str(today or dt.datetime.now(dt.timezone.utc).date())
    for e in episodes():
        if e["id"] in used: continue
        words = sum(len(l["text"].split()) for c in e["chapters"] for l in c["lines"])
        if words >= EP_WORDS:
            if test: return e
            if not (SLEEP_DIR / "clips" / f"{e['id']}.json").exists():
                print(f"::warning::sleep episode {e['id']} has no approved clips (scripts/sleep/clips), not uploaded"); continue
            if e.get("not_before", "") <= today: return e
            print(f"sleep: {e['id']} waits until {e['not_before']}"); return None
        print(f"::warning::sleep episode {e['id']} has only {words} words (< {EP_WORDS}), skipped")  # never stall the queue on it
    return None


class Clips:
    """Stands in for facts.pexels_clip while an episode renders, so the pictures a reviewer approved are the ones uploaded.
    scripts/sleep/clips/<episode>.json: {"pins": {"search term": ["px:1", "nasa:x", ...]}, "avoid": ["px:9", ...],
    "lines": {"start of a spoken line": ["nasa:x", ...]}, "clips": {"px:1": {"url": ..., "sec": 20, "by": ..., "page": ...}}}.
    lines: that line shows exactly these clips, cut by cut, in this order. For the places where the voice names one planet or moon,
    because the pins of a term are shared out by how often each was used, not by what is being said. Any other term with pins takes the least used pin (long enough
    for the cut first). If all its pins fail to download, a clip shown a moment ago comes back; a term without pins, or a failure
    right at the start, falls back to the stock search, which skips
    `avoid` and the clips this episode already showed. log = every cut's term and clip id.
    note: a sentence for the picture credit in the description. rights_ok_because, on a clip: see lint_rights in tools/sleep_lint.py.
    A NASA clip may also carry "frame": {} (how the picture is laid out: "crop" [x0, y0, x1, y1] as shares of the picture, "fit" pad or
    cover, "focus", "grow", see nasa_media.frame_picture, and "lift", a gamma over 1 for a dim picture that GRADE would turn black), so a
    planet on a black sky stays whole and visible; "concept": true (puts the
    "Artist's concept" plate on it); and "video": true with "start" and "sec" for an approved stretch of a NASA video.
    pd:<museum>-<object>-<crop> = a public domain picture from a museum's open access collection: laid out like a NASA still, with its
    collection, accession number, licence and object page on the clip; the description says that the pictures are historical art.
    An id "art:<name>" is a drawing of our own: "file" is its path in this repository (nothing is downloaded), "frame" as above, so
    one drawing can be shown whole and in parts under different ids."""
    WAIT_MAX = 900  # seconds

    def __init__(self, episode, tmp, search=None):
        p = SLEEP_DIR / "clips" / f"{episode}.json"
        d = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
        self.pins, self.clips, self.avoid = d.get("pins", {}), d.get("clips", {}), {tuple(x.split(":", 1)) for x in d.get("avoid", [])}
        self.dir = Path(tmp) / "clips"; self.dir.mkdir(exist_ok=True)
        self.search, self.n, self.shown, self.dead, self.log = search or facts.pexels_clip, 0, {}, set(), []
        self.lines, self.note, self.waited = d.get("lines", {}), d.get("note", ""), 0
        self.avoid = {(k, int(v)) if v.isdigit() else (k, v) for k, v in self.avoid}

    def place(self, chapters):
        """Gives every line that has its own clips its own search term, "line:<start>", with the term of the script as its fallback."""
        for l in (l for c in chapters for l in c["lines"]):
            for k in self.lines:
                if l["text"].startswith(k): self.pins["line:" + k] = self.lines[k] + [x for x in self.pins.get(l["visual"], []) if x not in self.lines[k]]; l["visual"] = "line:" + k; break
        return chapters

    def get(self, url):
        """One file. Pixabay answers 429 when one run asks for many clips, and any server can be busy: wait, do not lose an approved
        picture. All waiting of one render together ends at WAIT_MAX, so a server that stays down cannot eat the job's time limit."""
        for wait in (10, 30, 60, 0):
            t0 = time.monotonic()
            try: r = facts.requests.get(url, timeout=90)
            except facts.requests.RequestException:
                if not wait or self.waited + wait > self.WAIT_MAX: raise
            else:
                if getattr(r, "status_code", 200) not in (429, 500, 502, 503, 504) or not wait or self.waited + wait > self.WAIT_MAX: return r
            self.waited += wait + time.monotonic() - t0; time.sleep(wait)

    def fetch(self, cid):
        out = self.dir / (re.sub(r"\W", "_", cid) + ".mp4")
        if out.exists(): return out
        if cid.startswith("art:"):
            f = (ROOT / self.clips[cid]["file"]).resolve()
            if ROOT.resolve() / "assets" not in f.parents: raise RuntimeError(f"{f} is not under assets/")
            return self.still(cid, f.read_bytes(), out)
        content = self.download(cid)
        m = self.clips[cid]
        if m.get("video"):
            import nasa_media as N
            raw = out.with_suffix(".src.mp4"); raw.write_bytes(content)
            N.video_clip(raw, out, m["sec"], True, {"start": m.get("start", 0), "length": m["sec"], "focus": m.get("frame", {}).get("focus"),
                                                    "is_artist_concept": bool(m.get("concept"))})
            raw.unlink(missing_ok=True)
        elif cid.startswith(("nasa:", "pd:")): return self.still(cid, content, out)
        else:
            out.write_bytes(content)
        if facts._probe_ok(out): return out
        out.unlink(missing_ok=True); raise RuntimeError("not a playable video")

    def download(self, cid):
        url = self.clips[cid]["url"]; kept = self.dir / f"museum_{zlib.crc32(url.encode())}"  # several approved crops can come from one museum file
        if kept.exists(): return kept.read_bytes()
        for u in dict.fromkeys(url.replace("~large.", f"~{size}.") for size in ("large", "orig", "medium")):  # NASA has no ~large for smaller pictures
            r = self.get(u)
            if r.ok: break
        r.raise_for_status()
        if cid.startswith("pd:"): kept.write_bytes(r.content)
        return r.content

    def still(self, cid, data, out):
        """One picture as 20 s of video; build() adds the slow zoom."""
        m = self.clips[cid]
        jpg = out.with_suffix(".jpg"); jpg.write_bytes(data)
        from PIL import Image
        w = Image.open(jpg).width
        if w < 600: raise RuntimeError(f"only {w} px wide")
        fill = "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1,format=yuv420p"
        if "frame" in m:  # read and scaled once, then the frame repeats (under half the work of the line below)
            self.lay_out(jpg, m); how = ["-framerate", "30", "-i", str(jpg), "-vf", fill + ",loop=599:1", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "12", "-g", "600"]
        else: how = ["-loop", "1", "-t", "20", "-i", str(jpg), "-vf", fill, "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16"]
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *how, str(out)], check=True)
        if facts._probe_ok(out): return out
        out.unlink(missing_ok=True); raise RuntimeError("not a playable video")

    def lay_out(self, jpg, m):
        """Writes the picture back as one 1920x1080 frame, laid out as the pin file says and with the concept plate if it needs one."""
        import nasa_media as N
        from PIL import Image
        im = Image.open(jpg); f = m["frame"]
        if f.get("crop"):
            x0, y0, x1, y1 = f["crop"]; im = im.crop((round(x0 * im.width), round(y0 * im.height), round(x1 * im.width), round(y1 * im.height)))
        im = N.frame_picture(im, 1920, 1080, f, over=1.0)
        if f.get("lift"): im = im.point([round(255 * (v / 255) ** (1 / f["lift"])) for v in range(256)] * 3)
        if m.get("concept"):
            lab = N.label_layer(1920, 1080); im.paste(lab, (0, 0), lab)
        im.save(jpg, "JPEG", quality=95)

    def __call__(self, query, dur, tmp, used, *a, **k):
        self.n += 1
        ids = [c for c in self.pins.get(query, []) if c in self.clips and c not in self.dead]
        short = lambda c: 0 < self.clips[c].get("sec", 0) < dur
        if query.startswith("line:"):  # exactly the clips of this line, one per cut; the pins behind them only step in for a dead one
            own = [c for c in self.lines[query[5:]] if c in ids]; at = sum(x["q"] == query for x in self.log)
            if own: ids = own[at % len(own):] + own[:at % len(own)] + [c for c in ids if c not in own]
        for c in ids if query.startswith("line:") else sorted(ids, key=lambda c: (self.n - self.shown[c][1] < 4 if c in self.shown else False, short(c),
                                            self.shown.get(c, (0, 0))[0], self.shown.get(c, (0, 0))[1])):
            try: path = self.fetch(c)
            except Exception as e:
                print(f"::warning::pinned clip {c} failed ({str(e)[:100]})"); self.dead.add(c); continue
            self.shown[c] = (self.shown.get(c, (0, 0))[0] + 1, self.n)
            self.log.append({"q": query, "id": c, "sec": round(dur, 1), "how": "pinned"})
            m = self.clips[c]; CS.note(c, m.get("by"), m.get("page"), m.get("title")); return CS.register(path, c)  # ids for state/clips_<channel>.json
        old = sorted((v[1], c) for c, v in self.shown.items() if self.n - v[1] >= 4 and c not in self.dead and not short(c)) if self.pins.get(query) else []
        for _, c in old[:-4:-1]:  # every pin of this term failed: an approved picture from a moment ago, not a stock search nobody looked at
            try: path = self.fetch(c)
            except Exception: continue
            self.shown[c] = (self.shown[c][0] + 1, self.n)
            self.log.append({"q": query, "id": c, "sec": round(dur, 1), "how": "pinned again"})
            m = self.clips[c]; CS.note(c, m.get("by"), m.get("page"), m.get("title")); return CS.register(path, c)
        used |= self.avoid | {tuple(x["_u"]) for x in self.log if "_u" in x}
        before = set(used); path = self.search(query, dur, tmp, used, *a, **k)
        new = [u for u in used - before]
        self.log.append({"q": query, "id": ":".join(map(str, new[-1])) if path and new else None, "sec": round(dur, 1), "how": "searched",
                         **({"_u": new[-1]} if path and new else {})})
        print("clip searched:", query, "->", self.log[-1]["id"])
        return path

    def install(self):
        """facts.build takes its clips from here. With pins there are no automatic re-picks: a dark night
        sky was approved by eye, a second pick would replace it and shift every later cut away from the reviewed render.
        An episode without a pins file keeps the normal re-picks of near-black and repeated stock clips."""
        facts.pexels_clip = self
        if self.pins: CS.REPICK_BUDGET = 0
        return self

    def credit(self):
        ids = [x["id"] for x in self.log if x["id"]]
        stock = [n for k, n in (("px:", "Pexels"), ("pb:", "Pixabay")) if any(i.startswith(k) for i in ids)]
        by = sorted({self.clips[i].get("by", "") for i in ids if i.startswith("nasa:")} - {""})
        return "\n".join(([f"Stock video: {' and '.join(stock)}."] if stock else []) +
                         (["The drawn scenes were made for this video. We drew them; they are not photographs or ancient paintings." + (" " + self.note if self.note and not by else "")]
                          if any(i.startswith("art:") for i in ids) else []) +
                         (["Space images from NASA's image library. Some are artist's concepts, not photographs. " + (self.note + " " if self.note else "") + "No endorsement implied. "
                           "Credits: " + "; ".join(by) + "."] if by else []) + self.credit_museums(ids))

    def credit_museums(self, ids):
        """pd: = a public domain picture from a museum's open access collection. The film must say that old art is old art."""
        used = {self.clips[i]["page"]: self.clips[i] for i in ids if i.startswith("pd:")}
        if not used: return []
        by = [b for b, _ in collections.Counter(m["by"].split(" (")[0] for m in used.values() if m["by"] != "Unknown maker").most_common()]  # the full list is in the pin file
        return ["The pictures are historical art, not images of the day described: old paintings, prints, drawings, photographs and objects. " + (self.note + " " if self.note else "") +
                f"All are in the public domain, from the open access collections of {' and '.join(sorted({m['collection'] for m in used.values()}))}. By " + "; ".join(by[:14]) +
                (" and others." if len(by) > 14 else ".")]


def stamp_of(sec):
    """0:00, 5:07, 1:04:09 (YouTube wants hours split off above 59:59)."""
    sec = int(sec); h, m, s = sec // 3600, sec % 3600 // 60, sec % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def describe(ep, chapters, credit=""):
    """Description of a written episode: opening, chapters, sources, how it was made, footage credit."""
    src, tags = "\n".join(f"- {s}" for s in ep["sources"]), "#sleep #documentary"
    text = "\n\n".join(x for x in (
        ep["intro"], "Chapters:\n" + "\n".join(f"{stamp_of(s)} {h}" for s, h in chapters),
        "Sources and further reading:\n" + src if src else "",
        "The narration is an AI voice. The script was researched and checked before recording. Spotted a mistake? Tell us in the comments.") if x)
    room = 4500 - len((text + tags).encode()) - 4  # YouTube allows 5,000 bytes and upload_youtube.py adds an affiliate line: shorten the credits, never the chapters or sources
    if len(credit.encode()) > room: credit = credit.encode()[:max(room - 20, 0)].decode("utf-8", "ignore").rsplit(";", 1)[0] + " and others."
    return "\n\n".join(x for x in (text, credit, tags) if x)


def pool():
    load = lambda d: [json.loads(p.read_text(encoding="utf-8")) for p in sorted((ROOT / "scripts/facts" / d).glob("*.json"))]
    seen, out = set(), []
    for s in load("done") + load("parked"):
        if s.get("id") not in seen and s.get("lines"): seen.add(s.get("id")); out.append(s)
    return out


def chapter(sc):
    """Title card = the script's title (spoken as the chapter heading); the hook becomes the first line."""
    lines = [{"text": sc["hook"], "visual": facts.hook_visual(sc)}] + sc["lines"]
    return {"topic": sc.get("topic"), "title": sc["title"], "hook": sc["title"].rstrip(".?!") + ".",
            "hook_text": sc["title"].upper(), "hook_visual": facts.hook_visual(sc), "lines": lines}


def est(sc, tts, voice, gap=0.25):
    return sum(len(tts(x, voice)) / R.SR + gap for x in [sc["hook"]] + [l.get("say") or l["text"] for l in sc["lines"]])


def as_chapter(sc):
    return {k: v for k, v in sc.items() if k != "_ready"} if sc.get("_ready") else chapter(sc)


def parts_of(ch):
    """Split a chapter into render parts of <= PART lines: the first keeps the chapter title card, the rest are plain
    continuations (their first line is spoken as the 'hook' seg, with no card). Yields (script, hook_card)."""
    groups = [ch["lines"][i:i + PART] for i in range(0, len(ch["lines"]), PART)]
    if len(groups) > 1 and len(groups[-1]) < 2:
        last = groups.pop(); groups[-1] = groups[-1] + last  # not groups[-2] += groups.pop(): after the pop, -2 is one group too early
    yield dict(ch, lines=groups[0]), True
    for g in groups[1:]:
        yield {"topic": ch.get("topic"), "hook": g[0]["text"], "hook_visual": g[0]["visual"], "hook_text": "",
               "lines": g[1:]}, False


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="out"); ap.add_argument("--test", action="store_true")
    ap.add_argument("--episode", default="", help="id or its start, e.g. 002"); ap.add_argument("--mix", action="store_true")
    ap.add_argument("--unused", action="store_true", help="refuse an --episode that was uploaded before")
    ap.add_argument("--min-sec", type=float, default=MIN_SEC); ap.add_argument("--max-sec", type=float, default=MAX_SEC)
    a = ap.parse_args()
    try:
        import long_uploads
        if not a.test and not long_uploads.allowed("facts"):  # a 60+ min upload would be rejected: skip before a 1-hour render
            print("sleep: facts channel cannot upload > 15 min yet (state/long_uploads.json:", long_uploads.status("facts"), ") - skipping"); return
    except Exception as e: print("long upload status skipped:", str(e)[:200])
    from make_video import tts_factory
    if a.episode:
        ep = next((e for e in episodes() if e["id"].startswith(a.episode)), None)
        if not ep: sys.exit(f"no sleep episode starts with {a.episode!r}")
        if a.unused and ep["id"] in used_episodes(): sys.exit(f"{ep['id']} was uploaded before: not making a second upload of it")
    else: ep = None if a.mix else next_episode(test=a.test)
    if not ep and not a.mix:
        print("sleep: no unused episode is due - skipping (write a new one in scripts/sleep, or --mix)"); return
    # a written episode always gets the same seed and voice: the upload is the render that was reviewed
    seed = zlib.crc32(ep["id"].encode()) % 10**9 if ep else random.randrange(10**9)
    rng = random.Random(seed); voice = rng.choice(VOICES)
    tts = cached(tts_factory(0.85 if ep else 0.9))  # episodes: a touch slower, with a long breath after each line
    lo, hi = (0, 1e9) if a.test else (a.min_sec, a.max_sec)
    picked, t = [], 8.0
    strict = a.test or thumbs.strict_run()
    if ep and strict: thumbs.check_subject(ep["thumb_subject"], ep["thumb_text"])  # now, not after an hour of rendering
    if ep:  # whole, in order: its length was planned when it was written, EP_WORDS is its only floor
        chs = ep["chapters"][:2] if a.test else ep["chapters"]
        picked = [dict(c, _ready=True) for c in chs]
        t += sum(est(c, tts, voice, GAP) for c in picked); lo = 0
        print(f"sleep episode {ep['id']}: {len(picked)} chapters, ~{t / 60:.0f} min")
    else:
        scripts = pool(); rng.shuffle(scripts)  # different order every time
        for sc in scripts:
            d = est(chapter(sc), tts, voice)
            if t + d > hi: continue
            picked.append(sc); t += d
            if (a.test and len(picked) >= 2) or t >= hi - 60: break
    if t < lo:
        print(f"sleep compilation: only {t / 60:.0f} min from {len(pool())} done + parked facts scripts, need {lo / 60:.0f} - skipping"); return
    out = ROOT / a.out; out.mkdir(exist_ok=True); tmp = Path(tempfile.mkdtemp())
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M")
    kw = dict(badge=None, grade=GRADE, size=(1920, 1080), cta=False, captions=False, whoosh=False, gap=GAP if ep else 0.25, fast=True)  # fast: 1x zoompan, 10 s cuts, veryfast (backlog: renders took 1.5x realtime)
    if ep:
        clips = Clips(ep["id"], tmp).install(); clips.place(picked)
        # the episode's own opening: first sentence = title card, the rest over the same calm picture
        say = [x for x in re.split(r"(?<=[.!?])\s+", ep["intro"]) if x]
        intro = {"topic": "calm", "hook": say[0], "hook_text": ep["name"].upper(), "hook_visual": ep["intro_visual"],
                 "lines": [{"text": x, "visual": ep["intro_visual"]} for x in say[1:]]}
    else:
        intro = {"topic": "calm", "hook": INTRO.format(k=len(picked)), "hook_text": "FACTS TO FALL ASLEEP TO",
                 "hook_visual": "night sky stars", "lines": [{"text": "Let's begin.", "visual": "calm ocean waves night"}]}
    parts, chapters, t = [tmp / "intro.mp4"], [(0.0, "Intro")], 0.0
    t += facts.build(intro, voice, 0, parts[0], tts, seed, **kw)
    clean = getattr(facts, "LAST_FRAME", None)
    for i, sc in enumerate(picked):
        start, done = t, []
        for j, (part, card) in enumerate(parts_of(as_chapter(sc))):
            p = tmp / f"p{i}_{j}.mp4"
            try:
                t += facts.build(part, voice, i, p, tts, seed + 1000 * i + j + 1, hook_card=card, **kw); done.append(p)
            except Exception as e:  # one bad part never kills a 2-hour render
                print("part skipped:", sc.get("id") or sc["title"], j, str(e)[:150])
        if done:
            chapters.append((start, sc["title"])); parts += done
        print(f"chapter {i + 1}/{len(picked)} done, {t / 60:.1f} min so far", flush=True)
    lst = tmp / "list.txt"; lst.write_text("".join(f"file '{p}'\n" for p in parts))
    mp4, jpg = out / f"sleep-{stamp}.mp4", out / f"sleep-{stamp}.jpg"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                    "-movflags", "+faststart", str(mp4)], check=True)
    mins = round(t / 60)
    style = thumbs.try_subject(jpg, ep["thumb_subject"], ep["thumb_text"], tmp, strict=strict) if ep else None
    if not style:  # the old mix, or a live run without a subject
        style = thumbs.safe_make(jpg, ep["name"] if ep else "Facts to fall asleep to", "words_portrait", mp4, None, seed, tmp,
                                 thumb_text=ep["thumb_text"] if ep else f"{mins} MINUTES OF CALM", frame=clean)
    arms = {"voice": voice, "format": "longform_sleep", "lf_len": "sleep", "thumb_style": style or "words_portrait"}
    if ep:
        name = lambda x: x.replace("{length}", length_word(t))[:100]
        title, desc = name(ep["title"]), describe(ep, chapters, clips.credit())
        tags = ep["tags"] + ["documentary for sleep", "sleep documentary", "calm documentary"]
        arms["episode"] = ep["id"]
    else:
        title = f"{len(picked)} Fascinating Facts to Fall Asleep To ({mins} min)"
        desc = (f"{len(picked)} calm, true stories about everyday things, read slowly.\n\n"
                "Chapters:\n" + "\n".join(f"{stamp_of(s)} {h}" for s, h in chapters)
                + "\n\n" + (facts.credit() + "\n\n" if facts.credit() else "") + "#sleep #facts")
        tags = ["facts to fall asleep to", "sleep", "facts", "relaxing", "bedtime stories", "calm"]
    meta = {"file": mp4.name, "thumbnail": jpg.name, "title": title, "description": desc, "category": "Education",
            "seed": seed, "arms": arms, "duration": round(t, 1), "chapters": [[round(s, 1), h] for s, h in chapters], "tags": tags,
            "tiktok_caption": f"{title} #sleep #facts"}
    if ep:
        if ep["alt_title"]: meta["alt_title"] = name(ep["alt_title"])
        meta["clips"] = [{k: v for k, v in x.items() if k != "_u"} for x in clips.log]
        print(f"clips: {len(clips.log)} cuts, {sum(x['how'] == 'pinned' for x in clips.log)} pinned, "
              f"{sum(not x['id'] for x in clips.log)} without a clip")
    (out / f"sleep-{stamp}.json").write_text(json.dumps(meta, indent=2))
    if not a.test:
        st = json.loads(STATE.read_text()) if STATE.exists() else {"made": []}
        st["made"].append({"title": title, "minutes": mins, "episode": ep["id"] if ep else None,
                           "created": dt.datetime.now(dt.timezone.utc).isoformat()})
        STATE.write_text(json.dumps(st, indent=1))
    print(json.dumps({"video": str(mp4), "duration": meta["duration"], "chapters": len(chapters), "title": title}))


if __name__ == "__main__":
    main()
