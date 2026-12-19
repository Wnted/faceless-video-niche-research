"""QA gate for a rendered quiz Short (docs/quiz-design.md plan step 13). Exit 1 if any check fails.

python tools/quiz_qa.py out/quiz-x.mp4 [--meta out/quiz-x.json] [--sheet out/quiz-x-sheet.jpg]
Checks: (a) frame 0 and frame 15 differ (something moves at once), (b) audio in the first 0.1 s is louder than
-40 dBFS (no silent start), (c) integrated loudness -14 +-1 LUFS, (d) nothing readable below y=1600 (platform UI
zone: no sharp edges there in frames sampled every second), (e) render time < 2x the video length (from the
meta json's render_s). Prints one JSON line with the numbers; --sheet also writes a contact sheet.
"""
import argparse, json, re, subprocess, sys
from pathlib import Path
import numpy as np

W, H, DEAD_Y = 1080, 1920, 1600


def frames(mp4, times):
    out = []
    for t in times:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(mp4), "-frames:v", "1", "-f", "rawvideo",
                              "-pix_fmt", "gray", "-"], capture_output=True).stdout
        if len(raw) == W * H: out.append(np.frombuffer(raw, np.uint8).reshape(H, W).astype(np.int16))
    return out


def first_frames(mp4, n=16):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp4), "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                         capture_output=True).stdout
    k = len(raw) // (W * H)
    return np.frombuffer(raw[: k * W * H], np.uint8).reshape(k, H, W).astype(np.int16)


def check(mp4, meta=None):
    r, fails = {}, []
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp4)],
                               capture_output=True, text=True).stdout.strip() or 0)
    r["duration"] = round(dur, 2)
    f = first_frames(mp4)
    r["frame0_vs_15"] = round(float(np.abs(f[0] - f[min(15, len(f) - 1)]).mean()), 2) if len(f) else 0.0
    if r["frame0_vs_15"] < 0.5: fails.append("a: frame 0 and frame 15 look the same")
    st = subprocess.run(["ffmpeg", "-t", "0.1", "-i", str(mp4), "-af", "volumedetect", "-vn", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    m = re.search(r"max_volume: (-?[\d.]+) dB", st); r["first_0.1s_peak_db"] = float(m.group(1)) if m else -99.0
    if r["first_0.1s_peak_db"] <= -40: fails.append("b: silent start")
    st = subprocess.run(["ffmpeg", "-i", str(mp4), "-af", "ebur128", "-vn", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = re.search(r"I:\s+(-?[\d.]+) LUFS", st.split("Summary")[-1]); r["lufs"] = float(m.group(1)) if m else None
    if r["lufs"] is None or abs(r["lufs"] + 14) > 1: fails.append(f"c: loudness {r['lufs']} LUFS, want -14 +-1")
    worst = 0.0
    for g in frames(mp4, np.arange(0.25, max(0.5, dur - 0.2), 1.0)):
        z = g[DEAD_Y:]
        edge = (np.abs(np.diff(z, axis=1))[:-1] > 60) | (np.abs(np.diff(z, axis=0))[:, :-1] > 60)
        worst = max(worst, float(edge.mean()))
    r["dead_zone_edges"] = round(worst, 5)
    if worst > 0.0005: fails.append("d: sharp edges (text?) below y=1600")
    rs = (meta or {}).get("render_s")
    if rs:
        r["render_x_realtime"] = round(rs / max(dur, 0.1), 2)
        if rs > 2 * dur: fails.append(f"e: render {rs} s > 2x {dur:.1f} s")
    r["fails"] = fails
    return r


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("--meta"); ap.add_argument("--sheet")
    a = ap.parse_args()
    meta = json.loads(Path(a.meta).read_text()) if a.meta else None
    res = check(a.video, meta)
    if a.sheet:
        sys.path.insert(0, str(Path(__file__).parent)); import contact_sheet
        contact_sheet.sheet(a.video, a.sheet, [0, 0.5, 1, 2, 3, 5, 8, 12, 16, 20, 25, 30])
    print(json.dumps(res))
    sys.exit(1 if res["fails"] else 0)
