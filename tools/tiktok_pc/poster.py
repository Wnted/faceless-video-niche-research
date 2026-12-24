"""Post the newest quiz Short to TikTok from the owner's PC, in a normal Chrome window with its own profile.

No captcha solving and no bot-detection tricks: if TikTok asks for a check, the window stays open for the owner.
If TikTok shows a warning or limit, a STOPPED file is written and nothing is posted again until it is deleted.

  python poster.py --login   -> opens Chrome: log in to TikTok, then close the window
  python poster.py           -> post the newest unposted quiz (at most one per run)
  python poster.py --dry     -> show what it would post
  python poster.py --test    -> fill in the upload page but do not press Post
Everything it keeps (Chrome profile, posted.json, log.txt) is in ~/.bbq-tiktok/data, outside the repo.
"""
import argparse, json, os, re, subprocess, sys, time, urllib.request
from datetime import datetime
from pathlib import Path

REPO = "Wnted/faceless-video-niche-research"
HOME = Path(os.environ.get("BBQ_HOME") or Path.home() / ".bbq-tiktok")
DATA = HOME / "data"
PROFILE = DATA / "chrome-profile"
STATE, LOG, STOPPED = DATA / "posted.json", DATA / "log.txt", DATA / "STOPPED.txt"
VAULT = Path(os.environ.get("BBQ_VAULT") or Path.home() / ".claude-runner" / "second-brain")
STATUS = "Claude Mods/local-runner/status/TIKTOK.md"
BASE = os.environ.get("BBQ_BASE", "https://www.tiktok.com")
UPLOAD = BASE + "/tiktokstudio/upload?from=upload&lang=en"
WAIT_HUMAN = int(os.environ.get("BBQ_WAIT_HUMAN", "900"))   # seconds the owner gets for a login or a check
WAIT_UPLOAD = int(os.environ.get("BBQ_WAIT_UPLOAD", "900"))
# Only phrases that mean the account itself got a warning; loose words would stop the poster for nothing.
WARNING = re.compile(r"account (?:has been |is |was )?(?:temporarily |permanently )?(?:restricted|suspended|banned)|"
                     r"community guidelines violation|you(?:'|\u2019)re (?:temporarily )?(?:blocked|restricted) from posting|"
                     r"posting too (?:fast|often|frequently)|maximum number of (?:posts|videos)", re.I)
CAPTCHA = "#captcha-verify-container-main-page, .captcha-verify-container, #captcha-verify-image, .captcha_verify_container"


PAUSE_UNTIL = "2026-12-27T12:00"   # the account looks limited (0 views, follows do not stick): scheduled runs leave TikTok alone until then. "" = no pause
FAILKEY = "v3:"   # raise after a fix, so a video that failed on the old code gets new tries


class NeedsLogin(Exception): pass
class Warned(Exception): pass


