"""winners_digest.py: cleaning, counting, the freshness warning and the weekly write-up gate. Fake data, no network."""
import datetime as dt, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import winners_digest as wd

D = dt.date


def v(i, views, subs=1000, title="Why the Moon Looks Bigger", ch=None, **kw):
    return {"id": i, "views": views, "subs": subs, "title": title, "channel": ch or "c" + i, "duration_s": 30, "lang": "en", "desc": "", **kw}


def day(**niches): return {"shorts": {k.replace("_", " "): {"region": "US", "videos": vs} for k, vs in niches.items()}, "long": {}}


def save(tmp_path, days, notes="# Winners\n\n## 2026-12-19\ntext\n"):
    folder = tmp_path / "winners"; folder.mkdir(exist_ok=True)
    for d, x in days.items(): (folder / f"{d}.json").write_text(json.dumps(x), encoding="utf-8")
    n = tmp_path / "winners.md"; n.write_text(notes, encoding="utf-8")
    return folder, n


def test_language_filter():
    assert wd.english(v("a", 1)) and wd.english(v("a", 1, title="Can You Get 10/10? 🧠 Café edition"))
    assert not wd.english(v("a", 1, lang="hi"))
    assert not wd.english(v("a", 1, title="चाँद का सच"))
    assert not wd.english(v("a", 1, title="Moon facts", desc="best #hindishorts channel"))
    assert not wd.english(v("a", 1, title="O Plano de Fuga que não deu certo para uma pessoa"))


def test_each_video_once_small_channels_only_and_newest_reading():
    days = {D(2026, 12, 21): day(quiz=[v("a", 100), v("big", 9_000_000, subs=5_000_000)]), D(2026, 12, 22): day(quiz=[v("a", 300), v("b", 50)])}
    p = wd.pool(days)[("shorts", "quiz")]
    assert set(p) == {"a", "b"} and p["a"]["views"] == 300
    g = wd.growing(days)
    assert [(x[0], x[2]["id"]) for x in g] == [(200, "a")]


def test_one_busy_channel_counts_once():
    vs = [v(str(i), 1000, ch="busy") for i in range(5)] + [v("x", 10), v("y", 20)]
    assert wd.med(vs) == 1000 and wd.one_per_channel(vs) == 20


def test_repeats_need_two_different_videos():
    days = {D(2026, 12, 21): day(quiz=[v("a", 200_000, ch="one")]), D(2026, 12, 22): day(quiz=[v("a", 250_000, ch="one"), v("b", 200_000, ch="two"), v("c", 300_000, ch="two")])}
    assert [c for c, _ in wd.repeats(wd.pool(days))] == ["two"]


def test_pivot_needs_two_separate_weeks():
    mk = lambda what: day(quiz=[v(f"q{i}", 100) for i in range(6)], facts=[v(f"f{i}", 1000) for i in range(6)], what_if=[v(f"w{i}", what) for i in range(6)])
    close = {D(2026, 12, 18): mk(500), D(2026, 12, 22): mk(500)}
    assert wd.pivot(close) == (None, []) and "Not enough data" in wd.digest(close, D(2026, 12, 22))
    pair, hits = wd.pivot({D(2026, 12, 21): mk(500), D(2026, 12, 28): mk(500)})
    assert pair == (D(2026, 12, 21), D(2026, 12, 28)) and hits == ["quiz: 'what if' at 5.0x and 5.0x (n=6 and 6)"]
    assert wd.pivot({D(2026, 12, 21): mk(500), D(2026, 12, 28): mk(150)})[1] == []  # one good week is not enough
    thin = day(quiz=[v("q", 100)], what_if=[v("w", 500)])
    assert all("no verdict" in h for h in wd.pivot({D(2026, 12, 21): thin, D(2026, 12, 28): thin})[1])


def test_digest_says_ceiling_shows_n_cohort_and_cleans_titles():
    x = day(quiz=[v("a", 500, title="Hi | [x](http://e) @someone\n# boom")])
    x["shorts"]["space"] = {"error": "quota"}
    x["cohort"] = {"space Shorts": {"n": 12, "median": 340, "p75": 900}, "map Shorts": {"n": 0}}
    t = wd.digest({D(2026, 12, 22): x}, D(2026, 12, 22))
    assert "ceilings" in t and "1 (too few)" in t and "failed day: space" in t and "| space Shorts | 12 | 340 | 900 |" in t
    assert "@someone" not in t and "](" not in t and "\n# boom" not in t
    assert "No usable data" in wd.digest({}, D(2026, 12, 22))


