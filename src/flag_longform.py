"""One-off long-form: "Guess All 195 Flags, Easy to Impossible" (16:9, 25-35 min), five levels of 39 flags.

Data: data/flags_master.json (193 UN members + the two observer states, one sourced "how to tell" line each), pictures in
assets/flags/world. Flag 1 is on screen in the first frame. Each flag gets 4-5 seconds, then its name; the "how to tell" line
comes only with look-alikes and in levels 4 and 5. Started by hand: `longform_quiz.py --special flags`. It is switched off
for publishing until publish_block() finds nothing in the way (see there); dry and test runs always work.
"""
import datetime as dt, functools, json, os, re, subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

import anim as A
import quiz_theme as QT
import render as R
from render import font, tone, whoosh, pad, write_wav, SR

ROOT = Path(__file__).resolve().parent.parent
W, H, FPS = 1920, 1080, 24
MASTER, ART = ROOT / "data" / "flags_master.json", ROOT / "assets" / "flags" / "world"
TAG, KIND = "flags-195", "flags195"
TITLE = "Guess All 195 Flags, Easy to Impossible"
LEVELS = ["Easy", "Medium", "Hard", "Expert", "Impossible"]
GUESS = [4.0, 4.0, 4.5, 5.0, 5.0]    # seconds to name a flag, per level
MIN_SEC, MAX_SEC = 25 * 60, 35 * 60
NEED_VIEWS, NEED_DAYS = 200, 28      # what the rebuilt quiz long-form must reach first (research/report-2026-12-22.md)
ACCENT, INK = (255, 212, 0), (18, 20, 40)
COLS = [((0, 92, 100), (0, 140, 128)), ((20, 62, 160), (30, 110, 200)), ((76, 28, 140), (128, 50, 170)),
        ((130, 56, 10), (184, 92, 20)), ((44, 8, 24), (120, 14, 44))]  # one background per level
BOX = (60, 168, 1860, 822)           # the flag fits in here
NICK = {"Dutch": "nl", "The US": "us", "The Emirates": "ae"}  # how the lines call a country, next to its own name
BANDS = [(0, "Good start"), (60, "Traveler"), (100, "Map reader"), (140, "Flag expert"), (175, "Flag legend")]


# ---------------- data ----------------
@functools.lru_cache(maxsize=1)
def master():
    return json.loads(MASTER.read_text(encoding="utf-8"))


def plan(per_level=None, n_levels=None):
    """[[flag, ...] per level], in the order of the file: every flag once."""
    out = [[f for f in master()["flags"] if f["level"] == k + 1] for k in range(len(LEVELS))]
    return [lv[:per_level] for lv in out[:n_levels]]


def has_tell(f):
    return f["level"] >= 4 or bool(f["lookalikes"])


def named(f):
    """Codes of the look-alikes that the flag's line talks about."""
    names = {x["name"]: x["code"] for x in master()["flags"]} | NICK
    return [c for n, c in names.items() if c in f["lookalikes"] and re.search(rf"\b{re.escape(n)}\b", f["tell"])]


@functools.lru_cache(maxsize=None)
def art(code):
    return Image.open(ART / f"{code}.png").convert("RGBA")


# ---------------- publishing is switched off ----------------
def publish_block(now=None, videos=None, made=None, long_status=None):
    """Why this episode may not be uploaded yet, or None. It needs a rebuilt quiz long-form (arm quiz_theme) that got
    NEED_VIEWS views within NEED_DAYS days, long uploads "allowed" on the channel, and no earlier run of this episode. The gate closes again when that video turns
    28 days old: if it reaches the views on day 27, start the run within a day."""
    now = now or dt.datetime.now(dt.timezone.utc)
    read = lambda n: json.loads((ROOT / "state" / n).read_text(encoding="utf-8")) if (ROOT / "state" / n).exists() else []
    videos = read("videos_quiz_long.json") if videos is None else videos
    made = read("made_quiz_native.json") if made is None else made
    if long_status is None:
        import long_uploads
        long_status = long_uploads.status("quiz", now)
    if any((v.get("arms") or {}).get("special") == TAG for v in videos + made): return "this one-off episode was already made"
    best = 0
    for v in videos:
        age = (now - dt.datetime.fromisoformat(v["published"])).total_seconds() / 86400 if v.get("published") else 1e9
        # the views in state are today's, so an older video cannot prove what it had after 28 days
        if (v.get("arms") or {}).get("quiz_theme") and age <= NEED_DAYS: best = max(best, v.get("views") or 0)
    if best < NEED_VIEWS: return f"no rebuilt quiz long-form has {NEED_VIEWS} views within {NEED_DAYS} days yet (best: {best})"
    if long_status != "allowed": return f"long uploads are not confirmed for the quiz channel (status: {long_status})"
    return None


