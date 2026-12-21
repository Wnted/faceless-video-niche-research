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
    (tmp_path / "state" / "videos_facts.json").write_text(json.dumps([{"id": "a", "category": "space"}, {"id": "9BgcRsURKWA"}]))
    calls = []
    monkeypatch.setattr(playlists, "add", lambda yt, c, vid, ch, meta, skip_if_member=False: calls.append((vid, ch, skip_if_member)) or "PL1")
    out = pb.run("facts", yt=object())
    assert calls == [("a", "facts", True)] and out == [("a", "PL1")]
    assert pb.run("facts", dry=True) == [("a", "Space & Nature Facts")]


# ---- quiz Shorts playlist naming (2026-12-21) ----
import learn

PACKS = json.loads((Path(__file__).resolve().parent.parent / "data" / "worksheet_packs.json").read_text())["packs"]


def qtitle(meta, ch="quiz"):
    return playlists.playlist_for(ch, meta)[1]


def test_every_quiz_format_has_a_fixed_playlist():
    want = {"flags": "Flag Quiz", "fakeflag": "Flag Quiz", "emoji": "Emoji Quiz", "worksheet": "Worksheet Quiz"}
    for fmt in learn.QUIZ_FORMATS:
        t = qtitle({"arms": {"format": fmt}, "category": "some pack name"})
        assert t == want.get(fmt, "Trivia Quiz"), (fmt, t)
        assert t in playlists.QUIZ_CANON and t[0].isupper()
    assert qtitle({"arms": {"format": "emoji_movies"}, "category": "emoji"}) == "Emoji Quiz"
    assert qtitle({"arms": {"format": "listfill"}, "category": "Baby Animals"}) == "Trivia Quiz"
    assert qtitle({"arms": {}, "category": "emoji"}) == "Trivia Quiz"


def test_worksheet_packs_never_name_a_playlist():
    for p in PACKS:
        t = qtitle({"arms": {"format": "worksheet", "category": p["name"]}, "category": p["name"]})
        if p["id"] in ("flags_by_sight", "real_or_fake_flags", "flags_world"):
            assert t == "Flag Quiz", p
        elif p["id"].startswith("emoji_"):
            assert t == "Emoji Quiz", p
        else:
            assert t == "Worksheet Quiz", p
        assert p["name"] not in t, (p, t)
        assert t[0].isupper()
    assert qtitle({"arms": {"format": "worksheet", "pack": "flags_world"}}) == "Flag Quiz"


def test_facts_and_longform_unchanged():
    assert qtitle({"arms": {"format": "longform_quiz"}}, "quiz_long") == "Trivia Quiz Compilations"
    assert qtitle({"arms": {"format": "longform"}}, "quiz") == "Trivia Quiz Compilations"
    assert playlists.playlist_for("facts", {"category": "space"})[1] == "Space & Nature Facts"
    assert playlists.playlist_for("facts", {"category": "brain"})[1] == "Human Body Facts"
    assert playlists.playlist_for("facts_long", {})[1] == "Facts Compilations"
    assert playlists.playlist_for("facts_es", {"category": "historia"})[1] == "Datos curiosos de historia"
    assert playlists.playlist_for("motivation", {"category": "stoic"})[1] == "Stoic Wisdom"
    assert playlists.playlist_for("other", {"category": "cats"})[1] == "Cats Videos"


class World:
    """Stateful fake YouTube: playlists {id: {title, desc, privacy, items: [(item_id, video_id)]}}; counts writes."""
    def __init__(self, pls):
        self.pls, self.writes, self.n = pls, [], 0

    def playlists(self): return PlApi(self)
    def playlistItems(self): return ItApi(self)


class PlApi:
    def __init__(self, w): self.w = w

    def list(self, part, id=None, mine=None, maxResults=50):
        w = self.w
        def run():
            ids = [id] if id else list(w.pls)
            return {"items": [{"id": i, "snippet": {"title": w.pls[i]["title"], "description": w.pls[i]["desc"]},
                               "status": {"privacyStatus": w.pls[i]["privacy"]}} for i in ids if i in w.pls]}
        return Exec(run)

    def update(self, part, body):
        def run():
            self.w.writes.append(("update", body))
            p = self.w.pls[body["id"]]
            p["title"], p["desc"], p["privacy"] = body["snippet"]["title"], body["snippet"]["description"], body["status"]["privacyStatus"]
            return {}
        return Exec(run)

    def insert(self, part, body):
        def run():
            self.w.n += 1
            pid = f"PLnew{self.w.n}"
            self.w.writes.append(("create", body["snippet"]["title"]))
            self.w.pls[pid] = {"title": body["snippet"]["title"], "desc": body["snippet"]["description"], "privacy": "public", "items": []}
            return {"id": pid}
        return Exec(run)

    def delete(self, id):
        def run():
            self.w.writes.append(("delete", id)); del self.w.pls[id]; return {}
        return Exec(run)


