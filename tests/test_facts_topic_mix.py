import datetime as dt, json, sys
from collections import Counter
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import facts

SPACE, BODY, EVERY, MAP = ("space, Earth and extreme nature", "the human body and everyday science",
                           "everyday objects and technology", "maps and geography")
NOW = dt.datetime(2026, 12, 24, 12, tzinfo=dt.timezone.utc)


def _setup(tmp_path, monkeypatch, posted, queue, hits_=()):
    """posted: topics oldest first. queue: (id, topic) or (id, topic, extra fields)."""
    (tmp_path / "state").mkdir()
    q = tmp_path / "scripts" / "facts" / "queue"; q.mkdir(parents=True)
    if posted:
        t0 = dt.datetime(2026, 12, 1)
        (tmp_path / "state" / "videos_facts.json").write_text(json.dumps(
            [{"published": (t0 + dt.timedelta(hours=i)).isoformat(), "arms": {"topic": t}} for i, t in enumerate(posted)]))
    for name, topic, *extra in queue:
        (q / f"{name}.json").write_text(json.dumps({"id": name, "topic": topic, "fact_check": {"pass": 2, "by": "tester"}, **(extra[0] if extra else {})}))
    monkeypatch.setattr(facts, "ROOT", tmp_path)
    import hits
    monkeypatch.setattr(hits, "recent_hit_keys", lambda ch: set(hits_))


def _simulate(monkeypatch, topics, n=1000):
    """n picks where every pick is posted and enters the history the next pick reads."""
    hist = []
    monkeypatch.setattr(facts, "_last_topic", lambda ch, n=facts.MIX_WINDOW: hist[-n:])
    scripts = [(Path(f"{i:03d}.json"), {"id": f"{i:03d}", "topic": t}) for i, t in enumerate(topics)]
    for _ in range(n):
        hist.append(facts.topic_bucket(facts._weighted_topic("facts", scripts)[1]["topic"]))
    return hist, {k: v / n for k, v in Counter(hist).items()}


def test_1000_picks_match_weights(monkeypatch):
    hist, share = _simulate(monkeypatch, [SPACE, BODY, EVERY])
    for k, want in (("space", .50), ("body", .35), ("other", .15)): assert abs(share[k] - want) < .05, share
    assert not any(a == b for a, b in zip(hist, hist[1:]))  # never the same bucket twice while another has a script


def test_1000_picks_with_maps(monkeypatch):
    _, share = _simulate(monkeypatch, [SPACE, BODY, EVERY, MAP])
    for k, want in (("map", .30), ("space", .35), ("body", .245), ("other", .105)): assert abs(share[k] - want) < .05, share


def test_empty_topic_falls_back(monkeypatch):
    _, share = _simulate(monkeypatch, [SPACE, EVERY])  # no body scripts: 50:15, but never twice the same in a row
    assert share == {"space": .5, "other": .5}
    _, share = _simulate(monkeypatch, [EVERY])
    assert share == {"other": 1.0}


def test_never_the_bucket_of_the_last_upload(tmp_path, monkeypatch):
    # five space Shorts in a row leave "body" far behind: body, space, body, not body four times
    _setup(tmp_path, monkeypatch, [EVERY] * 9 + [SPACE] * 5, [(str(216 + i), BODY) for i in range(4)] + [(str(257 + i), SPACE) for i in range(4)])
    v = tmp_path / "state" / "videos_facts.json"; got = []
    for i in range(4):
        p, sc = facts.next_script("facts"); got.append(sc["id"]); p.unlink()
        v.write_text(json.dumps(json.loads(v.read_text()) + [{"published": f"2026-12-20T0{i}", "arms": {"topic": sc["topic"]}}]))
    assert got == ["216", "257", "217", "258"]


def test_buckets():
    assert [facts.topic_bucket(t) for t in (SPACE, BODY, EVERY, MAP, "what-if", "food", None)] == \
        ["space", "body", "other", "map", "body", "other", "other"]


