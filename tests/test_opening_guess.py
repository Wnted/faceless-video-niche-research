"""data/opening_guess.json lists the exact hooks the "Real or fake?" opening may use. facts.guess_ok drops a script silently when its
hook changes, so these tests say it out loud: a listed hook that no longer matches its script is a failure, not a smaller test."""
import json, re, sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import facts

FOLDERS = ("queue", "to_check", "done", "parked")


def problems(hooks, root):
    """One line per listed id whose script is gone, sits in two folders, or has another hook than the list."""
    out = []
    for i, hook in hooks.items():
        found = [p for d in FOLDERS for p in [Path(root) / "scripts/facts" / d / f"{i}.json"] if p.exists()]
        if len(found) != 1: out.append(f"{i}: {len(found)} scripts with this id, want 1"); continue
        now = json.loads(found[0].read_text(encoding="utf-8")).get("hook")
        if now != hook: out.append(f"{i}: the list says {hook!r}, {found[0].parent.name}/{i}.json says {now!r}. Read the new hook: still a plain checked fact? "
                                   "Copy it to data/opening_guess.json. If not, delete the entry.")
    return out


def listed(): return json.loads((ROOT / "data/opening_guess.json").read_text(encoding="utf-8"))["hooks"]


def test_every_listed_hook_still_matches_its_script():
    assert not problems(listed(), ROOT), "\n" + "\n".join(problems(listed(), ROOT))


def test_every_listed_script_passes_guess_ok():
    for i in listed():
        p = next(p for d in FOLDERS for p in [ROOT / "scripts/facts" / d / f"{i}.json"] if p.exists())
        assert facts.guess_ok(json.loads(p.read_text(encoding="utf-8"))), i


def test_no_maybes_questions_or_dates_in_the_list():
    for i, h in listed().items():
        assert not re.search(r"\b(if|would|could|might|may|probably|maybe|perhaps|tomorrow|tonight)\b|'d\b|\?", h, re.I), (i, h)


@pytest.mark.parametrize("folder", ["queue", "to_check"])
def test_a_changed_deleted_or_doubled_script_is_caught(tmp_path, folder):
    for d in FOLDERS: (tmp_path / "scripts/facts" / d).mkdir(parents=True)
    p = tmp_path / "scripts/facts" / folder / "900.json"
    p.write_text(json.dumps({"id": "900", "hook": "Snow is loud."}))
    assert problems({"900": "Snow is loud."}, tmp_path) == []
    assert "to_check/900.json says" in problems({"900": "Snow is quiet."}, tmp_path)[0].replace("queue/", "to_check/")
    (tmp_path / "scripts/facts/done/900.json").write_text(p.read_text()); assert "2 scripts" in problems({"900": "Snow is loud."}, tmp_path)[0]
    assert "0 scripts" in problems({"901": "x"}, tmp_path)[0]
