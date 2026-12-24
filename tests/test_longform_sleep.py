"""Sleep documentaries: header parsing, defaults, order, used-episode skip, unique openings, pinned clips, two crons a week."""
import datetime as dt, itertools, json, re, sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import catchup, longform_sleep as L, report

SENT = re.compile(r"(?<=[.!?])\s+")
PARA = "This is a calm first sentence about the thing itself. " * 6


def write(d, name, head="", body=None):
    (d / "clips").mkdir(exist_ok=True); (d / "clips" / f"{name}.json").write_text("{}")
    p = d / f"{name}.md"
    p.write_text(f"# The {name} story\n{head}\n## One\nvisuals: a b, c d\n\n{body or PARA}\n\n## Two\nvisuals: e f\n\n{PARA}\n", encoding="utf-8")
    return p


@pytest.fixture
def box(tmp_path, monkeypatch):
    monkeypatch.setattr(L, "SLEEP_DIR", tmp_path); monkeypatch.setattr(L, "STATE", tmp_path / "state.json")
    monkeypatch.setattr(L, "EP_WORDS", 10)
    return tmp_path


def test_header_parsing(box):
    ep = L.load_episode(write(box, "007-x", "order: 7\ntitle: Why X | {length} Space Documentary for Sleep\nalt_title: Alt\n"
                              "thumb_text: X FADES\nintro: First one: here. Second one.\nintro_visual: big star\ntags: a, b c\n"
                              "sources:\n- NASA: https://nasa.gov/x\n- ESA: https://esa.int/y\n"))
    assert (ep["order"], ep["alt_title"], ep["thumb_text"], ep["intro_visual"]) == (7, "Alt", "X FADES", "big star")
    assert ep["name"] == "The 007-x story" and ep["title"].startswith("Why X | {length}")
    assert ep["intro"] == "First one: here. Second one." and ep["tags"] == ["a", "b c"]
    assert ep["sources"] == ["NASA: https://nasa.gov/x", "ESA: https://esa.int/y"]
    assert [c["title"] for c in ep["chapters"]] == ["One", "Two"]


def test_defaults_without_headers(box):
    ep = L.load_episode(write(box, "008-plain"))
    assert ep["order"] == 50 and ep["title"] == "The 008-plain story | {length} Documentary for Sleep"
    assert ep["intro_visual"] == "a b" and ep["thumb_text"] and ep["intro"] and ep["sources"] == [] and ep["tags"] == []
    text = json.dumps(ep) + L.describe(ep, [(0, "Intro")])
    for old in ("FACTS TO FALL ASLEEP", "calm ocean waves", "MINUTES OF CALM", "Get comfortable", "#asmr"):
        assert old.lower() not in text.lower()


def test_visuals_apply_to_the_paragraphs_below(box):
    ep = L.load_episode(write(box, "009-v", body=f"{PARA}\n\nvisuals: ring nebula\n{PARA}"))
    vis = [l["visual"] for l in ep["chapters"][0]["lines"]]
    k = vis.index("ring nebula")
    assert set(vis[:k]) == {"a b", "c d"} and set(vis[k:]) == {"ring nebula"}


def test_order_then_file_name_and_used_skip(box):
    write(box, "001-a", "order: 9"); write(box, "002-b", "order: 2"); write(box, "003-c", "order: 9")
    seen = []
    for _ in range(4):
        ep = L.next_episode(); seen.append(ep and ep["id"])
        L.STATE.write_text(json.dumps({"made": [{"episode": x} for x in seen] + [{"title": "an old mix, no episode"}]}))
    assert seen == ["002-b", "001-a", "003-c", None]


