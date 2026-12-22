import copy, datetime as dt, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import funnel, channel_layout
channel_layout.time.sleep = lambda s: None  # skip the read-back waits in tests


class Req:
    def __init__(s, f): s.f = f
    def execute(s): return s.f()


class HttpError403(Exception):
    pass


class YT:
    """Fake YouTube client: channels (brandingSettings), channelSections, videos (status + tags). No network."""
    def __init__(s, missing=(), tags=None, sections_403=False, branding=None, sections=None):
        s.missing, s.tags, s.sections_403 = set(missing), tags or {}, sections_403
        s.branding = branding if branding is not None else {
            "channel": {"title": "Big Brain Quiz", "country": "US", "defaultLanguage": "en", "description": "old",
                        "keywords": "old", "unsubscribedTrailer": "OLDTRAILER", "defaultTab": "Featured"},
            "watch": {"textColor": "#fff"}}
        s.sections = sections if sections is not None else [
            {"id": "S0", "snippet": {"type": "recentUploads", "position": 0}}]
        s.updates, s.inserts, s.section_deletes = [], [], []

    def channels(s): return Ch(s)
    def channelSections(s): return Sec(s)
    def videos(s): return Vid(s)
    def commentThreads(s): return s


class Ch:
    def __init__(s, y): s.y = y
    def list(s, part, mine):
        assert part == "brandingSettings" and mine
        return Req(lambda: {"items": [{"id": "UC123", "brandingSettings": copy.deepcopy(s.y.branding)}]})
    def update(s, part, body):
        assert part == "brandingSettings"
        def go():
            s.y.updates.append(copy.deepcopy(body)); s.y.branding = copy.deepcopy(body["brandingSettings"]); return body
        return Req(go)


class Sec:
    def __init__(s, y): s.y = y
    def _gate(s):
        if s.y.sections_403: raise HttpError403("<HttpError 403 'channelSections write forbidden'>")
    def list(s, part, mine):
        return Req(lambda: (s._gate(), {"items": copy.deepcopy(s.y.sections)})[1])
    def insert(s, part, body):
        def go():
            s._gate(); s.y.inserts.append(body); s.y.sections.insert(0, dict(body, id=f"N{len(s.y.inserts)}")); return body
        return Req(go)
    def delete(s, id):
        return Req(lambda: s.y.section_deletes.append(id))
    def update(s, part, body):
        raise AssertionError("existing sections must never be changed")


class Vid:
    def __init__(s, y): s.y = y
    def list(s, part, id):
        return Req(lambda: {"items": [{"id": i, "status": {"uploadStatus": "processed", "privacyStatus": "public"},
                                       "snippet": {"description": "d", "tags": s.y.tags.get(i, [])}}
                                      for i in id.split(",") if i not in s.y.missing]})
    def update(s, part, body):
        return Req(lambda: body)


def setup(tmp_path, monkeypatch, cur="LF2", recs=None):
    monkeypatch.setattr(funnel, "VDIR", tmp_path); monkeypatch.setattr(funnel, "STATE", tmp_path / "funnel.json")
    monkeypatch.setattr(channel_layout, "ROOT", tmp_path)
    monkeypatch.setenv("CHANNEL", "quiz"); monkeypatch.setenv("YT_LANG", "en"); monkeypatch.delenv("YT_TOKEN_CHANNEL", raising=False)
    (tmp_path / "state").mkdir()
    (tmp_path / "state" / "playlists_quiz.json").write_text(json.dumps({"playlists": {
        "Trivia Quiz Compilations": "PLlongform", "Flag Quiz": "PLflags"}}))
    (tmp_path / "videos_quiz_long.json").write_text(json.dumps(recs if recs is not None else [
        {"id": "LF1", "published": "2026-11-20T14:00:00+00:00", "title": "a"},
        {"id": "LF2", "published": "2026-11-25T14:00:00+00:00", "title": "b"}]))
    funnel.save({"quiz": {"id": cur, "title": "b", "lang": "en", "comment": "c", "commented": True}})


TAGS = {"LF1": ["trivia quiz", "quiz", "general knowledge quiz", "History Quiz"],
        "LF2": ["Trivia Quiz", "quiz", "pub quiz"]}


def test_update_keeps_every_branding_key_and_sets_trailer(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch)
    monkeypatch.setattr(channel_layout, "season_tag", lambda now: None)
    y = YT(tags=TAGS)
    before = copy.deepcopy(y.branding)
    r = channel_layout.apply("quiz", y)
    assert len(y.updates) == 1 and y.updates[0]["id"] == "UC123"
    sent = y.updates[0]["brandingSettings"]
    for k, v in before.items():
        assert k in sent
    for k in before["channel"]:
        assert k in sent["channel"], k
    assert sent["channel"]["title"] == "Big Brain Quiz" and sent["channel"]["country"] == "US"
    assert sent["channel"]["defaultLanguage"] == "en" and sent["watch"] == {"textColor": "#fff"}
    assert sent["channel"]["unsubscribedTrailer"] == funnel.current("quiz", y)["id"] == "LF2"
    assert sent["channel"]["description"].endswith(
        "Full-length quizzes every Wed + Sat: https://www.youtube.com/playlist?list=PLlongform")
    assert len(sent["channel"]["description"].split("\n\n")[0].split("\n")) == 2
    assert sent["channel"]["keywords"].split('" ')[0] == '"trivia quiz'  # most common first, multi-word quoted
    assert " quiz " in f" {sent['channel']['keywords']} "
    assert r["ok"] and r["trailer"] == "LF2" and r["desc_changed"] and r["error"] is None
    assert funnel.load()["layout"]["quiz"]["trailer"] == "LF2"
    assert funnel.load()["quiz"]["id"] == "LF2"  # funnel entry untouched by the layout log


