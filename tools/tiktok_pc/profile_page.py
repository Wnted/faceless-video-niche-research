"""Set the TikTok profile picture, name and bio from profile.json, once per version. Called by poster.py after its normal run.
Never touches the username. Reads the profile back afterwards; at most 4 tries per version."""
import json, re, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = json.loads((HERE / "profile.json").read_text(encoding="utf-8"))
FIX = "a"   # raise after a code fix, so a version that failed gets new tries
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
            edit = page.locator('[data-e2e="edit-profile-entrance"]:visible, button:visible:has-text("Edit profile")').first
            P.click(page, edit)
            box = page.locator('[data-e2e="edit-profile-popup"], [role="dialog"], section, form').filter(has=page.locator("textarea")).last
            box.wait_for(timeout=20000)
            user = box.locator('[data-e2e="edit-profile-username-input"] input').or_(box.get_by_placeholder("Username", exact=True))
            handle = user.first.input_value() if user.count() else None

            def photo():
                page.locator('input[type="file"]').first.set_input_files(str(repo / KIT["photo"]))
                ok = page.locator('[data-e2e="edit-profile-avatar-crop-save"]:visible, button:visible:text-is("Apply")').first
                ok.wait_for(timeout=20000)
                time.sleep(2)
                ok.click()
                ok.wait_for(state="hidden", timeout=30000)
                time.sleep(2)

            def name():
                f = name_field(box)
                if f is None:
                    raise RuntimeError("no Name field found")
                if f.input_value() != KIT["name"]:
                    if f.is_disabled():
                        raise RuntimeError("Name is locked for now")
                    fill(page, f, KIT["name"])

            for what, step in (("photo", photo), ("name", name), ("bio", lambda: fill(page, box.locator("textarea").first, KIT["bio"]))):
                try:
                    step()
                    done.append(what)
                except Exception as e:
                    failed.append(f"{what}: {str(e).splitlines()[0][:120]}")
                    P.check(page)
            if handle is not None and user.first.input_value() != handle:
                raise RuntimeError("the username field changed, nothing saved")
            P.check(page)
            save = page.locator('[data-e2e="edit-profile-save"]:visible, button:visible:text-is("Save")').first
            if save.is_enabled():
                save.click()
                time.sleep(2)
                P.press(page.locator(P.MODAL).get_by_role("button", name="Confirm", exact=True))   # the name can only change once a week
            time.sleep(6)
            P.check(page)
            left = describe(page) if failed else ""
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
        done, failed, left = set_profile(P, repo)
        if not failed:
            p["done"] = KIT["version"]
            P.save_state(state)
        P.report(f"profile: {'SET' if not failed else 'PARTLY'} {done} {failed or ''} {left}".strip(), P.DATA / "profile.png")
    except P.NeedsLogin:
        P.report("profile: NOT LOGGED IN")
    except P.Warned as w:
        P.STOPPED.write_text(f"TikTok warning on the profile page: {w}", encoding="utf-8")
        P.report(f"STOPPED FOR GOOD: TikTok says '{w}'")
    except Exception as e:
        P.report(f"profile: FAILED {str(e)[:1900]}")