def test_not_before_holds_the_queue_and_lets_nothing_jump_ahead(box):
    write(box, "001-a", "order: 9"); write(box, "002-b", "order: 2\nnot_before: 2026-12-25")
    assert L.next_episode("2026-12-23") is None and L.next_episode("2026-12-24") is None  # catchup.py on merge day finds nothing
    assert L.next_episode("2026-12-25")["id"] == "002-b" and L.next_episode("2026-12-23", test=True)["id"] == "002-b"
    L.STATE.write_text(json.dumps({"made": [{"episode": "002-b"}]})); assert L.next_episode("2026-12-23")["id"] == "001-a"


def test_episode_without_approved_clips_is_never_picked(box):
    write(box, "001-a", "order: 1"); write(box, "002-b", "order: 2"); (box / "clips" / "001-a.json").unlink()
    assert L.next_episode()["id"] == "002-b" and L.next_episode(test=True)["id"] == "001-a"


def test_upload_refuses_a_used_episode(box, monkeypatch):
    import long_uploads
    monkeypatch.setattr(long_uploads, "allowed", lambda ch: True)
    write(box, "002-b"); L.STATE.write_text(json.dumps({"made": [{"episode": "002-b"}]}))
    monkeypatch.setattr(sys, "argv", ["x", "--episode", "002", "--unused"])
    with pytest.raises(SystemExit, match="uploaded before"): L.main()


def test_first_upload_is_not_before_friday():
    if "002-how-stars-live-and-die" in L.used_episodes(): pytest.skip("002 is out")
    assert L.next_episode("2026-12-24") is None and L.next_episode("2026-12-25")["id"].startswith("002")


def test_ocean_takes_new_years_day_and_the_forest_the_tuesday_after(tmp_path, monkeypatch):
    ids = {e["id"][:3]: e["id"] for e in L.episodes()}; made = [ids[i] for i in ("002", "010") if i in ids]
    monkeypatch.setattr(L, "STATE", tmp_path / "sleep.json")
    out = lambda *more: L.STATE.write_text(json.dumps({"made": [{"episode": i} for i in made + list(more)]}))
    out(); assert L.next_episode("2026-12-31") is None and L.next_episode("2027-01-01")["id"] == ids["001"]
    out(ids["001"]); assert L.next_episode("2027-01-04") is None and L.next_episode("2027-01-05")["id"] == ids["006"]


def test_ocean_and_forest_have_every_picture_pinned_and_nasa_stills_are_nasas_own():
    import nasa_media
    for name in ("001-deep-ocean", "006-a-forest-through-the-seasons"):
        ep = L.load_episode(L.SLEEP_DIR / f"{name}.md"); d = json.loads((L.SLEEP_DIR / "clips" / f"{name}.json").read_text(encoding="utf-8"))
        assert {x["visual"] for c in ep["chapters"] for x in c["lines"]} <= set(d["pins"]) and len(d["clips"]) >= 350, name
        for i, m in d["clips"].items():
            if i.startswith("nasa:"): assert "NASA" in m["by"] and not nasa_media.OTHERS.search(m["by"]) and not nasa_media.THIRD.search(m["by"]), i


def test_planets_take_tuesday_29_december_and_no_earlier_day(tmp_path, monkeypatch):
    ids = {e["id"][:3]: e["id"] for e in L.episodes()}
    monkeypatch.setattr(L, "STATE", tmp_path / "sleep.json"); L.STATE.write_text(json.dumps({"made": [{"episode": ids["002"]}]}))
    for day in ("2026-12-25", "2026-12-26", "2026-12-28"): assert L.next_episode(day) is None, day  # nothing else moves up either
    assert L.next_episode("2026-12-29")["id"] == ids["010"]
    L.STATE.write_text(json.dumps({"made": []})); assert L.next_episode("2026-12-29")["id"] == ids["002"]  # 002 failed on Friday: it stays first


def test_short_episode_does_not_stall_the_queue(box, monkeypatch):
    monkeypatch.setattr(L, "EP_WORDS", 150)
    write(box, "001-short", "order: 1"); write(box, "002-long", "order: 2", body=PARA * 4)
    assert L.next_episode()["id"] == "002-long"


