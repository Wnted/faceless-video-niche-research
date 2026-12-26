"""Castle, short version: picture 7 (docs/castle-short.md). Rough still at the moment that tells it:
    python3 src/castle_short_yard.py --pic 7 --out DIR [--at 8.5,9.4] [--scale .5625] [--samples 10]
Every function builds its picture once and returns frame(t); t = seconds of the short version.
"""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from castle_base import *
import castle_people as P
import castle_props as Q


# ================================================================ 7
def picture_7():
    """From above into a red letter box, OBJECTIONS on its front: empty, but for one moth. He bends over it from behind, worried, then delighted."""
    cam, aim = (-2.25, -4.47, 3.45), (-.21, -2.04, 1.28); a = math.atan2(aim[1] - cam[1], aim[0] - cam[0]); yard("buried"); grass(cam[:2], aim=a, angle=44, holes=((-2.1, 2.1, -.6, 2.4),), flowers=30, near=.8); loose_straw([(-.4, -1.5, 1.0, .25, 420), (.3, -2.6, .9, .5, 260)], z=.03)
    Q.YearTower((.45, -2.0), short=True).set(0, 0, cross=1); box_ = Q.LetterBox((-1.02, -2.30, 0), -45, words="OBJECTIONS"); f = Q.grips(Farmer(), r="hold", l="hang"); moth = P.Moth(1.9); camera(cam, aim, 33, focus=(-.95, -2.3, 1.5), fstop=4.5); B0 = V(-1.02, -2.30, 0); R = turn(-45); W = lambda x, y, z: B0 + R @ V(x, y, z)

    def frame(t):
        wave_flags(t); k = keys(t, (8.38, 0), (8.59, 1, "over")); joy = ease(t, 9.24, 9.40); inn = keys(t, (8.38, .5), (8.66, 1, "out"), (9.20, 1), (9.38, .55)); box_.lid(1.04 * k)
        f.pose(at=tuple(W(.77, .36, 0)[:2]), yaw=-42, lean=5 + 5 * inn, side=-6 - 9 * inn, head=(lerp(-34 * inn, 8, joy), lerp(4 + 16 * inn, -14, joy), lerp(-10, 8, joy)), hand_r=(tuple(W(.30, -.03, 1.505)), (0, 0, -1), tuple(R @ V(-1, .15, 0))), elbow_r=tuple(R @ V(.1, -.7, -1)))
        f.face(look=blend((-.2, -.8), (-.55, -.45), joy), wide=.95, pupil=.80, lid=0, low=.42 * joy, brow=blend((.9, 1.0), (1.1, .45), joy), mouth="beam" if t >= 9.34 else "wobble")
        m = keys(t, (8.69, 0), (9.21, 1, "out")); u = m + .10 * max(0, t - 9.21); p = W(.02, .0, 1.32) + V(.16, .10, .82) * u + V(.05 * math.sin(t * 13), 0, .035 * math.sin(t * 17)) * min(1, m * 3); moth.pose(tuple(p), (.9, .1, .5 + .3 * math.sin(t * 7)), 20 + 40 * math.sin(t * 2 * PI * 11)); moth.root.scale = (1.9 if t >= 8.60 else 1e-4,) * 3
    return frame


PICS = {"7": (picture_7, 9.40, 8.38, 9.88)}
if __name__ == "__main__": short_main(PICS, __doc__)
