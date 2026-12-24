"""Absurd 3D stories: script rules, times, captions, sounds, the switch, the written rule and the place in make_video. No Blender, no voice."""
import copy, hashlib, json, random, re, sys
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import pytest
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import absurd_core as C
import absurd_shorts as A
import absurd_sfx as X
import absurd_beat as B

S = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(C.QUEUE.glob("*.json"))}
ONE = S["abs-001"]


@pytest.mark.parametrize("sid", sorted(S))
def test_script(sid):
    s = S[sid]; pl = A.rough(s); assert s["id"] == sid and C.check(s) == []
    lens = [p["b"] - p["a"] for p in pl["shots"]]; assert 35 <= pl["total"] <= 60 and len(lens) >= 15 and max(lens) <= 5 and sum(lens) / len(lens) <= 3.2
    assert pl["shots"][0]["a"] == 0 and pl["shots"][-1]["b"] == pl["total"] and all(x["b"] == y["a"] for x, y in zip(pl["shots"], pl["shots"][1:]))
    assert all(1 <= len(t.split()) <= 3 and 0 <= a < b <= pl["total"] + .13 for a, b, t, *_ in (B if s.get("bpm") else A).captions(s, pl))
    import sfx
    names = {x[1] for l in s["lines"] for x in l.get("sfx") or []}; assert len(names) >= 8 and all(n in X.NAMES or (sfx.AUDIO / f"{n}.wav").exists() for n in names)


def test_captions_say_every_word():
    for s in S.values():
        for l in s["lines"]: assert [w for c in A.chunks(l["text"]) for w in c] == l["text"].split()


def test_no_shot_twice_and_none_unused():
    used = [x[0] for s in S.values() for l in s["lines"] for x in l["shots"]]; sets = re.findall(r'base\("(\w+)"\)', (ROOT / "src/absurd_energy.py").read_text()); assert len(used) == len(set(used)) and set(used) | set(sets) == set(C.scenes())


def test_check_catches():
    def bad(f): s = copy.deepcopy(ONE); f(s); return " ".join(C.check(s))
    assert "unknown shot" in bad(lambda s: s["lines"][3].update(shots=[["nope", 0]])) and "used twice" in bad(lambda s: s["lines"][3].update(shots=s["lines"][2]["shots"]))
    assert "different shots" in bad(lambda s: s.update(lines=s["lines"][:9])) and "dashes" in bad(lambda s: s["lines"][3].update(text="a \u2014 b")) and "3 seconds" in bad(lambda s: s["lines"][0].update(text="one two three four five six seven eight nine ten"))


def test_sounds_are_ours_and_listed():
    lic = (ROOT / "assets/audio/LICENSES.md").read_text(encoding="utf-8")
    for n in X.NAMES: x = X.load(n); assert n in lic and .05 < len(x) / X.SR < 1.6 and np.isfinite(x).all() and .8 < np.abs(x).max() <= 1
    b = X.bed(8, 2); assert len(b) == 8 * X.SR and np.array_equal(b, X.bed(8, 2))


def test_frames_are_shared_like_sim_shorts():
    y = (ROOT / ".github/workflows/absurd-shorts.yml").read_text(encoding="utf-8"); n = 1457
    assert "::8" in y and "range(8)" in y and sorted(f for k in range(8) for f in range(n)[k::8]) == list(range(n)) and "upload_youtube" not in y and "push:" not in y and "S.main(" in (ROOT / "src/absurd_scenes.py").read_text()


# ---------------------------------------------------------------- the fast kind (script with "bpm")
def test_fast_story_never_stands_still():
    pl = B.plan(ONE); lens = [p["b"] - p["a"] for p in pl["shots"]]; assert 30 <= pl["total"] <= 38 and max(lens) <= 1.75 and sum(lens) / len(lens) <= 1.1 and len(lens) >= 30
    ev = sorted(p["a"] for p in pl["shots"]); assert all(l.get("sfx") for l in ONE["lines"]) and all(b - a < 1.75 for a, b in zip(ev, ev[1:] + [pl["total"]]))
    s = copy.deepcopy(ONE); s["lines"][0]["beats"] = 14; assert "2 at most" in " ".join(C.check(s)); s = copy.deepcopy(ONE); s["music"][0] = [4, 2]; assert "start at once" in " ".join(C.check(s))