def test_real_episodes_order_and_headers():
    eps = L.episodes(); ids = [e["id"][:3] for e in eps]
    assert ids[:4] == ["002", "010", "001", "006"] and [i for i in ids if i in ("003", "004", "005")] == ["003", "004", "005"]
    subject = {"002": "Space", "001": "Ocean", "006": "Nature", "003": "History", "004": "History", "005": "History"}
    for e in eps:
        t = e["title"].replace("{length}", "1.5 Hour")
        assert re.fullmatch(r".+ \| \{length\} \w+ Documentary for Sleep", e["title"]) and len(t) <= 100, e["id"]
        if e["id"][:3] in subject: assert f" {subject[e['id'][:3]]} Documentary" in t
        assert 2 <= len(e["thumb_text"].split()) <= 4, e["id"]
        assert 2 <= len(SENT.split(e["intro"])) <= 3, e["id"]
        assert e["sources"] and all("https://" in s for s in e["sources"]), e["id"]
        assert not re.search("[\u2013\u2014]", (L.SLEEP_DIR / f"{e['id']}.md").read_text(encoding="utf-8")), e["id"]


def test_openings_share_no_sentence():
    eps = {e["id"]: {s.lower() for s in SENT.split(e["intro"])} for e in L.episodes()}
    for a, b in itertools.combinations(eps, 2):
        assert not eps[a] & eps[b], (a, b)
    assert "get comfortable" not in " ".join(itertools.chain(*eps.values()))


def test_length_word_and_timestamps():
    assert [L.length_word(m * 60) for m in (45, 56, 64, 74, 91, 118, 135)] == \
        ["45 Minute", "1 Hour", "1 Hour", "1 Hour", "1.5 Hour", "2 Hour", "2 Hour"]
    assert [L.stamp_of(s) for s in (0, 307, 3599, 3849)] == ["0:00", "5:07", "59:59", "1:04:09"]


def test_description(box):
    ep = L.load_episode(write(box, "010-d", "intro: Hello there. Bye.\nsources:\n- NASA: https://nasa.gov/x"))
    d = L.describe(ep, [(0.0, "Intro"), (20.4, "One"), (3700, "Two")], "Stock video: Pixabay.")
    assert "0:00 Intro\n0:20 One\n1:01:40 Two" in d and "- NASA: https://nasa.gov/x" in d
    assert "AI voice" in d and "researched and checked" in d and "#asmr" not in d and "Stock video: Pixabay." in d
    assert "Sources and" not in L.describe(dict(ep, sources=[]), [(0, "Intro")])

    long = L.describe(ep, [(0, "Intro")], "Credits: " + "; ".join(f"Somebody number {i}" for i in range(400)))
    assert len(long.encode()) <= 4500 and long.endswith("and others.\n\n#sleep #documentary") and "- NASA:" in long


def spoken(ch):
    """What a chapter says after its title card, in render order."""
    out = []
    for part, card in L.parts_of(ch):
        out += ([] if card else [{"text": part["hook"], "visual": part["hook_visual"]}]) + part["lines"]
    return [(l["text"], l["visual"]) for l in out]


@pytest.mark.parametrize("n", range(2, 3 * L.PART + 3))
def test_parts_keep_every_line_once_and_in_order(n):
    ch = {"topic": "calm", "title": "T", "hook": "T.", "hook_text": "T", "hook_visual": "v0",
          "lines": [{"text": f"line {i}", "visual": f"v{i}"} for i in range(n)]}
    parts = [p for p, _ in L.parts_of(ch)]
    assert spoken(ch) == [(f"line {i}", f"v{i}") for i in range(n)]
    assert all(p["lines"] for p in parts) and all(len(p["lines"]) <= L.PART + 1 for p in parts)
    assert [c for _, c in L.parts_of(ch)] == [True] + [False] * (len(parts) - 1)


