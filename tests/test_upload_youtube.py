import json, sys
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import pytest
up = pytest.importorskip("upload_youtube")


@pytest.fixture
def env(monkeypatch):
    monkeypatch.setenv("YT_CLIENT_ID", "cid")
    monkeypatch.setenv("YT_CLIENT_SECRET", "csec")
    monkeypatch.setenv("YT_REFRESH_TOKEN", "secret-token")


def test_enc_token_preferred_over_secret(env, monkeypatch):
    monkeypatch.setattr(up.yt_auth, "load", lambda ch, sec: "enc-token")
    with mock.patch.object(up.Credentials, "refresh") as ref:
        c = up.credentials()
    assert c.refresh_token == "enc-token" and ref.called


@pytest.mark.parametrize("envs,want", [({"CHANNEL": "quiz_long"}, "quiz"), ({"CHANNEL": "quiz"}, "quiz"),
                                       ({"YT_TOKEN_CHANNEL": "facts", "CHANNEL": ""}, "facts"), ({"CHANNEL": "facts_fr"}, "facts_fr")])
def test_enc_token_channel_strips_long(env, monkeypatch, envs, want):
    """longform.yml / longform-quiz.yml run with CHANNEL=quiz_long: the .enc to read is state/yt_quiz.enc, not yt_quiz_long.enc."""
    monkeypatch.delenv("YT_TOKEN_CHANNEL", raising=False)
    for k, v in envs.items():
        monkeypatch.setenv(k, v)
    seen = []
    monkeypatch.setattr(up.yt_auth, "load", lambda ch, sec: seen.append(ch) or None)
    up.credentials()
    assert seen == [want]


def test_secret_fallback_when_enc_missing_or_refresh_fails(env, monkeypatch):
    monkeypatch.setattr(up.yt_auth, "load", lambda ch, sec: None)
    assert up.credentials().refresh_token == "secret-token"
    monkeypatch.setattr(up.yt_auth, "load", lambda ch, sec: "enc-token")
    with mock.patch.object(up.Credentials, "refresh", side_effect=RuntimeError("invalid_grant")):
        assert up.credentials().refresh_token == "secret-token"


class Req:
    def __init__(self, fails):
        self.fails, self.calls = fails, []

    def next_chunk(self, num_retries=0):
        self.calls.append(num_retries)
        if self.fails:
            self.fails -= 1
            raise TimeoutError("The write operation timed out")
        return None, {"id": "vid1"}


def fake_yt(req):
    yt = mock.MagicMock()
    yt.videos.return_value.insert.return_value = req
    return yt


def test_upload_resumes_same_request_after_timeouts(monkeypatch):
    monkeypatch.setattr(up.time, "sleep", lambda s: None)
    req = Req(2)
    yt = fake_yt(req)
    assert up.upload(yt, {"snippet": {"title": "T"}}, "media") == {"id": "vid1"}
    assert yt.videos.return_value.insert.call_count == 1
    assert req.calls == [5, 5, 5]


def test_upload_final_failure_records_ghost_video(monkeypatch):
    monkeypatch.setattr(up.time, "sleep", lambda s: None)
    yt = fake_yt(Req(99))
    now = up.dt.datetime.now(up.dt.timezone.utc)
    yt.channels.return_value.list.return_value.execute.return_value = {"items": [{"contentDetails": {"relatedPlaylists": {"uploads": "UU1"}}}]}
    yt.playlistItems.return_value.list.return_value.execute.return_value = {"items": [
        {"snippet": {"title": "T", "publishedAt": (now - up.dt.timedelta(hours=2)).isoformat(), "resourceId": {"videoId": "old"}}},
        {"snippet": {"title": "Other", "publishedAt": now.isoformat(), "resourceId": {"videoId": "x"}}},
        {"snippet": {"title": "T", "publishedAt": now.isoformat().replace("+00:00", "Z"), "resourceId": {"videoId": "ghost"}}}]}
    assert up.upload(yt, {"snippet": {"title": "T"}}, "media") == {"id": "ghost"}
    assert yt.videos.return_value.insert.call_count == 1


def test_upload_final_failure_raises_without_ghost(monkeypatch):
    monkeypatch.setattr(up.time, "sleep", lambda s: None)
    yt = fake_yt(Req(99))
    yt.playlistItems.return_value.list.return_value.execute.return_value = {"items": []}
    with pytest.raises(TimeoutError):
        up.upload(yt, {"snippet": {"title": "T"}}, "media")


