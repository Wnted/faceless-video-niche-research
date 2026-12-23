"""Set the TikTok profile picture, name and bio from profile.json, once per version. Called by poster.py after its normal run.
Never touches the username. Reads the profile back afterwards; at most 4 tries per version."""
import json, re, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = json.loads((HERE / "profile.json").read_text(encoding="utf-8"))
FIX = "b"   # raise after a code fix, so a version that failed gets new tries
WAIT_ON, WAIT_SAVED = 15, 60   # seconds for the Save button to turn on, and for the box to close after it
flat = lambda s: re.sub(r"\s+", " ", (s or "").replace("\ufe0f", "")).strip()


def due(state):
    p = state.get("profile", {})
    return p.get("done") != KIT["version"] and p.get("tries", {}).get(f"{KIT['version']}{FIX}", 0) < 4


def describe(page):
    """What the page looks like, for the next fix: short texts and field names only."""
    js = """() => [...document.querySelectorAll('input,textarea,button,[data-e2e*="edit-profile"]')].filter(e => e.offsetParent || e.type == 'file')
      .map(e => [e.tagName.toLowerCase(), e.type || '', e.getAttribute('data-e2e') || '', e.placeholder || '', (e.innerText || '').trim().slice(0, 18)].join('|')).slice(0, 45)"""
    try:
        return f"{page.url.split('?')[0]} {page.evaluate(js)}"[:1500]
    except Exception as e:
        return type(e).__name__


def fill(page, loc, text):
    loc.click(timeout=8000)
    page.keyboard.press("Control+A")
    page.keyboard.press("Backspace")
    loc.fill(text)
    time.sleep(0.5)
    if flat(loc.input_value()) != flat(text):
        raise RuntimeError(f"field kept {loc.input_value()[:40]!r}")


def shown(page):
    """(name, bio, picture address) as the public profile shows them."""
    get = lambda s: next((t for t in page.locator(s).all_inner_texts() if t.strip()), "")
    pic = page.locator('[data-e2e="user-avatar"] img, [data-e2e="user-page"] img[src*="avt"], main img[src*="avt"]')
    src = pic.first.get_attribute("src") if pic.count() else ""
    return get('[data-e2e="user-subtitle"], [data-e2e="user-title"]'), get('[data-e2e="user-bio"]'), (src or "").split("?")[0]


def name_field(box):
    """The Name input, never the Username one: by its own label or placeholder, else None."""
    for loc in (box.locator('[data-e2e="edit-profile-name-input"] input'), box.get_by_placeholder("Name", exact=True)):
        if loc.count() and loc.first.is_visible():
            return loc.first
    return None


def save_box(P, page, box):
    """Press Save and wait until the edit box closes. A box that stays open means TikTok did not save: say what it shows."""
    save = page.locator('[data-e2e="edit-profile-save"]:visible, button:visible:text-is("Save")').first
    end = time.time() + WAIT_ON
    while not save.is_enabled() and time.time() < end:   # still off = nothing changed, or the page refuses the value
        time.sleep(1)
    if not save.is_enabled():
        raise RuntimeError(f"Save stays off | {flat(box.inner_text())[:300]}")
    save.click()
    seen, end = [], time.time() + WAIT_SAVED
    while time.time() < end:
        P.press(page.locator(P.MODAL).get_by_role("button", name="Confirm", exact=True))   # the name can only change once a week
        if not box.is_visible():
            time.sleep(3)
            return
        for t in page.locator('[role="alert"], [class*="oast"], [class*="otice"], [class*="rror"]').all_inner_texts():
            if flat(t) and flat(t) not in seen:
                seen.append(flat(t)[:120])
        P.check(page)
        time.sleep(1)
    raise RuntimeError(f"Save pressed but the box stayed open | messages {seen[:5]} | {flat(box.inner_text())[:300]}")


