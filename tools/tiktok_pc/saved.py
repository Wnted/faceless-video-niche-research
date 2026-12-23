"""Read the owner's own Favorites and Liked tabs after a run, on every 2-hourly run, and list the videos in the private
vault, so the cloud chat can study which formats and hooks the owner picked by hand. Reads only: it opens a tab and
scrolls, it never likes, follows or saves anything, and no video is downloaded."""
import re, time
from datetime import date

EVERY = 90 * 60   # so every 2-hourly run reads it
MAX_SCROLL = 12
NOTE = "Faceless Video Business/TikTok favourites.md"
HEAD = ("# TikTok favourites\n\nVideos Jacob saved or liked by hand on @bigbrainquiz82 (since 23 December 2026), as examples of "
        "what works. Use them to learn formats and hooks, never to copy a video. Filled in by the PC.\n\n")
TABS = (("saved", r"^\s*Favou?rites\s*$"), ("liked", r"^\s*Liked\s*$"))
GRID = """() => [...document.querySelectorAll('main a[href*="/video/"], main a[href*="/photo/"], [data-e2e*="item"] a[href*="/video/"]')].map(a => ({
  url: a.href.split('?')[0], views: (a.querySelector('[data-e2e="video-views"], strong') || {}).innerText || '',
  text: (a.querySelector('img') || {}).alt || '' }))"""


def read(P, handle):
    from playwright.sync_api import sync_playwright
    got, missing = {}, []
    with sync_playwright() as pw:
        ctx, page = P.open_browser(pw)
        try:
            page.goto(f"{P.BASE}/@{handle}?lang=en", timeout=90000, wait_until="domcontentloaded")
            time.sleep(8)
            P.check(page)
            for kind, name in TABS:
                tab = page.locator('[role=tab], [data-e2e$="-tab"], main p, main span').filter(has_text=re.compile(name, re.I)).first
                try:
                    tab.click(timeout=8000)
                except Exception:
                    missing.append(kind); continue
                time.sleep(5)
                P.check(page)
                n = -1
                for _ in range(MAX_SCROLL):
                    rows = [r for r in page.evaluate(GRID) if f"/@{handle}/" not in r["url"]]
                    for r in rows:
                        got.setdefault(r["url"], dict(r, kind=kind))
                    if len(rows) == n:
                        break
                    n = len(rows)
                    page.mouse.wheel(0, 2500)
                    time.sleep(3)
            page.screenshot(path=str(P.DATA / "saved.png"))
        finally:
            ctx.close()
    return list(got.values()), missing


def add(path, rows):
    """Append rows that are not in the note yet; returns how many."""
    old = path.read_text(encoding="utf-8") if path.exists() else HEAD
    new = [r for r in rows if r["url"] not in old]
    clean = lambda s: re.sub(r"[\[\]`|<>\s]+", " ", s).strip()[:180]
    old += "".join(f"- {date.today()} {r['kind']} | {clean(r['views']) or '?'} views | {r['url']} | {clean(r['text'])}\n" for r in new)
    if new:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(old, encoding="utf-8")
    return len(new)


def run(P, handle):
    """Never raises."""
    state = P.load_state()
    if P.STOPPED.exists() or not state or time.time() - state.get("saved_read", 0) < EVERY:
        return
    state["saved_read"] = time.time()
    P.save_state(state)
    try:
        rows, missing = read(P, handle)
        n = add(P.VAULT / NOTE, rows) if (P.VAULT / ".git").exists() else 0
        P.report(f"saved: {len(rows)} videos seen, {n} new in the note" + (f", tabs not found: {missing}" if missing else ""),
                 P.DATA / "saved.png", [NOTE] if n else [])
    except P.NeedsLogin:
        P.report("saved: NOT LOGGED IN")
    except P.Warned as w:
        P.STOPPED.write_text(f"TikTok warning: {w}", encoding="utf-8")
        P.report(f"STOPPED FOR GOOD: TikTok says '{w}'")
    except Exception as e:
        P.report(f"saved: FAILED {type(e).__name__}: {str(e).splitlines()[0][:200]}")
