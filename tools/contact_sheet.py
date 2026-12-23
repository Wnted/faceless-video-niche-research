"""One image per video for cheap review: frames at fixed times in a grid, each labelled with its timestamp.
Usage: python tools/contact_sheet.py video.mp4 out.jpg [--times 0,0.5,1,2,3,5,8,12,16,20,25,30] [--width 270]
Also prints duration, first-audio time and loudness, so a reviewer (human or the viewer agent) gets the numbers for free."""
import argparse, json, re, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def probe(mp4):
    d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp4)],
                             capture_output=True, text=True).stdout.strip() or 0)
    sil = subprocess.run(["ffmpeg", "-i", str(mp4), "-af", "silencedetect=n=-40dB:d=0.05", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    m = re.search(r"silence_start: (-?[\d.]+)\s.*?silence_end: ([\d.]+)", sil, re.S)
    first_audio = float(m.group(2)) if m and float(m.group(1)) <= 0.05 else 0.0
    lufs = re.search(r"I:\s+(-?[\d.]+) LUFS", subprocess.run(
        ["ffmpeg", "-i", str(mp4), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary")[-1])
    return {"duration": round(d, 2), "first_audio_s": round(first_audio, 2), "lufs": float(lufs.group(1)) if lufs else None}


def sheet(mp4, out, times, width=270, cols=6):
    info = probe(mp4); times = [t for t in times if t < info["duration"] - 0.2] or [0]  # audio can outlast the last frame: a 12.0 s quiz has no frame at 12 s
    tmp = Path(tempfile.mkdtemp()); tiles = []
    for i, t in enumerate(times):
        f = tmp / f"{i}.jpg"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", str(mp4), "-frames:v", "1",
                        "-vf", f"scale={width}:-2", str(f)], check=True)
        im = Image.open(f).convert("RGB"); dr = ImageDraw.Draw(im)
        dr.rectangle([0, 0, 64, 24], fill=(0, 0, 0)); dr.text((4, 4), f"{t:g}s", fill=(255, 255, 0), font=ImageFont.load_default(16))
        tiles.append(im)
    w, h = tiles[0].size; rows = -(-len(tiles) // cols)
    canvas = Image.new("RGB", (w * min(cols, len(tiles)), h * rows), (40, 40, 40))
    for i, im in enumerate(tiles):
        canvas.paste(im, ((i % cols) * w, (i // cols) * h))
    canvas.save(out, quality=82)
    return info


def _wrap(dr, text, font, width, lines):
    out, cur = [], ""; text = str(text)
    sep = "" if re.search(r"[\u3040-\u30ff]", text) else " "  # Japanese has no spaces: wrap by character
    for w in (text if not sep else text.split()):
        t = f"{cur}{sep}{w}".strip()
        if dr.textlength(t, font=font) <= width or not cur: cur = t
        else: out.append(cur); cur = w
    out.append(cur)
    if len(out) <= lines: return out
    last = out[lines - 1]
    while last and dr.textlength(last + " ...", font=font) > width: last = last[:-1]
    return out[:lines - 1] + [last + " ..."]


def _font(size, text=""):
    """Inter for Latin text; the Noto fonts when the spoken line is Japanese or Hindi."""
    f = "NotoSansJP-Black.ttf" if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", text) else "NotoSansDevanagari-Black.ttf" if re.search(r"[\u0900-\u097f]", text) else "Inter-Bold.otf"
    try: return ImageFont.truetype(str(Path(__file__).resolve().parent.parent / "assets/fonts" / f), size)
    except Exception: return ImageFont.load_default(size)



def clip_sheet(mp4, out, rows, title="", cols=5):
    """One tile per clip of a finished render: the frame a viewer sees in the middle of the cut, its time, the clip id,
    how it was chosen (green PINNED, orange SEARCHED) and the sentence spoken over it. rows = facts.LAST_CLIPS."""
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration",
                                      "-of", "json", str(mp4)], capture_output=True, text=True).stdout)
    W, H, dur = info["streams"][0]["width"], info["streams"][0]["height"], float(info["format"]["duration"])
    w = 300 if H > W else 420; h = round(w * H / W); th = 128; f, fb = _font(15), _font(17)
    cols = min(cols if H > W else 4, len(rows)); n = -(-len(rows) // cols)
    sheet_ = Image.new("RGB", (cols * (w + 8) + 8, 40 + n * (h + th + 8)), (24, 24, 28)); d = ImageDraw.Draw(sheet_)
    d.text((10, 9), f"{title}  |  {Path(mp4).name}  |  {len(rows)} clips, {dur:.0f} s", font=_font(20, title), fill=(255, 255, 255))
    tmp = Path(tempfile.mkdtemp())
    ends = [r["t"] for r in rows[1:]] + [dur]
    mids = [min((r["t"] + e) / 2, max(0.0, dur - 0.1)) for r, e in zip(rows, ends)]
    def grab(i):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-threads", "1", "-ss", f"{mids[i]:.2f}", "-i", str(mp4), "-an", "-frames:v", "1",
                        "-vf", f"scale={w}:{h}", str(tmp / f"{i}.jpg")], check=False)
    with ThreadPoolExecutor(4) as ex: list(ex.map(grab, range(len(rows))))
    for i, r in enumerate(rows):
        t, fp = mids[i], tmp / f"{i}.jpg"
        x, y = 8 + (i % cols) * (w + 8), 40 + (i // cols) * (h + th + 8)
        if fp.exists(): sheet_.paste(Image.open(fp).convert("RGB"), (x, y))
        d.rectangle([x, y, x + 88, y + 24], fill=(0, 0, 0)); d.text((x + 4, y + 3), f"{i + 1}  {t:.1f}s", font=fb, fill=(255, 255, 0))
        col = {"pinned": (90, 230, 120), "3d": (120, 180, 255)}.get(r["how"], (255, 170, 60))
        d.text((x + 2, y + h + 3), f"{r['how'].upper()} {r.get('spec') or ''}", font=fb, fill=col)
        yy = y + h + 25
        fl = _font(15, r["line"])
        for ln in _wrap(d, r["line"], fl, w - 4, 3): d.text((x + 2, yy), ln, font=fl, fill=(255, 255, 255)); yy += 18
        foot = (f"WARNING {r['warn']}  " if r.get("warn") else "") + (f"search: {r['query']}" if r.get("query") else r.get("shows", ""))
        for ln in _wrap(d, foot, f, w - 4, 2): d.text((x + 2, yy), ln, font=f, fill=(255, 110, 110) if r.get("warn") else (165, 165, 175)); yy += 18
    sheet_.save(out, quality=84)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("out")
    ap.add_argument("--times", default="0,0.5,1,2,3,5,8,12,16,20,25,30"); ap.add_argument("--width", type=int, default=270)
    a = ap.parse_args()
    print(json.dumps(sheet(a.video, a.out, [float(x) for x in a.times.split(",")], a.width)))