class ItApi:
    def __init__(self, w): self.w = w

    def list(self, part, playlistId, maxResults=50, videoId=None, pageToken=None):
        def run():
            if playlistId not in self.w.pls:
                raise Exception("<HttpError 404 playlistNotFound>")
            its = [(i, v) for i, v in self.w.pls[playlistId]["items"] if videoId in (None, v)]
            return {"items": [{"id": i, "snippet": {"resourceId": {"videoId": v}}} for i, v in its]}
        return Exec(run)

    def insert(self, part, body):
        def run():
            sn = body["snippet"]
            self.w.n += 1
            self.w.writes.append(("add", sn["resourceId"]["videoId"], sn["playlistId"]))
            self.w.pls[sn["playlistId"]]["items"].append((f"it{self.w.n}", sn["resourceId"]["videoId"]))
            return {}
        return Exec(run)

    def delete(self, id):
        def run():
            self.w.writes.append(("remove", id))
            for p in self.w.pls.values():
                p["items"] = [(i, v) for i, v in p["items"] if i != id]
            return {}
        return Exec(run)


def test_backfill_remap_renames_once_and_is_idempotent(monkeypatch, tmp_path):
    import playlist_backfill as pb
    setup(monkeypatch, tmp_path)
    monkeypatch.setattr(pb, "ROOT", tmp_path)
    monkeypatch.setattr(playlists, "_pack_ids", None)  # pack table must load from the repo even with ROOT patched
    cache = {"Trivia Quiz Compilations": "PLc", "Flag Quiz": "PLf", "Trivia Quiz": "PLt", "emoji Quiz": "PLe", "Bible Quiz": "PLb"}
    (tmp_path / "state" / "playlists_quiz.json").write_text(json.dumps({"playlists": cache}))
    w = World({"PLc": {"title": "Trivia Quiz Compilations", "desc": "d", "privacy": "public", "items": [("i1", "L1")]},
               "PLf": {"title": "Flag Quiz", "desc": "d", "privacy": "public", "items": [("i2", "F1")]},
               "PLt": {"title": "Trivia Quiz", "desc": "d", "privacy": "public", "items": [("i3", "T1"), ("i4", "W1")]},
               "PLe": {"title": "emoji Quiz", "desc": "old desc", "privacy": "unlisted", "items": [("i5", "E1")]},
               "PLb": {"title": "Bible Quiz", "desc": "d", "privacy": "public", "items": [("i6", "W2")]},
               "PLhand": {"title": "My own list", "desc": "", "privacy": "public", "items": [("i7", "T1")]}})
    vids = [{"id": "F1", "arms": {"format": "flags"}}, {"id": "E1", "arms": {"format": "emoji"}},
            {"id": "T1", "arms": {"format": "trivia"}}, {"id": "W1", "arms": {"format": "worksheet", "category": "Bible"}},
            {"id": "W2", "arms": {"format": "worksheet", "category": "Bible"}},
            {"id": "W3", "arms": {"format": "worksheet", "category": "Flags"}}, {"id": "X", "dud": "gone", "arms": {}}]
    (tmp_path / "state" / "videos.json").write_text(json.dumps(vids))
    (tmp_path / "state" / "videos_quiz_long.json").write_text(json.dumps([{"id": "L1", "arms": {"format": "longform_quiz"}}]))

    plan = pb.remap("quiz", w, None, dry=True)
    assert w.writes == [] and ("rename", "emoji Quiz", "Emoji Quiz") in plan
    out = pb.run("quiz", w, None)
    upd = [x for x in w.writes if x[0] == "update"]
    assert len(upd) == 1 and upd[0][1]["snippet"] == {"title": "Emoji Quiz", "description": "old desc"}
    assert upd[0][1]["status"] == {"privacyStatus": "unlisted"}
    titles = {p["title"]: [v for _, v in p["items"]] for p in w.pls.values()}
    assert titles["Emoji Quiz"] == ["E1"] and titles["Flag Quiz"] == ["F1", "W3"]
    assert sorted(titles["Worksheet Quiz"]) == ["W1", "W2"] and titles["Trivia Quiz"] == ["T1"]
    assert titles["My own list"] == ["T1"]  # not the bot's: never touched
    assert "Bible Quiz" not in titles  # emptied bot playlist deleted
    st = json.loads((tmp_path / "state" / "playlists_quiz.json").read_text())["playlists"]
    assert "emoji Quiz" not in st and st["Emoji Quiz"] == "PLe" and "Bible Quiz" not in st and "Worksheet Quiz" in st
    assert dict(out)["W1"] == "Worksheet Quiz"
    n = len(w.writes)
    assert pb.remap("quiz", w, None, dry=True) == []
    pb.run("quiz", w, None)
    assert len(w.writes) == n  # second run: zero writes
