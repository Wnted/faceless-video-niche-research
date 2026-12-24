"""Makes one absurd 3D story: voice, plan, Blender frames (src/absurd_scenes.py), then captions of one to three words, sounds and a quiet tune.

  python src/absurd_shorts.py --id abs-001 --out out                 # dry render, nothing is uploaded; .github/workflows/absurd-shorts.yml splits the frames
  python src/absurd_shorts.py --id abs-001 --look 2 --scale .4       # contact sheet, 2 frames of every shot, no voice needed
  python src/absurd_shorts.py --id abs-001 --look 2 --only cow_scale,sold
Rules, switch and verdict: src/absurd_core.py, docs/absurd-shorts.md."""
import datetime as dt, hashlib, json, os, random, re, shutil, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

import render as R
import facts as F
import absurd_core as C
import absurd_beat as B

ROOT = C.ROOT
FPS, GAP, CAP_Y = 30, .16, 1280
SPEED = 1.0


def plan(s, durs):
    """Times for spoken lengths durs (None or 0 for a silent line): lines [[start, end of the words, end]] and shots with absolute times."""
    t, lines, shots = 0.0, [], []
    for l, d in zip(s["lines"], durs):
        d = d or 0.0; e = t + d + (GAP if d else 0) + l.get("hold", 0); lines.append([round(t, 4), round(t + d, 4), round(e, 4)]); sp = d or e - t
        cuts = [t + x[1] * sp for x in l["shots"]] + [e]
        shots += [{"shot": x[0], "a": round(a, 4), "b": round(b, 4)} for x, a, b in zip(l["shots"], cuts, cuts[1:])]; t = e
    return {"scene": "absurd", "fps": FPS, "total": round(t, 4), "beats": [[a, c] for a, _b, c in lines], "lines": lines, "shots": shots}


def rough(s): return B.plan(s) if s.get("bpm") else plan(s, [len(l["text"]) / 15.5 + .15 if l["text"] else 0 for l in s["lines"]])


# ---------------------------------------------------------------- captions
def chunks(text, maxw=860, size=104):
    """One to three words at a time; a comma or full stop ends a group."""
    f = R.font("Black", size); out, cur = [], []
    for w in text.split():
        if cur and (len(cur) == 3 or f.getlength(" ".join(cur + [w])) > maxw or sum(map(len, cur)) >= 11): out.append(cur); cur = []
        cur.append(w)
        if w[-1] in ".,!?": out.append(cur); cur = []
    return out + ([cur] if cur else [])


def captions(s, pl):
    """[(start, end, text)], timed by word length inside the spoken line. The last one of a line stays a moment."""
    out = []
    for l, (a, b, e) in zip(s["lines"], pl["lines"]):
        if not l["text"]: continue
        ch = chunks(l["text"]); ln = lambda c: sum(len(w) + 1.5 + (4 if w[-1] in ".,!?" else 0) for w in c); tot = sum(map(ln, ch)) - 4 * (l["text"][-1] in ".,!?"); x = a
        for i, c in enumerate(ch): y = min(b, x + (b - a) * ln(c) / tot); y = min(e, b + .35) if i == len(ch) - 1 else y; out.append((x, y, " ".join(c).rstrip(".,"))); x = y
    return out