def test_reads_state_and_keeps_file_order(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, [SPACE] * 5, [("101", SPACE), ("102", BODY), ("103", BODY)])
    assert facts.next_script("facts")[1]["id"] == "102"


def test_no_state_starts_with_space(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, [], [("201", EVERY), ("246", SPACE)])
    assert facts.next_script("facts")[1]["id"] == "246"


def test_recent_hit_without_follow_up_keeps_the_mix(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, [SPACE] * 5, [("101", SPACE), ("102", BODY)], hits_=["002"])
    assert facts.next_script("facts")[1]["id"] == "102"


def test_hit_follow_up_goes_first(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, [SPACE] * 5, [("101", BODY), ("102", SPACE, {"follows": "002"})], hits_=["002"])
    assert facts.next_script("facts")[1]["id"] == "102"


def test_follow_ups_are_spread_out(tmp_path, monkeypatch):
    f = {"follows": "HIT"}
    _setup(tmp_path, monkeypatch, [BODY], [("101", SPACE), ("102", SPACE), ("201", BODY), ("202", BODY), ("203", BODY), ("204", BODY),
                                           ("331", SPACE, f), ("332", SPACE, f)], hits_=["hit"])
    v = tmp_path / "state" / "videos_facts.json"; done = tmp_path / "scripts" / "facts" / "done"; done.mkdir(); got = []
    for i in range(8):
        p, sc = facts.next_script("facts"); got.append(sc["id"]); p.rename(done / p.name)
        v.write_text(json.dumps(json.loads(v.read_text()) + [{"published": f"2026-12-20T0{i}", "arms": {"topic": sc["topic"]}, "script": sc["id"]}]))
    assert got == ["331", "201", "101", "202", "332", "203", "102", "204"]


def test_follow_up_gap_holds_when_the_hit_is_old(tmp_path, monkeypatch):
    f = {"follows": "OLD"}  # not in hits_: the hit is past RECENT_DAYS
    _setup(tmp_path, monkeypatch, [SPACE], [("101", SPACE, f), ("102", SPACE, f), ("201", SPACE), ("202", SPACE), ("203", SPACE)], hits_=[])
    v = tmp_path / "state" / "videos_facts.json"; done = tmp_path / "scripts" / "facts" / "done"; done.mkdir(); got = []
    for i in range(5):
        p, sc = facts.next_script("facts"); got.append(sc["id"]); p.rename(done / p.name)
        v.write_text(json.dumps(json.loads(v.read_text()) + [{"published": f"2026-12-20T0{i}", "arms": {"topic": sc["topic"]}, "script": sc["id"]}]))
    assert got == ["101", "201", "202", "203", "102"]


@pytest.mark.parametrize("hours,want", [(-1, "101"), (0, "102"), (5, "102"), (6, "101"), (500, "101")])
def test_date_gate_before_during_after(tmp_path, monkeypatch, hours, want):
    _setup(tmp_path, monkeypatch, [BODY], [("101", SPACE), ("102", BODY, {"post_from": "2026-12-24T12:00", "post_until": "2026-12-24T18:00Z"})])
    assert facts.next_script("facts", now=NOW + dt.timedelta(hours=hours))[1]["id"] == want


def test_only_expired_scripts_is_an_empty_queue(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, [], [("102", BODY, {"post_until": "2026-12-20"})])
    with pytest.raises(SystemExit, match="outside their"): facts.next_script("facts", now=NOW)


def test_unreadable_date_is_never_posted(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, [], [("101", SPACE, {"post_until": "Christmas"}), ("102", BODY)])
    assert facts.next_script("facts", now=NOW)[1]["id"] == "102"


def test_bare_post_until_date_counts_to_its_end():
    sc = {"post_until": "2026-12-24"}
    assert facts.date_gate(sc, NOW) == "due" and facts.date_gate(sc, NOW + dt.timedelta(hours=12)) == "expired"