def publishing():
    """True in a workflow run that would upload the result."""
    return os.environ.get("GITHUB_ACTIONS") == "true" and "true" not in (os.environ.get("TEST"), os.environ.get("DRY"))


# ---------------- timeline ----------------
def timeline(levels, voice, tts):
    """(segments, clips, chapters, seconds). Segment = (start, length, kind, data), clip = (start, samples)."""
    segs, clips, chapters, t, i = [], [], [], 0.0, 0
    n = sum(map(len, levels))
    def say(text, at):
        a = tts(text, voice); clips.append((at, a)); return at + len(a) / SR
    for k, lv in enumerate(levels):
        chapters.append((t, f"Level {k + 1}: {LEVELS[k]}"))
        if k:
            clips.append((t, whoosh(0.4)))
            end = say(f"Score check! How many of those {len(levels[k - 1])} did you get?", t + 0.3)
            end = say(f"Level {k + 1}: {LEVELS[k]}.", end + 1.2)
            du = end - t + 0.6; segs.append((t, du, "level", k)); t += du
        for f in lv:
            i += 1; g = GUESS[k]
            if i == 1: g = max(g, say(f"Can you name all {n} flags? Here is the first one.", 0.05) + 2.5)
            else: clips.append((t, whoosh(0.22, 0.12)))
            for s in (2, 1): clips.append((t + g - s, tone([1500], 0.05, 70, 0.14)))
            segs.append((t, g, "guess", i)); t += g
            clips.append((t, tone([880, 1320], 0.5, 8, 0.2)))
            end = say(f.get("say", f["name"]) + ".", t + 0.12)
            if has_tell(f): end = say(f["tell"], end + 0.15)
            du = max(1.7, end - t + (0.5 if has_tell(f) else 0.75)); segs.append((t, du, "reveal", i)); t += du
            if i == 1:
                du = say("One point for each flag you know. Keep score, it gets harder.", t + 0.05) + 0.4 - t
                segs.append((t, du, "rules", i)); t += du
    chapters.append((t, "Final score"))
    end = say(f"That was all {n} flags! Add up your five levels. How many did you get?", t + 0.4)
    a = tts("Tell us your score in the comments, and which flag got you.", voice)
    du = max(14.0, end - t + 0.6 + len(a) / SR + 0.6)
    clips.append((t + du - 0.6 - len(a) / SR, a)); segs.append((t, du, "outro", None)); t += du
    return segs, clips, chapters, t