def test_another_voice_needs_no_new_frames():
    talk = lambda d: [{"seconds": d, "words": [[w, .1 * k, .1 * k + .1] for k, w in enumerate(l["text"].split())]} if l["text"] else None for l in ONE["lines"]]
    a, b = B.plan(ONE, talk(.5)), B.plan(ONE | {"voice": "x"}, talk(.9)); assert a["shots"] == b["shots"] and a["pic"] == b["pic"] and a["lines"] != b["lines"]
    s = copy.deepcopy(ONE); s["lines"][3]["beats"] += 1; assert B.plan(s)["pic"] != a["pic"]
    assert [w for t in B.captions(ONE, a) for w in t[2].split()] == [w.rstrip(".,") for l in ONE["lines"] for w in l["text"].split()]


def test_music_starts_at_once_and_stops_dead():
    pl = B.plan(ONE); m = B.drive(ONE, pl["total"]); b = 60 / ONE["bpm"]; assert np.abs(m[:4800]).max() > .1 and np.isfinite(m).all()
    for (q, v), (z, _w) in zip(ONE["music"], ONE["music"][1:] + [[pl["total"] / b, 0]]):
        if v == 0: x = m[int(q * b * X.SR):int(z * b * X.SR)]; assert np.abs(x).max() == 0 and np.abs(m[int(q * b * X.SR) - 9600:int(q * b * X.SR)]).max() > .1
    assert ONE["music"][-1][1] == 0


def test_voice_is_there_and_fits():
    log = json.loads((B.folder(ONE) / "takes.json").read_text()); parts, info = B.voices(ONE, X.SR); assert "engine" in json.loads((ROOT / "scripts/absurd/voice/casts.json").read_text())[ONE["voice"]]
    for i, l in enumerate(ONE["lines"]): assert (parts[i] is None) == (not l["text"]) and (not l["text"] or info[i]["faster"] <= B.FAST)
    s = copy.deepcopy(ONE); s["lines"][0]["text"] = "Something else!"
    with pytest.raises(ValueError): B.voices(s, X.SR)


# ---------------------------------------------------------------- the switch
def ready(s, folder):
    folder.mkdir(parents=True, exist_ok=True); f = folder / f"{s['id']}.mp4"; f.write_bytes(s["id"].encode())
    return s | {"render": {"file": f.name, "sha256": hashlib.sha256(f.read_bytes()).hexdigest(), "text": C.text_key(s), "seconds": 48.0, "looked": "t", "heard": "t", "approved": "t"}}


def test_switch_is_off_and_names_its_rule():
    d = json.loads(C.SWITCH.read_text()); assert isinstance(d["on"], bool) and (ROOT / d["rule"]).exists() and d["gap"] >= 4 and d["max"] in (3, 6, 8) and (d["channel"] or not d["on"])


def test_pick(tmp_path):
    s = ready(ONE, tmp_path / "r"); q = tmp_path / "q"; q.mkdir(); p = q / "abs-001.json"; p.write_text(json.dumps(s)); on = {"on": True, "channel": "facts", "gap": 2, "max": 2}; ab, no = {"arms": {"format": "absurd"}}, {"arms": {}}; k = dict(queue=q, folder=tmp_path / "r")
    assert C.pick([], "facts", on, **k)[1]["id"] == "abs-001" and C.pick([ab, no, no], "facts", on, **k)
    for made, ch, cfg in (([], "facts", {"on": False}), ([], "facts", {"on": 1}), ([], "quiz", on), ([ab, no], "facts", on), ([ab, ab, no, no], "facts", on)): assert C.pick(made, ch, cfg, **k) is None
    for r in ({"looked": ""}, {"heard": ""}, {"approved": ""}, {"sha256": "0"}, {"text": "0"}): p.write_text(json.dumps(s | {"render": s["render"] | r})); assert C.pick([], "facts", on, **k) is None


