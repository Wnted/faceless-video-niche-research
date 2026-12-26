"""First picture of the castle film, look B: a whole wall of bales hides a castle, the farmer shoves the last one into the last hole and is caught.
    taskset -c 2,3 python3 src/castle_b_still.py --out DIR [--scale .25] [--samples 16] [--draft]"""
import argparse, math, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, castle_b_kit as B

CAM, AIM, LENS = (-.14, -5.72, .95), (.19, -1.5, 1.00), 34
GAP, H, L = (-.90, .14), .485, 1.09   # the hole in the wall; height and length of a bale


def build(draft=False):
    if draft: B.QUAL.update(straw=.35, grass=.35, fine=.6)
    B.reset(); t = time.time(); say = lambda k: print(f"  {k} {time.time() - t:.0f}s", flush=True)
    B.sky(turn=-.35, sun=(-.88, -.34, .62), warm="#ffe0b0", power=6.4, fill=1.0); B.ground()
    B.castle(power=7, x=(-1.22, 1.12), r=.52, h=(2.50, 2.42), wings=(1.6, 1.2), window=(-.46, 1.24, .86, .84), eave=2.26, peak=2.94, pole=1.22, flag_size=(.46, .27), flag_c="#9c2a22", stack=(.30, 1.0, 2.1)); B.bay(-.64, 1.20, 1.10, .74, y=-.55, power=3.2); say("castle")
    B.bale_wall(-3.4, 3.2, rows=4, y=-.70, gap=(*GAP, 2, 2), L=L, W=.55, H=H, old=(.55, 1.0), ends=.12)
    a = math.radians(46); s = math.radians(17); go = np.array([-math.cos(a) * math.cos(s), math.sin(a) * math.cos(s), math.sin(s)]); q = np.array([math.sin(a), math.cos(a), 0]); up = np.cross(q, go); up *= np.sign(up[2]); l = .92   # go: the way he pushes, q: across it, up: square to both
    m = np.array([-.33, -.99, H * 2.5 - .03]) - go * l / 2; B.bale(m, (B.PI / 2, s, -a), 1, size=(l, 1.0, 1.08)); c = m - go * (l / 2)   # c: middle of the end he pushes on
    f = B.Farmer(); say("farmer"); flat = B.unit(go * [1, 1, 0]); at = c - flat * .75; foot = lambda k, s_: (at + flat * k + q * s_)[:2]; yaw = math.degrees(math.atan2(flat[0], -flat[1])) % 360
    f.pose(at=at[:2], yaw=yaw, lean=22, low=.04, look_at=CAM, head=(-14, 0, 5), hand_l=(c + q * -.09 + up * -.05 + go * .02, go, up * .45 - q * .9), hand_r=(c + q * .02 + go * .24 + up * .225, -up * .9 + go * .4, go - q * .35),
           foot_l=(*foot(-.34, -.14), yaw + 6, 0, 32), foot_r=(*foot(.46, .08), yaw - 8))
    f.face(look=(.10, .05), wide=.94, pupil=.62, lid=.16, brow=(.7, .5), mouth="flat", drops=1)
    B.cannon((-.98, .02, 3.37), (-.16, 0, 1.75), .90); B.straw_heap((-1.00, .0, 3.45), (.25, .18, .13), 420, hang=.22); B.straw_heap((.93, -.22, 3.02), (.20, .12, .10), 260, hang=.24, seed=8); B.straw_heap((1.02, .12, 3.70), (.09, .07, .07), 90, hang=.16, seed=5)
    B.K.area((2.3, -1.0, 2.3), at_head := f.head.matrix_world.translation + B.Vector((0, 0, .2)), 45, .5, "#ffe6c0"); B.bale((-.30, -4.30, .06), (B.PI / 2 + .05, -.05, .32), 2, size=(1.1, 1.1, 1.1))
    B.loose_straw([(-.4, -1.5, .7, .2, 500), (.4, -2.1, .8, .4, 420)], z=.03)
    B.grass(CAM[:2], aim=math.atan2(AIM[1] - CAM[1], AIM[0] - CAM[0]), angle=24, holes=((-6, 6, -.95, 4),), flowers=0); B.countryside(); say("green")
    B.camera(CAM, AIM, LENS, focus=at_head, fstop=1.0); return f


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--out", required=True); a.add_argument("--scale", type=float, default=1); a.add_argument("--samples", type=int, default=48); a.add_argument("--draft", action="store_true"); a.add_argument("--name", default="clean"); a.add_argument("--noise", type=float, default=.03); a.add_argument("--crop", type=lambda s: [float(k) for k in s.split(",")]); a = a.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True); build(a.draft); B.render(out / f"{a.name}.png", samples=a.samples, scale=a.scale, noise_limit=a.noise, crop=a.crop); a.crop or B.caption(out / f"{a.name}.png", "WHY WOULD", out / f"{a.name}_caption.png")
