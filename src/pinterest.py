"""Post the newest finished Short of each channel to Pinterest as a video pin (API v5).

Pins keep a clickable link (Amazon affiliate or the link-in-bio site) and get found through
Pinterest search for months, unlike Shorts. Docs + setup: docs/pinterest.md.

Login, either:
  * PINTEREST_TOKEN            access token (30 days) from the app page, quickest start, or
  * state/pinterest.enc        refresh token saved by `auth CODE` (encrypted with PINTEREST_APP_SECRET);
                               refreshed automatically, the workflow commits the rotated file.
Boards: PINTEREST_BOARD_<CH> = board id, or a board name (found or created).
Link:   PINTEREST_LINK_<CH> > LINK_IN_BIO_URL > first URL in AFFILIATE_<CH>.

  python src/pinterest.py auth-url               -> link to authorize the Pinterest account
  python src/pinterest.py auth CODE              -> exchange the code, save state/pinterest.enc
  python src/pinterest.py boards                 -> list board ids
  python src/pinterest.py post-all [--dry-run]   -> one new pin per channel that has a board
  python src/pinterest.py post CH [TAG] [--dry-run]
"""
import base64, hashlib, json, os, re, subprocess, sys, tempfile, time
from pathlib import Path
from urllib.parse import urlencode
import requests

ROOT = Path(__file__).resolve().parent.parent
API = os.environ.get("PINTEREST_API", "https://api.pinterest.com/v5/")
REDIRECT = os.environ.get("PINTEREST_REDIRECT_URI", "https://gist.github.com/Wnted/80e7657e9bca6df7481223b8cf6d6b29")
SCOPES = "boards:read,boards:write,pins:read,pins:write,user_accounts:read"
REPO = os.environ.get("GITHUB_REPOSITORY", "Wnted/faceless-video-niche-research")
POSTED = ROOT / "state" / "pinterest_posted.json"
ENC = ROOT / "state" / "pinterest.enc"
TAG_RE = re.compile(r"^(quiz|facts|facts_es|motivation)-\d{8}-\d{4}$")

# channel -> (secret suffixes for the board, default hashtags, blurb, affiliate disclosure)
CHANNELS = {
    "facts": (["FACTS"], "#facts #didyouknow #funfacts #trivia #sciencefacts",
              "Did you know? A new mind-blowing fact every day.",
              "Affiliate link: as an Amazon Associate I earn from qualifying purchases."),
    "facts_es": (["FACTS_ES"], "#datoscuriosos #sabiasque #curiosidades",
                 "¿Sabías que? Un dato curioso nuevo cada día.",
                 "Enlace de afiliado: como Asociado de Amazon gano con compras que cumplan los requisitos."),
    "motivation": (["MOTIVATION", "STOIC"], "#stoicism #stoicquotes #motivation #discipline #mindset #selfimprovement",
                   "Daily stoic wisdom from Marcus Aurelius, Seneca and Epictetus.",
                   "Affiliate link: as an Amazon Associate I earn from qualifying purchases."),
    "quiz": (["QUIZ"], "#quiz #trivia #brainteaser #generalknowledge",
             "Test yourself: a new quick quiz every day.",
             "Affiliate link: as an Amazon Associate I earn from qualifying purchases."),
}


def env(name):
    return (os.environ.get(name) or "").strip()


# ---------- auth ----------
def _fernet():
    from cryptography.fernet import Fernet
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(("pin-state:" + env("PINTEREST_APP_SECRET")).encode()).digest()))


def _token_call(form):
    auth = base64.b64encode(f"{env('PINTEREST_APP_ID')}:{env('PINTEREST_APP_SECRET')}".encode()).decode()
    r = requests.post(API + "oauth/token", data=form, timeout=30,
                      headers={"Authorization": f"Basic {auth}", "Content-Type": "application/x-www-form-urlencoded"})
    j = r.json() if r.content else {}
    if "access_token" not in j:
        raise SystemExit(f"pinterest token error {r.status_code}: {j.get('message') or j}")
    return j


def _save(j, old=None):
    tok = {"access_token": j["access_token"], "expires_at": time.time() + int(j.get("expires_in", 2592000)),
           "refresh_token": j.get("refresh_token") or (old or {}).get("refresh_token"),
           "refresh_expires_at": time.time() + int(j["refresh_token_expires_in"]) if j.get("refresh_token_expires_in")
           else (old or {}).get("refresh_expires_at")}
    ENC.write_bytes(_fernet().encrypt(json.dumps(tok).encode()))
    return tok


