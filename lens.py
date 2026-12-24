import sys, random, json
sys.path.insert(0, "src")
import pub_quiz as P, questions as Q
from make_video import tts_factory
raw = tts_factory(1.1); v = sys.argv[1]; memo = {}
def tts(t, v):
    if t not in memo: memo[t] = raw(t, v)
    return memo[t]
used = set(); bank = Q.used_ids() if hasattr(Q, "used_ids") else None
for nr in range(1, 7):
    r = P.pick(random.Random(f"pub:{nr}"), used=used); s, _, _, t = P.timeline(r, v, tts)
    print("LEN", v, nr, round(t), "third", round(P.third_game(s, r)), "same", P.same_subject(r), flush=True)
    used |= {x["key"] for rd in r for x in rd["rows"]}
