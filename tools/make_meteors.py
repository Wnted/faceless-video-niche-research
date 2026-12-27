"""Draws assets/space/meteors.mp4, the shot "blender:meteors": a meteor shower over a tree line, 1920x1080, 60 s, the end runs into the start.

No good meteor shower exists on the stock sites (searched 27 Dec 2026: planets, glitter, gold stars) and NASA's photos show one faint
scratch each. Everything here is drawn by this file, no photo inside. Shooting stars fall all the time in the middle strip, because a
Short shows only that part and may start anywhere.   python tools/make_meteors.py OUT.mp4 [--still T out.jpg]
"""
import math, subprocess, sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H, FPS, SECONDS = 1920, 1080, 30, 60
R = np.random.default_rng(27)


def noise(w, h, cell, octaves=5):
    out, amp = np.zeros((h, w), np.float32), 1.0
    for o in range(octaves):
        c = max(2, cell / 2 ** o); g = R.random((int(h / c) + 3, int(w / c) + 3)).astype(np.float32)
        out += amp * np.asarray(Image.fromarray(g).resize((w, h), Image.BICUBIC)); amp *= .55
    return (out - out.min()) / (out.max() - out.min())


def sky():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    v = (y / H)[..., None]
    img = (1 - v) * np.array([14, 20, 58]) + v * np.array([44, 66, 128])
    img += np.exp(-((y - H * .93) / 190) ** 2)[..., None] * np.array([92, 78, 60])   # last light on the horizon
    a = math.radians(-62); d = (x - W * .52) * math.sin(a) - (y - H * .42) * math.cos(a)  # the Milky Way leans through the middle strip
    n, fine, dust = noise(W, H, 420), noise(W, H, 120), noise(W, H, 210, 6)
    band = np.exp(-(d / 210) ** 2) * (.35 + .9 * n) * (.6 + .6 * fine); lane = np.exp(-((d + 25 + 70 * (fine - .5)) / 48) ** 2) * np.clip(dust * 1.5 - .25, 0, 1)
    img += band[..., None] * np.array([118, 104, 150]) + (np.exp(-(d / 85) ** 2) * n)[..., None] * np.array([92, 66, 58])
    img *= (1 - .45 * lane)[..., None]
    stars = np.zeros((H, W, 3), np.float32)
    dens = np.clip(.25 + 1.5 * band, 0, 1)
    for count, lo, hi, size in ((15000, 22, 85, 0), (2600, 85, 185, 1), (330, 180, 255, 2)):
        px, py, k = R.integers(3, W - 3, count), R.integers(3, H - 3, count), R.random(count)
        for i in np.nonzero((k < dens[py, px]) | (size == 2))[0]:
            b = R.uniform(lo, hi); c = np.array([1, 1, 1]) - R.random() * (np.array([0, .12, .3]) if R.random() < .5 else np.array([.28, .12, 0]))
            stars[py[i], px[i]] += b * c
            if size: stars[py[i] - 1:py[i] + 2, px[i] - 1:px[i] + 2] += b * .35 * c
    big = Image.fromarray(np.clip(stars, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))
    stars += 1.6 * np.asarray(big, np.float32)
    return img + stars, np.clip(stars.max(2) / 160, 0, 1)   # only real stars twinkle, not the haze


def land():
    """(mask 0..1, colour) of two hills with firs in front of the sky."""
    m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m); far = Image.new("L", (W, H), 0); f = ImageDraw.Draw(far)
    x = np.arange(W); hill = H - 95 - 34 * np.sin(x / 260 + 1) - 20 * np.sin(x / 97); back = H - 165 - 46 * np.sin(x / 390 + 2.2) - 13 * np.sin(x / 120)
    f.polygon([(0, H), *zip(x.tolist(), back.tolist()), (W, H)], fill=255); d.polygon([(0, H), *zip(x.tolist(), hill.tolist()), (W, H)], fill=255)

    def fir(cx, base, h):
        w = h * .2; d.rectangle((cx - h * .012, base - h * .2, cx + h * .012, base + 12), fill=255)
        n = max(7, int(h / 13))
        for k in range(n):
            t = k / n; yy = base - h * (.08 + .92 * t); ww = w * (1 - t) ** .9 * R.uniform(.72, 1.12)
            d.polygon([(cx, yy - h * 1.55 / n), (cx - ww, yy + h * .35 / n), (cx - ww * .3, yy), (cx + ww * .3, yy), (cx + ww * R.uniform(.8, 1.1), yy + h * .35 / n)], fill=255)
    for cx in np.sort(R.uniform(-20, W + 20, 74)):
        middle = abs(cx - W / 2) < 330; i = int(np.clip(cx, 0, W - 1)); fir(cx, hill[i] + 14, R.uniform(60, 135 if middle else 260))
    return [np.asarray(q.filter(ImageFilter.GaussianBlur(.7)), np.float32)[..., None] / 255 for q in (far, m)]