def test_thumbnail_failure_drops_thumb_style_arm(env, monkeypatch, tmp_path, capsys):
    meta = {"title": "T", "description": "d", "category": "Facts", "file": "v.mp4", "thumbnail": "t.jpg",
            "arms": {"format": "longform_facts", "thumb_style": "words_portrait", "voice": "a"}}
    mp = tmp_path / "meta.json"
    mp.write_text(json.dumps(meta))
    yt = fake_yt(Req(0))
    yt.thumbnails.return_value.set.return_value.execute.side_effect = RuntimeError("403 forbidden")
    monkeypatch.setattr(up, "VIDS", tmp_path / "videos.json")
    monkeypatch.setattr(up, "credentials", lambda: object())
    monkeypatch.setattr(up, "build", lambda *a, **k: yt)
    monkeypatch.setattr(up, "MediaFileUpload", lambda *a, **k: "media")
    monkeypatch.setattr(up.funnel, "after_upload", lambda *a, **k: None)
    monkeypatch.setattr(up.funnel, "watch_next", lambda m, v, *a: m["description"])
    monkeypatch.setattr(up.playlists, "add", lambda *a, **k: None)
    up.main(str(mp))
    rec = json.loads((tmp_path / "videos.json").read_text())[0]
    assert rec["id"] == "vid1" and "thumb_style" not in rec["arms"] and rec["arms"]["format"] == "longform_facts"
    assert "::warning::thumbnail not set" in capsys.readouterr().out


def test_long_video_skipped_when_channel_cannot_upload_long(env, monkeypatch, tmp_path):
    """> 15 min + longUploadsStatus eligible: no videos.insert (YouTube would reject it), status stored for the builders."""
    import long_uploads
    monkeypatch.setattr(long_uploads, "STATE", tmp_path / "lu.json")
    monkeypatch.setattr(long_uploads, "duration", lambda p: 20.5 * 60)
    monkeypatch.setattr(up, "credentials", lambda: None)
    yt = mock.MagicMock()
    yt.channels.return_value.list.return_value.execute.return_value = {"items": [{"status": {"longUploadsStatus": "eligible"}}]}
    monkeypatch.setattr(up, "build", lambda *a, **k: yt)
    monkeypatch.setattr(up, "MediaFileUpload", lambda *a, **k: None)
    meta = tmp_path / "v.json"
    meta.write_text(json.dumps({"file": "v.mp4", "title": "t", "description": "d", "category": "x", "arms": {}, "thumbnail": "v.jpg"}))
    up.main(str(meta))
    assert not yt.videos.return_value.insert.called
    assert not long_uploads.allowed("quiz_long")


def test_a_description_over_5000_bytes_is_shortened_not_refused():
    """019 and 020 in the explained queue had 6,751 and 5,098 bytes: YouTube answers 400, and the picker takes the same script every run."""
    src = "Sources: " + "; ".join(f"Page {i}: https://example.org/{i}" for i in range(300))
    d = up.fit_desc("Intro <b>\n\nWatch next: X https://youtu.be/abc\n\nChapters:\n0:00 One\n1:10:05 Two\n\n" + src + "\n\n#a #b")
    assert len(d.encode()) <= 5000 and "<" not in d and "0:00 One\n1:10:05 Two" in d and "youtu.be/abc" in d and d.endswith("#a #b")
    assert "(shortened)" in d and up.fit_desc("short") == "short"
    assert len(up.fit_desc("é" * 4000).encode()) <= 5000


def test_wikipedia_addresses_go_before_whole_sources_do():
    """Cut from the end, 019 lost every source of Uranus, Neptune and Triton."""
    s = json.loads(next((Path(up.ROOT) / "scripts/longform_explained").glob("*/019.json")).read_text(encoding="utf-8"))["sources"]
    d = up.fit_desc("x" * 1000 + "\n\nSources: " + "; ".join(s) + "\n\n#a")
    assert "; Wikipedia: Space exposure, " in d and "https://science.nasa.gov/neptune/moons/triton/" in d and "Neptune" in d.split("Wikipedia: ")[1]
    assert up.fit_desc("Sources: " + "; ".join(s[:3])).count("https") == 3  # short enough: nothing changes


