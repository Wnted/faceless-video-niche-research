"""Weekly long-form compilation: stitch recent quiz Shorts (from GitHub releases) into one 16:9 video.

Long-form pays far more per view than Shorts ($2-10 vs $0.03-0.07 per 1k) and its watch hours count
toward the YouTube Partner Program. Usage (in GitHub Actions, needs GH_TOKEN):
  python src/longform.py --out out [--min 3] [--min-sec 510] [--max-sec 720]
Writes out/long-<stamp>.mp4, a thumbnail and metadata JSON for upload_youtube.py.
Paused 2026-12-20 (recut Shorts = YouTube "reused content" risk at YPP review): exits 0 unless FORCE_COMPILATION=1.
"""
import argparse, datetime as dt, json, os, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).parent))
import render as R

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state/longform.json"
REPO = os.environ.get("GITHUB_REPOSITORY", "Wnted/faceless-video-niche-research")
TITLES = ["{n} Trivia Quizzes Only Geniuses Can Finish 🧠", "How Smart Are You? {n} Quizzes, {q} Questions",
          "The Ultimate Trivia Challenge: {q} Questions", "{n} Quizzes to Test Your Brain (Ep {ep})",
          "Can You Beat All {n} Quizzes? Ultimate Trivia Marathon"]


def sh(*cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout


def releases():
    out = sh("gh", "api", f"repos/{REPO}/releases?per_page=100")
    rel = [r for r in json.loads(out) if r["tag_name"].startswith("quiz-")]
    return sorted(rel, key=lambda r: r["tag_name"])


def chapter_name(title):
    """'Hook | Geography Quiz (Ep 3) ...' -> 'Geography Quiz'; flag videos -> 'Find the odd flag'."""
    if "|" in title:
        return title.split("|", 1)[1].split("(Ep")[0].strip()
    return "Find the odd flag" if "flag" in title.lower() else title.split("(Ep")[0].strip()[:50]


def duration(p):
    return float(sh("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)))


def card(text, sub, path, w=1920, h=1080):
    im = Image.new("RGB", (w, h), (24, 22, 58))
    d = ImageDraw.Draw(im)
    f, lines = R.wrap(d, text.upper(), "Black", 130, w - 200, 3)
    R.center_text(d, lines, f, w // 2, 300, (255, 255, 255), stroke=8, stroke_fill=(0, 0, 0))
    if sub:
        fs = R.font("Bold", 64)
        R.center_text(d, [sub], fs, w // 2, 780, (255, 214, 0))
    im.save(path)


def thumbnail(frame, nq, path):
    bg = Image.open(frame).convert("RGB").resize((1280, 720)).filter(ImageFilter.GaussianBlur(14))
    d = ImageDraw.Draw(bg)
    f, lines = R.wrap(d, "HOW SMART ARE YOU?", "Black", 150, 1180, 2)
    R.center_text(d, lines, f, 640, 120, (255, 230, 0), stroke=12, stroke_fill=(0, 0, 0))
    fs = R.font("Black", 110)
    R.center_text(d, [f"{nq} QUESTIONS"], fs, 640, 520, (255, 255, 255), stroke=10, stroke_fill=(200, 0, 0))
    bg.save(path, quality=92)


def main():
    if os.environ.get("FORCE_COMPILATION") != "1":  # before anything else: no render, no upload
        print("paused: compilation of recut Shorts is off (reused-content risk); set FORCE_COMPILATION=1 to run")
        return 0
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out"); ap.add_argument("--min", type=int, default=8)
    ap.add_argument("--min-sec", type=float, default=510); ap.add_argument("--max-sec", type=float, default=720)
    a = ap.parse_args()
    st = json.loads(STATE.read_text()) if STATE.exists() else {"used": [], "episodes": 0}
    pool = [r for r in releases() if r["tag_name"] not in st["used"]]
    out = ROOT / a.out; out.mkdir(exist_ok=True)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M")
    tmp = Path(tempfile.mkdtemp())
    INTRO, OUTRO = 4, 5
    clips, t = [], INTRO + OUTRO  # (release, path, duration); oldest first until 8:30, never past 12:00
    for i, r in enumerate(pool, 1):
        if t >= a.min_sec: break
        asset = next((x for x in r["assets"] if x["name"].endswith(".mp4")), None)
        if not asset: continue
        src = tmp / f"s{i}.mp4"
        with open(src, "wb") as fh:
            subprocess.run(["gh", "api", "-H", "Accept: application/octet-stream",
                            f"repos/{REPO}/releases/assets/{asset['id']}"], check=True, stdout=fh)
        d = duration(src)
        if t + d > a.max_sec: src.unlink(); continue
        clips.append((r, src, d)); t += d
    if t < a.min_sec or len(clips) < a.min:
        print(f"only {t:.0f} s from {len(clips)} new quiz videos (need {a.min_sec:.0f} s, {a.min}+ videos); skipping this run"); return
    new = [r for r, _, _ in clips]
    nq = sum(6 if "flag" in chapter_name(r["name"]).lower() else 8 for r in new)
    parts, chapters, t = [], [], 0.0
    intro = tmp / "intro.png"
    card("How many can you get right?", f"{len(new)} quizzes · {nq} questions · keep score!", intro)
    ip = tmp / "intro.mp4"
    sh("ffmpeg", "-y", "-loop", "1", "-i", str(intro), "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
       "-t", str(INTRO), "-r", "30", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(ip))
    parts.append(ip); t += INTRO
    for i, (r, src, _) in enumerate(clips, 1):
        dst = tmp / f"p{i}.mp4"
        label = f"QUIZ {i} OF {len(new)}"
        # 16:9 frame: blurred copy as background, the Short in the middle, quiz number on the left
        vf = ("[0:v]split[a][b];[a]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,"
              "boxblur=30:2,eq=brightness=-0.15[bg];[b]scale=-2:1080[fg];[bg][fg]overlay=(W-w)/2:0,"
              f"drawtext=fontfile={ROOT}/assets/fonts/Inter-Black.otf:text='{label}':fontsize=64:"
              "fontcolor=white:borderw=6:bordercolor=black:x=(W-1080*9/16)/4-tw/2:y=h/2-th/2,fps=30[v]")
        sh("ffmpeg", "-y", "-i", str(src), "-filter_complex", vf, "-map", "[v]", "-map", "0:a",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-ar", "48000", "-ac", "2", str(dst))
        label0 = f"Quiz {i}: {chapter_name(r['name'])}"
        chapters.append((0.0, "Intro + " + label0) if i == 1 else (t, label0)); t += duration(dst); parts.append(dst)
        src.unlink()
    outro = tmp / "outro.png"
    card("What was your score?", "Comment it below & subscribe for a new quiz every day", outro)
    op = tmp / "outro.mp4"
    sh("ffmpeg", "-y", "-loop", "1", "-i", str(outro), "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
       "-t", str(OUTRO), "-r", "30", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(op))
    parts.append(op); t += 5
    lst = tmp / "list.txt"; lst.write_text("".join(f"file '{p}'\n" for p in parts))
    mp4 = out / f"long-{stamp}.mp4"
    sh("ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", "-movflags", "+faststart", str(mp4))
    frame = tmp / "frame.jpg"
    sh("ffmpeg", "-y", "-ss", "8", "-i", str(mp4), "-frames:v", "1", str(frame))
    thumbnail(frame, nq, out / f"long-{stamp}.jpg")
    ep = st["episodes"] + 1
    title = TITLES[(ep - 1) % len(TITLES)].format(n=len(new), q=nq, ep=ep)[:100]
    ts = lambda s: f"{int(s // 60)}:{int(s % 60):02d}"
    desc = (f"{len(new)} trivia quizzes, {nq} questions, from easy to hard. Keep score and comment "
            "your total! New quiz every day on this channel.\n\nChapters:\n" + "\n".join(f"{ts(s)} {c}" for s, c in chapters) +
            "\n\n#quiz #trivia #generalknowledge #brainteaser\n\n"
            "Questions from the Open Trivia Database (opentdb.com) / OpenTriviaQA, licensed CC BY-SA 4.0.")
    meta = {"file": mp4.name, "thumbnail": f"long-{stamp}.jpg", "title": title, "description": desc,
            "category": "Trivia", "tags": ["quiz", "trivia", "trivia quiz", "general knowledge quiz", "quiz compilation",
                                            "brain teaser", "how smart are you", "geography quiz", "flag quiz"],
            "arms": {"format": "longform"}, "duration": round(t, 1), "releases": [r["tag_name"] for r in new]}
    (out / f"long-{stamp}.json").write_text(json.dumps(meta, indent=2))
    st["used"] = (st["used"] + meta["releases"])[-200:]; st["episodes"] = ep
    STATE.write_text(json.dumps(st, indent=1))
    print(f"made {mp4.name}: {len(new)} quizzes, {t / 60:.1f} min")


if __name__ == "__main__":
    main()