_cap = {}
def cap_img(text):
    if text not in _cap:
        size = 104; f = R.font("Black", size)
        while f.getlength(text) > 900: size -= 4; f = R.font("Black", size)
        im = Image.new("RGBA", (1080, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.text((540, 106), text, font=f, fill=(0, 0, 0, 110), anchor="mm", stroke_width=13, stroke_fill=(0, 0, 0, 110)); d.text((540, 100), text, font=f, fill=(255, 255, 255), anchor="mm", stroke_width=10, stroke_fill=(16, 12, 20)); _cap[text] = im
    return _cap[text]


def cap_y(s, pl, t):
    """Height of the caption: "cap" of the line for a shot that needs the usual place itself."""
    return next((l["cap"] for l, (a, _b, e) in zip(s["lines"], pl["lines"]) if a <= t < e and l.get("cap")), CAP_Y)


def overlay(im, caps, t, y=CAP_Y):
    for a, b, text in caps:
        if a <= t < b:
            q = min(1, (t - a) / .10); c = cap_img(text); k = .86 + .14 * q
            if k < 1: c = c.resize((int(1080 * k), int(200 * k)), Image.BILINEAR)
            im.paste(c, (540 - c.width // 2, y - c.height // 2), c); break
    return im


def painter(s, pl):
    """draw(picture, frame) puts the captions (and the effects of the fast kind) on a frame."""
    if s.get("bpm"): caps = B.captions(s, pl); return lambda im, k: B.caption(B.effects(im, pl, k), caps, k / FPS, cap_y(s, pl, k / FPS))
    caps = captions(s, pl); return lambda im, k: overlay(im, caps, k / FPS, cap_y(s, pl, k / FPS))


# ---------------------------------------------------------------- sound
def audio(s, pl, parts, wav):
    import absurd_sfx as X
    sr = X.SR; n = int(pl["total"] * sr); mix = np.zeros(n + sr, np.float32)
    def put(x, t, v): i = int(max(0, t) * sr); e = min(len(mix), i + len(x)); mix[i:e] += x[:e - i] * v
    up = lambda x: np.interp(np.arange(0, len(x) / R.SR, 1 / sr), np.arange(len(x)) / R.SR, x).astype(np.float32)
    voice = np.zeros_like(mix)
    for (a, _b, _e), p in zip(pl["lines"], parts):
        if p is not None: y = up(p); i = int(a * sr); voice[i:i + len(y)] += y[:len(voice) - i]
    env = np.convolve(np.abs(voice[::480]), np.ones(18) / 18, "same"); duck = 1 - .45 * np.clip(np.interp(np.arange(len(mix)) / 480, np.arange(len(env)), env) / .06, 0, 1)
    end = next((q["a"] for q in pl["shots"] if q["shot"] == "lights_out"), pl["total"] - .15); b = X.bed(pl["total"], s.get("seed", 0)); b[int(end * sr):] = 0   # the tune stops dead with the light
    mix[:len(b)] += b * .105 * duck[:len(b)]; mix += voice
    for l, (a, b_, e) in zip(s["lines"], pl["lines"]):
        for at, name, vol in l.get("sfx") or []: put(X.load(name), a + at * ((b_ - a) or (e - a)), vol * 1.15)
    R.write_wav(wav, np.tanh(mix[:n] * .9) / .95, sr); return F.master(wav)


# ---------------------------------------------------------------- render
def blender(plan_path, frames_dir, frames="::1", scale=1.0, samples=8):
    import blender3d
    b = blender3d.blender_bin()
    if not b: raise RuntimeError("blender is not installed")
    r = subprocess.run([b, "-b", "--factory-startup", "-noaudio", "-P", str(ROOT / "src/absurd_scenes.py"), "--", "--plan", str(plan_path), "--out", str(frames_dir), "--frames", frames, "--scale", f"{scale:.4f}", "--samples", str(samples)], capture_output=True, text=True, timeout=6 * 3600)
    text = r.stdout + r.stderr; print("\n".join(l for l in text.splitlines() if l.startswith("SIM") or "rror" in l and "EGL" not in l or "line " in l)[-3000:])
    if r.returncode: raise RuntimeError(f"blender stopped with {r.returncode}")


def prepare(s, tts, tmp):
    bad = C.check(s)
    if bad: raise ValueError(f"{s.get('id')}: {'; '.join(bad)}")
    tmp = Path(tmp); tmp.mkdir(parents=True, exist_ok=True)
    if s.get("bpm"):
        import absurd_sfx as X
        parts, info = B.voices(s, X.SR); pl = B.plan(s, info); print("lines made faster:", {i: q["faster"] for i, q in enumerate(info) if q and q["faster"] > 1}); pl["audio"] = B.mix(s, pl, parts, tmp / "a.wav", X.SR); pl["key"] = C.render_key(s); (tmp / "plan.json").write_text(json.dumps(pl)); return pl
    parts = [tts(l.get("say") or l["text"], s["voice"]) if l["text"] else None for l in s["lines"]]
    pl = plan(s, [None if p is None else len(p) / R.SR for p in parts])
    if not 35 <= pl["total"] <= 60: raise ValueError(f"{s['id']} runs {pl['total']:.1f} s, want 35 to 60")
    pl["audio"] = audio(s, pl, parts, tmp / "a.wav"); pl["key"] = C.render_key(s); (tmp / "plan.json").write_text(json.dumps(pl)); return pl


def finish(s, tmp, out_path):
    """Frames + sound + captions -> 1080x1920, 30 fps, -14 LUFS. A missing frame or a script or scene changed since the plan raises."""
    tmp = Path(tmp); pl = json.loads((tmp / "plan.json").read_text()); fr = tmp / "frames"; N = int(round(pl["total"] * FPS))
    if pl["key"] != C.render_key(s): raise ValueError("the script or the scenes changed after the plan was made")
    miss = [k for k in range(N) if not (fr / f"{k:05d}.jpg").exists()]
    if miss: raise RuntimeError(f"{len(miss)} frames missing, first {miss[0]}")
    draw = painter(s, pl); ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", str(tmp / "a.wav"), "-c:v", "libx264", "-preset", "slow", "-crf", "22",
                           "-pix_fmt", "yuv420p", *pl["audio"], "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(out_path)], stdin=subprocess.PIPE)
    for k in range(N):
        im = Image.open(fr / f"{k:05d}.jpg").convert("RGB"); im = im if im.size == (1080, 1920) else im.resize((1080, 1920), Image.LANCZOS); ff.stdin.write(draw(im, k).tobytes())
    ff.stdin.close()
    if ff.wait(): raise RuntimeError("ffmpeg failed")
    return {"file": Path(out_path).name, "sha256": hashlib.sha256(Path(out_path).read_bytes()).hexdigest(), "text": C.text_key(s), "key": pl["key"], "seconds": round(pl["total"], 1), "shots": len(pl["shots"]), "looked": "", "heard": "", "approved": ""}


def tile(ims, out, cols, w=270):
    h = w * 16 // 9; sh = Image.new("RGB", (cols * w, -(-len(ims) // cols) * (h + 22)), (18, 18, 22)); d = ImageDraw.Draw(sh); f = R.font("Bold", 15)
    for k, (im, name) in enumerate(ims): x, y = k % cols * w, k // cols * (h + 22); sh.paste(im.resize((w, h), Image.LANCZOS), (x, y)); d.text((x + 5, y + h + 3), name, font=f, fill=(230, 230, 230))
    sh.save(out, quality=88)


def sheets(video, pl, out, stem):
    """Two sheets for the review: every shot (at 30 and 80 percent) and the first 3 seconds frame by frame."""
    def grab(ns):
        sel = "+".join(f"eq(n\\,{n})" for n in ns); r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(video), "-vf", f"select='{sel}',scale=540:960", "-vsync", "0", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout; z = 540 * 960 * 3; return [Image.frombytes("RGB", (540, 960), r[i * z:(i + 1) * z]) for i in range(len(r) // z)]
    want = sorted({int((p["a"] + q * (p["b"] - p["a"])) * FPS): f"{p['shot']} {p['a'] + q * (p['b'] - p['a']):.1f} s" for p in pl["shots"] for q in (.3, .8)}.items())
    tile(list(zip(grab([n for n, _ in want]), [x for _, x in want])), Path(out) / f"{stem}-shots.jpg", 8); tile(list(zip(grab(range(90)), [f"{k / FPS:.2f} s" for k in range(90)])), Path(out) / f"{stem}-first3s.jpg", 15, 135)


def description(s):
    return "\n\n".join([s["title"], C.LABEL, "3D animation made in Blender, spoken by an AI voice. Sound effects and music are our own (CC0).", "#absurd #animation #shorts"])


def make(a, seed, made, made_p, path, s):
    """The finished video of a story in place of a normal Short (called by make_video.make_facts, only with the switch on). False on any fault."""
    ch, mp4 = a.channel, None
    try:
        import facts, guard
        ready = C.READY / s["render"]["file"]; arms = {"format": "absurd", "absurd_voice": s["voice"]}; fp = guard.fingerprint(s["title"], hook_layout="absurd", caption_look="absurd", voice=s["voice"], theme_format="absurd")
        out = ROOT / a.out; out.mkdir(exist_ok=True); mp4 = out / f"{ch}-{dt.datetime.now(dt.timezone.utc):%Y%m%d-%H%M}.mp4"; shutil.copyfile(ready, mp4)
        meta = {"file": mp4.name, "title": f"{s['title']} #absurd #shorts", "description": description(s), "category": "absurd", "seed": seed, "arms": arms, "fp": fp, "duration": s["render"]["seconds"], "tiktok_caption": f"{s['title']} #absurd #3danimation #comedy", "ai_label": True, "yt_category": "24", "tags": s["tags"], "script": s["id"]}
        mp4.with_suffix(".json").write_text(json.dumps(meta, indent=2))
    except Exception as e:
        print("absurd story failed, making the normal Short:", repr(e)[:300])
        if mp4: mp4.unlink(missing_ok=True); mp4.with_suffix(".json").unlink(missing_ok=True)
        return False
    made.append({"ep": len(made) + 1, "title": meta["title"], "arms": arms, "fp": fp, "script": s["id"], "created": dt.datetime.now(dt.timezone.utc).isoformat()}); made_p.write_text(json.dumps(made, indent=1)); facts.mark_done(path); ready.unlink(missing_ok=True)
    if os.environ.get("TIKTOK_MODE", "inbox") != "direct": print(f"::warning title=Label this TikTok by hand::{meta['title']} goes to the TikTok inbox without a label. Switch 'AI-generated content' on before posting it.")
    print(json.dumps({"video": str(mp4), "duration": meta["duration"], "title": meta["title"]})); return True


def listen(video, s, out):
    """Speech-to-text of the finished video next to the script, word by word. A machine check: no person listens here."""
    from faster_whisper import WhisperModel
    import difflib, subprocess
    import numpy as np
    pcm = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32)  # decoded here: faster-whisper's own reader breaks on newer PyAV
    seg, _ = WhisperModel("small.en", device="cpu", compute_type="int8").transcribe(pcm, word_timestamps=True, condition_on_previous_text=False, vad_filter=False); ws = [w for x in seg for w in x.words]
    norm = lambda t: re.sub(r"[^a-z0-9 ]", "", t.lower().replace("-", " ")).split(); want, got = norm(" ".join(l["text"] for l in s["lines"])), norm(" ".join(w.word for w in ws)); m = difflib.SequenceMatcher(None, want, got, autojunk=False); diff = [f"{' '.join(want[a:b]) or '-'} -> {' '.join(got[c:d]) or '-'}" for op, a, b, c, d in m.get_opcodes() if op != "equal"]
    text = f"{s['id']} words that match: {sum(x.size for x in m.get_matching_blocks())} of {len(want)}\nheard: {' '.join(w.word.strip() for w in ws)}\ndifferences:\n" + "\n".join(diff) + "\ntimes: " + " ".join(f"{w.start:.2f}:{w.word.strip()}" for w in ws) + "\n"; (Path(out) / f"{s['id']}-heard.txt").write_text(text); print(text)


def main():
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("--id", required=True); ap.add_argument("--out", default="out"); ap.add_argument("--work", default="work"); ap.add_argument("--stage", choices=["all", "voice", "finish", "listen"], default="all")
    ap.add_argument("--look", type=int, default=0, help="contact sheet with so many frames of every shot, no voice"); ap.add_argument("--only", default="", help="with --look: only these shots"); ap.add_argument("--scale", type=float, default=1); ap.add_argument("--samples", type=int, default=8)
    a = ap.parse_args(); s = json.loads((C.QUEUE / f"{a.id}.json").read_text(encoding="utf-8")); out = Path(a.out); out.mkdir(parents=True, exist_ok=True); w = Path(a.work) / a.id
    if a.look:
        pl = rough(s); d = out / a.id; shutil.rmtree(d, ignore_errors=True); d.mkdir(); (d / "plan.json").write_text(json.dumps(pl)); draw = painter(s, pl); only = set(a.only.split(",")) - {""}
        want = {int((p["a"] + (k + .5) / a.look * (p["b"] - p["a"])) * FPS): f"{p['shot']} {(k + .5) / a.look:.2f}" for p in pl["shots"] if not only or p["shot"] in only for k in range(a.look)}
        blender(d / "plan.json", d / "frames", ",".join(map(str, sorted(want))) + ("," if len(want) == 1 else ""), a.scale, a.samples) if len(want) > 1 else None
        tile([(draw(Image.open(d / "frames" / f"{k:05d}.jpg").convert("RGB").resize((1080, 1920)), k), want[k]) for k in sorted(want)], out / f"{a.id}-look.jpg", 8 if len(want) > 12 else 6); print(f"{pl['total']:.1f} s", out / f"{a.id}-look.jpg"); return
    if a.stage in ("all", "voice"):
        from make_video import tts_factory
        print(f"{a.id}: {prepare(s, None if s.get('bpm') else tts_factory(SPEED), w)['total']:.1f} s")
    if a.stage == "all": blender(w / "plan.json", w / "frames", scale=a.scale, samples=a.samples)
    if a.stage in ("all", "finish"):
        mp4 = out / f"{a.id}.mp4"; r = finish(s, w, mp4); pl = json.loads((w / "plan.json").read_text()); sheets(mp4, pl, out, a.id); (out / f"{a.id}-description.txt").write_text(description(s), encoding="utf-8"); (out / f"{a.id}-render.json").write_text(json.dumps(r, indent=1)); print(json.dumps(r))
    if a.stage == "listen": listen(out / f"{a.id}.mp4", s, out)


if __name__ == "__main__": main()
