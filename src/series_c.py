"""Craig part one, team C: pictures 47 and 48 (the office), then the rest of the list in docs/craig-guide.md.
  taskset -c 3 python src/series_film.py c --out OUT --shots x47,x48 --samples 8 --blur .35
  the sounds of x47 and x48 (series_tools.py sound --pictures 47,48 --fx ...): 0.04:squish:-22,0.52:whip:-15,0.62:whip:-17,0.74:low_blup:-12,0.84:pat:-7,1.31:pat:-7,1.70:pat:-7,1.38:tap:-24,1.84:tap:-24,2.12:low_blup:-14,2.24:blup:-19,2.30:tap:-20,2.76:tap:-17,3.33:blup:-17,4.20:squish:-13,4.36:zip_up:-12,4.50:bell:-9,4.773:tap:-19"""
from series_office import *
from series_voice import Voice

VO = Voice(); NS = [47, 48]
LENGTH = {f"x{n}": VO.length(n) for n in NS}
WORDS = VO.captions(NS, hot=("sundays", "dental's"))
HEARD = {47: ((64.69, 65.0), (65.04, 65.2), (65.32, 65.77), (65.80, 66.09), (66.10, 66.21), (66.24, 66.38), (66.39, 66.56), (66.58, 66.92)), 48: ((67.62, 67.72), (67.77, 68.27), (68.33, 68.49), (68.58, 68.86))}   # read off the loudness of the voice: when a word really sounds
for n, L in HEARD.items():
    for w_, (a_, b_) in zip(VO.words(n), L): w_["a"], w_["b"] = a_, b_
ease = lambda t, a, b: float(sm((t - a) / (b - a)))
at_word = lambda n, w: VO.said(n, w)[0]["a"] - VO.start(n)
LOWL, LOWR = ((-.165, -.02, .125), (-.35, -.05, .7)), ((.150, .035, .115), (.45, .35, .6))


def star(parent=None):   # the flash on a tooth
    v = [(0, 0, 0)] + [(math.sin(i * PI / 4) * r, 0, math.cos(i * PI / 4) * r) for i in range(8) for r in ((1.0, .10, .62, .10)[i % 4 if i % 2 else (0 if i % 4 == 0 else 2)],)]; return mesh("star", v, [(0, i + 1, (i + 1) % 8 + 1) for i in range(8)], glowing("#ffffff", 9), None, parent, False)


