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


def test_quiz_titles_give_the_exact_count():
    for key, tpl in list(titles.QUIZ.items()) + list(titles.QUIZ_MIX.items()):
        t = tpl.format(n=48, g=46, p=58, theme="Human Body", about="the Human Body", span=titles.EASY_HARD)
        assert ("46 of 58 Points" if key == "canyou" else "48") in t and "+" not in t and "#" not in t and len(t) <= 100, (key, t)


def test_facts_lead_never_truncates_episode(monkeypatch):
    lfacts = pytest.importorskip("longform_facts")
    monkeypatch.setattr(titles.learn, "choose", lambda opts, rng, channel=None: {"lt_title": "lead"} if "lead" in opts["lt_title"] else {"lt_title": opts["lt_title"][0]})
    long_q = "Why Did James Watt Add a Second Chamber to the Steam Engine Anyway?"  # 66 chars
    for q, want in ((long_q, "topic"), ("Why Are Manhole Covers Round?", "lead")):  # 66 + 44 > 100: no lead
        picked = [{"title": q}] + [{"title": f"Chapter {i}"} for i in range(11)]
        arm, title = lfacts.facts_title(picked, "Everyday Mysteries Finally Explained", 123, 640, rng=random.Random(1))
        assert arm == want and title.endswith("| #123") and len(title) <= 100, title


@pytest.mark.parametrize("style", ["frame", "words_portrait"])
@pytest.mark.parametrize("lang", ["en", "es"])
def test_standard_thumbnail_uses_clean_still_not_video(lang, style, monkeypatch, tmp_path):
    """The old thumbnail grabbed the video at 8 s = the intro card, so text was printed on text. The old styles are still
    the fallback of a live run whose quiz_grid pictures are missing."""
    import learn, make_video
    import numpy as np
    from PIL import Image
    lq = pytest.importorskip("longform_quiz"); thumbs = lq.thumbs
    q = lambda *a: [{"q": "Q?", "answer": "a", "options": list("abcd"), "difficulty": "easy"} for _ in range(10)]
    monkeypatch.delenv("TEST", raising=False)
    monkeypatch.setattr(lq.Q, "pick", q); monkeypatch.setattr(lq.Q, "pick_file", q)
    monkeypatch.setattr(make_video, "tts_factory", lambda sp: lambda t, v: np.zeros(10))
    monkeypatch.setattr(lq, "build", lambda *a, **k: (600, [(0, "Intro")]))
    monkeypatch.setattr(learn, "sp", lambda *a: tmp_path / "made.json")
    monkeypatch.setattr(thumbs, "pick_style", lambda *a: style); monkeypatch.delenv("DRY", raising=False); monkeypatch.setattr(thumbs, "SUBJECTS", tmp_path / "none")
    monkeypatch.setattr(thumbs, "video_frame", lambda *a, **k: pytest.fail("grabbed a video frame"))
    seen, real = [], thumbs.safe_make
    def spy(path, text, st, video=None, *a, frame=None, **k):
        im = np.asarray(Image.open(frame).convert("RGB")).astype(int)
        seen.append(im); return real(path, text, st, video, *a, frame=frame, **k)
    monkeypatch.setattr(thumbs, "safe_make", spy)
    for card in ("intro", "question"):
        monkeypatch.setattr(lq.Scene, card, lambda *a, **k: pytest.fail("a text card in the still"))
    monkeypatch.setattr(sys, "argv", ["x", "--out", str(tmp_path), "--seed", "5", "--len", "std", "--lang", lang, "--special", "none", "--theme", "none"])
    lq.main()
    assert len(seen) == 1 and seen[0].shape == (720, 1280, 3)
    pink = (seen[0][..., 0] > 200) & (seen[0][..., 1] > 90) & (seen[0][..., 1] < 215) & (seen[0][..., 0] - seen[0][..., 1] > 40)
    assert pink.mean() > 0.05  # the picture is really there
    jpg = list(tmp_path.glob("longquiz-*.jpg"))
    assert len(jpg) == 1 and Image.open(jpg[0]).size == (1280, 720) and not (tmp_path / "lq-still.jpg").exists()
    import json
    meta = [json.loads(p.read_text(encoding="utf-8")) for p in tmp_path.glob("longquiz-*.json")]
    assert meta[0]["arms"]["thumb_style"] == style  # the style really shown


@pytest.mark.parametrize("style", ["frame", "words_portrait"])
def test_standard_thumbnail_text_is_complete_and_inside_the_picture(style, monkeypatch, tmp_path):
    from PIL import ImageDraw
    lq = pytest.importorskip("longform_quiz")
    real, boxes = ImageDraw.ImageDraw.text, []
    def spy(d, xy, text, *a, **k):
        if d.im.size == (1280, 720):
            boxes.append((text, d.textbbox(xy, text, font=k["font"], anchor=k.get("anchor"), stroke_width=k.get("stroke_width", 0))))
        return real(d, xy, text, *a, **k)
    monkeypatch.setattr(ImageDraw.ImageDraw, "text", spy)
    for hook in lq.HOOKS + [h.replace("40+", "80+") for h in lq.HOOKS] + lq.ES["hooks"]:
        boxes.clear(); want = lq.THUMB_WORDS.get(hook, hook)
        lq.thumbs.make(tmp_path / "t.jpg", hook, style, None, 49, 1, thumb_text=want)
        assert all(x0 >= 0 and y0 >= 0 and x1 <= 1280 and y1 <= 720 for _, (x0, y0, x1, y1) in boxes), (hook, boxes)
        shown = " ".join(t for t, _ in boxes if t != "49")
        assert shown == (want if style == "words_portrait" else hook).upper()
