#!/usr/bin/env python3
"""Once a day: is everything that runs by itself still running? Opens ONE clear GitHub message (an issue) when Jacob or his helper must act, keeps it
up to date, and closes it when all is well again. No AI (.github/workflows/daily-check.yml).

  python src/daily_check.py            -> print what it would say, change nothing
  python src/daily_check.py --post     -> open, update or close the message (needs GITHUB_TOKEN and GITHUB_REPOSITORY)

Looked at: today's TikTok quiz, missed uploads, YouTube logins (from the daily report), workflows whose last run failed, and finished material that runs out.
A part that cannot be checked is reported as a problem too, so silence always means "looked and fine".
"""
import argparse, datetime as dt, json, os, re, sys
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
MARK = "<!-- daily-check -->"
TITLE = "Something needs you: video channels"
REPO = os.environ.get("GITHUB_REPOSITORY", "Wnted/faceless-video-niche-research")
API = f"https://api.github.com/repos/{REPO}"
WARN_DAYS = 14            # say it when a series has material for fewer days than this
QUIZ_READY_H = 18         # today's TikTok quiz must be there from this hour (UTC)
REPORT_MAX_H = 40         # the daily report may be this old
CLAUDE_END = dt.date(2027, 1, 14)   # these only ever helped Claude: after this day their red runs mean nothing
CLAUDE_ONLY = {"writer", "claude-pacer", "money-research"}