def x47(T):   # he listens, scoots over, pats three times, wise words into the night; the potato looks at us
    A = office(); c = sit(CraigRig((-.165, .0, SEAT), seed=1, hands=dict(L="relax", R="relax"))); p = PotatoRig((.115, 0, 0), seed=3, size=1.06); W = VO.said(47, "everybody"); s0 = VO.start(47); w = lambda k: at_word(47, k)
    e_, f_, l_, su = w("everybody"), w("feels"), w("like"), w("sundays"); up_ = ((.135, -.070, .345), (.45, -.30, .85)); dn = ((.146, -.078, .326), (.92, -.20, .16)); lap = ((-.045, -.105, .150), (.6, .5, -.4), "relax", (.7, -.4, -.4))
    c.act([(0, dict(face="fear", pupil=(.85, .85), mouth=.12, curve=-.2, wide=.8, claws=dict(L=((-.170, -.02, .165), (-.35, -.05, .9)), R=LOWR), hands=dict(L=lap, R=((.050, -.105, .150), (-.6, .5, -.4), "relax", (-.7, -.4, -.4))), gaze=(22, -12), turn=14, lean=(0, -7, 0), head=(0, -4, 6), stalks=((-.05, -.15, 1), (.30, -.15, 1)), reach=1.32, squash=.07, feel="stiff")),
           (.16, dict(reach=1.0, squash=-.03, face="calm", mouth=0, curve=-.10, gaze=(26, -14), stalks=((.12, -.40, 1), (.34, -.55, .95)), head=(6, 7, 14), feel="rest")),
           (.46, dict(squash=-.05, lean=(0, -9, 0))), (.58, dict(loc=(.055, -.024, .098), squash=.10, turn=4, lean=(4, 2, 0), claws=dict(R=up_), face="proud", curve=.55, wide=1.05)), (.72, dict(loc=(.062, -.030, .079), squash=-.03)), (.82, dict(squash=.03)),
           (e_ + .04, dict(claws=dict(R=dn, L=((-.150, -.075, .262), (-.20, -.45, 1))), lean=(3, 3, 0), head=(2, 2, 16), feel="up")), (e_ + .22, dict(claws=dict(R=up_))), (f_ + .02, dict(claws=dict(R=dn))), (f_ + .18, dict(claws=dict(R=up_))), (l_ + .10, dict(claws=dict(R=dn))),
           (w("on") - .08, dict(gaze=(-16, 16), stalks=((-.22, .0, 1), (.10, .0, 1)))), (w("on") + .06, dict(claws=dict(R=((.120, -.090, .350), (-.15, -.35, .9))))), (su + .03, dict(loc=(.040, -.004, 0), squash=-.07, claws=dict(R=((.120, -.085, .200), (.10, -.45, 1))))), (su + .12, dict(squash=.03, turn=-16, head=(-10, -6, -10), lean=(-4, -4, 0), claws=dict(L=((-.185, -.03, .265), (-.95, -.15, .75))), feel="up")),
           (su + .20, dict(squash=.04, claws=dict(R=LOWR), curve=.95, wide=1.22)), (su + .46, dict(squash=0, gaze=(-12, 14), head=(-8, 4, -8)))], T); c.say(W, s0, 1.15); c.blink_at = (.17, su + .72)
    hit = lambda t, k=1.0: [(t, dict(squash=-.12 * k, lean=(4, 6 * k, 0))), (t + .09, dict(squash=.03, lean=(0, 2, 0)))]; low = dict(L=((-.050, -.128, .050), (.5, .8, -.1), "relax", (.8, -.1, -.45)), R=((.050, -.128, .050), (-.5, .8, -.1), "relax", (-.8, -.1, -.45))); worry = dict(L=((-.030, -.140, .085), (.6, .7, .1), "hold", (.55, -.1, .5)), R=((.030, -.140, .080), (-.6, .7, .1), "hold", (-.55, -.1, .5)))
    K = [(0, dict(face="plead", mouth=.42, wide=.85, gaze=(-24, 16), turn=-24, lean=(2, -3, 0), squash=.10, tear=(.10, 0), hands=worry)), (.10, dict(mouth=.10, squash=-.09, lean=(9, 2, 0))), (.32, dict(mouth=.34, squash=.08, lean=(-2, -4, 0))), (.52, dict(mouth=.0, face="worn", brow=(.006, 24, .006, 24), gaze=(-26, 10), tear=(.55, 0))),
         (.62, dict(lean=(0, 7, 0), squash=.05)), (.80, dict(lean=(0, 2, 0), squash=0)), *hit(e_ + .12, 1.3), *hit(f_ + .10, 1.3), *hit(l_ + .18, 1.2), (f_ + .30, dict(hands=low, brow=(.002, 12, .002, 12), smile=-.35, tear=(.99, 0))),
         (su - .16, dict(gaze=(4, 2), lids=((40, -44), (40, -44)))), (su + .02, dict(turn=0, lean=(3, 1, 0), head=(4, 0, 0))), (su + .30, dict(face="done", gaze=(5, 0))), (su + .52, dict(squash=-.035, lean=(5, -2, 0), brow=(-.005, -3, .010, 6))), (su + .80, dict(face="done", brow=(.004, 0, .004, 0)))]
    p.act(sorted(K, key=lambda k: k[0]), T); p.blink_at = (.74, su + .24, su + .71)
    k = lambda t: .30 * ease(t, 0, 1.9) + .70 * ease(t, su + .02, su + .42); cam = lambda t: ((lerp(-.13, .085, k(t)), lerp(-1.68, -1.20, k(t)), lerp(.20, .185, k(t))), (lerp(-.055, .062, k(t)), 0, lerp(.215, .185, k(t)) + .022 * ease(t, .5, .8) * (1 - ease(t, su - .3, su + .1))), 56, lerp(-3.0, 3.2, k(t)))
    return dict(act=[c, p, *A], cam=cam, focus=lambda t: (lerp(-.03, .10, ease(t, su, su + .35)), -.09, .2), fstop=4.5)


