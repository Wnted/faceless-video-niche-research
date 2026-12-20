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