def api(method, path, **kw):
    r = requests.request(method, path if path.startswith("http") else API + path, timeout=30,
                         headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json"} if os.environ.get("GITHUB_TOKEN") else {}, **kw)
    r.raise_for_status(); return r.json() if r.content else None


# Each check gives [(short key, what is wrong, what to do)]. The key stays the same while the same thing is wrong: a new key = a new notification.
def tiktok(now, info=None):
    if info is None: info = requests.get(f"https://github.com/{REPO}/releases/download/tiktok-today/info.json", timeout=30).json()
    need = (now - dt.timedelta(hours=QUIZ_READY_H)).date()
    if dt.date.fromisoformat(info["day"]) >= need: return []
    return [("tiktok", f"The TikTok quiz page still shows the video of {info['day']}.", "Start the workflow **tiktok-daily** again (button \"Run workflow\"). Red again: use the repair message below.")]


def missed(now, lines=None):
    if lines is None: import health; lines = health.missed_lines(now)
    kinds = {}
    for l in lines:
        m = re.search(r"MISSED (\S+(?: Short)?) of (.+? UTC)", l)
        if m: kinds.setdefault(m[1], []).append(m[2])
        elif "MISSED" in l: raise ValueError(f"cannot read this line: {l[:100]}")
    # one missed video is caught up or skipped by itself; two of the same kind mean that something is broken
    return [(f"missed {k}", f"{len(t)} uploads of {k} did not happen: {', '.join(t)}.", "Open the newest run of that program on the Actions page. Red: use the repair message below.") for k, t in kinds.items() if len(t) > 1]


def logins(now, text=None):
    if text is None: text = (ROOT / "state/report.md").read_text(encoding="utf-8")
    out = []; m = re.search(r"\d{4}-\d\d-\d\d[ T]\d\d:\d\d", text)
    if not m: out.append(("report", "The daily report has no date, so I cannot see how old it is.", "Use the repair message below."))
    elif now - dt.datetime.fromisoformat(m[0].replace(" ", "T")).replace(tzinfo=dt.timezone.utc) > dt.timedelta(hours=REPORT_MAX_H):
        out.append(("report", f"The daily report is from {m[0]} and was not made again.", "Start the workflow **report** (button \"Run workflow\")."))
    seen = re.findall(r"^- (?:\*\*)?YouTube login of (\w+)(.*)$", text, re.M)
    for ch, rest in seen:
        if "is DEAD" in rest: out.append((f"login {ch}", f"YouTube no longer accepts the login of the {ch} channel. Nothing is uploaded there.", "Renew the login: manual \"Run without Claude\", part \"YouTube login\"."))
        elif " ends in " in rest: out.append((f"login {ch}", f"The YouTube login of the {ch} channel{rest.split(':')[0]}.", "Renew it before then: manual \"Run without Claude\", part \"YouTube login\"."))
    for ch in {"quiz", "facts"} - {c for c, _ in seen}: out.append((f"login {ch}", f"The daily report says nothing about the YouTube login of the {ch} channel.", "Look at state/report.md, part Health."))
    return out


def red_runs(now, runs=None):
    """Workflows on main whose newest finished run failed. A later good run clears it. Test runs after a push do not count."""
    if runs is None:
        runs, since = [], (now - dt.timedelta(days=8)).strftime("%Y-%m-%dT%H:%M:%SZ")
        for status in ("failure", "timed_out", "startup_failure"):
            runs += api("GET", "/actions/runs", params={"per_page": 100, "branch": "main", "status": status, "created": f">={since}"})["workflow_runs"]
        ids = {r["workflow_id"] for r in runs}; runs = []
        for i in ids: runs += [r for r in api("GET", f"/actions/workflows/{i}/runs", params={"per_page": 20, "branch": "main"})["workflow_runs"]]
    out, done = [], set()
    for r in sorted(runs, key=lambda r: r["created_at"], reverse=True):
        if r["name"] in done or r["event"] == "push" or r["status"] != "completed" or r["conclusion"] in ("cancelled", "skipped", "neutral", None): continue
        done.add(r["name"])
        if r["conclusion"] == "success" or (r["name"] in CLAUDE_ONLY and now.date() >= CLAUDE_END): continue
        out.append((f"red {r['name']}", f"The program **{r['name']}** failed on {r['created_at'][:10]}: {r['html_url']}", "Open the link, press \"Re-run failed jobs\". Red again: use the repair message below."))
    return out


def material(now, rows=None):
    if rows is None: import stock; rows = stock.table(now)
    out = []
    for r in rows:
        if "error" in r: out.append((f"stock {r['name']}", f"The finished material of \"{r['name']}\" could not be counted: {r['error']}", "Use the repair message below."))
        elif r["days"] < WARN_DAYS: out.append((f"stock {r['name']}", f"\"{r['name']}\" runs out on {r['empty']} ({r['pieces']} left).", "Make new ones (manual \"Run without Claude\", part \"New scripts\") or let the series stop. The other series go on."))
    return out


CHECKS = [("TikTok quiz", tiktok), ("uploads", missed), ("YouTube logins", logins), ("programs", red_runs), ("material", material)]


def look(now, checks=CHECKS):
    out = []
    for name, fn in checks:
        try: out += fn(now)
        except Exception as e: out.append((f"check {name}", f"The check of \"{name}\" itself did not work: {type(e).__name__}: {str(e)[:200]}", "Look again tomorrow. Still here: use the repair message below."))
    return out


def body(found, now):
    lines = [MARK, f"<!-- keys:{json.dumps(sorted(k for k, _, _ in found))} -->", f"Looked at {now:%d %B %Y, %H:%M} UTC. This message changes by itself and closes when everything is fine again.", ""]
    for n, (_, what, do) in enumerate(found, 1): lines += [f"### {n}. {what}", f"**What to do:** {do}", ""]
    lines += ["### Repair message for OpenCode", "Copy this into OpenCode when the steps above did not help:", "```",
              f"Read AGENTS.md and \"Faceless Video Business/Run without Claude.md\" in the vault. In the GitHub repository {REPO} this is wrong:"]
    lines += [f"{n}. {re.sub(r'[*]{2}', '', what)}" for n, (_, what, _) in enumerate(found, 1)]
    lines += ["Find the cause in the log of the last run, repair only that, run the tests of the files you changed, and tell me in plain words what it was. Do not delete anything and do not upload anything by hand.", "```", "", f"Workflows: https://github.com/{REPO}/actions"]
    return "\n".join(lines)


def keys_of(text):
    m = re.search(r"<!-- keys:(\[.*?\]) -->", text or ""); return set(json.loads(m[1])) if m else set()


def post(found, now, api=api):
    """One open message at most. A comment (= a notification) only when something NEW is wrong; the same faults only refresh the text."""
    mine = [i for i in api("GET", "/issues", params={"state": "open", "per_page": 100}) if MARK in (i.get("body") or "") and "pull_request" not in i and i["user"]["login"] == "github-actions[bot]"]
    if not found:
        for i in mine:
            api("POST", f"/issues/{i['number']}/comments", json={"body": f"All fine again on {now:%d %B %Y}. Nothing to do."})
            api("PATCH", f"/issues/{i['number']}", json={"state": "closed"})
        return "closed" if mine else "fine"
    text, owner = body(found, now), REPO.split("/")[0]
    if not mine: api("POST", "/issues", json={"title": TITLE, "body": text + f"\n\n@{owner}"}); return "opened"
    old = keys_of(mine[0]["body"]); new = [f for f in found if f[0] not in old]
    api("PATCH", f"/issues/{mine[0]['number']}", json={"body": text + f"\n\n@{owner}"})
    if new: api("POST", f"/issues/{mine[0]['number']}/comments", json={"body": "New today:\n" + "\n".join(f"- {w} **What to do:** {d}" for _, w, d in new)}); return "commented"
    return "updated"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--post", action="store_true"); a = ap.parse_args()
    now = dt.datetime.now(dt.timezone.utc); found = look(now)
    print(body(found, now) if found else "All fine: TikTok quiz, uploads, logins, programs and material.")
    if a.post: print("message:", post(found, now))


if __name__ == "__main__": main()
