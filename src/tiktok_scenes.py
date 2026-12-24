"""The slower quizzes (trivia, listfill, worksheet) laid out for TikTok: python src/make_video.py --channel quiz --format trivia --pace tiktok

Same questions, voice and timing as the YouTube Shorts, other places: everything on the middle of the phone and in the part TikTok leaves free
(phone_zones.py). The question fills the wide part above the icon column, the answers and the timer stand under it, as wide as fits beside the icons.
emoji, flags and fakeflag have their own fast cut (tiktok_quiz.py), which also calls this file. Nothing goes into state/made.json (posted by hand).
"""
import json

import anim as A
import phone_zones as Z
import quiz_formats as QF
import render as R
import tiktok_quiz as TQ

FORMATS = ("trivia", "listfill", "worksheet")
CX = Z.CX
HEAD = (Z.Y0 + 6, 360)                     # hook, question number, closing line
CARD = (382, 690)                          # the question
LIST = (706, 1308)                         # the answers
LOW_Y = 1440                               # timer, then the answer in big letters or the fact
BOX_W = 640                                # answers: they grow 5 % when they are right and still stay left of the icons


class Phone:
    """Mixin for render.Scene: the same parts in the places above."""

    def head(self, text, k=1.0):
        def make():
            one, two = (R.text_img(text.upper(), "Black", 100, fill=self.acc, stroke=7, max_w=900, max_lines=n, min_size=40, balance=n > 1) for n in (1, 2))
            two = A.scaled(two, min(1.0, (HEAD[1] - HEAD[0]) / two.height)); return one if one.width <= 920 and one.height >= two.height / 2 else two  # whichever has the bigger letters
        return A.Sprite(R.cached(("tkhead", text, self.acc), make), CX, sum(HEAD) / 2, k)

    def strip(self, p, L):
        pop = lambda at, frm=0.7: A.lerp(frm, 1.0, A.ease_out_back(A.prog(p.lt, at, 0.22)))
        if p.kind == "reveal" and p.last and p.closing_text: return [self.head(p.closing_text, pop(0.35))] if p.lt > 0.35 else [self.chip(p)]
        if p.kind == "reveal" and p.n >= 4 and p.i == p.n // 2 and not p.last and not getattr(p, "ask", None) and p.lt > 0.35:
            return [self.head(self.ui.get("mid", "Keeping score? Comment it!"), pop(0.35))]
        if p.i == 1 and p.hook and not (p.kind == "reveal" and p.lt > 0.5): return [self.head(p.hook, pop(0, 0.9) if p.kind == "q" else 1.0)]
        return [self.chip(p)]

    def chip(self, p):
        last = p.i == p.n; word = self.ui.get("hard" if p.q.get("difficulty") == "hard" or "hard" in str(p.hook or "").lower() else "last", "LAST")
        return A.Sprite(R.pill(f"{p.i} OF {p.n}" + (f": {word}" if last else ""), 66, R.RED if last else self.acc, (255, 255, 255) if last else R.INK), CX, sum(HEAD) / 2)

    def timer_sprites(self, p): return [s.moved(CX - R.TIMER_CX, LOW_Y - R.TIMER_CY) for s in super().timer_sprites(p)]

    def reveal_extra(self, p, L):
        if p.kind != "reveal": return []
        k = A.ease_out_back(A.prog(p.lt, 0.2, 0.25), 1.2)
        if k <= 0: return []
        why = p.q.get("why")
        img = R.cached(("tkwhy", why, self.acc), lambda: self.fact(why)) if why else TQ.txt(str(p.q["answer"]).upper(), 120, self.acc, lines=2)
        return [A.Sprite(img, CX, LOW_Y, min(A.lerp(0.7, 1, k), max(1.0, TQ.COL_W / img.width)), min(1, k * 2))]

    def fact(self, text):
        from PIL import Image, ImageDraw
        d = ImageDraw.Draw(Image.new("RGB", (8, 8))); f, lines = R.wrap(d, R.short_fact(text), "Black", 56, BOX_W - 60, 3, min_size=36)
        lh = int(f.size * 1.15); im = R.panel(BOX_W, lh * len(lines) + 48, (14, 16, 34), radius=34, grad=False, outline=self.acc + (255,), ow=5)
        for k, l in enumerate(lines): R.text_layer(im, (im.width / 2, 44 + k * lh + lh / 2), l, f, (255, 255, 255))
        return im


