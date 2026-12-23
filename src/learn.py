"""Learning loop: real YouTube views -> Thompson-sampling weights for each creative choice.

state/videos.json  : [{id, published, arms:{category,hook,voice,theme,thumb_style}}]  (written by upload_youtube.py)
state/weights.json : {dimension: {option: [n, mean_log_views, var]}}       (written here, read by choose())
"""
import datetime as dt, json, math, os, random, re
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
CHANNELS = ["quiz", "facts", "motivation", "facts_es", "facts_pt", "facts_fr", "facts_de", "facts_hi", "motivation_es", "quiz_es", "facts_ja", "motivation_pt", "facts_psych", "quiz_pt"]
# long-form lives in state/videos_<ch>_long.json: score it too, so its arms (thumb_style, lq_len, lf_len, format) learn
LONG = ["quiz_long", "facts_long"]


def sp(name, channel="quiz"):
    """state file for a channel; the quiz channel keeps the original names."""
    return ROOT / "state" / (f"{name}.json" if channel == "quiz" else f"{name}_{channel}.json")


VIDS, WEIGHTS = sp("videos"), sp("weights")
MIN_AGE_H, EXPLORE = 48, 0.15  # long-form judged after 48 h (see min_age_h); 15% pure exploration
SHORT_AGE_H = 24  # Shorts are judged at 24 h: the Shorts feed decides by then, and the bandit learns twice as fast
CAPTURE_MAX_H = 54  # views_24h is only taken from a first sighting in [24, 54) h (daily learn run + cron slack); older = no backfill
DUD_VIEWS, DUD_SHARE = 20, 3  # a Short under 20 views at ripeness is a dud; duds count for an option only once 3+ share it
PRIOR_N = 4  # a dim prior steers picks until every prior option has this many ripe samples
# quiz "format" prior: shares until every option has PRIOR_N ripe samples.
# 2026-12-23: engaged share of views emoji 45-55% (n=4), flags 21-42% (n=4): a direction, not proof.
FORMAT_PRIOR = {"emoji": 0.65, "worksheet": 0.60, "listfill": 0.45, "flags": 0.25}
# quiz channel "format" arm: untested formats get 2 tries each first, then Thompson sampling + EXPLORE
QUIZ_FORMATS = ["flags", "emoji", "fakeflag", "listfill", "worksheet", "clues", "findit"]
# Retired 2026-12-23, never offered to the loop, so exploration cannot pick them either: trivia averaged 529 views (n=5)
# against 982-1,168 for the other formats. They still render with make_video --format (smoke test, quiz_es / quiz_pt).
RETIRED_FORMATS = ["trivia", "thisorthat", "genius"]
# Cosmetic arms are frozen at today's defaults (2026-12-23): ~2 Shorts a day cannot measure them, they only add noise to
# format, voice and hook. choose() returns the frozen value whenever such an arm is offered; delete a line to test it again.
# theme and slot have no draw today (look = render.FORMAT_THEME, slot = the cron), so "" only documents the freeze.
# end_cta stays off because the same file is posted publicly on TikTok, where "quizzes on our channel" is wrong.
FROZEN = {"theme": "", "slot": "", "title_bar": "hook_card", "cap_size": "big", "music": "bed", "end_cta": "off"}
# quiz A/B arms (docs/quiz-design.md section 4), replacing the old voice x7 / theme x6 / title_bar x3 arms.
# Old weights for removed options stay in weights.json and are simply never offered again.
QUIZ_ARMS = {"voice": ["af_bella", "af_heart"],                   # house voice vs challenger (no-voice arm dropped 2026-12-23)
             "count": ["4", "6"],                                 # rounds per Short
             "music": ["bed", "none"],                            # frozen at bed (FROZEN)
             "hook_style": ["question_first", "challenge"]}       # Q1 is the hook vs spoken "Can you get all 5?"
