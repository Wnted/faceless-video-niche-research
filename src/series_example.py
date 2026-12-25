"""The smallest complete shot, to copy: a place, light, Craig with a pen in his hand, a spoken line. How it works: docs/craig-guide.md
  python src/series_film.py example --out OUT --shots x51 --samples 8 --blur .35"""
from series_ep1 import *
from series_voice import Voice

VO = Voice(); NS = [51]                                              # the pictures of this file, in the order of the film
LENGTH = {f"x{n}": VO.length(n) for n in NS}
WORDS = VO.captions(NS, hot=("people",))


def desk():   # a place: things, then light. Everything a real place needs more than this belongs in a file of the team
    box((3, .6, .06), mat("#f1edf0", .25, coat=.6), (0, .10, -.03)); box((3, .55, .9), mat("#E0218A", .45, coat=.3), (0, .12, -.51)); box((6, .1, 4), mat("#e9e4ea", .6), (0, 1.5, .6)); box((6, 3, .05), mat("#b9b2bd", .5), (0, 0, -.93)); lathe([(.001, 0), (.07, 0), (.10, .16), (.001, .16)], mat("#cfc8d4", .4), (.42, .22, 0)); weed((.42, .22, .14), 8, .30, seed=3)
    ambient("#e9eef8", .55); area((-.8, -1.2, 1.1), (0, 0, .35), 26, .5, "#fff3e4"); area((.7, .6, .9), (0, 0, .4), 14, .35, "#ffd9f0"); area((.8, -1.0, .3), (0, 0, .3), 4, .8, "#dfe8ff")   # key from the left in front, rim from behind, a little from the right
def pen(): e = empty(); tubes([(np.array([(0, 0, -.045), (0, 0, .045)]), .0042, "#1d3fae"), (np.array([(0, 0, -.045), (0, 0, -.058)]), (.0036, .0012), "#14131f")], mat(None, .3, coat=.5), 12, e); return e


def x51(T):   # Craig says: people. Chest out, proud as hell
    desk(); c = CraigRig((0, 0, 0), seed=1, hands=dict(L="relax")); c.hold("R", pen()); up = dict(L=((-.165, -.02, .125), (-.35, -.05, .7)), R=((.160, -.02, .115), (.35, -.05, .7))); W = VO.said(51, "people"); go = W[0]["a"] - VO.start(51)
    c.act([(0, dict(face="proud", claws=up, turn=-6, head=(4, 0, -6), hands=dict(L=((-.080, -.100, .170), (1, 0, 0), "relax", (.2, -.5, -.8)), R=grip((.092, -.135, .180), (.3, .3, 1), (-.7, .8, .1), "R")))),
           (go - .20, dict(squash=-.06, stalks=((-.20, -.25, .85), (.20, -.25, .85)))),                                                           # he breathes in before he says it
           (go, dict(face="joy", squash=.06, reach=1.25, head=(-6, 0, 3), stalks=((-.10, .02, 1), (.10, .02, 1)), feel="up", hands=dict(R=grip((.105, -.130, .245), (.3, .1, 1), (-.4, 1, .1), "R")))), (W[-1]["b"] - VO.start(51) + .05, dict(face="proud", curve=1.0, blush=.6))], T)
    c.say(W, VO.start(51)); return dict(act=[c], cam=lambda t: ((0, lerp(-1.50, -1.38, sm(t / T)), .36), (0, 0, .335), 62, 0), focus=(0, -.08, .40), fstop=5.6)
SHOTS = dict(x51=x51)
