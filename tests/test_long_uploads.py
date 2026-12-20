import datetime as dt, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import long_uploads as lu


class FakeYT:
    def __init__(self, st=None, fail=False): self.st, self.fail = st, fail
    def channels(self): return self
    def list(self, **kw): return self
    def execute(self):
        if self.fail: raise RuntimeError("403 insufficient scope")
        return {"items": [{"status": {"longUploadsStatus": self.st}}]}


def test_unknown_is_allowed(tmp_path, monkeypatch):
    monkeypatch.setattr(lu, "STATE", tmp_path / "lu.json")
    assert lu.allowed("quiz_long") and lu.status("quiz") is None


def test_check_records_and_blocks(tmp_path, monkeypatch):
    monkeypatch.setattr(lu, "STATE", tmp_path / "lu.json")
    assert lu.check(FakeYT("eligible"), "quiz_long") == "eligible"
    assert json.loads((tmp_path / "lu.json").read_text())["quiz"]["status"] == "eligible"
    assert not lu.allowed("quiz") and not lu.allowed("quiz_long") and lu.allowed("facts")
    lu.check(FakeYT("allowed"), "quiz")
    assert lu.allowed("quiz_long")


def test_api_error_keeps_state_and_never_raises(tmp_path, monkeypatch):
    monkeypatch.setattr(lu, "STATE", tmp_path / "lu.json")
    lu.record("facts", "disallowed")
    assert lu.check(FakeYT(fail=True), "facts_long") is None
    assert not lu.allowed("facts")


def test_stale_status_counts_as_unknown(tmp_path, monkeypatch):
    monkeypatch.setattr(lu, "STATE", tmp_path / "lu.json")
    old = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=lu.STALE_DAYS + 1)
    lu.record("quiz", "eligible", now=old)
    assert lu.allowed("quiz")


def test_duration_of_missing_file_is_none(tmp_path):
    assert lu.duration(tmp_path / "nope.mp4") is None
