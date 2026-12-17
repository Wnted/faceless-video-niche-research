"""Send videos to TikTok with the official Content Posting API.

mode "inbox"  (default): video lands in your TikTok inbox/drafts -> open the notification, tap Post.
mode "direct": posts publicly by itself. Only works after TikTok audits the app.

Tokens rotate on every refresh, so they live encrypted in state/tiktok_<account>.enc
(key derived from TIKTOK_CLIENT_SECRET) and the workflow commits the new file.

  python src/tiktok.py auth-url                  -> link to authorize your account
  python src/tiktok.py auth CODE [account]       -> exchange the code, save tokens
  python src/tiktok.py post out/quiz-x.json [account]
"""
import base64, hashlib, json, os, sys
from pathlib import Path
from urllib.parse import urlencode
import requests
from cryptography.fernet import Fernet

ROOT = Path(__file__).resolve().parent.parent
API = "https://open.tiktokapis.com/v2/"
REDIRECT = os.environ.get("TIKTOK_REDIRECT_URI", "https://gist.github.com/Wnted/80e7657e9bca6df7481223b8cf6d6b29")
KEY, SECRET = os.environ.get("TIKTOK_CLIENT_KEY", ""), os.environ.get("TIKTOK_CLIENT_SECRET", "")


def _f():
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(("tt-state:" + SECRET).encode()).digest()))


def _path(acct):
    return ROOT / "state" / f"tiktok_{acct}.enc"


def save(acct, tok):
    _path(acct).write_bytes(_f().encrypt(json.dumps(tok).encode()))


def load(acct):
    return json.loads(_f().decrypt(_path(acct).read_bytes()))


def _token(form):
    r = requests.post(API + "oauth/token/", data={"client_key": KEY, "client_secret": SECRET, **form},
                      headers={"Content-Type": "application/x-www-form-urlencoded"}, timeout=30).json()
    if "access_token" not in r:
        raise SystemExit(f"token error: {r}")
    return r


def auth_url(scopes="user.info.basic,video.upload,video.publish"):
    return "https://www.tiktok.com/v2/auth/authorize/?" + urlencode(
        {"client_key": KEY, "scope": scopes, "response_type": "code", "redirect_uri": REDIRECT, "state": "quiz"})


def access(acct):
    tok = _token({"grant_type": "refresh_token", "refresh_token": load(acct)["refresh_token"]})
    save(acct, tok)  # refresh token rotates: persist the new one
    return tok["access_token"]


def post(meta_path, acct="main"):
    meta = json.loads(Path(meta_path).read_text())
    video = Path(meta_path).with_name(meta["file"]); size = video.stat().st_size
    at = access(acct)
    h = {"Authorization": f"Bearer {at}", "Content-Type": "application/json; charset=UTF-8"}
    src = {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": size, "total_chunk_count": 1}
    if os.environ.get("TIKTOK_MODE", "inbox") == "direct":
        body = {"post_info": {"title": meta["tiktok_caption"][:2200], "privacy_level": os.environ.get("TIKTOK_PRIVACY") or "PUBLIC_TO_EVERYONE",
                              "disable_comment": False, "disable_duet": False, "disable_stitch": False,
                              "is_aigc": True}, "source_info": src}
        url = API + "post/publish/video/init/"
    else:
        body, url = {"source_info": src}, API + "post/publish/inbox/video/init/"
    r = requests.post(url, headers=h, json=body, timeout=30).json()
    if r.get("error", {}).get("code") not in (None, "ok"):
        raise SystemExit(f"init error: {r['error']}")
    up = requests.put(r["data"]["upload_url"], data=video.read_bytes(), timeout=300,
                      headers={"Content-Type": "video/mp4", "Content-Range": f"bytes 0-{size - 1}/{size}"})
    print("upload response:", up.status_code, up.text[:300])
    up.raise_for_status()
    print("tiktok upload ok:", r["data"]["publish_id"], "(check your TikTok inbox)" if "inbox" in url else "")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "auth-url":
        print(auth_url())
    elif cmd == "auth":
        code = sys.argv[2].split("code=")[-1].split("&")[0]  # accepts the full redirect URL too
        from urllib.parse import unquote
        tok = _token({"grant_type": "authorization_code", "code": unquote(code), "redirect_uri": REDIRECT})
        save(sys.argv[3] if len(sys.argv) > 3 else "main", tok); print("saved tokens for", tok.get("open_id", "?"))
    elif cmd == "status":  # python src/tiktok.py status PUBLISH_ID [account]
        at = access(sys.argv[3] if len(sys.argv) > 3 else "main")
        print(requests.post(API + "post/publish/status/fetch/", json={"publish_id": sys.argv[2]}, timeout=30,
                            headers={"Authorization": f"Bearer {at}", "Content-Type": "application/json; charset=UTF-8"}).json())
    elif cmd == "post":
        post(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "main")
