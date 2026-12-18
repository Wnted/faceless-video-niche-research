"""Send videos to TikTok with the official Content Posting API.

mode "inbox"  (default): video lands in your TikTok inbox/drafts -> open the notification, tap Post.
mode "direct": posts publicly by itself. Only works after TikTok audits the app.

Tokens rotate on every refresh, so they live encrypted in state/tiktok_<account>.enc
(key derived from TIKTOK_CLIENT_SECRET) and the workflow commits the new file.

  python src/tiktok.py auth-url                  -> link to authorize your account
  python src/tiktok.py auth CODE [account]       -> exchange the code, save tokens
  python src/tiktok.py post out/quiz-x.json [account]
"""
import base64, hashlib, json, os, shutil, subprocess, sys, time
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
    if os.environ.get("TIKTOK_NO_REFRESH"):  # branch test runs: don't rotate main's refresh token
        return load(acct)["access_token"]
    tok = _token({"grant_type": "refresh_token", "refresh_token": load(acct)["refresh_token"]})
    save(acct, tok)  # refresh token rotates: persist the new one
    return tok["access_token"]


def safe_copy(video):
    """TikTok-safe re-encode: our renders are mono 24 kHz AAC at ~230 kb/s video, which TikTok may never finish
    processing. Output: H.264 High 4.1 30 fps ~4 Mb/s bt709, stereo 44.1 kHz AAC 128k, faststart."""
    if os.environ.get("TIKTOK_REENCODE", "1") != "1" or not shutil.which("ffmpeg"):
        return video
    out = video.with_name(video.stem + "_tt.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-c:v", "libx264", "-profile:v", "high", "-level", "4.1",
                    "-pix_fmt", "yuv420p", "-r", "30", "-b:v", "4M", "-maxrate", "6M", "-bufsize", "8M",
                    "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                    "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k", "-movflags", "+faststart", str(out)], check=True)
    return out


def post(meta_path, acct="main"):
    meta = json.loads(Path(meta_path).read_text())
    video = safe_copy(Path(meta_path).with_name(meta["file"])); size = video.stat().st_size
    print("uploading", video.name, size, "bytes")
    at = access(acct)
    h = {"Authorization": f"Bearer {at}", "Content-Type": "application/json; charset=UTF-8"}
    # one chunk up to 64 MB; above that 10 MB chunks, remainder merged into the last one (TikTok media transfer guide)
    cs = size if size <= 64_000_000 else 10_000_000; n = max(1, size // cs)
    src = {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": cs, "total_chunk_count": n}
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
    data = video.read_bytes()
    for i in range(n):
        a = i * cs; b = size if i == n - 1 else a + cs
        up = requests.put(r["data"]["upload_url"], data=data[a:b], timeout=300,
                          headers={"Content-Type": "video/mp4", "Content-Range": f"bytes {a}-{b - 1}/{size}"})
        print(f"chunk {i + 1}/{n}:", up.status_code, up.text[:200])
        up.raise_for_status()
    pid = r["data"]["publish_id"]
    print("tiktok upload ok:", pid, "(check your TikTok inbox)" if "inbox" in url else "")
    wait(at, pid, int(os.environ.get("TIKTOK_WAIT", "180")))


def status(at, pid):
    return requests.post(API + "post/publish/status/fetch/", json={"publish_id": pid}, timeout=30,
                         headers={"Authorization": f"Bearer {at}", "Content-Type": "application/json; charset=UTF-8"}).json()


def wait(at, pid, secs):
    """Poll until TikTok leaves PROCESSING_UPLOAD (or secs run out). Never fails the job: the upload itself worked."""
    end, last = time.time() + secs, None
    while True:
        s = status(at, pid); st = s.get("data", {}).get("status")
        if st != last:
            print(f"status {pid}: {s}"); last = st
        if st not in ("PROCESSING_UPLOAD", "PROCESSING_DOWNLOAD") or time.time() > end:
            return s
        time.sleep(20)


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
        print(status(access(sys.argv[3] if len(sys.argv) > 3 else "main"), sys.argv[2]))
    elif cmd == "post":
        post(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "main")
