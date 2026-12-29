import json, subprocess, sys
from pathlib import Path
import pytest, yaml
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "src"))
import upload_story as S

class Q:
    def __init__(s, r): s.r = r
    def execute(s): return s.r
class YT:
    """A channel with some titles on two pages; `sent` gets what would be uploaded."""
    def __init__(s, handle="@worsethanplanned", titles=()): s.handle, s.titles, s.sent = handle, list(titles), []
    def channels(s): return s
    def playlistItems(s): return P(s)
    def videos(s): return V(s)
    def list(s, **k): return Q({"items": [{"snippet": {"customUrl": s.handle}, "contentDetails": {"relatedPlaylists": {"uploads": "UU"}}}] if s.handle else []})
class P:
    def __init__(s, y): s.y = y
    def list(s, pageToken=None, **k):
        n = int(pageToken or 0); t = s.y.titles[n:n + 1]
        return Q({"items": [{"snippet": {"title": x, "resourceId": {"videoId": f"v{n}"}}} for x in t], **({"nextPageToken": str(n + 1)} if n + 1 < len(s.y.titles) else {})})
class V:
    def __init__(s, y): s.y = y
    def insert(s, part, body, media_body): s.y.sent.append(body); return s
    def next_chunk(s, num_retries=0): return None, {"id": "NEW"}

@pytest.fixture(scope="module")
def film(tmp_path_factory):
    p = tmp_path_factory.mktemp("f") / "a.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=red:s=108x192:d=6", "-f", "lavfi", "-i", "sine=d=6", "-shortest", str(p)], check=True); return p

CASTLE = ROOT / "scripts/stories/castle.json"

def test_uploads_private_by_default_text(film):
    y = YT(titles=["Bank", "Cow"]); assert S.main(CASTLE, film, "private", y) == "NEW"
    b = y.sent[0]; assert b["status"] == {"privacyStatus": "private", "selfDeclaredMadeForKids": False} and b["snippet"]["title"] == json.loads(CASTLE.read_text())["title"]

@pytest.mark.parametrize("handle", ["@bigbrainquiz", ""])
def test_wrong_channel_gets_nothing(film, handle):
    y = YT(handle)
    with pytest.raises(SystemExit): S.main(CASTLE, film, "public", y)
    assert not y.sent

def test_never_twice_also_on_a_later_page(film):
    y = YT(titles=["Bank", "Cow", "why would you hide a castle in a haystack?"]); assert S.main(CASTLE, film, "public", y) == "v2" and not y.sent

def test_public_needs_the_owners_yes(film, tmp_path):
    m = json.loads(CASTLE.read_text()); m.pop("public_ok"); p = tmp_path / "x.json"; p.write_text(json.dumps(m)); y = YT()
    with pytest.raises(SystemExit): S.main(p, film, "public", y)
    assert not y.sent and S.main(p, film, "private", y) == "NEW"

@pytest.mark.parametrize("size", [(1920, 1080, 35, True), (1080, 1920, 181, True), (1080, 1920, 35, False), (1080, 1920, 2, True)])
def test_film_must_be_a_short_with_sound(size):
    with pytest.raises(SystemExit): S.check(json.loads(CASTLE.read_text()), "private", size)

def test_every_story_file_and_the_workflows():
    for p in (ROOT / "scripts/stories").glob("*.json"): m = json.loads(p.read_text()); S.check(m, "private", (1080, 1920, 35, True)); assert m["tag"] and m["file"].endswith(".mp4") and m["tags"]
    w = lambda n: yaml.safe_load((ROOT / ".github/workflows" / n).read_text()); on = lambda d: d.get("on", d.get(True))
    assert "stories" in on(w("youtube-auth.yml"))["workflow_dispatch"]["inputs"]["channel"]["options"]
    assert list(on(w("story-upload.yml"))) == ["workflow_dispatch"]   # never by itself
