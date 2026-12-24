"""Speaks a script with free expressive speech engines and keeps the best of several takes per line. Runs in GitHub Actions on CPU
(.github/workflows/absurd-voice.yml). Only built-in voices or voices made by another speech engine: never a recording of a real person.

  python src/absurd_voice.py speak reading.json --out takes/NAME [--takes 3]     one wav per line, takes.json with words heard, pitch and loudness
  python src/absurd_voice.py story abs-001 --cast NAME --out takes/abs-001 [--shard 0/4]   the lines of a story with a cast of scripts/absurd/voice/casts.json
  python src/absurd_voice.py keep takes/abs-001 --out scripts/absurd/voice/abs-001/NAME [--pick 7=2] [--only 17 18]     the chosen takes as NN.ogg
reading.json: {"name", "engine", "cast": {who: {...}}, "lines": [{"who", "text", "say", "how", ...}]}. text = what the captions show and speech-to-text must
hear, say = what the engine gets (capitals, dots, [gasp]), how = the direction. The other keys go to the engine:
  qwen-design   cast.voice = description of an invented person            qwen-custom   cast.speaker = built-in speaker (Ryan, Aiden, ...)
  chatterbox    cast.prompt = {blend, text, speed, semis}: a Kokoro voice speaks the sample, none = the built-in voice; exaggeration, cfg, temp
  turbo         the same, the text may hold [laugh] [gasp] [sigh]          kokoro        cast.blend = {voice: share}; speed, semis, expand (pitch range times x)
Common: tempo (faster without a higher pitch), gain in dB (a whisper stays quiet), takes. Licences and dates: docs/absurd-shorts.md."""
import argparse, difflib, json, os, re, subprocess, sys, tempfile
from pathlib import Path
import numpy as np

SR = 24000
ROOT = Path(__file__).resolve().parent.parent
ANCHOR = "You will never believe what just happened to me today!"
NUM = (("4 50", "four fifty"), ("450", "four fifty"), ("2 99", "two ninety nine"), ("299", "two ninety nine"), ("4 60", "four sixty"), ("460", "four sixty"), ("ok", "okay"), ("gimme", "give me"))


def norm(t):
    t = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", re.sub(r"\[\w+\]", " ", t.lower().replace("'", "")).replace("-", " "))).strip()
    for a, b in NUM: t = re.sub(rf"\b{a}\b", b, t)
    return re.sub(r"([a-z])\1+", r"\1", t).split()   # Hiii and Hi, Mooo and Moo are the same word


def resample(x, sr, to=SR):
    if sr == to: return np.asarray(x, np.float32)
    import librosa; return librosa.resample(np.asarray(x, np.float32), orig_sr=sr, target_sr=to)


