"""NASA pictures and videos for space scripts: the provider for "nasa:<id>" specs (interface: src/clip_source.py).

fetch(id, seconds, tmp, landscape) -> Path or None. Only ids in data/nasa_assets.json are served (docs/space-library.md lists
them with one line on what each shows). Nothing is ever searched at render time, and every problem means None, so the caller
goes on to the next spec or to stock search.
  still  -> a slow, smooth zoom and drift, 1920x1080 or 1080x1920. A picture on a black sky that has the wrong shape is set on
            black instead of being cropped, so a whole planet stays whole.
  video  -> the approved stretch ("start", "length") of the file, no sound.
An entry with is_artist_concept = true always gets the words "Artist's concept" burned into the clip AND into the credit
line of the description. There is no way to switch that off, and an entry that does not say true or false is refused.
Limit: src/scene.py (the "scene" style of the explained long-forms) blurs its background, which blurs the words too. There only
the description names the concept, so do not pin concepts in scene-style scripts.

The checks a program can make are in problem(); tests/test_nasa_media.py runs them over the whole file. Every name in the credit,
and after "credit:", "courtesy of" or "image by" in the caption, has to be on the short list OWN; an unknown name is refused.
What a program cannot check is a person's or reviewer's job: the caption names the right object, no recognisable people, no logos
in the picture itself.

RULES, from NASA's page "Images and Media", opened and read 23 Dec 2026 (page last updated 27 Oct 2026):
https://www.nasa.gov/nasa-brand-center/images-and-media/
  - NASA content "generally" is "not subject to copyright in the United States" and "can be generally used editorially within
    published works that are not promotional in nature". So: only to show what the line is about, never in an ad, a product or a thumbnail
    (cover art and promotional content may need clearance when a logo or a NASA employee is in it).
  - "NASA should be acknowledged as the source of the material": the credit line of the description. Nothing may suggest that NASA endorses us.
  - Copyright-protected pictures of others are marked with the owner's name and are not ours to use: THIRD, OTHERS and stranger() below.
  - The page says that the insignia, logotype, identifiers "and imagery are not in the public domain", and that imagery is "available for use
    consistent with" these rules. So never call the pictures public domain. The insignia may not appear with AI-made imagery: INSIGNIA.
  - A person who can be identified may have to give permission for commercial use, also in a space suit, when a name tag or
    "the historical context of the photo" gives the name away. So nobody recognisable is listed, and a caption that speaks of people
    needs "people_ok_because": what the reviewer saw (PEOPLE).
  - An AI product (the page says "SI") may state that it includes NASA material, but not "according to NASA" for what the AI wrote, and NASA
    "strongly encourages" a mark that the product is AI-made. Rules for the scripts and the upload, no program here checks them.

ENTRY  {"title", "shows" (one line, what it really shows), "credit", "center", "caption" (NASA's full text), "file" (url on
images-assets.nasa.gov), "media_type": image|video, "orientation": landscape|portrait|square, "w", "h", "is_artist_concept": true|false,
 optional: "group", "focus": [x, y] 0-1 (what a crop keeps), "fit": pad|cover, "grow", "crop": [left, top, right, bottom] 0-1 (cuts off the
 border of a scanned slide before anything else),
 "plate" (stills only: a few words burned in like the artist label, for a real picture that a viewer could take for something else),
 "not_concept_because" (the caption has a word like "simulated", but this is a real picture: say why),
 "rights_ok_because" (an unknown name in the credit or caption, for example the astronomers of a Hubble picture: say what was checked),
 "people_ok_because" (the caption speaks of astronauts, a crew or a spacewalk: say what is really in the picture),
 videos: "start", "length" (approved seconds)}

  python src/nasa_media.py check   every listed entry against problem()
  python src/nasa_media.py docs    write docs/space-library.md
"""
import hashlib, json, os, re, subprocess, sys, tempfile, time
from pathlib import Path
import numpy as np
import requests
from PIL import Image, ImageDraw

import clip_source

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "nasa_assets.json"
CACHE = Path(os.environ.get("NASA_CACHE", ROOT / ".cache" / "nasa"))
FILES = "https://images-assets.nasa.gov"
UA = {"User-Agent": "faceless-video-library/1.0"}
FPS = 30
LABEL = "Artist's concept"
MAX_BYTES = 260_000_000   # the largest reviewed video has 252 MB
LONG, SHORT = 1500, 1000   # least pixels of the long and the short side of a still. A crop that fills 1920x1080 enlarges such a
                           # picture 1.46 times at the widest point, so pick bigger ones where NASA has them