def test_nothing_changed_sends_no_update_and_section_inserted_once(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch)
    monkeypatch.setattr(channel_layout, "season_tag", lambda now: None)
    y = YT(tags=TAGS)
    r1 = channel_layout.apply("quiz", y)
    assert r1["section"] == "inserted" and len(y.inserts) == 1
    ins = y.inserts[0]
    assert ins["snippet"] == {"type": "singlePlaylist", "position": 0} and ins["contentDetails"]["playlists"] == ["PLlongform"]
    r2 = channel_layout.apply("quiz", y)
    assert len(y.updates) == 1  # second run: branding already right, no channels.update
    assert len(y.inserts) == 1 and r2["section"] == "exists" and r2["ok"] and not r2["desc_changed"]
    assert y.section_deletes == [] and any(s["id"] == "S0" for s in y.sections)  # other sections untouched


def test_existing_section_is_not_duplicated(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch)
    y = YT(sections=[{"id": "X", "snippet": {"type": "singlePlaylist", "position": 3},
                      "contentDetails": {"playlists": ["PLlongform"]}}])
    assert channel_layout.apply("quiz", y)["section"] == "exists" and y.inserts == []


def test_sections_403_still_updates_trailer(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch)
    monkeypatch.setattr(channel_layout, "season_tag", lambda now: None)
    y = YT(tags=TAGS, sections_403=True)
    r = channel_layout.apply("quiz", y)
    assert y.branding["channel"]["unsubscribedTrailer"] == "LF2"
    assert r["section"] == "failed" and not r["ok"] and "403" in r["error"] and r["trailer"] == "LF2"
    assert funnel.load()["layout"]["quiz"]["section"] == "failed"


def test_dead_longform_is_never_the_trailer(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch)
    monkeypatch.setattr(channel_layout, "season_tag", lambda now: None)
    y = YT(missing={"LF2"})  # newest long-form deleted by YouTube
    channel_layout.apply("quiz", y)
    assert y.branding["channel"]["unsubscribedTrailer"] == "LF1"
    # nothing live at all: the old (dead) trailer goes, no dead id is set
    setup2 = tmp_path / "videos_quiz_long.json"
    recs = json.loads(setup2.read_text())
    y2 = YT(missing={"LF1", "LF2", "OLDTRAILER"})
    funnel.save({"quiz": {"id": "LF1", "title": "a", "lang": "en", "commented": True}})
    channel_layout.apply("quiz", y2)
    assert y2.branding["channel"].get("unsubscribedTrailer") is None
    assert y2.branding["channel"]["title"] == "Big Brain Quiz"
    assert recs  # records file still there