def trim(x, sr=SR, db=-48):
    """Cuts silence at both ends and shortens a pause inside to .35 s at most."""
    h = sr // 100; n = len(x) // h
    if n < 5: return x
    r = np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(1)); cut = max(r.max() * 10 ** (db / 20), 1e-4); on = np.flatnonzero(r > cut)
    if not len(on): return x
    keep, last = [], on[0]
    for i in range(max(0, on[0] - 5), min(n, on[-1] + 8)):
        if r[i] > cut: last = i
        if i - last <= 35: keep.append(x[i * h:(i + 1) * h])
    y = np.concatenate(keep); f = min(len(y) // 4, int(.005 * sr)); y[:f] *= np.linspace(0, 1, f); y[-f:] *= np.linspace(1, 0, f); return y


def level(x, db=-20.0):
    """Same loudness of the spoken parts for every line, then the gain of the line."""
    n = len(x) // 480; r = np.sqrt((x[:n * 480].reshape(n, 480) ** 2).mean(1)); r = r[r > r.max() * .1]; y = x * 10 ** (db / 20) / max(1e-6, float(np.sqrt((r ** 2).mean()))); return np.tanh(y * 1.05) / 1.05


def tempo(x, k):
    if abs(k - 1) < .01: return x
    import soundfile as sf
    with tempfile.TemporaryDirectory() as d:
        sf.write(f"{d}/a.wav", x, SR); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{d}/a.wav", "-af", f"atempo={k}", f"{d}/b.wav"], check=True); return sf.read(f"{d}/b.wav", dtype="float32")[0]


# ---------------------------------------------------------------- engines
class Kokoro:
    def __init__(self):
        from kokoro_onnx import Kokoro as K
        self.k = K(str(ROOT / "models/kokoro.onnx"), str(ROOT / "models/voices.bin"))
    def __call__(self, text, who, l, seed):
        v = sum(self.k.get_voice_style(n) * s for n, s in who["blend"].items()) / sum(who["blend"].values()); first = next(iter(who["blend"]))
        x, sr = self.k.create(text, voice=v.astype(np.float32), speed=l.get("speed", 1.0) * (1 + .04 * (seed % 3 - 1)), lang="en-gb" if first[0] == "b" else "en-us"); x = resample(x, sr); semi, ex = l.get("semis", who.get("semis", 0)), l.get("expand", who.get("expand", 1))
        if semi or ex != 1:
            import pyworld as pw
            y = x.astype(np.float64); f, t = pw.harvest(y, SR, f0_floor=60, f0_ceil=700); sp, ap = pw.cheaptrick(y, f, t, SR), pw.d4c(y, f, t, SR); m = np.exp(np.log(f[f > 0]).mean()) if (f > 0).any() else 1; f = np.where(f > 0, np.clip(m * (np.maximum(f, 1) / m) ** ex * 2 ** (semi / 12), 60, 900), 0)
            q = 2 ** (.35 * semi / 12); b = np.arange(sp.shape[1]); sp = np.stack([np.interp(b / q, b, r) for r in sp]).copy(order="C"); x = pw.synthesize(f, sp, ap, SR).astype(np.float32)   # the mouth gets a little smaller with a higher voice
        return x, SR


class Qwen:
    def __init__(self, kind):
        import torch
        from qwen_tts import Qwen3TTSModel
        torch.set_num_threads(os.cpu_count()); self.t, self.kind = torch, kind; self.m = Qwen3TTSModel.from_pretrained(f"Qwen/Qwen3-TTS-12Hz-1.7B-{kind}", device_map="cpu", dtype=torch.float32)
    def __call__(self, text, who, l, seed):
        self.t.manual_seed(seed); kw = dict(text=text, language="English", max_new_tokens=int(12.5 * (len(l["text"]) / 9 + 3)), temperature=l.get("temp", .9))
        w, sr = self.m.generate_voice_design(instruct=f"{who['voice']} {l.get('how', '')}".strip(), **kw) if self.kind == "VoiceDesign" else self.m.generate_custom_voice(speaker=who["speaker"], instruct=f"{who.get('voice', '')} {l.get('how', '')}".strip(), **kw)
        return w[0], sr


class Chatter:
    def __init__(self, turbo):
        import torch
        torch.set_num_threads(os.cpu_count()); self.t, self.turbo, self.p, self.k = torch, turbo, {}, None
        if turbo: from chatterbox.tts_turbo import ChatterboxTurboTTS as T
        else: from chatterbox.tts import ChatterboxTTS as T
        self.m = T.from_pretrained(device="cpu"); self.base = self.m.conds
    def prompt(self, who):
        """The sample of a voice is itself spoken by Kokoro, so no person is copied."""
        import soundfile as sf
        p = who["prompt"]; key = json.dumps(p, sort_keys=True)
        if key not in self.p:
            self.k = self.k or Kokoro(); x, _ = self.k(p["text"], p, p, 1); f = tempfile.mktemp(".wav"); sf.write(f, level(trim(x)), SR); self.p[key] = f
        return self.p[key]
    def __call__(self, text, who, l, seed):
        self.t.manual_seed(seed); kw = dict(temperature=l.get("temp", .8))
        if who.get("prompt"): kw["audio_prompt_path"] = self.prompt(who)
        else: self.m.conds = self.base
        if not self.turbo: kw.update(exaggeration=l.get("exaggeration", who.get("exaggeration", .8)), cfg_weight=l.get("cfg", who.get("cfg", .3)))
        return self.m.generate(text, **kw).squeeze(0).numpy(), self.m.sr


def engine(name): return {"kokoro": Kokoro, "qwen-design": lambda: Qwen("VoiceDesign"), "qwen-custom": lambda: Qwen("CustomVoice"), "chatterbox": lambda: Chatter(False), "turbo": lambda: Chatter(True)}[name]()


# ---------------------------------------------------------------- judge
def measure(x):
    """Pitch range (5th to 95th percentile) and spread in semitones, loudness spread in dB of the spoken parts."""
    import librosa
    f, v, _ = librosa.pyin(x.astype(np.float32), fmin=65, fmax=750, sr=SR, frame_length=2048); f = f[v & ~np.isnan(f)]; n = len(x) // 1200; r = np.sqrt((x[:n * 1200].reshape(n, 1200) ** 2).mean(1)); r = 20 * np.log10(r[r > r.max() * .03])
    s = 12 * np.log2(f / np.median(f)) if len(f) > 5 else np.zeros(2)
    return {"pitch_hz": round(float(np.median(f)), 1) if len(f) > 5 else 0, "range_st": round(float(np.percentile(s, 95) - np.percentile(s, 5)), 1), "spread_st": round(float(s.std()), 2), "loud_db": round(float(r.std()), 1) if len(r) else 0}


class Ear:
    def __init__(self, model="small.en"):
        from faster_whisper import WhisperModel
        self.m = WhisperModel(model, device="cpu", compute_type="int8")
        try:
            from resemblyzer import VoiceEncoder; self.e = VoiceEncoder("cpu", verbose=False)
        except Exception as x: print("no voice comparison:", repr(x)[:120]); self.e = None
    def words(self, x):
        y = np.concatenate([np.zeros(4800, np.float32), resample(x, SR, 16000), np.zeros(8000, np.float32)]); seg, _ = self.m.transcribe(y, word_timestamps=True, condition_on_previous_text=False, language="en")
        w = [w for s in seg for w in s.words]; self.sure = round(float(np.mean([q.probability for q in w])), 2) if w else 0.0; return [(q.word.strip(), round(max(0, q.start - .3), 2), round(max(0, q.end - .3), 2)) for q in w]
    def print_of(self, x): return None if self.e is None else self.e.embed_utterance(resample(x, SR, 16000))


def judge(ear, x, text):
    ws = ear.words(x); want, got = norm(text), norm(" ".join(w[0] for w in ws)); q = difflib.SequenceMatcher(None, want, got, autojunk=False).ratio(); dur = len(x) / SR; est = .25 + len(text) / 15
    return {"heard": " ".join(w[0] for w in ws), "words": ws, "match": round(q, 2), "seconds": round(dur, 2), "long": round(dur / est, 2), "clip": round(float((np.abs(x) > .985).mean()), 4), "sure": ear.sure, **measure(x)}


def speak(r, out, takes):
    import soundfile as sf
    out.mkdir(parents=True, exist_ok=True); eng, ear, log, ref = engine(r["engine"]), Ear(), [], {}
    for i, l in enumerate(r["lines"]):
        if not l["text"] or i % r.get("of", 1) != r.get("shard", 0): continue
        who = r["cast"][l["who"]]; rows = []
        if r.get("of", 1) > 1 and r["engine"] == "qwen-design" and l["who"] not in ref:   # a described voice differs a little every time: every machine compares with the same first sentence
            x, sr = eng(who.get("anchor", ANCHOR), who, {"text": ANCHOR}, 1); ref[l["who"]] = ear.print_of(trim(resample(np.asarray(x, np.float32).ravel(), sr)))
        for k in range(l.get("takes", takes)):
            try: x, sr = eng(l.get("say") or l["text"], who, l, 100 * i + 7 * k + r.get("seed", 1))
            except Exception as e: print(f"line {i} take {k} failed: {repr(e)[:200]}"); continue
            x = tempo(trim(resample(np.asarray(x, np.float32).ravel(), sr)), l.get("tempo", who.get("tempo", 1.0)))
            if len(x) < SR * .15: continue
            x = level(x, -20 + l.get("gain", 0)); j = judge(ear, x, l["text"]); p = ear.print_of(x); j["same"] = round(float(p @ ref[l["who"]]), 2) if p is not None and l["who"] in ref else None
            # words first, then a normal length, the same voice as before, clear speech (sure = how certain speech-to-text is), then the livelier take
            j["score"] = round(10 * j["match"] - 3 * max(0, j["long"] - 1.7) - 3 * max(0, .5 - j["long"]) - 40 * j["clip"] - 6 * max(0, .72 - (j["same"] if j["same"] is not None else 1)) + 2.5 * j["sure"] + min(j["range_st"], 16) * .09 + min(j["loud_db"], 9) * .05 - 5 * max(0, j["seconds"] / l["room"] - 1.12 if l.get("room") else 0), 2); rows.append((j["score"], k, x, j, p)); sf.write(out / f"{i:02d}-take{k}.wav", x, SR)
            print(f"line {i} take {k} {l['who']:8} {j['score']:6} match {j['match']} {j['seconds']} s range {j['range_st']} st sure {j['sure']} same {j['same']} | {j['heard']}", flush=True)
        if not rows: raise SystemExit(f"line {i}: no take")
        s, k, x, j, p = max(rows, key=lambda q: q[0]); sf.write(out / f"{i:02d}.wav", x, SR); log.append({"line": i, "who": l["who"], "text": l["text"], "take": k, **j, "all": [{"take": q[1], **q[3]} for q in rows]})
        if p is not None and l["who"] not in ref: ref[l["who"]] = p
        (out / "takes.json").write_text(json.dumps({"name": r["name"], "engine": r["engine"], "lines": log}, indent=1))
    bad = [q["line"] for q in log if q["match"] < 1]; print("words not all heard in lines", bad)


def story(sid, cast, shard=0, of=1):
    s = json.loads((ROOT / f"scripts/absurd/queue/{sid}.json").read_text(encoding="utf-8")); c = json.loads((ROOT / "scripts/absurd/voice/casts.json").read_text(encoding="utf-8"))[cast]; b = 60 / s["bpm"]
    return {"name": cast, "engine": c["engine"], "seed": c.get("seed", 1), "shard": shard, "of": of, "cast": c["cast"], "lines": [{"text": l["text"], "who": l.get("who"), "say": l.get("say"), "how": l.get("how", ""), "room": l["beats"] * b - l.get("wait", .02) + l.get("spill", .06), **l.get("voice", {})} for l in s["lines"]]}


def keep(src, out, pick=(), only=()):
    """The best take of every line as ogg; pick = "7=2" takes another one, after someone listened or looked at the list. only = these lines, the others in out
    stay as they are: so one character can keep the voice of another cast."""
    out.mkdir(parents=True, exist_ok=True); rows, f = [], out / "takes.json"; old = [q for q in json.loads(f.read_text())["lines"] if q["line"] not in only] if only else []
    for f in sorted(Path(src).rglob("takes*.json")): rows += json.loads(f.read_text())["lines"]
    want = dict(p.split("=") for p in pick); done = []
    for q in sorted((q for q in rows if not only or q["line"] in only), key=lambda q: q["line"]):
        i = q["line"]; f = next(Path(src).rglob(f"{i:02d}-take{want[str(i)]}.wav" if str(i) in want else f"{i:02d}.wav")); q = next(z for z in q["all"] if z["take"] == int(want[str(i)])) | {"line": i, "text": q["text"], "who": q["who"]} if str(i) in want else {k: v for k, v in q.items() if k != "all"}
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(f), "-c:a", "libvorbis", "-q:a", "6", str(out / f"{i:02d}.ogg")], check=True); done.append(q)
    (out / "takes.json").write_text(json.dumps({"name": out.name, "lines": sorted(old + done, key=lambda q: q["line"])}, indent=None).replace('{"line"', '\n{"line"') + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("do", choices=["speak", "story", "keep"]); ap.add_argument("what"); ap.add_argument("--out", required=True); ap.add_argument("--takes", type=int, default=3); ap.add_argument("--cast"); ap.add_argument("--shard", default="0/1"); ap.add_argument("--pick", nargs="*", default=[]); ap.add_argument("--only", nargs="*", type=int, default=[]); a = ap.parse_args()
    if a.do == "keep": keep(a.what, Path(a.out), a.pick, a.only)
    else: speak(story(a.what, a.cast, *map(int, a.shard.split("/"))) if a.do == "story" else json.loads(Path(a.what).read_text(encoding="utf-8")), Path(a.out), a.takes)