Image.MAX_IMAGE_PIXELS = 400_000_000   # NASA mosaics are large; every id is hand-picked

# Anything in NASA's caption or credit that means somebody else may own (part of) the picture.
THIRD = re.compile(r"©|\bcopyright|\(c\)\s|all rights reserved|used (with|by) permission|\blicen[sc]ed?\b|creative commons|\bcc[ -]by\b|"
                   r"\bgetty\b|shutterstock|associated press|\bfair use\b", re.I)
# Observatories and agencies whose own pictures are not NASA's to give away. ESA and CSA are fine only next to NASA.
OTHERS = re.compile(r"\b(ESO|NOIRLab|NOAO|NSF|NRAO|ALMA|Gemini Observatory|Subaru|NAOJ|JAXA|ISRO|Roscosmos|CNSA|DLR|FU Berlin|"
                    r"Keck|Palomar|DSS|Digitized Sky Survey|EHT|Event Horizon Telescope|Las Campanas|Magellan Telescope|VLA|LIGO|European Southern Observatory)\b", re.I)
# The only names a credit may hold without "rights_ok_because": NASA, its centres and the institutes that run its missions.
OWN = {"nasa", "jpl", "jpl-caltech", "caltech", "gsfc", "goddard", "goddard space flight center", "jet propulsion laboratory", "jsc", "johnson space center", "msfc", "ksc",
       "ames", "ames research center", "stsci", "space telescope science institute", "esa", "csa", "hubble", "webb", "stsci/aura", "aura", "swri", "southwest research institute", "msss",
       "malin space science systems", "asu", "arizona state university", "space science institute", "ssi", "university of arizona", "jhuapl", "jhu-apl", "apl",
       "johns hopkins university applied physics laboratory", "johns hopkins apl", "carnegie institution of washington", "ucla", "sdo", "soho", "lro", "noaa", "usgs"}
# Where a caption names the owner. The rest of the sentence is read as a credit.
NAMED = re.compile(r"\b(?:credits?\s*(?::|to\b)|courtesy(?:\s+of)?\b:?|(?:image|images|photo|photos|photograph|photography|picture|mosaic|animation|video|artwork|illustration|painting)\s+(?:\w+\s+)?by\b)\s*([^\n]*)", re.I)
INSIGNIA = re.compile(r"\binsignia\b|\bmeatball\b|\blogo(s|type|types)?\b|\bemblem\b|\b(mission|crew|nasa) (patch|seal)\b|\bworm logo", re.I)
PEOPLE = re.compile(r"\b(astronauts?|cosmonauts?|crew ?(members?|mates?|man|men)|spacewalk(s|er|ers|ing)?|extravehicular|EVA|commander|pilot|scientists?|engineers?|spectators?|employees|portrait|selfie)\b", re.I)
ARTIST = re.compile(r"\bartists?\b|\bartist\W|\bartistic|\bartwork|\bpaint(ing|ed|er)|\billustrat|\bdrawing\b|\bdrawn\b|\bconcept(ual)?\b|\banimat|\bcomputer[- ](generated|model|graphic)|"
                    r"\bsimulat|\bvisuali[sz]|\brender(ing|ed|ition)?s?\b|\bdepict|\bimpression\b", re.I)


# ---------- the library ----------

_lib = {}


def library(path=None):
    """{id: entry}. A missing or broken file is an empty library."""
    p = Path(path or DATA); k = str(p)
    if k not in _lib:
        try: _lib[k] = json.loads(p.read_text(encoding="utf-8"))["assets"]
        except Exception as e: print("nasa library not readable:", str(e)[:120]); _lib[k] = {}
    return _lib[k]


def _number(v): return isinstance(v, (int, float)) and not isinstance(v, bool)


def stranger(credit):
    """The first name in a credit line that is not on the list OWN, or None. "and", commas and slashes separate names."""
    for n in re.split(r"[/,;&|()+]|\band\b", credit):
        n = re.sub(r"^(the|image|photo|credits?)\b[\s:]*", "", " ".join(n.split()).strip(" .:"), flags=re.I).strip(" .:")
        if n and n.lower() not in OWN: return n
    return None


