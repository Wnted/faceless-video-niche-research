import random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import pytest
titles = pytest.importorskip("titles")


def test_compilation_paused_without_force(monkeypatch, capsys):
    lf = pytest.importorskip("longform")
    monkeypatch.delenv("FORCE_COMPILATION", raising=False)
    boom = lambda *a, **k: (_ for _ in ()).throw(AssertionError("must not build"))
    monkeypatch.setattr(lf, "releases", boom); monkeypatch.setattr(lf, "sh", boom)
    monkeypatch.setattr(sys, "argv", ["longform.py", "--out", "out"])
    assert lf.main() == 0
    out = capsys.readouterr().out
    assert "paused" in out and "FORCE_COMPILATION=1" in out


def test_compilation_runs_with_force(monkeypatch):
    lf = pytest.importorskip("longform")
    monkeypatch.setenv("FORCE_COMPILATION", "1")
    def stop(*a, **k): raise RuntimeError("build reached")
    monkeypatch.setattr(lf, "releases", stop)
    monkeypatch.setattr(sys, "argv", ["longform.py", "--out", "out"])
    with pytest.raises(RuntimeError, match="build reached"):
        lf.main()


def test_clean_count_never_overclaims():
    assert titles.clean_count(96) == "90+" and titles.clean_count(100) == "100"
    assert titles.clean_count(49) == "40+" and titles.clean_count(50) == "50" and titles.clean_count(7) == "7"


@pytest.mark.parametrize("seed", range(40))
def test_facts_titles_avoid_phrases(seed, monkeypatch):
    lfacts = pytest.importorskip("longform_facts")
    monkeypatch.setattr(titles.learn, "choose", lambda opts, rng, channel=None: {"lt_title": rng.choice(opts["lt_title"])})
    rng = random.Random(seed)
    picked = [{"title": "Space facts that sound fake"}, {"title": "Why Are Manhole Covers Round?"},
              {"title": "Foods you've been eating wrong your whole life"}][: 1 + seed % 3]
    for ch, L in lfacts.LANG.items():
        assert "{n}" not in L["title"]
    for hook in lfacts.LANG["facts"]["hooks"] + lfacts.LANG["facts_psych"]["hooks"]:
        assert titles.avoid_free(hook), hook
    arm, title = lfacts.facts_title(picked, rng.choice(lfacts.LANG["facts"]["hooks"]), 3, 640, rng)
    assert arm in titles.FACTS and len(title) <= 100 and titles.avoid_free(title) and "{" not in title
    if len(picked) == 1: assert arm != "lead"  # no question chapter -> no lead template
    if arm == "lead": assert title.startswith("Why Are Manhole Covers Round? + ") and f"+ {len(picked) - 1} More" in title
    psych = lfacts.LANG["facts_psych"]
    assert titles.avoid_free(psych["title"].format(hook=rng.choice(psych["hooks"]), ep=2))
