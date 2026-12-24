"""Makes one simulated what-if Short: voice, plan, Blender frames (src/sim_scenes.py), then question, running number, captions and sound on top.

  python src/sim_shorts.py --id sim-001 --out out            # dry render, nothing is uploaded; hours on one machine, so .github/workflows/sim-shorts.yml splits the frames
  python src/sim_shorts.py --id sim-001 --frames 0,120,300   # a few frames only, for a look
Rules and numbers: src/sim_core.py. The test in the facts rotation is OFF until data/sim_shorts.json says "on": true (docs/sim-shorts.md)."""
import hashlib, json, os, random, shutil, subprocess, sys, tempfile, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

import render as R
import sim_core as C
import facts as F

ROOT = C.ROOT
FPS, GAP = 30, .22
TIME_LIMIT = 6 * 3600  # Blender seconds
YELLOW = (255, 221, 0)
NOTE_PX = 54  # the assumption line: at least 5% of the picture width, readable on a phone


def beats_of(script, durs):
    """[[start, end]] per line for spoken lengths durs; the last line has no gap, so the replay starts at once."""
    t, out = 0.0, []
    for i, d in enumerate(durs):
        e = t + d + (GAP if i < len(durs) - 1 else .10); out.append([round(t, 4), round(e, 4)]); t = e
    return out


def plan(script, beats):
    return {"scene": script["scene"], "fps": FPS, "total": beats[-1][1], "beats": beats, "counter": C.counter(script), "values": C.values(script)}


def rough_beats(script):
    """Without a voice: about 2.75 words a second."""
    return beats_of(script, [len(t.split()) / 2.75 + .2 for t in [script["hook"]] + [l["text"] for l in script["lines"]]])


# ---------------------------------------------------------------- drawing
_cache = {}
def once(key, make):
    if key not in _cache: _cache[key] = make()
    return _cache[key]


def fit(text, weight, size, maxw):
    f = R.font(weight, size)
    while f.getlength(text) > maxw and size > 24: size -= 2; f = R.font(weight, size)
    return f


def question_card(text, lines=3):
    """The question, big, for the first seconds."""
    im = Image.new("RGBA", (1080, 440), (0, 0, 0, 0)); d = ImageDraw.Draw(im); f, ls = R.wrap(d, text, "Black", 112, 940, lines)
    for i, ln in enumerate(ls):
        last = i == len(ls) - 1; d.text((540, 60 + i * f.size * 1.12), ln, font=f, fill=YELLOW if last else (255, 255, 255), anchor="mm", stroke_width=11, stroke_fill=(8, 10, 20))
    return im


