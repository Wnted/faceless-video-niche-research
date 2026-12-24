"""Does a phone video stay clear of what TikTok lays over it? python src/phone_check.py video.mp4 [--sheet sheet.jpg]   (exit 1 = no)

Looks at the finished video, five frames a second, and refuses it when
  1. text or a picture stands in a covered or cut-off zone (phone_zones.COVERED),
  2. a block (a row of pictures, a line of text) stands more than 15 px off the middle of the phone,
  3. a band higher than 250 px of the free area stays empty.
How it sees "text or a picture": hard edges that stay in place for 0.4 s. Soft backgrounds have no hard edges, confetti and slides do not stay.
That works for quizzes on a calm background, not for filmed or 3D pictures, where everything has edges: such a video gives its own boxes
(texts, the main subject) to check_boxes() and looks at itself with draw(). --sheet writes a contact sheet with TikTok's things drawn in.
"""
import argparse, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

import phone_zones as Z

FPS, SPAN = 5, 3               # frames looked at per second; a thing counts when it is there in SPAN of them in a row
OFF, EMPTY = 15, 250           # px in the video
EDGE = 70                      # brightness step (0-255) between neighbours, in any colour
SLACK = 4                      # px of blur a zone's border allows
SPECK = 48                     # px: a piece of confetti is at most 43 from corner to corner
LONG = 5                       # frames in a row (0.8 s) a piece that small has to pull a block off the middle: different flying pieces are sometimes
                               # in one place three frames running, never five; what really stands there stays
MIN_PX = 40                    # this many edge pixels (half size) make a thing
MIN_BAND = (50, 480)           # height, width of a block that has to stand on the middle: half the phone (a narrow one may be the text of a faded answer)


