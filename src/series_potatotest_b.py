"""The potato's faces and versions, half a second each: python src/series_film.py potatotest_b --out OUT --only 12,27 --size .3 --samples 6"""
from series_potato_b import *

LENGTH = dict(pfaces=4.0, plain=1.0); WORDS = [(0, "")]
def studio(): cyc("#27384a", 1.4); ambient("#8fa4c0", .35); area((-.8, -1.2, 1.0), (0, 0, .2), 24, .5, "#ffe2b8"); area((.7, .7, .8), (0, 0, .2), 16, .35, "#9fc0ff"); area((.8, -.9, .2), (0, 0, .15), 3, .8)
def cam(t): return (0, -1.35, .24), (0, 0, .185), 72, 0
def faces(T):
    studio(); p = PotatoRig(sprouts=True); up = dict(L=((-.165, -.07, .20), (.3, -1, .2), "open", (-.4, -.1, 1)), R=((.165, -.07, .20), (-.3, -1, .2), "open", (.4, -.1, 1))); lap = dict(L=((-.050, -.125, .080), (1, .2, 0), "relax", (.5, -.4, -.4)), R=((.050, -.125, .080), (-1, .2, 0), "relax", (-.5, -.4, -.4)))
    p.act([(0, dict(face="calm")), (.5, dict(face="dread", turn=20)), (1.0, dict(face="hold", turn=0, shake=1, puff=.1, hands=lap)), (1.5, dict(face="shout", shake=0, turn=-30, hands=up, puff=0)), (2.0, dict(face="sob", turn=0, wet=1, hands=lap)), (2.5, dict(face="empty", gaze=(-16, 12))), (3.0, dict(face="smile", wet=0, gaze=(0, 0))), (3.5, dict(face="shout", mouth=.5))], T)
    p.tears = [(2.4, "L", 1), (2.6, "R", 1)]; return dict(act=[p, Fountain(p, 1.5, 2.3)], cam=cam)
def plain(T): studio(); p = PotatoRig(); p.act([(0, dict(face="dread")), (.5, dict(face="calm"))], T); return dict(act=[p], cam=cam)
SHOTS = dict(pfaces=faces, plain=plain)
