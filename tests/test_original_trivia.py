"""Original quiz bank: the checker catches each kind of mistake, and the shipped data has none."""
import copy, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import pytest
import check_original_trivia as C

ITEM = {"id": "space-01", "theme": "Space", "q": "Which planet spins on its side?", "options": ["Uranus", "Mars", "Venus", "Saturn"],
        "answer": "Uranus", "difficulty": 1, "why": "A giant collision long ago probably knocked it over, so its poles take turns facing the Sun.",
        "source": "https://example.org/uranus", "checked": "2026-12-22", "hard_to_guess": False}


def fake_set(slug="space"):
    out = []; key = slug if len(slug) < 6 or not slug.startswith("bible") else slug[5:]  # three letters that differ per set
    easy, medium, _ = C.PLANS.get(slug, C.PLAN).values()
    for i in range(1, 51):
        t = lambda k: "".join(chr(97 + (ord(c) * 7 + i * k) % 26) for c in key[:3]) + "abcdefghij"[i % 10] * 2 + "klmno"[i // 10 % 5 if i < 50 else 0] + ("z" if i == 50 else "")
        out.append({**ITEM, "id": f"{slug}-{i:02d}", "theme": C.THEMES[slug], "q": f"Where would {t(3)}q meet {t(5)}w beside {t(9)}v?",
                    "options": [f"Ans{slug}{i}", "Bravo", "Charlie", "Delta"], "answer": f"Ans{slug}{i}", "difficulty": 1 if i <= easy else 2 if i <= easy + medium else 3})
    return out


def test_good_item_and_set_pass():
    assert C.item_errors(ITEM) == ([], [])
    assert C.set_errors("space", fake_set())[0] == []


@pytest.mark.parametrize("change,msg", [
    ({"why": "Uranus is the planet that spins on its side, which planet."}, "only repeats"),
    ({"why": "It tips over."}, "words, needs 8-18"),
    ({"why": "A giant object hit it long ago. That knocked the whole planet over."}, "one sentence"),
    ({"why": "A giant collision long ago \u2014 probably \u2014 knocked the whole world right over."}, "dashes"),
    ({"source": ""}, "source must be"), ({"source": "NASA"}, "not a URL"), ({"source": "https://opentdb.com/x"}, "quiz site"),
    ({"source": "https://www.nasa.gov/"}, "home page"), ({"checked": "22 Dec"}, "YYYY-MM-DD"), ({"checked": "2999-01-01"}, "future"),
    ({"options": ["Uranus", "Mars", "Venus", "venus"]}, "not unique"), ({"answer": "Pluto"}, "exactly one of the options"),
    ({"options": ["Uranus", "Mars", "Venus", "None of these"]}, "trick wording"), ({"q": "Which of these is not a planet?"}, "trick wording"),
    ({"q": "Which planet has the most moons?"}, "stale"), ({"q": "How sideways does Uranus spin?"}, "answer is in the question"),
    ({"q": "Which planet out of all the ones we know of today spins on its side?"}, "max 70"),
    ({"difficulty": "easy"}, "difficulty must"), ({"theme": "Animals"}, "does not match"), ({"note": "x"}, "unknown keys"),
    ({"hard_to_guess": True}, "needs common_wrong"), ({"common_wrong": "Uranus"}, "wrong option"),
    ({"image_key": "uranus.png"}, "must be one of"), ({"image_key": "flag:xx"}, "not in assets"),
])
def test_item_mistakes_are_caught(change, msg):
    assert any(msg in m for m in C.item_errors({**ITEM, **change})[0]), C.item_errors({**ITEM, **change})


def test_answer_inside_a_longer_word_is_fine():
    it = {**ITEM, "q": "Which insect builds giant mounds?", "options": ["Ant", "Bee", "Fly", "Wasp"], "answer": "Ant"}
    assert not any("answer is in" in m for m in C.item_errors(it)[0])


def test_pictures_never_hint_at_an_option():
    geo = {**ITEM, "id": "geography-01", "theme": "World Geography", "options": ["Japan", "Chad", "Peru", "Italy"], "answer": "Japan"}
    assert C.item_errors({**geo, "image_key": "flag:jp"})[0] and C.item_errors({**geo, "image_key": "flag:pe"})[0]
    assert not C.item_errors({**geo, "image_key": "flag:br"})[0]
    zoo = {**ITEM, "options": ["Giraffe", "Lion", "Zebra", "Hippo"], "answer": "Lion"}
    assert any("hints" in m for m in C.item_errors({**zoo, "image_key": "emoji:\U0001f992"})[0])  # giraffe face
    assert not any("hints" in m for m in C.item_errors({**zoo, "image_key": "emoji:\U0001f333"})[0])  # tree


def test_set_size_order_and_duplicates():
    s = fake_set()
    assert any("needs 50" in m for m in C.set_errors("space", s[:-1])[0])
    assert any("sorted" in m for m in C.set_errors("space", [s[-1]] + s[1:-1] + [s[0]])[0])
    d = copy.deepcopy(s); d[1]["q"] = d[0]["q"]
    assert any("same question" in m for m in C.set_errors("space", d)[0])


def test_same_question_and_worksheet_overlap():
    assert C.same_question("Which animal is the fastest on land?", "Cheetah", "Fastest land animal?", "Cheetah")
    assert not C.same_question("Which ocean is the deepest?", "Pacific", "Which ocean is the smallest?", "Arctic")
    packs = [{"id": "p", "questions": [{"q": "Planet that spins on its side?", "a": "Uranus"}]}]
    assert [x[0] for x in C.worksheet_overlap([ITEM], packs)] == ["space-01"]


def test_merge_balances_answers_and_bank_check_sees_imbalance():
    items = [it for s in C.THEMES for it in fake_set(s)]
    assert any("position 1" in m for m in C.bank_errors(items)[0])
    out = C.arrange(items)
    assert out == C.arrange(items) == C.arrange(out)
    assert not any("position" in m for m in C.bank_errors(out)[0])
    assert all(sorted(a["options"]) == sorted(b["options"]) for a, b in zip(items, out))


def test_solve_log():
    log, e = C.record("solve", "space", [ITEM], {"space-01": {"pick": "Uranus"}})
    assert not e and C.solve_errors([ITEM], log) == []
    assert "solve again" in C.solve_errors([{**ITEM, "q": "Which planet rolls on its side?"}], log)[0]
    log, _ = C.record("solve", "space", [ITEM], {"space-01": {"pick": "Venus"}}, log)
    assert "fix or drop" in C.solve_errors([ITEM], log)[0] and log["space-01"]["history"][0]["pick"] == "Uranus"
    log, _ = C.record("solve", "space", [ITEM], {"space-01": {"pick": "Uranus", "ambiguous": "Venus"}}, log)
    assert "could also be right" in C.solve_errors([ITEM], log)[0]
    assert "not blind-solved" in C.solve_errors([ITEM], {})[0]
    assert C.record("solve", "space", [ITEM], {"space-01": {"pick": "Pluto"}})[1]


def test_check_log_needs_opened_sources():
    hard = {**ITEM, "difficulty": 3}
    row = {"verdict": "ok", "level": "opened", "url": ITEM["source"], "evidence": "Page says its axis is tilted 98 degrees"}
    ok, e = C.record("check", "space", [hard], {"space-01": row})
    assert not e and C.check_log_errors([hard], ok) == []
    assert C.check_log_errors([{**hard, "why": hard["why"].replace("long", "ages")}], ok)
    ex, _ = C.record("check", "space", [hard], {"space-01": {**row, "level": "search_excerpt"}})
    assert C.check_log_errors([hard], ex) and not C.check_log_errors([hard], ex, allow_excerpts=True)
    dis, _ = C.record("check", "space", [ITEM], {"space-01": {**row, "verdict": "disputed", "note": "x"}})
    assert "open dispute" in C.check_log_errors([ITEM], dis)[0]
    assert C.record("check", "space", [hard], {"space-01": {**row, "evidence": ""}})[1]


def test_checker_page_must_be_a_shipped_source():
    row = {"verdict": "ok", "level": "opened", "url": "https://example.org/other", "evidence": "Page says its axis is tilted 98 degrees"}
    log, _ = C.record("check", "space", [ITEM], {"space-01": row})
    assert any("not the question's source" in m for m in C.check_log_errors([ITEM], log))
    two = {**ITEM, "source2": "https://www.example.org/other/"}
    log, _ = C.record("check", "space", [two], {"space-01": row})
    assert C.item_errors(two)[0] == [] and C.check_log_errors([two], log) == []
    assert C.full_hash(two) != C.full_hash(ITEM)
    assert any("same page" in m for m in C.item_errors({**ITEM, "source2": ITEM["source"]})[0])


def test_a_question_with_an_unchecked_word_is_refused(tmp_path, monkeypatch, capsys):
    """Every place a new question passes: set, the merge gate and the shipped bank."""
    monkeypatch.setattr(C, "WORK", tmp_path)
    assert C.voice_errors("space", [ITEM]) == []
    for k in ("q", "answer", "why"):
        e = C.voice_errors("space", [{**ITEM, k: "The Vexiqqa of old Uranus"}]); assert len(e) == 1 and e[0].startswith("space-01") and '"vexiqqa"' in e[0]
    assert C.voice_errors("space", [{**ITEM, "options": ["Uranus", "Vexiqqa", "Mars", "Venus"]}]) == []  # wrong options are only shown
    odd = [{**ITEM, "why": "The Vexiqqa knocked it over."}]; C.save(tmp_path / "sets" / "space.json", odd)
    assert any("vexiqqa" in m for m in C.set_blockers("space", odd))
    assert C.main(["set", "space"]) == 1 and '"vexiqqa"' in capsys.readouterr().out
    C.save(tmp_path / "why_short" / "bible.json", {"bible-01": "The Vexiqqa did it."})
    assert C.voice_errors("bible", [{**ITEM, "id": "bible-01"}])[0].startswith("bible-01")
    assert C.voice_errors("space", [{"id": "space-01"}, "x"]) == []  # a broken row is reported by the other checks


def test_merge_never_drops_a_published_set(tmp_path, monkeypatch, capsys):
    bank = tmp_path / "bank.json"; C.save(bank, [ITEM]); before = bank.read_bytes(); monkeypatch.setattr(C, "BANK", bank)
    monkeypatch.setattr(C, "SHORT", tmp_path / "short.json"); monkeypatch.setattr(C, "WORK", tmp_path)
    C.save(tmp_path / "sets" / "space.json", [{**ITEM, "why": "The Vexiqqa knocked it over."}])
    assert C.main(["merge"]) == 1 and bank.read_bytes() == before and not (tmp_path / "short.json").exists()
    assert "nothing written" in capsys.readouterr().out


def test_gate_holds_back_a_set_until_its_sources_are_opened(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(C, "voice_errors", lambda *a: [])  # the fake questions are made of invented words
    monkeypatch.setattr(C, "WORK", tmp_path); monkeypatch.setattr(C, "BANK", tmp_path / "bank.json"); monkeypatch.setattr(C, "ROOT", tmp_path)
    monkeypatch.setattr(C, "worksheet_overlap", lambda *a: []); monkeypatch.setattr(C, "used_database_errors", lambda *a: [])
    monkeypatch.setattr(C, "SHORT", tmp_path / "short.json"); monkeypatch.setattr(C, "THEMES", C.SETS_1)
    for s in C.THEMES:
        items = fake_set(s); C.save(tmp_path / "sets" / f"{s}.json", items)
        log = lambda kind, row: C.record(kind, s, items, {it["id"]: row(it) for it in items})[0]
        C.save(tmp_path / "solve" / f"{s}.json", log("solve", lambda it: {"pick": it["answer"]}))
        C.save(tmp_path / "check" / f"{s}.json", log("check", lambda it: {"verdict": "ok", "url": it["source"], "evidence": "The page says exactly this fact",
                                                                      "level": "search_excerpt" if s == "space" else "opened"}))
    assert C.main(["merge"]) == 0 and "HELD BACK space" in capsys.readouterr().out
    bank = C.load(tmp_path / "bank.json")
    assert len(bank) == 250 and not any(it["id"].startswith("space") for it in bank) and C.shipped_errors(bank) == []
    sneaked = C.arrange([it for s in C.THEMES for it in fake_set(s)])
    assert any("space: in the bank but" in m for m in C.shipped_errors(sneaked))
    swapped = copy.deepcopy(bank); swapped[0]["answer"] = next(o for o in swapped[0]["options"] if o != swapped[0]["answer"])
    assert any("differs from the set files" in m for m in C.shipped_errors(swapped))
    monkeypatch.setattr(C, "voice_errors", lambda s, items: ["odd word"] * (s == "space"))  # a new set with an unchecked word: held back and exit 1
    monkeypatch.setattr(C, "WAIVED", {"space": "owner, 2026-12-22"})
    assert C.main(["merge"]) == 1 and len(C.load(tmp_path / "bank.json")) == 250
    monkeypatch.setattr(C, "voice_errors", lambda *a: [])
    assert C.main(["merge"]) == 0 and len(C.load(tmp_path / "bank.json")) == 300


# ---- the second six sets: evidence, quotes, short lines, no overlap ----
def second_set(tmp_path, monkeypatch, slug="bible"):
    """Writes a complete fake set with all its files. Returns (items, evidence, short lines)."""
    for k, v in {"WORK": tmp_path, "BANK": tmp_path / "bank.json", "SHORT": tmp_path / "short.json", "ROOT": tmp_path, "CACHE": tmp_path / "cache"}.items(): monkeypatch.setattr(C, k, v)
    monkeypatch.setattr(C, "existing_rows", lambda: []); monkeypatch.setattr(C, "worksheet_overlap", lambda *a: [])
    monkeypatch.setattr(C, "voice_errors", lambda *a: [])  # the fake questions are made of invented words
    items = fake_set(slug); url = ITEM["source"]
    ev = {it["id"]: {"answer": {"url": url, "quote": "Uranus lies on its side as it goes"}, "why": {"url": url, "quote": "a giant collision ... probably knocked it over"}} for it in items}
    short = {it["id"]: "A giant collision probably knocked it over." for it in items[-20:]}
    page = "<p>The planet <b>Uranus</b> lies on its side<sup class=\"reference\"><a>[1]</a></sup> as it goes.</p><p>Long ago a giant collision, it seems, probably knocked it over.</p>"
    monkeypatch.setattr(C, "fetch", lambda u: page)
    log = lambda kind, row: C.record(kind, slug, items, {it["id"]: row(it) for it in items})[0]
    C.save(tmp_path / "sets" / f"{slug}.json", items); C.save(tmp_path / "evidence" / f"{slug}.json", ev); C.save(tmp_path / "why_short" / f"{slug}.json", short)
    C.save(tmp_path / "solve" / f"{slug}.json", log("solve", lambda it: {"pick": it["answer"]}))
    C.save(tmp_path / "check" / f"{slug}.json", log("check", lambda it: {"verdict": "ok", "url": url, "evidence": "The page says exactly this fact", "level": "opened"}))
    return items, ev, short


def test_second_set_ships_with_its_short_lines_and_the_others_wait(tmp_path, monkeypatch, capsys):
    items, ev, short = second_set(tmp_path, monkeypatch); monkeypatch.setattr(C, "fit_errors", lambda *a: [])
    C.save(C.SHORT, {"space-01": {"short": "Old.", "why": "x"}})
    assert any("run quotes" in m for m in C.set_blockers("bible", items))
    assert C.main(["quotes", "bible"]) == 0 and C.set_blockers("bible", items) == []
    assert C.main(["merge"]) == 0 and "HELD BACK food" in capsys.readouterr().out
    assert len(C.load(C.BANK)) == 50 and C.shipped_errors(C.load(C.BANK)) == []
    got = C.load(C.SHORT); assert len(got) == 21 and got["space-01"]["short"] == "Old." and got["bible-50"]["short"] == short["bible-50"]
    C.save(C.SHORT, {}); assert any("short why lines differ" in m for m in C.shipped_errors(C.load(C.BANK)))
    log = C.load(tmp_path / "check" / "bible.json"); log["bible-01"]["level"] = "search_excerpt"; C.save(tmp_path / "check" / "bible.json", log)
    assert any("did not open" in m for m in C.set_blockers("bible", items))  # half is not enough here


def test_quotes_must_be_on_the_page(tmp_path, monkeypatch):
    items, ev, _ = second_set(tmp_path, monkeypatch); x = ev["bible-01"]["answer"]
    assert C.find_quote(x) == "found" and C.find_quote(ev["bible-01"]["why"]) == "found"
    assert "not on the page" in C.find_quote({**x, "quote": "Uranus rolls on its side as it goes"})
    assert C.find_quote({**x, "quote": "Uranus rolls on its side as it goes", "manual": "PDF"}) == "manual"
    log = C.look_up(ev); assert C.quote_errors(items, ev, log) == []
    ev["bible-01"]["answer"] = {**x, "quote": "Uranus lies on its side as it goes on"}
    assert any("run quotes" in m for m in C.quote_errors(items, ev, log))
    def refuse(u): raise OSError("403")
    monkeypatch.setattr(C, "fetch", refuse); assert "not opened" in C.find_quote(x)


def test_evidence_and_short_line_mistakes(tmp_path, monkeypatch):
    items, ev, short = second_set(tmp_path, monkeypatch); one = items[:1]; row = ev["bible-01"]
    assert C.evidence_errors(items, ev) == [] and C.short_errors(items, short) == []
    bad = lambda r: C.evidence_errors(one, {"bible-01": r})
    assert "exactly" in bad({"answer": row["answer"]})[0] and "needs 5-60" in bad({**row, "why": {**row["why"], "quote": "Too short"}})[0]
    assert "not the item's" in bad({**row, "why": {**row["why"], "url": "https://example.org/other"}})[0]
    assert "backs nothing" in C.evidence_errors([{**one[0], "source2": "https://example.org/b"}], {"bible-01": row})[0]
    sh = lambda i, t: C.short_errors(items, {**short, i: t})
    assert any("words" in m for m in sh("bible-50", "This line is far too long to be said within four short seconds."))
    assert any("number 40" in m for m in sh("bible-50", "It took 40 years.")) and any("needs 20" in m for m in sh("bible-01", "It fell over long ago."))
    assert any("hard question" in m for m in C.short_errors(items, {k: v for k, v in short.items() if k != "bible-50"}))


def test_no_question_of_our_other_banks_comes_back():
    rows = C.existing_rows(); where = {w.split("-")[0] if w[0] != "p" else w for w, _, _ in rows}
    assert len(rows) > 1500 and {"space", "pack bible", "pack sports", "christmas special", "easter special", "book Bible", "this or that"} <= where
    noah = {**ITEM, "id": "bible-01", "theme": "The Bible", "q": "Who built the ark?", "options": ["Noah", "Moses", "Abraham", "Lot"], "answer": "Noah"}
    assert C.overlap_errors([noah], [("pack bible", "Built the ark?", "Noah")]) and C.near([noah], [("x", "Who left the ark last?", "Noah")])
    assert not C.overlap_errors([noah], [("x", "Who left the ark last?", "Ham")])


def test_second_six_warn_about_facts_that_age_and_refuse_long_quotations():
    it = {**ITEM, "id": "sports-01", "theme": "Sports"}
    assert C.item_errors(it) == ([], [])
    assert any("out of date" in m for m in C.item_errors({**it, "q": "Which planet holds the record for sideways spin?"})[1])
    assert not any("out of date" in m for m in C.item_errors({**it, "q": "By 2024, which planet held the record for sideways spin?"})[1])
    assert any("quotation" in m for m in C.item_errors({**it, "why": 'He sang "one two three four five six seven eight nine ten" right there.'})[0])


@pytest.mark.parametrize("opts", [[1, 2, 3, 4], [{"a": 1}, "Mars", "Venus", "Saturn"], None])
def test_odd_types_are_reported_not_crashed_on(opts):
    items = fake_set(); items[0]["options"] = opts
    assert any("options must be 4 texts" in m for m in C.set_errors("space", items)[0])


def test_blind_print_has_no_key(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(C, "WORK", tmp_path); C.save(tmp_path / "sets" / "space.json", [ITEM])
    C.main(["blind", "space"])
    assert set(json.loads(capsys.readouterr().out)) == {"id", "q", "options"}


def test_flag_hint_rules():
    row = {"name": "Chad", "hint": "The blue stripe is a little darker than on Romania's flag.", "lookalikes": ["ro"],
           "source": "https://example.org/chad", "checked": "2026-12-22"}
    mine = lambda r: [m for m in C.flag_errors({"flags": {"td": r}}) if m.startswith("flag td")]
    assert mine(row) == [] and mine({**row, "lookalikes": []}) and mine({**row, "hint": "Darker."}) and mine({**row, "name": "Tchad"})
    assert len(C.pack_flags()) >= 60


@pytest.mark.skipif(not C.BANK.exists(), reason="bank not merged yet")
def test_shipped_bank_is_clean():
    """The gate: only sets with a clean blind solve and opened sources may be in the published file."""
    assert C.shipped_errors(C.load(C.BANK)) == []


@pytest.mark.skipif(not C.HINTS.exists(), reason="flag hints not written yet")
def test_shipped_flag_hints_are_clean():
    assert C.flag_errors(C.load(C.HINTS)) == []
