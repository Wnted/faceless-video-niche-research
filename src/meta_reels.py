"""Post a finished Short as a Reel to Instagram and a Facebook Page (official Meta Graph API).

No public video URL needed: both platforms take the file bytes through rupload.facebook.com
(the repo is private, so GitHub release URLs are NOT public). See docs/meta.md.

Secrets per channel (CH = QUIZ, FACTS, FACTS_ES, MOTIVATION):
  META_PAGE_TOKEN_<CH>  never-expiring Page token (made from a long-lived user token, see `token`)
  FB_PAGE_ID_<CH>       Facebook Page id      (missing -> Facebook skipped)
  IG_USER_ID_<CH>       Instagram account id  (missing -> Instagram skipped)
The workflows may also pass them as plain META_PAGE_TOKEN / FB_PAGE_ID / IG_USER_ID.

  python src/meta_reels.py post out/facts-x.json facts [ig|fb|both]
  python src/meta_reels.py check facts                       -> token, page and IG account sanity check
  META_APP_ID=.. META_APP_SECRET=.. python src/meta_reels.py token [CH PAGE_ID]
      reads a short-lived user token on stdin, lists your Pages + linked IG accounts (ids only);
      with CH PAGE_ID it stores the 3 secrets for that channel with `gh secret set` (nothing printed).
"""
import json, os, shutil, subprocess, sys, time
from pathlib import Path
import requests

VER = os.environ.get("META_API_VERSION", "v27.0")
G = f"https://graph.facebook.com/{VER}/"
RU = "https://rupload.facebook.com/"
ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "state" / "meta_posted.json"
RES = {"upload_type": "resumable"}  # query param per the resumable-upload docs


def cfg(ch):
    def get(name):
        return os.environ.get(f"{name}_{ch.upper()}") or os.environ.get(name, "")
    return get("META_PAGE_TOKEN"), get("FB_PAGE_ID"), get("IG_USER_ID")


def _j(r):
    try:
        d = r.json()
    except ValueError:
        d = {"raw": r.text[:300]}
    if r.status_code >= 400 or "error" in d:
        raise RuntimeError(f"{r.request.method} {r.url.split('?')[0]} -> {r.status_code} {d.get('error', d)}")
    return d


def prep(video):
    """Reels want AAC 48 kHz stereo + faststart; our renders are 24 kHz. Copy video, re-encode audio only."""
    if not shutil.which("ffmpeg"):
        return video
    dst = video.with_name(video.stem + "_reel.mp4")
    if not dst.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-c:v", "copy", "-c:a", "aac", "-ar", "48000",
                        "-ac", "2", "-b:a", "128k", "-movflags", "+faststart", str(dst)], check=True)
    return dst


def upload(url, tok, video):
    data = video.read_bytes()
    h = {"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(len(data))}
    for i in range(3):
        try:
            return _j(requests.post(url, headers=h, data=data, timeout=600))
        except (RuntimeError, requests.RequestException) as e:
            if i == 2:
                raise
            print("upload retry:", e); time.sleep(10)


def post_ig(tok, ig, video, caption):
    body = {"media_type": "REELS", "caption": caption[:2200], "share_to_feed": "true",
            "access_token": tok}
    if os.environ.get("META_AI_LABEL", "true") == "true":
        body["is_ai_generated"] = "true"
    try:
        c = _j(requests.post(G + f"{ig}/media", params=RES, data=body, timeout=60))
    except RuntimeError as e:
        if "is_ai_generated" not in body:
            raise
        print("retrying container without is_ai_generated:", e)
        body.pop("is_ai_generated"); c = _j(requests.post(G + f"{ig}/media", params=RES, data=body, timeout=60))
    cid = c["id"]
    upload(c.get("uri") or RU + f"ig-api-upload/{VER}/{cid}", tok, video)
    for _ in range(40):  # up to ~10 min
        s = _j(requests.get(G + cid, params={"fields": "status_code,status", "access_token": tok}, timeout=30))
        if s.get("status_code") == "FINISHED":
            break
        if s.get("status_code") in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"IG container {s}")
        time.sleep(15)
    else:
        raise RuntimeError("IG container still processing after 10 min")
    mid = _j(requests.post(G + f"{ig}/media_publish", data={"creation_id": cid, "access_token": tok}, timeout=60))["id"]
    print("instagram reel published:", mid)
    return mid


