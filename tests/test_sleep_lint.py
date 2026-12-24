"""tools/sleep_lint.py: a clean 2-hour episode passes, and each rule catches its own fault."""
import json, random, sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import sleep_lint as S

URL = "https://science.nasa.gov/page/%d/"
SY = [a + b for a in "ba ke lo mi nu po ra si tu ve".split() for b in "dan fel gor hin jus kam lep mor nit pas".split()]


def body(seed, words=17300, chapters=16):
    rng = random.Random(seed); out = []
    for c in range(chapters):
        paras, n = [], 0
        while n < words / chapters:
            sents = [" ".join(rng.choice(SY) for _ in range(14)).capitalize() + "." for _ in range(5)]
            paras.append(" ".join(sents)); n += 70
        out.append([f"{rng.choice(SY)} {rng.choice(SY)} {c * 'a'}x", paras])
    return out


def make(root, num="010", seed=1, edit=None, head=None, rows=(), final=True):
    chs = body(seed); chs[0][1].insert(0, f"{SY[seed]} was found in sixteen ten. {SY[seed + 5].capitalize()} the probe Voyager Two came later.")
    if edit: edit(chs)
    h = {"title": "Promise | {length} Space Documentary for Sleep", "alt_title": "Other | {length} Space Documentary", "thumb_text": "EVERY PLANET", "order": num[1:],
         "intro": f"Tonight we {SY[seed]} leave. We {SY[seed + 9]} go slowly.", "intro_visual": "Earth from orbit",
         "tags": "a, b, c, d, e", "sources": "".join(f"\n- NASA {i}: {URL % i}" for i in range(12))}
    h.update(head or {})
    d = root / "scripts/sleep"; (d / "sources").mkdir(parents=True, exist_ok=True); (d / "held").mkdir(exist_ok=True)
    md = "# T\n" + "".join(f"{k}: {v}\n" for k, v in h.items() if v is not None)
    for t, ps in chs:
        md += f"\n## {t}\nvisuals: {', '.join(f'Io view {chr(97 + i)}' for i in range(6))}\n\n" + "\n\n".join(ps) + "\n"
    (d / "held" / f"{num}-x.md").write_text(md)
    tab = [[f"{num}-c01-01", "1", "found in sixteen ten", "date", "NASA 0", URL % 0, "Discovered January 1610", "opened"]]
    tab += [[f"{num}-c01-{i + 2:02d}", "1", chs[0][1][1 + i // 5].split(". ")[i % 5].rstrip("."), "fact", "NASA", URL % (i % 12), "source says so", "opened"] for i in range(80)]
    tab += list(rows)
    w = lambda name, cols, rs: (d / "sources" / name).write_text("\n".join("\t".join(r) for r in [cols] + rs) + "\n")
    w(f"{num}-x.tsv", S.COLS, tab)
    if final: w(f"{num}-x.checks.tsv", S.CHECK_COLS, [[r[0], "second", "confirmed", r[2], "", "same figure"] for r in tab])
    return d


def run(root, capsys, *args):
    code = S.main(list(args), root); return code, capsys.readouterr().out


def test_clean_episode_passes(tmp_path, capsys):
    make(tmp_path); code, out = run(tmp_path, capsys, "--final")
    assert code == 0, out
    assert "81 claims checked" in out and "warn" not in out


@pytest.mark.parametrize("text, want", [
    ("It is hot \u2014 very hot.", "dash in"), ("It is hot - very hot.", "dash in"), ("It left in 1977.", "digits"),
    ("It is the largest moon.", "without a row"), ("It has twelve rings.", "without a row"), ("It left in August.", "without a row"),
    ('He said "it moves" then.', "quotation marks"), ("You will never believe it.", "banned"), ("It is ten km wide.", "abbreviation"),
    (" ".join(["word"] * 41) + ".", "sentence of 41 words"), ("One two is an eight word run right here now. One two is an eight word run right here now.", "repeats itself")])
def test_text_faults(tmp_path, capsys, text, want):
    make(tmp_path, edit=lambda c: c[3][1].append(text)); code, out = run(tmp_path, capsys, "010")
    assert code == 1 and want in out, out


def test_craft_names_and_phrases_are_not_claims():
    for s in ("Voyager Two flew on.", "One of them rests in the forest.", "Most of it is ice.", "It may drift.", "Most stars are red."):
        assert S.claims_in(s) == [], s
    kinds = {k for *_, k in S.claims_in("In March it was the first spacecraft to pass, one billion kilometers out.")}
    assert kinds == {"date", "superlative", "number"}


def test_shared_phrase_between_episodes(tmp_path, capsys):
    line = "The slow grey ice turns under a very thin sky."
    make(tmp_path, edit=lambda c: c[2][1].append(line)); make(tmp_path, "011", 2, edit=lambda c: c[5][1].append(line))
    code, out = run(tmp_path, capsys)
    assert code == 1 and out.count("shared with") == 2, out


def test_header_and_openings(tmp_path, capsys):
    def same(c):
        for i in range(3): c[i + 2][1].insert(0, "Now we drift " + SY[i] + ".")
    make(tmp_path, edit=same, head={"intro": None, "title": "Planets | 2 Hours", "sources": "Blog https://example.com/a"})
    code, out = run(tmp_path, capsys, "010")
    for w in ("missing: intro", "not a fixed length", "3 chapters open with the same words: now we drift", "reputable host", "need 12"): assert w in out, w


def test_table_faults(tmp_path, capsys):
    bad = [["010-c02-01", "2", "words that are not there", "fact", "NASA", URL % 1, "source says so", "opened"],
           ["010-c01-90", "1", "found in sixteen ten", "date", "Wiki", "https://en.wikipedia.org/wiki/Io", "found in 1610", "unverified"]]
    make(tmp_path, rows=bad); code, out = run(tmp_path, capsys, "010")
    for w in ("quote is not in one sentence", "reputable host", "unverified"): assert w in out, w


def test_excerpts_need_the_flag(tmp_path, capsys):
    make(tmp_path, rows=[["010-c01-90", "1", "found in sixteen ten", "date", "NASA", URL % 1, "found in 1610", "excerpt"]])
    assert run(tmp_path, capsys, "--final")[0] == 1
    code, out = run(tmp_path, capsys, "--final", "--allow-excerpts")
    assert code == 0 and "never opened" in out


def test_check_log(tmp_path, capsys):
    d = make(tmp_path); p = d / "sources/010-x.checks.tsv"
    lines = p.read_text().splitlines()
    p.write_text("\n".join(lines[:60] + ["010-c01-02\tsecond\tunresolved\tq\t\tno source", "010-c01-03\tsecond\tconfirmed\told words\t\tok"]) + "\n")
    code, out = run(tmp_path, capsys, "--final")
    for w in ("unresolved", "changed after this check", "need 80"): assert w in out, w


def test_stub_rows_continue_numbering(tmp_path, capsys):
    make(tmp_path, edit=lambda c: c[0][1].append("It has twelve rings."))
    code, out = run(tmp_path, capsys, "--stub", "010")
    assert out.startswith("010-c01-82\t1\tIt has twelve rings.\tnumber\t") and len(out.rstrip("\n").split("\t")) == len(S.COLS)


def test_draft_lets_an_unfinished_script_pass(tmp_path, capsys):
    make(tmp_path, edit=lambda c: c.__delitem__(slice(3, None)), final=False)
    assert run(tmp_path, capsys, "010")[0] == 1
    assert run(tmp_path, capsys, "--draft", "010")[0] == 0


def test_old_episodes_share_nothing():
    root = Path(__file__).resolve().parent.parent
    eps = [S.parse(p) for p in sorted((root / "scripts/sleep").glob("00*.md"))]
    g = [set(S.grams(e, S.SHARED)) for e in eps]
    assert not any(g[i] & g[j] for i in range(len(g)) for j in range(i))


def test_unpinned_script_fails_outside_held(tmp_path, capsys):
    d = make(tmp_path); code, out = run(tmp_path, capsys, "010")
    assert code == 0 and "held back from upload" in out
    (d / "held/010-x.md").rename(d / "010-x.md"); code, out = run(tmp_path, capsys, "010")
    assert code == 1 and "only 0% of its visuals are pinned" in out
    (d / "clips").mkdir()
    (d / "clips/010-x.json").write_text(json.dumps({"pins": {f"Io view {chr(97 + i)}": ["nasa:x"] for i in range(5)}}))
    assert run(tmp_path, capsys, "010")[0] == 1  # 5 of 6 terms = 83%
    (d / "clips/010-x.json").write_text(json.dumps({"pins": {f"Io view {chr(97 + i)}": ["nasa:x"] for i in range(6)}}))
    assert run(tmp_path, capsys, "010")[0] == 0


def test_excerpt_script_fails_outside_held(tmp_path, capsys):
    row = ["010-c01-90", "1", "found in sixteen ten", "date", "NASA", URL % 1, "found in 1610", "excerpt"]
    d = make(tmp_path, rows=[row]); (d / "clips").mkdir()
    (d / "clips/010-x.json").write_text(json.dumps({"pins": {f"Io view {chr(97 + i)}": ["nasa:x"] for i in range(6)}}))
    assert run(tmp_path, capsys, "--final", "--allow-excerpts")[0] == 0
    (d / "held/010-x.md").rename(d / "010-x.md")
    for args in (["010"], ["--final", "--allow-excerpts"], ["--draft", "010"]):
        code, out = run(tmp_path, capsys, *args)
        assert code == 1 and "1 of 82 sourced claims rest on pages nobody opened" in out, out


@pytest.mark.parametrize("cap,who", [
    ({"caption": "Image credit: NASA/JPL-Caltech/SwRI/MSSS/Gerald Eichstadt"}, "Gerald"),
    ({"caption": "Jupiter.", "creator": "NASA/JPL-Caltech/SwRI/MSSS/Gerald Eichstädt/Seán Doran"}, "Gerald"),
    ({"caption": "This image was processed by Jason Major from JunoCam data."}, "Jason Major"),
    ({"caption": "Citizen scientist Roman Tkachenko made this view."}, "Roman Tkachenko"),
    ({"caption": "Saturn.", "creator": "NASA/JPL-Caltech/Space Science Institute"}, None),
    ({"caption": "Taken by the rover's Mast Camera. More at https://nasa.gov/x", "creator": "NASA/JPL-Caltech/MSSS"}, None)])
def test_owner_in_caption(cap, who):
    got = S.owner_in(cap)
    assert (got is None) if who is None else who in (got or ""), got


def test_rights_and_lines_of_pinned_pictures(tmp_path):
    make(tmp_path); d = tmp_path / "scripts/sleep"; (d / "held/010-x.md").rename(d / "010-x.md"); (d / "clips").mkdir()
    ep = S.parse(d / "010-x.md"); said = chr(10).join(p for c in ep["path"].read_text().split("## ")[1:2] for p in c.split("\n\n")[1:])[:40]
    def check(clip, cap, lines=None):
        (d / "clips/010-x.json").write_text(json.dumps({"pins": {}, "lines": lines or {}, "clips": {"nasa:A": clip}}))
        (d / "sources/010-x.captions.json").write_text(json.dumps(cap)); errs = []
        S.lint_rights(ep, d, errs.append); S.lint_lines(ep, d, errs.append); return errs
    cc, him = {"caption": "Credit Björn Jónsson, © CC NC SA"}, {"caption": "x", "creator": "NASA/JPL/Jason Major"}
    assert "not in" in check({}, {})[0]
    assert "Jason Major" in check({}, {"A": him})[0]
    assert not check({"rights_ok_because": "He works for this NASA mission."}, {"A": him})
    assert check({"rights_ok_because": "He works for this NASA mission."}, {"A": cc})  # never excused
    ok = {"A": {"caption": "Saturn", "creator": "NASA/JPL"}}
    assert not check({}, ok, {said: ["nasa:A"]})
    assert "0 spoken lines" in check({}, ok, {"Nobody says this": ["nasa:A"]})[0] and "not in clips" in check({}, ok, {said: ["nasa:B"]})[0]


def test_real_queue_has_only_pinned_and_opened_space_episodes():
    """The gate for the live upload queue: longform_sleep.py uploads whatever 010+ script lies directly in scripts/sleep."""
    home = S.ROOT / "scripts/sleep"; errs = []
    for p in home.glob("0[1-9][0-9]-*.md"):
        err = lambda m, p=p: errs.append(f"{p.name}: {m}")
        S.lint_pins(S.parse(p), home, err); S.lint_opened(S.parse(p), S.read_tsv(home / "sources" / f"{p.stem}.tsv", S.COLS, err), err)
        S.lint_rights(S.parse(p), home, err); S.lint_lines(S.parse(p), home, err)
    assert not errs


def test_one_hour_episodes_have_their_own_length_and_need_every_picture_pinned(tmp_path, capsys):
    row = ["003-c01-90", "1", "found in sixteen ten", "date", "Wikipedia", "https://en.wikipedia.org/wiki/Io", "found in 1610", "opened"]
    make(tmp_path, "003", head={"order": "3", "not_before": "2027-01-01"}, rows=[row]); code, out = run(tmp_path, capsys, "--final", "003")
    assert code == 1 and "need 8000 to 11000" in out and "reputable host" not in out and "header field" not in out
    short = lambda c: c.__setitem__(slice(1, None), [[t, ps[:7]] for t, ps in c[1:]])
    d = make(tmp_path, "003", edit=short, head={"order": "3"}, rows=[row]); (d / "held/003-x.md").rename(d / "003-x.md"); (d / "clips").mkdir()
    pins = lambda n: (d / "clips/003-x.json").write_text(json.dumps({"pins": {f"Io view {chr(97 + i)}": ["nasa:x"] for i in range(n)}}))
    pins(5); assert "only 83% of its visuals are pinned (need 100%)" in run(tmp_path, capsys, "--final")[1]  # picked up because it has a check log
    pins(6); code, out = run(tmp_path, capsys, "--final"); assert code == 0, out


def test_014_is_a_one_hour_episode_and_the_other_new_ones_are_not():
    long = lambda i: S.one_hour({"id": f"{i}-x"})
    assert long("014") and long("006") and not any(map(long, ("010", "013", "015")))


def test_picker_does_not_see_held_scripts():
    sys.path.insert(0, str(S.ROOT / "src"))
    import longform_sleep as L
    held = {p.stem for p in (S.ROOT / "scripts/sleep/held").glob("*.md")}
    assert not held & {p.stem for p in L.SLEEP_DIR.glob("*.md")}
    ep = L.next_episode()
    assert ep is None or ep["id"] not in held