def access_token():
    """Saved refresh login first (self-renewing), then the static PINTEREST_TOKEN secret."""
    if ENC.exists() and env("PINTEREST_APP_ID") and env("PINTEREST_APP_SECRET"):
        tok = json.loads(_fernet().decrypt(ENC.read_bytes()))
        if tok["expires_at"] - time.time() > 5 * 86400:
            return tok["access_token"]
        # refresh tokens rotate: persist the new one (workflow commits state/)
        tok = _save(_token_call({"grant_type": "refresh_token", "refresh_token": tok["refresh_token"],
                                 "continuous_refresh": "true"}), tok)
        left = (tok.get("refresh_expires_at") or 0) - time.time()
        if tok.get("refresh_expires_at") and left < 10 * 86400:
            print(f"::warning::Pinterest login expires in {left / 86400:.0f} days: run pinterest-post with auth_code again")
        return tok["access_token"]
    return env("PINTEREST_TOKEN")


def auth_url():
    return "https://www.pinterest.com/oauth/?" + urlencode(
        {"client_id": env("PINTEREST_APP_ID"), "redirect_uri": REDIRECT, "response_type": "code",
         "scope": SCOPES, "state": "fvn"})


# ---------- Pinterest API ----------
class TrialOnly(Exception):
    pass


def call(method, path, token, **kw):
    r = requests.request(method, API + path, headers={"Authorization": f"Bearer {token}"}, timeout=60, **kw)
    j = r.json() if r.content else {}
    if r.status_code >= 400:
        msg = str(j.get("message") or j)
        if j.get("code") == 29 or "trial" in msg.lower() or "sandbox" in msg.lower():
            raise TrialOnly(msg)
        raise SystemExit(f"pinterest {method} {path} -> {r.status_code}: {msg[:400]}")
    return j


def boards(token):
    out, bookmark = [], None
    while True:
        j = call("GET", "boards", token, params={"page_size": 100, **({"bookmark": bookmark} if bookmark else {})})
        out += j.get("items", [])
        bookmark = j.get("bookmark")
        if not bookmark:
            return out


def board_id(value, token, dry):
    if value.isdigit():
        return value
    for b in boards(token) if token else []:
        if b["name"].strip().lower() == value.lower():
            return b["id"]
    if dry:
        return f"(new board '{value}')"
    return call("POST", "boards", token, json={"name": value[:50], "privacy": "PUBLIC"})["id"]


def upload_video(path, token):
    reg = call("POST", "media", token, json={"media_type": "video"})
    with open(path, "rb") as fh:  # S3 form upload: every upload_parameter is a form field, file goes last
        up = requests.post(reg["upload_url"], data=reg["upload_parameters"],
                           files={"file": (Path(path).name, fh, "video/mp4")}, timeout=600)
    if up.status_code >= 300:
        raise SystemExit(f"pinterest video upload failed {up.status_code}: {up.text[:300]}")
    for _ in range(60):  # ~10 minutes
        st = call("GET", f"media/{reg['media_id']}", token).get("status")
        if st == "succeeded":
            return reg["media_id"]
        if st == "failed":
            raise SystemExit("pinterest rejected the video (media status failed)")
        time.sleep(10)
    raise SystemExit("pinterest video still processing after 10 minutes")


# ---------- releases (videos made by the produce-* workflows) ----------
def gh(path, **kw):
    h = {"Accept": "application/vnd.github+json"}
    if env("GH_TOKEN") or env("GITHUB_TOKEN"):
        h["Authorization"] = f"Bearer {env('GH_TOKEN') or env('GITHUB_TOKEN')}"
    h.update(kw.pop("headers", {}))
    r = requests.get(f"https://api.github.com/repos/{REPO}/{path}", headers=h, timeout=120, **kw)
    r.raise_for_status()
    return r


def releases(ch):
    rel = [r for r in gh("releases", params={"per_page": 100}).json()
           if TAG_RE.match(r["tag_name"]) and r["tag_name"].rsplit("-", 2)[0] == ch]
    return sorted(rel, key=lambda r: r["tag_name"], reverse=True)


def download(rel, dest):
    a = next((a for a in rel["assets"] if a["name"].endswith(".mp4")), None)
    if not a:
        raise SystemExit(f"{rel['tag_name']}: no mp4 asset")
    r = gh(f"releases/assets/{a['id']}", headers={"Accept": "application/octet-stream"}, stream=True)
    p = Path(dest) / a["name"]
    with open(p, "wb") as f:
        for chunk in r.iter_content(1 << 20):
            f.write(chunk)
    return p


