"""Tiny animation layer for the quiz renderer: easing, sprites and a cheap compositor (Pillow + numpy only).

A Sprite is an RGBA image placed by its CENTRE (cx, cy) with scale, alpha and a shake offset. compose() pastes
sprites onto a copy of the background, touching only each sprite's bounding box, so a 1080x1920 frame with
~10 sprites costs a few ms. Scaled / faded variants are cached on quantised values.
"""
import math
from PIL import Image

_scale_cache, _alpha_cache = {}, {}


def clamp01(x): return 0.0 if x < 0 else 1.0 if x > 1 else x


def prog(t, start, dur):
    """0..1 progress of an animation that starts at `start` and lasts `dur` (clamped)."""
    return clamp01((t - start) / dur) if dur > 0 else float(t >= start)


def ease_out_cubic(x):
    x = clamp01(x); return 1 - (1 - x) ** 3


def ease_in_cubic(x):
    x = clamp01(x); return x ** 3


def ease_out_back(x, s=1.4):
    x = clamp01(x) - 1; return 1 + (s + 1) * x ** 3 + s * x ** 2


def lerp(a, b, k): return a + (b - a) * k


def shake(t, amp, hz=12.0, seed=0.0):
    """Horizontal shake offset (px) at time t."""
    return amp * math.sin(2 * math.pi * hz * t + seed)


class Sprite:
    __slots__ = ("img", "cx", "cy", "scale", "alpha", "dx", "dy", "key")

    def __init__(self, img, cx, cy, scale=1.0, alpha=1.0, dx=0.0, dy=0.0, key=None):
        self.img, self.cx, self.cy, self.scale, self.alpha, self.dx, self.dy = img, cx, cy, scale, alpha, dx, dy
        self.key = key if key is not None else id(img)

    def moved(self, dx=0.0, dy=0.0):
        return Sprite(self.img, self.cx, self.cy, self.scale, self.alpha, self.dx + dx, self.dy + dy, self.key)


def scaled(img, scale, key=None):
    """img resized by `scale` (quantised to 0.5%), cached. scale 1 returns img itself."""
    q = round(scale * 200) / 200
    if abs(q - 1) < 1e-6: return img
    k = (key if key is not None else id(img), q)
    if k not in _scale_cache:
        if len(_scale_cache) > 600: _scale_cache.clear()
        w, h = max(1, int(img.width * q)), max(1, int(img.height * q))
        _scale_cache[k] = (img, img.resize((w, h), Image.BILINEAR))  # keep the source alive so its id stays unique
    return _scale_cache[k][1]


def faded(img, alpha, key=None):
    """img with its alpha channel multiplied by `alpha` (quantised to 1/20), cached."""
    q = round(alpha * 20) / 20
    if q >= 1: return img
    k = (key if key is not None else id(img), img.size, q)
    if k not in _alpha_cache:
        if len(_alpha_cache) > 600: _alpha_cache.clear()
        a = img.getchannel("A").point(lambda v: int(v * q))
        im = img.copy(); im.putalpha(a); _alpha_cache[k] = (img, im)
    return _alpha_cache[k][1]


def compose(bg, sprites):
    """Paste sprites (in order) onto a copy of the RGB background. Returns a new RGB image."""
    out = bg.copy()
    for s in sprites:
        if s is None or s.alpha <= 0.02 or s.scale <= 0.01: continue
        im = scaled(s.img, s.scale, s.key)
        if s.alpha < 0.999: im = faded(im, s.alpha, (s.key, round(s.scale * 200)))
        x = int(round(s.cx + s.dx - im.width / 2)); y = int(round(s.cy + s.dy - im.height / 2))
        if x >= out.width or y >= out.height or x + im.width <= 0 or y + im.height <= 0: continue
        out.paste(im, (x, y), im)
    return out


def flash(img, amount, color=(255, 255, 255)):
    """Blend a solid colour over the whole frame (white flash, red pulse)."""
    if amount <= 0.01: return img
    return Image.blend(img, Image.new("RGB", img.size, color), min(1.0, amount))
