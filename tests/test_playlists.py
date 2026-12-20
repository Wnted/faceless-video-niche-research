import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import playlists


class Exec:
    def __init__(self, fn): self.fn = fn
    def execute(self): return self.fn()


class FakeYT:
    def __init__(self, insert_results, member=False):
        self.results = list(insert_results)  # each: None = ok, or an Exception to raise
        self.member = member
        self.inserts = 0
        self.lists = 0

    def playlistItems(self): return self

    def insert(self, **k):
        def run():
            self.inserts += 1
            r = self.results.pop(0)
            if r: raise r
            return {}
        return Exec(run)

    def list(self, **k):
        def run():
            self.lists += 1
            return {"items": [{"id": "x"}] if self.member else []}
        return Exec(run)


def setup(monkeypatch, tmp_path):
    monkeypatch.setattr(playlists, "has_write_scope", lambda c: True)
    monkeypatch.setattr(playlists, "ROOT", tmp_path)
    monkeypatch.setattr(playlists, "RETRY_S", (0, 0))
    (tmp_path / "state").mkdir()
    (tmp_path / "state" / "playlists_quiz.json").write_text(json.dumps({"playlists": {"Flag Quiz": "PL1"}}))
    monkeypatch.delenv("YT_TOKEN_CHANNEL", raising=False)


META = {"arms": {"format": "flags"}}
E409 = Exception('<HttpError 409 when requesting ... returned "Requested entity already exists">')


def test_409_then_ok_retries(monkeypatch, tmp_path):
    setup(monkeypatch, tmp_path)
    yt = FakeYT([E409, None])
    assert playlists.add(yt, None, "vid", "quiz", META) == "PL1"
    assert yt.inserts == 2 and yt.lists == 1


def test_409_but_already_member(monkeypatch, tmp_path):
    setup(monkeypatch, tmp_path)
    yt = FakeYT([E409], member=True)
    assert playlists.add(yt, None, "vid", "quiz", META) == "PL1"
    assert yt.inserts == 1


def test_409_three_times_gives_up(monkeypatch, tmp_path):
    setup(monkeypatch, tmp_path)
    yt = FakeYT([E409, E409, E409])
    assert playlists.add(yt, None, "vid", "quiz", META) is None
    assert yt.inserts == 3


def test_404_forgets_playlist(monkeypatch, tmp_path):
    setup(monkeypatch, tmp_path)
    yt = FakeYT([Exception("<HttpError 404 playlistNotFound>")])
    assert playlists.add(yt, None, "vid", "quiz", META) is None
    assert json.loads((tmp_path / "state" / "playlists_quiz.json").read_text())["playlists"] == {}


def test_skip_if_member_never_inserts(monkeypatch, tmp_path):
    setup(monkeypatch, tmp_path)
    yt = FakeYT([], member=True)
    assert playlists.add(yt, None, "vid", "quiz", META, skip_if_member=True) == "PL1"
    assert yt.inserts == 0


def test_backfill_skips_dead_and_member(monkeypatch, tmp_path):
    import playlist_backfill as pb
    setup(monkeypatch, tmp_path)
    monkeypatch.setattr(pb, "ROOT", tmp_path)
    (tmp_path / "state" / "videos.json").write_text(json.dumps([{"id": "a", "arms": {"format": "flags"}}, {"id": "9BgcRsURKWA"}]))
    calls = []
    monkeypatch.setattr(playlists, "add", lambda yt, c, vid, ch, meta, skip_if_member=False: calls.append((vid, ch, skip_if_member)) or "PL1")
    out = pb.run("quiz", yt=object())
    assert calls == [("a", "quiz", True)] and out == [("a", "PL1")]
    assert pb.run("quiz", dry=True) == [("a", "Flag Quiz")]