def x48(T):   # a thought, the word, then all thirty-two of them
    A = office(); c = sit(CraigRig((-.120, .02, SEAT), seed=1, hands=dict(L="relax", R="thumb"))); p = PotatoRig((.105, -.01, 0), seed=3, size=1.06); W = VO.words(48); s0 = VO.start(48); w = lambda k: at_word(48, k); G = 1.44
    c.act([(0, dict(face="proud", gaze=(-10, 14), turn=-10, head=(-6, 2, -4), claws=dict(L=LOWL, R=LOWR), feel="up", hands=dict(L=((-.045, -.105, .150), (.6, .5, -.4), "relax", (.7, -.4, -.4)), R=((.060, -.100, .170), (-1, .1, 0), "relax", (0, -.6, .7))))), (.30, dict(gaze=(24, -8), stalks=((.25, -.3, 1), (.6, -.35, .9)))), (.42, dict(turn=26, head=(4, 8, 8))), (G + .02, dict(face="joy", squash=.09, stalks="up", reach=1.25, turn=16, head=(-6, 0, 0), claws=dict(L=((-.180, -.05, .275), (-.40, -.25, 1)))))], T)
    lap = dict(L=((-.050, -.128, .050), (.5, .8, -.1), "relax", (.8, -.1, -.45)), R=((.050, -.128, .050), (-.5, .8, -.1), "relax", (-.8, -.1, -.45))); shrug = dict(L=((-.128, -.128, .150), (.1, -.45, 1), "offer", (-.45, -.55, .70)), R=((.128, -.128, .150), (-.1, -.45, 1), "offer", (.45, -.55, .70))); tada = dict(L=((-.126, -.118, .066), (.2, .9, .2), "point", (.55, -.02, .85)), R=((.126, -.118, .066), (-.2, .9, .2), "point", (-.55, -.02, .85)))   # both fingers at his own teeth
    p.act([(0, dict(face="think", gaze=(-22, 14), turn=-8, lean=(0, -4, 0), head=(0, 0, 0), hands=lap)), (w("dental's") + .02, dict(gaze=(-4, 3))), (w("dental's") + .10, dict(brow=(.013, 6, .013, 6), lids=((62, -56), (62, -56)), skew=0, turn=2, lean=(4, 3, 0), squash=.05)), (w("dental's") + .34, dict(squash=-.01, hands=shrug)), (w("good") - .02, dict(lean=(8, -4, 0), squash=-.04, brow=(.004, 0, .014, 8))), (w("good") + .18, dict(lean=(1, 5, 0), squash=.02)), (w("though") + .06, dict(lids=((44, -44), (44, -44)), brow=(.004, 4, .004, 4), lean=(2, 0, 0), hands=lap, smile=-.1)),
           (G - .16, dict(squash=-.13, lean=(7, 0, 0), lids=((20, -24), (20, -24)), brow=(-.006, -4, -.006, -4))), (G, dict(squash=.13, lean=(-7, 0, 0), face="bright", brow=(.018, 8, .018, 8), grin=1, perk=1.0, hands=tada, gaze=(-3, 1))), (G + .17, dict(squash=.02, lean=(-3, -5, 0))), (G + .36, dict(lean=(-3, 5, 0), brow=(.010, 6, .018, 8)))], T); p.say(W, s0, 1.1); p.blink_at = (.10,)
    st = star(p.up); tw = lambda t: max(0, math.sin(PI * min(max((t - G - .13) / .34, 0), 1))); S_ = Move(st, lambda t: ((.0135, float(p.y(.0135, .118)) - .016, .1185), (0, 2.2 * (t - G), 0), 1e-4 + .046 * tw(t)))
    k = lambda t: .45 * ease(t, 0, G - .1) - .22 * ease(t, G - .20, G - .04) + .77 * ease(t, G - .02, G + .13) + .10 * ease(t, G + .13, T); cam = lambda t: ((lerp(.40, .25, k(t)), lerp(-1.06, -.95, k(t)), lerp(.20, .150, k(t))), (lerp(.085, .122, k(t)), 0, lerp(.178, .160, k(t))), 58, lerp(3.2, -3.0, k(t)) + 1.6 * math.sin(40 * (t - G)) * math.exp(-9 * max(t - G, 0)) * (t > G))
    return dict(act=[c, p, *A, S_], cam=cam, focus=(.10, -.09, .15), fstop=4.0)


SHOTS = dict(x47=x47, x48=x48)