def test_every_real_chapter_is_read_whole():
    for e in L.episodes():
        for c in e["chapters"]:
            assert spoken(c) == [(l["text"], l["visual"]) for l in c["lines"]], (e["id"], c["title"])


def clips(box, monkeypatch, data, dead=()):
    (box / "clips").mkdir(exist_ok=True); (box / "clips" / "ep.json").write_text(json.dumps(data))
    calls = []

    def search(q, dur, tmp, used, *a):
        calls.append(q); used.add(("pb", 100 + len(calls))); return Path("searched.mp4")
    c = L.Clips("ep", box, search)

    def fetch(cid):
        if cid in dead: raise RuntimeError("404")
        return Path(cid)
    monkeypatch.setattr(c, "fetch", fetch)
    return c, calls


def test_pinned_clips_rotate_and_prefer_long_enough(box, monkeypatch):
    c, calls = clips(box, monkeypatch, {"pins": {"nebula": ["pb:1", "nasa:2", "pb:3"]},
                                        "clips": {"pb:1": {"url": "u", "sec": 20}, "nasa:2": {"url": "u", "sec": 0, "by": "NASA/ESA"}, "pb:3": {"url": "u", "sec": 5}}})
    got = [str(c("nebula", 9, box, set())) for _ in range(3)]
    assert got == ["pb:1", "nasa:2", "pb:3"] and not calls  # the 5 s clip last
    assert "NASA/ESA" in c.credit() and "Pixabay" in c.credit()


def test_approved_clips_are_never_repicked_and_keep_their_id(box, monkeypatch):
    CS = L.CS
    monkeypatch.setattr(L.facts, "pexels_clip", None); monkeypatch.setattr(CS, "REPICK_BUDGET", 2)
    c, _ = clips(box, monkeypatch, {"pins": {"night": ["pb:1", "pb:2"]}, "clips": {i: {"url": "u", "sec": 20, "by": "A", "page": "p"} for i in ("pb:1", "pb:2")}})
    c.install(); assert L.facts.pexels_clip is c
    monkeypatch.setattr(CS, "look", lambda *a: (1.0, None, 1.0))  # near-black: facts.build would ask for another one
    path = c("night", 9, box, set()); budget = [CS.REPICK_BUDGET]
    got = CS.vet(path, None, lambda: c("night", 9, box, set()), budget)
    assert got[0] == path and len(c.log) == 1 and CS.spec_of(path) == "pb:1" and CS.NOTES["pb:1"]["creator"] == "A"


def test_episode_without_pins_keeps_the_normal_repicks(box, monkeypatch):
    monkeypatch.setattr(L.facts, "pexels_clip", None); monkeypatch.setattr(L.CS, "REPICK_BUDGET", 2)
    c = L.Clips("no-file", box, lambda *a: None).install()
    assert L.facts.pexels_clip is c and L.CS.REPICK_BUDGET == 2


def test_dead_pin_falls_back_to_search_without_banned_or_repeated_clips(box, monkeypatch):
    c, calls = clips(box, monkeypatch, {"pins": {"sun": ["pb:1"]}, "clips": {"pb:1": {"url": "u", "sec": 20}}, "avoid": ["pb:666"]}, dead={"pb:1"})
    used = set(); assert str(c("sun", 9, box, used)) == "searched.mp4" and calls == ["sun"] and ("pb", 666) in used
    used = set(); c("moon", 9, box, used)
    assert ("pb", 101) in used  # shown before in this episode
    assert [x["how"] for x in c.log] == ["searched", "searched"]


def test_term_with_only_dead_pins_reuses_an_approved_picture(box, monkeypatch):
    m = lambda i: {"url": "u", "sec": 0, "by": "NASA"}
    c, calls = clips(box, monkeypatch, {"pins": {"mars": [f"nasa:{i}" for i in range(6)], "road": ["pb:1"]},
                                        "clips": {**{f"nasa:{i}": m(i) for i in range(6)}, "pb:1": {"url": "u", "sec": 20}}}, dead={"pb:1"})
    for _ in range(6): c("mars", 9, box, set())
    assert str(c("road", 9, box, set())) == "nasa:2" and not calls  # not one of the last three cuts, and no stock search
    assert c.log[-1]["how"] == "pinned again" and c.log[-1]["id"] == "nasa:2"