def problem(aid, e):
    """Why this entry may not be shown, or None. Fail closed: whatever is missing, unclear or broken is a problem."""
    try: return _problem(aid, e)
    except Exception as ex: return f"broken entry: {type(ex).__name__} {ex}"[:120]


def _problem(aid, e):
    if not isinstance(e, dict): return "not an entry"
    if not re.fullmatch(r"[\w(][\w.()+’-]*( [\w.()+’-]+)*", str(aid)): return "odd id"
    for k in ("title", "shows", "credit", "center", "caption", "file"):
        if not isinstance(e.get(k), str) or not e[k].strip(): return f"no {k}"
    for k in ("not_concept_because", "rights_ok_because", "people_ok_because"):
        if k in e and not (isinstance(e[k], str) and len(e[k].split()) >= 3): return f"{k} gives no reason"
    if e.get("media_type") not in ("image", "video"): return "media_type is not image or video"
    if e.get("orientation") not in ("landscape", "portrait", "square"): return "no orientation"
    if not isinstance(e.get("is_artist_concept"), bool): return "is_artist_concept is not true or false"
    if not e["file"].startswith(FILES + "/"): return "file is not on images-assets.nasa.gov"
    if not re.search(r"\bNASA\b", e["credit"]): return "NASA is not in the credit"
    words = f"{e['title']} {e['shows']} {e['caption']}"
    m = THIRD.search(f"{e['credit']} {words}")
    if m: return f"third-party notice: {m[0]}"
    m = INSIGNIA.search(words)
    if m: return f"logo or insignia: {m[0]}"
    named = [m[1] for m in NAMED.finditer(e["caption"])]   # to the end of the line: a full stop may be part of a name (S. Brunier)
    for c in [e["credit"]] + named:   # no reason can excuse these
        m = OTHERS.search(c)
        if m: return f"credit names {m[0]}"
    if not e.get("rights_ok_because"):
        m = OTHERS.search(words)
        if m: return f"caption names {m[0]}: check whose picture it is, then say so in rights_ok_because"
        for c in [e["credit"]] + named:
            s = stranger(c)
            if s or not c.strip(): return f"unknown name in a credit: {(s or 'empty')[:60]}"
            if not re.search(r"\bNASA\b", c): return f"a credit without NASA: {c[:60]}"
    if ARTIST.search(words) and not e["is_artist_concept"] and not e.get("not_concept_because"):
        return "caption sounds like an artist concept, but the entry does not say so"
    m = PEOPLE.search(words)
    if m and not e.get("people_ok_because"): return f"caption speaks of people ({m[0]}): look at the picture, then say in people_ok_because why nobody can be recognised"
    if not (_number(e.get("w")) and _number(e.get("h"))): return "no w and h"
    lo, hi = sorted((e["w"], e["h"]))
    if e["media_type"] == "image" and (lo < SHORT or hi < LONG): return "too small"
    if e["media_type"] == "video":
        if lo < 1080: return "too small"
        if not (_number(e.get("length")) and e["length"] >= 4): return "video without an approved stretch"
        if not (_number(e.get("start", 0)) and e.get("start", 0) >= 0): return "start is not a number"
    f = e.get("focus", [.5, .5])
    if not (isinstance(f, list) and len(f) == 2 and all(_number(v) and 0 <= v <= 1 for v in f)): return "focus is not [x, y] between 0 and 1"
    if e.get("fit", "pad") not in ("pad", "cover") or not (_number(e.get("grow", 1)) and 1 <= e.get("grow", 1) <= 4): return "odd fit or grow"
    if "plate" in e and not (isinstance(e["plate"], str) and 1 <= len(e["plate"].strip()) <= 40 and e["media_type"] == "image" and not e["is_artist_concept"]): return "plate is not a short text on a real still"
    c = e.get("crop", [0, 0, 1, 1])
    if not (isinstance(c, list) and len(c) == 4 and all(_number(v) for v in c) and 0 <= c[0] < c[2] - .3 and 0 <= c[1] < c[3] - .3 and c[2] <= 1 and c[3] <= 1): return "crop is not [left, top, right, bottom] between 0 and 1"
    return None


def size_of(path, e):
    """(w, h) of the downloaded file itself."""
    if e["media_type"] == "image":
        with Image.open(path) as im: return im.size
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(path)], capture_output=True, text=True, timeout=60)
    return tuple(int(x) for x in r.stdout.strip().split(",")[:2])


