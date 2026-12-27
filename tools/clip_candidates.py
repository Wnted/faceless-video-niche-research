"""Pick exact clips for scripts by looking at them. Runs in Actions (clip-candidates.yml); the stock sites are blocked elsewhere.

  sheets  python tools/clip_candidates.py sheets --kind shorts --ids 153,257 --out out
          For every spoken line: searches its visual (and visual2) on Pexels and Pixabay and draws the top 8 preview stills
          of each on a numbered sheet, <kind>-<id>-p1.jpg, with the spoken sentence above. candidates.json maps every
          number to its spec ("px:123"), page, creator, length and shape.
          A preview still can differ from the clip (pb:205 looks like Mars and shows Earth): after pinning, check a render's sheet.
  render  python tools/clip_candidates.py render --ids 153 [--pins pins.json] --out out
          Dry render of Shorts by id (no upload, no queue change): <id>.mp4, <id>-sheet.jpg and clips.json, the pick log.
  frames  python tools/clip_candidates.py frames --kind explained --ids 024 [--pins pins.json] --out out
          The real pinned clips, three frames each, cropped as the viewer sees them, under the spoken line: the check for long scripts,
          far cheaper than a render. frames.json lists pins that no longer download and lines without a clip.
  apply   python tools/clip_candidates.py apply --pins pins.json [--kind explained]     writes the pins into the scripts

kinds: shorts (scripts/<channel>), explained (scripts/longform_explained), sleep (scripts/sleep, one row per chapter visual).
pins.json: {"153": {"hook": ["px:1"], "lines": [["px:2", "pb:3"], ["px:4"], ...]}}  (see src/clip_source.py for the fields)
           explained: {"024": {"chapters": [[["pb:1"], [], ... one list per line], ... per chapter]}}, "text" in the same shape
           optional "text": [hook, line 1, ...] = the words the clips were picked for; pins are refused if the script changed since
Pexels allows 200 searches an hour, shared with the live renders, so this stops at --per-hour (150), waits up to --max-wait
minutes, then saves what it has. Searches are cached in --cache: run it again and only the missing ones are asked.
"""
import argparse, io, json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
TOP = 8
CACHE_DAYS = 14


def _src(d=None):
    sys.path.insert(0, str(Path(d) if d else ROOT / "src"))


# ---------- scripts -> rows ----------

