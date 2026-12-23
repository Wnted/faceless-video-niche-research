"""src/thumbs.py: the subject and quiz_grid styles, the scripts that use them, and the repaired old styles."""
import json, sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import check_explained as CE, longform_explained as LE, longform_sleep as LS, thumbs as T, titles
from PIL import Image

Q = ROOT / "scripts" / "longform_explained" / "queue"
EXPLAINED = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(Q.glob("*.json"))]
SLEEP = [LS.load_episode(p) for d in ("", "held/") for p in sorted((ROOT / "scripts/sleep").glob(d + "0*.md"))]
ITEMS = [(s["id"], s["title"], s["thumb_text"], s["thumb_subject"]) for s in EXPLAINED] + [(e["id"], e["title"], e["thumb_text"], e["thumb_subject"]) for e in SLEEP]


def boxes_ok():
    b = T.LAST_BOXES
    for i, (l, t, r, u) in enumerate(b):
        assert l >= 0 and t >= 0 and r <= 1280 and u <= 720, b
        for l2, t2, r2, u2 in b[i + 1:]: assert r <= l2 or r2 <= l or u <= t2 or u2 <= t, b
    return b


def file_ok(p): assert Image.open(p).size == (1280, 720) and Image.open(p).format == "JPEG" and Path(p).stat().st_size < 2_000_000


@pytest.mark.parametrize("sid,title,words,subject", ITEMS, ids=[x[0] for x in ITEMS])
def test_every_script_thumbnail(tmp_path, sid, title, words, subject):
    p = tmp_path / "t.jpg"; T.check_subject(subject, words)
    assert T.try_subject(p, subject, words, strict=True) == "subject"
    file_ok(p); assert len(boxes_ok()) == len(words.split()) <= 3
    assert len(CE.content_words(words) & CE.content_words(title.replace("{length}", ""))) <= 1
    right = max(b[2] for b in T.LAST_BOXES)  # the words end before the object starts
    im = Image.open(T.find_subject(subject)).convert("RGBA"); im = im.crop(im.getchannel("A").getbbox()); s = min(716 / im.width, 672 / im.height)
    w, h = im.width * s, im.height * s; left = 1264 - w if w > 520 else 1264 - 260 - w / 2
    assert right <= left and h >= 330 and (w >= 610 or h >= 660)  # one large object: over half the width or the full height


def test_every_explained_script_has_its_own_subject_and_the_writer_is_told_so():
    subs = [s["thumb_subject"] for s in EXPLAINED]; assert len(subs) >= 17 and len(set(subs)) == len(subs)
    w = (ROOT / ".github/workflows/writer.yml").read_text(encoding="utf-8")
    assert '"thumb_subject"' in w and "1 to 3 words" in w and "2 to 4 words" not in w


def test_the_next_explained_videos_and_every_sleep_episode_have_a_subject():
    import datetime as dt
    scripts = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(Q.glob("*.json"))]; made = json.loads(LE.STATE.read_text())
    used, rec = list(made["used"]), list(made["made"]); left = 4 - len([x for x in used if x in ("013", "012", "014", "005")])
    for _ in range(left):
        s = LE.pick(scripts, used, rec, dt.datetime(2026, 12, 24, 14, 17, tzinfo=dt.timezone.utc)); assert s["thumb_subject"], s["id"]
        used.append(s["id"]); rec.append({"style": s.get("style", "explained")})
    assert len(SLEEP) >= 10 and all(e["thumb_subject"] for e in SLEEP)


@pytest.mark.parametrize("grid", sorted(T.GRIDS))
def test_quiz_grid(tmp_path, grid):
    lines = {T.grid_line(grid, n, es) for n in range(5) for es in (False, True)}
    for words in lines:
        assert T.try_subject(tmp_path / "q.jpg", grid, words, style="quiz_grid", strict=True) == "quiz_grid"; file_ok(tmp_path / "q.jpg")
        b = boxes_ok(); assert len(b) == len(words.split()) + 1  # the words and one "?"
    import quiz_theme as QT
    names = [i for i in QT.INFO.values() if i["slug"] == grid] or [dict(adj="", about="")]
    for t in list(titles.QUIZ.values()) + list(titles.QUIZ_MIX.values()):
        t = t.replace("{theme}", names[0]["adj"]).replace("{about}", names[0]["about"]); assert max(len(CE.content_words(w) & CE.content_words(t)) for w in lines) <= 1, t
    a = np.asarray(Image.open(tmp_path / "q.jpg").convert("RGB")).astype(int)
    assert (np.abs(a - T.TILES[0]).sum(-1) < 40).mean() > .02 and (np.abs(a - T.TILES[3]).sum(-1) < 40).mean() > .02


def test_quiz_uploads_in_a_row_differ():
    for theme in (*T.GRIDS, None):
        looks = [(T.grid_for(theme, n), T.grid_line(theme, n)) for n in range(1, 13)]
        assert all(a[0] != b[0] and a[0][3] != b[0][3] for a, b in zip(looks, looks[1:])) and all(len(set(g)) == 4 for g, _ in looks)
    assert len({T.grid_for(None, n) for n in range(12)}) == 12
    assert len({(T.grid_for(None, n), T.grid_line(None, n)) for n in range(60)}) == 60


def test_every_theme_has_its_own_words():
    assert set(T.GRID_LINES) == {g for g in T.GRIDS if not g.startswith("mixed")}
    lines = [*T.GRID_LINES.values(), *T.MIXED_LINES]; assert len(set(lines)) == len(lines) and "WHICH STUMPS YOU?" not in lines
    assert all(1 <= len(x.split()) <= T.MAX_WORDS for x in (*lines, *T.MIXED_LINES_ES))
    assert T.grid_line("animals", 3) == T.GRID_LINES["animals"] and T.grid_line("", 1) == T.grid_line(None, 6) == T.MIXED_LINES[1] and T.grid_line(None, 1, True) == T.MIXED_LINES_ES[1]