# ---- sources, insight and repeats (src/check_scripts.py, tools/build_claims_index.py)
ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def cs(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["check_scripts.py"])
    monkeypatch.delitem(sys.modules, "check_scripts", raising=False)
    import check_scripts
    yield check_scripts
    sys.modules.pop("check_scripts", None)


def _script(**kw):
    s = {"id": "999", "topic": SPACE, "title": "The Volcano Taller Than Everest", "hook": "Zorblax volcano towers over quibble plains.", "hook_text": "TALLEST VOLCANO",
         "claim": "Zorblax volcano towers over the quibble plains",
         "lines": [{"text": "It climbs twenty kilometers above the red plains around it, and nothing on our planet comes close to that at all.", "visual": "mars volcano"},
                   {"text": "Lava kept pouring out of the same hole for millions of years, because the crust there never moved away.", "visual": "lava flow"},
                   {"text": "Walk up at five kilometers a day of climbing and you would need four days without a single break to reach the top.", "visual": "hiker mountain"}],
         "sources": [{"name": "NASA", "url": "https://science.nasa.gov/x/", "lines": [0, 1, 2], "checked": "opened"}],
         "insight": {"line": 3, "math": "20 km / 5 km per day = 4 days", "calc": [{"sum": "20 / 5", "gives": 4, "unit": "days"}]},
         "proof": {"0": ["A sentence copied from the source page."], "1": ["A sentence copied from the source page."], "2": ["A sentence copied from the source page."]},
         "fact_check": {"date": "2026-12-22", "pass": 2, "by": "second session", "changed": []}}
    s.update(kw); return s


def _errs(cs, tmp_path, s, folder="queue"):
    d = tmp_path / folder; d.mkdir(exist_ok=True)
    p = d / "999.json"; p.write_text(json.dumps(s), encoding="utf-8")
    return " | ".join(cs.check(p))


def test_complete_script_passes(cs, tmp_path):
    assert _errs(cs, tmp_path, _script()) == ""


@pytest.mark.parametrize("change,want", [
    ({"sources": []}, "missing sources"), ({"insight": None}, "missing insight"), ({"claim": ""}, "missing claim"),
    ({"insight": {"line": 3, "math": "about four days"}}, "arithmetic"), ({"insight": {"line": 9, "math": "1+1=2"}}, "insight line"),
    ({"sources": [{"name": "NASA", "url": "https://science.nasa.gov/x/", "lines": [0, 1], "checked": "opened"}]}, "no source for line(s) [2]"),
    ({"sources": [{"name": "W", "url": "https://en.wikipedia.org/wiki/X", "lines": [0, 1, 2], "checked": "opened"}]}, "not a reputable"),
    ({"sources": [{"name": "N", "url": "https://science.nasa.gov/x/", "lines": [0, 1, 2]}]}, "checked must be"),
    ({"post_until": "Christmas"}, "not a UTC date"), ({"post_from": "2027-02-02", "post_until": "2027-02-01"}, "after post_until"),
    ({"title": "Tall \u2014 very tall"}, "dashes")])
def test_missing_parts_are_errors_in_queue(cs, tmp_path, change, want):
    assert want in _errs(cs, tmp_path, _script(**change))


def test_legend_must_be_named(cs, tmp_path):
    s = _script(); s["lines"][0]["legend"] = True
    assert "is a legend" in _errs(cs, tmp_path, s)
    s["lines"][0]["text"] = "Legend says it climbs twenty kilometers above the red plains around it, and nothing on our planet comes close at all."
    assert _errs(cs, tmp_path, s) == ""


def test_parked_scripts_and_other_languages_keep_the_old_rules(cs, tmp_path, monkeypatch):
    bare = _script(); [bare.pop(k) for k in ("claim", "sources", "insight")]
    assert _errs(cs, tmp_path, bare, "parked") == ""
    monkeypatch.setattr(cs, "CH", "facts_es")
    assert _errs(cs, tmp_path, bare) == ""


