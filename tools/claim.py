"""Work claims: stops two chats (laptop, PC, cloud pacer) from doing the same item.

A claim is claims/<slug>.json on origin/main. Taking one is a single git push built
with plumbing (the working tree is never touched), so it is atomic: if two machines
race, only one push lands and the other sees the claim on retry.
A claim goes stale when its owner has not run `beat` for STALE_MIN minutes
(laptop closed, chat stopped); then anyone may take it over.

  python tools/claim.py list                 active + stale claims
  python tools/claim.py next [-n 5]          top open backlog items nobody holds
  python tools/claim.py take <slug> [--note "text"]   exit 0 won, 1 held by someone else
  python tools/claim.py beat <slug>          refresh; exit 2 if you lost it (stop working)
  python tools/claim.py check <slug>         exit 0 if still yours, 2 if not
  python tools/claim.py done <slug>          release
Owner: --who, else $CLAIM_WHO, else "pacer-<run id>" in Actions, else the hostname.
"""
import argparse, json, os, re, socket, subprocess, sys, time
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STALE_MIN = 120
BACKLOG = "docs/backlog.md"


def git(*a, inp=None, env=None, check=True):
    r = subprocess.run(["git", *a], cwd=ROOT, input=inp, capture_output=True, text=True,
                       env={**os.environ, **(env or {})})
    if check and r.returncode:
        raise SystemExit(f"git {' '.join(a)} failed: {r.stderr.strip()[:300]}")
    return r.stdout.strip()


def now():
    return int(time.time())


def stamp(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def who(args):
    if args.who:
        return args.who
    if os.environ.get("CLAIM_WHO"):
        return os.environ["CLAIM_WHO"]
    if os.environ.get("GITHUB_RUN_ID"):
        return "pacer-" + os.environ["GITHUB_RUN_ID"]
    return socket.gethostname()


def slugify(text):
    m = re.search(r"\*\*(.+?)\*\*", text)
    t = (m.group(1) if m else text).lower()
    words = re.sub(r"[^a-z0-9]+", " ", t).split()[:7]
    return "-".join(words)[:60] or "item"


def fetch():
    git("fetch", "-q", "origin", "main")
    return git("rev-parse", "origin/main")


def read_claims(ref):
    out = {}
    names = git("ls-tree", "--name-only", ref, "claims/", check=False).splitlines()
    for n in names:
        if n.endswith(".json"):
            try:
                out[os.path.basename(n)[:-5]] = json.loads(git("show", f"{ref}:{n}"))
            except Exception:
                pass
    return out


def fresh(c):
    return now() - c.get("beat", 0) < STALE_MIN * 60


def commit(base, path, content, msg):
    """New commit on top of base with path set (content) or removed (None); push it. True if pushed."""
    idx = os.path.join(ROOT, ".git", "claim-index")
    env = {"GIT_INDEX_FILE": idx}
    try:
        git("read-tree", base, env=env)
        if content is None:
            git("update-index", "--force-remove", path, env=env)
        else:
            blob = git("hash-object", "-w", "--stdin", inp=content)
            git("update-index", "--add", "--cacheinfo", f"100644,{blob},{path}", env=env)
        tree = git("write-tree", env=env)
    finally:
        if os.path.exists(idx):
            os.remove(idx)
    sha = git("commit-tree", tree, "-p", base, "-m", msg)
    r = subprocess.run(["git", "push", "-q", "origin", f"{sha}:refs/heads/main"], cwd=ROOT,
                       capture_output=True, text=True)
    return r.returncode == 0


def write(slug, me, mode, note=""):
    """mode take/beat/done. Retries when someone else pushed in between."""
    path = f"claims/{slug}.json"
    for _ in range(8):
        base = fetch()
        cur = read_claims(base).get(slug)
        mine = cur and cur.get("who") == me
        if mode == "take" and cur and not mine and fresh(cur):
            print(f"HELD by {cur['who']} since {stamp(cur['since'])}, last beat {stamp(cur['beat'])}: {cur.get('note','')}")
            return 1
        if mode in ("beat", "done") and not mine:
            print(f"LOST: {slug} is " + (f"held by {cur['who']}" if cur else "not claimed") + ". Stop working on it.")
            return 2
        if mode == "done":
            ok = commit(base, path, None, f"claim: done {slug} ({me})")
        else:
            data = {"who": me, "since": cur["since"] if mine else now(), "beat": now(),
                    "note": note or (cur or {}).get("note", "") if mine else note}
            ok = commit(base, path, json.dumps(data, indent=1) + "\n", f"claim: {mode} {slug} ({me})")
        if ok:
            print({"take": "TAKEN", "beat": "BEAT", "done": "RELEASED"}[mode], slug, "by", me)
            return 0
        time.sleep(2)
    print("Could not push after 8 tries (busy repo or no network).")
    return 3


def backlog_open(ref):
    text = git("show", f"{ref}:{BACKLOG}")
    items = []
    for line in text.splitlines():
        if line.startswith("- [ ]") and "in progress" not in line.lower():
            items.append((slugify(line[5:]), line[5:].strip()))
    return items


def main():
    p = argparse.ArgumentParser()
    p.add_argument("cmd", choices=["list", "next", "take", "beat", "check", "done"])
    p.add_argument("slug", nargs="?")
    p.add_argument("--who")
    p.add_argument("--note", default="")
    p.add_argument("-n", type=int, default=5)
    a = p.parse_args()
    me = who(a)
    if a.cmd in ("take", "beat", "check", "done") and not a.slug:
        p.error("slug needed")
    if a.cmd == "list":
        claims = read_claims(fetch())
        if not claims:
            print("No claims.")
        for s, c in sorted(claims.items()):
            state = "ACTIVE" if fresh(c) else "STALE (free to take)"
            print(f"{state:22} {s}  by {c['who']}  beat {stamp(c['beat'])}  {c.get('note','')}")
        return 0
    if a.cmd == "next":
        ref = fetch()
        claims = {s: c for s, c in read_claims(ref).items() if fresh(c) and c.get("who") != me}
        shown = 0
        for slug, text in backlog_open(ref):
            if slug in claims:
                continue
            print(f"{slug}\n    {text[:220]}")
            shown += 1
            if shown >= a.n:
                break
        if not shown:
            print("No unclaimed open backlog items.")
        return 0
    if a.cmd == "check":
        c = read_claims(fetch()).get(a.slug)
        if c and c.get("who") == me:
            print("OK, still yours.")
            return 0
        print(f"LOST: held by {c['who']}" if c else "LOST: not claimed")
        return 2
    return write(a.slug, me, a.cmd, a.note)


if __name__ == "__main__":
    sys.exit(main())
