"""Native weekly long-form 16:9 trivia quiz. The standard English episode is one theme from our own bank (src/quiz_theme.py, ~13 min);
when no theme has enough unused questions it is the old mixed one: 50 questions in 5 category rounds (~10-12 min).
The "long" arm (8 rounds x 12, 19-25 min) also uses our own bank (own_mixed_rounds) and keeps whole themes for standard episodes;
when the own bank cannot fill it, it falls back to a standard episode.
Seasons (SEASONS, UTC, once each): Christmas Nov 15-Dec 24 (data/christmas_trivia.json), New Year's Eve Dec 21-Jan 1
after Christmas is made (data/newyear_trivia.json), Super Bowl Jan 10-Feb 14 (data/superbowl_trivia.json), then
Valentine's Jan 10-Feb 14 (data/valentines_trivia.json), St. Patrick's Feb 15-Mar 17 (data/stpatricks_trivia.json),
then Easter (4 weeks before -> Easter Sunday, computed per year; data/easter_trivia.json);
--special <season>|none forces / disables. --special flags = the one-off with all 195 flags (src/flag_longform.py).
--special pub = the five-round pub quiz (src/pub_quiz.py), only by hand.

Long-form pays far more per view than Shorts ($2-10/1k vs $0.03-0.07) and >8 min allows mid-roll ads.
Usage: python src/longform_quiz.py [--out out] [--seed N] [--per-round 10] [--rounds 5] [--theme Space]
Writes out/long-<stamp>.mp4, .jpg (thumbnail) and .json (metadata for upload_youtube.py).
"""
import argparse, datetime as dt, json, os, random, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).parent))
import questions as Q
import thumbs
import titles
import render as R
from render import font, wrap, center_text, tone, whoosh, pad, write_wav, THEMES, DIFF_COL, GREEN, SR

ROOT = Path(__file__).resolve().parent.parent
W, H, FPS = 1920, 1080, 24
CD = 5.0  # countdown seconds, Spanish quiz
CDS = {"easy": 3.0, "medium": 4.0, "hard": 6.0}  # countdown seconds by difficulty, all English episodes
CD_TEXT = "3 to 6"  # the same in words for the description
VOICES = ["am_michael", "af_heart", "am_adam", "bm_george"]
HOOKS = ["How Smart Are You?", "Can You Score 40+?", "How Many Can You Get?",
         "Test Your Brain", "Can You Get Them All?"]  # nothing here may claim what other people score
ROUND_POOL = ["Geography", "Science", "History", "Animals", "Movies", "Music", "Sports"]
TIERS = [("0-19", "Keep practicing"), ("20-29", "Not bad"), ("30-39", "Smart"),
         ("40-46", "Genius"), ("47-50", "Trivia legend")]
# Spanish (--lang es): every on-screen / spoken string. English keeps the constants above.
ES = dict(
    hooks=["¿Qué tan listo eres?", "¿Puedes acertar más de 40?", "¿Cuántas puedes acertar?",
           "Pon a prueba tu cerebro", "¿Puedes acertarlas todas?"],
    voices=["ef_dora", "em_alex", "em_santa"],
    tiers=[("0-19", "Sigue practicando"), ("20-29", "Nada mal"), ("30-39", "Listo"),
           ("40-46", "Genio"), ("47-50", "Leyenda del quiz")],
    intro1="{n} PREGUNTAS", intro2="QUIZ DE CULTURA GENERAL",
    meta="{r} RONDAS  •  DE FÁCIL A DIFÍCIL  •  {c} SEGUNDOS CADA UNA", pen="¡Toma papel y lápiz y lleva la cuenta!",
    round="RONDA {r}", qrange="Preguntas {a}-{b}", howmany="¿CUÁNTAS ACERTASTE?", comment="¡Comenta tu puntaje!",
    sub="Suscríbete para un quiz nuevo cada semana", question="PREGUNTA {i} / {n}",
    diff={"easy": "FÁCIL", "medium": "MEDIA", "hard": "DIFÍCIL"}, thumb_n="{n} PREGUNTAS",
    say_intro="¡Bienvenido al quiz de cultura general de {n} preguntas! {hook} Hay {r} rondas, y cada una va de fácil a difícil. "
              "Toma papel y lápiz, lleva la cuenta y cuéntame tu total en los comentarios.",
    say_round="Ronda {r}. {name}.", say_q="Pregunta {i}. {q}", say_a="La respuesta es {a}.",
    say_out="¡Y llegamos al final del quiz! ¿Cuántas acertaste? Comenta tu puntaje y suscríbete para un quiz nuevo cada semana.",
    chap_intro="Introducción", chap_round="Ronda {r}: {name}", chap_final="Resultado final")


def gradient(top, bottom, rng, w=W, h=H):
    y = np.linspace(0, 1, h)[:, None, None]
    arr = (np.array(top) * (1 - y) + np.array(bottom) * y).repeat(w, 1).astype(np.float32)
    img = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
    glow = Image.new("L", (w, h), 0); g = ImageDraw.Draw(glow)
    for _ in range(6):
        x, yy, r = rng.integers(0, w), rng.integers(0, h), rng.integers(180, 420)
        g.ellipse((x - r, yy - r, x + r, yy + r), fill=int(rng.integers(25, 55)))
    glow = glow.filter(ImageFilter.GaussianBlur(100))
    return Image.composite(Image.new("RGB", (w, h), (255, 255, 255)), img, glow)


