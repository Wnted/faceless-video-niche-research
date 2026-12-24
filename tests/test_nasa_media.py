"""Library providers nasa: and blender: (src/nasa_media.py, src/blender_library.py). No network: downloads are faked."""
import subprocess, sys
from pathlib import Path
import numpy as np
import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import blender_library as B, clip_source as CS, facts, nasa_media as N

BASE = {"title": "Test world", "shows": "a grey ball", "credit": "NASA/JPL", "center": "JPL", "caption": "A test picture.", "file": N.FILES + "/image/T1/T1~orig.jpg",
        "media_type": "image", "orientation": "square", "w": 2000, "h": 2000, "is_artist_concept": False}


@pytest.fixture
def lib(monkeypatch, tmp_path):
    """Library with a photo T1, a concept T2, a video V1 and a file that is gone (G1); the fake download serves local files."""
    yy, xx = np.mgrid[0:1200, 0:1200]; ball = ((xx - 600) ** 2 + (yy - 600) ** 2 < 500 ** 2) * 160
    Image.fromarray(ball.astype(np.uint8)).convert("RGB").resize((2000, 2000)).save(tmp_path / "ball.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=1920x1080:d=8:r=30", "-pix_fmt", "yuv420p", str(tmp_path / "v.mp4")], check=True)
    e = {"T1": dict(BASE), "T2": {**BASE, "is_artist_concept": True, "credit": "NASA/JPL-Caltech", "file": N.FILES + "/image/T2/T2~orig.jpg"},
         "V1": {**BASE, "media_type": "video", "start": 1, "length": 5, "w": 1920, "h": 1080, "orientation": "landscape", "file": N.FILES + "/video/V1/V1~orig.mp4"}, "G1": {**BASE, "file": N.FILES + "/image/G1/gone.jpg"}}
    monkeypatch.setitem(N._lib, str(N.DATA), e); calls = []
    monkeypatch.setattr(N, "download", lambda u: calls.append(u) or (None if "gone" in u else tmp_path / ("v.mp4" if u.endswith("mp4") else "ball.png")))
    monkeypatch.setattr(CS, "SOURCES", []); monkeypatch.setattr(CS, "NOTES", {}); monkeypatch.setattr(facts, "LAST_SOURCES", set(), raising=False)
    return e, calls