QUIZ_DEFAULTS = {"voice": "af_bella", "count": "4", "music": "bed", "hook_style": "challenge"}
# Content tests (research/report-2026-12-22.md): one at a time, in this order. Each gets `share` of the quiz Shorts until `n`
# were made, then the next one starts and it competes like any other pack / format. Judge it then. At 2 Shorts a day three tests
# at once took a month each. A test with "only" runs next to them with its own share. The upload carries arms["test"], so
# weights.json scores it.
TESTS = {"bible_theme": dict(share=0.3, n=8, format="worksheet", packs="bible_"),        # Bible with a named theme
         "unscramble": dict(share=0.3, n=8, format="worksheet", packs="unscramble_"),    # unscramble 10 countries
         "clues": dict(share=0.3, n=8, format="clues", packs=None),                      # guess the country from 3 clues
         "find_it": dict(share=0.15, n=8, format="findit", packs=None, only=True)}       # one-round picture puzzles (find_it.py)
# "only": the format is not in the normal draw until its n Shorts were made, or "untested first" would push it past its share.
# find_it is judged by hand at 15 uploads: drop it if no Short passed 3,000 views at 72 h AND its engaged share is below emoji's,
# else go on to 30; two or more over 3,000: double the share. With n=15 a weak hit rate can still be missed.
# First-seconds tests (docs/retention-2026-12-23.md): two versions of the opening against each other, everything else as usual.
# One at a time over ALL channels, in this order: a test starts when the one before it has n Shorts per version, and on the
# quiz channel also only after its content tests (TESTS without "only"). The first version is the control. Versions are dealt
# in random pairs, so both keep the same count. After n each, the dim is a normal arm (choose()); read it with opening_read().
OPENING_TESTS = {"opening": dict(channel="facts", versions=("std", "guess"), n=12),  # facts: "Real or fake?" + answer stamp
                 "row1": dict(channel="quiz", versions=("std", "fast"), n=12)}       # worksheet: first answer inside ~4 s
LEN_BAND, LEN_PEERS = 1.35, 3  # retention is compared with videos of 1/1.35 to 1.35x the length, if at least 3 have data


def min_age_h(channel):
    """Hours before a video is judged: 24 for Shorts channels, 48 for long-form (<ch>_long)."""
    return MIN_AGE_H if channel.endswith("_long") else SHORT_AGE_H


