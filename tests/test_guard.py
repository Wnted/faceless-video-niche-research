"""Run: python tests/test_guard.py  (stdlib only)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import guard as G


def fp(title="Why cats purr 12", hook=0, look=0, voice="a", theme="0", clip="cat"):
    return G.fingerprint(title, hook, look, voice, theme, clip)


def test_title_pattern():
    assert G.title_pattern("5 Facts about Mars #space #shorts") == G.title_pattern("9 Facts about Venus #x")
    assert G.title_pattern("Short") != G.title_pattern("Short but a very much longer title here")


def test_match_threshold():
    hist = [fp()]
    assert G.too_similar(fp(), hist)                                   # 6/6
    assert G.too_similar(fp(voice="b", clip="dog"), hist)              # 4/6
    assert not G.too_similar(fp(title="Different thing entirely", voice="b", clip="dog"), hist)  # 3/6 is fine


def test_title_pattern_cap():
    hist = [fp(hook=i % 3, look=i % 3, voice=str(i), theme=str(i), clip=str(i)) for i in range(6)]
    assert G.too_similar(fp(hook=7, look=7, voice="x", theme="x", clip="x"), hist)  # same title pattern 6 times
    assert not G.too_similar(fp(hook=7, look=7, voice="x", theme="x", clip="x"), hist[:5])


def test_reroll_clears():
    hist = [fp(voice="a", hook=0, look=0, theme="0")]
    mk = lambda p: fp(title="Other title words here", voice=p["voice"], hook=p["hook"], look=p["look"], theme=p["theme"], clip="cat")
    cur = {"voice": "a", "hook": 0, "look": 0, "theme": "0"}
    ch = {"voice": ["a", "b", "c"], "hook": [0, 1, 2], "look": [0, 1, 2], "theme": ["0", "1"]}
    pick, f, log = G.reroll(mk, ch, cur, hist, 123)
    assert not G.too_similar(f, hist) and log and pick != cur
    assert G.reroll(mk, ch, cur, [], 123)[2] == []                      # nothing to avoid: untouched
    assert G.reroll(mk, ch, cur, hist, 123)[0] == pick                  # deterministic for a seed


def test_reroll_never_blocks_and_derives_seed():
    hist = [fp(hook=h, look=l, voice="a") for h in range(3) for l in range(3)]   # exhausts the space
    mk = lambda p: fp(voice="a", hook=p["seed"] % 3, look=(p["seed"] // 3) % 3)
    pick, f, log = G.reroll(mk, {"seed": None}, {"seed": 1}, hist, 5)
    assert isinstance(pick["seed"], int) and log and "least similar" in log[0] or not G.too_similar(f, hist)


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f(); print("ok", n)