def test_seasonal_episode_preferred_in_its_window(tmp_path, monkeypatch):
    recs = [{"id": "XMAS", "published": "2026-12-20T14:00:00+00:00", "arms": {"special": "christmas-2026"}},
            {"id": "LF2", "published": "2026-12-21T14:00:00+00:00"}]
    setup(tmp_path, monkeypatch, recs=recs)
    y = YT()
    assert channel_layout.pick_trailer("quiz", y, dt.datetime(2026, 12, 21, tzinfo=dt.timezone.utc)) == "XMAS"
    assert channel_layout.pick_trailer("quiz", y, dt.datetime(2026, 12, 27, tzinfo=dt.timezone.utc)) == "LF2"
    assert channel_layout.pick_trailer("quiz", YT(missing={"XMAS"}), dt.datetime(2026, 12, 21, tzinfo=dt.timezone.utc)) == "LF2"
    assert channel_layout.season_tag(dt.datetime(2027, 1, 1)) == "newyear-2027"
    assert channel_layout.season_tag(dt.datetime(2026, 12, 26)) == "newyear-2027"
    assert channel_layout.season_tag(dt.datetime(2026, 11, 14)) is None
    assert channel_layout.season_tag(dt.datetime(2026, 11, 30)) == "christmas-2026"
    assert channel_layout.season_tags(dt.datetime(2026, 12, 23)) == ["newyear-2027", "christmas-2026"]
    assert channel_layout.season_tag(dt.datetime(2027, 1, 13)) == "valentines-2027"
    assert channel_layout.season_tag(dt.datetime(2027, 2, 15)) == "stpatricks-2027"  # opens the day after Valentine's
    assert channel_layout.season_tags(dt.datetime(2027, 1, 13)) == ["valentines-2027", "superbowl-2027"]
    assert channel_layout.season_tags(dt.datetime(2027, 1, 6)) == ["superbowl-2027"]
    assert channel_layout.season_tags(dt.datetime(2027, 1, 5)) == []
    assert channel_layout.season_tags(dt.datetime(2027, 2, 14)) == ["valentines-2027", "superbowl-2027"]
    assert channel_layout.season_tags(dt.datetime(2027, 1, 9)) == ["superbowl-2027"]
    # St. Patrick's Feb 15-Mar 17; Easter (Mar 28 2027) Mar 1-Mar 28, the nearer event first where they overlap
    assert channel_layout.season_tags(dt.datetime(2027, 2, 28)) == ["stpatricks-2027"]
    assert channel_layout.season_tags(dt.datetime(2027, 3, 1)) == ["stpatricks-2027", "easter-2027"]
    assert channel_layout.season_tags(dt.datetime(2027, 3, 17)) == ["stpatricks-2027", "easter-2027"]
    assert channel_layout.season_tags(dt.datetime(2027, 3, 18)) == ["easter-2027"]
    assert channel_layout.season_tags(dt.datetime(2027, 3, 28)) == ["easter-2027"]
    assert channel_layout.season_tags(dt.datetime(2027, 3, 29)) == []
    assert channel_layout.season_tags(dt.datetime(2028, 4, 16)) == ["easter-2028"]  # Easter 2028 = Apr 16
    assert channel_layout.season_tags(dt.datetime(2028, 3, 19)) == []  # 2028: St. Patrick's closed, Easter opens Mar 20
    assert channel_layout.season_tags(dt.datetime(2028, 3, 20)) == ["easter-2028"]


def test_refresh_calls_layout_and_survives_failure(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch)
    (tmp_path / "videos.json").write_text(json.dumps([{"id": "S1"}]))
    called = []
    monkeypatch.setattr(channel_layout, "apply", lambda ch, yt: called.append(ch))
    assert funnel.refresh("quiz", 20, YT()) == 1 and called == ["quiz"]
    def boom(ch, yt): raise RuntimeError("layout exploded")
    monkeypatch.setattr(channel_layout, "apply", boom)
    assert funnel.refresh("quiz", 20, YT()) == 1  # layout error swallowed, refresh result unchanged


def test_selftest():
    old = (funnel.VDIR, funnel.STATE)
    try:
        channel_layout.selftest()
    finally:
        funnel.VDIR, funnel.STATE = old


def test_out_of_season_special_is_not_the_trailer(tmp_path, monkeypatch):
    # funnel.current() still points at the Christmas quiz in January: the newest regular episode is featured instead
    recs = [{"id": "LF1", "published": "2026-12-10T14:00:00+00:00"},
            {"id": "XMAS", "published": "2026-12-20T14:00:00+00:00", "arms": {"special": "christmas-2026"}}]
    setup(tmp_path, monkeypatch, cur="XMAS", recs=recs)
    jan = dt.datetime(2027, 1, 11, tzinfo=dt.timezone.utc)
    assert channel_layout.pick_trailer("quiz", YT(), jan) == "LF1"
    assert channel_layout.pick_trailer("quiz", YT(missing={"LF1"}), jan) == "XMAS"  # nothing regular live: special stays
    assert channel_layout.pick_trailer("quiz", YT(), dt.datetime(2026, 12, 21, tzinfo=dt.timezone.utc)) == "XMAS"


def test_channel_without_long_playlist_gets_no_section(tmp_path, monkeypatch):
    # facts_es long-forms land in topic playlists (mostly Shorts): never feature one of those as "the long-form"
    setup(tmp_path, monkeypatch)
    (tmp_path / "state" / "playlists_facts_es.json").write_text(json.dumps({"playlists": {"Datos curiosos": "PLshorts"}}))
    (tmp_path / "videos_facts_es_long.json").write_text(json.dumps([{"id": "LF2", "published": "2026-11-25"}]))
    funnel.save({"facts_es": {"id": "LF2", "title": "b", "lang": "es", "commented": True}})
    y = YT()
    r = channel_layout.apply("facts_es", y)
    assert r["section"] == "no_playlist" and y.inserts == []
    assert "PLshorts" not in json.dumps(y.updates)


def test_keywords_strip_angle_brackets(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch)
    y = YT(tags={"LF1": ["<b>quiz</b>", "fun"], "LF2": ["fun", "<>"]})
    assert channel_layout.keywords("quiz", y) == "fun bquiz/b"



def test_lowercase_section_type_is_not_duplicated(tmp_path, monkeypatch):
    # the live API returns "singleplaylist" (seen 2026-12-21 on the quiz channel)
    setup(tmp_path, monkeypatch)
    y = YT(sections=[{"id": "X", "snippet": {"type": "singleplaylist", "position": 0},
                      "contentDetails": {"playlists": ["PLlongform"]}}])
    assert channel_layout.apply("quiz", y)["section"] == "exists" and y.inserts == []