def test_busy_clip_server_is_asked_again(box, monkeypatch):
    waits, codes = [], [429, 429, 200]
    class R:
        content = b"x"
        def __init__(self, code): self.status_code, self.ok = code, code == 200
        def raise_for_status(self): assert self.ok
    monkeypatch.setattr(L.facts.requests, "get", lambda u, **k: R(codes.pop(0))); monkeypatch.setattr(L.time, "sleep", waits.append)
    monkeypatch.setattr(L.facts, "_probe_ok", lambda p: True)
    (box / "clips").mkdir(exist_ok=True); (box / "clips" / "ep.json").write_text(json.dumps({"clips": {"pb:1": {"url": "https://x/1", "sec": 9}}}))
    assert L.Clips("ep", box).fetch("pb:1").read_bytes() == b"x" and waits == [10, 30]


def test_nasa_still_falls_back_to_the_original_size(box, monkeypatch):
    url = "https://images-assets.nasa.gov/image/A/A~large.jpg"
    (box / "clips").mkdir(exist_ok=True); (box / "clips" / "ep.json").write_text(json.dumps({"clips": {"nasa:A": {"url": url}}}))
    asked = []

    class R:
        def __init__(self, ok): self.ok, self.content = ok, b"x"
        def raise_for_status(self):
            if not self.ok: raise RuntimeError("403")
    monkeypatch.setattr(L.facts.requests, "get", lambda u, **k: asked.append(u) or R(False))
    with pytest.raises(RuntimeError): L.Clips("ep", box).fetch("nasa:A")
    assert [u.rsplit("~")[-1] for u in asked] == ["large.jpg", "orig.jpg", "medium.jpg"]


def test_framed_nasa_still_is_cropped_kept_whole_and_labelled(box, monkeypatch):
    import io, subprocess
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (1000, 1000), (255, 255, 255)); d = ImageDraw.Draw(im)  # a white slide mount around a planet on black
    d.rectangle([100, 100, 899, 899], fill=(0, 0, 0)); d.ellipse([200, 200, 799, 799], fill=(200, 120, 40))
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=95)

    class R:
        ok, content = True, buf.getvalue()
        def raise_for_status(self): pass
    monkeypatch.setattr(L.facts.requests, "get", lambda u, **k: R())
    m = {"url": "https://images-assets.nasa.gov/image/A/A~large.jpg", "sec": 0, "frame": {"crop": [.11, .11, .89, .89]}}
    (box / "clips").mkdir(exist_ok=True)
    (box / "clips" / "ep.json").write_text(json.dumps({"clips": {"nasa:A": m, "nasa:B": dict(m, concept=True)}}))
    c, shots = L.Clips("ep", box), []
    for i in ("nasa:A", "nasa:B"):
        png = box / f"{i[-1]}.png"; subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(c.fetch(i)), "-frames:v", "1", str(png)], check=True)
        shots.append(Image.open(png).convert("RGB"))
    a, b = shots
    assert a.size == (1920, 1080) and max(max(a.getpixel(p)) for p in ((5, 5), (960, 5), (1914, 540), (5, 1074), (960, 1074))) < 30  # no white mount, top and bottom of the planet inside
    assert a.getpixel((960, 540))[0] > 170
    from PIL import ImageChops
    box_ = ImageChops.difference(a, b).convert("L").point(lambda v: 255 * (v > 60)).getbbox()
    assert box_ and box_[0] < 250 and box_[1] > 850 and box_[2] < 800  # the "Artist's concept" plate, bottom left


