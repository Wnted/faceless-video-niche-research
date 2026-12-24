"""Review material for the sleep long-forms, so a person (or another agent) can look at every picture before upload.

python src/sleep_review.py candidates 002-how-stars-live-and-die --out out
    Per search term of the episode: preview stills from Pexels, Pixabay and the NASA image library on numbered sheets
    (cand-NN.jpg) + candidates.json. --only "=term;term" searches those terms instead, stock clips only. Approved picks go to scripts/sleep/clips/<episode>.json (see longform_sleep.Clips).
python src/sleep_review.py candidates 003 --only "@met:roman oil lamp;com:Alma-Tadema baths" --out out
    Public domain museum pictures for those searches (src/museum_media.py) on museum-NN.jpg, rights and sources in candidates.json.
python src/sleep_review.py candidates 002-how-stars-live-and-die --only pins --out out
    The clips already pinned for the episode: downloads each one the way the render does and puts its frame on pins-NN.jpg,
    with the search terms it stands for; lists the pins that no longer download. Shows every clip, the 20 s contact sheet does not.
python src/sleep_review.py review out/sleep-X.mp4
    From a finished render: contact-NN.jpg (one frame every 20 s, timestamped), a 720p copy small enough for a GitHub
    release (sleep-X-720p.mp4) and review.json (duration, loudness per chapter and its spread, moments that flash).
Both pins and review name every stretch where the brightness jumps up and down (lightning, strobing): nothing may flash in a dark bedroom.
Stdlib + requests + Pillow + ffmpeg. No state, no upload."""
import argparse, io, json, math, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont, ImageOps

sys.path.insert(0, str(Path(__file__).parent))
import clip_source as CS
ROOT = Path(__file__).resolve().parent.parent
STEP = 20  # seconds between contact-sheet frames


def _font(n): return ImageFont.load_default(n)


def hms(sec):
    sec = int(sec); return f"{sec // 3600}:{sec % 3600 // 60:02d}:{sec % 60:02d}"


def flash_times(lum, fps):
    """[(second, swings)] where the mean brightness (0-255) turns up and down again 3 times or more within 3 s, each swing
    15 levels or more and done within half a second. One cut is one swing, a lightning clip is many."""
    turns, way, last = [], 0, 0  # way: +1 = the last swing went up; last = when, a swing is measured from there on
    for i, v in enumerate(lum):
        w = lum[max(last, i - round(fps / 2)):i + 1]
        if way < 1 and v - min(w) >= 15: way = 1
        elif way > -1 and max(w) - v >= 15: way = -1
        else: continue
        turns.append(i / fps); last = i
    out = []
    for t in turns:
        n = sum(t <= x < t + 3 for x in turns)
        if n >= 3 and (not out or t - out[-1][0] >= 3): out.append((round(t, 1), n))
    return out


def flashes(path, fps=15):
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-an", "-vf", f"fps={fps},scale=32:18,format=gray", "-f", "rawvideo", "-"],
                       capture_output=True).stdout
    return flash_times([sum(r[i:i + 576]) / 576 for i in range(0, len(r) - 575, 576)], fps)


# ------------------------------------------------------------------ candidates
def pexels(q, n):
    key = os.environ.get("PEXELS_API_KEY")
    if not key: return []
    r = requests.get("https://api.pexels.com/videos/search", headers={"Authorization": key}, timeout=20,
                     params={"query": q, "orientation": "landscape", "size": "medium", "per_page": n})
    r.raise_for_status(); out = []
    for v in r.json().get("videos", []):
        fs = sorted((f for f in v["video_files"] if f.get("width") and f["width"] > (f.get("height") or 0)),
                    key=lambda f: abs(f["width"] - 1920))
        if fs: out.append({"id": f"px:{v['id']}", "url": fs[0]["link"], "sec": v["duration"], "thumb": v["image"], "page": v["url"],
                           "by": (v.get("user") or {}).get("name", "")})
    return out