def test_every_queued_long_form_fits_after_the_upload_adds_its_lines():
    import longform_explained as X
    for p in sorted((Path(up.ROOT) / "scripts/longform_explained/queue").glob("*.json")):
        sc = json.loads(p.read_text(encoding="utf-8"))
        d = "\n\n".join(["Affiliate line " * 20, sc.get("description", sc["hook"]), "Watch next: " + "t" * 100,
                         "Chapters:\n" + "\n".join(f"{X.ts(i * 70)} {c['heading']}" for i, c in enumerate(sc["chapters"])),
                         "Sources: " + "; ".join(sc.get("sources", [])), X.labels(sc)[1]])
        out = up.fit_desc(d)
        assert len(out.encode()) <= 5000 and out.count(":") >= len(sc["chapters"]), p.name
        assert all(c["heading"] in out for c in sc["chapters"]), p.name


def test_tags_stay_under_500_characters():
    t = up.fit_tags(["a b"] * 3 + [f"long tag number {i}" for i in range(60)] + ["z"])
    assert t[0] == "a b" and t.count("a b") == 1 and sum(len(x) + 2 for x in t) + len(t) - 1 <= 502


@pytest.fixture
def one(env, monkeypatch, tmp_path):
    """main() with a fake YouTube: returns (yt, run) where run(meta) uploads and gives the records."""
    yt = fake_yt(Req(0)); monkeypatch.setattr(up, "VIDS", tmp_path / "videos.json"); monkeypatch.setattr(up, "credentials", lambda: object())
    monkeypatch.setattr(up, "build", lambda *a, **k: yt); monkeypatch.setattr(up, "MediaFileUpload", lambda *a, **k: "media")
    monkeypatch.setattr(up.funnel, "after_upload", lambda *a, **k: None); monkeypatch.setattr(up.funnel, "short_desc", lambda m, *a: m["description"])
    monkeypatch.setattr(up.playlists, "add", lambda *a, **k: None); monkeypatch.setattr(up.time, "sleep", lambda s: None)
    monkeypatch.setattr(up, "CH", "facts")
    def run(**kw):
        p = tmp_path / "m.json"; p.write_text(json.dumps({"title": "T", "description": "d", "category": "Facts", "file": "v.mp4", "arms": {}, **kw}))
        up.main(str(p)); return json.loads((tmp_path / "videos.json").read_text())
    return yt, run


def test_a_script_whose_state_was_lost_is_not_uploaded_twice(one, monkeypatch, capsys, tmp_path):
    """12-19: the state push failed after the upload, so the next run would have made the same script again."""
    yt, run = one; monkeypatch.setattr(up, "recent_upload", lambda y, t, m=30: ("first", up.dt.datetime(2026, 12, 19, 14, 17, tzinfo=up.dt.timezone.utc)))
    out = tmp_path / "gh.txt"; monkeypatch.setenv("GITHUB_OUTPUT", str(out))
    assert [v["id"] for v in run(script="155")] == ["first"] and not yt.videos.return_value.insert.called
    assert [v["id"] for v in run(script="155")] == ["first"] and not yt.videos.return_value.insert.called  # known by now: no second record
    assert "::error::NOT uploaded" in capsys.readouterr().out
    rec = json.loads((tmp_path / "videos.json").read_text())[0]
    assert rec["published"] == "2026-12-19T14:17:00+00:00" and rec["arms"]["slot"] == "12-17"  # its own slot and hour, not the retry's
    assert out.read_text() == "new=false\n" * 2  # release, TikTok and Reel steps stay off
    assert [v["id"] for v in run()] == ["first", "vid1"]  # a quiz Short has new questions each time: its title may repeat


def test_only_a_lost_upload_of_the_same_video_counts(one, monkeypatch, tmp_path):
    yt, run = one; monkeypatch.setattr(up, "recent_upload", lambda y, t, m=30: ("other", up.dt.datetime.now(up.dt.timezone.utc)))
    (tmp_path / "videos_facts_long.json").write_text('[{"id": "other"}]')
    assert [v["id"] for v in run(script="155")] == ["vid1"]  # the long-form on the topic has this title, the Short still goes up
    assert not up.once_only({"arms": {"format": "longform_native"}})  # two quizzes, Wed and Sat, may share a title
    for a in ({"script": "012"}, {"special": "newyear-2027"}, {"format": "longform_sleep"}): assert up.once_only({"arms": a})


def test_thumbnail_is_tried_again_and_the_refusal_is_kept(one):
    yt, run = one; ex = yt.thumbnails.return_value.set.return_value.execute
    ex.side_effect = [RuntimeError("503 backend"), None]
    assert "thumb_error" not in run(thumbnail="t.jpg")[-1] and ex.call_count == 2
    ex.side_effect = RuntimeError("HttpError 403 permissions")
    assert "403" in run(thumbnail="t.jpg")[-1]["thumb_error"] and ex.call_count == 3