def test_a_broken_setting_or_record_gives_the_normal_short(tmp_path):
    k = dict(queue=tmp_path, folder=tmp_path); on = {"on": True, "channel": "facts"}
    assert C.pick([{"arms": {"format": "absurd"}}], "facts", on | {"gap": "x"}, **k) is None and C.pick([{"arms": ["x"]}], "facts", on, **k) is None and C.pick([], "facts", {"on": True, "channel": ""}, **k) is None


def test_the_rule_stops_the_test(tmp_path):
    s = ready(ONE, tmp_path / "r"); q = tmp_path / "q"; q.mkdir(); (q / "abs-001.json").write_text(json.dumps(s)); on = {"on": True, "channel": "facts", "gap": 1, "max": 8}
    v = lambda a, b=500: [{"published": f"2027-01-{i + 1:02d}", "views_24h": x, "arms": {"format": "absurd"} if i < len(a) else {}} for i, x in enumerate(a + [b] * 9)]
    p = lambda n, vids: C.pick([{"arms": {"format": "absurd"}}] * n + [{"arms": {}}], "facts", on, queue=q, folder=tmp_path / "r", videos=vids)
    assert p(2, []) and p(3, []) is None and p(3, v([500] * 3)) is None and p(3, v([100, 300, 900])) and p(3, v([900] * 3)) and p(6, v([100, 300, 900])) is None


def test_captions_can_move_out_of_the_way():
    pl = A.rough(ONE); assert A.cap_y(ONE, pl, .5) == ONE["lines"][0]["cap"] and A.cap_y(ONE, pl, pl["lines"][3][0] + .1) == A.CAP_Y
    assert all(700 <= l.get("cap", A.CAP_Y) <= 1560 for s in S.values() if not s.get("bpm") for l in s["lines"])   # the fast kind: next test


def test_fast_captions_stay_clear_of_the_app_buttons():
    """Every caption at every frame, measured on the pixels, against the zone of src/tiktok_quiz.py. 200 = the tabs at the top."""
    import tiktok_quiz as Q
    from PIL import Image
    parts, info = B.voices(ONE, X.SR)
    for pl in (B.plan(ONE), B.plan(ONE, info)):
        caps = B.captions(ONE, pl); assert len(caps) > 60 and caps[0][5] == 300 and {c[5] for c in caps if c[2] == "SUN!"} == {B.CAP_Y} and {c[5] for c in caps if c[2] == "A receipt for"} == {285}
        for c in caps:
            for k in range(int(c[0] * A.FPS) + 1, int(min(c[1], c[0] + .7) * A.FPS) + 1):
                im = Image.new("L", (1080, 1920)); x = B.caption(im.convert("RGB"), [c[:4] + ("N",) + c[5:]], k / A.FPS).getbbox()
                if x: assert x[0] >= 40 and x[2] <= Q.SAFE["right"] and x[1] >= 200 and x[3] <= Q.SAFE["bottom"], (c, k, x)


def test_a_dead_stop_is_silent(tmp_path):
    """Before the whisper and before the punchline the whole mix is silent for .2 s, not only the music."""
    import soundfile as sf
    parts, info = B.voices(ONE, X.SR); pl = B.plan(ONE, info); w = tmp_path / "a.wav"; B.mix(ONE, pl, parts, w, X.SR); m, r = sf.read(w); m = np.abs(m if m.ndim == 1 else m.max(1)); b = 60 / ONE["bpm"]
    for q in [q for q, v in ONE["music"] if v == 0]:
        x = m[int(q * b * r):int((q * b + .6) * r)]; quiet = [x[i:i + int(.2 * r)].max() for i in range(0, int(.35 * r), 480)]; assert min(quiet) < .02, (q, min(quiet))


def test_draft_frames_are_not_used_again(tmp_path):
    import subprocess, sys
    from PIL import Image
    (tmp_path / "p.json").write_text(json.dumps(B.plan(ONE))); (tmp_path / "f").mkdir(); go = lambda: subprocess.run([sys.executable, str(ROOT / "src/absurd_beat.py"), "same", *[str(tmp_path / "p.json")] * 2, str(tmp_path / "f")], capture_output=True, text=True)
    Image.new("RGB", (1080, 1920)).save(tmp_path / "f/00000.jpg"); assert go().returncode == 0
    Image.new("RGB", (432, 768)).save(tmp_path / "f/00001.jpg"); r = go(); assert r.returncode and "draft size" in r.stderr