@pytest.mark.parametrize("title,hook", [
    ("Why Was Ketchup Once Sold as Medicine?", "Ketchup was sold in pharmacies as medicine in the 1830s."),
    ("Why Honey Never Spoils", "Honey can stay good for thousands of years."),
    ("Your Wasabi Is Fake", "Most wasabi you eat is dyed horseradish."),
    ("Would Saturn Float?", "Saturn would float in a giant bathtub because it is less dense than water.")])
def test_posted_claim_is_blocked(cs, tmp_path, title, hook):
    assert "already posted in scripts/facts/done/" in _errs(cs, tmp_path, _script(title=title, hook=hook, claim=hook))


def test_queued_claim_is_blocked_and_new_claim_is_not(cs, tmp_path):
    files = sorted((ROOT / "scripts" / "facts" / "queue").glob("*.json"))
    if not files: pytest.skip("empty queue")
    q = json.loads(files[0].read_text(encoding="utf-8"))
    assert "same main claim as queued" in _errs(cs, tmp_path, _script(title=q["title"], hook=q["hook"], claim=q["claim"]))
    for hook in ("Bees can recognise human faces.", "Neptune was found with math before anyone saw it."):
        assert _errs(cs, tmp_path, _script(title="Something New", hook=hook, claim=hook)) == ""


def test_description_names_sources_and_the_ai_voice():
    import make_video
    d = make_video.facts_description(_script(), "space", "Video clips: Pexels.")
    assert "Sources:\nNASA: https://science.nasa.gov/x/" in d and "AI narration" in d and "Follow for" not in d
    assert "Zorblax volcano towers over the quibble plains." in d and "Video clips: Pexels." in d
    old = make_video.facts_description({"title": "T", "hook": "An octopus has three hearts."}, "animals")
    assert "An octopus has three hearts." in old and "Sources" not in old


# ---- second fact check (scripts/facts/to_check -> queue)
def test_script_without_second_check_is_never_posted(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, [], [("101", SPACE, {"fact_check": {"pass": 1}}), ("102", SPACE, {"fact_check": None}), ("103", BODY)])
    assert facts.next_script("facts")[1]["id"] == "103"
    (tmp_path / "scripts/facts/queue/103.json").unlink()
    with pytest.raises(SystemExit, match="2 wait for a second fact check"): facts.next_script("facts")


@pytest.mark.parametrize("change,want", [
    ({"fact_check": {"pass": 1, "by": "x"}}, "no second fact check"), ({"fact_check": {"pass": 2}}, "no second fact check"), ({"fact_check": None}, "no second fact check"),
    ({"sources": [{"name": "NASA", "url": "https://science.nasa.gov/x/", "lines": [0, 1], "checked": "opened"},
                  {"name": "ESA", "url": "https://www.esa.int/x/", "lines": [2], "checked": "search excerpt"}]}, "no opened source for line(s) [2]")])
def test_queue_needs_a_second_check_and_to_check_does_not(cs, tmp_path, change, want):
    assert want in _errs(cs, tmp_path, _script(**change))
    assert _errs(cs, tmp_path, _script(**change), "to_check") == ""


def test_to_check_still_needs_sources_and_blocks_repeats(cs, tmp_path):
    assert "missing sources" in _errs(cs, tmp_path, _script(sources=[]), "to_check")
    hook = "Honey can stay good for thousands of years."
    assert "already posted" in _errs(cs, tmp_path, _script(title="Why Honey Never Spoils", hook=hook, claim=hook), "to_check")


@pytest.mark.parametrize("hook", ["Doctors used to prescribe ketchup as medicine.", "The wasabi on your sushi is really horseradish."])
def test_short_reworded_repeat_is_blocked(cs, tmp_path, hook):
    assert "already posted in scripts/facts/done/" in _errs(cs, tmp_path, _script(title="Something New", hook=hook, claim=hook.rstrip(".")))