def cuts(text, max_cut=2.4):
    """Most cuts facts.build can make in a spoken line (the hook usually needs fewer): how many clips to pin."""
    s = len(str(text).split()) * 0.42 + 0.5 * len(re.findall(r"\d[\d,.]*", str(text)))  # measured on 5 Shorts; numbers take longer
    return 1 if s <= 4.2 else min(3, max(2, int(-(-s // max_cut))))


def find(kind, id_, channel="facts"):
    base = {"shorts": ROOT / "scripts" / channel, "explained": ROOT / "scripts/longform_explained", "sleep": ROOT / "scripts/sleep"}[kind]
    if kind == "sleep": hit = sorted(base.glob(f"{id_}*.md"))
    else: hit = [p for d in ("queue", "parked", "done") for p in [base / d / f"{id_}.json"] if p.exists()]
    if not hit: raise SystemExit(f"no {kind} script {id_!r}")
    return hit[0]


def rows_of(kind, path):
    """(title, [{"where", "text", "queries", "cuts"}]) of a script; the same search twice in a row of lines is asked once."""
    if kind == "sleep":
        import longform_sleep
        ep = longform_sleep.load_episode(path); rows = []
        for i, c in enumerate(ep["chapters"], 1):
            seen = {}
            for l in c["lines"]: seen.setdefault(l["visual"], l["text"])
            rows += [{"where": f"ch{i} {c['title']}", "text": t, "queries": [q], "cuts": 1} for q, t in seen.items()]
        return ep["title"], rows
    sc = json.loads(path.read_text(encoding="utf-8"))
    qs = lambda l: list(dict.fromkeys(q for q in (l.get("visual"), l.get("visual2")) if q and q.strip()))
    if kind == "explained":
        rows = [{"where": f"ch{i} line {j}", "text": l["text"], "queries": qs(l), "cuts": cuts(l["text"])}
                for i, c in enumerate(sc["chapters"], 1) for j, l in enumerate(c["lines"], 1)]
    else:
        rows = [{"where": "HOOK", "text": sc["hook"], "queries": [sc.get("hook_visual") or sc["lines"][0]["visual"]], "cuts": cuts(sc["hook"])}]
        rows += [{"where": f"line {j}", "text": l["text"], "queries": qs(l), "cuts": cuts(l["text"])} for j, l in enumerate(sc["lines"], 1)]
    return sc["title"], rows


# ---------- searching ----------

def has_key(prov): return bool(os.environ.get({"px": "PEXELS_API_KEY", "pb": "PIXABAY_API_KEY"}[prov]))


class Limit(Exception):
    """The hourly Pexels allowance is used up and waiting longer is not allowed."""


class Search:
    def __init__(self, cache, per_hour=150, max_wait=70, get=requests.get, now=time.time, sleep=time.sleep):
        self.path = Path(cache); self.per_hour, self.wait_left, self.get, self.now, self.sleep = per_hour, max_wait * 60, get, now, sleep
        try: d = json.loads(self.path.read_text())
        except Exception: d = {}
        self.calls = [t for t in d.get("calls", []) if t > now() - 3600]
        self.q = {k: v for k, v in d.get("q", {}).items() if v["at"] > now() - CACHE_DAYS * 86400}
        self.asked = 0

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps({"calls": self.calls, "q": self.q}))

    def _pause(self, sec):
        if sec > self.wait_left: self.save(); raise Limit()
        self.save(); print(f"Pexels hourly limit: waiting {sec / 60:.0f} min", flush=True)
        self.wait_left -= sec; self.sleep(sec)

    def _ask(self, prov, query, landscape):
        if prov == "px":
            for _ in range(12):
                self.calls = [t for t in self.calls if t > self.now() - 3600]
                if len(self.calls) >= self.per_hour: self._pause(self.calls[0] + 3605 - self.now()); continue
                self.calls.append(self.now())
                r = self.get("https://api.pexels.com/videos/search", headers={"Authorization": os.environ["PEXELS_API_KEY"]}, timeout=30,
                             params={"query": query, "orientation": "landscape" if landscape else "portrait", "size": "medium", "per_page": 30})
                if r.status_code == 429: self._pause(600); continue
                r.raise_for_status(); return [px_item(v) for v in r.json().get("videos", [])]
            raise Limit()
        for _ in range(4):
            r = self.get("https://pixabay.com/api/videos/", timeout=30, params={"key": os.environ["PIXABAY_API_KEY"], "q": query[:100], "per_page": 30, "safesearch": "true"})
            if r.status_code != 429: break
            self.sleep(60)
        if not r.ok: raise RuntimeError(f"Pixabay HTTP {r.status_code}")  # not raise_for_status: its message holds the key
        self.sleep(0.7)
        return [pb_item(h) for h in r.json().get("hits", [])]

    def top(self, prov, query, landscape):
        """Top results as small dicts, without clips a search may not use (banned, tagged AI, green screen). [] when the provider has no key."""
        import clip_source as CS
        if not has_key(prov): return []
        k = f"v2|{prov}|{'land' if landscape else 'port'}|{query.strip().lower()}"
        if k not in self.q:
            self.q[k] = {"at": self.now(), "items": self._ask(prov, query, landscape)}; self.asked += 1
            if self.asked % 10 == 0: self.save()
        ban = CS.bans(); its = self.q[k]["items"]
        if prov == "pb":  # same order as facts._pixabay: clips tagged with the query's words first
            words = {w for w in query.lower().split() if len(w) > 2}
            its = sorted(its, key=lambda i: -len(words & {w for t in i["title"].lower().split(",") for w in t.split()}))
        return [i for i in its if i["spec"] not in ban and not i["unfit"] and i["duration"] >= 3][:TOP]


def px_item(v):
    import clip_source as CS
    t = CS.slug_title(v.get("url"))
    return {"spec": f"px:{v['id']}", "title": t, "url": v.get("url", ""), "creator": (v.get("user") or {}).get("name", ""), "duration": v.get("duration", 0),
            "w": v.get("width", 0), "h": v.get("height", 0), "thumb": v.get("image", ""), "unfit": CS.unfit(t)}


def pb_item(h):
    import clip_source as CS
    v = h["videos"].get("medium") or next(iter(h["videos"].values()))
    return {"spec": f"pb:{h['id']}", "title": h.get("tags", ""), "url": h.get("pageURL", ""), "creator": h.get("user", ""), "duration": h.get("duration", 0),
            "w": v.get("width", 0), "h": v.get("height", 0), "thumb": v.get("thumbnail", ""), "unfit": CS.unfit(h.get("tags"), h.get("isAiGenerated"))}


# ---------- sheets ----------

def font(size, bold=False):
    try: return ImageFont.truetype(str(ROOT / "assets/fonts" / ("Inter-Black.otf" if bold else "Inter-Bold.otf")), size)
    except Exception: return ImageFont.load_default(size)


def still(url, get=requests.get, sleep=time.sleep, tries=7):
    """One preview still. The preview servers refuse for a while after some hundred quick downloads (24 Dec 2026: the second half of two
    scripts came out as "no still"), so a refusal (429, 403, 5xx) is waited out: 5 s, 10 s, ... 60 s."""
    if not url: return None
    for n in range(tries):
        try:
            r = get(url, timeout=30, **({"params": {"auto": "compress", "w": 400}} if "pexels.com" in url and "?" not in url else {}))
            if r.ok: return Image.open(io.BytesIO(r.content)).convert("RGB")
            if r.status_code not in (403, 429) and r.status_code < 500: return None
            why = r.status_code
        except Exception as e:
            why = type(e).__name__
        if n + 1 < tries: sleep(min(60, 5 * 2 ** n))
    print(f"no still after {tries} tries ({why}): {url}", flush=True)
    return None


def draw(out, title, rows, landscape, fetch=still):
    """rows = [{"where","text","cuts","strips":[{"query","prov","items"}]}] -> pages of numbered stills. Adds "luma" to items."""
    import clip_source as CS
    W, cw, ch_ = 1600, 196, 200
    f, fb, fs = font(17), font(19, True), font(13); probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    def wrap(t):
        o, c = [], ""
        for w in t.split():
            if probe.textlength(f"{c} {w}", font=f) > W - 30: o.append(c); c = w
            else: c = f"{c} {w}".strip()
        return (o + [c])[:3]
    pics = {}
    with ThreadPoolExecutor(8) as ex:
        urls = list(dict.fromkeys(i["thumb"] for r in rows for s in r["strips"] for i in s["items"]))
        pics = dict(zip(urls, ex.map(fetch, urls)))
    for t in pics.values():
        if t: t.thumbnail((cw, ch_))
    def tall(s): return max([pics[i["thumb"]].height for i in s["items"] if pics[i["thumb"]]] + [60])
    def height(r): return 34 + 22 * len(wrap(r["text"])) + sum(22 + (tall(s) + 40 if s["items"] else 4) for s in r["strips"]) + 14
    pages, cur, y = [], [], 50
    for r in rows:
        if cur and y + height(r) > 2100: pages.append((cur, y)); cur, y = [], 50
        cur.append(r); y += height(r)
    if cur: pages.append((cur, y))
    names = []
    for pi, (rs, h) in enumerate(pages, 1):
        im = Image.new("RGB", (W, h + 10), (22, 22, 26)); d = ImageDraw.Draw(im)
        d.text((14, 12), f"{title}   page {pi}/{len(pages)}", font=font(22, True), fill=(255, 255, 255)); y = 50
        for r in rs:
            d.line((0, y, W, y), fill=(90, 90, 100)); y += 8
            d.text((14, y), f"{r['where']}   (pin up to {r['cuts']})", font=fb, fill=(255, 214, 0)); y += 26
            for ln in wrap(r["text"]): d.text((14, y), ln, font=f, fill=(255, 255, 255)); y += 22
            for s in r["strips"]:
                d.text((14, y), f"{'Pexels' if s['prov'] == 'px' else 'Pixabay'}: {s['query']}" + ("" if s["items"] else s.get("why", "   no results")), font=font(15), fill=(150, 190, 255)); y += 22
                if not s["items"]: y += 4; continue
                ch_ = tall(s)
                for i, it in enumerate(s["items"]):
                    x = 6 + i * (cw + 3); t = pics[it["thumb"]]
                    if t:
                        cx, cy = min(t.width, t.height * (16 / 9 if landscape else 9 / 16)) / 2, min(t.height, t.width * (9 / 16 if landscape else 16 / 9)) / 2
                        seen = t.convert("L").crop((int(t.width / 2 - cx), int(t.height / 2 - cy), int(t.width / 2 + cx), int(t.height / 2 + cy)))
                        a = np.asarray(seen, np.float32); it["luma"], it["peak"] = round(float(a.mean()), 1), round(float(np.percentile(a, 97)), 1)
                        ox, oy = x + (cw - t.width) // 2, y + (ch_ - t.height) // 2; im.paste(t, (ox, oy))
                        if not landscape and t.width > t.height:  # what is left of a wide clip in a Short
                            m = t.height * 9 / 16 / 2; mid = ox + t.width / 2
                            for xx in (mid - m, mid + m): d.line((xx, oy, xx, oy + t.height), fill=(255, 0, 90), width=2)
                    else: d.text((x + 60, y + 40), "no still", font=fs, fill=(200, 90, 90))
                    d.rectangle((x, y, x + 44, y + 24), fill=(0, 0, 0)); d.text((x + 4, y + 2), str(it["n"]), font=fb, fill=(255, 255, 0))
                    d.text((x + 2, y + ch_ + 2), f"{it['spec']}  {it['duration']}s" + ("  DARK" if "luma" in it and CS.dark(it["luma"], it["peak"]) else ""), font=fs, fill=(210, 210, 210))
                    d.text((x + 2, y + ch_ + 18), it["title"][:28], font=fs, fill=(140, 140, 150))
                y += ch_ + 40
            y += 6
        p = Path(f"{out}-p{pi}.jpg"); im.save(p, quality=80); names.append(p.name)
    return names


def sheets(a, search=None, fetch=still):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True); search = search or Search(a.cache, a.per_hour, a.max_wait)
    land = a.kind != "shorts"; done, missing, stop = {}, [], False
    for id_ in a.ids:
        path = find(a.kind, id_, a.channel); title, rows = rows_of(a.kind, path); n, seen = 0, {}
        for r in rows:
            r["strips"] = []
            for q in r["queries"]:
                if q.lower() in seen: r["strips"].append({"query": q, "prov": "px", "items": [], "why": f"   same search as {seen[q.lower()]} above"}); continue
                seen[q.lower()] = r["where"]
                for prov in ("px", "pb"):
                    try: items = [] if stop and prov == "px" else [dict(i) for i in search.top(prov, q, land)]
                    except Limit: stop, items = True, []
                    except Exception as e: print(f"{prov} {q!r} failed: {type(e).__name__}"); items = []; missing.append([id_, prov, q])
                    if stop and prov == "px": missing.append([id_, prov, q])
                    for it in items: n += 1; it["n"] = n
                    r["strips"].append({"query": q, "prov": prov, "items": items, **({} if has_key(prov) else {"why": "   not searched: this repo has no key for it"})})
        names = draw(out / f"{a.kind}-{path.stem}", f"{path.stem}  {title}", rows, land, fetch)
        done[path.stem] = {"kind": a.kind, "title": title, "sheets": names, "rows": rows}
        print(f"{a.kind} {path.stem}: {len(rows)} lines, {n} candidates, {len(names)} sheet(s)", flush=True)
        (out / "candidates.json").write_text(json.dumps({"scripts": done, "missing": missing}, indent=1, ensure_ascii=False), encoding="utf-8")
        search.save()
    for prov, name in (("px", "Pexels"), ("pb", "Pixabay")):
        if not has_key(prov): print(f"::warning::{name} was not searched: no API key")
    print(f"searches asked: {search.asked}, missing: {len(missing)}" + (" - run again to finish (cached searches are not asked twice)" if missing else ""))
    return done, missing


# ---------- pins ----------

def with_pins(sc, pins):
    """Script with a pins.json entry applied. Refuses a wrong number of lines or a string that is not a spec."""
    import clip_source as CS
    sc = json.loads(json.dumps(sc)); ln = pins.get("lines", [])
    if "chapters" in sc:  # long explained script: {"chapters": [[["pb:1"], ... lines], ... chapters]}, "text" the same shape
        ch = pins.get("chapters", [])
        if [len(c) for c in ch] != [len(c["lines"]) for c in sc["chapters"]]: raise SystemExit(f"{sc['id']}: the pins do not have the chapters and lines of the script")
        if pins.get("text") and pins["text"] != [[l["text"] for l in c["lines"]] for c in sc["chapters"]]:
            raise SystemExit(f"{sc['id']}: the script was reworded after these clips were picked, pick them again")
        for l, x in ((l, x) for c, xs in zip(sc["chapters"], ch) for l, x in zip(c["lines"], xs)):
            if CS.specs(x) != list(x): raise SystemExit(f"{sc['id']}: not a clip spec in {x}")
            if x: l["clips"] = x
        return sc
    if len(ln) > len(sc["lines"]): raise SystemExit(f"{sc['id']}: pins for {len(ln)} lines, the script has {len(sc['lines'])}")
    spoken = [sc["hook"]] + [l["text"] for l in sc["lines"]]
    if pins.get("text") and pins["text"] != spoken: raise SystemExit(f"{sc['id']}: the script was reworded after these clips were picked, pick them again")
    for x in [pins.get("hook", [])] + ln:
        if CS.specs(x) != list(x): raise SystemExit(f"{sc['id']}: not a clip spec in {x}")
    if pins.get("hook"): sc["hook_clips"] = pins["hook"]
    for l, p in zip(sc["lines"], ln):
        if p: l["clips"] = p
    return sc


def apply(a):
    for id_, p in json.loads(Path(a.pins).read_text()).items():
        path = find(a.kind, id_, a.channel)
        path.write_text(json.dumps(with_pins(json.loads(path.read_text(encoding="utf-8")), p), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print("pinned", path.relative_to(ROOT))


def frames(a, resolve=None):
    """Contact sheets of the clips that ARE pinned: what the viewer sees at 10, 50 and 90 % of the first seconds of each."""
    import subprocess, tempfile
    import clip_source as CS
    resolve = resolve or CS.resolve; pins = json.loads(Path(a.pins).read_text()) if a.pins else {}; land = a.kind != "shorts"
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True); res = {}; w, h = (320, 180) if land else (180, 320)
    for id_ in a.ids:
        sc = json.loads(find(a.kind, id_, a.channel).read_text(encoding="utf-8")); sc = with_pins(sc, pins[id_]) if pins.get(id_) else sc
        lines = ([(f"ch{i} line {j}", l) for i, c in enumerate(sc["chapters"], 1) for j, l in enumerate(c["lines"], 1)] if "chapters" in sc
                 else [("HOOK", {"text": sc["hook"], "clips": sc.get("hook_clips")})] + [(f"line {j}", l) for j, l in enumerate(sc["lines"], 1)])
        pages, dead = [], []
        CS.CONTEXT["script"] = sc
        with tempfile.TemporaryDirectory() as tmp:
            for where, l in lines:
                row = Image.new("RGB", (9 * (w + 4), h + 48), (22, 22, 26)); d = ImageDraw.Draw(row); clips = l.get("clips") or []
                d.text((8, 4), f"{where}: {l['text']}"[:170], font=font(17), fill=(255, 255, 255))
                if not clips: d.text((8, 40), "NO CLIP PICKED", font=font(24, True), fill=(255, 90, 90))
                for k, spec in enumerate(clips[:3]):
                    x = k * 3 * (w + 4); v = resolve(spec, 4, Path(tmp), land); d.text((x + 8, 26), spec, font=font(14), fill=(255, 214, 0)); got = 0
                    for n, t in enumerate((0.4, 2.0, 3.6) if v else ()):
                        f = Path(tmp) / "f.jpg"; f.unlink(missing_ok=True)
                        subprocess.run(["ffmpeg", "-v", "error", "-y", "-stream_loop", "-1", "-ss", str(t), "-i", str(v), "-frames:v", "1", "-vf",
                                        f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}", str(f)], check=False)
                        if f.exists(): row.paste(Image.open(f), (x + n * (w + 4), 46)); got += 1
                    if not got: dead.append([where, spec]); d.text((x + 8, 60), "DOES NOT LOAD", font=font(24, True), fill=(255, 90, 90))
                    if v and Path(v).parent == Path(tmp): Path(v).unlink(missing_ok=True)
                pages.append(row)
        names, per = [], 9 if land else 5
        for p in range(0, len(pages), per):
            rs = pages[p:p + per]; im = Image.new("RGB", (rs[0].width, sum(r.height for r in rs))); y = 0
            for r in rs: im.paste(r, (0, y)); y += r.height
            n = out / f"{a.kind}-{id_}-frames{p // per + 1}.jpg"; im.save(n, quality=82); names.append(n.name)
        res[id_] = {"sheets": names, "dead": dead, "empty": [wh for wh, l in lines if not l.get("clips")]}; print(a.kind, id_, res[id_], flush=True)
        (out / "frames.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    return res


def render(a):
    """Dry render by id. --src renders with another checkout's code (to compare render times)."""
    import facts
    from make_video import tts_factory
    pins = json.loads(Path(a.pins).read_text()) if a.pins else {}
    out = Path(a.out).resolve(); out.mkdir(parents=True, exist_ok=True); tts = tts_factory(1.05); res = {}
    os.environ["CLIP_CHANNEL"] = a.log
    tts("Warm up the voice model.", "am_michael")
    for id_ in a.ids:
        sc = json.loads(find("shorts", id_, a.channel).read_text(encoding="utf-8"))
        if pins.get(id_): sc = with_pins(sc, pins[id_])
        t0 = time.time(); d = facts.build(sc, "am_michael", 0, out / f"{id_}.mp4", tts, 1234, badge=None, cta=False)
        res[id_] = {"video_s": round(d, 1), "render_s": round(time.time() - t0, 1)}; print("rendered", id_, res[id_], flush=True)
        if hasattr(facts, "LAST_CLIPS"):
            want = {s for x in [sc.get("hook_clips", [])] + [l.get("clips", []) for l in sc["lines"]] for s in x}
            got = [r["spec"] for r in facts.LAST_CLIPS]; res[id_].update(pinned=sorted(want), shown=got, only_pins=set(got) <= want, clips=facts.LAST_CLIPS)
    (out / "clips.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["sheets", "frames", "render", "apply"]); ap.add_argument("--kind", choices=["shorts", "explained", "sleep"], default="shorts")
    ap.add_argument("--channel", default="facts"); ap.add_argument("--ids", default="", type=lambda s: [x.strip() for x in s.split(",") if x.strip()])
    ap.add_argument("--out", default="out"); ap.add_argument("--cache", default=".cache/clips/searches.json"); ap.add_argument("--pins", default="")
    ap.add_argument("--per-hour", type=int, default=150); ap.add_argument("--max-wait", type=float, default=70)
    ap.add_argument("--log", default="dryrun", help="render: log to state/clips_<this>.json, not to the live channel's log"); ap.add_argument("--src", default="")
    a = ap.parse_args(); _src(a.src)
    if a.mode != "apply" and not a.ids: raise SystemExit("--ids is empty")
    {"sheets": sheets, "frames": frames, "render": render, "apply": apply}[a.mode](a)


if __name__ == "__main__":
    main()
