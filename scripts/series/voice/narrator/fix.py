# every narrator line alone must be heard right by both engines; else try nearby speeds. python fix.py a.json
import sys;from voice import *;from ear import *
f=sys.argv[1];C=json.load(open(f));H=[("theyre","their"),("theyre","there"),("yvonne","ivan"),("yvonne","ivon"),("yvonne","evan"),("yvonne","yvon")]
SUB=dict(H and [(b,a) for a,b in H])
def ok(x,t):
    w=norm(t);e=0;hs=[]
    for r in(pk(),wh()):
        h=norm(hear(r,x,SR).text);hs.append(" ".join(h))
        from difflib import SequenceMatcher as S
        for o,a,b,c,d in S(None,w,h,autojunk=False).get_opcodes():
            if o!="equal" and not(b-a==d-c and all((p,q) in H for p,q in zip(w[a:b],h[c:d]))): e+=max(b-a,d-c)
    return e,hs
for t,v in list(C["speed"].items()):
    best=None
    for k in(1,.95,1.04,.9,1.08,.86):
        s=round(v*k,3);e,h=ok(line(t,C["spec"],s),t)
        if best is None or e<best[0]: best=(e,s,h)
        if not e: break
    C["speed"][t]=best[1]
    if best[0] or best[1]!=v: print(t,"|",v,"->",best[1],"errors left",best[0],best[2] if best[0] else "",flush=True)
json.dump(C,open(f,"w"),indent=1);print("done",f,flush=True)
