import datetime as dt, random, sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import worksheet as WS

DEC20 = dt.date(2026, 12, 20)


def _draws(today, recent=(), n=1000, seed=7):
    rng = random.Random(seed)
    return Counter(WS.choose_pack(rng, recent, today=today)["id"] for _ in range(n))


def _expected(today):
    """Exact pick odds with nothing recent: UNIFORM_P uniform + rest by weight, over in-season packs."""
    packs = [p for p in WS.load_packs() if WS._in_season(p, today)]
    tw = sum(WS._weight(p) for p in packs)
    return {p["id"]: WS.UNIFORM_P / len(packs) + (1 - WS.UNIFORM_P) * WS._weight(p) / tw for p in packs}


def test_prior_packs_beat_others(monkeypatch):
    # Seed-independent: 20k draws vs the exact odds. With the item's weights (0.5 vs 0.2, 25% uniform)
    # opposites is expected at ~1.99x an average pack, so a 1,000-draw ">= 2x" check passed only by seed luck.
    packs = WS.load_packs()
    monkeypatch.setattr(WS, "load_packs", lambda: packs)
    today, n = dt.date(2027, 3, 1), 20000
    c, exp = _draws(today, n=n), _expected(today)
    assert c["christmas"] == 0 and "christmas" not in exp
    for k, p in exp.items():
        assert abs(c[k] / n - p) < 0.15 * p, (k, c[k] / n, p)
    others = [k for k in exp if k not in WS.PACK_PRIOR]
    avg_other = sum(c[k] for k in others) / len(others)
    for k in WS.PACK_PRIOR:
        ratio = exp[k] / exp[others[0]]  # exact; the sampled count only has to land near it (seed noise, not a fixed 1.8x)
        assert c[k] >= 0.85 * ratio * avg_other, (k, c[k], avg_other, ratio)
        assert ratio >= (2.0 if WS.PACK_PRIOR[k] >= 0.6 else 1.85)  # 0.5 packs ~1.93x with 28 in-season packs


def test_christmas_in_season_only():
    assert _draws(DEC20).most_common(1)[0][0] == "christmas"
    assert _draws(dt.date(2026, 12, 27))["christmas"] == 0
    assert _draws(dt.date(2026, 11, 30))["christmas"] == 0


def test_recency_respected_and_fallback():
    packs = WS.load_packs()
    name = {p["id"]: p["name"] for p in packs}
    recent = [{"category": name[k]} for k in ("christmas", "bible", "usa")]
    c = _draws(DEC20, recent)
    assert c["christmas"] == c["bible"] == c["usa"] == 0
    everything = [{"category": p["name"]} for p in packs]
    c = _draws(DEC20, everything, n=200)
    assert sum(c.values()) == 200 and c["christmas"] > 0
