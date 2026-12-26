"""First picture of the castle story, look A: the farmer shoves the last bale in front of the lit window. python src/castle_a_still.py OUT.png [--size 1080x1920] [--samples 64] [--caption OUT.jpg] [--fast] [--close]"""
import argparse, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from castle_a_kit import *


def build(light=False):
    scene(); sun_sky(5.2, 1.2, turn=15); n = 1800 if light else 7000
    yard(blades=700 if light else 2600)
    castle((.36, 1.95, 0), .40, win=((.70, 3.72, 1.40, 1.12),), wall=4.75, top=7.2, gun=(.62, -.45, 1.75))
    gl, gr, y = -.03, 1.10, 1.05; bale_wall(-1.6, gl, y, [1.0, 1.0, 1.0, 1.0], "right", seed=1, straws=n); bale_wall(gr, 2.9, y, 4, "left", seed=2, straws=n); bale((.48, y + .03, 0), 0, seed=7, straws=n)
    a = math.radians(20); d = np.array([math.cos(a), math.sin(a), 0]); q = np.array([-d[1], d[0], 0]); c = np.array([.52, .68, .555]); b = bale(c, e=(0, math.radians(9), a), seed=3, straws=n); e = c - d * .505 + [0, 0, .27]
    f = Farmer(); f.pose(at=(-.50, .16, 0), yaw=112, lean=28, head=(-98, 0, -5), hand_l=e + q * .10 + [0, 0, .06], hand_r=e - q * .20 + [0, 0, -.03], hand_l_e=(0, 0, 110), hand_r_e=(0, 0, 100), foot_l=(-.34, .32, 0), foot_r=(-.80, .02, 0), face="caught")
    pitchfork((.98, .42, .0), (math.radians(-13), math.radians(5), .2))
    trail = lambda x, y: np.clip(np.exp(-((x - .28 * np.sin(y * 1.3 + .6) - .15) / .40) ** 2) * .5 * sstep(-3.2, -.6, y) + np.exp(-((y - .72) / .30) ** 2) + .015, 0, 1); loose_straw(2500 if light else 15000, (-1.7, 1.7, -3.3, .85), .022, 3, .07, (.05, .20), .0025, trail, eye=-3.75)
    shade_tree((.05, -3.35), s=1.35, leaves=3000); hen((.52, .10, 0), -62, 1.05, -8)
    area((.62, 1.45, 1.75), (.62, .7, 1.1), 3.0, .5, "#ff9a3c")
    return f, b


def cam(): return camera((-.06, -3.75, .42), (-.06, 0, .60), 36)


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("out"); a.add_argument("--size", default="270x480"); a.add_argument("--samples", type=int, default=24); a.add_argument("--caption"); a.add_argument("--light", action="store_true"); a.add_argument("--close", action="store_true"); a.add_argument("--fast", action="store_true"); a = a.parse_args(); t = time.time(); build(a.light); c = cam(); print(f"BUILD {time.time() - t:.1f}s", flush=True)
    w, h = map(int, a.size.split("x"))
    if a.close: r = bpy.context.scene.render; r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = .1, .9, .42, .78
    render(a.out, w, h, a.samples, exposure=.45, fast=a.fast)
    if a.caption: print("caption box", caption(a.out, a.caption, "WHY WOULD"))