def pill(d, cx, cy, text, f, fill, txt, padx=36, h=84):
    tw = d.textlength(text, font=f)
    d.rounded_rectangle((cx - tw / 2 - padx, cy - h / 2, cx + tw / 2 + padx, cy + h / 2), h // 2, fill=fill)
    d.text((cx, cy), text, font=f, fill=txt, anchor="mm")


class Scene:
    def __init__(self, theme, rng, n, rounds, es=None, tiers=TIERS):
        self.t, self.n, self.rounds, self.es, self.tiers = theme, n, rounds, es, tiers
        self.bg = gradient(theme[0], theme[1], rng)

    def _im(self):
        im = self.bg.copy(); return im, ImageDraw.Draw(im)

    def intro(self, hook):  # Spanish only: English episodes start at question 1
        im, d = self._im(); es = self.es
        center_text(d, [es["intro1"].format(n=self.n), es["intro2"]], font("Black", 112), W // 2, 170, (255, 255, 255),
                    gap=1.05, stroke=8, stroke_fill=(0, 0, 0))
        pill(d, W // 2, 600, hook.upper(), font("Black", 70), self.t[3], self.t[4], 50, 120)
        d.text((W // 2, 740), es["meta"].format(r=len(self.rounds), c=int(CD)), font=font("Bold", 52), fill=(255, 255, 255), anchor="mm")
        d.text((W // 2, 830), es["pen"], font=font("Bold", 52), fill=(255, 255, 255), anchor="mm")
        return im

    def score(self, i, q, rname):
        """The reveal of question 1 plus a "keep score" pill, shown while the voice explains the quiz."""
        im = self.question(i, q, rname, reveal=True)
        pill(ImageDraw.Draw(im), W // 2, self.timer_y + 42, f"KEEP SCORE  •  {self.n} QUESTIONS  •  {len(self.rounds)} ROUNDS",
             font("Black", 54), self.t[3], self.t[4], 50, 104)
        return im

    def round_card(self, r, name, first, last):
        im, d = self._im()
        d.text((W // 2, 300), self.es["round"].format(r=r) if self.es else f"ROUND {r}", font=font("Black", 110), fill=(255, 255, 255), anchor="mm",
               stroke_width=6, stroke_fill=(0, 0, 0))
        size = 120  # shrink long names (e.g. "TRADITIONS AROUND THE WORLD") to fit the frame; normal round names never shrink
        while size > 60 and d.textlength(name.upper(), font=font("Black", size)) + 140 > W - 100: size -= 4
        pill(d, W // 2, 500, name.upper(), font("Black", size), self.t[3], self.t[4], 70, 190)
        d.text((W // 2, 700), self.es["qrange"].format(a=first, b=last) if self.es else f"Questions {first}-{last}", font=font("Bold", 58), fill=(255, 255, 255), anchor="mm")
        return im

    def outro(self):
        im, d = self._im()
        d.text((W // 2, 130), self.es["howmany"] if self.es else "HOW MANY DID YOU GET?", font=font("Black", 104), fill=(255, 255, 255), anchor="mm",
               stroke_width=6, stroke_fill=(0, 0, 0))
        for k, (rng_, label) in enumerate(self.tiers):
            y = 260 + k * 112
            d.rounded_rectangle((520, y, 1400, y + 92), 46, fill=(255, 255, 255))
            d.text((560, y + 46), rng_, font=font("Black", 54), fill=self.t[4], anchor="lm")
            d.text((1360, y + 46), label, font=font("Bold", 50), fill=self.t[4], anchor="rm")
        pill(d, W // 2, 900, self.es["comment"] if self.es else "Comment your score!", font("Black", 66), self.t[3], self.t[4], 50, 120)
        d.text((W // 2, 1010), self.es["sub"] if self.es else "Subscribe for a new quiz every week", font=font("Bold", 50), fill=(255, 255, 255), anchor="mm")
        return im

    @staticmethod
    def category_size(d, ql, name, dl):
        """Font size (46, smaller for long round names) that keeps the category pill clear of its two neighbours."""
        left = 300 + d.textlength(ql, font=font("Black", 50)) / 2 + 36
        right = W - 240 - d.textlength(dl, font=font("Black", 46)) / 2 - 36
        half = min(W // 2 + 120 - left, right - (W // 2 + 120)) - 36 - 12  # own padding + 12 px gap
        size = 46
        while size > 24 and d.textlength(name, font=font("Black", size)) / 2 > half: size -= 1
        return size

    def question(self, i, q, rname, reveal=False):
        th = self.t; im, d = self._im()
        ql = self.es["question"].format(i=i, n=self.n) if self.es else f"QUESTION {i} / {self.n}"
        dl = self.es["diff"][q["difficulty"]] if self.es else q["difficulty"].upper()
        pill(d, 300, 80, ql, font("Black", 50), (255, 255, 255), th[4])
        pill(d, W // 2 + 120, 80, rname.upper(), font("Black", self.category_size(d, ql, rname.upper(), dl)), th[3], th[4])
        pill(d, W - 240, 80, dl, font("Black", 46), DIFF_COL[q["difficulty"]], (255, 255, 255))
        d.rounded_rectangle((60, 146, W - 60, 158), 6, fill=(70, 70, 95))
        d.rounded_rectangle((60, 146, 60 + int((W - 120) * i / self.n), 158), 6, fill=th[3])
        f, lines = wrap(d, q["q"], "Black", 68, 1560, 3, min_size=40)
        ch = int(len(lines) * f.size * 1.2 + 90)
        d.rounded_rectangle((120, 195, W - 120, 195 + ch), 44, fill=th[2])
        center_text(d, lines, f, W // 2, 240, th[4], gap=1.2)
        y0 = 195 + ch + 40
        for k, opt in enumerate(q["options"]):
            x, y = (120 if k % 2 == 0 else 980), y0 + (k // 2) * 150
            correct = opt == q["answer"]
            fill, txt, badge = th[5], th[4], th[3]
            if reveal:
                fill, txt, badge = (GREEN, (255, 255, 255), (255, 255, 255)) if correct else ((70, 70, 85), (170, 170, 180), R.RED_DIM)
            d.rounded_rectangle((x, y, x + 820, y + 125), 40, fill=fill)
            d.ellipse((x + 22, y + 20, x + 107, y + 105), fill=badge)
            d.text((x + 64, y + 62), "ABCD"[k], font=font("Black", 50), fill=GREEN if (reveal and correct) else th[4], anchor="mm")
            fo, ol = wrap(d, opt, "Bold", 54, 600 if th in (XMAS_THEME, NY_THEME, VAL_THEME, SB_THEME, SP_THEME, EA_THEME) else 640, 1, min_size=30)  # xmas: clear of the reveal tick
            d.text((x + 135, y + 62), ol[0], font=fo, fill=txt, anchor="lm")
            if reveal and correct:
                d.line([(x + 745, y + 64), (x + 765, y + 84), (x + 792, y + 42)], fill=(255, 255, 255), width=10, joint="curve")
        self.timer_y = min(y0 + 300 + 40, H - 110)
        return im

    def timer(self, base, frac, secs_left):
        im = base.copy(); d = ImageDraw.Draw(im); y = self.timer_y
        d.rounded_rectangle((300, y + 30, 1520, y + 64), 17, fill=(60, 60, 80))
        if frac > 0:
            col = self.t[3] if frac > 0.34 else (239, 68, 68)
            d.rounded_rectangle((300, y + 30, 300 + max(34, int(1220 * frac)), y + 64), 17, fill=col)
        d.ellipse((1570, y - 8, 1670, y + 92), fill=(255, 255, 255))
        d.text((1620, y + 42), str(secs_left), font=font("Black", 64), fill=self.t[4], anchor="mm")
        return im


def thumbnail(path, hook, n, theme, rng, label="{n} QUESTIONS"):
    w, h = 1280, 720
    im = gradient(theme[0], theme[1], rng, w, h); d = ImageDraw.Draw(im)
    d.text((60, 70), label.format(n=n), font=font("Black", 150), fill=(255, 255, 255), stroke_width=9, stroke_fill=(0, 0, 0))
    f, lines = wrap(d, hook.upper(), "Black", 96, 820, 3, min_size=60)
    y = 300
    for ln in lines:
        tw = d.textlength(ln, font=f)
        d.rounded_rectangle((50, y - 10, 50 + tw + 40, y + f.size + 20), 24, fill=theme[3])
        d.text((70, y), ln, font=f, fill=theme[4]); y += f.size + 46
    d.ellipse((930, 280, 1220, 570), fill=(255, 255, 255))
    d.text((1075, 425), "?", font=font("Black", 240), fill=theme[0], anchor="mm")
    im.save(path, quality=92)


# Complete short wordings for the words_portrait thumbnail, which shows at most 5 words (it cut "CAN YOU BEAT"); others fit whole.
THUMB_WORDS = {"Pon a prueba tu cerebro": "Prueba tu cerebro"}


def thumb_still(path, theme, rng, style):
    """Clean picture without any text (3D brain on the episode's colours) as the thumbnail frame: a grabbed video frame
    is always the intro or a question card, so the thumbnail printed text on text."""
    im = gradient(theme[0], theme[1], rng, 1280, 720)
    brain = Image.open(ROOT / "assets" / "branding" / "noto_brain_3d.png").convert("RGBA")
    brain = brain.crop(brain.getbbox())
    s = 520 / brain.width; brain = brain.resize((520, int(brain.height * s)), Image.LANCZOS)
    # words_portrait shows the middle ~580 px; "frame" has its text at the bottom and the count top left
    x, y = (700, 20) if style == "frame" else (380, (720 - brain.height) // 2)
    im.paste(brain, (x, y), brain); im.save(path, quality=92)


def scale_tiers(tiers, n):
    """Score bands scaled to the real question count (bands were written for 50; the fit changes n)."""
    cuts = [0, round(n * 0.4), round(n * 0.6), round(n * 0.8), round(n * 0.94), n + 1]
    return [(f"{cuts[i]}-{cuts[i + 1] - 1}", lbl) for i, (_, lbl) in enumerate(tiers)]


# lq_len arm (watch hours): "std" = 50 questions 8:30-12:00; "long" = ~100 questions, 19-25 min.
LENGTHS = {"std": dict(rounds=5, per_round=10, min_sec=510, max_sec=720),
           "long": dict(rounds=8, per_round=12, min_sec=1140, max_sec=1500)}
OWN_MIX_NAMES = ["Warm-Up", "Mixed Bag", "Quick Fire", "Grab Bag", "Brain Stretch", "Pot Luck", "Quiz Mix", "Final Round"]


def own_mixed_rounds(rng, n_rounds=8, per_round=12, used=None):
    """[(round name, [questions])] for the long/mixed episode from data/original_trivia.json.
    Takes unused questions from themes that cannot make a full themed episode first, then one full theme at a time,
    so as many whole themes as possible stay for the standard episodes. Every round runs easy -> medium -> hard.
    Raises RuntimeError when the bank cannot fill the run (the caller falls back to a standard episode)."""
    import quiz_theme as QT
    pool = Q.theme_pool(used)
    ready = QT.next_themes(used)  # themes that can still make a full 5 x 10 themed episode
    plan = [("easy", round(per_round * 0.4)), ("medium", round(per_round * 0.4)),
            ("hard", per_round - 2 * round(per_round * 0.4))]
    need = {d: n * n_rounds for d, n in plan}
    if any(c < 0 for _, c in plan) or sum(need.values()) <= 0:
        raise RuntimeError("bad long quiz size")
    by = {d: [] for d, _ in plan}
    for qs in pool.values():
        for q in qs:
            if q["difficulty"] in by: by[q["difficulty"]].append(dict(q, options=list(q["options"])))
    short = [f"{len(by[d])} {d} (need {need[d]})" for d in by if len(by[d]) < need[d]]
    if short:
        raise RuntimeError("own bank short for the long quiz: " + ", ".join(short))
    picked = {}
    whole = set(ready)
    for d, _ in plan:
        rng.shuffle(by[d])
        loose = [q for q in by[d] if q["theme"] not in whole]
        keep = [q for q in by[d] if q["theme"] in whole]
        got = loose[:need[d]]
        if len(got) < need[d]:
            # use whole themes in publishing order, filling one before touching the next
            for theme in ready:
                if len(got) == need[d]: break
                extra = [q for q in keep if q["theme"] == theme]
                rng.shuffle(extra)
                got += extra[:need[d] - len(got)]
        picked[d] = got
    out = []
    for i in range(n_rounds):
        qs = []
        for d, n in plan:
            qs += picked[d][i * n:(i + 1) * n]
        for q in qs: rng.shuffle(q["options"])
        out.append((OWN_MIX_NAMES[i] if i < len(OWN_MIX_NAMES) else f"Round {i + 1}", qs))
    return out


def build(rounds, hook, voice, out_path, tts, seed, theme_i, timing_only=False, es=None):
    """rounds: [(category_name, [questions])]. Returns (duration, chapters[(sec, label)]).
    timing_only: stop after the timeline (TTS only, no rendering) to plan the length."""
    rng = np.random.default_rng(seed)
    qs = [(name, q) for name, qq in rounds for q in qq]
    n = len(qs)
    th = theme_i if isinstance(theme_i, tuple) else THEMES[theme_i % len(THEMES)]
    sc = Scene(th, rng, n, [r[0] for r in rounds], es, scale_tiers(es["tiers"] if es else TIERS, n))
    if th == XMAS_THEME: sc.bg = garland(snow(sc.bg, rng))
    elif th == NY_THEME: sc.bg = snow(sc.bg, rng, 140)  # star sparkle on midnight blue
    elif th == VAL_THEME: sc.bg = hearts(sc.bg, rng)
    elif th == SB_THEME: sc.bg = yard_lines(sc.bg)
    elif th == SP_THEME: sc.bg = shamrocks(sc.bg, rng)
    elif th == EA_THEME: sc.bg = pastel_dots(sc.bg, rng)
    segs, clips, chapters, t = [], [], [], 0.0

    def say(text, at):
        a = tts(text, voice); clips.append((at, a)); return len(a) / SR

    cold = es is not ES  # English (seasonal episodes too): question 1 is on screen and spoken from 0:00, no title cards
    if not cold:
        d = say(es["say_intro"].format(n=n, hook=hook, r=len(rounds)), 0.3)
        t = max(10.5, d + 0.8); segs.append((0, t, "intro", None))  # YouTube chapters must be >= 10 s
        chapters.append((0, es["chap_intro"]))
    qi = 0
    for r, (name, qq) in enumerate(rounds, 1):
        chapters.append((t, es["chap_round"].format(r=r, name=name) if es else f"Round {r}: {name}"))
        if r > 1 or not cold:
            clips.append((t, whoosh(0.4)))
            d = say(es["say_round"].format(r=r, name=name) if es else f"Round {r}. {name}.", t + 0.4)
            segs.append((t, max(3.0, d + 1.2), "round", (r, name, qi + 1, qi + len(qq)))); t += max(3.0, d + 1.2)
        for q in qq:
            qi += 1
            clips.append((t, whoosh()))
            ql = say(es["say_q"].format(i=qi, q=q.get("say", q["q"])) if es else f"Question {qi}. {q['q']}", t + 0.3)
            qd = ql + 0.6
            segs.append((t, qd, "q", qi)); t += qd
            cd = CDS[q["difficulty"]] if cold else CD
            for s in range(int(cd)):
                clips.append((t + s, tone([1500], 0.06, 60, 0.3)))
            segs.append((t, cd, "count", qi)); t += cd
            clips.append((t, tone([880, 1320, 1760], 0.7, 6, 0.3)))
            al = say(es["say_a"].format(a=q.get("say_answer", q["answer"])) if es else f"The answer is {q['answer']}.", t + 0.25)
            rd = max(2.0, al + 0.7)
            segs.append((t, rd, "reveal", qi)); t += rd
            if qi == 1 and cold:
                lv = [[list(CDS).index(x["difficulty"]) for x in rq] for _, rq in rounds]  # the fallback source marks all "medium"
                rise = ", and every round goes from easy to hard" if all(v == sorted(v) and v[0] < v[-1] for v in lv) else ""
                kd = say(f"One point if you got it! Keep score: {n} questions, {len(rounds)} rounds{rise}."
                         f"{' ' + hook if hook.endswith('?') else ''}", t) + 0.5
                segs.append((t, kd, "score", qi)); t += kd
    chapters.append((t, es["chap_final"] if es else "Final score"))
    od = say(es["say_out"] if es else "That's the end of the quiz! How many did you get? Comment your score below, "
             "and subscribe for a new quiz every week.", t + 0.3)
    segs.append((t, max(10.5, od + 1.5), "outro", None)); t += max(10.5, od + 1.5)
    total = t
    if timing_only: return total, chapters

    audio = pad(total + 1, rng)
    for at, a in clips:
        s = int(at * SR); e = min(len(audio), s + len(a)); audio[s:e] += a[: e - s]
    wav = Path(out_path).with_suffix(".wav"); write_wav(wav, audio[: int(total * SR)] * 0.9)

    cache = {}
    def base(kind, data):
        k = (kind, data if not isinstance(data, tuple) else data[0])
        if k not in cache:
            if len(cache) > 6: cache.clear()
            if kind == "intro": im = sc.intro(hook)
            elif kind == "outro": im = sc.outro()
            elif kind == "round": im = sc.round_card(*data)
            elif kind == "score": im = sc.score(data, qs[data - 1][1], qs[data - 1][0])
            else:
                name, q = qs[data - 1]
                im = sc.question(data, q, name, reveal=(kind == "reveal"))
            cache[k] = (im, im.tobytes())
        return cache[k]

    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", str(wav), "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(out_path)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    prev, si, fade = None, 0, 0.2
    for fi in range(int(total * FPS)):
        ft = fi / FPS
        while si + 1 < len(segs) and ft >= segs[si + 1][0]: si += 1
        st, du, kind, data = segs[si]
        if kind == "count":
            img, _ = base("q", data); el = ft - st
            p.stdin.write(sc.timer(img, max(0, 1 - el / du), int(du) - min(int(du) - 1, int(el))).tobytes())
            continue
        img, raw = base(kind, data)
        if kind not in ("reveal", "score") and ft - st < fade and prev is not None:
            p.stdin.write(Image.blend(prev, img, (ft - st) / fade).tobytes())
        else:
            p.stdin.write(raw)
            if ft - st >= fade or prev is None: prev = img
    p.stdin.close(); p.wait(); wav.unlink()
    if p.returncode: raise RuntimeError("ffmpeg failed")
    return total, chapters


def ts(sec):
    sec = int(sec); return f"{sec // 3600}:{sec % 3600 // 60:02d}:{sec % 60:02d}" if sec >= 3600 else f"{sec // 60}:{sec % 60:02d}"


# --- Seasonal Christmas episode (2026-12-20): "christmas trivia" is a big December search; families play it on TV.
# Nov 15-Dec 24 (UTC, SEASONS), once per year: the run makes data/christmas_trivia.json (10 rounds x 10) instead of the normal episode.
XMAS_BANK = ROOT / "data" / "christmas_trivia.json"
XMAS_THEME = ((150, 18, 34), (58, 6, 16), (255, 248, 235), (240, 190, 60), (70, 14, 22), (255, 255, 255))  # deep red (a red -> green blend turns brown), gold; green = garland
XMAS_LIMIT = 870  # 14:30: the quiz channel cannot upload > 15 min (9BgcRsURKWA, 20.5 min, was rejected)
XMAS_DROP = ["Christmas Science & Numbers", "Toys & Gifts", "Christmas History", "Christmas Words & Stories"]  # trimmed first
XMAS = dict(
    hooks=["Family Christmas Quiz", "Can You Beat Your Family?", "Who's the Christmas Champion?"],
    tiers=[("0-19", "Lump of coal"), ("20-29", "Elf in training"), ("30-39", "Santa's helper"),
           ("40-46", "Christmas genius"), ("47-50", "Christmas legend")],
    round="ROUND {r}", qrange="Questions {a}-{b}", howmany="HOW MANY DID YOU GET?", comment="Comment your score!",
    sub="Merry Christmas! Subscribe for a new quiz every week", question="QUESTION {i} / {n}",
    diff={"easy": "EASY", "medium": "MEDIUM", "hard": "HARD"},
    say_round="Round {r}. {name}.", say_q="Question {i}. {q}", say_a="The answer is {a}.",
    say_out="That's the end of the Christmas quiz! How many did you get? Comment your score below, "
            "subscribe for a new quiz every week, and Merry Christmas!",
    chap_round="Round {r}: {name}", chap_final="Final score")


def christmas_due(now, made, special="auto", lang="en"):
    """True when this run makes the Christmas episode (thin wrapper over season_due): --special christmas forces it,
    any other forced value disables it, auto = English quiz, Nov 15-Dec 24 UTC, no christmas-<year> episode yet."""
    return season_due(now, made, special, lang) == "christmas"


def christmas_rounds(rng, n_rounds=None, per_round=None, bank=None):
    return special_rounds(rng, n_rounds, per_round, bank, XMAS_DROP)


def special_rounds(rng, n_rounds=None, per_round=None, bank=None, drop=XMAS_DROP):
    """[(round name, [question])] from the bank, easy -> hard, options shuffled. n_rounds keeps the bank order and
    drops `drop` first; per_round takes evenly spaced questions (keeps the easy -> hard spread)."""
    bank = bank or json.loads(XMAS_BANK.read_text(encoding="utf-8"))
    names = [r["name"] for r in bank]
    if n_rounds is not None and n_rounds < len(names):
        drop = [d for d in drop if d in names] + [nm for nm in reversed(names[1:-1]) if nm not in drop]
        names = [nm for nm in names if nm not in drop[: len(names) - max(1, n_rounds)]]
    out = []
    for r in bank:
        if r["name"] not in names: continue
        qq = r["questions"]
        if per_round is not None and per_round < len(qq):
            k = max(1, per_round)
            qq = [qq[round(i * (len(qq) - 1) / max(1, k - 1))] for i in range(k)] if k > 1 else qq[:1]
        qs = []
        for q in qq:
            opts = list(q["options"]); rng.shuffle(opts)
            qs.append({"q": q["q"], "answer": q["answer"], "options": opts, "difficulty": q["difficulty"],
                       **{k: q[k] for k in ("say", "say_answer") if k in q}})  # respellings: voice only, never on screen
        out.append((r["name"], qs))
    return out


def snow(img, rng, n=170):
    """Static snow sparkle over a background (drawn once per scene, so it costs nothing per frame)."""
    w, h = img.size
    layer = Image.new("L", (w, h), 0); d = ImageDraw.Draw(layer)
    for _ in range(n):
        x, y, r = int(rng.integers(0, w)), int(rng.integers(0, h)), float(rng.choice([1.5, 2, 2.5, 3, 4, 5]))
        d.ellipse((x - r, y - r, x + r, y + r), fill=int(rng.integers(90, 200)))
    soft = layer.filter(ImageFilter.GaussianBlur(1.2))
    return Image.composite(Image.new("RGB", (w, h), (255, 255, 255)), img, soft)


def garland(img):
    """Green pine garland with red / gold / white lights along the top edge (above the question pills)."""
    d = ImageDraw.Draw(img); w = img.size[0]
    for x in range(-20, w + 40, 34):
        d.ellipse((x - 26, -30, x + 26, 22), fill=(16, 96, 50))
    for x in range(0, w + 40, 34):
        d.ellipse((x - 18, -24, x + 18, 12), fill=(28, 128, 66))
    for k, x in enumerate(range(40, w, 96)):
        col = [(235, 45, 55), (245, 195, 60), (255, 255, 255)][k % 3]
        d.ellipse((x - 9, 14, x + 9, 32), fill=col)
    return img


def _star(d, cx, cy, r, fill):
    import math
    pts = [(cx + (r if k % 2 == 0 else r * 0.42) * math.cos(math.pi / 2 + k * math.pi / 5),
            cy - (r if k % 2 == 0 else r * 0.42) * math.sin(math.pi / 2 + k * math.pi / 5)) for k in range(10)]
    d.polygon(pts, fill=fill)


def christmas_thumbnail(path, n, seed):
    """1280x720: big "100 CHRISTMAS TRIVIA" in red / green / gold with a tree and snow."""
    w, h = 1280, 720
    rng = np.random.default_rng(seed)
    im = snow(gradient(XMAS_THEME[0], XMAS_THEME[1], rng, w, h), rng, 120); d = ImageDraw.Draw(im)
    gold, dark = XMAS_THEME[3], XMAS_THEME[4]
    d.text((60, 40), str(n), font=font("Black", 250), fill=gold, stroke_width=10, stroke_fill=(0, 0, 0))
    d.text((60, 330), "CHRISTMAS", font=font("Black", 128), fill=(255, 255, 255), stroke_width=8, stroke_fill=(0, 0, 0))
    f = font("Black", 104); tw = d.textlength("TRIVIA", font=f)
    d.rounded_rectangle((55, 500, 55 + tw + 50, 500 + 132), 30, fill=gold)
    d.text((80, 566), "TRIVIA", font=f, fill=dark, anchor="lm")
    cx, base = 1065, 650  # tree: three green tiers, trunk, gold star, baubles
    d.rectangle((cx - 28, base - 40, cx + 28, base + 30), fill=(110, 60, 30))
    for k, (half, top, bot) in enumerate([(200, 330, 610), (165, 210, 450), (125, 110, 320)]):
        d.polygon([(cx, top), (cx - half, bot), (cx + half, bot)], fill=(22, 120, 60), outline=(10, 70, 35), width=4)
    _star(d, cx, 105, 62, gold)
    for bx, by, col in [(1005, 300, (230, 40, 50)), (1120, 270, gold), (1040, 420, gold), (1135, 400, (230, 40, 50)),
                        (975, 545, (230, 40, 50)), (1080, 520, (255, 255, 255)), (1170, 560, gold)]:
        d.ellipse((bx - 17, by - 17, bx + 17, by + 17), fill=col, outline=(0, 0, 0), width=2)
    im.save(path, quality=92)


def make_christmas(a, seed, rng, ep, made, made_p, out, now):
    return make_special(a, seed, rng, ep, made, made_p, out, now, XMAS_SPEC)


def make_newyear(a, seed, rng, ep, made, made_p, out, now):
    return make_special(a, seed, rng, ep, made, made_p, out, now, NY_SPEC)


def make_special(a, seed, rng, ep, made, made_p, out, now, sp):
    """A seasonal episode (Christmas / New Year): rounds x 10 from the spec's bank, fixed title, own theme.
    Kept <= XMAS_LIMIT (whole rounds trimmed) unless the channel's stored longUploadsStatus is "allowed"."""
    from make_video import tts_factory
    tag, kind, year = sp["tag"](now), sp["kind"], sp["year"](now)
    rounds = special_rounds(rng, a.rounds, a.per_round, bank=json.loads(sp["bank"].read_text(encoding="utf-8")), drop=sp["drop"])
    hook, voice = rng.choice(sp["es"]["hooks"]), rng.choice(VOICES)
    max_sec = a.max_sec
    if max_sec is None:
        try:
            import long_uploads
            st = long_uploads.status("quiz")
        except Exception as e:
            print("long upload status skipped:", str(e)[:200]); st = None
        max_sec = 10 ** 6 if st == "allowed" else XMAS_LIMIT  # unknown counts as blocked: the 20.5 min episode was rejected
        print(f"{kind}: longUploadsStatus={st} -> max {max_sec if max_sec < 10 ** 6 else 'none'} s")
    stamp = now.strftime("%Y%m%d-%H%M")
    pre = f"longquiz-{sp['prefix']}-{stamp}"
    mp4, jpg = out / f"{pre}.mp4", out / f"{pre}.jpg"
    raw, memo = tts_factory(1.1), {}
    def tts(text, v):
        if (text, v) not in memo: memo[(text, v)] = raw(text, v)
        return memo[(text, v)]
    for _ in range(60):
        est, _c = build(rounds, hook, voice, mp4, tts, seed, sp["theme"], timing_only=True, es=sp["es"])
        print(f"{kind} plan: {len(rounds)} rounds, {sum(len(q) for _, q in rounds)} questions = {est:.0f} s")
        if est <= max_sec: break
        if len(rounds) > 4:  # whole rounds first (a round of 10 reads better than 10 rounds of 6)
            nm = next((d for d in sp["drop"] if d in [r[0] for r in rounds]), rounds[-2][0])
            rounds = [r for r in rounds if r[0] != nm]
        else:
            big = max(rounds, key=lambda r: len(r[1])); big[1].pop(len(big[1]) // 2)
    n = sum(len(q) for _, q in rounds); names = [r[0] for r in rounds]
    dur, chapters = build(rounds, hook, voice, mp4, tts, seed, sp["theme"], es=sp["es"])
    sp["thumb"](jpg, n, seed, year)
    tn = titles.clean_count(n)
    title = sp["title"].format(n=tn, y=year)[:100]
    desc = (sp["desc_top"].format(n=n, r=len(rounds), names=", ".join(names), cd=CD_TEXT) + "\n\nChapters:\n"
            + "\n".join(f"{ts(s)} {lbl}" for s, lbl in chapters) + sp["desc_end"])
    arms = {"special": tag, "lq_len": kind, "format": "longform_native", "theme": kind,
            "voice": voice, "thumb_style": kind}  # own lq_len / thumb_style values: never mixed into std/long
    meta = {"file": mp4.name, "thumbnail": jpg.name, "title": title,
            "alt_title": sp["alt_title"].format(n=tn, y=year)[:100],
            "description": desc, "category": "Trivia", "seed": seed, "arms": arms, "duration": round(dur, 1), "rounds": names,
            "special": tag, "tags": [t.format(y=year) for t in sp["tags"]],
            "tiktok_caption": f"{title} {sp['tiktok']}"}
    (out / f"{pre}.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    made.append({"ep": ep, "title": title, "arms": arms, "special": tag, "created": now.isoformat()})
    made_p.write_text(json.dumps(made, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"video": str(mp4), "duration": meta["duration"], "title": title, "special": tag}, ensure_ascii=False))
    return meta


XMAS_SPEC = dict(
    kind="christmas", prefix="xmas", bank=XMAS_BANK, theme=XMAS_THEME, es=XMAS, drop=XMAS_DROP,
    tag=lambda now: f"christmas-{now.year}", year=lambda now: now.year,
    thumb=lambda path, n, seed, year: christmas_thumbnail(path, n, seed),
    title="{n} Christmas Trivia Questions | Family Christmas Quiz {y}",
    alt_title="Christmas Quiz {y}: {n} Christmas Trivia Questions and Answers",
    desc_top="Christmas trivia quiz: {n} Christmas questions and answers for family game night! {r} rounds, "
             "each from easy to hard: {names}. Each question gets {cd} seconds, then the answer. "
             "Put it on the TV, grab a pen, keep score and comment your total!",
    desc_end="\n\nMerry Christmas! New quiz every week. Subscribe so you don't miss it.\n\n"
             "#christmastrivia #christmasquiz #familygamenight #trivia #quiz",
    tags=["christmas trivia", "christmas quiz", "christmas trivia {y}", "christmas quiz {y}",
          "christmas trivia questions and answers", "family christmas quiz", "family game night",
          "christmas games", "christmas movie trivia", "christmas quiz with answers", "trivia quiz", "quiz"],
    tiktok="#christmas #quiz #trivia #fyp")


# --- Seasonal New Year's Eve episode (2026-12-21): "new years eve trivia" / "new year quiz" peak Dec 26-31, families
# and parties put a quiz on the TV while waiting for midnight. Dec 21-Jan 1 (UTC, SEASONS), once per season (tag newyear-<year>).
NY_BANK = ROOT / "data" / "newyear_trivia.json"
NY_THEME = ((24, 34, 92), (6, 8, 32), (255, 248, 235), (240, 190, 60), (16, 20, 56), (255, 255, 255))  # midnight blue + gold
NY_DROP = ["Calendars & Time", "Fireworks & Party Science"]  # trimmed first
NY = dict(XMAS,
    hooks=["New Year's Eve Party Quiz", "Can You Beat Your Family Before Midnight?", "Who's the New Year Champion?"],
    tiers=[("0-19", "Still asleep"), ("20-29", "Party starter"), ("30-39", "Countdown pro"),
           ("40-46", "New Year genius"), ("47-50", "New Year legend")],
    sub="Happy New Year! Subscribe for a new quiz every week",
    say_out="That's the end of the New Year's quiz! How many did you get? Comment your score below, "
            "subscribe for a new quiz every week, and Happy New Year!")


def newyear_year(now):
    """The year being welcomed: Dec 2026 -> 2027, Jan 1 2027 -> 2027."""
    return now.year + 1 if now.month == 12 else now.year


def newyear_due(now, made, special="auto", lang="en"):
    """True when this run makes the New Year's Eve episode (thin wrapper over season_due): --special newyear forces it,
    any other forced value disables it, auto = English quiz, Dec 21-Jan 1 UTC once Christmas is made (or over),
    no newyear-<year> episode yet. Dec 21 open: the Wed Dec 23 slot gets NYE instead of Sat Dec 26 (peak Dec 26-31)."""
    return season_due(now, made, special, lang) == "newyear"


def _burst(d, cx, cy, r, col, rays=16):
    import math
    for k in range(rays):
        ang = 2 * math.pi * k / rays
        x0, y0 = cx + r * 0.25 * math.cos(ang), cy + r * 0.25 * math.sin(ang)
        x1, y1 = cx + r * math.cos(ang), cy + r * math.sin(ang)
        d.line([(x0, y0), (x1, y1)], fill=col, width=6)
        d.ellipse((x1 - 7, y1 - 7, x1 + 7, y1 + 7), fill=col)


def newyear_thumbnail(path, n, seed, year):
    """1280x720: big "60 NEW YEAR'S TRIVIA" in gold / white on midnight blue with fireworks and the new year."""
    w, h = 1280, 720
    rng = np.random.default_rng(seed)
    im = snow(gradient(NY_THEME[0], NY_THEME[1], rng, w, h), rng, 110); d = ImageDraw.Draw(im)
    gold, dark = NY_THEME[3], NY_THEME[4]
    for cx, cy, r, col in [(1010, 170, 150, gold), (1180, 330, 95, (235, 70, 120)), (955, 405, 75, (90, 200, 255)),
                           (1150, 90, 60, (255, 255, 255))]:
        _burst(d, cx, cy, r, col)
    d.text((60, 40), str(n), font=font("Black", 250), fill=gold, stroke_width=10, stroke_fill=(0, 0, 0))
    d.text((60, 330), "NEW YEAR'S", font=font("Black", 120), fill=(255, 255, 255), stroke_width=8, stroke_fill=(0, 0, 0))
    f = font("Black", 104); tw = d.textlength("TRIVIA", font=f)
    d.rounded_rectangle((55, 500, 55 + tw + 50, 500 + 132), 30, fill=gold)
    d.text((80, 566), "TRIVIA", font=f, fill=dark, anchor="lm")
    d.text((1230, 600), str(year), font=font("Black", 150), fill=gold, stroke_width=8, stroke_fill=(0, 0, 0), anchor="rm")
    im.save(path, quality=92)


NY_SPEC = dict(
    kind="newyear", prefix="newyear", bank=NY_BANK, theme=NY_THEME, es=NY, drop=NY_DROP,
    tag=lambda now: f"newyear-{newyear_year(now)}", year=newyear_year, thumb=newyear_thumbnail,
    title="{n} New Year's Eve Trivia Questions | Family New Year Quiz {y}",
    alt_title="New Year's Quiz {y}: {n} New Year's Eve Trivia Questions and Answers",
    desc_top="New Year's Eve trivia quiz: {n} questions and answers for your New Year's party or family game night! "
             "{r} rounds, each from easy to hard: {names}. Each question gets {cd} seconds, then the answer. "
             "Put it on the TV before the countdown, grab a pen, keep score and comment your total!",
    desc_end="\n\nHappy New Year! New quiz every week. Subscribe so you don't miss it.\n\n"
             "#newyearseve #newyeartrivia #newyearquiz #familygamenight #trivia #quiz",
    tags=["new years eve trivia", "new year quiz", "new years trivia {y}", "new year quiz {y}",
          "new years eve trivia questions and answers", "new years eve games", "family game night",
          "new years eve party games", "new year trivia for families", "trivia quiz with answers", "trivia quiz", "quiz"],
    tiktok="#newyear #newyearseve #quiz #trivia #fyp")


# --- Seasonal Valentine's Day episode (2026-12-21): "valentines day trivia" / "valentines quiz" for couples and families.
# Jan 6-Feb 14 (UTC, SEASONS), once per year (tag valentines-<year>). data/valentines_trivia.json, 6 rounds x 10.
VAL_BANK = ROOT / "data" / "valentines_trivia.json"
VAL_THEME = ((206, 38, 96), (92, 8, 40), (255, 244, 248), (255, 200, 220), (110, 10, 48), (255, 255, 255))  # pink -> deep red
VAL_DROP = ["Hearts & Biology", "Chocolate & Flowers"]  # trimmed first
VAL = dict(XMAS,
    hooks=["Valentine's Day Couples Quiz", "Who Knows Love Best?", "Can You Beat Your Valentine?"],
    tiers=[("0-19", "Heartbreaker"), ("20-29", "Sweetheart"), ("30-39", "Cupid's helper"),
           ("40-46", "Love genius"), ("47-50", "Valentine legend")],
    sub="Happy Valentine's Day! Subscribe for a new quiz every week",
    say_out="That's the end of the Valentine's Day quiz! How many did you get? Comment your score below, "
            "subscribe for a new quiz every week, and Happy Valentine's Day!")


def _heart(d, cx, cy, r, fill):
    """Heart of half-width r centred on (cx, cy): two lobes of radius r/2 + a point. The polygon also covers the
    cleft below the lobes' touching point (else an outline drawn underneath shows through as a dark sliver)."""
    import math
    a, y0, th = r / 2, cy - r * 0.3, math.radians(40)
    d.ellipse((cx - r, y0 - a, cx, y0 + a), fill=fill)
    d.ellipse((cx, y0 - a, cx + r, y0 + a), fill=fill)
    sx, sy = a + a * math.cos(th), y0 + a * math.sin(th)
    d.polygon([(cx - r, y0), (cx - sx, sy), (cx, cy + r * 1.15), (cx + sx, sy), (cx + r, y0), (cx, y0)], fill=fill)


def hearts(img, rng, n=60):
    """Scatter soft pink hearts over the background (the Valentine's version of snow())."""
    im = img.convert("RGBA"); lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    w, h = im.size
    for _ in range(n):
        r = int(rng.integers(8, 26)); a = int(rng.integers(40, 110))
        _heart(d, int(rng.integers(0, w)), int(rng.integers(0, h)), r, (255, 190, 215, a))
    return Image.alpha_composite(im, lay.filter(ImageFilter.GaussianBlur(1))).convert("RGB")


def valentines_thumbnail(path, n, seed, year):
    """1280x720: big "60 VALENTINE'S TRIVIA" in white / pink on pink-red with big hearts and the year."""
    w, h = 1280, 720
    rng = np.random.default_rng(seed)
    im = hearts(gradient(VAL_THEME[0], VAL_THEME[1], rng, w, h), rng, 40); d = ImageDraw.Draw(im)
    pink, dark = VAL_THEME[3], VAL_THEME[4]
    for cx, cy, r, col in [(1040, 190, 150, (255, 255, 255)), (1190, 360, 85, (255, 60, 110)), (880, 380, 75, pink),
                           (770, 120, 45, (255, 120, 160))]:
        _heart(d, cx, cy, r + 8, (0, 0, 0)); _heart(d, cx, cy, r, col)
    d.text((60, 40), str(n), font=font("Black", 250), fill=(255, 255, 255), stroke_width=10, stroke_fill=(0, 0, 0))
    d.text((60, 340), "VALENTINE'S", font=font("Black", 104), fill=pink, stroke_width=8, stroke_fill=(0, 0, 0))
    f = font("Black", 104); tw = d.textlength("TRIVIA", font=f)
    d.rounded_rectangle((55, 500, 55 + tw + 50, 500 + 132), 30, fill=(255, 255, 255))
    d.text((80, 566), "TRIVIA", font=f, fill=dark, anchor="lm")
    d.text((1230, 600), str(year), font=font("Black", 150), fill=(255, 255, 255), stroke_width=8, stroke_fill=(0, 0, 0), anchor="rm")
    im.save(path, quality=92)


def valentines_year(now):
    """The Feb 14 being played for: Jan 10-Feb 14 2027 -> 2027; a forced run in Mar-Dec 2026 -> 2027 (never a past one)."""
    return now.year + 1 if now.month > 2 else now.year


def make_valentines(a, seed, rng, ep, made, made_p, out, now):
    return make_special(a, seed, rng, ep, made, made_p, out, now, VAL_SPEC)


VAL_SPEC = dict(
    kind="valentines", prefix="valentines", bank=VAL_BANK, theme=VAL_THEME, es=VAL, drop=VAL_DROP,
    tag=lambda now: f"valentines-{valentines_year(now)}", year=valentines_year, thumb=valentines_thumbnail,
    title="{n} Valentine's Day Trivia Questions | Couples & Family Quiz {y}",
    alt_title="Valentine's Day Quiz {y}: {n} Trivia Questions and Answers for Couples",
    desc_top="Valentine's Day trivia quiz: {n} questions and answers for couples, friends and family game night! "
             "{r} rounds, each from easy to hard: {names}. Each question gets {cd} seconds, then the answer. "
             "Put it on the TV, play against your Valentine, keep score and comment your total!",
    desc_end="\n\nHappy Valentine's Day! New quiz every week. Subscribe so you don't miss the next one.\n\n"
             "#valentinesday #valentinesquiz #couplesquiz #trivia #quiz",
    tags=["valentines day trivia", "valentines quiz {y}", "couples quiz", "valentines day quiz for kids", "family trivia"],
    tiktok="#valentinesday #quiz #trivia #fyp")


# --- Seasonal Super Bowl episode (2026-12-21): "super bowl trivia" / "football quiz" for game day parties.
# Super Bowl LXI is Sunday Feb 14 2027 at SoFi Stadium (nfl.com event page). Window = 5 weeks before -> game day:
# Jan 6-Feb 14 (UTC, SEASONS), once per season (tag superbowl-<game year>). Update SB_OPEN / SB_CLOSE when the
# next game date is set (LXII, Feb 2028). Drawn shapes only: no NFL / team logos, no trophy image.
SB_BANK = ROOT / "data" / "superbowl_trivia.json"
SB_THEME = ((40, 128, 58), (10, 62, 26), (255, 250, 240), (232, 196, 150), (92, 50, 22), (255, 255, 255))  # field green + leather
SB_DROP = ["Teams & Stadiums", "Famous Plays & MVPs"]  # trimmed first
SB_OPEN, SB_CLOSE = (1, 6), (2, 14)  # opens on a Wed slot ~5.5 weeks out (Jacob 12-21: lead time for search)
SB = dict(XMAS,
    hooks=["Game Day Football Quiz", "Are You a Super Bowl Expert?", "Can You Beat Your Friends?"],
    tiers=[("0-19", "Rookie"), ("20-29", "Starter"), ("30-39", "Pro Bowler"),
           ("40-46", "Super Bowl MVP"), ("47-50", "Hall of Famer")],
    sub="Enjoy the big game! Subscribe for a new quiz every week",
    say_out="That's the end of the Super Bowl quiz! How many did you get? Comment your score below, "
            "subscribe for a new quiz every week, and enjoy the big game!")


def yard_lines(img, every=10, alpha=38):
    """Faint white yard lines + hash marks over the background (the Super Bowl version of snow())."""
    im = img.convert("RGBA"); lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    w, h = im.size; step = w / every; lw = max(2, w // 480)
    for i in range(every + 1):
        x = round(i * step)
        d.line([(x, 0), (x, h)], fill=(255, 255, 255, alpha), width=lw)
        for y in (h // 3, 2 * h // 3):
            for k in range(1, 5):
                xx = round(x + k * step / 5)
                d.line([(xx, y - h // 60), (xx, y + h // 60)], fill=(255, 255, 255, alpha), width=lw)
    return Image.alpha_composite(im, lay).convert("RGB")


def _football(img, cx, cy, length, angle=-25):
    """Paste a drawn brown leather football (ellipse, white stripes and laces), rotated by angle degrees, centred on (cx, cy)."""
    L, Hh = int(length), int(length * 0.58)
    lay = Image.new("RGBA", (L + 20, Hh + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.ellipse((4, 4, L + 16, Hh + 16), fill=(0, 0, 0, 255))
    d.ellipse((10, 10, L + 10, Hh + 10), fill=(139, 69, 19, 255))
    d.ellipse((10 + L * 0.06, 10 + Hh * 0.12, 10 + L * 0.94, 10 + Hh * 0.5), fill=(160, 85, 32, 255))  # shine
    my, s = 10 + Hh / 2, max(3, L // 40)
    for fx in (0.2, 0.8):  # stripes near the tips
        x = 10 + L * fx
        d.line([(x, my - Hh * 0.34), (x, my + Hh * 0.34)], fill=(255, 255, 255, 255), width=s * 2)
    x0, x1 = 10 + L * 0.34, 10 + L * 0.66
    d.line([(x0, my), (x1, my)], fill=(255, 255, 255, 255), width=s)
    for i in range(6):
        x = x0 + (x1 - x0) * (i + 0.5) / 6
        d.line([(x, my - Hh * 0.09), (x, my + Hh * 0.09)], fill=(255, 255, 255, 255), width=s)
    lay = lay.rotate(angle, expand=True, resample=Image.BICUBIC)
    img.paste(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)), lay)


def superbowl_thumbnail(path, n, seed, year):
    """1280x720: big "60 SUPER BOWL TRIVIA" on a green field with yard lines, a drawn football and the year."""
    w, h = 1280, 720
    rng = np.random.default_rng(seed)
    im = yard_lines(gradient(SB_THEME[0], SB_THEME[1], rng, w, h), 8, 70)
    _football(im, 1010, 250, 430)
    d = ImageDraw.Draw(im)
    tan, dark = SB_THEME[3], SB_THEME[4]
    d.text((60, 40), str(n), font=font("Black", 250), fill=(255, 255, 255), stroke_width=10, stroke_fill=(0, 0, 0))
    d.text((60, 340), "SUPER BOWL", font=font("Black", 112), fill=tan, stroke_width=8, stroke_fill=(0, 0, 0))
    f = font("Black", 104); tw = d.textlength("TRIVIA", font=f)
    d.rounded_rectangle((55, 500, 55 + tw + 50, 500 + 132), 30, fill=(255, 255, 255))
    d.text((80, 566), "TRIVIA", font=f, fill=dark, anchor="lm")
    d.text((1230, 600), str(year), font=font("Black", 150), fill=(255, 255, 255), stroke_width=8, stroke_fill=(0, 0, 0), anchor="rm")
    im.save(path, quality=92)


def superbowl_year(now):
    """The game being played for: Jan 10-Feb 14 2027 -> 2027; a forced run in Mar-Dec 2026 -> 2027 (never a past one)."""
    return now.year + 1 if now.month > 2 else now.year


def make_superbowl(a, seed, rng, ep, made, made_p, out, now):
    return make_special(a, seed, rng, ep, made, made_p, out, now, SB_SPEC)


SB_SPEC = dict(
    kind="superbowl", prefix="superbowl", bank=SB_BANK, theme=SB_THEME, es=SB, drop=SB_DROP,
    tag=lambda now: f"superbowl-{superbowl_year(now)}", year=superbowl_year, thumb=superbowl_thumbnail,
    title="{n} Super Bowl Trivia Questions | Football Quiz for Game Day {y}",
    alt_title="Super Bowl Quiz {y}: {n} Football Trivia Questions and Answers",
    desc_top="Super Bowl trivia quiz: {n} football questions and answers for your game day party! "
             "{r} rounds, each from easy to hard: {names}. Each question gets {cd} seconds, then the answer. "
             "Put it on the TV before kickoff, play with friends and family, keep score and comment your total!",
    desc_end="\n\nEnjoy the big game! New quiz every week. Subscribe so you don't miss the next one.\n\n"
             "#superbowl #footballtrivia #superbowlquiz #trivia #quiz",
    tags=["super bowl trivia", "super bowl quiz {y}", "football trivia", "nfl trivia questions", "game day quiz"],
    tiktok="#superbowl #football #quiz #trivia #fyp")


# --- Seasonal St. Patrick's Day episode (2026-12-21): "st patricks day trivia" / "irish quiz" for families and classrooms.
# Wed Mar 17 2027. Feb 15-Mar 17 (UTC, SEASONS; opens the day after Valentine's closes), once per year (tag stpatricks-<year>).
# data/stpatricks_trivia.json, 6 rounds x 10. Drawn shamrocks only.
SP_BANK = ROOT / "data" / "stpatricks_trivia.json"
SP_THEME = ((22, 128, 62), (4, 52, 24), (245, 255, 240), (240, 196, 60), (8, 60, 28), (255, 255, 255))  # shamrock green + gold
SP_DROP = ["Irish Words & Food", "Shamrocks & Leprechauns"]  # trimmed first
SP = dict(XMAS,
    hooks=["St. Patrick's Day Family Quiz", "How Irish Are You Really?", "Can You Beat the Leprechaun?"],
    tiers=[("0-19", "Lost leprechaun"), ("20-29", "Lucky beginner"), ("30-39", "Shamrock smart"),
           ("40-46", "Irish genius"), ("47-50", "Pot of gold legend")],
    sub="Happy St. Patrick's Day! Subscribe for a new quiz every week",
    say_out="That's the end of the St. Patrick's Day quiz! How many did you get? Comment your score below, "
            "subscribe for a new quiz every week, and Happy St. Patrick's Day!")


def _shamrock(d, cx, cy, r, fill, outline=None):
    """Drawn three-leaf shamrock of radius r centred on (cx, cy): three heart-shaped leaves (two round lobes + a
    wedge pointing at the centre) and a curved stem. outline = the same shape grown by 8 px, drawn first (thumbnail style)."""
    import math
    for col, g in ([(outline, 8)] if outline else []) + [(fill, 0)]:  # g = grow every edge by g px
        stem = [(cx, cy), (cx + r * 0.2, cy + r * 0.8), (cx + r * 0.5 + g * 0.5, cy + r * 1.35 + g * 0.9)]
        d.line(stem, fill=col, width=max(3, int(r * 0.14)) + 2 * g, joint="curve")
        for deg in (-90, 30, 150):
            a = math.radians(deg); ux, uy, px, py = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)
            for sgn in (1, -1):
                lx, ly = cx + ux * r * 0.62 + sgn * px * r * 0.27, cy + uy * r * 0.62 + sgn * py * r * 0.27
                q = r * 0.33 + g
                d.ellipse((lx - q, ly - q, lx + q, ly + q), fill=col)
            wedge = [(cx - ux * r * 0.04, cy - uy * r * 0.04),
                     (cx + ux * r * 0.55 + px * r * 0.57, cy + uy * r * 0.55 + py * r * 0.57),
                     (cx + ux * r * 0.8, cy + uy * r * 0.8),
                     (cx + ux * r * 0.55 - px * r * 0.57, cy + uy * r * 0.55 - py * r * 0.57)]
            d.polygon(wedge, fill=col)
            if g: d.line(wedge + wedge[:2], fill=col, width=2 * g, joint="curve")


def shamrocks(img, rng, n=40):
    """Scatter soft light-green shamrocks over the background (the St. Patrick's version of snow())."""
    im = img.convert("RGBA"); lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    w, h = im.size
    for _ in range(n):
        r = int(rng.integers(10, 26)); a = int(rng.integers(40, 100))
        _shamrock(d, int(rng.integers(0, w)), int(rng.integers(0, h)), r, (150, 230, 150, a))
    return Image.alpha_composite(im, lay.filter(ImageFilter.GaussianBlur(1))).convert("RGB")


def stpatricks_thumbnail(path, n, seed, year):
    """1280x720: big "60 ST. PATRICK'S TRIVIA" in white / gold on green with big drawn shamrocks and the year."""
    w, h = 1280, 720
    rng = np.random.default_rng(seed)
    im = shamrocks(gradient(SP_THEME[0], SP_THEME[1], rng, w, h), rng, 30); d = ImageDraw.Draw(im)
    gold, dark = SP_THEME[3], SP_THEME[4]
    for cx, cy, r, col in [(1020, 210, 175, (60, 190, 80)), (1185, 420, 80, (120, 220, 110)), (740, 130, 70, gold)]:
        _shamrock(d, cx, cy, r, col, outline=(0, 0, 0))
    d.text((60, 40), str(n), font=font("Black", 250), fill=(255, 255, 255), stroke_width=10, stroke_fill=(0, 0, 0))
    d.text((60, 345), "ST. PATRICK'S", font=font("Black", 100), fill=gold, stroke_width=8, stroke_fill=(0, 0, 0))
    f = font("Black", 104); tw = d.textlength("TRIVIA", font=f)
    d.rounded_rectangle((55, 500, 55 + tw + 50, 500 + 132), 30, fill=gold)
    d.text((80, 566), "TRIVIA", font=f, fill=dark, anchor="lm")
    d.text((1230, 600), str(year), font=font("Black", 150), fill=(255, 255, 255), stroke_width=8, stroke_fill=(0, 0, 0), anchor="rm")
    im.save(path, quality=92)


def stpatricks_year(now):
    """The Mar 17 being played for: Feb 15-Mar 17 2027 -> 2027; a forced run after Mar 17 -> next year's (never a past one)."""
    return now.year + 1 if (now.month, now.day) > (3, 17) else now.year


def make_stpatricks(a, seed, rng, ep, made, made_p, out, now):
    return make_special(a, seed, rng, ep, made, made_p, out, now, SP_SPEC)


SP_SPEC = dict(
    kind="stpatricks", prefix="stpatricks", bank=SP_BANK, theme=SP_THEME, es=SP, drop=SP_DROP,
    tag=lambda now: f"stpatricks-{stpatricks_year(now)}", year=stpatricks_year, thumb=stpatricks_thumbnail,
    title="{n} St. Patrick's Day Trivia Questions | Irish Quiz for the Whole Family {y}",
    alt_title="St. Patrick's Day Quiz {y}: {n} Irish Trivia Questions and Answers",
    desc_top="St. Patrick's Day trivia quiz: {n} Irish questions and answers for family game night or the classroom! "
             "{r} rounds, each from easy to hard: {names}. Each question gets {cd} seconds, then the answer. "
             "Put it on the TV, grab a pen, keep score and comment your total!",
    desc_end="\n\nHappy St. Patrick's Day! New quiz every week. Subscribe so you don't miss the next one.\n\n"
             "#stpatricksday #irishtrivia #stpatricksquiz #trivia #quiz",
    tags=["st patricks day trivia", "st patricks day quiz {y}", "irish trivia", "st patricks day trivia for kids",
          "ireland quiz", "family trivia"],
    tiktok="#stpatricksday #ireland #quiz #trivia #fyp")


# --- Seasonal Easter episode (2026-12-21): "easter trivia" / "easter quiz" for families. Easter moves every year
# (Mar 22-Apr 25), so the window is computed: 4 weeks before (the Monday 27 days earlier) -> Easter Sunday, UTC.
# 2027: Mar 1-Mar 28. Once per year (tag easter-<year>). data/easter_trivia.json, 6 rounds x 10. Drawn eggs only.
EA_BANK = ROOT / "data" / "easter_trivia.json"
EA_THEME = ((150, 120, 210), (70, 50, 130), (255, 250, 255), (255, 214, 120), (66, 40, 110), (255, 255, 255))  # lavender + butter yellow
EA_DROP = ["Spring & Nature", "Eggs & Chocolate"]  # trimmed first
EA_LEAD = 27  # days before Easter Sunday the window opens (2027: Mon Mar 1)
EA_PASTELS = [(255, 182, 213), (174, 226, 255), (190, 240, 180), (255, 236, 150), (220, 196, 255), (255, 206, 160)]
EA = dict(XMAS,
    hooks=["Family Easter Quiz", "Can You Crack These Questions?", "Who's the Easter Champion?"],
    tiers=[("0-19", "Still in the shell"), ("20-29", "Egg hunter"), ("30-39", "Easter helper"),
           ("40-46", "Easter genius"), ("47-50", "Golden egg legend")],
    sub="Happy Easter! Subscribe for a new quiz every week",
    say_out="That's the end of the Easter quiz! How many did you get? Comment your score below, "
            "subscribe for a new quiz every week, and Happy Easter!")


def easter_date(year):
    """Western (Gregorian) Easter Sunday: the anonymous Gregorian algorithm (Meeus/Jones/Butcher)."""
    a, (b, c) = year % 19, divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25; g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month, day = divmod(h + l - 7 * m + 114, 31)
    return dt.date(year, month, day + 1)


def easter_open(year):
    """(month, day) the Easter window opens in `year`."""
    o = easter_date(year) - dt.timedelta(days=EA_LEAD)
    return (o.month, o.day)


def easter_close(year):
    e = easter_date(year)
    return (e.month, e.day)


def easter_year(now):
    """The Easter being played for: up to and including Easter Sunday -> this year's, after it -> next year's."""
    return now.year + 1 if (now.month, now.day) > easter_close(now.year) else now.year


def _egg(img, cx, cy, h, col, rng, angle=0):
    """Paste a drawn pastel Easter egg (black outline, zigzag + dot bands) of height h, rotated by angle degrees."""
    w = int(h * 0.74); H = int(h)
    lay = Image.new("RGBA", (w + 20, H + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.ellipse((4, 4, w + 16, H + 16), fill=(0, 0, 0, 255))
    d.ellipse((10, 10, w + 10, H + 10), fill=col + (255,))
    mask = Image.new("L", lay.size, 0); ImageDraw.Draw(mask).ellipse((10, 10, w + 10, H + 10), fill=255)
    deco = Image.new("RGBA", lay.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(deco)
    band = EA_PASTELS[int(rng.integers(0, len(EA_PASTELS)))]
    lw = max(3, H // 30)
    for fy, kind in ((0.35, "zig"), (0.55, "dots"), (0.72, "zig")):
        y = 10 + H * fy; step = w / 7
        if kind == "zig":
            pts = [(10 + i * step, y + (H * 0.04 if i % 2 else -H * 0.04)) for i in range(8)]
            dd.line(pts, fill=(255, 255, 255, 255), width=lw)
        else:
            for i in range(1, 7):
                x = 10 + i * step; r = H * 0.035
                dd.ellipse((x - r, y - r, x + r, y + r), fill=band + (255,))
    lay.paste(deco, (0, 0), Image.composite(deco, Image.new("RGBA", lay.size, (0, 0, 0, 0)), mask).split()[3])
    if angle: lay = lay.rotate(angle, expand=True, resample=Image.BICUBIC)
    img.paste(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)), lay)


def pastel_dots(img, rng, n=70):
    """Scatter soft pastel confetti dots over the background (the Easter version of snow())."""
    im = img.convert("RGBA"); lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    w, h = im.size
    for _ in range(n):
        r = int(rng.integers(4, 12)); a = int(rng.integers(50, 120)); col = EA_PASTELS[int(rng.integers(0, len(EA_PASTELS)))]
        x, y = int(rng.integers(0, w)), int(rng.integers(0, h))
        d.ellipse((x - r, y - int(r * 1.3), x + r, y + int(r * 1.3)), fill=col + (a,))
    return Image.alpha_composite(im, lay.filter(ImageFilter.GaussianBlur(1))).convert("RGB")


def easter_thumbnail(path, n, seed, year):
    """1280x720: big "60 EASTER TRIVIA" on lavender with drawn pastel eggs and the year."""
    w, h = 1280, 720
    rng = np.random.default_rng(seed)
    im = pastel_dots(gradient(EA_THEME[0], EA_THEME[1], rng, w, h), rng, 50)
    for cx, cy, eh, col, ang in [(1010, 210, 300, EA_PASTELS[0], -12), (1185, 330, 190, EA_PASTELS[1], 14),
                                 (850, 360, 170, EA_PASTELS[2], 8)]:
        _egg(im, cx, cy, eh, col, rng, ang)
    d = ImageDraw.Draw(im)
    yellow, dark = EA_THEME[3], EA_THEME[4]
    d.text((60, 40), str(n), font=font("Black", 250), fill=(255, 255, 255), stroke_width=10, stroke_fill=(0, 0, 0))
    d.text((60, 335), "EASTER", font=font("Black", 124), fill=yellow, stroke_width=8, stroke_fill=(0, 0, 0))
    f = font("Black", 104); tw = d.textlength("TRIVIA", font=f)
    d.rounded_rectangle((55, 500, 55 + tw + 50, 500 + 132), 30, fill=(255, 255, 255))
    d.text((80, 566), "TRIVIA", font=f, fill=dark, anchor="lm")
    d.text((1230, 600), str(year), font=font("Black", 150), fill=(255, 255, 255), stroke_width=8, stroke_fill=(0, 0, 0), anchor="rm")
    im.save(path, quality=92)


def make_easter(a, seed, rng, ep, made, made_p, out, now):
    return make_special(a, seed, rng, ep, made, made_p, out, now, EA_SPEC)


EA_SPEC = dict(
    kind="easter", prefix="easter", bank=EA_BANK, theme=EA_THEME, es=EA, drop=EA_DROP,
    tag=lambda now: f"easter-{easter_year(now)}", year=easter_year, thumb=easter_thumbnail,
    title="{n} Easter Trivia Questions | Family Easter Quiz {y}",
    alt_title="Easter Quiz {y}: {n} Easter Trivia Questions and Answers",
    desc_top="Easter trivia quiz: {n} Easter questions and answers for family game night or the classroom! "
             "{r} rounds, each from easy to hard: {names}. Each question gets {cd} seconds, then the answer. "
             "Put it on the TV, grab a pen, keep score and comment your total!",
    desc_end="\n\nHappy Easter! New quiz every week. Subscribe so you don't miss the next one.\n\n"
             "#easter #eastertrivia #easterquiz #familygamenight #trivia #quiz",
    tags=["easter trivia", "easter quiz {y}", "easter trivia for kids", "easter games for family", "family trivia"],
    tiktok="#easter #quiz #trivia #fyp")


# --- Seasons (2026-12-21), in priority order: (kind, spec, tag_fn, open (month, day), close (month, day)), UTC.
# Windows may cross the year end; open / close may be a function of the year (Easter). An earlier season whose window holds `now` and is not made yet goes first, so
# Christmas wins Dec 21-24 until christmas-<year> is made; then the Wed Dec 23 slot makes the NYE episode.
SEASONS = [
    ("christmas", XMAS_SPEC, XMAS_SPEC["tag"], (11, 15), (12, 24)),
    ("newyear", NY_SPEC, NY_SPEC["tag"], (12, 21), (1, 1)),
    ("superbowl", SB_SPEC, SB_SPEC["tag"], SB_OPEN, SB_CLOSE),  # before Valentine's: same window, the game is the bigger draw
    ("valentines", VAL_SPEC, VAL_SPEC["tag"], (1, 10), (2, 14)),
    ("stpatricks", SP_SPEC, SP_SPEC["tag"], (2, 15), (3, 17)),  # before Easter: overlaps Easter's window, earlier event
    ("easter", EA_SPEC, EA_SPEC["tag"], easter_open, easter_close),  # (month, day) computed per year (Easter moves)
]
SEASON_SPECS = {k: sp for k, sp, *_ in SEASONS}
# looked up at call time (module globals) so tests can monkeypatch make_christmas / make_newyear
SEASON_MAKERS = {"christmas": lambda *a: make_christmas(*a), "newyear": lambda *a: make_newyear(*a),
                 "valentines": lambda *a: make_valentines(*a), "superbowl": lambda *a: make_superbowl(*a),
                 "stpatricks": lambda *a: make_stpatricks(*a), "easter": lambda *a: make_easter(*a)}
# Episodes with a module of their own (--special <name>): never a season, never a bandit arm. Started by hand there is no fallback episode.
ONE_OFFS = ("flags",  # src/flag_longform.py: all 195 flags; blocked for upload until flag_longform.publish_block() says None
            "pub")    # src/pub_quiz.py: five rounds, five games; also takes every second Wednesday by itself (pub_turn below)
_has = lambda made, tag: any(m.get("special") == tag or (m.get("arms") or {}).get("special") == tag for m in made)


def _in_window(now, start, end):
    if callable(start): start = start(now.year)
    if callable(end): end = end(now.year)
    md = (now.month, now.day)
    return start <= md <= end if start <= end else (md >= start or md <= end)


def season_due(now, made, special="auto", lang="en"):
    """The seasonal kind this run makes, or None. --special <kind> forces it, none disables all, auto = English quiz,
    the first season (SEASONS order) whose window holds now and whose tag is not in made_quiz_native.json yet."""
    if special != "auto": return special if special in SEASON_SPECS else None
    if lang != "en": return None
    for kind, _sp, tag_fn, start, end in SEASONS:
        if not _in_window(now, start, end): continue
        if not _has(made, tag_fn(now)): return kind
    return None


def make_worksheet(a, seed, rng, ep, made, made_p, out, picture=False):
    """lq_len arm "worksheet": 10 themed paper worksheets x 10 questions (src/worksheet_long.py), ~12-14 min.
    picture=True: lq_len "picture", up to 8 flag / real-or-fake flag / emoji sheets (flags + emoji Shorts get ~2x the
    views of text trivia), ~10-12 min."""
    import worksheet_long as WL
    from make_video import tts_factory
    if picture:
        sheets = WL.pick_picture_sheets(rng, min(a.sheets, 8), a.per_sheet, min_sheets=1 if a.sheets < 4 else None)
    else:
        sheets = WL.pick_sheets(rng, a.sheets, a.per_sheet)
    kind = "picture" if picture else "worksheet"
    n, names = sum(len(q) for _, q in sheets), [t for t, _ in sheets]
    hook_t = rng.choice(WL.PICTURE_HOOKS if picture else WL.HOOKS); hook = WL.hook_text(hook_t, n); voice = rng.choice(WL.VOICES)
    print(f"lq_len: {kind} ({len(sheets)} sheets, {n} questions, hook {hook!r})")
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M")
    mp4, jpg = out / f"longquiz-{stamp}.mp4", out / f"longquiz-{stamp}.jpg"
    raw, memo = tts_factory(1.1), {}
    def tts(text, v):
        if (text, v) not in memo: memo[(text, v)] = raw(text, v)
        return memo[(text, v)]
    dur, chapters = WL.build(sheets, hook, voice, mp4, tts, seed)
    thumb_style = thumbs.try_subject(jpg, thumbs.grid_for(None, ep), thumbs.grid_line(None, ep), style="quiz_grid")  # as the other episodes
    if not thumb_style:  # live run, pictures missing: a clean worksheet page (no sticky note) as the thumbnail frame
        thumb_style, still = thumbs.pick_style(rng, "quiz"), out / "ws-still.jpg"
        try: WL.page(sheets[0][0], sheets[0][1], 1, len(sheets)).save(still, quality=92)
        except Exception as e: print("worksheet still failed:", str(e)[:200])
        ok = thumbs.safe_make(jpg, hook, thumb_style, mp4, n, seed, frame=still)
        still.unlink(missing_ok=True)
        if not ok:
            WL.thumbnail(jpg, hook, n, seed)
    if picture:
        title = rng.choice([f"{hook} | Guess the Flag & Emoji Quiz #{ep}",
                            f"Guess the Flag & Emoji Quiz - {n} Questions | Quiz #{ep}",
                            f"{hook}? Flags, Fake Flags & Emoji Movies | Quiz #{ep}".replace("??", "?")])[:100]
    else: title = rng.choice([f"{hook} | {n} Question Worksheet Quiz #{ep}",
                        f"{n} Question Worksheet Quiz - {hook} | Quiz #{ep}",
                        f"{hook}? {len(sheets)} Worksheets, {n} Questions | Quiz #{ep}".replace("??", "?")])[:100]
    desc = (f"{n} trivia questions on {len(sheets)} paper worksheets: {', '.join(names)}. Every sheet goes from easy to hard. "
            "Grab a pen, write your answers before the pen does, keep score and comment your total!\n\nChapters:\n"
            + "\n".join(f"{ts(s)} {lbl}" for s, lbl in chapters)
            + "\n\nNew quiz every week. Subscribe so you don't miss it.\n\n#quiz #trivia #worksheet #generalknowledge #triviaquiz"
            + (" #flagquiz #emojiquiz #guesstheflag" if picture else ""))
    arms = {"hook": hook_t, "voice": voice, "theme": kind, "format": "longform_native", "thumb_style": thumb_style,
            "lq_len": kind}
    meta = {"file": mp4.name, "thumbnail": jpg.name, "title": title,
            "alt_title": f"How Many of These {n} Questions Can You Answer? | Worksheet Quiz #{ep}"[:100],
            "description": desc, "category": "Trivia", "seed": seed, "arms": arms, "duration": round(dur, 1), "rounds": names,
            "tags": ["trivia quiz", "worksheet quiz", "general knowledge quiz", f"{n} trivia questions", "quiz", "trivia",
                     "quiz with answers"]
                    + (["flag quiz", "guess the flag", "emoji quiz", "real or fake flags"] if picture else [])
                    + [f"{nm.lower()} quiz" for nm in names[:6]],
            "tiktok_caption": f"{hook} #quiz #trivia #fyp"}
    (out / f"longquiz-{stamp}.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    WL.mark_seen([q["key"] for _, qs in sheets for q in qs if q.get("key")])
    made.append({"ep": ep, "title": title, "arms": arms, "created": dt.datetime.now(dt.timezone.utc).isoformat()})
    made_p.write_text(json.dumps(made, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"video": str(mp4), "duration": meta["duration"], "title": title}, ensure_ascii=False))


def season_left(kind, now):
    """Days until the window of this season closes (0 = last day)."""
    close = next(c for k, _s, _t, _o, c in SEASONS if k == kind); day = now.date()
    for y in (now.year, now.year + 1):
        md = close(y) if callable(close) else close
        if (end := dt.date(y, *md)) >= day: return (end - day).days


def pub_turn(a, now, made, lang="en"):
    """True when this automatic run makes the five-round pub quiz in the slot it already has (pub_quiz.due: Wed 30 Dec 2026, then every
    second Wednesday). Anything asked for by hand (a season, a theme, an arm, a test size) wins, and so does a season that has no other
    slot left. Fails soft: no answer means the normal episode."""
    if a.special != "auto" or a.theme != "auto" or a.length != "auto" or lang != "en" or os.environ.get("TEST") == "true": return False
    if any(v is not None for v in (a.rounds, a.per_round, a.min_sec, a.max_sec)): return False
    try:
        import pub_quiz
        if not pub_quiz.due(now, made): return False
        kind = season_due(now, made, "auto", lang)
        if kind and season_left(kind, now) < 7: print(f"pub quiz: {kind} closes within a week, it goes first"); return False
        return True
    except Exception as e: print("pub quiz: turn not checked, normal episode:", str(e)[:200]); return False


def theme_still(theme, style):
    """The theme's own thumbnail picture (assets/quiz_themes, no text in it), or None."""
    import quiz_theme as QT
    p = ROOT / "assets" / "quiz_themes" / f"{QT.info(theme)['slug']}_{'frame' if style == 'frame' else 'portrait'}.jpg"
    return p if p.exists() else None


def make_themed(a, theme, seed, rng, ep, made, made_p, out):
    """The standard episode: one theme from data/original_trivia.json. Questions count as used only once the video exists."""
    import quiz_theme as QT
    from make_video import tts_factory
    inf = QT.info(theme); slug = inf["slug"] or "theme"
    # own draw per episode: when a run dies after the upload, the retry marks the questions that were really shown as used
    rounds = QT.pick_rounds(theme, random.Random(f"{slug}:{ep}"), a.rounds or 5, a.per_round or 10)
    rest = [t for t in QT.next_themes() if t != theme]
    soon = f"{QT.info(rest[0])['adj']} Quiz" if rest else None
    hook_t, voice, theme_i = rng.choice(QT.HOOKS), rng.choice(VOICES), rng.randrange(len(THEMES))
    goal = lambda rs: dict(n=sum(len(r["qs"]) for r in rs), p=QT.points(rs), g=round(QT.points(rs) * 0.8))
    hook = lambda rs: hook_t.format(adj=inf.get("low", inf["adj"].lower()), **goal(rs))
    raw, memo = tts_factory(1.1), {}
    def tts(text, v):
        if (text, v) not in memo: memo[(text, v)] = raw(text, v)
        return memo[(text, v)]
    print(f"theme: {theme} ({len(rounds)} rounds)")
    rounds, no_easy, est = QT.fit(rounds, theme, hook, voice, tts, a.max_sec or QT.LIMIT, soon)
    if est > XMAS_LIMIT: raise RuntimeError(f"{est:.0f} s is too long for the channel")
    qs = [q for r in rounds for q in r["qs"]]; n = len(qs)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M")
    mp4, jpg = out / f"longquiz-{stamp}.mp4", out / f"longquiz-{stamp}.jpg"
    dur, chapters = QT.build(rounds, theme, hook(rounds), voice, mp4, tts, seed, theme_i, no_easy, soon)
    style = thumbs.try_subject(jpg, thumbs.grid_for(slug, ep), thumbs.grid_line(slug, ep), style="quiz_grid")
    if not style:  # live run, pictures missing: the old style
        style = thumbs.pick_style(); still = theme_still(theme, style); own = None
        if still is None:  # a new theme without a picture yet
            still = own = out / "lq-still.jpg"
            thumb_still(own, THEMES[theme_i], np.random.default_rng(seed), style)
        if not thumbs.safe_make(jpg, inf["thumb"], style, None, n, seed, thumb_text=inf["thumb"], frame=still):
            thumbnail(jpg, inf["thumb"], n, THEMES[theme_i], np.random.default_rng(seed))
        if own: own.unlink(missing_ok=True)
    lt, title = titles.pick(titles.QUIZ, rng, "quiz_long", **goal(rounds), theme=inf["adj"], about=inf["about"].title().replace("The ", "the "),
                             span=inf.get("span", titles.EASY_HARD))
    arms = {"hook": hook_t, "voice": voice, "theme": str(theme_i), "format": "longform_native", "thumb_style": style,
            "lq_len": "std", "lt_title": lt, "quiz_theme": slug}
    meta = {"file": mp4.name, "thumbnail": jpg.name, "title": title,
            "alt_title": f"How Many of These {n} {inf['adj']} Questions Can You Answer?"[:100],
            "description": QT.description(rounds, theme, chapters, ts), "category": "Trivia", "seed": seed, "arms": arms,
            "duration": round(dur, 1), "rounds": [r["name"] for r in rounds], "question_ids": [q["id"] for q in qs],
            "tags": [f"{inf['adj'].lower()} quiz", f"{inf['adj'].lower()} trivia", f"{inf['adj'].lower()} questions and answers",
                     "trivia quiz", f"{n} trivia questions", "quiz with answers", "quiz", "trivia", "easy to hard quiz" if "curve" not in inf else "50 question quiz"],
            "tiktok_caption": f"{inf['adj']} quiz: can you score {goal(rounds)['g']} of {goal(rounds)['p']} points? #quiz #trivia #fyp"}
    (out / f"longquiz-{stamp}.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    Q.mark_used(qs)
    made.append({"ep": ep, "title": title, "arms": arms, "created": dt.datetime.now(dt.timezone.utc).isoformat()})
    made_p.write_text(json.dumps(made, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"video": str(mp4), "duration": meta["duration"], "title": title}, ensure_ascii=False))
    return meta


def smoke_sheets(a, seed, rng, ep, made, made_p, out, length):
    """TEST runs also render the worksheet and the picture arm, 2 sheets x 4 questions each."""
    import time
    if os.environ.get("TEST") != "true": return
    for k, picture in ((1, False), (2, True)):
        if length == ("picture" if picture else "worksheet"): continue
        time.sleep(61)  # new minute = new file stamp
        a.sheets, a.per_sheet = 2, 4
        make_worksheet(a, seed, rng, ep + k, made, made_p, out, picture=picture)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out"); ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--rounds", type=int, default=None); ap.add_argument("--per-round", type=int, default=None)
    ap.add_argument("--len", dest="length", default="auto", choices=["auto", "std", "long", "worksheet", "picture"],
                    help="lq_len arm; auto = EN: every 3rd episode worksheet, episodes 4, 7, 10, 16, 19, 22, ... picture, "
                         "else alternates std/long (explicit --rounds etc. win)")
    ap.add_argument("--sheets", type=int, default=10, help="worksheet arm: number of 10-question sheets (test: 2)")
    ap.add_argument("--per-sheet", type=int, default=10, help="worksheet arm: questions per sheet (test: 3)")
    ap.add_argument("--lang", "--channel", dest="lang", default="en", choices=["en", "es", "quiz_es"],
                    help="en (default) or es / quiz_es: Spanish quiz from data/questions_es.json")
    ap.add_argument("--theme", default="auto", help='standard episode: a theme of data/original_trivia.json ("Space"); auto = the next one '
                    "with enough unused questions; none = the old mixed episode")
    ap.add_argument("--min-sec", type=float, default=None); ap.add_argument("--max-sec", type=float, default=None)
    ap.add_argument("--special", default="auto", choices=["auto", "none"] + [k for k, *_ in SEASONS] + list(ONE_OFFS),
                    help="auto = one episode per season (SEASONS, UTC): Christmas Nov 15-Dec 24, New Year's Eve Dec 21-Jan 1 "
                         "(after Christmas), Super Bowl then Valentine's Jan 10-Feb 14, St. Patrick's Feb 15-Mar 17, Easter "
                         "(4 weeks before -> Easter Sunday); a season name = force it; none = never; "
                         "flags = the one-off with all 195 flags (src/flag_longform.py); pub = the five-round pub quiz (src/pub_quiz.py), which auto also makes every second Wednesday")
    ap.add_argument("--now", default=None, help="pretend this UTC time when choosing the episode (dry runs), e.g. 2026-12-30T14:00")
    a = ap.parse_args()
    import learn
    from make_video import tts_factory
    seed = a.seed if a.seed is not None else random.SystemRandom().randrange(1 << 30)
    rng = random.Random(seed)
    lang = "es" if a.lang in ("es", "quiz_es") else "en"; es = ES if lang == "es" else None
    made_p = learn.sp("made", "quiz_native_es" if es else "quiz_native")
    made = json.loads(made_p.read_text()) if made_p.exists() else []
    ep = len(made) + 1
    now = dt.datetime.fromisoformat(a.now).replace(tzinfo=dt.timezone.utc) if a.now else dt.datetime.now(dt.timezone.utc)
    if a.special in ONE_OFFS:
        import flag_longform, pub_quiz
        (ROOT / a.out).mkdir(exist_ok=True)
        return {"flags": flag_longform, "pub": pub_quiz}[a.special].make(a, seed, rng, ep, made, made_p, ROOT / a.out, now)
    pub = pub_turn(a, now, made, lang)
    if pub:
        import pub_quiz
        print(f"pub quiz: its turn ({now:%a %Y-%m-%d %H:%M} UTC)")
        (ROOT / a.out).mkdir(exist_ok=True)
        try:
            with pub_quiz.time_limit(): return pub_quiz.make(a, seed, rng, ep, made, made_p, ROOT / a.out, now)
        except (Exception, SystemExit) as e:  # any fault: the slot gets the normal themed quiz, never two videos and never none
            import traceback; traceback.print_exc()
            print(f"::warning::pub quiz failed, themed quiz instead: {str(e)[:300]}")
            for f in (ROOT / a.out).glob("longquiz-pub-*"): f.unlink()
            a.length = "std"  # not a worksheet, whatever the episode number says
            made = json.loads(made_p.read_text()) if made_p.exists() else []; ep = len(made) + 1
    kind = season_due(now, made, a.special, lang)
    if kind and not pub:  # after a failed pub quiz the slot is a themed quiz, not a season
        test = os.environ.get("TEST") == "true"
        sp = SEASON_SPECS[kind]
        print(f"special: {sp['tag'](now)} (--special {a.special}, {now:%Y-%m-%d} UTC)")
        try:
            (ROOT / a.out).mkdir(exist_ok=True)
            SEASON_MAKERS[kind](a, seed, rng, ep, made, made_p, ROOT / a.out, now)
            if not test: return
            print("TEST: also smoke the normal episode")
            import time; time.sleep(61)  # new minute = new file stamp
        except Exception as e:  # fail soft: never lose the week's upload (smoke tests fail loudly)
            import traceback; traceback.print_exc()
            if test: raise
            print(f"{kind} -> normal episode:", str(e)[:300])
            for f in (ROOT / a.out).glob(f"longquiz-{sp['prefix']}-*"): f.unlink()
        ep = len(made) + 1
    custom = any(v is not None for v in (a.rounds, a.per_round, a.min_sec, a.max_sec))
    length = a.length if a.length != "auto" else "std" if a.theme != "auto" else (  # --theme asks for the standard episode
        "worksheet" if lang == "en" and not custom and ep % 3 == 0 else
        "picture" if lang == "en" and not custom and (ep % 6 == 4 or ep % 12 == 7) else  # 114 picture q (flags_world): 3 in 12
        "long" if lang == "en" and not custom and ep % 2 == 0 else "std")
    if length == "long" and a.length == "auto":
        try:
            import long_uploads
            if not long_uploads.allowed("quiz_es" if es else "quiz"):  # 19-25 min would be rejected (state/long_uploads.json)
                print("lq_len long -> std: channel cannot upload > 15 min yet (state/long_uploads.json)"); length = "std"
        except Exception as e: print("long upload status skipped:", str(e)[:200])
    out = ROOT / a.out; out.mkdir(exist_ok=True)
    if length in ("worksheet", "picture"):
        if lang == "en":
            try:
                return make_worksheet(a, seed, rng, ep, made, made_p, out, picture=length == "picture")
            except Exception as e:  # fail soft: never lose the week's upload (smoke tests fail loudly)
                import traceback; traceback.print_exc()
                if os.environ.get("TEST") == "true": raise
                print(f"lq_len {length} -> std:", str(e)[:300])
                for f in out.glob("longquiz-*"): f.unlink()
        length = "std"
    own_rounds = None
    if length == "long" and lang == "en":
        try:
            own_rounds = own_mixed_rounds(random.Random(f"long:{ep}"), a.rounds or LENGTHS["long"]["rounds"],
                                          a.per_round or LENGTHS["long"]["per_round"])
            print(f"lq_len: long own bank ({len(own_rounds)} rounds x {a.per_round or LENGTHS['long']['per_round']})")
        except RuntimeError as e:
            print("lq_len long -> std:", e)
            length = "std"
    if length == "std" and lang == "en" and a.theme != "none":
        try:
            import quiz_theme as QT
            ready = QT.next_themes(n_rounds=a.rounds or 5, per=a.per_round or 10)
            theme = a.theme if a.theme != "auto" else ready[0] if ready else None
            if theme:
                make_themed(a, theme, seed, rng, ep, made, made_p, out)
                return smoke_sheets(a, seed, rng, ep, made, made_p, out, length)
            print("no theme with enough unused questions left: old mixed episode")
        except Exception as e:  # fail soft: never lose the upload (test renders and a theme asked for by name fail loudly)
            import traceback; traceback.print_exc()
            if os.environ.get("TEST") == "true" or a.theme != "auto" or isinstance(e, thumbs.SubjectError): raise  # SubjectError: dry runs only
            print("themed -> mixed episode:", str(e)[:300])
            for f in out.glob("longquiz-*"): f.unlink()
    for key, v in LENGTHS[length].items():  # explicit flags (test renders) override the arm's numbers
        if getattr(a, key) is None: setattr(a, key, v)
    print(f"lq_len: {length}")
    k = a.per_round
    plan = [("easy", round(k * 0.4)), ("medium", round(k * 0.4)), ("hard", k - 2 * round(k * 0.4))]
    own_long = own_rounds is not None
    if own_long:
        rounds = own_rounds
        names = [nm for nm, _ in rounds]
        def pick_extra(nm):
            have = {Q._key(q["q"]) for _, qq in rounds for q in qq}
            pool = Q.theme_pool()
            cand = [dict(q, options=list(q["options"])) for qs in pool.values() for q in qs
                    if q["difficulty"] == "hard" and Q._key(q["q"]) not in have]
            if not cand: return []
            q = rng.choice(cand); rng.shuffle(q["options"]); return [q]
    elif es:  # local verified bank; pick_file skips questions the quiz_es Shorts / earlier long-forms already used
        names = ["Cultura general"] + rng.sample(["Geografía", "Historia", "Ciencia", "Animales"], min(a.rounds - 1, 4))
        rounds = [(nm, Q.pick_file("es", nm, k, rng, plan)) for nm in names]
        pick_extra = lambda nm: Q.pick_file("es", nm, 1, rng, [("hard", 1)])
    else:
        ids = {v: k_ for k_, v in Q.CATEGORIES.items()}
        names = ["General Knowledge"] + rng.sample(ROUND_POOL, min(a.rounds - 1, len(ROUND_POOL)))
        try:
            rounds = [(nm, Q.pick(ids[nm], k, rng, plan)) for nm in names]
        except RuntimeError as e:  # fail soft: the long arm needs more fresh questions; never lose the week's upload
            if length != "long": raise
            print("lq_len long -> std:", e); length = "std"
            for key, v in LENGTHS["std"].items(): setattr(a, key, v)
            k = a.per_round; plan = [("easy", 4), ("medium", 4), ("hard", 2)]
            names = names[:a.rounds]
            rounds = [(nm, Q.pick(ids[nm], k, rng, plan)) for nm in names]
        pick_extra = lambda nm: Q.pick(ids[nm], 1, rng, [("hard", 1)])
        qq = [q for _, r in rounds for q in r]; share = sum(bool(q.get("unchecked")) for q in qq) / max(1, len(qq))
        if share > 0.2:  # OpenTDB failed: old questions nobody checked, without a real difficulty
            print(f"{share:.0%} of the questions are from the unchecked OpenTriviaQA set: worksheet episode instead")
            try: return make_worksheet(a, seed, rng, ep, made, made_p, out)
            except Exception as e: print("worksheet failed, keeping the mixed episode:", str(e)[:300])
    hook, voice, theme = rng.choice(es["hooks"] if es else [h.replace("40+", "80+") if length == "long" else h for h in HOOKS]), rng.choice(es["voices"] if es else VOICES), rng.randrange(len(THEMES))
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M")
    mp4, jpg = out / f"longquiz-{stamp}.mp4", out / f"longquiz-{stamp}.jpg"
    raw, memo = tts_factory(1.05 if es else 1.1), {}
    def tts(text, v):  # cached: the length plan and the render speak each line once
        if (text, v) not in memo: memo[(text, v)] = raw(text, v)
        return memo[(text, v)]
    for _ in range(40 if length == "long" else 12):  # fit 8:30-12:00: mid-rolls need 8:00+, longer hurts retention
        est, _c = build(rounds, hook, voice, mp4, tts, seed, theme, timing_only=True, es=es)
        print(f"plan: {sum(len(q) for _, q in rounds)} questions = {est:.0f} s")
        if est > a.max_sec:
            big = max(rounds, key=lambda r: len(r[1])); big[1].pop(len(big[1]) // 2)  # drop a mid-difficulty question
        elif est < a.min_sec:
            nm, qq = min(rounds, key=lambda r: len(r[1])); qq += pick_extra(nm)
        else: break
    else:
        if not (length == "long" and est >= 510):  # a long plan that misses its window still has mid-rolls: keep it
            raise SystemExit(f"could not fit {a.min_sec}-{a.max_sec} s (last plan {est:.0f} s)")
    n = sum(len(q) for _, q in rounds)
    dur, chapters = build(rounds, hook, voice, mp4, tts, seed, theme, es=es)
    thumb_style = thumbs.try_subject(jpg, thumbs.grid_for(None, ep), thumbs.grid_line(None, ep, bool(es)), style="quiz_grid")
    if not thumb_style:  # live run, pictures missing: the old style
        thumb_style, still = thumbs.pick_style(), out / "lq-still.jpg"
        try: thumb_still(still, THEMES[theme % len(THEMES)], np.random.default_rng(seed), thumb_style)
        except Exception as e: print("thumb still failed:", str(e)[:200])
        ok = thumbs.safe_make(jpg, hook, thumb_style, None, es["thumb_n"].format(n=n) if es else n, seed,
                              thumb_text=THUMB_WORDS.get(hook, hook), frame=still)  # no video: never a text card
        still.unlink(missing_ok=True)
        if not ok:
            thumbnail(jpg, hook, n, THEMES[theme % len(THEMES)], np.random.default_rng(seed),
                      es["thumb_n"] if es else "{n} QUESTIONS")  # old thumbnail as fallback
    lt = None
    tn = titles.clean_count(n)  # clean number, never above the real count (96 -> "90+")
    if es: title = f"{tn} Preguntas de Cultura General - {hook} | Quiz #{ep}"[:100]
    else: lt, title = titles.pick(titles.QUIZ_MIX, rng, "quiz_long", n=n, g=round(n * 0.8))
    source = ("\n\nQuestions from our own quiz bank." if own_long else
              "\n\nQuestions from the Open Trivia Database (opentdb.com) / OpenTriviaQA, licensed CC BY-SA 4.0.")
    desc = (f"{n} preguntas de cultura general en {len(rounds)} rondas: {', '.join(names)}. Cada pregunta tiene "
            f"{int(CD)} segundos. ¡Lleva la cuenta y comenta tu puntaje!\n\nCapítulos:\n"
            + "\n".join(f"{ts(s)} {lbl}" for s, lbl in chapters)
            + "\n\nUn quiz nuevo cada semana. Suscríbete para no perderte el próximo.\n\n"
            "#quiz #trivia #culturageneral #preguntasyrespuestas #quizdeculturageneral") if es else (f"{n} trivia questions in {len(rounds)} rounds: {', '.join(names)}. Each question gets "
            f"{CD_TEXT} seconds. Keep score and comment your total!\n\nChapters:\n"
            + "\n".join(f"{ts(s)} {lbl}" for s, lbl in chapters)
            + "\n\nNew quiz every week. Subscribe so you don't miss it.\n\n"
            "#quiz #trivia #generalknowledge #triviaquiz #brainteaser" + source)
    arms = {"hook": hook, "voice": voice, "theme": str(theme), "format": "longform_native", "thumb_style": thumb_style, "lq_len": length}
    if lt: arms["lt_title"] = lt
    tags = (["quiz de cultura general", "preguntas de cultura general", f"{n} preguntas", "quiz", "trivia",
             "preguntas y respuestas", "test de cultura general", "quiz con respuestas"] + [f"quiz de {nm.lower()}" for nm in names[1:]]) if es else None
    alt = "" if es else f"How Many of These {n} Trivia Questions Can You Answer?"
    meta = {"file": mp4.name, "thumbnail": jpg.name, "title": title, "alt_title": alt, "description": desc, "category": "Trivia",
            "seed": seed, "arms": arms, "duration": round(dur, 1), "rounds": names,
            "tags": tags or ["trivia quiz", "general knowledge quiz", f"{n} trivia questions", "quiz", "trivia",
                     "pub quiz", "brain test", "quiz with answers"] + [f"{nm.lower()} quiz" for nm in names[1:]],
            "tiktok_caption": f"{hook} #quiz #trivia #fyp"}
    if own_long:
        meta["question_ids"] = [q["id"] for _, qq in rounds for q in qq if q.get("id")]
    (out / f"longquiz-{stamp}.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    if own_long:
        Q.mark_used([q for _, qq in rounds for q in qq])
    made.append({"ep": ep, "title": title, "arms": arms, "created": dt.datetime.now(dt.timezone.utc).isoformat()})
    made_p.write_text(json.dumps(made, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"video": str(mp4), "duration": meta["duration"], "title": title}, ensure_ascii=False))
    smoke_sheets(a, seed, rng, ep, made, made_p, out, length)


if __name__ == "__main__":
    main()