class Trivia(Phone, R.Scene):
    TILE_H, GAP = 140, 14

    def option_tile(self, k, text, color=None, w=BOX_W, h=TILE_H):
        """With a clear white edge: a purple tile on a purple background was hard to see as a tile."""
        def make():
            from PIL import Image, ImageDraw
            im = super(Trivia, self).option_tile(k, text, color, w, h).copy(); lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
            ImageDraw.Draw(lay).rounded_rectangle((20, 20, 19 + w, 19 + h), 34, outline=(255, 255, 255, 215), width=6); im.alpha_composite(lay); return im
        return R.cached(("tkopt", k, text, color, w, h), make)

    def card(self, text, hi=-1, w=920, size=100, min_size=68, max_lines=2): return super().card(text, hi, w, size, min_size, max_lines)

    def body(self, p, L):
        ys = [LIST[0] + self.TILE_H / 2 + k * (self.TILE_H + self.GAP) for k in range(len(L["tiles"]))]
        tiles = self.option_sprites(p, L, ys, CX); own = [id(t) for t in L["tiles"]]
        for s in tiles:
            if id(s.img) in own and p.kind == "reveal": s.alpha = max(s.alpha, 0.55)  # wrong ones fade less: at 35 % only their words at the left were left to see
        return [self.card_sprite(p, L, cy=sum(CARD) / 2, punch=False)] + tiles


class ListFill(Phone, QF.ListFillScene):
    CARD_W, CARD_TOP, ROW_W, ROW_CX = 896, CARD[0], BOX_W, CX
    ROW0, ROW_H, ROW_GAP = LIST[0], 92, 10
    CARD_VIS, CARD_LINES = 170, 2
    ROW_PAD = 280  # the check mark stands beside the answer, not on it


def build(fmt, a, voice, mp4, tts, seed, rng):
    """Returns (seconds, title, description, caption, tags, questions, answers, arms)."""
    import learn, make_video as M, questions as Q, worksheet as WS
    forced = dict(x.split("=", 1) for x in a.arm); arms = {}
    if fmt == "worksheet":
        made = learn.sp("made"); recent = [m.get("arms", {}) for m in json.loads(made.read_text())[-15:]] if made.exists() else []  # not a pack the channel just used
        pack = WS.find_pack(a.pack) if a.pack else WS.choose_pack(rng, recent); n = 7
        title = WS.for_rows(rng.choice(pack["titles"]), n); qs = WS.pick_questions(pack, rng, n, opener=True); arms = {"category": pack["name"], "rows": "7", "row1": "fast"}
        with WS.phone_sheet(): dur = WS.build(title, qs, voice, mp4, tts, seed, row1="fast")
        title, desc, cap, tags = WS.meta(pack, title, qs)
        return dur, title, desc, cap, tags, [q["q"] for q in qs], [q["a"] for q in qs], arms
    if fmt == "listfill":
        qs, thing, k = QF.listfill_questions(QF.ROUNDS[fmt], rng); hook = rng.choice(QF.HOOKS[fmt]).format(n=len(qs), k=k)
        scene = type("LF", (ListFill,), {"answers": [q["answer"] for q in qs]})
        dur = R.build(qs, thing.title(), hook, voice, mp4, tts, seed, scene_cls=scene, cd=QF.COUNTDOWN[fmt], closing=QF.ASK[fmt], ask=QF.ASK[fmt], fmt=fmt)
        title, desc, cap, tags = M.format_meta(fmt, hook, thing.title(), qs, rng)
    else:
        names = {v: k for k, v in Q.CATEGORIES.items()}; name = Q.CATEGORIES[a.category] if a.category else rng.choice(list(names)); n = int(forced.get("count", 4))
        qs = QF.medium_first(Q.pick(names[name], n, rng, M.PLANS[n])); rank = ["easy", "medium", "hard"].index
        hook = rng.choice(M.HOOKS).format(n=n, k=max(range(1, n + 1), key=lambda i: (rank(qs[i - 1]["difficulty"]), i))); arms = {"category": name}
        dur = R.build(qs, name, hook, voice, mp4, tts, seed, scene_cls=Trivia, fmt="trivia")
        tag = M.TAGS[name]; ask = "Comment your score!"
        title = f"{M.prefixed(name + ' Quiz', hook)} {rng.choice(M.EMOJI)}"[:100]; cap = f"{M.ended(hook)} {ask} 👇 #quiz #{tag} #fyp"; tags = M.quiz_tags(name)
        desc = (f"{name} trivia quiz: {n} questions from easy to hard. {ask}\n\n#quiz #{tag} #shorts\n\n"
                "Questions from the Open Trivia Database (opentdb.com) / OpenTriviaQA, licensed CC BY-SA 4.0.")
    return dur, title, desc, cap, tags, [q["q"] for q in qs], [q["answer"] for q in qs], arms
