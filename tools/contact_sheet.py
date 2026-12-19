"""One image per video for cheap review: frames at fixed times in a grid, each labelled with its timestamp.
Usage: python tools/contact_sheet.py video.mp4 out.jpg [--times 0,0.5,1,2,3,5,8,12,16,20,25,30] [--width 270]
Also prints duration, first-audio time and loudness, so a reviewer (human or the viewer agent) gets the numbers for free."""
import argparse, json, re, subprocess, tempfile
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
    info = probe(mp4); times = [t for t in times if t < info["duration"]] or [0]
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


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("out")
    ap.add_argument("--times", default="0,0.5,1,2,3,5,8,12,16,20,25,30"); ap.add_argument("--width", type=int, default=270)
    a = ap.parse_args()
    print(json.dumps(sheet(a.video, a.out, [float(x) for x in a.times.split(",")], a.width)))
