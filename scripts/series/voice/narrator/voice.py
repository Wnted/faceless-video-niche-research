# narrator lines -> list of (audio) per spoken line. python voice.py SPEC SPEED
import sys,re,json,hashlib,os
from kk import *
exec(open("part1.py").read())
SAY={"So it's just Craig, Yvonne and the pot.":"So it's just Craig, Yvonne, and the pot."}
BASE=.05;SR=24000
def groups():
    G=[]
    for i,r in enumerate(R):
        t=r[1]
        if t.startswith("|"): G[-1]["rows"].append(i);G[-1]["text"]+=" "+t[1:]
        else: G.append(dict(who=r[0],rows=[i],text=t))
        G[-1]["pause"]=r[2]
    return G
def trim(x,sr=SR):
    e=np.abs(x)>10**(-50/20)*np.abs(x).max();i=np.flatnonzero(e);return x[max(0,i[0]-int(.06*sr)):i[-1]+int(.04*sr)]
def shrink(x,sr=SR,mx=.16):
    f=int(.01*sr);n=len(x)//f;r=np.sqrt((x[:n*f].reshape(n,f)**2).mean(1));q=r<10**(-42/20)*np.abs(x).max();out=[];c=0
    for i in range(n):
        c=c+1 if q[i] else 0
        if c*.01<=mx: out.append(x[i*f:i*f+f])
    return np.concatenate(out)
def line(t,spec,v):
    t=SAY.get(t,t);h="cache/"+hashlib.md5(f"{t}{spec}{v:.3f}p6".encode()).hexdigest()+".npy"
    if not os.path.exists(h): os.makedirs("cache",exist_ok=True);np.save(h,shrink(trim(say(t,spec,v)[0])))
    x=np.load(h).copy();k=int(.005*SR);x[:k]*=np.linspace(0,1,k);x[-k:]*=np.linspace(1,0,k);return x
if __name__=="__main__":
    spec,v=sys.argv[1],float(sys.argv[2]);tot=0;ws=0
    for g in groups():
        if g["who"]!="N": tot+=1.2 if g["who"]!="-" else 0; tot+=BASE+g["pause"];ws+=len(g["text"].split());continue
        x=line(g["text"],spec,v);d=len(x)/SR;n=len(re.findall(r"[\w'-]+",g["text"]));ws+=n;tot+=d+BASE+g["pause"];print(f"{d:5.2f} {n/d*60:4.0f} {g['text']}")
    print(spec,v,"words",ws,"total",round(tot,1),"wpm",round(ws/tot*60))
