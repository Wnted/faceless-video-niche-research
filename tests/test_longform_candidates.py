import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import pytest
lf = pytest.importorskip("longform_facts")


def test_done_first_then_newest_queue_skipping_used_and_followups(tmp_path, monkeypatch):
    for sub, ids in (("done", ["001", "002"]), ("queue", ["003", "004", "005", "006"])):
        d = tmp_path / "scripts/facts" / sub; d.mkdir(parents=True)
        for i in ids:
            s = {"id": i, "lines": []}
            if i == "006": s["follows"] = "hit-x"
            (d / f"{i}.json").write_text(json.dumps(s))
    monkeypatch.setattr(lf, "ROOT", tmp_path)
    got = [s["id"] for s in lf.candidates("facts", {"used": ["002", "004"], "made": []})]
    assert got == ["001", "005", "003"]
    assert len(lf.candidates("facts", {"used": ["001"], "made": []}, everything=True)) == 6