def log(msg):
    DATA.mkdir(parents=True, exist_ok=True)
    line = f"{datetime.now():%Y-%m-%d %H:%M} {msg}"
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def report(msg, picture=None, extra=()):
    """Log it, and push the last lines (and a picture) to the private vault so the cloud chat can see how it goes."""
    log(msg)
    if not (VAULT / ".git").exists():
        return
    try:
        p = VAULT / STATUS
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("\n".join(LOG.read_text(encoding="utf-8").splitlines()[-25:]) + "\n", encoding="utf-8")
        git = lambda *a: subprocess.run(["git", "-C", str(VAULT), *a], capture_output=True, timeout=120,
                                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        files = [STATUS]
        if picture and Path(picture).exists():
            files.append(str(Path(STATUS).with_name("TIKTOK-" + Path(picture).name).as_posix()))
            (VAULT / files[1]).write_bytes(Path(picture).read_bytes())
        files += extra   # other notes in the vault that this run already wrote
        git("add", "--", *files)
        git("commit", "-q", "-m", "tiktok poster status", "--", *files)
        for _ in range(3):
            git("pull", "-q", "--rebase", "--autostash")
            if git("push", "-q").returncode == 0:
                break
            time.sleep(3)
    except Exception as e:
        log(f"status push failed: {type(e).__name__}")


def releases():
    req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/releases?per_page=60",
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": "bbq-poster"})
    with urllib.request.urlopen(req, timeout=60) as r:
        rel = json.load(r)
    rel = [x for x in rel if x["tag_name"].startswith("quiz-") and not x.get("draft")]
    return sorted(rel, key=lambda x: x["tag_name"])  # tags are quiz-YYYYMMDD-HHMM -> sortable


def split_caption(text):
    return re.sub(r"\s*#\w+", "", text).strip(), re.findall(r"#\w+", text)


def pick(rel, state):
    done = set(state.get("posted", [])) | set(state.get("skipped", []))
    todo = [x for x in rel if x["tag_name"] not in done]
    return (todo[-1] if todo else None), todo[:-1]


def asset(rel, suffix):
    return next((a for a in rel["assets"] if a["name"].endswith(suffix)), None)


def download(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": "bbq-poster"})
    with urllib.request.urlopen(req, timeout=300) as r, open(dest, "wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)


def load_state():
    return json.loads(STATE.read_text()) if STATE.exists() else {}


def save_state(s):
    DATA.mkdir(parents=True, exist_ok=True)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(s, indent=1))
    tmp.replace(STATE)


def chrome():
    if os.environ.get("BBQ_CHROME"):
        return os.environ["BBQ_CHROME"]
    for v in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        p = Path(os.environ.get(v) or "") / "Google/Chrome/Application/chrome.exe"
        if os.environ.get(v) and p.exists():
            return str(p)
    raise SystemExit("Google Chrome not found")


def open_browser(pw):
    PROFILE.mkdir(parents=True, exist_ok=True)
    ctx = pw.chromium.launch_persistent_context(str(PROFILE), executable_path=chrome(), no_viewport=True,
                                                headless=bool(os.environ.get("BBQ_HEADLESS")), args=["--window-size=1300,950"])
    return ctx, (ctx.pages[0] if ctx.pages else ctx.new_page())


def logged_in(ctx):
    return any(c["name"] == "sessionid" and c["value"] for c in ctx.cookies(BASE))


def login():
    """A plain Chrome window first (TikTok's own login, nothing automated). If its login is not visible to the
    poster afterwards, log in once in the poster's own window instead."""
    from playwright.sync_api import sync_playwright
    if PROFILE.exists():   # a second setup run must not ask again
        with sync_playwright() as pw:
            ctx, _ = open_browser(pw)
            ok = logged_in(ctx)
            ctx.close()
        if ok:
            report("LOGIN OK (already logged in)")
            return True
    report("WAITING FOR LOGIN: Chrome is open on the PC. Log in to TikTok, then close that window")
    PROFILE.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.run([chrome(), f"--user-data-dir={PROFILE}", "--no-first-run", "--no-default-browser-check",
                        "--disable-background-mode", "--new-window", BASE + "/login"], timeout=1800)
    except subprocess.TimeoutExpired:
        report("LOGIN NOT DONE: window was open 30 min")
        return False
    time.sleep(3)
    with sync_playwright() as pw:
        ctx, page = open_browser(pw)
        try:
            if not logged_in(ctx):
                page.goto(BASE + "/login", timeout=60000)
                log("login not found yet, second window open")
                end = time.time() + WAIT_HUMAN
                while time.time() < end and not logged_in(ctx):
                    time.sleep(2)
            ok = logged_in(ctx)
        finally:
            ctx.close()
    report("LOGIN OK" if ok else "LOGIN NOT DONE")
    return ok


def check(page):
    """Raise on a login redirect or an account warning; wait for the owner on a captcha."""
    if "/login" in page.url:
        raise NeedsLogin()
    if page.locator(CAPTCHA).first.is_visible():
        report("TIKTOK ASKS FOR A CHECK: solve it in the Chrome window on the PC")
        page.locator(CAPTCHA).first.wait_for(state="hidden", timeout=WAIT_HUMAN * 1000)
    m = WARNING.search(page.locator("body").inner_text())
    if m:
        raise Warned(m.group(0))


MODAL = '.TUXModal, .common-modal, [role="dialog"], .TUXModal-overlay'


def modal_text(page):
    try:
        return " / ".join(re.sub(r"\s+", " ", t).strip()[:200] for t in page.locator(MODAL).locator("visible=true").all_inner_texts() if t.strip())[:300]
    except Exception:
        return ""


def press(loc):
    for i in range(loc.count()):
        try:
            if loc.nth(i).is_visible():
                loc.nth(i).evaluate("e => e.click()")   # works even while the box is sliding in
                time.sleep(0.7)
                return True
        except Exception:
            pass
    return False


def dismiss(page):
    """Close tips and the 'automatic content checks' offer. The page has its own Cancel (= stop the upload), so
    Cancel is only pressed inside a box about content checks, and a box asking to stop or leave gets No."""
    press(page.get_by_role("button", name="Got it", exact=True))
    txt = modal_text(page)
    box = page.locator(MODAL)
    if re.search(r"content check|automatic(?:ally)? check|copyright check", txt, re.I):
        press(box.get_by_role("button", name=re.compile(r"^(Cancel|Not now|No)$")))
    elif re.search(r"cancel|discard|leave|exit|stop", txt, re.I):
        press(box.get_by_role("button", name="No", exact=True))


def click(page, loc, tries=6):
    """Click, closing any tip box that slid over the page first."""
    for i in range(tries):
        dismiss(page)
        try:
            return loc.click(timeout=5000)
        except Exception:
            if i == tries - 1:
                raise
            check(page)


def write_caption(page, desc, tags):
    box = page.locator('div[contenteditable="true"]').first
    click(page, box)
    page.keyboard.press("Control+A")
    page.keyboard.press("Backspace")
    page.keyboard.type(desc + " ", delay=25)
    for t in tags:
        page.keyboard.type(t, delay=60)
        time.sleep(2)            # the suggestion list turns the word into a real hashtag; a space also works
        page.keyboard.type(" ")
    page.keyboard.press("Escape")
    got = re.sub(r"\s+", " ", box.inner_text())
    missing = [w for w in desc.split() + tags if w not in got]
    if missing:
        raise RuntimeError(f"caption did not go in, missing {missing[:4]}")


def upload(video, desc, tags, press_post=True):
    """True once TikTok confirms the post. Raises RuntimeError with the page's buttons when something looks different."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        ctx, page = open_browser(pw)
        try:
            page.on("dialog", lambda d: d.accept())
            page.goto(UPLOAD, timeout=90000, wait_until="domcontentloaded")
            time.sleep(5)
            check(page)
            page.locator('input[type="file"]').first.wait_for(state="attached", timeout=60000)
            page.locator('input[type="file"]').first.set_input_files(str(video))
            page.locator('div[contenteditable="true"]').first.wait_for(timeout=120000)
            time.sleep(3)
            dismiss(page)
            write_caption(page, desc, tags)
            btn = page.locator('button[data-e2e="post_video_button"]').first
            end = time.time() + WAIT_UPLOAD
            while True:   # the button turns on when the file has finished uploading
                check(page)
                if btn.is_visible() and btn.is_enabled() and btn.get_attribute("aria-disabled") != "true" \
                        and btn.get_attribute("data-loading") != "true":
                    break
                if time.time() > end:
                    raise RuntimeError("Post button never turned on")
                time.sleep(2)
            dismiss(page)
            if not press_post:
                return True
            click(page, btn)
            end = time.time() + 120
            while time.time() < end:
                if "/tiktokstudio/content" in page.url:
                    return True
                again = page.get_by_role("button", name="Post now", exact=True)
                if again.count() and again.first.is_visible():
                    again.first.click()
                check(page)
                time.sleep(1)
            raise Unconfirmed()
        except (NeedsLogin, Warned, Unconfirmed):
            raise
        except Exception as e:
            cover = " ".join(x.strip()[:160] for x in str(e).splitlines() if "intercepts pointer" in x)[:200]
            box = modal_text(page)
            try:
                names = page.locator("button:visible").all_inner_texts()[:25]
                page.screenshot(path=str(DATA / "last_error.png"))
            except Exception:
                names = []
            raise RuntimeError(f"{type(e).__name__}: {str(e).splitlines()[0][:120]} {cover} | page {page.url.split('?')[0]} | box '{box}' | buttons {names}")
        finally:
            ctx.close()


class Unconfirmed(Exception):
    """Post was pressed but TikTok never confirmed it. Counted as posted: a missing post beats a double post."""


def main():
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):   # emoji in captions must not crash an old Windows console
            s.reconfigure(errors="replace")
    ap = argparse.ArgumentParser()
    for f in ("login", "dry", "test"):
        ap.add_argument("--" + f, action="store_true")
    a = ap.parse_args()
    DATA.mkdir(parents=True, exist_ok=True)
    if a.login:
        return 0 if login() else 3
    if STOPPED.exists():
        log("STOPPED: " + STOPPED.read_text(encoding="utf-8").strip())
        return 4
    state, rel = load_state(), releases()
    if not rel:
        log("no quiz releases found")
        return 0
    if not state:  # first run: only the newest counts, older ones are history
        state = {"posted": [], "skipped": [x["tag_name"] for x in rel[:-1]]}
        if not a.dry:
            save_state(state)
    nxt, older = pick(rel, state)
    if not nxt:
        log("nothing new")
        return 0
    tag = nxt["tag_name"]
    vid = asset(nxt, "_tt.mp4") or asset(nxt, ".mp4")
    desc, tags = split_caption(nxt.get("body") or "")
    if a.dry:
        print(f"would post {tag}: {vid and vid['name']} | {desc} | {tags} (skips {len(older)})")
        return 0
    state["skipped"] += [x["tag_name"] for x in older]   # PC was off: post the newest, skip the rest
    if not vid:
        state["skipped"].append(tag)
        save_state(state)
        log(f"{tag}: no mp4, skipped")
        return 0
    if state.get("fails", {}).get(FAILKEY + tag, 0) >= 3:
        log(f"{tag}: failed 3 times, waiting for the next video")
        return 1
    path = DATA / vid["name"]
    try:
        download(vid["browser_download_url"], path)
        upload(path, desc, tags, press_post=not a.test)
        if a.test:
            report(f"{tag}: TEST OK, everything filled in, not posted")
            return 0
        result = "POSTED"
    except NeedsLogin:
        report("NOT LOGGED IN")
        return 3
    except Warned as w:
        STOPPED.write_text(f"TikTok warning {datetime.now():%Y-%m-%d %H:%M}: {w}", encoding="utf-8")
        report(f"STOPPED FOR GOOD: TikTok says '{w}'")
        return 4
    except Unconfirmed:
        result = "PROBABLY POSTED (TikTok did not confirm)"
    except Exception as e:
        state.setdefault("fails", {})[FAILKEY + tag] = state.get("fails", {}).get(FAILKEY + tag, 0) + 1
        save_state(state)
        report(f"{tag}: FAILED {str(e)[:600]}")
        return 1
    finally:
        path.unlink(missing_ok=True)
    state["posted"].append(tag)
    state["last_post"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    save_state(state)
    report(f"{tag}: {result}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 1 and time.strftime("%Y-%m-%dT%H:%M") < PAUSE_UNTIL:
        DATA.mkdir(parents=True, exist_ok=True)
        log("paused until " + PAUSE_UNTIL)
        sys.exit(0)
    rc = main()
    if len(sys.argv) == 1 and rc in (0, 1):   # the scheduled run: also bring the profile up to date, once
        import look, profile_page, saved, watch
        profile_page.run(sys.modules["__main__"], Path(__file__).resolve().parents[2])
        look.run(sys.modules["__main__"])
        saved.run(sys.modules["__main__"], profile_page.KIT["handle"])
        watch.run(sys.modules["__main__"])
    sys.exit(rc)