def slot_bucket(t=None):
    """UTC publish-hour bucket for the 'slot' arm: '00-05', '06-11', '12-17', '18-23'. t = datetime or hour int."""
    h = t if isinstance(t, int) else (t or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc).hour
    lo = (h // 6) * 6
    return f"{lo:02d}-{lo + 5:02d}"


def _prior_pick(dim, opts, prior, stats, rng):
    """Weighted pick from a dim prior while any available prior option has < PRIOR_N ripe samples, else None."""
    pw = {o: float(wt) for o, wt in prior.items() if o in opts and float(wt) > 0}  # prior order, available only
    if not pw: return None
    ns = {o: stats.get(o, [0])[0] for o in pw}
    if all(n >= PRIOR_N for n in ns.values()): return None
    tot = sum(pw.values())
    print(f"{dim} prior active: " + " ".join(f"{o} {pw[o] / tot:.2f}" for o in pw)
          + " (ripe n: " + ", ".join(f"{o}={n}" for o, n in ns.items()) + ")")
    if rng.random() < EXPLORE: return rng.choice(list(opts))
    x, acc = rng.random() * tot, 0.0
    for o, wt in pw.items():
        acc += wt
        if x < acc: return o
    return list(pw)[-1]


def running_tests(made):
    """The first test in TESTS that is not done yet, plus every unfinished "only" test."""
    done = [(m.get("arms") or {}).get("test") for m in made]
    left = [k for k, t in TESTS.items() if done.count(k) < t["n"]]
    return [k for k in left if not TESTS[k].get("only")][:1] + [k for k in left if TESTS[k].get("only")]


def pick_test(made, rng=random):
    """Name of the content test (TESTS) this video belongs to, or None. made = state/made.json records."""
    x = rng.random()
    for name in running_tests(made):
        if x < TESTS[name]["share"]: return name
        x -= TESTS[name]["share"]
    return None


def opening_counts(dim, made):
    """{version: Shorts made} of one opening test."""
    got = [(m.get("arms") or {}).get(dim) for m in made]
    return {v: got.count(v) for v in OPENING_TESTS[dim]["versions"]}


def opening_state(dim, made_of):
    """"queued" / "running" / "done" for an opening test. made_of(channel) = that channel's state/made records."""
    full = lambda d: min(opening_counts(d, made_of(OPENING_TESTS[d]["channel"])).values()) >= OPENING_TESTS[d]["n"]
    if full(dim): return "done"
    before = list(OPENING_TESTS)[:list(OPENING_TESTS).index(dim)]
    if not all(full(d) for d in before): return "queued"
    if OPENING_TESTS[dim]["channel"] == "quiz" and any(not TESTS[t].get("only") for t in running_tests(made_of("quiz"))): return "queued"
    return "running"


def load_made(channel):
    p = sp("made", channel)
    return json.loads(p.read_text()) if p.exists() else []


def opening_arm(dim, rng=random, made_of=load_made):
    """The version of an opening test for this Short, or None while the test is still queued (then no arm is recorded and the
    Short is made as the control). Only call it for a Short that could carry either version. Never raises."""
    try:
        t = OPENING_TESTS[dim]; state = opening_state(dim, made_of)
        if state == "queued": return None
        if state == "done": return choose({dim: list(t["versions"])}, rng, t["channel"])[dim]
        c = opening_counts(dim, made_of(t["channel"])); low = min(c.values())
        return rng.choice([v for v in t["versions"] if c[v] == low])
    except Exception as e:
        print(f"{dim} test skipped: {str(e)[:100]}"); return None


def opening_read(dim, vids):
    """Reads an opening test on the engaged share (views that were not swiped away), the number closest to the first seconds.
    None without data, else per version n, mean share, mean watch seconds per view (all views, swipes included), the
    difference and the chance of a difference this big from shuffling the labels. verdict: "waiting" until both versions
    have n measured Shorts. "keep <version>" needs p < 0.1 and no loss in seconds per view; else "no clear difference"."""
    t = OPENING_TESTS[dim]; a, b = t["versions"]; g = {a: [], b: []}
    for v in vids:
        o = (v.get("arms") or {}).get(dim)
        if o in g and not v.get("dud") and isinstance(v.get("eng_share"), (int, float)):
            sec = v["view_s"] if isinstance(v.get("view_s"), (int, float)) else min(1.0, v["eng_share"]) * float(v.get("avg_s") or 0)
            g[o].append((min(1.0, v["eng_share"]), sec))  # view_s = watch minutes / views (report.py); without it a slightly low estimate
    if not g[a] and not g[b]: return None
    mean = lambda xs: sum(xs) / len(xs) if xs else None
    out = {"n": {o: len(x) for o, x in g.items()}, "need": t["n"], "share": {o: mean([y[0] for y in x]) for o, x in g.items()},
           "sec": {o: mean([y[1] for y in x]) for o, x in g.items()}, "p": None, "verdict": "waiting"}
    if not g[a] or not g[b]: return out
    d = out["share"][b] - out["share"][a]; xs = [y[0] for y in g[a] + g[b]]; k, rng, hit, runs = len(g[a]), random.Random(0), 0, 4000
    for _ in range(runs):
        rng.shuffle(xs); hit += abs(mean(xs[k:]) - mean(xs[:k])) >= abs(d) - 1e-9
    out["diff"], out["p"] = d, (hit + 1) / (runs + 1)
    if min(out["n"].values()) >= t["n"]:
        win, lose = (b, a) if d > 0 else (a, b)
        out["verdict"] = f"keep {win}" if out["p"] < 0.1 and out["sec"][win] >= out["sec"][lose] else "no clear difference"
    return out


def opening_mix(dim, vids):
    """How often each other arm option sits in each version (measured Shorts), only options that differ by 3 or more: with 12
    against 12 such a lopsided arm can make a false verdict."""
    t = OPENING_TESTS[dim]; a, b = t["versions"]; n = {}
    for v in vids:
        arms = v.get("arms") or {}
        if arms.get(dim) not in (a, b) or v.get("dud") or not isinstance(v.get("eng_share"), (int, float)): continue
        for k, o in arms.items():
            if k != dim and k not in ("topic", "hook", "slot"): n.setdefault(f"{k}={o}", {a: 0, b: 0})[arms[dim]] += 1
    return [f"{k} ({a} {c[a]}, {b} {c[b]})" for k, c in sorted(n.items()) if abs(c[a] - c[b]) >= 3]


def opening_lines(dim, vids, made_of=load_made):
    """Markdown lines about one opening test for state/report.md."""
    t = OPENING_TESTS[dim]; c = opening_counts(dim, made_of(t["channel"])); r = opening_read(dim, vids)
    out = [f"- **{dim}** ({t['channel']}, {opening_state(dim, made_of)}): made " + ", ".join(f"{v} {n} of {t['n']}" for v, n in c.items())]
    if r:
        for v in t["versions"]:
            if r["n"][v]: out.append(f"  - {v}: engaged share {r['share'][v]:.0%}, {r['sec'][v]:.1f} s watched per view (n={r['n'][v]})")
        out.append(f"  - verdict: {r['verdict']}" + (f" (difference {r['diff']:+.0%} for {t['versions'][1]}, p={r['p']:.2f})" if r["p"] is not None else ""))
        mix = opening_mix(dim, vids)
        if mix: out.append("  - uneven other arms, check before trusting the verdict: " + ", ".join(mix))
        if r["verdict"] != "waiting" and dim not in FROZEN:
            keep = r["verdict"][5:] if r["verdict"].startswith("keep ") else t["versions"][0]
            out.append(f'  - to do: add "{dim}": "{keep}" to FROZEN in src/learn.py; until then both versions keep being made')
    return out


def draw_formats(made):
    """QUIZ_FORMATS for the normal draw: without formats whose "only" test is still running."""
    done = [(m.get("arms") or {}).get("test") for m in made]
    busy = {t["format"] for name, t in TESTS.items() if t.get("only") and done.count(name) < t["n"]}
    return [f for f in QUIZ_FORMATS if f not in busy]


def quiz_arms(rng=random, channel="quiz"):
    """Pick the quiz A/B arms (frozen ones get their default). Never raises."""
    try: pick = choose(QUIZ_ARMS, rng, channel)
    except Exception as e:
        print("quiz arms fell back to defaults:", str(e)[:100]); pick = {}
    return {d: pick.get(d, QUIZ_DEFAULTS[d]) for d in QUIZ_ARMS}


def choose(options: dict, rng=random, channel="quiz", prior=None) -> dict:
    """Pick one option per dimension. FROZEN dims always get their default. Untested options are tried first, then Thompson sampling.
    prior = {dim: {option: weight}}: for that dim, pick by weight (renormalised over the available options, EXPLORE
    stays uniform) until every available prior option has PRIOR_N ripe samples, then the normal code takes over."""
    W = sp("weights", channel)
    try: w = json.loads(W.read_text()) if W.exists() else {}
    except Exception as e: print("weights unreadable, picking at random:", str(e)[:100]); w = {}
    pick = {}
    for dim, opts in options.items():
        if dim in FROZEN:
            pick[dim] = FROZEN[dim] if FROZEN[dim] in opts else list(opts)[0]; continue
        stats = w.get(dim, {})
        if not isinstance(stats, dict): stats = {}
        stats = {o: v for o, v in stats.items() if isinstance(v, (list, tuple)) and len(v) >= 3}  # fail soft on junk
        if prior and dim in prior:
            try:
                o = _prior_pick(dim, opts, prior[dim], stats, rng)
            except Exception as e:  # fail soft: a bad prior must never block a render
                print(f"{dim} prior skipped: {str(e)[:100]}"); o = None
            if o is not None:
                pick[dim] = o; continue
        untested = [o for o in opts if stats.get(o, [0])[0] < 2]
        if untested or rng.random() < EXPLORE:
            pick[dim] = rng.choice(untested or opts); continue
        known = [stats[o] for o in opts if o in stats]  # only options still on offer (old arms are ignored)
        base = sum(s[1] for s in known) / len(known)  # was `prior`, which clobbered the prior= argument for later dims
        def draw(o):
            n, mean, var = stats[o][:3]
            return rng.gauss((mean * n + base) / (n + 1), math.sqrt((var or 1.0) / (n + 1)))
        pick[dim] = max(opts, key=draw)
    return pick


def sync_channel(key, vids, channel="quiz"):
    """Find manually uploaded videos on the channel and link them to what we made via '(Ep N)' in the title,
    or via the exact title (quiz titles no longer carry '(Ep N)')."""
    cfg = ROOT / "state/config.json"; made_p = sp("made", channel)
    if not made_p.exists(): return vids
    handle = json.loads(cfg.read_text()).get("youtube_handle") if channel == "quiz" and cfg.exists() else None
    made = {m["ep"]: m for m in json.loads(made_p.read_text())}
    by_title = {m["title"].strip(): ep for ep, m in made.items()}
    api = "https://www.googleapis.com/youtube/v3/"
    # channel id from one of our own uploads (survives handle renames), else from the handle
    q = {"part": "contentDetails", "key": key}
    own = [v["id"] for v in vids][:1]
    if own:
        sn = requests.get(api + "videos", params={"part": "snippet", "id": own[0], "key": key}, timeout=30).json().get("items", [])
        if sn: q["id"] = sn[0]["snippet"]["channelId"]
    if "id" not in q:
        if not handle: return vids
        q["forHandle"] = handle
    ch = requests.get(api + "channels", params=q, timeout=30).json()
    if not ch.get("items"): print("channel not found:", handle); return vids
    plist = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    known, token = {v["id"] for v in vids}, None
    for _ in range(10):  # up to 500 latest uploads
        r = requests.get(api + "playlistItems", params={"part": "snippet", "playlistId": plist, "maxResults": 50,
                         "pageToken": token, "key": key}, timeout=30).json()
        for it in r.get("items", []):
            sn = it["snippet"]; vid = sn["resourceId"]["videoId"]
            m = re.search(r"\(Ep (\d+)\)", sn["title"])
            ep = int(m.group(1)) if m else by_title.get(sn["title"].strip())
            if vid in known or ep not in made: continue
            pub = sn["publishedAt"].replace("Z", "+00:00")
            vids.append({"id": vid, "published": pub, "ep": ep,
                         "arms": {**made[ep]["arms"], "slot": slot_bucket(dt.datetime.fromisoformat(pub))}}); known.add(vid)
        token = r.get("nextPageToken")
        if not token: break
    return vids


def watch_minutes(channel):
    """Latest long-form watch minutes per video from report.py (state/report_history.json "_watch_<ch>"), or {}."""
    try:
        h = json.loads((ROOT / "state" / "report_history.json").read_text())
        for d in sorted(h, reverse=True):
            if h[d].get("_watch_" + channel): return h[d]["_watch_" + channel]
    except Exception as e: print(f"[{channel}] watch minutes unavailable: {str(e)[:100]}")
    return {}


def retention(channel):
    """Latest avg_s / avg_pct per video from report.py (report_history "_ret_<ch>"), or {}. Scales the Shorts reward (ret_factor)."""
    try:
        h = json.loads((ROOT / "state" / "report_history.json").read_text())
        for d in sorted(h, reverse=True):
            if h[d].get("_ret_" + channel): return h[d]["_ret_" + channel]
    except Exception as e: print(f"[{channel}] retention unavailable: {str(e)[:100]}")
    return {}


def engaged(channel):
    """Latest {id: {"engaged", "views", "share"}} from report.py (report_history "_eng_<ch>"), or {}. A Shorts view counts every
    start, so quick swipes too; the engaged share takes them out of the Shorts reward and of the hit rule (hits.py)."""
    try:
        h = json.loads((ROOT / "state" / "report_history.json").read_text())
        for d in sorted(h, reverse=True):
            if h[d].get("_eng_" + channel): return h[d]["_eng_" + channel]
    except Exception as e: print(f"[{channel}] engaged views unavailable: {str(e)[:100]}")
    return {}


def traffic(channel):
    """Latest long-form traffic-source mix per video {id: {type: views}} from report.py (report_history "_src_<ch>"), or {}.
    Copied onto the records as "src" (not in the reward)."""
    try:
        h = json.loads((ROOT / "state" / "report_history.json").read_text())
        for d in sorted(h, reverse=True):
            vids = (h[d].get("_src_" + channel) or {}).get("videos")
            if vids: return {i: {t: int((x or {}).get("views", 0)) for t, x in mix.items()} for i, mix in vids.items()}
    except Exception as e: print(f"[{channel}] traffic sources unavailable: {str(e)[:100]}")
    return {}


def reward(views, likes=0, comments=0, ret=1.0, share=1.0):
    """Shorts reward: log engaged views (views x engaged share, 1.0 = unknown) x retention factor (ret_factor, 1.0 =
    unknown/median), bonus for engagement (likes+comments drive the Shorts feed)."""
    return math.log1p(views * share) * ret + 2 * (likes + 3 * comments) / max(1, views)


def _pct(r):
    """avg % viewed of one retention row clamped to 0-150 (Shorts loop), or None."""
    x = r.get("avg_pct") if isinstance(r, dict) else None
    return min(150.0, max(0.0, float(x))) if isinstance(x, (int, float)) else None


def length_s(r):
    """Video length in seconds from a retention row (average seconds / average % viewed), or None."""
    p, s = _pct(r), r.get("avg_s") if isinstance(r, dict) else None
    return float(s) / (float(r["avg_pct"]) / 100) if p and isinstance(s, (int, float)) and s > 0 else None


def ret_median(ret, vid=None):
    """Median avg % viewed (0-150). Without vid: over the whole channel. With vid: over the OTHER videos of about the same
    length (LEN_BAND), because a short video always holds a higher share; None if fewer than LEN_PEERS have data."""
    ret = ret or {}
    if vid is None: xs = [_pct(r) for r in ret.values()]
    else:
        n = length_s(ret.get(vid))
        if not n: return None
        xs = [_pct(r) for i, r in ret.items() if i != vid and length_s(r) and n / LEN_BAND <= length_s(r) <= n * LEN_BAND]
        if len(xs) < LEN_PEERS: return None
    xs = sorted(x for x in xs if x is not None)
    if not xs: return None
    n = len(xs); return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2


def ret_factor(pct, med):
    """Shorts retention multiplier on log views: (0.5 + pct) / (0.5 + median pct of similar-length videos), pct as a fraction,
    capped at 150 % (Shorts loop). No median (too few videos of that length) -> 1.0."""
    try:
        if pct is None or med is None: return 1.0
        p = min(1.5, max(0.0, float(pct) / 100)); m = min(1.5, max(0.0, float(med) / 100))
        return (0.5 + p) / (0.5 + m)
    except (TypeError, ValueError): return 1.0


def update(channel="quiz"):
    key = os.environ["YT_API_KEY"]; VIDS, WEIGHTS = sp("videos", channel), sp("weights", channel)
    vids = json.loads(VIDS.read_text()) if VIDS.exists() else []
    vids = sync_channel(key, vids, channel)
    print(f"[{channel}] tracked videos:", len(vids))
    if not vids: return
    now = dt.datetime.now(dt.timezone.utc)
    age = {v["id"]: (now - dt.datetime.fromisoformat(v["published"])).total_seconds() / 3600 for v in vids}
    short = not channel.endswith("_long")
    ripe = [v for v in vids if age[v["id"]] > min_age_h(channel) and not v.get("dead")]  # dead = deleted/rejected long-form (funnel.py)
    views, raw, eng = {}, {}, {}
    for i in range(0, len(ripe), 50):
        ids = ",".join(v["id"] for v in ripe[i:i + 50])
        r = requests.get("https://www.googleapis.com/youtube/v3/videos",
                         params={"part": "statistics", "id": ids, "key": key}, timeout=30).json()
        if "error" in r:  # quota or key trouble: writing now would empty the weights and every pick would fall back to chance
            print(f"::error::[{channel}] YouTube gave no statistics, weights and records left as they are:", str(r["error"])[:200]); return
        for it in r.get("items", []):
            s = it["statistics"]
            raw[it["id"]] = int(s.get("viewCount", 0))  # kept for the hit rule (>= 3x channel median) and audits
            eng[it["id"]] = [int(s.get("likeCount", 0)), int(s.get("commentCount", 0))]
            views[it["id"]] = reward(raw[it["id"]], *eng[it["id"]])
    # long-form: reward = log watch minutes (the YPP goal) once report.py has them; videos without minutes yet are skipped
    watch = watch_minutes(channel) if channel.endswith("_long") else {}
    if watch: print(f"[{channel}] reward = log watch minutes ({len(watch)} videos)")
    ret = retention(channel)
    med = ret_median(ret) if short else None  # Shorts reward = log views x retention factor (arms that hold viewers win)
    if med is not None: print(f"[{channel}] reward x retention vs similar length (median {med:.1f}% viewed, {len(ret)} videos)")
    for v in vids:  # copy retention onto records (Shorts: also scales the reward below via ret_factor)
        r = ret.get(v["id"])
        if isinstance(r, dict):
            for k in ("avg_s", "avg_pct"):
                if r.get(k) is not None: v[k] = r[k]
    engd = engaged(channel) if short else {}
    if engd: print(f"[{channel}] reward and hits on engaged views ({len(engd)} videos)")
    for v in vids:
        if isinstance(engd.get(v["id"]), dict): v["engaged"], v["eng_share"] = engd[v["id"]]["engaged"], engd[v["id"]]["share"]
    if not short:  # long-form: where the views came from (search, suggested, Shorts, external), for judging levers
        src = traffic(channel)
        for v in vids:
            if v["id"] in src: v["src"] = src[v["id"]]
    scored, waiting = [], []
    for v in ripe:
        if v["id"] not in views: continue
        v["views"] = raw.get(v["id"], 0)
        if watch:
            if v["id"] not in watch: continue
            v["watch_min"] = watch[v["id"]]; v["reward"] = round(math.log1p(watch[v["id"]]), 3)
        elif short:
            # Shorts: judge at 24 h. First sighting in [24, CAPTURE_MAX_H) h stores the 24 h numbers once, never overwritten;
            # older videos (seen first after that) keep using current views, no backfill guess
            if "views_24h" not in v and age[v["id"]] < CAPTURE_MAX_H:
                v["views_24h"] = raw[v["id"]]; v["eng_24h"] = eng[v["id"]]; v["age_24h"] = round(age[v["id"]], 1)
            if "views_24h" in v:
                lk, cm = (v.get("eng_24h") or [0, 0])[:2]
                vw = v["views_24h"]
            else: vw, (lk, cm) = raw[v["id"]], eng[v["id"]]
            if v.get("views_24h", v["views"]) < DUD_VIEWS: v["dud"] = True
            else: v.pop("dud", None)  # derived flag: a no-24h video that later passes 20 views is no longer a dud
            if ((med is not None and v["id"] not in ret) or (engd and v["id"] not in engd)) and not v.get("dud"):
                # the channel has retention / engaged data but this video does not yet: leave it out until it does (it was "neutral").
                # Duds stay in: YouTube reports no retention for ~0 views, and DUD_SHARE already guards them.
                v.pop("reward", None); waiting.append(v["id"]); continue
            f = ret_factor(v.get("avg_pct"), ret_median(ret, v["id"])) if v["id"] in ret else 1.0
            v["reward"] = round(reward(vw, lk, cm, f, min(1.0, v["eng_share"]) if v["id"] in engd else 1.0), 3)  # share: fair to the 24 h views
        else: v["reward"] = round(views[v["id"]], 3)
        scored.append(v)
    if waiting: print(f"[{channel}] waiting for retention / engaged views, not scored yet: {len(waiting)}")
    duds = [v for v in scored if v.get("dud")]
    if short: print(f"[{channel}] duds: {len(duds)}" + (f" ({', '.join(v['id'] for v in duds)})" if duds else ""))
    dud_n = {}  # (dim, option) -> number of duds sharing it
    for v in duds:
        for dim, opt in v["arms"].items(): dud_n[(dim, opt)] = dud_n.get((dim, opt), 0) + 1
    acc = {}
    for v in scored:
        for dim, opt in v["arms"].items():
            if v.get("dud") and dud_n.get((dim, opt), 0) < DUD_SHARE: continue  # one 0-view upload must not kill an arm
            acc.setdefault(dim, {}).setdefault(opt, []).append(v["reward"])
    w = {d: {o: [len(r), sum(r) / len(r), (sum((x - sum(r) / len(r)) ** 2 for x in r) / (len(r) - 1)) if len(r) > 1 else 1.0]
             for o, r in opts.items()} for d, opts in acc.items()}
    WEIGHTS.write_text(json.dumps(w, indent=1)); VIDS.write_text(json.dumps(vids, indent=1))
    try:
        import hits; hits.update(channel, vids, now)
    except Exception as e: print(f"[{channel}] hits update failed: {e}")
    for d, opts in w.items():
        best = max(opts.items(), key=lambda kv: kv[1][1])
        print(f"{d:9} best={best[0]!r} (n={best[1][0]}, score={best[1][1]:.2f})")


if __name__ == "__main__":
    for ch in CHANNELS:
        update(ch)
    for ch in LONG:
        try: update(ch)  # fail soft: never block the Shorts weights
        except Exception as e: print(f"[{ch}] long-form update failed: {e}")