def shower():
    """One meteor every 0.4 s: (start, seconds, x0, y0, angle, length, brightness). All come out of one point, as real showers do."""
    rad = np.array([W * .60, -420.]); out = []; t = 0.0; k = 0
    while t < SECONDS - .2:
        big = k % 4 == 0
        p = np.array([R.uniform(W / 2 - 235, W / 2 + 235) if k % 3 else R.uniform(120, W - 120), R.uniform(150, 520 if big else 640)])
        v = (p - rad) / np.linalg.norm(p - rad); L = R.uniform(400, 620) if big else R.uniform(170, 330)
        out.append((t, R.uniform(.75, 1.05) if big else R.uniform(.45, .7), p - v * L * .55, v, L, 1.0 if big else R.uniform(.5, .8), big))
        t += R.uniform(.3, .5); k += 1
    return out


def streak(buf, t, m):
    t0, dur, p, v, L, b, big = m; u = ((t - t0) % SECONDS) / dur
    if u >= 1.35: return
    head = p + v * L * min(u, 1) * 1.15; tail = p + v * L * 1.15 * max(0, min(u, 1) - .62 - (u > 1) * 0)
    glow = b * min(1, u * 7) * (1 if u < .8 else max(0, 1 - (u - .8) / .55))
    x0, x1 = sorted((head[0], tail[0])); y0, y1 = sorted((head[1], tail[1])); q = 60
    x0, x1, y0, y1 = max(0, int(x0 - q)), min(W, int(x1 + q)), max(0, int(y0 - q)), min(H, int(y1 + q))
    if x1 <= x0 or y1 <= y0: return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); D = max(1., float(np.linalg.norm(head - tail)))
    s = (xx - tail[0]) * v[0] + (yy - tail[1]) * v[1]; o = np.abs((xx - tail[0]) * v[1] - (yy - tail[1]) * v[0])
    f = np.clip(s / D, 0, 1); on = np.where(s > D, np.exp(-((s - D) / 5) ** 2), np.where(s < 0, 0, 1))
    w = (.8 + (3.6 if big else 2.0) * f)
    core = on * f ** 1.6 * np.exp(-(o / w) ** 2); halo = on * f ** 2.2 * np.exp(-(o / (w * 5)) ** 2) * .34
    r = np.hypot(xx - head[0], yy - head[1]); alive = 1 if u < 1 else 0
    ball = alive * (np.exp(-(r / (7 if big else 4)) ** 2) + .35 * np.exp(-(r / (26 if big else 13)) ** 2))
    buf[y0:y1, x0:x1] += glow * 255 * (core[..., None] * np.array([1.15, 1.2, 1.2]) + halo[..., None] * np.array([.35, .95, .8]) + ball[..., None] * np.array([1.1, 1.15, 1.05]))


def frames():
    base, bright = sky(); far, near = land(); ms = shower()
    ph = noise(W, H, 14, 1) * 12.57; tw = bright[..., None] * .3

    def at(t):
        img = base * (1 + tw * np.sin(ph + 2 * math.pi * 24 * t / SECONDS)[..., None]); add = np.zeros_like(img)
        for m in ms: streak(add, t, m)
        img = img + add; img = img * (1 - far) + np.array([26, 36, 66]) * far + .10 * add * far; img = img * (1 - near) + np.array([7, 10, 20]) * near
        return np.clip(img, 0, 255).astype(np.uint8)
    return at


if __name__ == "__main__":
    at = frames()
    if "--still" in sys.argv:
        i = sys.argv.index("--still"); Image.fromarray(at(float(sys.argv[i + 1]))).save(sys.argv[i + 2], quality=93); sys.exit()
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "medium",
                          "-crf", "23", "-aq-mode", "3", "-g", "150", "-keyint_min", "150", "-sc_threshold", "0", "-pix_fmt", "yuv420p", "-movflags", "+faststart", sys.argv[1]], stdin=subprocess.PIPE)
    for n in range(FPS * SECONDS): p.stdin.write(at(n / FPS).tobytes())
    p.stdin.close(); sys.exit(p.wait())