def pixabay(q, n):
    key = os.environ.get("PIXABAY_API_KEY")
    if not key: return []
    for wait in (30, 40, 0):  # 429 = over 100 requests a minute: a term without its row on the sheet looks like "no such clip"
        r = requests.get("https://pixabay.com/api/videos/", timeout=20, params={"key": key, "q": q[:100], "per_page": 3 * n, "safesearch": "true"})
        if r.status_code != 429: break
        time.sleep(wait)
    r.raise_for_status(); out = []
    for h in [h for h in r.json().get("hits", []) if not CS.unfit(h.get("tags"), h.get("isAiGenerated"))][:n]:  # AI-made, drawn and green-screen clips never reach a sheet
        v = h["videos"].get("medium") or {}
        if v.get("url"): out.append({"id": f"pb:{h['id']}", "url": v["url"], "sec": h.get("duration", 0), "thumb": v.get("thumbnail", ""),
                                     "page": h.get("pageURL", ""), "by": h.get("user", ""), "tags": h.get("tags", "")})
    return out


def nasa(q, n):
    r = requests.get("https://images-api.nasa.gov/search", timeout=20, params={"q": q, "media_type": "image", "page_size": n})
    r.raise_for_status(); out = []
    for it in r.json().get("collection", {}).get("items", [])[:n]:
        d, links = it["data"][0], it.get("links") or []
        th = next((l["href"] for l in links if l.get("rel") == "preview"), "")
        if th: out.append({"id": f"nasa:{d['nasa_id']}", "url": re.sub(r"~(thumb|small|medium)\.jpg", "~large.jpg", th), "sec": 0,
                           "thumb": th, "page": f"https://images.nasa.gov/details/{d['nasa_id']}", "title": d.get("title", ""),
                           "by": d.get("secondary_creator") or d.get("photographer") or d.get("center", ""),
                           "text": (d.get("description") or "")[:1200]})
    return out


def candidates(episode, out, n=10, only=""):
    import longform_sleep as L
    ep = L.load_episode(next(L.SLEEP_DIR.glob(f"{episode}*.md")))
    qs = [ep["intro_visual"]] + [l["visual"] for c in ep["chapters"] for l in c["lines"]]
    if only.startswith("="): qs, n = [q.strip() for q in only[1:].split(";") if q.strip()], 2 * n  # explicit terms, in the episode or not: twice the stock clips, no NASA
    qs = [q for q in dict.fromkeys(qs) if not only or only[0] == "=" or re.search(only, q)]
    out.mkdir(parents=True, exist_ok=True); res = {}
    for q in qs:
        res[q] = []
        for fn in (pexels, pixabay) if only.startswith("=") else (pexels, pixabay, nasa):
            if fn is pixabay: time.sleep(0.7)  # 100 requests a minute
            try: res[q] += fn(q, n)
            except Exception as e: print(f"{fn.__name__} failed for {q!r}: {type(e).__name__} {str(e)[:80].split('key=')[0]}", flush=True)
    (out / "candidates.json").write_text(json.dumps(res, indent=1))
    tw, th_, per, cols = 160, 90, 8, 10

    def load(c):
        for wait in (3, 15, 45, 0):  # the picture server also limits: a sheet of empty boxes cannot be reviewed
            try: return Image.open(io.BytesIO(requests.get(c["thumb"], timeout=30).content)).convert("RGB")
            except Exception as e: err = type(e).__name__; time.sleep(wait)
        print("no still for", c["id"], err, flush=True)
    for s in range(0, len(qs), per):
        rows = []
        for q in qs[s:s + per]:
            for src, name in (("px", "Pexels"), ("pb", "Pixabay"), ("nasa", "NASA")):
                cs = [c for c in res[q] if c["id"].startswith(src + ":")]
                rows += [(f"{q}  [{name}]", cs[i:i + cols]) for i in range(0, len(cs), cols)]
        if not rows: continue
        im = Image.new("RGB", (tw * cols, len(rows) * (th_ + 34)), (30, 30, 30)); d = ImageDraw.Draw(im)
        for r, (q, cs) in enumerate(rows):
            y = r * (th_ + 34); d.text((4, y), q, fill=(255, 220, 0), font=_font(14))
            with ThreadPoolExecutor(8) as ex:
                for i, (c, p) in enumerate(zip(cs, ex.map(load, cs))):
                    if p: im.paste(ImageOps.fit(p, (tw - 2, th_)), (i * tw, y + 17))
                    d.text((i * tw + 3, y + 17 + th_), f"{c['id'][:22]} {c['sec'] or ''}", fill=(200, 255, 200), font=_font(11))
        im.save(out / f"cand-{s // per:02d}.jpg", quality=80)
    print(len(qs), "search terms,", sum(map(len, res.values())), "candidates")


