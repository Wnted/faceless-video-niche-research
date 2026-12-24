import sys, random
sys.path.insert(0, "src")
import pub_quiz as P
from longform_quiz import VOICES
from make_video import tts_factory
raw = tts_factory(1.1); memo = {}; v = VOICES[int(sys.argv[1])]
def tts(t, v):
    if (t, v) not in memo: memo[(t, v)] = raw(t, v)
    return memo[(t, v)]
used = set()
for n in range(1, 7):
    R = P.pick(random.Random(f"pub:{n}"), None, used, set()); used |= {r["key"] for rd in R for r in rd["rows"]}
    s, _, c, t = P.timeline(R, v, tts)
    print("LEN", n, v, round(t), "third", round(P.third_game(s, R)), [round(x[0]) for x in c], flush=True)