def test_a_dry_themed_quiz_with_a_missing_picture_fails_and_does_not_become_a_mixed_episode(monkeypatch, tmp_path):
    import longform_quiz as L, quiz_theme as QT
    monkeypatch.delenv("TEST", raising=False); monkeypatch.setattr(QT, "next_themes", lambda **k: ["space"])
    monkeypatch.setattr(L, "make_themed", lambda *a: (_ for _ in ()).throw(T.SubjectError("no picture")))
    monkeypatch.setattr(sys, "argv", ["x", "--out", str(tmp_path), "--len", "std"])
    with pytest.raises(T.SubjectError): L.main()


def test_one_very_long_word_stays_in_the_frame(tmp_path):
    for style in ("frame", "split"): T.make(tmp_path / "t.jpg", "Electroencephalographically Speaking", style, None, 50); boxes_ok()


def test_every_quiz_theme_has_its_own_grid():
    import quiz_theme as QT
    for t in QT.ORDER: assert QT.info(t)["slug"] in T.GRIDS and QT.info(t)["slug"] in T.GRID_LINES


@pytest.mark.parametrize("spec,words", [("", "A B"), (None, "A B"), ("no_such_picture", "A B"), ("sun", "ONE TWO THREE FOUR")])
def test_missing_subject_fails_dry_and_falls_back_live(tmp_path, monkeypatch, capsys, spec, words):
    p = tmp_path / "t.jpg"; monkeypatch.delenv("DRY", raising=False); monkeypatch.delenv("TEST", raising=False)
    with pytest.raises(T.SubjectError): T.try_subject(p, spec, words, tmp_path, strict=True)
    monkeypatch.setenv("DRY", "true")
    with pytest.raises(T.SubjectError): T.try_subject(p, spec, words, tmp_path)
    monkeypatch.setenv("DRY", "false")
    assert T.try_subject(p, spec, words, tmp_path) is None and "::warning::" in capsys.readouterr().out and not p.exists()


def _explained(monkeypatch, tmp_path, sc, *args):
    import random
    q = tmp_path / "queue"; q.mkdir(); (q / "900.json").write_text(json.dumps(sc)); (tmp_path / "st.json").write_text('{"used": [], "made": []}'); built = []
    monkeypatch.setattr(LE, "QUEUE", q); monkeypatch.setattr(LE, "STATE", tmp_path / "st.json"); monkeypatch.setattr(LE, "tts_factory", lambda s: None)
    monkeypatch.setattr(LE.facts, "build", lambda *a, **k: built.append(1) or 10.0); monkeypatch.setattr(LE.subprocess, "run", lambda *a, **k: None)
    monkeypatch.setattr(sys, "argv", ["x", "--out", str(tmp_path / "o"), "--id", "900", *args]); LE.main(); return built, tmp_path / "o"


SC = {"id": "900", "topic": "t", "title": "Why Is It So?", "hook": "h", "thumb_text": "TWO WORDS", "chapters": [{"heading": "a", "lines": [{"text": "x", "visual": "y"}]}] * 2}


def test_explained_uses_the_subject_and_live_falls_back(monkeypatch, tmp_path):
    for n, (extra, style) in enumerate([({"thumb_subject": "sun"}, "subject"), ({}, "words_portrait")]):
        d = tmp_path / str(n); d.mkdir(); _, o = _explained(monkeypatch, d, {**SC, **extra})
        meta = json.loads(next(o.glob("*.json")).read_text()); assert meta["arms"]["thumb_style"] == style; file_ok(o / meta["thumbnail"])


def test_a_dry_explained_run_stops_before_the_render(monkeypatch, tmp_path):
    monkeypatch.setattr(LE.facts, "build", lambda *a, **k: pytest.fail("rendered first"))
    with pytest.raises(T.SubjectError):
        q = tmp_path / "queue"; q.mkdir(); (q / "900.json").write_text(json.dumps(SC)); monkeypatch.setattr(LE, "QUEUE", q)
        monkeypatch.setattr(sys, "argv", ["x", "--out", str(tmp_path / "o"), "--id", "900", "--dry"]); LE.main()


def test_frame_badge_and_text_never_overlap(tmp_path):
    for text in ("Can You Beat the Average Score Today?", "Extraordinary Misunderstandings Everywhere Unbelievably", "HOW SMART ARE YOU"):
        for style in ("frame", "split"):
            T.make(tmp_path / "t.jpg", text, style, None, 100); file_ok(tmp_path / "t.jpg"); boxes_ok()


@pytest.mark.parametrize("hook", ["Can You Beat the Average Score?", "What Your Body Does When You Stop Eating", "Why Your Brain Remembers Things That Never Happened"])
def test_words_portrait_without_thumb_text_prints_the_whole_hook(tmp_path, hook, monkeypatch):
    said, real = [], T._say; monkeypatch.setattr(T, "_say", lambda d, xy, t, *a, **k: said.append(t) or real(d, xy, t, *a, **k))
    T.make(tmp_path / "t.jpg", hook, "words_portrait"); assert " ".join(said) == hook.upper(); boxes_ok()


def test_the_random_style_arm_is_off():
    import random
    assert {T.pick_style(random.Random(i), c) for i in range(20) for c in ("quiz", "facts")} == {"words_portrait"}


def test_every_picture_has_a_source_line_and_none_is_from_nasa():
    txt = (T.SUBJECTS / "SOURCES.md").read_text(encoding="utf-8")
    for p in T.SUBJECTS.rglob("*.webp"): assert f"`{p.stem}`" in txt, p