def test_museum_picture_is_cropped_downloaded_once_and_called_historical_art(box, monkeypatch):
    import io, subprocess
    from PIL import Image
    im = Image.new("RGB", (1600, 900), (200, 30, 30)); im.paste((30, 200, 30), (800, 0, 1600, 900)); buf = io.BytesIO(); im.save(buf, "JPEG", quality=95); asked = []

    class R:
        ok, content = True, buf.getvalue()
        def raise_for_status(self): pass
    monkeypatch.setattr(L.facts.requests, "get", lambda u, **k: asked.append(u) or R())
    m = {"url": "https://images.metmuseum.org/a.jpg", "sec": 0, "by": "Canaletto", "page": "https://www.metmuseum.org/1", "collection": "The Metropolitan Museum of Art, New York"}
    crop = lambda x: {**m, "frame": {"crop": [x, .25, x + .5, .75]}}
    (box / "clips").mkdir(exist_ok=True); (box / "clips" / "ep.json").write_text(json.dumps({"clips": {
        "pd:met-1-a": crop(0), "pd:met-1-b": crop(.5), "pd:met-2": {**m, "by": "Unknown maker", "page": "p2"}}}))
    c = L.Clips("ep", box)
    for i, green in (("pd:met-1-a", False), ("pd:met-1-b", True)):
        png = box / "x.png"; subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(c.fetch(i)), "-frames:v", "1", str(png)], check=True)
        shot = Image.open(png).convert("RGB"); p = shot.getpixel((960, 540)); assert shot.size == (1920, 1080) and (p[1] > p[0]) == green
    assert len(asked) == 1  # two crops of one museum file
    c.log = [{"id": i} for i in ("pd:met-1-a", "pd:met-1-b", "pd:met-2")]; text = c.credit()
    assert "historical art" in text and "public domain" in text and text.endswith("By Canaletto.") and "NASA" not in text and "Stock" not in text


def test_own_drawing_is_read_from_the_repository_and_named_in_the_credit(box, monkeypatch):
    import subprocess
    from PIL import Image
    monkeypatch.setattr(L, "ROOT", box); (box / "assets").mkdir(exist_ok=True)
    im = Image.new("RGB", (1920, 1080), (200, 40, 40)); im.paste((40, 40, 200), (960, 0, 1920, 1080)); im.save(box / "assets" / "a.webp")
    monkeypatch.setattr(L.facts.requests, "get", lambda *a, **k: pytest.fail("a drawing is never downloaded"))
    half = {"file": "assets/a.webp", "sec": 20, "frame": {"crop": [.5, .25, 1, .75], "fit": "cover"}}
    (box / "clips").mkdir(exist_ok=True)
    (box / "clips" / "ep.json").write_text(json.dumps({"note": "Drawn in code.", "pins": {"q": ["art:a.2"]}, "clips": {"art:a.2": half, "art:out": {"file": "assets/../b.webp"}}}))
    c = L.Clips("ep", box); png = box / "a.png"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(c("q", 5, box, set())), "-frames:v", "1", str(png)], check=True)
    px = Image.open(png).convert("RGB"); assert px.size == (1920, 1080) and px.getpixel((20, 540))[2] > 150 > px.getpixel((20, 540))[0]
    assert "made for this video" in c.credit() and "not photographs" in c.credit() and "NASA" not in c.credit() and c.credit().endswith("Drawn in code.")
    with pytest.raises(RuntimeError): c.fetch("art:out")


def test_nasa_video_pin_uses_the_approved_stretch(box, monkeypatch):
    import nasa_media
    class R:
        ok, content = True, b"x"
        def raise_for_status(self): pass
    monkeypatch.setattr(L.facts.requests, "get", lambda u, **k: R()); monkeypatch.setattr(L.facts, "_probe_ok", lambda p: True); got = []
    monkeypatch.setattr(nasa_media, "video_clip", lambda src, out, sec, land, e: got.append((sec, land, e["start"], e["length"], e["is_artist_concept"])) or out.write_bytes(b"v"))
    (box / "clips").mkdir(exist_ok=True)
    (box / "clips" / "ep.json").write_text(json.dumps({"clips": {"nasa:V": {"url": "https://x/V~large.mp4", "sec": 12.6, "start": 56.4, "video": True}}}))
    assert L.Clips("ep", box).fetch("nasa:V").exists() and got == [(12.6, True, 56.4, 12.6, False)]


