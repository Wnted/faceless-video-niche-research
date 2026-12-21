"""Post the newest quiz Short to TikTok from Jacob's PC (browser login, no API audit needed).

Jacob said yes 2026-12-21, knowing it breaks TikTok's rules and could get the account limited.

Every run: read the public GitHub releases quiz-*, take the newest one not posted yet,
download its *_tt.mp4 (or .mp4) and caption, upload it, record the tag. At most one post per run.
First run with no history: marks older releases as skipped so it never floods the account.

  python poster.py --login      -> opens a browser once: log in to TikTok (@bigbrainquiz82), cookies are saved
  python poster.py              -> post the newest unposted quiz (headless)
  python poster.py --dry        -> show what it would post
Data lives next to this file in data/ (cookies, posted.json, log.txt). Never commit data/.
"""
import argparse, json, os, re, sys, time, urllib.request
from datetime import datetime
from pathlib import Path

REPO = "Wnted/faceless-video-niche-research"
ACCOUNT = "bigbrainquiz"
HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
STATE = DATA / "posted.json"
LOG = DATA / "log.txt"


def log(msg):
    DATA.mkdir(exist_ok=True)
    line = f"{datetime.now():%Y-%m-%d %H:%M} {msg}"
    print(line)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def releases():
    req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/releases?per_page=30",
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": "bbq-poster"})
    with urllib.request.urlopen(req, timeout=60) as r:
        rel = json.load(r)
    rel = [x for x in rel if x["tag_name"].startswith("quiz-") and not x.get("draft")]
    return sorted(rel, key=lambda x: x["tag_name"])  # tags are quiz-YYYYMMDD-HHMM -> sortable


def split_caption(text):
    tags = re.findall(r"#\w+", text)
    desc = re.sub(r"\s*#\w+", "", text).strip()
    return desc, tags


def pick(rel, state):
    done = set(state.get("posted", [])) | set(state.get("skipped", []))
    todo = [x for x in rel if x["tag_name"] not in done]
    return todo[-1] if todo else None, todo[:-1]


def asset(rel, suffix):
    for a in rel["assets"]:
        if a["name"].endswith(suffix):
            return a
    return None


def download(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": "bbq-poster"})
    with urllib.request.urlopen(req, timeout=300) as r, open(dest, "wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)


def load_state():
    return json.loads(STATE.read_text()) if STATE.exists() else {}


def save_state(s):
    DATA.mkdir(exist_ok=True)
    STATE.write_text(json.dumps(s, indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--login", action="store_true")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--show", action="store_true", help="visible browser instead of headless")
    a = ap.parse_args()
    DATA.mkdir(exist_ok=True)
    os.chdir(DATA)  # the library keeps TK_cookies_<account>.json in the working folder

    if a.login:
        from tiktokautouploader import function as f
        f._load_or_create_cookies(ACCOUNT, None)
        log("login saved")
        return

    state = load_state()
    rel = releases()
    if not rel:
        log("no quiz releases found")
        return
    if not state:  # first run: only the newest counts, older ones are history
        state = {"posted": [], "skipped": [x["tag_name"] for x in rel[:-1]]}
        save_state(state)
    nxt, older = pick(rel, state)
    if not nxt:
        log("nothing new")
        return
    if older:  # more than one waiting (PC was off): post the newest, skip the rest
        state["skipped"] += [x["tag_name"] for x in older]
    tag = nxt["tag_name"]
    vid = asset(nxt, "_tt.mp4") or asset(nxt, ".mp4")
    if not vid:
        log(f"{tag}: no mp4, skipped")
        state["skipped"].append(tag)
        save_state(state)
        return
    desc, tags = split_caption(nxt.get("body") or "")
    if a.dry:
        print(f"would post {tag}: {vid['name']} | {desc} | {tags} (skips {len(older)})")
        return
    if not (DATA / f"TK_cookies_{ACCOUNT}.json").exists():
        log("NOT LOGGED IN: run poster.py --login on this PC")
        sys.exit(3)
    path = DATA / vid["name"]
    download(vid["browser_download_url"], path)
    from tiktokautouploader import upload_tiktok
    try:
        upload_tiktok(video=str(path), description=desc, accountname=ACCOUNT, hashtags=tags,
                      headless=not a.show, stealth=True, suppressprint=True)
    except Exception as e:
        log(f"{tag}: FAILED {type(e).__name__}: {str(e)[:300]}")
        save_state(state)  # keep skips; retry this tag next run
        sys.exit(1)
    finally:
        path.unlink(missing_ok=True)
    state["posted"].append(tag)
    state["last_post"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    save_state(state)
    log(f"{tag}: POSTED")


if __name__ == "__main__":
    main()