def test_freshness_warns_on_the_real_december_failure(tmp_path):
    good = day(quiz=[v("a", 1)])
    folder, notes = save(tmp_path, {"2026-12-22": good, "2026-12-29": good})
    assert wd.freshness(D(2026, 12, 22), folder, notes)[0].startswith("Research: data 2026-12-22, written up 2026-12-19")
    late = wd.freshness(D(2026, 12, 29), folder, notes)  # data comes in daily, nobody writes
    assert len(late) == 1 and "NOT WRITTEN UP" in late[0] and "10 days old" in late[0]
    assert ["DATA STALE" in x for x in wd.freshness(D(2027, 1, 2), folder, notes)] == [True, False]


def test_freshness_ignores_files_without_videos_and_missing_everything(tmp_path):
    folder, notes = save(tmp_path, {"2026-12-18": day(quiz=[v("a", 1)]), "2026-12-22": {"shorts": {"error": "no YT_API_KEY"}, "long": {}}})
    (folder / "2026-12-21.json").write_text("{broken")
    assert "2026-12-18" in wd.freshness(D(2026, 12, 22), folder, notes)[0]
    assert len(wd.freshness(D(2026, 12, 22), tmp_path / "none", tmp_path / "none.md")) == 2


def test_weekly_gate(tmp_path):
    _, notes = save(tmp_path, {}, "# W\n\n## 2026-12-19\n\n## 2026-12-18 watched pass\n")
    att = tmp_path / "a.json"
    assert not wd.due(D(2026, 12, 25), notes, att) and wd.due(D(2026, 12, 26), notes, att)
    att.write_text(json.dumps({"last_attempt": "2026-12-26"}))  # tried and failed: no daily retries that burn usage
    assert [wd.due(D(2026, 12, 26) + dt.timedelta(days=i), notes, att) for i in range(8)] == [False] * 7 + [True]
    att.write_text("{broken"); assert wd.due(D(2026, 12, 26), notes, att)


def test_at_most_one_automatic_write_up_per_week_even_when_all_fail(tmp_path):
    _, notes = save(tmp_path, {})
    att, starts = tmp_path / "a.json", []
    for i in range(60):
        t = D(2026, 12, 26) + dt.timedelta(days=i)
        if wd.due(t, notes, att): starts.append(t); att.write_text(json.dumps({"last_attempt": t.isoformat()}))
    assert len(starts) == 9 and all((b - a).days == 7 for a, b in zip(starts, starts[1:]))


def test_written_check(tmp_path, monkeypatch):
    today = dt.datetime.now(dt.timezone.utc).date()
    monkeypatch.setattr(wd, "ATTEMPT", tmp_path / "a.json")
    assert wd.main(["--attempt"]) == 0 and wd.last_attempt(wd.ATTEMPT) == today
    n = tmp_path / "n.md"
    n.write_text(f"# W\n\n## {today - dt.timedelta(days=3)}\n"); assert wd.main(["--written", str(n)]) == 1
    n.write_text(f"# W\n\n## {today}\n"); assert wd.main(["--written", str(n)]) == 0


def test_real_notes_have_a_readable_date():
    assert wd.newest_writeup(D(2099, 1, 1)) >= D(2026, 12, 19)


def test_workflow_cannot_exit_green_without_a_write_up():
    y = (ROOT / ".github/workflows/winners.yml").read_text(encoding="utf-8")
    claude = y.index("uses: anthropics/claude-code-action")
    assert '--disallowedTools "Workflow,Agent,Task"' in y          # a background workflow dies with the job (the cause)
    assert "steps.due.outputs.write == '1'" in y[claude:claude + 120]  # Claude only runs behind the weekly gate
    assert y.index("--attempt") < claude < y.index("--written")    # attempt saved first, result checked after
    assert y.index("git add state/winners;") < claude              # raw data no longer depends on Claude
    assert re.search(r"--due", y)


def test_report_shows_the_warning_first(monkeypatch):
    from test_traffic_sources import run_main, fake_get
    monkeypatch.setattr(wd, "newest_writeup", lambda today, notes=None: today - dt.timedelta(days=10))
    md = run_main(monkeypatch, fake_get([]))[1]
    assert "NOT WRITTEN UP" in md and md.index("NOT WRITTEN UP") < md.index("YPP:")
    monkeypatch.setattr(wd, "freshness", lambda today: 1 / 0)  # a broken check must be loud and must not stop the report
    assert "freshness check failed" in run_main(monkeypatch, fake_get([]))[1]
