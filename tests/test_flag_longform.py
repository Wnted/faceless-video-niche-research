"""src/flag_longform.py: the one-off "Guess All 195 Flags" episode."""
import argparse, datetime as dt, json, random, sys
from pathlib import Path
import numpy as np
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import flag_longform as L
import longform_quiz as LQ

NOW = dt.datetime(2027, 1, 12, tzinfo=dt.timezone.utc)
calls = []


def tts(text, voice):
    calls.append(text); return np.zeros(int(L.SR * (0.25 + 0.34 * len(text.split()))), np.float32)  # about as fast as the real voice


@pytest.fixture(scope="module")
def tl():
    calls.clear(); return L.timeline(L.plan(), "am_michael", tts)


def test_all_195_once_in_five_levels_of_39():
    p = L.plan()
    assert [len(lv) for lv in p] == [39] * 5
    codes = [f["code"] for lv in p for f in lv]
    assert len(codes) == len(set(codes)) == 195 == len(L.master()["flags"])


def test_length_and_chapters(tl):
    segs, clips, chapters, total = tl
    assert L.MIN_SEC <= total <= L.MAX_SEC, total
    assert [c[1] for c in chapters] == [f"Level {k + 1}: {n}" for k, n in enumerate(L.LEVELS)] + ["Final score"]
    ts = [c[0] for c in chapters] + [total]
    assert ts[0] == 0 and all(b - a >= 10 for a, b in zip(ts, ts[1:]))
    for a, b in zip(segs, segs[1:]): assert abs(a[0] + a[1] - b[0]) < 1e-6
    for at, a in clips: assert at + len(a) / L.SR <= total + 0.01


def test_flag_one_at_zero_and_4_to_5_seconds_each(tl):
    segs = tl[0]
    assert segs[0][0] == 0 and segs[0][2:] == ("guess", 1)
    assert all(4 <= s[1] <= 5 for s in segs if s[2] == "guess" and s[3] > 1)
    assert [s[3] for s in segs if s[2] == "guess"] == list(range(1, 196)) == [s[3] for s in segs if s[2] == "reveal"]
    assert [s[3] for s in segs if s[2] == "level"] == [1, 2, 3, 4]  # a score check before each next level


def test_tell_lines_only_for_lookalikes_and_the_last_two_levels(tl):
    for lv in L.plan():
        for f in lv: assert (f["tell"] in calls) == (f["level"] >= 4 or bool(f["lookalikes"])), f["code"]


def test_near_twins_are_in_the_same_level():
    at = {f["code"]: k for k, lv in enumerate(L.plan()) for f in lv}
    for a, b in (("ro", "td"), ("id", "mc"), ("ml", "gn"), ("hn", "sv"), ("sv", "ni")): assert at[a] == at[b]


def test_small_flags_never_give_a_later_answer_away():
    sc = L.Scene(L.plan(), 1)
    for i, (_, f) in enumerate(sc.flat, 1):
        for c in sc.minis(i): assert sc.at[c] < i
    assert sc.minis(sc.at["td"]) == ["ro"] and sc.minis(sc.at["it"]) == [] and sc.minis(sc.at["mx"]) == ["it"]
    assert set(L.NICK.values()) <= {f["code"] for f in L.master()["flags"]}


def test_every_screen_draws_and_levels_look_different():
    p = L.plan(); sc = L.Scene(p, 1); bgs = set()
    for i in range(1, 196):
        im = sc.reveal(i); assert im.size == (1920, 1080)
        if (i - 1) % 39 == 0: bgs.add(im.getpixel((5, 1075)))
        f, x, y = sc.flag(i); assert x >= 0 and y + f.height <= 860, sc.flat[i - 1]
    assert len(bgs) == 5
    assert sc.guess(1, 0, 5).size == sc.level(3).size == sc.outro().size == (1920, 1080)
    assert np.any(np.asarray(sc.guess(1, 0, 5)) != np.asarray(sc.guess(1, 3, 5)))


def test_bands_cover_every_score():
    b = L.bands(195); assert b[0][0].startswith("0-") and b[-1][0].endswith("-195")
    edges = [tuple(map(int, x[0].split("-"))) for x in b]
    assert all(a[1] + 1 == c[0] for a, c in zip(edges, edges[1:]))


def test_texts(tl):
    t = L.description(L.plan(), tl[2], LQ.ts)
    for s in ("193 member states", "Vatican City and Palestine", "0:00 Level 1: Easy", "public domain", "MIT License", "Taliban"): assert s in t
    assert len(t) < 5000 and "\u2014" not in t + L.TITLE and len(L.TITLE) <= 70


def test_thumbnail(tmp_path):
    L.thumbnail(tmp_path / "t.jpg"); assert Image.open(tmp_path / "t.jpg").size == (1280, 720)


def video(views, days=20, **arms):
    return {"published": (NOW - dt.timedelta(days=days)).isoformat(), "views": views, "arms": arms}


def test_switched_off_until_the_rebuilt_quiz_proves_itself():
    b = lambda v, made=(), st="allowed": L.publish_block(NOW, list(v), list(made), st)
    assert "200 views" in b([])
    assert "200 views" in b([video(5000, lq_len="std")])                       # the old kind of quiz does not count
    assert "200 views" in b([video(199, quiz_theme="space")])
    assert "200 views" in b([video(900, days=40, quiz_theme="space")])         # nobody knows what it had after 28 days
    assert b([video(200, quiz_theme="space")]) is None
    assert "long uploads" in b([video(200, quiz_theme="space")], st="eligible")
    assert "long uploads" in b([video(200, quiz_theme="space")], st="unknown")
    assert "already" in b([video(200, quiz_theme="space")], made=[{"special": L.TAG, "arms": {"special": L.TAG}}])


def test_a_publishing_run_stops_and_a_dry_run_does_not(monkeypatch, tmp_path):
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    for k in ("TEST", "DRY"): monkeypatch.setenv(k, "false")
    monkeypatch.setattr(L, "publish_block", lambda *a, **k: "not yet")
    assert L.publishing()
    with pytest.raises(SystemExit, match="switched off"):
        L.make(argparse.Namespace(per_round=None, rounds=None), 1, random.Random(1), 9, [], tmp_path / "m.json", tmp_path, NOW)
    monkeypatch.setenv("DRY", "true"); assert not L.publishing()
    monkeypatch.setenv("DRY", "false"); monkeypatch.setenv("TEST", "true"); assert not L.publishing()


def test_only_by_hand_never_by_date_or_arm():
    assert "flags" in LQ.ONE_OFFS and "flags" not in LQ.SEASON_SPECS
    d = dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc)
    for k in range(400): assert LQ.season_due(d + dt.timedelta(days=k), []) != "flags"
    src = (ROOT / "src" / "longform_quiz.py").read_text(encoding="utf-8")
    assert src.index("if a.special in ONE_OFFS") < src.index("kind = season_due(now, made, a.special, lang)")


def test_small_test_plan():
    p = L.plan(3, 2); assert [len(lv) for lv in p] == [3, 3] and p[1][0]["level"] == 2
    assert json.dumps(p)
