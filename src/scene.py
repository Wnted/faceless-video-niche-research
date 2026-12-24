"""The "scene" long-form chapter renderer (docs/winners.md 2026-12-18 #1: second-person psychology/body videos, 7-9 min).

One blurred still per 24-40 s (a frame of the line's stock clip; it only changes where a new line starts, see new_still), the
spoken sentence in a rounded dark box, the word being spoken in yellow (karaoke, timing estimated from word length), calm voice (tts at speed 0.8, 0.6 s between sentences, ~2.6 words/s), no whoosh, no cuts.
A chapter with pinned "clips" is directed: the picture changes exactly at the lines that carry "clips" (whatever the voice's
speed), so a writer who has looked at the clips decides which words each one is seen with; lines without clips keep the picture.
"hook_cuts": true on the first line: the hook is directed too, its n-th sentence starts with the n-th of the "hook_clips" (without it
one still stays for the whole hook, up to 20 s, and the other hook_clips are only the fallback).
build(...) returns the chapter duration; output matches facts.build's encode (1920x1080, 30 fps, h264, aac 48 kHz) so
longform_explained.py can concat scene and normal chapters with -c copy. Any failure -> caller falls back to facts.build.
"""
import random, re, shutil, subprocess, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import clip_source as CS
import facts, render as R

W, H = 1920, 1080
YELLOW, WHITE = (255, 214, 0), (255, 255, 255)
STILL_S = 24.0   # a new background still at the first line start after this many seconds
EARLY_S = 10.0   # chapter 1 only: the still after the hook may already change after this many seconds
TITLE_S = 3.5    # hook_text stays on screen this long at the start of chapter 1
DIM = 0.35       # how much of the picture is taken to black behind the text; less for a picture that is dark itself (see dim)
GAP = 0.6        # silence between sentences (calm pace: ~2.6 words/s with tts speed 0.8)


def sentences(text):
    return [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s]


def dim(lk):
    """DIM, less for a night picture (mean brightness under 60): darkened as much as daylight it is a black screen on a phone."""
    return DIM * min(1.0, lk[0] / 60) if lk else DIM


def grab(clip, out):
    """Full-frame W x H still of a clip at 2 s (its start if it is shorter). ffmpeg 6 ends without an error when there is no frame at
    2 s, ffmpeg 8 (Ubuntu 26.04, the GitHub runners) with one: only a clip without any still raises."""
    Path(out).unlink(missing_ok=True); err = ""
    for at in ("2", "0"):
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", at, "-i", str(clip), "-frames:v", "1",
                        "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}", str(out)],
                           capture_output=True, text=True, timeout=90)
        if r.returncode == 0 and Path(out).exists(): return out
        err = r.stderr.strip()[-200:]
    raise RuntimeError(f"no still from {Path(clip).name}: {err}")


def pinned_frame(clips, out):
    """Clean still of the first of `clips` that can be fetched (a script's thumb_clips), or None. Never searches, never raises."""
    tmp = tempfile.mkdtemp()
    try:
        clip = CS.pinned(clips, 6, tmp, set(), True)
        return Path(out) if clip and Path(grab(clip, out)).exists() else None
    except Exception as e:
        print("thumbnail clip failed:", str(e)[:120]); return None
    finally: shutil.rmtree(tmp, ignore_errors=True)


