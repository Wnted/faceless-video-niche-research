import datetime as dt, random, sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import worksheet as WS

DEC20 = dt.date(2026, 12, 20)


def _draws(today, recent=(), n=1000, seed=7):
    rng = random.Random(seed)
    return Counter(WS.choose_pack(rng, recent, today=today)["id"] for _ in range(n))


def test_prior_packs_beat_others():
    c = _draws(dt.date(2027, 3, 1))
    assert c["christmas"] == 0
    others = [k for k in (p["id"] for p in WS.load_packs()) if k not in WS.PACK_PRIOR and k != "christmas"]
    avg_other = sum(c[k] for k in others) / len(others)
    for k in WS.PACK_PRIOR:
        assert c[k] >= 2 * avg_other, (k, c[k], avg_other)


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
