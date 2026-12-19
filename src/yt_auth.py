"""YouTube login without Python on your PC (run from GitHub Actions: workflow `youtube-auth`).

1st run (no code): prints a Google sign-in link. Open it, pick the channel, allow.
   Google then sends you to http://localhost/?code=... (the page won't load - that's fine), copy that address.
2nd run (code = that address): stores the refresh token encrypted in state/yt_<channel>.enc.
upload_youtube.py reads it when no YT_REFRESH_TOKEN secret is set.
"""
import base64, hashlib, json, os, sys
from pathlib import Path
from urllib.parse import urlencode, urlparse, parse_qs, unquote
import requests
from cryptography.fernet import Fernet

ROOT = Path(__file__).resolve().parent.parent
REDIRECT = "http://localhost"
SCOPES = ("https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly https://www.googleapis.com/auth/youtube.force-ssl"  # force-ssl: comments + description edits (funnel.py)
          " https://www.googleapis.com/auth/yt-analytics.readonly")  # watch time + YPP hours in report.py (watchtime.py)


def _f(secret):
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(("yt-state:" + secret).encode()).digest()))


def path(channel):
    return ROOT / "state" / f"yt_{channel}.enc"


def load(channel, secret):
    p = path(channel)
    return _f(secret).decrypt(p.read_bytes()).decode() if p.exists() and secret else None


def main(channel, code=""):
    cid, secret = os.environ["YT_CLIENT_ID"], os.environ["YT_CLIENT_SECRET"]
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if not code.strip():
        url = "https://accounts.google.com/o/oauth2/v2/auth?" + urlencode(dict(
            client_id=cid, redirect_uri=REDIRECT, response_type="code", scope=SCOPES,
            access_type="offline", prompt="consent select_account"))
        # GitHub masks the client id (a secret) in logs; fully percent-encode it so the link stays usable
        url = url.replace(urlencode({"client_id": cid}), "client_id=" + "".join("%%%02X" % ord(ch) for ch in cid))
        msg = (f"### Step 1 for channel `{channel}`\n\nOpen this link, choose the **{channel}** YouTube channel, click Allow:\n\n"
               f"{url}\n\nYou land on a page that does not load (http://localhost/...). Copy that whole address and run "
               f"this workflow again with it in the **code** box.")
    else:
        c = code.strip()
        if c.startswith("http"):
            c = parse_qs(urlparse(c).query).get("code", [""])[0]
        r = requests.post("https://oauth2.googleapis.com/token", timeout=30, data=dict(
            code=unquote(c), client_id=cid, client_secret=secret, redirect_uri=REDIRECT, grant_type="authorization_code")).json()
        if "refresh_token" not in r:
            raise SystemExit(f"Google said: {r.get('error')} {r.get('error_description')} - start again with an empty code box.")
        path(channel).write_bytes(_f(secret).encrypt(r["refresh_token"].encode()))
        msg = f"### Done\n\nChannel `{channel}` is connected. Uploads start on the next scheduled run."
    print(msg)
    if summary:
        Path(summary).write_text(msg)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "")