def credit_name(e):
    """The name in the "Video clips: ..." line. The label is part of it, so a concept cannot be credited without it."""
    c = " ".join(e["credit"].split()).rstrip(".")
    return f"{c} (artist's concept)" if e["is_artist_concept"] else c


def page(aid): return "https://images.nasa.gov/details/" + requests.utils.quote(aid)


# ---------- download ----------

def _get(url, **kw):
    for i in range(3):
        try:
            r = requests.get(url, headers=UA, timeout=60, **kw)
            if r.status_code < 500 and r.status_code != 429: return r
        except requests.RequestException as ex:
            if i == 2: raise
            print("retry:", str(ex)[:100])
        time.sleep(3 * (i + 1))
    return r


def _safe(url): return requests.utils.quote(url.replace("http://", "https://"), safe=":/~()+")


def download(url):
    """Cached file for a NASA url, or None. The cache name holds the url, so another file never answers for it."""
    ext = Path(url.split("?")[0]).suffix.lower() or ".bin"
    out = CACHE / (hashlib.sha1(url.encode()).hexdigest()[:20] + ext)
    if out.exists() and out.stat().st_size > 5000: return out
    CACHE.mkdir(parents=True, exist_ok=True)
    part = out.with_name(f"{out.name}.{os.getpid()}.part")
    with _get(_safe(url), stream=True) as r:
        if not r.ok: print(f"nasa: HTTP {r.status_code} for {url}"); return None
        n = 0
        with open(part, "wb") as f:
            for b in r.iter_content(1 << 20):
                n += len(b)
                if n > MAX_BYTES: break
                f.write(b)
    want = int(r.headers.get("Content-Length") or 0)
    if n > MAX_BYTES or n < 5000 or (want and n != want):
        part.unlink(missing_ok=True); print(f"nasa: bad download, {n} of {want} bytes: {url}"); return None
    part.replace(out)
    return out


# ---------- still -> clip ----------

def _black(im, axis):
    """True when both outer edges along `axis` (0 = left/right, 1 = top/bottom) are black sky."""
    a = np.asarray(im.convert("L").resize((200, 200), Image.BILINEAR), np.float32)
    s = np.concatenate([a[:, :5], a[:, -5:]]) if axis == 0 else np.concatenate([a[:5], a[-5:]])
    return float(s.mean()) < 7 and float(np.percentile(s, 98)) < 26


