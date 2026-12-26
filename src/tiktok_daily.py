#!/usr/bin/env python3
"""The daily quiz that Jacob posts on TikTok by hand: made, checked and put on one fixed page without any AI (.github/workflows/tiktok-daily.yml).

  tiktok_daily.py make --out DIR [--day 2026-12-27]   one new video: DIR/quiz.mp4, cover.jpg, sheet.jpg, caption.txt, info.json
  tiktok_daily.py page --src DIR --out _site/tiktok   the phone page: watch, save, copy the caption (pages.yml)
  tiktok_daily.py stock                               days left before a puzzle comes back that was shown before

What is asked is remembered in state/recent_tiktok_quiz.json, but only when the video passed its check (phone_check.py inside make_video.py). A video
that is refused, crashes or hangs is thrown away and the next try takes other questions, then another format. All tries failed = exit 1, a red run.
"""
import argparse, datetime as dt, html, json, random, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HIST = ROOT / "state" / "recent_tiktok_quiz.json"
LOG = ROOT / "state" / "tiktok_daily.json"
WEEK = "emoji flags emoji fakeflag emoji flags emoji".split()  # Monday first; emoji and odd flag get the most views
LIMIT = 420                                                    # seconds for one try (a normal one takes 1 to 3 minutes)
LENGTH = (15, 40)                                              # seconds a fast quiz may last (22 to 24 normally)
FILES = ("quiz.mp4", "cover.jpg", "sheet.jpg", "caption.txt", "info.json")
WHAT = {"emoji": "guess it from the emojis", "flags": "find the odd flag", "fakeflag": "find the fake flag"}


def plan(day):
    """The formats to try on this day: the one of the weekday twice, then the two others."""
    f = WEEK[day.weekday()]
    return [f, f] + [x for x in ("emoji", "flags", "fakeflag") if x != f]


def probe(mp4):
    """(seconds, width, height, has sound) of a video."""
    d = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height", "-of", "json", str(mp4)],
                                  capture_output=True, text=True, check=True).stdout)
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    return float(d["format"]["duration"]), v["width"], v["height"], any(s["codec_type"] == "audio" for s in d["streams"])


def problems(meta, seconds, w, h, sound):
    """What is wrong with a finished video, [] = nothing."""
    out = []
    if not LENGTH[0] <= seconds <= LENGTH[1]: out.append(f"{seconds:.1f} s long")
    if (w, h) != (1080, 1920): out.append(f"{w}x{h} instead of 1080x1920")
    if not sound: out.append("no sound")
    if not meta.get("tiktok_caption", "").strip(): out.append("no caption")
    q, a = meta.get("questions") or [], meta.get("answers") or []
    if len(q) != 7 or len(a) != 7 or not all(q) or not all(a): out.append(f"{len(q)} questions and {len(a)} answers instead of 7")
    if len(set(q)) != len(q): out.append("the same question twice")
    return out


def render(fmt, folder):
    """One try with the normal quiz program. Returns (mp4, meta) or raises RuntimeError with the reason."""
    cmd = [sys.executable, "src/make_video.py", "--channel", "quiz", "--format", fmt, "--pace", "tiktok", "--out", str(folder)]
    try: r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=LIMIT)
    except subprocess.TimeoutExpired: raise RuntimeError(f"not finished after {LIMIT} s")
    if r.returncode: raise RuntimeError(((r.stderr or r.stdout).strip().splitlines() or ["no message"])[-1][:300])
    metas = sorted(Path(folder).glob("quiz-*.json"))
    if len(metas) != 1: raise RuntimeError(f"{len(metas)} videos came out instead of 1")
    return metas[0].with_suffix(".mp4"), json.loads(metas[0].read_text())