def test_planets_pins_are_nasas_own_and_concepts_are_marked():
    import nasa_media
    sys.path.insert(0, str(ROOT / "tools"))
    import sleep_lint as S
    d = json.loads((ROOT / "scripts/sleep/clips/010-a-slow-tour-of-the-planets.json").read_text(encoding="utf-8"))
    caps = json.loads((ROOT / "scripts/sleep/sources/010-a-slow-tour-of-the-planets.captions.json").read_text(encoding="utf-8"))
    for i, m in d["clips"].items():
        if not i.startswith("nasa:"): continue
        assert "NASA" in m["by"] and not nasa_media.THIRD.search(m["by"]), i
        cap = caps[i[5:]]; why = m.get("rights_ok_because", "")  # NASA's own record decides, not the credit we typed
        assert not nasa_media.THIRD.search(" ".join(cap.values())) and (len(why.split()) >= 4 or not S.owner_in(cap)), i
        if re.search(r"artist|illustration|\(concept", m["title"], re.I): assert m.get("concept"), i


def test_line_with_its_own_clips_shows_them_in_order(box, monkeypatch):
    m = {"url": "u", "sec": 0, "by": "NASA"}
    data = {"pins": {"roll call": ["nasa:mars", "nasa:venus"]}, "lines": {"Saturn is": ["nasa:saturn", "nasa:rings"]},
            "clips": {f"nasa:{i}": m for i in ("mars", "venus", "saturn", "rings")}}
    ch = lambda: [{"lines": [{"text": "Saturn is pale.", "visual": "roll call"}, {"text": "Mars is red.", "visual": "roll call"}]}]
    c, calls = clips(box, monkeypatch, data); a, b = c.place(ch())[0]["lines"]
    assert b["visual"] == "roll call"
    for _ in range(3): c(b["visual"], 9, box, set())  # used pins do not change the order of the line
    assert [str(c(a["visual"], 9, box, set())) for _ in range(3)] == ["nasa:saturn", "nasa:rings", "nasa:saturn"] and not calls
    c, calls = clips(box, monkeypatch, data, dead={"nasa:saturn", "nasa:rings"}); a = c.place(ch())[0]["lines"][0]
    assert str(c(a["visual"], 9, box, set())) == "nasa:mars" and not calls  # a dead one: an approved clip of the script's own term


def test_download_waits_are_limited_for_the_whole_render(box, monkeypatch):
    c = L.Clips("no-file", box, lambda *a: None); slept, asked = [], []
    monkeypatch.setattr(L.time, "sleep", slept.append)

    def down(u, timeout): asked.append(u); raise L.facts.requests.ConnectionError("reset")
    monkeypatch.setattr(L.facts.requests, "get", down)
    for _ in range(40):
        with pytest.raises(L.facts.requests.ConnectionError): c.get("u")
    assert sum(slept) <= c.WAIT_MAX and slept[:3] == [10, 30, 60] and len(asked) == 40 + len(slept)
    ok = type("R", (), {"status_code": 200, "ok": True})(); answers = [L.facts.requests.Timeout("slow"), ok]; c.waited = 0

    def second(u, timeout):
        x = answers.pop(0)
        if isinstance(x, Exception): raise x
        return x
    monkeypatch.setattr(L.facts.requests, "get", second); assert c.get("u") is ok


