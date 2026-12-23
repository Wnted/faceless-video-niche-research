"""Hit streak: a Short with >= 3x its channel's median engaged views is a hit; the next 5 should follow its format.
Engaged views leave out quick swipes; a channel with under MIN_RIPE videos that have them is judged on plain views.
Stdlib only. state/hits.json: {channel: {baseline (median views), judged_on, baseline_engaged, ripe, judged,
hits:[{id,title,script_id,views,engaged,x (of the judged_on baseline),published}], flops, idea_switch, last_updated}}
"""
import datetime as dt, json, statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HITS = ROOT / "state" / "hits.json"
WINDOW, MIN_RIPE, HIT_X, FLOP_X, SWITCH_AT, RECENT_DAYS = 20, 8, 3.0, 0.5, 25, 14
COVER = 0.8


def engaged_views(v):
    """Engaged views, or None when unknown or when YouTube Analytics (1-2 days behind) has counted under COVER of the views yet:
    a day-old Short with half its views in would look like a flop."""
    e, share = v.get("engaged"), v.get("eng_share")
    return None if e is not None and share and e / share < COVER * v["views"] else e


def analyse(vids, now=None):
    """vids: videos with views, published (ripe only). Baseline = median of the last 20 ripe uploads."""
    vids = sorted((v for v in vids if v.get("views") is not None), key=lambda v: v["published"])
    out = {"baseline": 0, "ripe": len(vids), "judged": False, "hits": [], "flops": [], "idea_switch": False}
    if len(vids) < MIN_RIPE: return out
    base = statistics.median(v["views"] for v in vids[-WINDOW:])
    out.update(baseline=base, judged=True, judged_on="views")
    known = [e for e in map(engaged_views, vids) if e is not None]
    if len(known) >= MIN_RIPE:
        base = statistics.median(known[-WINDOW:]); out.update(judged_on="engaged", baseline_engaged=base)
    if base <= 0: return out
    for v in vids:
        n = v["views"] if out["judged_on"] == "views" else engaged_views(v)
        if n is None:  # no engaged number yet: it can only be a flop already (engaged is never above views)
            if v["views"] > FLOP_X * base: continue
            n = v["views"]
        row = {"id": v["id"], "title": v.get("title", ""), "script_id": v.get("script"), "views": v["views"],
               "engaged": v.get("engaged"), "x": round(n / base, 1), "published": v["published"]}
        if n >= HIT_X * base: out["hits"].append(row)
        elif n <= FLOP_X * base: out["flops"].append(row)
    out["idea_switch"] = len(vids) >= SWITCH_AT and not out["hits"]
    return out


def update(channel, vids, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    res = analyse([v for v in vids if "views" in v])
    res["last_updated"] = now.isoformat()
    data = json.loads(HITS.read_text()) if HITS.exists() else {}
    data[channel] = res
    HITS.write_text(json.dumps(data, indent=1))
    print(f"[{channel}] hits: baseline {res['baseline']} views" + (f" / {res['baseline_engaged']} engaged" if "baseline_engaged" in res else "") + f", {len(res['hits'])} hits, {len(res['flops'])} flops" + (", IDEA SWITCH" if res["idea_switch"] else ""))
    return res


def recent_hit_keys(channel, now=None, days=RECENT_DAYS):
    """Lowercase script ids and titles of hits from the last `days` days (what a `follows` field may name)."""
    now = now or dt.datetime.now(dt.timezone.utc)
    h = (json.loads(HITS.read_text()) if HITS.exists() else {}).get(channel, {})
    keys = set()
    for x in h.get("hits", []):
        if (now - dt.datetime.fromisoformat(x["published"])).days <= days:
            keys |= {str(x.get("script_id") or "").lower(), str(x.get("title") or "").strip().lower(), x["id"].lower()}
    keys.discard("")
    return keys