def test_description_leaves_out_sources_nobody_opened():
    import make_video
    s = _script(); s["sources"].append({"name": "ESA", "url": "https://www.esa.int/x/", "lines": [1], "checked": "search excerpt"})
    assert "esa.int" not in make_video.facts_description(s, "space") and "science.nasa.gov" in make_video.facts_description(s, "space")
    s["sources"] = s["sources"][1:]
    assert "Sources" not in make_video.facts_description(s, "space")


def test_every_queued_script_passes_the_real_checker(cs):
    for f in sorted((ROOT / "scripts/facts/queue").glob("*.json")) + sorted((ROOT / "scripts/facts/to_check").glob("*.json")):
        assert cs.check(f) == [], f.name


def test_order_number_moves_a_script_up_but_never_past_a_dated_one(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, [], [("157", SPACE), ("256", SPACE), ("310", SPACE, {"order": 150}), ("311", SPACE, {"order": 157.5})])
    q = tmp_path / "scripts" / "facts" / "queue"
    got = []
    for _ in range(4):
        p, sc = facts.next_script("facts", NOW); got.append(sc["id"]); p.unlink()
    assert got == ["310", "157", "311", "256"]
    for i, extra in (("310", {"order": 1}), ("400", {"post_from": "2026-12-24", "post_until": "2026-12-25"})):
        (q / f"{i}.json").write_text(json.dumps({"id": i, "topic": SPACE, "fact_check": {"pass": 2}, **extra}))
    assert facts.next_script("facts", NOW)[1]["id"] == "400"


def test_order_accepts_file_names_without_a_number():
    assert facts.queue_order((Path("a.json"), {})) > facts.queue_order((Path("999.json"), {}))


def test_dated_sky_shorts_post_inside_their_windows(tmp_path, monkeypatch):
    """The real sky Shorts between undated ones, two picks a day at the hours the crons land (06:30 and 22:30 UTC):
    each is made once, on the first pick of its window, and quadrantids still gets a slot after the calendar."""
    sky = [p for d in ("queue", "done") for p in sorted((ROOT / "scripts/facts" / d).glob("sky-2027-*.json"))]
    dated = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sky}
    assert {"sky-2027-01-calendar", "sky-2027-01-quadrantids"} <= set(dated)  # the full Moon of January is parked: it repeats a posted Short
    _setup(tmp_path, monkeypatch, [SPACE, BODY], [(f"{i:03d}", (SPACE, BODY, EVERY)[i % 3]) for i in range(600)])
    q = tmp_path / "scripts" / "facts" / "queue"
    for p in sky: (q / p.name).write_text(p.read_text(encoding="utf-8"))
    got, day = {}, dt.datetime(2026, 12, 24, tzinfo=dt.timezone.utc)
    while day.date() < dt.date(2027, 8, 10):
        for h in (6.5, 22.5):
            now = day + dt.timedelta(hours=h); f, sc = facts.next_script("facts", now); f.unlink()
            if f.stem in dated: got[f.stem] = now
        day += dt.timedelta(days=1)
    assert set(got) == set(dated)
    for k, s in dated.items(): assert s["post_from"] <= got[k].date().isoformat() <= s["post_until"], (k, got[k])
    assert got["sky-2027-01-calendar"].date() == dt.date(2026, 12, 26) and got["sky-2027-01-quadrantids"].date() == dt.date(2026, 12, 30)


def test_new_script_needs_its_sum_for_the_computer(cs, tmp_path):
    old = {"line": 3, "math": "20 km / 5 km per day = 4 days"}
    assert 'no "calc"' in _errs(cs, tmp_path, _script(insight=old), "to_check")
    assert _errs(cs, tmp_path, _script(insight=old)) == ""   # the queue's older scripts go on


def test_new_script_needs_the_sentences_that_prove_it(cs, tmp_path):
    assert "missing proof" in _errs(cs, tmp_path, _script(proof=None), "to_check")
    assert "no proof sentence for line 1" in _errs(cs, tmp_path, _script(proof={"0": ["A sentence copied from the source page."]}), "to_check")
    assert "proof" not in _errs(cs, tmp_path, _script(proof=None))      # the scripts already in the queue predate this
