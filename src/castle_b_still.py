"""First picture of the castle film, look B: the farmer shoves the last bale into the gap and is caught.
    taskset -c 2,3 python3 src/castle_b_still.py --out DIR [--scale .25] [--samples 16] [--draft]"""
import argparse, math, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, castle_b_kit as B

CAM, AIM, LENS = (-1.90, -6.15, 1.05), (-.12, -1.55, .69), 34


def build(draft=False):
    if draft: B.QUAL.update(straw=.35, grass=.35, fine=.6)
    B.reset(); t = time.time(); say = lambda k: print(f"  {k} {time.time() - t:.0f}s", flush=True)
    B.sky(turn=-.35); B.ground(); B.castle(power=7, x=(-1.55, 1.42), wings=(1.6, 0)); say("castle")
    B.bale_wall(-4.2, (1.7, 1.7, 1.1, 1.1), rows=4, y=-.78, gap=(-1.02, .16, 2), extra=((.72, -.76, 1.885, -.16),))
    a = math.radians(27); n = np.array([math.sin(a), -math.cos(a), 0]); q = np.array([math.cos(a), math.sin(a), 0]); m = np.array([-.43, -1.33, 1.08]); B.bale(m, (.05, .07, a), 1); c = m + n * .262   # n: out of the bale towards him, q: along it
    f = B.Farmer(); say("farmer"); go = -n; at = c + n * .82 + q * .17; foot = lambda k, s_: (at + go * k + q * s_)[:2]
    yaw = math.degrees(math.atan2(go[0], -go[1])) % 360 + 12
    f.pose(at=at[:2], yaw=yaw, lean=32, low=.05, look_at=CAM, head=(-24, -2, 9), hand_l=(c + q * -.17 + [0, 0, -.06], -n, -q * .35 + [0, 0, .9]), hand_r=(c + q * .15 + [0, 0, .02], -n, q * .1 + [0, 0, 1]),
           foot_l=(*foot(-.44, .12), yaw - 6, 0, 30), foot_r=(*foot(.20, -.15), yaw + 8))
    f.face(look=(.80, .08), wide=1.08, brow=(.9, 1), mouth="grimace", drops=2)
    B.cannon((1.47, -.90, 1.155), (-.06, 0, -.06), 1.05, tuft=True)
    B.loose_straw([(-.4, -1.5, .7, .2, 500), (.1, -2.3, .8, .5, 420), (1.2, -1.4, .8, .15, 300)], z=.03); B.loose_straw([(-.5, -2.2, .55, .40, 420), (.4, -2.7, .8, .30, 200)], seed=6, z=.055, thick=.85, name="top"); B.loose_straw([(-.7, -3.7, .45, .50, 260)], seed=7, z=.06, thick=.55, name="near")
    B.flying_straw(c + [0, -.05, .12], (.30, .22, .26), 46); B.pitchfork((-.36, -4.60, .12), (0, -.008, 2.33))
    B.grass(CAM[:2], aim=math.atan2(AIM[1] - CAM[1], AIM[0] - CAM[0]), holes=((-6, 1.6, -.75, 4),)); B.countryside(); say("green")
    B.camera(CAM, AIM, LENS); return f


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--out", required=True); a.add_argument("--scale", type=float, default=1); a.add_argument("--samples", type=int, default=48); a.add_argument("--draft", action="store_true"); a.add_argument("--name", default="clean"); a = a.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True); build(a.draft); B.render(out / f"{a.name}.png", samples=a.samples, scale=a.scale); B.caption(out / f"{a.name}.png", "WHY WOULD", out / f"{a.name}_caption.png")