def frame_picture(im, W, H, e, over=1.14):
    """The picture as a (W*over, H*over) canvas: cropped to fill, or whole on black when its sky is black."""
    im = im.convert("RGB"); cw, ch = round(W * over), round(H * over)
    iw, ih = im.size; wide = iw / ih > cw / ch   # wide: a crop would cut left and right
    fit = e.get("fit") or ("pad" if _black(im, 1 if wide else 0) else "cover")
    if fit == "pad":
        # whole at the closest point of the zoom; "grow" > 1 lets the crop take some sky so a small subject gets bigger
        s = min(W / iw, H / ih); s = min(s * float(e.get("grow", 1.0)), max(cw / iw, ch / ih))
        im = im.resize((max(1, round(iw * s)), max(1, round(ih * s))), Image.LANCZOS)
        fx, fy = e.get("focus") or (0.5, 0.5)
        x = round((cw - im.width) * (0.5 if im.width <= cw else fx)); y = round((ch - im.height) * (0.5 if im.height <= ch else fy))
        mask = Image.new("L", im.size, 255); f = max(2, min(im.size) // 25); d = ImageDraw.Draw(mask)
        gx, gy = im.width < cw, im.height < ch
        for i in range(f):   # soft edge, so noise in the sky does not end in a line
            v = round(255 * i / f)
            if gx: d.line([(i, 0), (i, im.height)], fill=v); d.line([(im.width - 1 - i, 0), (im.width - 1 - i, im.height)], fill=v)
        if gy:
            m2 = Image.new("L", im.size, 255); d2 = ImageDraw.Draw(m2)
            for i in range(f):
                v = round(255 * i / f)
                d2.line([(0, i), (im.width, i)], fill=v); d2.line([(0, im.height - 1 - i), (im.width, im.height - 1 - i)], fill=v)
            mask = Image.fromarray(np.minimum(np.asarray(mask), np.asarray(m2)))
        out = Image.new("RGB", (cw, ch)); out.paste(im, (x, y), mask)
        return out
    s = max(cw / iw, ch / ih); im = im.resize((max(cw, round(iw * s)), max(ch, round(ih * s))), Image.LANCZOS)
    fx, fy = e.get("focus") or (0.5, 0.5)
    x = round(min(max(fx * im.width - cw / 2, 0), im.width - cw)); y = round(min(max(fy * im.height - ch / 2, 0), im.height - ch))
    return im.crop((x, y, x + cw, y + ch))


def label_layer(W, H, text=LABEL):
    """Transparent layer with the "Artist's concept" plate (or the "plate" of an entry), inside the area that every player and later zoom keeps on screen.
    On a Short it sits in the one band facts.build() leaves free from start to end: title 150-310, badge 280-380, hook card 330-930,
    chips 506-964, captions 926-1512 with text down to 1420, and the player's own texts from about 1550. tests/ builds real Shorts to check it."""
    import render as R
    im = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(im); f = R.font("SemiBold", 34)
    x0, y0, x1, y1 = d.textbbox((0, 0), text, font=f); w, h = x1 - x0 + 36, y1 - y0 + 24
    x, y = (round(W * .075), round(H * .885) - h) if W > H else ((W - w) // 2, round(H * .745))
    d.rounded_rectangle([x, y, x + w, y + h], 12, fill=(0, 0, 0, 165)); d.text((x + 18 - x0, y + 12 - y0), text, font=f, fill=(255, 255, 255, 235))
    return im


def path_at(t, W, H, over, seed):
    """View box (left, top, width) at t = 0..1: a slow push in or out with a small drift. Eased, so no hard start or stop."""
    s = int(hashlib.sha1(str(seed).encode()).hexdigest(), 16); out = s & 1; ax = ((s >> 1) % 3 - 1); ay = ((s >> 3) % 3 - 1)
    u = t * t * (3 - 2 * t) * .35 + t * .65
    if out: u = 1 - u
    w = W * over - (W * (over - 1.0)) * (.25 + .75 * u)   # from nearly the whole canvas to exactly W
    room_x, room_y = W * over - w, (W * over - w) * H / W
    k = .5 + .3 * (u - .5)
    return room_x * (.5 + ax * (k - .5)), room_y * (.5 + ay * (k - .5)), w


def still_clip(src, out, seconds, landscape, e, seed=""):
    """Slow move over one picture. Frames are cut at sub-pixel positions, because ffmpeg's zoompan shakes on slow moves."""
    W, H = (1920, 1080) if landscape else (1080, 1920); over = 1.14
    im = Image.open(src)
    if e.get("crop"): im = im.crop([round(v * (im.height if i % 2 else im.width)) for i, v in enumerate(e["crop"])])  # here, not in frame_picture: longform_sleep crops its pictures itself
    canvas = frame_picture(im, W, H, e, over)
    lab = label_layer(W, H) if e["is_artist_concept"] else label_layer(W, H, e["plate"]) if e.get("plate") else None
    n = max(2, round(seconds * FPS))
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    try:
        for i in range(n):
            x, y, w = path_at(i / (n - 1), W, H, over, seed); k = w / W
            f = canvas.transform((W, H), Image.AFFINE, (k, 0, x, 0, k, y), Image.BICUBIC)
            if lab: f.paste(lab, (0, 0), lab)
            p.stdin.write(f.tobytes())
        p.stdin.close()
    except BrokenPipeError: pass
    return out if p.wait() == 0 else None


def video_clip(src, out, seconds, landscape, e):
    """The approved stretch of a NASA video, filled to the frame. Shorter than `seconds`: the caller loops it."""
    import facts
    W, H = (1920, 1080) if landscape else (1080, 1920); fx, fy = e.get("focus") or (0.5, 0.5)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-ss", str(e.get("start", 0)), "-t", f"{min(float(e['length']), seconds + .5):.2f}", "-i", str(src)]
    vf = f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}:(iw-ow)*{fx}:(ih-oh)*{fy},fps={FPS},setsar=1"
    if e["is_artist_concept"]:
        lp = Path(out).with_suffix(".label.png"); label_layer(W, H).save(lp)
        cmd += ["-i", str(lp), "-filter_complex", f"[0:v]{vf}[v];[v][1:v]overlay=0:0,format=yuv420p[o]", "-map", "[o]"]
    else: cmd += ["-vf", vf + ",format=yuv420p"]
    subprocess.run(cmd + ["-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-movflags", "+faststart", str(out)], check=True, timeout=600)
    return Path(out) if facts._probe_ok(out) else None


def fetch(name, seconds, tmp, landscape):
    """Clip for one listed id, or None (interface in clip_source.py)."""
    e = library().get(name)
    if e is None: print(f"nasa:{name} is not in data/nasa_assets.json, refused"); return None
    bad = problem(name, e)
    if bad: print(f"nasa:{name} refused: {bad}"); return None
    src = download(e["file"])
    if not src: return None
    if size_of(src, e) != (e["w"], e["h"]): print(f"nasa:{name} refused: the file is {size_of(src, e)}, not {(e['w'], e['h'])}"); return None   # not the reviewed file
    out = Path(tmp) / f"nasa-{re.sub(r'[^A-Za-z0-9_-]', '_', name)}-{'l' if landscape else 'p'}-{round(seconds * 100)}.mp4"
    made = still_clip(src, out, seconds, landscape, e, name) if e["media_type"] == "image" else video_clip(src, out, seconds, landscape, e)
    if not made: return None
    clip_source.note(f"nasa:{name}", creator=e["credit"], url=page(name), title=(f"{LABEL}: " if e["is_artist_concept"] else "") + e["title"], source=credit_name(e))
    return made


def docs(dest=ROOT / "docs" / "space-library.md"):
    """The list script writers pick from."""
    import blender_library as B
    lib = library(); groups = {}
    for aid, e in lib.items(): groups.setdefault(e.get("group", "other"), []).append((aid, e))
    n = lambda k: sum(1 for e in lib.values() if k(e))
    o = ["# Space picture library", "", "Made by `python src/nasa_media.py docs` from data/nasa_assets.json and src/blender_library.py. Do not edit by hand.", "",
         "**How to use:** put the spec on the line it belongs to: `\"clips\": [\"blender:saturn\"]` (rules in src/clip_source.py). A line over about 4 seconds has 2 or 3 cuts, so give it 2 or 3 specs. "
         "A video always starts at the beginning of its stretch, so a 3 second cut shows only its first 3 seconds. "
         "Never pin an artist's concept in a \"scene\" style long-form: its background is blurred and hides the label. "
         "If nothing here shows the subject of the line, use a stock clip or a drawing. Never let one object stand for another.", "",
         "**NASA's own rules** (its page Images and Media, read 23 Dec 2026): use its pictures only to show what the line is about, never in an ad, on a product or as a thumbnail. Never call them public domain: the page says they are not. "
         "Never suggest that NASA backs us or the video, and never write \"according to NASA\" over something an AI wrote: name the page or the paper instead.", "",
         "## Our own 3D shots", "", "Drawings made by our own code, not photos. Never call them footage.", "", "| Spec | Shows |", "|---|---|"]
    o += [f"| `blender:{k}` | {v['shows']} |" for k, v in B.SHOTS.items() if (B.FILES / f"{k}.mp4").exists()]
    o += ["", "## NASA pictures", ""]
    if not lib: return Path(dest).write_text("\n".join(o + ["None yet. Until ids are picked and checked in data/nasa_assets.json, every `nasa:` spec is refused and the line falls back to its search."]) + "\n", encoding="utf-8")
    o += [f"{len(lib)} assets ({n(lambda e: e['media_type'] == 'video')} videos, {n(lambda e: e['is_artist_concept'])} artist concepts). Artist concepts get the words \"{LABEL}\" on screen and in the description by themselves."]
    for g, rows in groups.items():
        o += ["", f"### {g} ({len(rows)})", "", "| Spec | Shows | Credit |", "|---|---|---|"]
        for aid, e in rows:
            tag = ("**Artist concept.** " if e["is_artist_concept"] else "") + (f"Video, {e['length']:g} s. " if e["media_type"] == "video" else "")
            o.append(f"| `nasa:{aid}` | {tag}{e['shows']} ({e['orientation']}) | {e['credit']} |")
    Path(dest).write_text("\n".join(o) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1:] == ["docs"]: docs()
    elif sys.argv[1:] == ["check"]:
        bad = {k: problem(k, e) for k, e in library().items() if problem(k, e)}
        print(json.dumps(bad, indent=1)); sys.exit(bool(bad))
    else: sys.exit(__doc__)