def plate(text, label, small):
    """The running number on a dark plate, the question small above it."""
    im = Image.new("RGBA", (1080, 330), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f = fit(small, "Bold", 42, 860); d.text((540, 28), small, font=f, fill=(255, 255, 255), anchor="mm", stroke_width=5, stroke_fill=(8, 10, 20))
    if text is None: return im
    n = fit(text, "Black", 128, 880); w = max(420, min(890, sum(max(n.getlength(x) for x in "0123456789") if c.isdigit() else n.getlength(c) for c in text)) + 90)
    d.rounded_rectangle((540 - w / 2, 66, 540 + w / 2, 286), 44, fill=(10, 14, 28, 222), outline=(255, 255, 255, 60), width=3)
    mono(d, text, 540, 150, n); d.text((540, 246), label, font=fit(label, "Bold", 40, w - 50), fill=YELLOW, anchor="mm"); return im


def mono(d, text, cx, y, f):
    """Digits on equal widths, so the number does not shake while it runs."""
    dw = max(f.getlength(c) for c in "0123456789"); ws = [dw if c.isdigit() else f.getlength(c) for c in text]; k = min(1.0, 890 / sum(ws)); x = cx - sum(ws) * k / 2
    for c, w in zip(text, ws): d.text((x + w * k / 2, y), c, font=f, fill=(255, 255, 255), anchor="mm"); x += w * k


def tag_png(text):
    """A short label under the counter that names what the picture shows."""
    im = Image.new("RGBA", (1080, 110), (0, 0, 0, 0)); d = ImageDraw.Draw(im); f = fit(text, "Bold", 54, 800); w = f.getlength(text) + 70
    d.rounded_rectangle((540 - w / 2, 8, 540 + w / 2, 100), 30, fill=YELLOW); d.text((540, 54), text, font=f, fill=(8, 10, 20), anchor="mm"); return im


def note_png(text):
    """The main assumption, up to two lines, left of the buttons of the app."""
    im = Image.new("RGBA", (1080, 160), (0, 0, 0, 0)); d = ImageDraw.Draw(im); f, ls = R.wrap(d, text, "Bold", NOTE_PX, 860, 2); ws = text.split()
    if len(ls) == 2: ls = min(([" ".join(ws[:k]), " ".join(ws[k:])] for k in range(1, len(ws))), key=lambda x: max(map(f.getlength, x)))  # no single word on line two
    for i, ln in enumerate(ls): d.text((500, 40 + i * 64), ln, font=f, fill=(255, 255, 255), anchor="mm", stroke_width=6, stroke_fill=(8, 10, 20))
    return im


def captions(script, beats):
    """[(start, end, words, highlighted index)] from the facts Shorts' caption rules, timed by word length."""
    out = []
    for i, t in enumerate([script["hook"]] + [l["text"] for l in script["lines"]]):
        if i == 0: continue  # the question card already carries the hook
        ch = F.big_chunks(t.split(), 820); tot = sum(len(w) + 1 for c in ch for w in c); a, b = beats[i]; sp = b - a - (GAP if i < len(beats) - 1 else .1); x = a
        for c in ch:
            for k, w in enumerate(c): d = sp * (len(w) + 1) / tot; out.append((x, x + d, tuple(c), k)); x += d
    return out


def cap_img(words, hi, tmp):
    p = Path(tmp) / f"cap{abs(hash((words, hi)))}.png"; F.caption_png(list(words), hi, (YELLOW, (8, 10, 20)), p, 500, 860); return Image.open(p).convert("RGBA")


def overlay(im, script, pl, caps, t, tmp):
    """Question, number, note and caption for time t on a 1080x1920 frame."""
    beats = pl["beats"]; hook_end = beats[0][1]; q = script["hook_text"]
    if t < hook_end + .05:
        pop = 1 if t > .16 else 1.0 + .10 * (1 - t / .16)  # already readable on frame 0, settles in 0.16 s
        c = once("card", lambda: question_card(q)); c = c if pop == 1 else c.resize((int(1080 * pop), int(440 * pop)))
        im.paste(c, (540 - c.width // 2, script.get("card_y", 400) - c.height // 2), c)
    else:
        r = C.count_at(pl["counter"], beats, t)
        c = once(("plate", r[2] if r else None, r[0] if r else ""), lambda: plate(r[2] if r else None, r[0] if r else "", script["title"])); im.paste(c, (0, 180), c)
        if len(_cache) > 60:
            for k in [k for k in _cache if k[0] == "plate"][:30]: del _cache[k]
        n = once("note", lambda: note_png(script["note"])); im.paste(n, (0, 1480), n)
        i = max(k for k, b in enumerate(beats) if b[0] <= t + 1e-6); x = (t - beats[i][0]) / (beats[i][1] - beats[i][0])
        for g in script["lines"][i - 1].get("tags") or [] if i else []:
            if g["at"][0] <= x <= g["at"][1]: p = once(("tag", g["text"]), lambda: tag_png(g["text"])); im.paste(p, (0, 490), p)
    for a, b, ws, hi in caps:
        if a <= t < b: c = once(("cap", ws, hi), lambda: cap_img(ws, hi, tmp)); im.paste(c, (40, 1230), c); break
    return im


# ---------------------------------------------------------------- sound
def audio(script, beats, voice_parts, wav, seed):
    total = beats[-1][1]; sr = R.SR; mix = R.pad(total + 1, np.random.default_rng(seed)) * .55; add = [(b[0], v) for b, v in zip(beats, voice_parts)]
    import sfx
    def fx(name, at, vol):
        try: x = sfx.load(name); add.append((at, np.interp(np.arange(0, len(x) / R.SR_MIX, 1 / sr), np.arange(len(x)) / R.SR_MIX, x).astype(np.float32) * vol))
        except Exception as e: print("sound skipped:", name, str(e)[:80])
    fx("impact", 0.0, .16)
    for i, l in enumerate(script["lines"], 1):
        a, b = beats[i]
        for at, name in l.get("sfx") or []: fx(name, a + at * (b - a), .30)
    pl = C.counter(script)  # soft ticks while the number runs
    for i, p in enumerate(pl):
        if not p or p.get("hold"): continue
        a, b = beats[i]; s, e = a + p["at"][0] * (b - a), a + min(1, p["at"][1]) * (b - a); k = 0
        while s + k * .11 < e: fx("tick", s + k * .11, .045); k += 1
    for at, x in add:
        i = int(max(0, at) * sr); e = min(len(mix), i + len(x)); mix[i:e] += x[:e - i]
    R.write_wav(wav, mix[:int(total * sr)]); return F.master(wav)


# ---------------------------------------------------------------- render
def blender(plan_path, frames_dir, frames="::1", scale=1, samples=6, procs=1, limit=TIME_LIMIT, extra=()):
    import blender3d
    b = blender3d.blender_bin()
    if not b: raise RuntimeError("blender is not installed")
    log = Path(frames_dir).parent / "blender.log"; ps = []
    for k in range(procs):
        sl = frames if procs == 1 else f"{k}::{procs}"
        ps.append(subprocess.Popen([b, "-b", "--factory-startup", "-noaudio", "-P", str(ROOT / "src/sim_scenes.py"), "--", "--plan", str(plan_path), "--out", str(frames_dir), "--frames", sl,
                                    "--scale", f"{scale:.4f}", "--samples", str(samples), *extra], stdout=open(f"{log}{k}", "w"), stderr=subprocess.STDOUT))
    end = time.time() + limit; codes = []
    try:
        for p in ps: codes.append(p.wait(timeout=max(5, end - time.time())))
    finally:
        for p in ps:
            if p.poll() is None: p.kill()
    text = "\n".join(Path(f"{log}{k}").read_text(errors="ignore") for k in range(procs)); print("\n".join(l for l in text.splitlines() if l.startswith("SIM") or "rror" in l or "line " in l)[-2500:])
    if any(codes): raise RuntimeError(f"blender stopped with {codes}")


def prepare(script, tts, tmp, seed=7):
    """Voice, sound mix and plan.json in tmp. Returns the plan. Raises on an unchecked number or a wrong length."""
    bad = C.check(script, final=False)
    if bad: raise ValueError(f"{script.get('id')}: {'; '.join(bad)}")
    tmp = Path(tmp); tmp.mkdir(parents=True, exist_ok=True)
    parts = [tts(x.get("say") or x["text"], script["voice"]) for x in [{"text": script["hook"], "say": script.get("hook_say")}] + script["lines"]]
    beats = beats_of(script, [len(x) / R.SR for x in parts]); pl = plan(script, beats)
    if not 18 <= pl["total"] <= 38: raise ValueError(f"{script['id']} runs {pl['total']:.1f} s, want 20 to 35")
    pl["audio"] = audio(script, beats, parts, tmp / "a.wav", seed); pl["key"] = C.render_key(script); (tmp / "plan.json").write_text(json.dumps(pl)); return pl


def finish(script, tmp, out_path):
    """Frames + sound + question, number and captions -> 1080x1920, 30 fps, -14 LUFS. A missing frame or a changed script raises."""
    tmp = Path(tmp); pl = json.loads((tmp / "plan.json").read_text()); fr = tmp / "frames"; N = int(round(pl["total"] * FPS)); _cache.clear()
    if pl["key"] != C.render_key(script): raise ValueError("the script changed after the plan was made")
    miss = [k for k in range(N) if not (fr / f"{k:05d}.jpg").exists()]
    if miss: raise RuntimeError(f"{len(miss)} frames missing, first {miss[0]}")
    caps = captions(script, pl["beats"])
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", str(tmp / "a.wav"), "-c:v", "libx264", "-preset", "slow", "-crf", "23",
                           "-pix_fmt", "yuv420p", *pl["audio"], "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(out_path)], stdin=subprocess.PIPE)
    for k in range(N):
        im = Image.open(fr / f"{k:05d}.jpg").convert("RGB"); im = im if im.size == (1080, 1920) else im.resize((1080, 1920), Image.LANCZOS)
        ff.stdin.write(overlay(im, script, pl, caps, k / FPS, tmp).tobytes())
    ff.stdin.close()
    if ff.wait(): raise RuntimeError("ffmpeg failed")
    return {"file": Path(out_path).name, "sha256": hashlib.sha256(Path(out_path).read_bytes()).hexdigest(), "key": pl["key"], "seconds": round(pl["total"], 1), "looked": ""}


def sheet(video, out, n=20, cols=5):
    """Contact sheet of n frames with their times, so a person can look before anything is posted."""
    d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)], capture_output=True, text=True).stdout)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-vf", f"fps={n / d:.6f},scale=324:-2,tile={cols}x{-(-n // cols)}", "-frames:v", "1", "-q:v", "3", str(out)], check=True)


def description(s, credit="3D pictures made in Blender for this video."):
    v = C.values(s); src = {}  # url -> number in the list
    for x in s["sources"]: src.setdefault(x["url"], (len(src) + 1, x["name"]))
    show = lambda x: f"{x:,.0f}" if x == int(x) and 1000 <= abs(x) < 1e12 or 1000 <= abs(x) < 1e6 else f"{x:.6g}"
    said = lambda x: x["quote"] if x["source"] == "assumption" else f"source {src[s['sources'][x['source']]['url']][0]}" + (f"; {x['assumed']}" if x.get("assumed") else "")
    inp = [f"{x['name'].replace('_', ' ')} = {show(v[x['name']])} {x['unit']} ({'our assumption: ' if x['source'] == 'assumption' else ''}{said(x)})" for x in s["calc"]["inputs"]]
    math_ = [f"{x['name'].replace('_', ' ')} = {x['expr'].replace('_', ' ').replace('**', '^')} = {show(v[x['name']])} {x['unit']}" for x in s["calc"]["steps"] if x["name"] not in ("million", "inches", "foot", "pat")]
    return "\n\n".join([s["title"], s["claim"] + ".", "What goes in:\n" + "\n".join(inp), "The calculation:\n" + "\n".join(math_), "Sources:\n" + "\n".join(f"{n}. {name}: {u}" for u, (n, name) in src.items()),
                        s.get("true_scale", "") or "The picture is a cartoon, not to scale.", f"The voice is AI narration. {credit}", "#facts #whatif #shorts"]).replace("<", "").replace(">", "")


def main():
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("--id", required=True); ap.add_argument("--out", default="out"); ap.add_argument("--work", default="work", help="holds <id>/plan.json, a.wav and frames/")
    ap.add_argument("--stage", choices=["all", "voice", "finish"], default="all", help="the workflow makes the frames in pieces between voice and finish"); ap.add_argument("--frames", default="", help="only these frames (list, or how many), with rough line lengths and no voice")
    ap.add_argument("--scale", type=float, default=1); ap.add_argument("--samples", type=int, default=6); ap.add_argument("--procs", type=int, default=1)
    a = ap.parse_args(); s = json.loads((C.QUEUE / f"{a.id}.json").read_text(encoding="utf-8")); out = Path(a.out); out.mkdir(parents=True, exist_ok=True); w = Path(a.work) / a.id
    if a.frames:
        b = rough_beats(s); pl = plan(s, b); d = out / a.id; shutil.rmtree(d, ignore_errors=True); d.mkdir(); (d / "plan.json").write_text(json.dumps(pl)); print("beats", b)
        fr = a.frames if "," in a.frames else ",".join(str(int(pl["total"] * FPS * (k + .5) / int(a.frames))) for k in range(int(a.frames)))
        blender(d / "plan.json", d / "frames", fr, a.scale, a.samples); caps = captions(s, b); ims = []
        for p in sorted((d / "frames").glob("0*.jpg")): im = overlay(Image.open(p).convert("RGB").resize((1080, 1920)), s, pl, caps, int(p.stem) / FPS, d); ims.append(im.resize((405, 720)))
        cols = min(5, len(ims)); sh = Image.new("RGB", (405 * cols, 720 * -(-len(ims) // cols)))
        for k, im in enumerate(ims): sh.paste(im, (405 * (k % cols), 720 * (k // cols)))
        sh.save(out / f"{a.id}-look.jpg", quality=88); print(out / f"{a.id}-look.jpg"); return
    if a.stage in ("all", "voice"):
        from make_video import tts_factory
        print(f"{a.id}: {prepare(s, tts_factory(1.05), w)['total']:.1f} s")
    if a.stage == "all": blender(w / "plan.json", w / "frames", scale=a.scale, samples=a.samples, procs=a.procs)
    if a.stage in ("all", "finish"):
        mp4 = out / f"{a.id}.mp4"; r = finish(s, w, mp4); sheet(mp4, out / f"{a.id}-sheet.jpg")
        (out / f"{a.id}-description.txt").write_text(description(s), encoding="utf-8"); (out / f"{a.id}-render.json").write_text(json.dumps(r, indent=1)); print(json.dumps(r))


if __name__ == "__main__": main()
