import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("merge_state", Path(__file__).resolve().parent.parent / "scripts" / "merge_state.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)


def test_selftest():
    m.selftest()


def test_add_add_funnel():
    assert m.merge(None, {"quiz": {"id": "Q"}}, {"facts": {"id": "F"}}) == {"quiz": {"id": "Q"}, "facts": {"id": "F"}}