def still(visual, tmp, used, rng, n, clips=None, prev=None, budget=None):
    """Blurred, darkened 1920x1080 frame of a stock clip: the line's pinned `clips` (clip_source.py), else a search for
    `visual`; gradient if no clip. A searched clip that is near-black or looks like the one before (`prev`, a CS.look) is
    picked again while `budget` lasts. LAST_PICK = (clip, how) for the log, LAST_LOOK = (its look, warning or None)."""
    global LAST_PICK, LAST_LOOK
    LAST_PICK, LAST_LOOK = (None, "gradient"), (None, None)
    try:
        clip = CS.pinned(clips, 6, tmp, used, True, reuse=True); how = "pinned"
        search = lambda: facts.pexels_clip(visual, 6, tmp, used, rng, landscape=True)
        if clip: lk = CS.look(clip, True); warn = CS.fault(lk, prev)  # a pinned clip is only reported
        else:
            clip, how = search(), "searched"
            if clip: clip, lk, warn = CS.vet(clip, prev, search, budget if budget is not None else [0], True)
        if clip:
            fp = Path(tmp) / f"still{n}.jpg"
            grab(clip, fp)
            im = Image.open(fp).convert("RGB"); LAST_PICK, LAST_LOOK = (clip, how), (lk, warn)
            return Image.blend(im.filter(ImageFilter.GaussianBlur(6)), Image.new("RGB", (W, H)), dim(lk)), fp
    except Exception as e:
        print("scene still failed:", visual, str(e)[:120])
    return R.gradient((20, 24, 40), (50, 30, 60), np.random.default_rng(n)).resize((W, H)).convert("RGB"), None


def word_times(words, dur):
    """Start time of each word, proportional to its length (+1 for the gap), inside a spoken sentence of `dur` s."""
    w = np.array([len(x) + 1 for x in words], float); c = np.concatenate([[0], np.cumsum(w)[:-1]])
    return list(c / w.sum() * dur)


def new_still(starts_line, since, shown, opening):
    """A still belongs to a whole line, so it never changes inside one. since = seconds the current still is up, shown = stills so
    far, opening = chapter 1: there the picture also changes right after the hook and once more after EARLY_S, then it stays calm."""
    if not shown: return True
    return starts_line and since >= ({1: 0.0, 2: EARLY_S}.get(shown, STILL_S) if opening else STILL_S)


def big_text(d, text, cy, size, fill):
    """Large outlined text centred on height cy, at most 3 lines; returns its top."""
    f, lines = R.wrap(d, text, "Black", size, 1640, 3); top = cy - len(lines) * f.size * 1.18 / 2
    R.center_text(d, lines, f, W / 2, top, fill, stroke=8, stroke_fill=(0, 0, 0))
    return top


def heading_card(bg, text, part=None):
    """Chapter start: the heading large in the middle, "2 / 5" above it."""
    im = bg.copy(); d = ImageDraw.Draw(im); top = big_text(d, text.rstrip("."), H / 2, 120, YELLOW)
    if part: d.text((W / 2, top - 50), f"{part[0]} / {part[1]}", font=R.font("Bold", 60), fill=WHITE, anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0))
    return im


def frame(bg, words, k, title=None):
    """bg + rounded dark box (bottom third) with the sentence; word k yellow. title = hook_text, large in the upper half."""
    im = bg.copy(); ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    if title: big_text(d, title, 310, 150, WHITE)
    f, lines = R.wrap(d, " ".join(words), "Bold", 64, 1500, 3, min_size=44)
    lh = f.size * 1.3; bh = len(lines) * lh + 70; top = H - 110 - bh
    bw = max(d.textlength(ln, font=f) for ln in lines) + 110
    d.rounded_rectangle(((W - bw) / 2, top, (W + bw) / 2, top + bh), radius=36, fill=(10, 10, 14, 190))
    i = 0
    for j, ln in enumerate(lines):
        x = (W - d.textlength(ln, font=f)) / 2; y = top + 35 + j * lh
        for wd in ln.split():
            d.text((x, y), wd, font=f, fill=YELLOW if i == k else WHITE)
            x += d.textlength(wd + " ", font=f); i += 1
    im.paste(ov, (0, 0), ov)
    return im


