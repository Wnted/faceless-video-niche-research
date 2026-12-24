import sys,random; sys.path[:0]=['src']
from pathlib import Path
import tiktok_quiz as TQ, phone_check as C, tempfile, collections
TQ.HIST=Path(tempfile.mkdtemp())/'h.json'
fmt=sys.argv[1]; bad=[]; n=0
def test(q,lv,name):
    global n
    L=TQ.layers(q); th=TQ.THINK[lv]; bg=TQ.background(lv,1)
    for t in (0.0,1.2,th+0.02):
        ms=[C.edges(TQ.A.compose(bg,[s for s in TQ.sprites(q,L,lv,t+k*.2,th) if not s.img.info.get('behind')])) for k in range(3)]; n+=1
        for p in C.look(ms): bad.append((name,lv,round(t,1),p))
if fmt=='emoji':
    pool=TQ.emoji_pool()
    for k,x in enumerate(pool[int(sys.argv[2])::3]):
        for lv in ({'easy':[0] if x[0] in('movie','country','word') and len(x[2])<=9 else [1],'medium':[2+k%3],'hard':[6] if x[2] in TQ.TOP else [5]}[x[3]]):
            test(dict(kind='emoji',cat=x[0],emoji=x[1],answer=x[2],hints=TQ.hint_plan(x[2],lv,random.Random(1))),lv,x[1]+x[2])
else:
    for s in range(int(sys.argv[2])):
        for lv,q in enumerate(TQ.ROUNDS[fmt](random.Random(s))): test(q,lv,q['q'])
print(fmt,n,'windows',len(bad),'bad',collections.Counter(b[3][0] for b in bad))
for b in bad[:40]: print(b)
