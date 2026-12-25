# even delivery: slower where the engine rushes, faster where it drags; then one scale for the wanted words a minute. python tune.py SPEC BASE GOAL OUT
import sys;from voice import *
spec,b,goal,out=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),sys.argv[4]
G=groups();N=[g for g in G if g["who"]=="N"];OTH={0:1.0}
nw=lambda t:len(re.findall(r"[\w'-]+",t))
ph=lambda t:sum(c.isalpha() or c in "ʌəɪʊɔæɑɛɜ" for c in globals()["G2"](t))
G2=lambda t:__import__("kk").G[False](t)[0]
char=json.load(open("char.json")) if os.path.exists("char.json") else {}
fix=sum(char.get(g["text"],1.1) for g in G if g["who"] in "YPC")
pau=sum(BASE+g["pause"] for g in G)-G[-1]["pause"]-BASE
d={g["text"]:len(line(g["text"],spec,b))/SR for g in N};r={t:ph(t)/(x+.12) for t,x in d.items()};m=float(np.median(list(r.values())))
v={t:b*float(np.clip((m/r[t])**.7,.86,1.16)) for t in d}
W=sum(nw(g["text"]) for g in G)
s=1.0
for k in range(3):
    dur={t:len(line(t,spec,round(v[t]*s,3)))/SR for t in d};T=sum(dur.values())+fix+pau;w=W/T*60;print("round",k,"scale",round(s,3),"total",round(T,1),"wpm",round(w,1),flush=True)
    if abs(w-goal)<1.5: break
    want=W/goal*60-fix-pau;s*=sum(dur.values())/want
json.dump({"spec":spec,"speed":{t:round(v[t]*s,3) for t in d}},open(out,"w"),indent=1)
for t in d: print(round(v[t]*s,2),round(dur[t],2),round(ph(t)/(dur[t]+.12),1),t)