def test_pin_files_are_complete():
    for p in (ROOT / "scripts" / "sleep" / "clips").glob("*.json"):
        d = json.loads(p.read_text(encoding="utf-8")); ep = L.load_episode(next(L.SLEEP_DIR.glob(f"**/{p.stem}.md")))  # held/ too
        terms = {ep["intro_visual"]} | {l["visual"] for c in ep["chapters"] for l in c["lines"]}
        assert terms <= set(d["pins"]), terms - set(d["pins"])
        for q, ids in d["pins"].items():
            assert ids and all((ROOT / d["clips"][i]["file"]).is_file() if i.startswith("art:") else d["clips"][i]["url"].startswith("https://") for i in ids), q
            assert not set(ids) & set(d.get("avoid", [])), q
        assert all(c.get("by") for i, c in d["clips"].items() if i.startswith("nasa:"))
        for i, c in d["clips"].items():  # every museum picture carries its rights: who made it, where it hangs, its number, licence and page
            if not i.startswith("pd:"): continue
            assert all(c.get(k) for k in ("by", "title", "collection", "accession", "licence", "page")) and "CC0" in c["licence"], i
            assert c["url"].split("/")[2] in ("api.nga.gov", "images.metmuseum.org") and c["page"].split("/")[2] in ("www.nga.gov", "www.metmuseum.org") and c["sec"] == 0 and "frame" in c, i


def test_two_crons_a_week_reach_catchup_and_report(monkeypatch):
    assert catchup.crons_of("longform-sleep.yml") == ["23 15 * * 2,5"]
    for day in (22, 25):  # Tue 22 and Fri 25 Dec 2026: a dropped run is dispatched once the grace has passed
        now = dt.datetime(2026, 12, day, 22, 0, tzinfo=dt.timezone.utc); sent = []
        monkeypatch.setattr(catchup, "NOW", now)
        monkeypatch.setattr(catchup, "LONG", {"longform-sleep.yml": ("none.json", "sleep")})
        monkeypatch.setattr(catchup, "api", lambda path, data=None: sent.append((path, data)) if data else {"workflow_runs": []})
        catchup.longform()
        assert sent == [("actions/workflows/longform-sleep.yml/dispatches", {"ref": "main", "inputs": {"upload": "true", "catchup": "true"}})]
    start = dt.datetime(2026, 12, 21, tzinfo=dt.timezone.utc)
    wf = report.WF_DIR / "longform-sleep.yml"
    assert sum(report.cron_fires(c, start, start + dt.timedelta(days=7)) for c in report.workflow_crons(wf)) == 2
    assert report.FORMAT_WF["longform_sleep"] == "longform-sleep.yml"


def test_ancient_rome_is_fully_pinned_and_waits_for_its_day():
    import datetime as dt
    p = next((ROOT / "scripts/sleep").glob("003-*.md")); ep = L.load_episode(p); d = json.loads((ROOT / "scripts/sleep/clips" / f"{p.stem}.json").read_text())
    used = {l["visual"] for c in ep["chapters"] for l in c["lines"] if l.get("visual")} | {ep["intro_visual"]}
    assert used <= set(d["pins"]) and len(used) > 300 and "not_before: 2027-01-19" in p.read_text()
    assert not [i for i in d["clips"] if not i.startswith(("art:", "pb:"))]  # drawings of our own and free stock clips only
    assert all((ROOT / c["file"]).resolve().is_relative_to(ROOT / "assets/rome") for i, c in d["clips"].items() if i.startswith("art:"))


def test_life_of_the_sun_waits_for_15_january_before_rome(tmp_path, monkeypatch):
    ids = {e["id"][:3]: e["id"] for e in L.episodes()}
    monkeypatch.setattr(L, "STATE", tmp_path / "sleep.json")
    order = [e["id"][:3] for e in L.episodes()]; assert order.index("013") < order.index("003") < order.index("004")
    L.STATE.write_text(json.dumps({"made": [{"episode": e["id"]} for e in L.episodes() if e["order"] < 14]}))
    assert L.next_episode("2027-01-14") is None and L.next_episode("2027-01-15")["id"] == ids["013"]