def first(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True)
    w, h = map(int, subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x", str(path)], capture_output=True, text=True).stdout.strip().split("x"))
    return np.frombuffer(r.stdout, np.uint8).reshape(h, w)


def test_unlisted_id_is_refused_without_any_download(lib, tmp_path):
    assert CS.resolve("nasa:PIA99999", 1, str(tmp_path), True) is None and lib[1] == []


def test_missing_file_returns_none_and_credits_nobody(lib, tmp_path):
    assert CS.resolve("nasa:G1", 1, str(tmp_path), True) is None and "nasa:G1" not in CS.NOTES


@pytest.mark.parametrize("land,shape", [(True, (1080, 1920)), (False, (1920, 1080))])
def test_still_keeps_the_whole_planet_on_black(lib, tmp_path, land, shape):
    a = first(CS.resolve("nasa:T1", 1, str(tmp_path), land)); assert a.shape == shape
    ys, xs = np.where(a > 80); assert ys.min() > 5 and ys.max() < shape[0] - 5 and xs.min() > 5 and xs.max() < shape[1] - 5
    assert abs((xs.max() - xs.min()) - (ys.max() - ys.min())) < 12  # still round


def test_credits_are_collected(lib, tmp_path):
    for s in ("nasa:T1", "nasa:T2"): CS.row(CS.resolve(s, .5, str(tmp_path), True), "pinned", "line", 0)
    assert facts.credit() == "Video clips: NASA/JPL and NASA/JPL-Caltech (artist's concept)."
    assert CS.NOTES["nasa:T1"]["url"] == "https://images.nasa.gov/details/T1"


@pytest.mark.parametrize("land", [True, False])
@pytest.mark.parametrize("aid", ["T2", "V1"])
def test_artist_concept_always_carries_its_label(lib, tmp_path, land, aid):
    e = lib[0][aid]; e["is_artist_concept"] = False; (tmp_path / "a").mkdir(); (tmp_path / "b").mkdir()
    plain = first(CS.resolve("nasa:" + aid, 1, str(tmp_path / "a"), land)).astype(int); e["is_artist_concept"] = True
    lab = first(CS.resolve("nasa:" + aid, 1, str(tmp_path / "b"), land)).astype(int)
    W, H = lab.shape[1], lab.shape[0]; box = np.asarray(N.label_layer(W, H))[:, :, 3] > 200
    assert box.sum() > 1500 and lab[box].mean() > 200 and lab[box].mean() > plain[box].mean() + 40
    assert "artist's concept" in CS.NOTES["nasa:" + aid]["source"] and CS.NOTES["nasa:" + aid]["title"].startswith(N.LABEL)
    e["is_artist_concept"] = None; assert CS.resolve("nasa:" + aid, 1, str(tmp_path), land) is None   # unclear = refused


def test_plate_says_what_a_real_picture_is(lib, tmp_path):
    e = lib[0]["T2"]; e["is_artist_concept"] = False; (tmp_path / "a").mkdir(); (tmp_path / "b").mkdir()
    plain = first(CS.resolve("nasa:T2", 1, str(tmp_path / "a"), True)).astype(int); e["plate"] = "A later test, 2017"
    a = first(CS.resolve("nasa:T2", 1, str(tmp_path / "b"), True)).astype(int); box = np.asarray(N.label_layer(1920, 1080, e["plate"]))[:, :, 3] > 200
    assert a[box].mean() > plain[box].mean() + 40 and "concept" not in CS.NOTES["nasa:T2"]["source"]
    for bad in ("", "x" * 41, 3): e["plate"] = bad; assert N.problem("T2", e)
    e["plate"] = "A later test"; e["is_artist_concept"] = True; assert N.problem("T2", e)   # the artist label must never be replaced


LONG_TITLE = "Why This Distant World Has Diamond Rain Falling All Day"


@pytest.mark.parametrize("seed,kw,extra", [(176, {"badge": "FACT", "labels": "on"}, {}), (7, {"cap_size": "small", "ending": "comment_q"}, {"question": {"a": "Yes", "b": "No"}})])
def test_concept_label_stays_readable_on_a_real_short(lib, tmp_path, monkeypatch, kw, extra, seed):
    """A Short with every overlay facts.build can draw (title on top, hook card, badge, chip, captions, question): nothing may cover the plate."""
    monkeypatch.setattr(CS, "STATE", tmp_path / "state"); monkeypatch.setattr(sys, "argv", ["make_video.py", "--channel", "facts"])
    sc = {"id": "t", "topic": "x", "title": LONG_TITLE, "hook": "Hook line spoken first here", "hook_text": "A LONG HOOK TEXT THAT FILLS FOUR WHOLE LINES HERE", "hook_clips": ["nasa:T2"],
          "lines": [{"text": "Gravity jumps quickly over happy planets", "label": "ONE LABEL", "visual": "x", "clips": ["nasa:T2"]}], **extra}
    def make(name, plate):   # the same Short with and without the plate
        with monkeypatch.context() as m:
            if not plate: m.setattr(N, "label_layer", lambda W, H: Image.new("RGBA", (W, H)))
            facts.build(sc, "x", 0, tmp_path / name, lambda *a: np.zeros(int(1.3 * 24000), np.float32) + .01, seed, cta=False, title_bar="persistent", **{"badge": None, **kw})
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(tmp_path / name), "-vf", "fps=4", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
        return np.frombuffer(r, np.uint8).reshape(-1, 1920, 1080).astype(int)
    a, b = make("a.mp4", True), make("b.mp4", False); assert len(a) == len(b) >= 10
    for t, (f, g) in enumerate(zip(a, b)):
        ys, xs = np.where(np.abs(f - g)[1425:1600] > 60); ys += 1425; assert len(ys) > 1500, f"frame {t}: the plate is hidden"   # the letters
        y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
        assert y1 - y0 < 60 and 250 < x1 - x0 < 380 and y1 < 1550, (t, y0, y1, x0, x1)                      # whole, above the player's texts
        assert g[y0 - 4:y1 + 5, x0 - 6:x1 + 7].max() < 90, f"frame {t}: other text over the plate"          # T2 is black sky there


@pytest.mark.parametrize("change", [
    {"caption": "Image credit: ESO/S. Brunier"}, {"caption": "Photo courtesy of John Smith, astrophotographer"}, {"caption": "Credit: ESA/Webb, ESA only"}, {"credit": "Not NASA"},
    {"title": "NASA insignia", "caption": "The NASA meatball logo"}, {"caption": "Artwork of a planet"}, {"caption": "A painting of Saturn"}, {"caption": "illustrated by someone"},
    {"caption": "Animated flyover created from data"}, {"caption": "Image credit: ESO/M. Kornmesser", "credit": "NASA"}, {"credit": "NASA/John Smith Photography"},
    {"caption": "Photo courtesy of Fred Espenak"}, {"caption": "This artwork shows a black hole"}, {"caption": "An artist imagines the surface"}, {"caption": "Seen with the Keck telescope."},
    {"caption": "Image by Jane Doe"}, {"caption": "Credit: NASA/JPL\nCredit: Jane Doe"}, {"caption": "Credits: "}, {"w": 1000, "h": 1000}, {"w": "2000"}, {"w": None}, {"credit": 5}, {"title": ["x"]},
    {"caption": "Astronaut John Doe floats outside."}, {"caption": "A crew member works during a spacewalk", "people_ok_because": True}, {"focus": "middle"}, {"focus": [2, 0]}, {"grow": "x"}, {"rights_ok_because": True}, {"not_concept_because": "yes", "caption": "Artwork"},
    {"media_type": "video", "length": "9"}, {"media_type": "video", "length": True}, {"media_type": "video", "length": 9, "start": "0"}, {"media_type": "video", "length": 9, "w": 1280, "h": 720}])
def test_what_the_reviewers_got_through_is_refused(change):
    assert N.problem("T1", {**BASE, **change})


def test_normal_nasa_captions_pass_and_reasons_are_limited():
    ok = lambda **c: N.problem("T1", {**BASE, **c})
    assert ok(caption="Taken by Voyager 2. Image credit: NASA/JPL-Caltech/Space Science Institute") is None and ok(credit="NASA, ESA, CSA, and STScI") is None
    assert ok(caption="Image courtesy of NASA/JPL-Caltech") is None and ok(caption="A simulated view.", not_concept_because="real mosaic, colours only stretched") is None
    assert ok(caption="Seen during a spacewalk.", people_ok_because="empty truss, nobody in the picture") is None and N.problem("Full Moon’s 2", BASE) is None
    assert all(N.problem(i, BASE) for i in ("../x", "a/b", "a  b", " a", "..", ".a")) and N.page("FD 20 3").endswith("/FD%2020%203")
    names = "NASA, ESA, J. Hester and A. Loll (Arizona State University)"; why = "both names are the Hubble observers"
    assert "J. Hester" in ok(credit=names) and ok(credit=names, rights_ok_because=why) is None
    assert ok(credit="NASA/ESO", rights_ok_because=why) and ok(caption="Credit: ESO", rights_ok_because=why) and ok(caption="(c) Jane", rights_ok_because=why)   # no excuse for these


def test_another_file_than_the_reviewed_one_is_refused(lib, tmp_path):
    lib[0]["T1"]["w"] = 2400
    assert CS.resolve("nasa:T1", 1, str(tmp_path), True) is None


@pytest.mark.parametrize("change,why", [
    ({"credit": "ESA/Hubble"}, "NASA is not"), ({"credit": "NASA/ESO"}, "ESO"), ({"caption": "Image copyright J. Doe."}, "third-party"), ({"caption": "© 2017 Somebody"}, "third-party"),
    ({"caption": "This artist's concept shows a star."}, "artist concept"), ({"w": 700}, "too small"), ({"file": "https://example.com/a.jpg"}, "images-assets"), ({"shows": ""}, "no shows"),
    ({"media_type": "video"}, "approved stretch"), ({"is_artist_concept": "yes"}, "true or false")])
def test_rules_fail_closed(change, why):
    assert N.problem("T1", BASE) is None and why in (N.problem("T1", {**BASE, **change}) or "")


def test_every_listed_asset_passes_the_rules():
    lib = N.json.loads(N.DATA.read_text(encoding="utf-8"))["assets"]
    assert {k: N.problem(k, e) for k, e in lib.items() if N.problem(k, e)} == {}


def test_download_rejects_a_cut_off_file(monkeypatch, tmp_path):
    class R:
        ok, status_code, headers = True, 200, {"Content-Length": "90000"}
        def __enter__(s): return s
        def __exit__(s, *a): pass
        def iter_content(s, n): yield b"x" * 50000
    monkeypatch.setattr(N, "CACHE", tmp_path / "c"); monkeypatch.setattr(N.requests, "get", lambda *a, **k: R())
    assert N.download(N.FILES + "/image/a/a.jpg") is None and list((tmp_path / "c").iterdir()) == []
    R.headers = {"Content-Length": "50000"}; assert N.download(N.FILES + "/image/a/a.jpg").stat().st_size == 50000


def test_docs_list_every_spec(lib, tmp_path):
    N.docs(tmp_path / "d.md"); t = (tmp_path / "d.md").read_text(encoding="utf-8")
    assert all(f"`nasa:{k}`" in t for k in lib[0]) and all(f"`blender:{k}`" in t for k in B.SHOTS) and "**Artist concept.**" in t


def test_every_blender_shot_has_its_file_and_loops():
    for k in B.SHOTS:
        a, p = first(B.FILES / f"{k}.mp4").astype(int), B.FILES / f"{k}.mp4"; assert a.shape == (1080, 1920)
        z = subprocess.run(["ffmpeg", "-v", "error", "-sseof", "-0.05", "-i", str(p), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
        assert np.abs(a - np.frombuffer(z, np.uint8).reshape(1080, 1920)).mean() < 2, k
        v = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-vf", "scale=8:6:flags=area", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
        v = np.frombuffer(v, np.uint8).reshape(-1, 6, 8).astype(int); assert len(v) == B.SECONDS * 30
        assert np.abs(v[12:] - v[:-12]).max() < 30, f"{k}: a part of the picture blinks"   # 0.4 s; a rejected star shot had 120, the good ones 3 to 16


def test_blender_fetch(tmp_path):
    dur = lambda p: float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)], capture_output=True, text=True).stdout)
    for land in (True, False): assert 5 <= dur(CS.resolve("blender:saturn", 5, str(tmp_path), land)) < 5 + B.KEY + 2
    assert abs(dur(CS.resolve("blender:saturn", 90, str(tmp_path), True)) - 60) < .2   # the whole loop
    assert CS.NOTES["blender:saturn"]["source"] == "our own 3D drawings"
    assert CS.resolve("blender:nope", 5, str(tmp_path), True) is None and CS.resolve("blender:../audio/x", 5, str(tmp_path), True) is None