def museum(specs, out, n=18):
    """--only "@met:roman oil lamp;com:Alma-Tadema baths": public domain pictures (museum_media.py), 24 to a sheet with title, maker and date."""
    import museum_media as M
    out.mkdir(parents=True, exist_ok=True); res = {}
    for q in specs:
        try: res[q] = M.search(q, n)
        except Exception as e: res[q] = []; print(f"{q!r} failed: {type(e).__name__} {str(e)[:120]}", flush=True)
    (out / "candidates.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    uniq = list({c["id"]: (c, q) for q, cs in reversed(res.items()) for c in reversed(cs)}.values())[::-1]; tw, th, cols, per = 330, 230, 6, 30

    def load(cq):
        c = cq[0]
        for wait in (3, 15, 45, 0):
            try:
                r = requests.get(c["thumb"], timeout=60, headers=M.HEAD); r.raise_for_status(); return Image.open(io.BytesIO(r.content)).convert("RGB")
            except Exception as e: err = str(e)[:80]; time.sleep(wait)
        print("no still for", c["id"], err, flush=True)
    for s in range(0, len(uniq), per):
        part = uniq[s:s + per]; im = Image.new("RGB", (tw * cols, math.ceil(len(part) / cols) * (th + 46)), (60, 60, 60)); d = ImageDraw.Draw(im)
        with ThreadPoolExecutor(3) as ex:
            for i, ((c, q), p) in enumerate(zip(part, ex.map(load, part))):
                x, y = i % cols * tw, i // cols * (th + 46)
                if p: p.thumbnail((tw - 4, th)); im.paste(p, (x + (tw - p.width) // 2, y))
                d.text((x + 3, y + th + 1), f"{c['id']}  {c['date'][:26]}", fill=(200, 255, 200), font=_font(13))
                d.text((x + 3, y + th + 15), c["title"][:50], fill=(255, 220, 0), font=_font(12))
                d.text((x + 3, y + th + 29), c["by"][:50], fill=(220, 220, 220), font=_font(12))
        im.save(out / f"museum-{s // per:02d}.jpg", quality=82)
    print(len(specs), "searches,", len(uniq), "pictures")


def pins(episode, out):
    import tempfile, longform_sleep as L
    ep = L.load_episode(next(L.SLEEP_DIR.glob(f"{episode}*.md"))); c = L.Clips(ep["id"], tempfile.mkdtemp())
    terms = {i: [q for q, ids in c.pins.items() if i in ids] for i in c.clips}
    ids = [i for i in dict.fromkeys(i for v in c.pins.values() for i in v)]; tw, th, cols, per = 320, 180, 6, 60; bad, flash = {}, {}

    def load(i):
        try:
            f = flashes(c.fetch(i)) if c.clips[i].get("sec") and not i.startswith("nasa:") else []
            if f: flash[i] = f
            r = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", "3", "-i", str(c.fetch(i)), "-frames:v", "1", "-vf",
                                f"scale={tw}:{th}:force_original_aspect_ratio=increase,crop={tw}:{th}", "-f", "image2pipe", "-c:v", "png", "-"],
                               capture_output=True, check=True).stdout
            return Image.open(io.BytesIO(r)).convert("RGB")
        except Exception as e: bad[i] = f"{type(e).__name__} {str(e)[:100]}"
    out.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as ex: ims = list(ex.map(load, ids))
    for s in range(0, len(ids), per):
        n = min(per, len(ids) - s); im = Image.new("RGB", (tw * cols, math.ceil(n / cols) * (th + 34)), (20, 20, 20)); d = ImageDraw.Draw(im)
        for k in range(n):
            i, x, y = ids[s + k], k % cols * tw, k // cols * (th + 34)
            if ims[s + k]: im.paste(ims[s + k], (x, y))
            d.text((x + 3, y + th + 1), i.replace("GSFC_20171208_Archive_", "GSFC ")[:44], fill=(200, 255, 200), font=_font(12))
            d.text((x + 3, y + th + 16), ", ".join(terms[i])[:52], fill=(255, 220, 0), font=_font(12))
        im.save(out / f"pins-{s // per:02d}.jpg", quality=80)
    (out / "pins.json").write_text(json.dumps({"checked": len(ids), "failed": bad, "flashes": flash}, indent=1))
    print(len(ids), "pins,", len(bad), "failed", bad, "| flashing:", flash)


# ------------------------------------------------------------------ review
def loudness(mp4, a, b):
    r = subprocess.run(["ffmpeg", "-nostats", "-ss", f"{a:.2f}", "-t", f"{b - a:.2f}", "-i", str(mp4), "-vn", "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    m = re.search(r"I:\s+(-?[\d.]+) LUFS", r.split("Summary")[-1]); return float(m.group(1)) if m else None


def review(mp4):
    out, meta = mp4.parent, json.loads(mp4.with_suffix(".json").read_text())
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp4)],
                               capture_output=True, text=True, check=True).stdout)
    ch = meta["chapters"]; ends = [c[0] for c in ch[1:]] + [dur]
    rows = [{"start": hms(s), "title": t, "lufs": loudness(mp4, s, e)} for (s, t), e in zip(ch, ends)]
    vals = [r["lufs"] for r in rows if r["lufs"] is not None]
    info = {"title": meta["title"], "duration_min": round(dur / 60, 1), "chapters": rows,
            "loudness_spread_lu": round(max(vals) - min(vals), 1) if vals else None,
            "flashes": [f"{hms(t)} ({n} swings)" for t, n in flashes(mp4)]}
    (out / "review.json").write_text(json.dumps(info, indent=1)); print(json.dumps(info, indent=1), flush=True)
    small = out / f"{mp4.stem}-720p.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp4), "-vf", "scale=1280:720", "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "27", "-g", "60", "-maxrate", "3M", "-bufsize", "6M", "-c:a", "copy", "-movflags", "+faststart", str(small)], check=True)
    tw, th, cols, per = 320, 180, 6, 48

    def frame(t):
        r = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(t), "-i", str(small), "-frames:v", "1", "-vf", f"scale={tw}:{th}",
                            "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True).stdout
        return Image.open(io.BytesIO(r)).convert("RGB") if r else None
    times = list(range(2, int(dur), STEP))
    with ThreadPoolExecutor(4) as ex: frames = list(ex.map(frame, times))
    for s in range(0, len(times), per):
        n = min(per, len(times) - s); im = Image.new("RGB", (tw * cols, math.ceil(n / cols) * (th + 18)), (20, 20, 20)); d = ImageDraw.Draw(im)
        for i in range(n):
            x, y = i % cols * tw, i // cols * (th + 18); t = times[s + i]
            if frames[s + i]: im.paste(frames[s + i], (x, y + 18))
            title = [c[1] for c in ch if c[0] <= t][-1]
            d.text((x + 3, y + 1), f"{hms(t)} {title[:34]}", fill=(255, 220, 0), font=_font(13))
        im.save(out / f"contact-{s // per:02d}.jpg", quality=85)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["candidates", "review"]); ap.add_argument("target")
    ap.add_argument("--out", default="out"); ap.add_argument("--only", default=""); a = ap.parse_args()
    if a.cmd == "candidates" and a.only == "pins": pins(a.target, Path(a.out))
    elif a.cmd == "candidates" and a.only.startswith("@"): museum([x.strip() for x in a.only[1:].split(";") if x.strip()], Path(a.out))
    elif a.cmd == "candidates": candidates(a.target, Path(a.out), only=a.only)
    else: review(Path(a.target))