def set_profile(P, repo):
    from playwright.sync_api import sync_playwright
    done, failed = [], []
    url = f"{P.BASE}/@{KIT['handle']}?lang=en"
    with sync_playwright() as pw:
        ctx, page = P.open_browser(pw)
        try:
            page.goto(url, timeout=90000, wait_until="domcontentloaded")
            time.sleep(6)
            P.check(page)
            before = shown(page)

            def text_of(box, what):
                """The text of the name/username field: an input in some layouts, a plain box in others."""
                f = box.locator(f'[data-e2e="edit-profile-{what}-input"] input').or_(box.get_by_placeholder(what.capitalize(), exact=True))
                if f.count():
                    return f.first.input_value()
                d = box.locator(f'[data-e2e="edit-profile-{what}-input"]')
                return d.first.inner_text().strip().split("\n")[0].strip() if d.count() else None

            def photo(box):
                page.locator('input[type="file"]').first.set_input_files(str(repo / KIT["photo"]))
                ok = page.locator('[data-e2e="edit-profile-avatar-crop-save"]:visible, button:visible:text-is("Apply")').first
                ok.wait_for(timeout=20000)
                time.sleep(2)
                ok.click()
                ok.wait_for(state="hidden", timeout=30000)
                time.sleep(3)

            def name(box):
                if text_of(box, "name") == KIT["name"]:
                    return "same"
                f = name_field(box)
                if f is None:
                    raise RuntimeError("no Name field found")
                if f.is_disabled():
                    raise RuntimeError("Name is locked for now")
                fill(page, f, KIT["name"])

            def bio(box):
                f = box.locator("textarea").first
                if flat(f.input_value()) == flat(KIT["bio"]):
                    return "same"
                fill(page, f, KIT["bio"])

            left = ""
            for what, step in (("photo", photo), ("name", name), ("bio", bio)):   # each one is saved on its own, so one refusal blocks nothing else
                try:
                    edit = page.locator('[data-e2e="edit-profile-entrance"]:visible, button:visible:has-text("Edit profile")').first
                    P.click(page, edit)
                    box = page.locator('[data-e2e="edit-profile-popup"], [role="dialog"], section, form').filter(has=page.locator("textarea")).last
                    box.wait_for(timeout=20000)
                    time.sleep(1)
                    handle = text_of(box, "username")
                    same = step(box) == "same"   # already right: nothing to save, the reload below closes the box
                    if text_of(box, "username") != handle:
                        raise RuntimeError("the username field changed, nothing saved")
                    P.check(page)
                    if not same:
                        save_box(P, page, box)
                    done.append(what)
                except (P.NeedsLogin, P.Warned):
                    raise
                except Exception as e:
                    failed.append(f"{what}: {str(e).splitlines()[0][:400]}")
                    P.check(page)
                    if not left:
                        left = describe(page)
                        try:
                            page.screenshot(path=str(P.DATA / "profile-box.png"))
                        except Exception:
                            pass
                page.goto(url, timeout=90000, wait_until="domcontentloaded")
                time.sleep(6)
                P.check(page)
            after = shown(page)
            if "photo" in done and after[2] and after[2] == before[2]:
                done[done.index("photo")] = "photo (address unchanged, look at the picture)"
            if "bio" in done and flat(after[1]) != flat(KIT["bio"]):
                done.remove("bio"); failed.append(f"bio: shows {flat(after[1])[:90]!r}")
            if "name" in done and KIT["name"] not in (after[0], *page.locator("h1, h2").all_inner_texts()):
                done.remove("name"); failed.append(f"name: shows {after[0][:40]!r}")
            try:   # a picture of the top of the public profile, to see how it looks
                page.screenshot(path=str(P.DATA / "profile.png"))
            except Exception:
                pass
            return done, failed, left
        except (P.NeedsLogin, P.Warned):
            raise
        except Exception as e:
            raise RuntimeError(f"{type(e).__name__}: {str(e).splitlines()[0][:160]} | box '{P.modal_text(page)}' | {describe(page)}")
        finally:
            ctx.close()


def run(P, repo):
    """P is the poster module. Never raises."""
    state = P.load_state()
    if P.STOPPED.exists() or not state or not due(state):
        return
    p = state.setdefault("profile", {})
    k = f"{KIT['version']}{FIX}"
    p.setdefault("tries", {})[k] = p.get("tries", {}).get(k, 0) + 1
    P.save_state(state)
    try:
        (P.DATA / "profile-box.png").unlink(missing_ok=True)
        done, failed, left = set_profile(P, repo)
        if not failed:
            p["done"] = KIT["version"]
            P.save_state(state)
        P.report(f"profile: {'SET' if not failed else 'PARTLY'} {done} {failed or ''} {left}".strip(), P.DATA / "profile.png")
        if (P.DATA / "profile-box.png").exists():
            P.report("profile: picture of the edit box that did not save", P.DATA / "profile-box.png")
    except P.NeedsLogin:
        P.report("profile: NOT LOGGED IN")
    except P.Warned as w:
        P.STOPPED.write_text(f"TikTok warning on the profile page: {w}", encoding="utf-8")
        P.report(f"STOPPED FOR GOOD: TikTok says '{w}'")
    except Exception as e:
        P.report(f"profile: FAILED {str(e)[:1900]}")