# ---------------- drawing ----------------
class Scene:
    def __init__(self, levels, seed):
        from longform_quiz import gradient
        self.levels = levels; self.flat = [(k, f) for k, lv in enumerate(levels) for f in lv]; self.n = len(self.flat)
        self.bg = [gradient(*COLS[k], np.random.default_rng(seed + k)) for k in range(len(levels))]
        self.at = {f["code"]: i for i, (_, f) in enumerate(self.flat, 1)}

    def head(self, i):
        from longform_quiz import pill
        k, f = self.flat[i - 1]; im = self.bg[k].copy(); d = ImageDraw.Draw(im)
        pill(d, 200, 78, f"{i} / {self.n}", font("Black", 50), (255, 255, 255), INK)
        pill(d, W // 2, 78, f"LEVEL {k + 1}: {LEVELS[k].upper()}", font("Black", 50), ACCENT, INK)
        lv = self.levels[k]; j = i - sum(map(len, self.levels[:k]))
        pill(d, W - 200, 78, f"{len(lv) - j} LEFT" if len(lv) > j else "LAST ONE", font("Black", 44), (0, 0, 0), (255, 255, 255))
        d.rounded_rectangle((60, 140, W - 60, 150), 5, fill=(0, 0, 0))
        d.rounded_rectangle((60, 140, 60 + max(10, int((W - 120) * i / self.n)), 150), 5, fill=ACCENT)
        return im

    @functools.lru_cache(maxsize=4)
    def flag(self, i, scale=1.0):
        """(picture, x, y): the flag at its true proportions with a thin edge and a soft shadow, centred in BOX."""
        f = art(self.flat[i - 1][1]["code"]); x0, y0, x1, y1 = BOX
        s = min((x1 - x0) / f.width, (y1 - y0) / f.height, 1.12) * scale
        f = f.resize((round(f.width * s), round(f.height * s)), Image.LANCZOS)
        im = Image.new("RGBA", (f.width + 60, f.height + 60), (0, 0, 0, 0))
        solid = f.getextrema()[3][0] == 255
        if solid:
            im.paste((0, 0, 0, 90), (30, 40, 30 + f.width, 40 + f.height))
            ImageDraw.Draw(im).rectangle((27, 27, f.width + 32, f.height + 32), fill=(20, 20, 30, 255))  # white stripes need an edge
        im.alpha_composite(f, (30, 30))
        return im, (x0 + x1 - im.width) // 2, (y0 + y1 - im.height) // 2

    @functools.lru_cache(maxsize=3)
    def board(self, i, scale=1.0):
        """Top bar and flag; the lower part is still empty."""
        im = self.head(i).convert("RGBA"); f, x, y = self.flag(i, scale); im.alpha_composite(f, (x, max(0, y)))
        return im.convert("RGB")

    def guess(self, i, el, g):
        k = 1.0 if i == 1 or el > 0.2 else round(A.lerp(0.9, 1, A.ease_out_back(A.prog(el, 0, 0.2))), 3)
        im = (self.board(i) if k == 1.0 else self.head_flag(i, k)).copy(); d = ImageDraw.Draw(im)
        frac, left = max(0.0, 1 - el / g), max(1, int(np.ceil(g - el - 1e-6))); y = 930; hot = g - el <= 1
        d.rounded_rectangle((360, y - 22, 1440, y + 22), 22, fill=(0, 0, 0))
        if frac > 0.02: d.rounded_rectangle((360, y - 22, 360 + max(44, int(1080 * frac)), y + 22), 22, fill=(239, 68, 68) if hot else ACCENT)
        d.ellipse((1490, y - 62, 1614, y + 62), fill=(255, 255, 255))
        d.text((1552, y), str(left), font=font("Black", 74), fill=INK, anchor="mm")
        return im

    def head_flag(self, i, k):
        im = self.head(i).convert("RGBA"); f, x, y = Scene.flag.__wrapped__(self, i, k); im.alpha_composite(f, (x, max(0, y)))
        return im.convert("RGB")

    def minis(self, i):
        """The look-alikes the line talks about, but only those already asked: a small flag must not give a later answer away."""
        return [c for c in named(self.flat[i - 1][1]) if self.at.get(c, 10 ** 6) < i][:2]

    def reveal(self, i, rules=False):
        im = self.board(i).copy(); f = self.flat[i - 1][1]; d = ImageDraw.Draw(im); tell = has_tell(f) or rules
        name = f["name"].upper(); minis = [] if rules else self.minis(i)
        right = W - 60 - 230 * len(minis); cx = (60 + right) // 2 if minis else W // 2
        size = QT.fit_lines(name, "Black", 92 if tell else 112, right - 220, 130, 1, 40)[0]
        tw = d.textlength(name, font=size); y, hh = (898, 58) if tell else (940, 72)
        d.rounded_rectangle((cx - tw / 2 - 54, y - hh, cx + tw / 2 + 54, y + hh), hh, fill=(255, 255, 255))
        d.text((cx, y), name, font=size, fill=INK, anchor="mm")
        if tell:
            t = f"Keep score: {self.n} flags, one point each" if rules else f["tell"]
            ft, lines = QT.fit_lines(t, "Bold", 50, right - 100, 60, 1, 34)
            if d.textlength(t, font=ft) > right - 100: ft, lines = QT.fit_lines(t, "Bold", 42, right - 100, 104, 2, 30)
            lines = QT.balanced(t, ft, right - 100, len(lines))
            for j, l in enumerate(lines):
                d.text((cx, 1012 + (j - (len(lines) - 1) / 2) * ft.size * 1.14), l, font=ft, fill=(255, 255, 255), anchor="mm")
        for j, c in enumerate(minis):
            m = art(c); s = min(200 / m.width, 124 / m.height); m = m.resize((round(m.width * s), round(m.height * s)), Image.LANCZOS)
            mx, my = right + 30 + 230 * j + (200 - m.width) // 2, 850 + (124 - m.height) // 2
            d.rectangle((mx - 3, my - 3, mx + m.width + 2, my + m.height + 2), fill=(255, 255, 255)); im.paste(m, (mx, my), m)
            nm = next(x["name"] for x in master()["flags"] if x["code"] == c)
            d.text((right + 130 + 230 * j, 1010), nm, font=QT.fit_lines(nm, "Bold", 34, 214, 50, 1, 20)[0], fill=(255, 255, 255), anchor="mm")
        return im

    def level(self, k):
        from longform_quiz import pill
        im = self.bg[k].copy(); d = ImageDraw.Draw(im); done = len(self.levels[k - 1]); total = sum(map(len, self.levels[:k]))
        d.text((W // 2, 210), "SCORE CHECK", font=font("Black", 130), fill=(255, 255, 255), anchor="mm")
        d.text((W // 2, 350), f"How many of those {done} did you get?" + (f"  ({total} so far)" if k > 1 else ""), font=font("Bold", 62), fill=(255, 255, 255), anchor="mm")
        t = f"LEVEL {k + 1}: {LEVELS[k].upper()}"
        pill(d, W // 2, 600, t, QT.fit_lines(t, "Black", 130, 1500, 200, 1)[0], ACCENT, INK, 80, 230)
        d.text((W // 2, 810), f"{len(self.levels[k])} flags, {GUESS[k]:g} seconds each", font=font("Bold", 62), fill=(255, 255, 255), anchor="mm")
        for j in range(len(self.levels)):
            x = W // 2 + (j - (len(self.levels) - 1) / 2) * 90
            d.ellipse((x - 22, 928, x + 22, 972), fill=ACCENT if j <= k else (0, 0, 0))
        return im

    def outro(self):
        """Score table on the left; the right half stays empty for the end-screen videos (set by hand in YouTube Studio)."""
        from longform_quiz import pill
        im = self.bg[-1].copy(); d = ImageDraw.Draw(im)
        d.text((500, 120), "HOW MANY FLAGS?", font=QT.fit_lines("HOW MANY FLAGS?", "Black", 92, 860, 120, 1)[0], fill=(255, 255, 255), anchor="mm")
        for k, (band, label) in enumerate(bands(self.n)):
            y = 215 + k * 118
            d.rounded_rectangle((80, y, 920, y + 98), 46, fill=(255, 255, 255))
            d.text((124, y + 49), band, font=font("Black", 56), fill=INK, anchor="lm"); d.text((880, y + 49), label, font=font("Bold", 50), fill=INK, anchor="rm")
        pill(d, 500, 880, "COMMENT YOUR SCORE", font("Black", 56), ACCENT, INK, 44, 104)
        d.text((500, 990), "Which flag got you?", font=font("Bold", 48), fill=(255, 255, 255), anchor="mm")
        return im


def bands(n):
    """[(points, label)] over n flags; the cuts are written for 195."""
    cuts = [round(c * n / 195) for c, _ in BANDS] + [n + 1]
    return [(f"{a}-{b - 1}", lab) for a, b, (_, lab) in zip(cuts, cuts[1:], BANDS)]


def still_at(sc, segs, t):
    """The frame at second t: the same picture the video shows there."""
    st, du, kind, data = next(s for s in reversed(segs) if s[0] <= t + 1e-6)
    if kind == "guess": return sc.guess(data, max(0.0, t - st), du)
    return sc.reveal(data) if kind == "reveal" else sc.reveal(data, rules=True) if kind == "rules" else sc.level(data) if kind == "level" else sc.outro()


def frames(sc, segs, total):
    held, si = None, -1
    for fi in range(int(total * FPS)):
        t = fi / FPS
        while si + 1 < len(segs) and t >= segs[si + 1][0] - 1e-6: si += 1; held = None
        if segs[si][2] == "guess": yield still_at(sc, segs[si:si + 1], t).tobytes(); continue
        if held is None: held = still_at(sc, segs[si:si + 1], t).tobytes()  # nothing moves on the other screens
        yield held


def loudness(wav):
    """The shared loudness filter, but limiting at 192 kHz: at the voice's own rate, peaks between the samples passed the limit (+0.3 dBTP)."""
    return QT.loudness(wav).replace("alimiter", "aresample=192000,alimiter") + ",aresample=48000"


def build(levels, voice, out_path, tts, seed):
    """Render the episode. Returns (seconds, chapters)."""
    segs, clips, chapters, total = timeline(levels, voice, tts)
    audio = pad(total + 1, np.random.default_rng(seed)) * 0.7
    for at, a in clips:
        s = int(at * SR); e = min(len(audio), s + len(a)); audio[s:e] += a[: e - s]
    wav = Path(out_path).with_suffix(".wav"); write_wav(wav, audio[: int(total * SR)] * 0.9)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-i", str(wav), "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
                          "-af", loudness(wav), "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(out_path)], stdin=subprocess.PIPE)
    for raw in frames(Scene(levels, seed), segs, total): p.stdin.write(raw)
    p.stdin.close(); p.wait(); wav.unlink()
    if p.returncode: raise RuntimeError("ffmpeg failed")
    return total, chapters


THUMB_FLAG = "ki"


def thumbnail(path, n=195):
    """1280x720: one hard flag over the whole picture and "195?"."""
    f = art(THUMB_FLAG).convert("RGB"); s = max(1280 / f.width, 720 / f.height)
    f = f.resize((round(f.width * s), round(f.height * s)), Image.LANCZOS); x = (f.width - 1280) // 2
    im = f.crop((x, 0, x + 1280, 720)); d = ImageDraw.Draw(im); t = f"{n}?"; ft = font("Black", 300)
    d.text((44, 700), t, font=ft, fill=ACCENT, stroke_width=18, stroke_fill=(0, 0, 0), anchor="ls")
    im.save(path, quality=92)


# ---------------- texts ----------------
def description(levels, chapters, ts):
    n = sum(map(len, levels))
    return (f"Can you name all {n} flags of the world? Five levels of {len(levels[0])}, from easy to impossible. You get 4 to 5 seconds for each flag, "
            "then the name. For flags that look alike, and for every flag in the last two levels, you also hear how to tell it apart. "
            "Keep score and comment your total!\n\n"
            "Chapters:\n" + "\n".join(f"{ts(s)} {lbl}" for s, lbl in chapters)
            + "\n\nWhy 195? We count the 193 member states of the United Nations and its two observer states, Vatican City and Palestine. "
              "Kosovo, Taiwan and other places that are not on that list are not in this quiz.\n\n"
              "About some flags: Afghanistan is shown with the black, red and green flag of the Islamic Republic, the government before August 2021. "
              "The Taliban, who run the country, fly a different one. Peru, Costa Rica, Bolivia, Haiti and a few others are shown with their coat of arms, the version the state uses. "
              "Which flag is easy or hard is our own estimate.\n\n"
              "Flags checked in December 2026. Flag drawings: github.com/hampusborgos/country-flags (public domain) and, for Kyrgyzstan, "
              "github.com/lipis/flag-icons (MIT License, Copyright (c) 2013 Panayiotis Lipiridis). "
              "Descriptions checked against the archived CIA World Factbook.\n\n"
              "#flagquiz #flags #geographyquiz #guesstheflag #quiz")


def make(a, seed, rng, ep, made, made_p, out, now):
    """longform_quiz.py --special flags. Never falls back to another episode: whoever starts it wants this one or nothing."""
    from longform_quiz import ts, VOICES
    from make_video import tts_factory
    why = publish_block(now, made=made)
    print(f"flags episode: publishing {'is blocked: ' + why if why else 'allowed'}")
    if why and publishing(): raise SystemExit(f"flags episode is switched off: {why}. Run it with upload=false for a dry render.")
    levels = plan(a.per_round, a.rounds); n = sum(map(len, levels)); full = n == len(master()["flags"])
    voice = rng.choice(VOICES); raw, memo = tts_factory(1.1), {}
    def tts(text, v):
        if (text, v) not in memo: memo[(text, v)] = raw(text, v)
        return memo[(text, v)]
    est = timeline(levels, voice, tts)[3]; print(f"flags plan: {n} flags in {len(levels)} levels = {est:.0f} s")
    if full and not MIN_SEC <= est <= MAX_SEC: raise SystemExit(f"{est:.0f} s is outside {MIN_SEC}-{MAX_SEC} s")
    stamp = now.strftime("%Y%m%d-%H%M"); mp4, jpg = out / f"longquiz-flags-{stamp}.mp4", out / f"longquiz-flags-{stamp}.jpg"
    dur, chapters = build(levels, voice, mp4, tts, seed)
    thumbnail(jpg)
    arms = {"special": TAG, "lq_len": KIND, "format": "longform_native", "theme": KIND, "voice": voice, "thumb_style": KIND}  # own values: no bandit arm
    meta = {"file": mp4.name, "thumbnail": jpg.name, "title": TITLE, "alt_title": "Can You Name All 195 Country Flags?",
            "description": description(levels, chapters, ts), "category": "Trivia", "seed": seed, "arms": arms, "duration": round(dur, 1),
            "rounds": LEVELS[: len(levels)], "special": TAG,
            "tags": ["flag quiz", "guess the flag", "all flags of the world", "195 flags", "flags quiz easy to hard", "country flags quiz",
                     "world flags", "geography quiz", "guess the country by flag", "flags that look alike", "quiz"],
            "tiktok_caption": "Can you name all 195 flags? #flags #geography #quiz"}
    (out / f"longquiz-flags-{stamp}.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    made.append({"ep": ep, "title": TITLE, "arms": arms, "special": TAG, "created": now.isoformat()})
    made_p.write_text(json.dumps(made, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"video": str(mp4), "duration": meta["duration"], "title": TITLE, "special": TAG}, ensure_ascii=False))
    return meta