# ---------- pin text ----------
def link_for(ch):
    up = ch.upper()
    for v in (env(f"PINTEREST_LINK_{up}"), env("LINK_IN_BIO_URL")):
        if v:
            return v
    m = re.search(r"https?://\S+", env(f"AFFILIATE_{up}").replace("\\n", "\n"))
    return m.group(0) if m else ""


def pin_text(ch, rel):
    _, tags, blurb, disclosure = CHANNELS[ch]
    name = rel.get("name") or rel["tag_name"]
    clean = re.sub(r"#\w+", "", name)
    clean = re.sub(r"\(Ep \d+\)|[\U0001F300-\U0001FAFF☀-➿]", "", clean)
    clean = re.sub(r"\s+", " ", clean).strip(" |-")
    clean = re.sub(r"\s*\|\s*", ": ", re.sub(r"([?!.])\s*\|\s*", r"\1 ", clean)) or name
    found = re.findall(r"#\w+", (rel.get("body") or "") + " " + name)
    extra = [t for t in dict.fromkeys(found) if t.lower() not in ("#shorts", "#fyp") and t not in tags]
    link = link_for(ch)
    desc = f"{clean}{'' if clean[-1] in '.?!' else '.'} {blurb}\n\n{tags} {' '.join(extra)}".strip()
    if "amazon." in link or "amzn." in link:
        desc += f"\n\n{disclosure}"
    return {"title": clean[:100], "description": desc[:800], "link": link[:2048], "alt_text": clean[:500]}


# ---------- posting ----------
def load_posted():
    return json.loads(POSTED.read_text()) if POSTED.exists() else {}


def post(ch, token, board, tag=None, dry=False):
    posted = load_posted()
    done = set(posted.get(ch, []))
    rels = releases(ch)
    rel = next((r for r in rels if r["tag_name"] == tag), None) if tag else next(
        (r for r in rels if r["tag_name"] not in done), None)
    if not rel:
        print(f"{ch}: nothing new to pin")
        return
    body = pin_text(ch, rel)
    if dry:
        print(f"{ch}: would pin {rel['tag_name']} to board {board_id(board, token, True)}\n"
              + json.dumps(body, indent=2, ensure_ascii=False))
        return
    bid = board_id(board, token, False)
    with tempfile.TemporaryDirectory() as d:
        mid = upload_video(download(rel, d), token)
    pin = call("POST", "pins", token, json={**body, "board_id": bid, "media_source": {
        "source_type": "video_id", "media_id": mid, "cover_image_key_frame_time": 1}})
    print(f"{ch}: pinned {rel['tag_name']} -> https://www.pinterest.com/pin/{pin['id']}/")
    posted.setdefault(ch, []).append(rel["tag_name"])
    posted[ch] = posted[ch][-200:]
    POSTED.write_text(json.dumps(posted, indent=1) + "\n")


def board_for(ch):
    return next((env(f"PINTEREST_BOARD_{s}") for s in CHANNELS[ch][0] if env(f"PINTEREST_BOARD_{s}")), "")


def main(argv):
    dry = "--dry-run" in argv
    argv = [a for a in argv if a != "--dry-run"]
    cmd = argv[0] if argv else "post-all"
    if cmd == "auth-url":
        print(auth_url())
        return 0
    if cmd == "auth":
        _save(_token_call({"grant_type": "authorization_code", "code": argv[1], "redirect_uri": REDIRECT,
                           "continuous_refresh": "true"}))
        print("pinterest login saved to state/pinterest.enc")
        return 0
    token = access_token()
    if not token and not dry:
        print("::notice::Pinterest not set up (no PINTEREST_TOKEN or state/pinterest.enc): skipping")
        return 0
    if cmd == "boards":
        for b in boards(token):
            print(b["id"], b["name"], b.get("privacy", ""))
        return 0
    chans = [argv[1]] if cmd == "post" else list(CHANNELS)
    tag = argv[2] if cmd == "post" and len(argv) > 2 else None
    for ch in chans:
        board = board_for(ch)
        if not board:
            print(f"{ch}: no PINTEREST_BOARD_{CHANNELS[ch][0][0]}: skipping")
            continue
        try:
            post(ch, token, board, tag, dry)
        except TrialOnly as e:
            print(f"::warning::Pinterest app is on Trial access, pins can't go live yet ({e}). "
                  "Request Standard access, see docs/pinterest.md")
            return 0
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