def post_fb(tok, page, video, caption):
    vid = _j(requests.post(G + f"{page}/video_reels", data={"upload_phase": "start", "access_token": tok}, timeout=60))["video_id"]
    upload(RU + f"video-upload/{VER}/{vid}", tok, video)
    for _ in range(24):  # wait until Meta has the bytes (up to ~4 min)
        st = _j(requests.get(G + vid, params={"fields": "status", "access_token": tok}, timeout=30)).get("status", {})
        if st.get("video_status") in ("error", "expired", "upload_failed"):
            raise RuntimeError(f"FB video {st}")
        if st.get("uploading_phase", {}).get("status") == "complete" or st.get("video_status") in ("ready", "upload_complete"):
            break
        time.sleep(10)
    _j(requests.post(G + f"{page}/video_reels", timeout=60, data={
        "upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED", "description": caption[:2200],
        "access_token": tok}))
    print("facebook reel published:", vid)
    return vid


def post(meta_path, ch, where="both"):
    tok, page, ig = cfg(ch)
    if not tok:
        print(f"meta: no META_PAGE_TOKEN_{ch.upper()}, skipping"); return
    meta = json.loads(Path(meta_path).read_text(encoding="utf-8"))
    video = prep(Path(meta_path).with_name(meta["file"]))
    tag, caption = Path(meta["file"]).stem, meta.get("tiktok_caption") or meta.get("title", "")
    log = json.loads(LOG.read_text()) if LOG.exists() else {}
    done = log.setdefault(tag, {})
    errors = []
    for name, fn, target in (("ig", post_ig, ig), ("fb", post_fb, page)):
        if where not in ("both", name) or not target:
            continue
        if name in done:
            print(f"meta: {tag} already on {name} ({done[name]}), skipping"); continue
        try:
            done[name] = fn(tok, target, video, caption)
        except Exception as e:  # one platform failing must not block the other
            errors.append(f"{name}: {e}"); print("meta error", name, e)
    if done:
        LOG.parent.mkdir(exist_ok=True)
        LOG.write_text(json.dumps(dict(list(log.items())[-300:]), indent=1))
    if errors:
        raise SystemExit("; ".join(errors))


def check(ch):
    tok, page, ig = cfg(ch)
    if not tok:
        raise SystemExit(f"no META_PAGE_TOKEN_{ch.upper()}")
    me = _j(requests.get(G + "me", params={"fields": "id,name", "access_token": tok}, timeout=30))
    print("token belongs to:", me.get("name"), me.get("id"), "(page id matches)" if me.get("id") == page else "")
    if ig:
        u = _j(requests.get(G + ig, params={"fields": "username", "access_token": tok}, timeout=30))
        lim = _j(requests.get(G + f"{ig}/content_publishing_limit", params={"fields": "quota_usage,config", "access_token": tok}, timeout=30))
        print("instagram:", u.get("username"), "publishing limit:", lim.get("data"))


def token(ch=None, page_id=None):
    """Short-lived user token (stdin) -> long-lived user token -> never-expiring Page token."""
    app, sec = os.environ["META_APP_ID"], os.environ["META_APP_SECRET"]
    short = sys.stdin.readline().strip()
    long_ = _j(requests.get(G + "oauth/access_token", timeout=30, params={
        "grant_type": "fb_exchange_token", "client_id": app, "client_secret": sec, "fb_exchange_token": short}))["access_token"]
    pages = _j(requests.get(G + "me/accounts", timeout=30, params={
        "fields": "id,name,access_token,instagram_business_account{id,username}", "access_token": long_}))["data"]
    for p in pages:
        iga = p.get("instagram_business_account") or {}
        print(f"page {p['id']} {p['name']}  ->  instagram {iga.get('id', '(none linked)')} {iga.get('username', '')}")
    if ch and page_id:
        p = next(p for p in pages if p["id"] == page_id)
        gh = shutil.which("gh") or "C:/Program Files/GitHub CLI/gh.exe"
        vals = {"META_PAGE_TOKEN": p["access_token"], "FB_PAGE_ID": p["id"],
                "IG_USER_ID": (p.get("instagram_business_account") or {}).get("id", "")}
        for k, v in vals.items():
            if v:
                subprocess.run([gh, "secret", "set", f"{k}_{ch.upper()}", "-R", "Wnted/faceless-video-niche-research"],
                               input=v.encode(), check=True)
                print("set secret", f"{k}_{ch.upper()}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        raise SystemExit(__doc__)
    if a[0] == "post":
        post(a[1], a[2], a[3] if len(a) > 3 else "both")
    elif a[0] == "check":
        check(a[1])
    elif a[0] == "token":
        token(*a[1:3])
    else:
        raise SystemExit(__doc__)