def build(script, voice, out_path, tts, seed, heading=None, part=None):
    """script = {"hook": str, "lines": [{"text", "visual"}]} (as longform_explained.chapter_script). Returns seconds.
    heading = the spoken chapter title (None = chapter 1, which opens with the video hook); part = (chapter number, chapters)."""
    rng = random.Random(seed); tmp = tempfile.mkdtemp(); used = CS.reserve(script)
    # (sentence, searches, pinned clips, first sentence of its line, kind)
    l0 = script["lines"][0]; hook = [script["hook"]] if heading else sentences(script["hook"])
    hc = CS.hook_clips(script); per = bool(l0.get("hook_cuts")) and not heading  # per = one picture per sentence of the hook
    segs = [(s, (l0["visual"],), hc[i:i + 1] if per else hc, i == 0, "heading" if heading else "hook") for i, s in enumerate(hook)]
    segs += [(s, (l["visual"], l.get("visual2")), l.get("clips"), i == 0, "line") for l in script["lines"] for i, s in enumerate(sentences(l["text"]))]
    audio, frames, t, since, bg, first, shown, last = [], [], 0.0, 0.0, None, None, 0, None
    rows, CS.CONTEXT["script"], prev, budget = [], script, None, [CS.REPICK_BUDGET]
    directed = any(CS.specs(l.get("clips")) for l in script["lines"])  # the writer chose where the picture changes
    def add(im, dur):
        p = Path(tmp) / f"f{len(frames):05d}.jpg"; im.save(p, quality=88); frames.append((p, dur))
    for n, (text, visuals, clips, starts_line, kind) in enumerate(segs):
        if (not shown or (starts_line and bool(CS.specs(clips)) and kind == "line") or (per and kind == "hook" and clips)) if directed else new_still(starts_line, since, shown, not heading):
            visual = visuals[1] if visuals[0] == last and visuals[1:] and visuals[1] else visuals[0]  # line 1 after the hook: its 2nd search
            bg, fp = still(visual, tmp, used, rng, n, clips, prev, budget); since = 0.0; first = first or fp; shown += 1; last = visual
            prev = LAST_LOOK[0] or prev; rows.append(CS.row(*LAST_PICK, text, t, visual, LAST_LOOK[1]))
        a = tts(text, voice); d = len(a) / R.SR
        audio.append((t, a)); words = text.split()
        if kind == "heading": add(heading_card(bg, text, part), d + GAP)
        else:
            starts = word_times(words, d) + [d + GAP]
            for k in range(len(words)):
                x, y = starts[k], starts[k + 1]; title = script.get("hook_text") if kind == "hook" else None
                cut = min(max(TITLE_S - t, x), y) if title else x  # the title goes away in the middle of a word if need be
                if cut > x: add(frame(bg, words, k, title), cut - x)
                if y > cut: add(frame(bg, words, k), y - cut)
        t += d + GAP; since += d + GAP
    total = t + 0.4
    mix = R.pad(total + 1, np.random.default_rng(seed)) * 0.5
    for at, a in audio:
        i = int(at * R.SR); e = min(len(mix), i + len(a)); mix[i:e] += a[: e - i]
    wav = Path(tmp) / "a.wav"; R.write_wav(wav, mix[: int(total * R.SR)])
    lst = Path(tmp) / "frames.txt"
    lst.write_text("".join(f"file '{p}'\nduration {dur:.3f}\n" for p, dur in frames[:-1])
                   + f"file '{frames[-1][0]}'\nduration {frames[-1][1] + 0.4:.3f}\nfile '{frames[-1][0]}'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(wav),
                    "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p",
                    "-color_range", "tv", *facts.master(wav), "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "160k",
                    "-shortest", "-movflags", "+faststart", str(out_path)], check=True)
    CS.finish(out_path, script, rows)
    global LAST_FRAME
    LAST_FRAME = None
    if first:
        keep = Path(tempfile.gettempdir()) / f"scene-clean-{seed}.jpg"; shutil.copy(first, keep); LAST_FRAME = keep
    shutil.rmtree(tmp, ignore_errors=True)
    return total


LAST_PICK, LAST_LOOK = (None, "gradient"), (None, None)
LAST_FRAME = None  # clean (unblurred) first still of the last build(), for the thumbnail
