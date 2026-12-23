"""Read-only look at the account after a run, at most every 5 hours: views and status per post, and the private-account switch.
Nothing is clicked. The result goes to the private vault through poster.report."""
import re, time

EVERY = 5 * 3600
squeeze = lambda s: re.sub(r"\s*\n\s*", " | ", re.sub(r"[ \t]+", " ", s or "")).strip()
SWITCH = """() => [...document.querySelectorAll('[role=switch],input[type=checkbox]')].map(e => {
  let p = e, t = ''; while (p && t.length < 8) { p = p.parentElement; t = p ? p.innerText || '' : 'x'.repeat(9) }
  return t.replace(/\\s+/g, ' ').slice(0, 60) + ' = ' + (e.checked ?? e.getAttribute('aria-checked')) }).slice(0, 8)"""


def read(P):
    from playwright.sync_api import sync_playwright
    out = []
    with sync_playwright() as pw:
        ctx, page = P.open_browser(pw)
        try:
            page.goto(P.BASE + "/tiktokstudio/content?lang=en", timeout=90000, wait_until="domcontentloaded")
            time.sleep(8)
            P.check(page)
            out.append("posts: " + squeeze(page.locator("body").inner_text())[:1400])
            page.screenshot(path=str(P.DATA / "content.png"))
            page.goto(P.BASE + "/setting?lang=en", timeout=90000, wait_until="domcontentloaded")
            time.sleep(6)
            P.check(page)
            out.append(f"settings: {page.evaluate(SWITCH)}")
        finally:
            ctx.close()
    return " || ".join(out)


def run(P):
    """Never raises."""
    state = P.load_state()
    if P.STOPPED.exists() or not state or time.time() - state.get("looked", 0) < EVERY:
        return
    state["looked"] = time.time()
    P.save_state(state)
    try:
        P.report("look " + read(P), P.DATA / "content.png")
    except P.NeedsLogin:
        P.report("look: NOT LOGGED IN")
    except P.Warned as w:
        P.STOPPED.write_text(f"TikTok warning: {w}", encoding="utf-8")
        P.report(f"STOPPED FOR GOOD: TikTok says '{w}'")
    except Exception as e:
        P.report(f"look: FAILED {type(e).__name__}: {str(e).splitlines()[0][:200]}")