# ---------------- what is in a frame ----------------
def edges(im):
    """Half-size mask of the hard edges of an RGB picture."""
    im = im if im.size == (Z.W // 2, Z.H // 2) else im.resize((Z.W // 2, Z.H // 2), Image.BILINEAR)
    a = np.asarray(im.convert("RGB"), np.int16); m = np.zeros(a.shape[:2], bool)
    m[:, 1:-1] |= (np.abs(a[:, 2:] - a[:, :-2]) > EDGE).any(2); m[1:-1] |= (np.abs(a[2:] - a[:-2]) > EDGE).any(2); return m


def _wide(m):
    """The mask 6 of its own px (12 in the video) wider on every side: things bob on the beat."""
    for ax in (0, 1):
        for s in (1, 2, 3):
            n = m.copy(); f, b = [slice(None)] * 2, [slice(None)] * 2; f[ax], b[ax] = slice(s, None), slice(None, -s)
            n[tuple(f)] |= m[tuple(b)]; n[tuple(b)] |= m[tuple(f)]; m = n
    return m


def _runs(on):
    """[(start, end)] of the True stretches."""
    d = np.flatnonzero(np.diff(np.concatenate(([0], on.astype(np.int8), [0])))); return list(zip(d[::2], d[1::2]))


def blocks(m):
    """[(x0, y0, x1, y1)] in video pixels: what stands under each other inside the free height, cut where a gap runs through."""
    m = m[Z.TOP // 2:Z.BOTTOM // 2]; out = []
    for a, b in _runs(m.sum(1) >= 2):
        if out and a - out[-1][1] <= 4: out[-1][1] = b
        else: out.append([a, b])
    res = []
    for a, b in out:
        xs = np.flatnonzero(m[a:b].sum(0) >= 2)
        if len(xs): res.append((int(xs[0]) * 2, int(a) * 2 + Z.TOP, int(xs[-1]) * 2 + 2, int(b) * 2 + Z.TOP))
    return res


def _no_specks(m):
    """The mask without what is smaller than SPECK and has nothing beside it: flying confetti that crosses itself. Letters stand beside letters, so small text stays."""
    m = m.copy(); w = _wide(m)  # the letters of a word grow together
    for a, b in _runs(w.any(1)): _split(m, w, a, b, 0, w.shape[1])
    return m


def _split(m, w, y0, y1, x0, x1):
    """Cuts a box at its empty columns and rows until it cannot be cut, then drops it if it is a speck."""
    p = w[y0:y1, x0:x1]; cols, rows = _runs(p.any(0)), _runs(p.any(1))
    if len(cols) == 1 and len(rows) == 1:
        (a, b), (c, d) = cols[0], rows[0]
        if (max(b - a, d - c) - 12) * 2 < SPECK: m[y0 + c:y0 + d, x0 + a:x0 + b] = False
        return
    for c, d in rows:
        for a, b in cols:
            if p[c:d, a:b].any(): _split(m, w, y0 + c, y0 + d, x0 + a, x0 + b)


def _only_specks(m, x0, y0, x1, y1):
    """Is it only confetti-sized pieces that reach further out than the other side of the block? Then the block itself may stand on the middle."""
    o = np.zeros_like(m); ys = slice(y0 // 2, y1 // 2)
    if x0 + x1 < 2 * Z.CX: xs = slice(x0 // 2, (2 * Z.CX - x1 - OFF) // 2)
    else: xs = slice((2 * Z.CX - x0 + OFF) // 2, x1 // 2)
    o[ys, xs] = m[ys, xs]; return not _no_specks(o).any()


def look(ms):
    """Problems [(kind, text)] of SPAN following edge masks. "off?" = off the middle only by pieces as small as confetti."""
    out = _look(ms)
    return _look(ms, True) if any(k != "empty" for k, _ in out) else out


def _look(ms, clean=False):
    out = []; still = ms[0]
    for m in ms[1:]: still = still & _wide(m)
    if clean: still = _no_specks(still)
    near = _wide(still)
    for name, (x0, y0, x1, y1) in Z.COVERED.items():
        x0, y0, x1, y1 = x0 + SLACK * (x0 > 0), y0 + SLACK * (y0 > 0), x1 - SLACK * (x1 < Z.W), y1 - SLACK * (y1 < Z.H)
        at = (slice(y0 // 2, y1 // 2), slice(x0 // 2, x1 // 2)); n = min(int((m[at] & near[at]).sum()) for m in [still] + ms[1:])  # in the zone in every frame, not only near it
        if n > MIN_PX:
            ys, xs = np.nonzero(still[at])
            out.append(("covered", f"something stands under TikTok's {name}, around x {x0 + 2 * int(np.median(xs))}, y {y0 + 2 * int(np.median(ys))}"))
    aside = lambda bs, y0, y1, sign: any(b[1] < y1 and b[3] > y0 and sign * ((b[0] + b[2]) / 2 - Z.CX) > OFF for b in bs)
    ends = [blocks(_no_specks(m) if clean else m) for m in (ms[0], ms[-1])]
    for x0, y0, x1, y1 in blocks(still):  # off in the parts that stay and in the first and the last frame: not just sliding or popping in
        c = (x0 + x1) / 2 - Z.CX
        if y1 - y0 >= MIN_BAND[0] and x1 - x0 >= MIN_BAND[1] and abs(c) > OFF and all(aside(e, y0, y1, 1 if c > 0 else -1) for e in ends):
            out.append(("off?" if _only_specks(still, x0, y0, x1, y1) else "off", f"the block at y {y0} to {y1} (x {x0} to {x1}) stands {abs(c):.0f} px {'left' if c < 0 else 'right'} of the middle"))
    seen = np.logical_or.reduce(ms)[Z.Y0 // 2:Z.Y1 // 2, Z.CROP // 2:(Z.W - Z.CROP) // 2].sum(1) >= 2
    for a, b in _runs(~seen):
        if 2 * (b - a) > EMPTY: out.append(("empty", f"nothing between y {Z.Y0 + 2 * a} and {Z.Y0 + 2 * b} ({2 * (b - a)} px)"))
    return out


# ---------------- whole videos ----------------
def frames(mp4, fps=FPS):
    w, h = Z.W // 2, Z.H // 2
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(mp4), "-vf", f"fps={fps},scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    while len(b := p.stdout.read(w * h * 3)) == w * h * 3: yield Image.frombytes("RGB", (w, h), b)
    if p.wait(): raise RuntimeError(f"ffmpeg cannot read {mp4}")


def check_frames(ims, fps=FPS):
    """[(seconds, kind, text)] over following frames; the same problem is told once, when it starts."""
    out, runs, ms = [], {}, []; k = -1
    for k, im in enumerate(ims):
        ms = (ms + [edges(im)])[-SPAN:]
        if len(ms) < SPAN: continue
        found = {}
        for kind, text in look(ms): found.setdefault(text.split(",")[0] if kind == "covered" else kind, (kind, text))
        runs = {key: runs.get(key, 0) + 1 for key in found}
        out += [((k - SPAN + 1) / fps, *found[key]) for key, n in runs.items() if n == 1 and key != "off?"]
        if runs.get("off?") == LONG - SPAN + 1: out.append(((k - LONG + 1) / fps, "off", found["off?"][1]))
    if k + 1 < SPAN: raise ValueError("not enough frames to look at")
    return out


def check_video(mp4): return check_frames(frames(mp4))


def refuse(mp4):
    """For the renderers: a video that breaks the rules is put aside as <name>.refused.mp4 (never under its own name) and the run stops."""
    bad = check_video(mp4)
    if not bad: print("phone check: nothing under TikTok's own things, all on the middle, no empty band"); return
    aside = Path(mp4).with_suffix(".refused.mp4"); Path(mp4).replace(aside)
    raise SystemExit("phone check: this video does not fit TikTok's screen\n" + "\n".join(f"  {t:.1f} s: {s}" for t, _, s in bad[:12]) + f"\nleft for a look: {aside}")


def check_boxes(boxes):
    """For videos that know where their things are (3D, films): {name: (x0, y0, x1, y1)} -> [text]. Names that start with "main" must also stand on the middle."""
    out = []
    for name, (x0, y0, x1, y1) in boxes.items():
        out += [f"{name} stands under TikTok's {z}" for z, (a, b, c, d) in Z.COVERED.items() if x0 < c and x1 > a and y0 < d and y1 > b]
        if name.startswith("main") and abs((x0 + x1) / 2 - Z.CX) > OFF: out.append(f"{name} stands {abs((x0 + x1) / 2 - Z.CX):.0f} px off the middle")
    return out


# ---------------- drawing the phone over it ----------------
def draw(im, zones=True):
    """The frame as a phone shows it: TikTok's things on top (red = covered), the cut-off sides gone. 984 x 1920."""
    import render as R
    im = im.convert("RGB").resize((Z.W, Z.H)).convert("RGBA"); o = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    if zones:
        for r in Z.COVERED.values(): d.rectangle(r, fill=(255, 0, 0, 38))
    w, A = (255, 255, 255, 235), Z.APP; f = lambda s: R.font("Bold", s)
    d.text((A["status"][0], 64), "12.34", font=f(42), fill=w, anchor="lm"); d.rounded_rectangle((A["status"][2] - 70, 46, A["status"][2], 84), 10, fill=w)
    d.rounded_rectangle(A["search"], 26, outline=w, width=3); d.text((A["search"][0] + 90, 175), "Find related content", font=f(38), fill=w, anchor="lm")
    d.ellipse(A["picture"], fill=(120, 120, 130, 255), outline=w, width=4)
    x0, y0, x1, y1 = A["like"]; d.ellipse((x0, y0, x0 + 40, y0 + 40), fill=w); d.ellipse((x1 - 40, y0, x1, y0 + 40), fill=w); d.polygon([(x0 + 3, y0 + 30), (x1 - 3, y0 + 30), ((x0 + x1) / 2, y1)], fill=w)
    d.ellipse(A["comment"], fill=w); x0, y0, x1, y1 = A["save"]; d.polygon([(x0, y0), (x1, y0), (x1, y1), ((x0 + x1) / 2, y1 - 20), (x0, y1)], fill=w)
    for k in range(3): x = A["share"][0] + 7 + k * 22; d.ellipse((x - 7, 1548, x + 7, 1562), fill=w)
    d.text((A["name"][0], 1616), "Name of the channel", font=f(44), fill=w, anchor="lm")
    for k, s in enumerate(("The caption stands here, on two", "lines, with #tags ... more")): d.text((A["caption"][0], 1690 + 50 * k), s, font=f(38), fill=w, anchor="lm")
    d.rectangle(A["boost"], fill=(60, 60, 60, 210)); im.alpha_composite(o)
    return im.convert("RGB").crop((Z.CROP, 0, Z.W - Z.CROP, Z.H))


def sheet(mp4, out, n=12, cols=6, w=330):
    """Contact sheet: n frames spread over the video, the phone drawn on top."""
    all_ = list(frames(mp4)); ks = [min(len(all_) - 1, round((k + 0.6) * len(all_) / n)) for k in range(n)]; h = round(w * Z.H / (Z.W - 2 * Z.CROP))
    s = Image.new("RGB", (cols * (w + 10) - 10, -(-n // cols) * (h + 10) - 10), (255, 255, 255))
    for j, k in enumerate(ks): s.paste(draw(all_[k]).resize((w, h), Image.LANCZOS), (j % cols * (w + 10), j // cols * (h + 10)))
    s.save(out, quality=90)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0]); ap.add_argument("video"); ap.add_argument("--sheet"); a = ap.parse_args()
    if a.sheet: sheet(a.video, a.sheet)
    bad = check_video(a.video)
    for t, _, s in bad: print(f"{t:.1f} s: {s}")
    print("REFUSED" if bad else "OK: nothing under TikTok's own things, all on the middle, no empty band"); sys.exit(1 if bad else 0)
