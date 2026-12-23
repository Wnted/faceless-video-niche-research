"""The "scene" long-form chapter renderer (docs/winners.md 2026-12-18 #1: second-person psychology/body videos, 7-9 min).

One blurred still per 20-60 s (a frame of the line's stock clip), the spoken sentence in a rounded dark box, the word
being spoken in yellow (karaoke, timing estimated from word length), calm voice (tts at speed 0.8, 0.6 s between sentences, ~2.6 words/s), no whoosh, no cuts.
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
STILL_S = 30.0   # a new background still after about this many seconds (at a line break)
GAP = 0.6        # silence between sentences (calm pace: ~2.6 words/s with tts speed 0.8)


def sentences(text):
    return [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s]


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
            for at in ("2", "0"):  # a pinned clip can be shorter than 2 s
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", at, "-i", str(clip), "-frames:v", "1",
                                "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}", str(fp)], check=True, timeout=90)
                if fp.exists(): break
            im = Image.open(fp).convert("RGB"); LAST_PICK, LAST_LOOK = (clip, how), (lk, warn)
            return Image.blend(im.filter(ImageFilter.GaussianBlur(6)), Image.new("RGB", (W, H)), 0.35), fp
    except Exception as e:
        print("scene still failed:", visual, str(e)[:120])
    return R.gradient((20, 24, 40), (50, 30, 60), np.random.default_rng(n)).resize((W, H)).convert("RGB"), None


def word_times(words, dur):
    """Start time of each word, proportional to its length (+1 for the gap), inside a spoken sentence of `dur` s."""
    w = np.array([len(x) + 1 for x in words], float); c = np.concatenate([[0], np.cumsum(w)[:-1]])
    return list(c / w.sum() * dur)


def frame(bg, words, k, heading=False):
    """bg + rounded dark box (bottom third) with the sentence; word k yellow (all yellow for a chapter heading)."""
    im = bg.copy(); ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    f, lines = R.wrap(d, " ".join(words), "Bold", 64, 1500, 3, min_size=44)
    lh = f.size * 1.3; bh = len(lines) * lh + 70; top = H - 110 - bh
    bw = max(d.textlength(ln, font=f) for ln in lines) + 110
    d.rounded_rectangle(((W - bw) / 2, top, (W + bw) / 2, top + bh), radius=36, fill=(10, 10, 14, 190))
    i = 0
    for j, ln in enumerate(lines):
        x = (W - d.textlength(ln, font=f)) / 2; y = top + 35 + j * lh
        for wd in ln.split():
            d.text((x, y), wd, font=f, fill=YELLOW if heading or i == k else WHITE)
            x += d.textlength(wd + " ", font=f); i += 1
    im.paste(ov, (0, 0), ov)
    return im


def build(script, voice, out_path, tts, seed, heading=None):
    """script = {"hook": str, "lines": [{"text", "visual"}]} (as longform_explained.chapter_script). Returns seconds."""
    rng = random.Random(seed); tmp = tempfile.mkdtemp(); used = CS.reserve(script)
    segs = [(script["hook"], script["lines"][0]["visual"], bool(heading), CS.hook_clips(script))]
    segs += [(s, l["visual"], False, l.get("clips")) for l in script["lines"] for s in sentences(l["text"])]
    audio, frames, t, since, bg, first = [], [], 0.0, STILL_S, None, None
    rows, CS.CONTEXT["script"], prev, budget = [], script, None, [CS.REPICK_BUDGET]
    for n, (text, visual, is_head, clips) in enumerate(segs):
        if since >= STILL_S or bg is None:
            bg, fp = still(visual, tmp, used, rng, n, clips, prev, budget); since = 0.0; first = first or fp
            prev = LAST_LOOK[0] or prev; rows.append(CS.row(*LAST_PICK, text, t, visual, LAST_LOOK[1]))
        a = tts(text, voice); d = len(a) / R.SR
        audio.append((t, a)); words = text.split()
        starts = word_times(words, d) + [d + GAP]
        for k in range(len(words)):
            p = Path(tmp) / f"f{len(frames):05d}.jpg"
            frame(bg, words, k, is_head).save(p, quality=88)
            frames.append((p, starts[k + 1] - starts[k]))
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
                    "-color_range", "tv", "-af", R.LOUDNORM, "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "160k",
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
