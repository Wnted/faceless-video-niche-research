#!/usr/bin/env python3
"""3-way JSON merge for state/*.json conflicts during push_state.sh's `git pull --rebase`.

Two workflows that finish at the same time both change state (e.g. 2026-12-19: quiz long-form and facts long-form
both created state/funnel.json -> add/add conflict, the facts upload was never recorded). Git can't merge JSON, so:
  dict: keys only one side changed take that side; keys both changed recurse (dicts) or take MINE (this run's).
  list of {"id": ...}: THEIRS in order, then MINE's new ids appended; ids MINE changed vs base replace theirs.
  list of scalars: THEIRS + MINE's items theirs lacks.
During a rebase, stage 2 is upstream (theirs) and stage 3 is the commit being replayed (mine).

usage: merge_state.py <file> [<file>...]   (resolves + `git add`s each; exit 1 if any file can't be merged)
       merge_state.py selftest
"""
import json
import subprocess
import sys


def merge(base, theirs, mine):
    if mine == theirs or mine == base:
        return theirs
    if theirs == base:
        return mine
    if isinstance(theirs, dict) and isinstance(mine, dict):
        b = base if isinstance(base, dict) else {}
        out = dict(theirs)
        for k, v in mine.items():
            out[k] = merge(b.get(k), theirs[k], v) if k in theirs else v
        for k in b:  # deleted by mine, untouched by theirs -> delete
            if k not in mine and k in theirs and theirs[k] == b[k]:
                del out[k]
        return out
    if isinstance(theirs, list) and isinstance(mine, list):
        b = base if isinstance(base, list) else []
        keyed = lambda l: all(isinstance(x, dict) and "id" in x for x in l)
        if keyed(theirs) and keyed(mine) and keyed(b):
            bmap = {x["id"]: x for x in b}
            out = list(theirs)
            pos = {x["id"]: i for i, x in enumerate(out)}
            for x in mine:
                if x["id"] not in pos:
                    pos[x["id"]] = len(out); out.append(x)
                elif bmap.get(x["id"]) != x:  # this run changed it
                    out[pos[x["id"]]] = merge(bmap.get(x["id"]), out[pos[x["id"]]], x)
            return out
        seen = list(theirs)
        return seen + [x for x in mine if x not in theirs and x not in b]
    return mine


def stage(path, n):
    r = subprocess.run(["git", "show", f":{n}:{path}"], capture_output=True, text=True)
    return json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip() else None


def resolve(path):
    try:
        base, theirs, mine = stage(path, 1), stage(path, 2), stage(path, 3)
    except json.JSONDecodeError as e:
        print(f"merge_state: {path} is not valid JSON on one side: {e}"); return False
    if theirs is None or mine is None:
        print(f"merge_state: {path} was deleted on one side, not merging"); return False
    with open(path, "w", encoding="utf-8") as f:
        json.dump(merge(base, theirs, mine), f, indent=1, ensure_ascii=False)
    subprocess.run(["git", "add", path], check=True)
    print(f"merge_state: merged {path}")
    return True


def selftest():
    # add/add on funnel.json (the 2026-12-19 case)
    assert merge(None, {"quiz": {"id": "Q"}}, {"facts": {"id": "F"}}) == {"quiz": {"id": "Q"}, "facts": {"id": "F"}}
    # same key changed both sides: nested keys merge, scalar clash -> mine
    assert merge({"a": {"x": 1, "y": 1}}, {"a": {"x": 2, "y": 1}}, {"a": {"x": 1, "y": 3}}) == {"a": {"x": 2, "y": 3}}
    assert merge({"n": 1}, {"n": 2}, {"n": 3}) == {"n": 3}
    # video lists: both appended, theirs updated views on an old one
    b = [{"id": "A", "views": 1}]
    t = [{"id": "A", "views": 9}, {"id": "B"}]
    m = [{"id": "A", "views": 1}, {"id": "C"}]
    assert merge(b, t, m) == [{"id": "A", "views": 9}, {"id": "B"}, {"id": "C"}]
    # mine changed an existing record, theirs didn't
    assert merge(b, [{"id": "A", "views": 1}, {"id": "B"}], [{"id": "A", "views": 5}]) == [{"id": "A", "views": 5}, {"id": "B"}]
    # scalar lists (used ids)
    assert merge({"used": ["1"]}, {"used": ["1", "2"]}, {"used": ["1", "3"]}) == {"used": ["1", "2", "3"]}
    # deleted on mine only
    assert merge({"a": 1, "b": 2}, {"a": 1, "b": 2, "c": 3}, {"a": 1}) == {"a": 1, "c": 3}
    print("merge_state selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["selftest"]:
        selftest(); sys.exit(0)
    ok = all([resolve(p) for p in sys.argv[1:]])
    sys.exit(0 if ok else 1)