def make(day, out, tries=None, render=render, probe=probe, hist=None, log=None):
    """Makes the video of the day. The history file is put back after every try that failed."""
    hist, log = hist or HIST, log or LOG
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    before = hist.read_bytes() if hist.exists() else None
    failed = []
    for fmt in tries or plan(day):
        with tempfile.TemporaryDirectory(dir=ROOT) as t:
            try:
                mp4, meta = render(fmt, Path(t)); bad = problems(meta, *probe(mp4))
                if bad: raise RuntimeError(", ".join(bad))
                shutil.copy(mp4, out / "quiz.mp4")
                pictures(out / "quiz.mp4", out)
            except Exception as e:
                failed.append(f"{fmt}: {e}"); print(f"::warning::try {len(failed)} ({fmt}) refused: {e}")
                if before is None: hist.unlink(missing_ok=True)
                else: hist.write_bytes(before)
                continue
        info = {"day": f"{day:%Y-%m-%d}", "format": fmt, "what": WHAT[fmt], "title": meta["title"], "caption": meta["tiktok_caption"], "duration": meta["duration"],
                "questions": meta["questions"], "answers": meta["answers"], "refused": failed}
        (out / "caption.txt").write_text(meta["tiktok_caption"] + "\n", encoding="utf-8")
        (out / "info.json").write_text(json.dumps(info, indent=1, ensure_ascii=False), encoding="utf-8")
        days = json.loads(log.read_text()) if log.exists() else {}
        days[info["day"]] = {k: info[k] for k in ("format", "answers", "refused")}
        log.write_text(json.dumps(dict(sorted(days.items())[-120:]), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        return info
    raise SystemExit("no quiz today, every try was refused:\n  " + "\n  ".join(failed))


def pictures(mp4, out):
    """cover.jpg for the page, sheet.jpg: one picture a second."""
    ff = lambda *a: subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, a)], check=True)
    ff("-ss", "1.0", "-i", mp4, "-frames:v", "1", "-vf", "scale=720:-2", out / "cover.jpg")
    ff("-i", mp4, "-vf", "fps=1,scale=200:-1,tile=8x3", "-frames:v", "1", out / "sheet.jpg")


def stock(day, days=200, hist=None):
    """Runs the real picking code day by day on a copy of the history: {format: days until something comes back that was shown before}."""
    import tiktok_quiz as T
    hist = hist or HIST; pick = {"emoji": T.emoji_rounds, "flags": T.flag_rounds, "fakeflag": T.fake_rounds}; old = T.HIST; left = {}
    seen = {f: set(v) for f, v in (json.loads(hist.read_text()) if hist.exists() else {}).items()}
    with tempfile.TemporaryDirectory() as t:
        T.HIST = Path(t) / "h.json"
        try:
            if hist.exists(): shutil.copy(hist, T.HIST)
            for n in range(1, days + 1):
                f = WEEK[(day + dt.timedelta(n)).weekday()]
                pick[f](random.Random(n)); keys = json.loads(T.HIST.read_text())[f][-7:]
                if f not in left and any(k in seen.setdefault(f, set()) for k in keys): left[f] = n - 1
                seen[f].update(keys)
        finally: T.HIST = old
    return {f: left.get(f, days) for f in pick}


PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex,nofollow"><title>Today's TikTok quiz</title><style>
*{box-sizing:border-box;margin:0}body{font:17px/1.45 -apple-system,system-ui,sans-serif;background:#0e1020;color:#fff;-webkit-text-size-adjust:100%}
main{max-width:480px;margin:0 auto;padding:max(20px,env(safe-area-inset-top)) 18px 48px}
h1{font-size:26px;line-height:1.2;letter-spacing:-.01em}.day{font-size:16px;margin:6px 0 16px;color:#c9cdea}.day.old{color:#ffcf5c;font-weight:600}
video{display:block;width:62%;margin:0 auto 22px;aspect-ratio:9/16;border-radius:16px;background:#000}
ol{list-style:none;padding:0;counter-reset:s}li{counter-increment:s;position:relative;padding:0 0 22px 44px}
li:before{content:counter(s);position:absolute;left:0;top:0;width:30px;height:30px;border-radius:50%;background:#ffe028;color:#14162b;font-weight:800;text-align:center;line-height:30px}
b{display:block;margin-bottom:8px;line-height:30px}.b{display:block;width:100%;min-height:54px;padding:14px;border:0;border-radius:14px;background:#ffe028;color:#14162b;font-family:inherit;font-size:18px;font-weight:700;line-height:1.4;text-align:center;text-decoration:none}
.b.two{background:#2a2e4f;color:#fff}.b:active{opacity:.8}.b[disabled]{opacity:.55}
.cap{background:#1b1e38;border-radius:12px;padding:12px 14px;margin-bottom:10px;user-select:all;-webkit-user-select:all;overflow-wrap:anywhere}
.s{font-size:15px;color:#c9cdea;margin-top:8px}.done{background:#12532f;border-radius:14px;padding:14px;margin-bottom:18px;font-weight:700}[hidden]{display:none!important}
details{margin-top:6px;color:#c9cdea}summary{padding:12px 0;cursor:pointer}details li{padding:2px 0;list-style:decimal inside}details li:before{display:none}
</style></head><body><main>
<h1>Today's TikTok quiz</h1><p class="day" id="day">Made for __DATE__</p><p class="done" id="done" hidden>Posted. Nothing more to do today.</p>
<video src="quiz.mp4" poster="cover.jpg" controls playsinline preload="metadata"></video>
<ol>
<li><b>Save the video</b><button class="b" id="save">Save video</button><a class="b" id="dl" href="quiz.mp4" download="tiktok-quiz-__DAY__.mp4" hidden>Save video</a><p class="s" id="hint">Pick "Save Video" in the menu that opens.</p></li>
<li><b>Copy the caption</b><p class="cap" id="cap">__CAPTION__</p><button class="b" id="copy">Copy caption</button></li>
<li><b>Post it from the quiz account</b><p>In TikTok: <strong>+</strong>, pick the video, paste the caption, <strong>More options</strong>, turn on <strong>AI-generated content</strong>, <strong>Post</strong>.</p></li>
<li><b>Done?</b><button class="b two" id="mark">I posted it</button></li>
</ol>
<details><summary>Show the answers</summary><ol>__ANSWERS__</ol></details>
</main><script>
var DAY="__DAY__",$=function(i){return document.getElementById(i)},file=null,store={get:function(k){try{return localStorage.getItem(k)}catch(e){return null}},set:function(k,v){try{localStorage.setItem(k,v)}catch(e){}}};
var now=new Date(),today=now.getFullYear()+"-"+("0"+(now.getMonth()+1)).slice(-2)+"-"+("0"+now.getDate()).slice(-2);
if(DAY<today){$("day").textContent="Today's quiz is not here yet. This one is from __DATE__. New ones come in the morning or early afternoon.";$("day").className="day old"}
function posted(){$("done").hidden=false;$("mark").textContent="Marked as posted";$("mark").disabled=true}
if(store.get("posted")===DAY)posted();$("mark").onclick=function(){store.set("posted",DAY);posted();scrollTo(0,0)};
function plain(){$("save").hidden=true;$("dl").hidden=false;$("hint").textContent="The video lands in your downloads."}
if(navigator.canShare&&navigator.share&&window.File){var probe=new File([new Blob(["x"])],"a.mp4",{type:"video/mp4"});
 if(navigator.canShare({files:[probe]})){$("save").disabled=true;$("save").textContent="Loading the video...";
  fetch("quiz.mp4").then(function(r){if(!r.ok)throw 0;return r.blob()}).then(function(b){file=new File([b],"tiktok-quiz-"+DAY+".mp4",{type:"video/mp4"});$("save").disabled=false;$("save").textContent="Save video"}).catch(plain);
  $("save").onclick=function(){navigator.share({files:[file]}).catch(function(e){if(e.name!=="AbortError")plain()})}}else plain()}else plain();
$("copy").onclick=function(){var t=$("cap").textContent,ok=function(){$("copy").textContent="Copied"},pick=function(){var r=document.createRange();r.selectNodeContents($("cap"));var s=getSelection();s.removeAllRanges();s.addRange(r);if(document.execCommand("copy"))ok();else $("copy").textContent="Hold on the text to copy it"};
 if(navigator.clipboard)navigator.clipboard.writeText(t).then(ok,pick);else pick()};
</script></body></html>"""


def page(src, out):
    """Writes the phone page beside a copy of the files. The text comes from info.json."""
    src, out = Path(src), Path(out); info = json.loads((src / "info.json").read_text(encoding="utf-8")); day = dt.date.fromisoformat(info["day"])
    if (src / "quiz.mp4").stat().st_size < 200_000: raise SystemExit("quiz.mp4 is too small to be a video")
    out.mkdir(parents=True, exist_ok=True)
    for f in ("quiz.mp4", "cover.jpg"): shutil.copy(src / f, out / f)
    fill = {"__DAY__": info["day"], "__DATE__": f"{day:%A} {day.day} {day:%B}", "__CAPTION__": html.escape(info["caption"]),
            "__ANSWERS__": "".join(f"<li>{html.escape(a)}</li>" for a in info["answers"])}
    t = PAGE
    for k, v in fill.items(): t = t.replace(k, v)
    (out / "index.html").write_text(t, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("what", choices=["make", "page", "stock"]); ap.add_argument("--out"); ap.add_argument("--src"); ap.add_argument("--day")
    a = ap.parse_args(); day = dt.date.fromisoformat(a.day) if a.day else dt.datetime.now(dt.timezone.utc).date()
    if a.what == "make":
        i = make(day, a.out); print(f"{i['day']} {i['format']}, {i['duration']} s, answers: {', '.join(i['answers'])}\ncaption: {i['caption']}")
    elif a.what == "page": page(a.src, a.out)
    else: print("days until something comes back:", ", ".join(f"{f} {n}" for f, n in stock(day).items()))


if __name__ == "__main__":
    main()