def test_written_rule():
    v = lambda a, b: [{"published": f"2027-01-{i + 1:02d}", "views_24h": x, "arms": {"format": "absurd"} if i < len(a) else {}} for i, x in enumerate(a + b)]
    w = lambda a, b: C.verdict([{"published": "2026-12-01", "views_24h": 9999, "arms": {}}] * 9 + v(a, b))[0]
    assert w([], [5] * 9) == "WAIT" and w([900] * 2, [500] * 9) == "WAIT" and w([900] * 3, [500] * 5) == "WAIT"
    assert w([900] * 3, [500] * 9) == "CONTINUE" and w([500] * 3, [500] * 9) == "STOP" and w([100, 300, 900], [500] * 9) == "MORE" and w([100, 200, 900], [500] * 9) == "STOP" and w([300] * 5 + [900], [500] * 9) == "STOP"


# ---------------------------------------------------------------- make_video and the labels
def _make(tmp_path, monkeypatch, picked):
    import make_video as M, facts, learn, sim_core
    monkeypatch.setattr(M, "ROOT", tmp_path); monkeypatch.setattr(A, "ROOT", tmp_path); monkeypatch.setattr(C, "READY", tmp_path / "ready"); monkeypatch.setattr(learn, "sp", lambda name, ch: tmp_path / f"{name}_{ch}.json")
    monkeypatch.setattr(facts, "next_script", lambda ch, skip=(): (tmp_path / "x.json", {"id": "900", "title": "T"})); monkeypatch.setattr(sim_core, "pick", lambda made: None); monkeypatch.setattr(C, "pick", lambda made, ch: picked)
    monkeypatch.setattr(learn, "choose", lambda *a, **k: (_ for _ in ()).throw(LookupError("normal Short"))); M.make_facts(SimpleNamespace(channel="facts", out="out", tries=1), 1, random.Random(1))


def _picked(tmp_path): q = tmp_path / "scripts/absurd/queue"; q.mkdir(parents=True); s = ready(ONE, tmp_path / "ready"); p = q / "abs-001.json"; p.write_text(json.dumps(s)); return p, s


def test_story_is_recorded_labelled_and_moved(tmp_path, monkeypatch):
    _make(tmp_path, monkeypatch, _picked(tmp_path)); m = json.loads(next((tmp_path / "out").glob("*.json")).read_text()); made = json.loads((tmp_path / "made_facts.json").read_text())
    assert m["arms"]["format"] == made[0]["arms"]["format"] == "absurd" and m["ai_label"] is True and C.LABEL in m["description"] and "AI voice" in m["description"] and (tmp_path / "scripts/absurd/done/abs-001.json").exists()
    up = (ROOT / "src/upload_youtube.py").read_text(encoding="utf-8"); assert '"containsSyntheticMedia": True} if meta.get("ai_label")' in up and '"is_aigc": True' in (ROOT / "src/tiktok.py").read_text(encoding="utf-8")


def test_a_fault_gives_the_normal_short(tmp_path, monkeypatch):
    p = _picked(tmp_path); (tmp_path / "ready/abs-001.mp4").unlink()
    with pytest.raises(LookupError): _make(tmp_path, monkeypatch, p)
    assert not list((tmp_path / "out").iterdir()) and p[0].exists()


def test_a_fault_before_the_video_gives_the_normal_short(tmp_path, monkeypatch):
    import sys as y
    monkeypatch.setitem(y.modules, "absurd_shorts", None)   # the import itself fails
    with pytest.raises(LookupError): _make(tmp_path, monkeypatch, _picked(tmp_path))


def test_the_inbox_needs_a_label_by_hand(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("TIKTOK_MODE", raising=False); _make(tmp_path, monkeypatch, _picked(tmp_path)); assert "::warning title=Label this TikTok by hand" in capsys.readouterr().out


def test_off_means_the_normal_short(tmp_path, monkeypatch):
    with pytest.raises(LookupError): _make(tmp_path, monkeypatch, None)
