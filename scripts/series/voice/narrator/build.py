# python build.py a.json voice.wav words.json   (chars/Y0.wav P0.wav P1.wav C0.wav = side characters, 24 kHz)
import sys,subprocess as sp;from voice import *;from ear import *
import pyloudnorm as L
import kk
sounds=lambda w:kk.G[False](re.sub(r"[^\w'’-]","",w))[0].strip()   # what the mouth has to do
cfg,wout,jout=sys.argv[1:4];C=json.load(open(cfg));spec=C["spec"]
G=groups();cnt={}
def lvl(x,db=-20):
    n=len(x)//480;r=np.sqrt((x[:n*480].reshape(n,480)**2).mean(1));r=r[r>r.max()*.1];return x*10**(db/20)/np.sqrt((r**2).mean())
def side(w):
    i=cnt.get(w,0);cnt[w]=i+1;x,sr=sf.read(f"chars/{w}{i}.wav");assert sr==SR;return trim(x)
GAIN={"Y":0,"P":0,"C":-1}
P=[np.zeros(int(.05*SR))];t=.05
nar=np.concatenate([line(g["text"],spec,C["speed"][g["text"]]) for g in G if g["who"]=="N"]);ng=-20  # one gain for all narrator lines: nothing rides up and down
n=len(nar)//480;r=np.sqrt((nar[:n*480].reshape(n,480)**2).mean(1));r=r[r>r.max()*.1];ng=10**(-1)/np.sqrt((r**2).mean())
for g in G:
    if g["who"]=="-": g["a"]=t;x=np.zeros(0);z=g["pause"]
    else:
        x=line(g["text"],spec,C["speed"][g["text"]])*ng if g["who"]=="N" else lvl(side(g["who"]),-20+GAIN[g["who"]]);g["a"]=t;z=BASE+g["pause"]
    if g is G[-1]: z=.35
    g["x"]=x;P+=[x,np.zeros(int(z*SR))];g["b"]=t+len(x)/SR;t=g["b"]+int(z*SR)/SR
y=np.concatenate(P).astype(np.float32);sf.write("raw.wav",y,SR);sp.run([sys.executable,"master.py","raw.wav",wout,"-15"],check=True)
# words: times from Parakeet per line, then the whole finished file is heard by two engines
from difflib import SequenceMatcher as SM
mas,ms=sf.read(wout,dtype="float32");WW=[]
disp=lambda t:re.findall(r"[\w'’-]+[^\w\s]*",t.replace('"',''))
bad=0
for gi,g in enumerate(G):
    if g["who"]=="-": continue
    tx=disp(g["text"]);seg=mas[int(g["a"]*ms):int((g["b"]+.03)*ms)];hw=words(hear(pk(),seg,ms))
    A=[re.sub(r"[^a-z]","",re.sub("-","",w.lower())) for w in tx];B=[re.sub(r"[^a-z0-9]","",w.lower()) for w,_ in hw]
    B=[{"$42":"fortytwo","42":"fortytwo","11":"eleven","19":"nineteen","6":"six","4":"four"}.get(b,b) for b in B]
    st=[None]*len(A)
    for i,j,k in SM(None,A,B,autojunk=False).get_matching_blocks():
        for q in range(k): st[i+q]=max(0,hw[j+q][1])
    un=[A[i] for i in range(len(A)) if st[i] is None]
    if un: bad+=len(un);print("line",gi,"no time for",un,"| heard:"," ".join(w for w,_ in hw))
    st[0]=0.0;known=[i for i in range(len(A)) if st[i] is not None];D=g["b"]-g["a"]
    ln=np.array([len(a)+1 for a in A],float);cum=np.concatenate([[0],np.cumsum(ln)])
    kx=[cum[i] for i in known]+[cum[-1]];ky=[st[i] for i in known]+[D];s=np.interp(cum,kx,ky)
    for i,w in enumerate(tx): WW.append(dict(w=w,a=round(g["a"]+float(s[i]),2),b=round(g["a"]+float(s[i+1]),2),who=dict(N="narrator",Y="yvonne",P="potato",C="customer")[g["who"]],line=gi,ph=sounds(w),**({"swear":True} if re.match("fuck|shit",A[i]) else {})))
for p,q in zip(WW,WW[1:]):  # a first word shorter than the recogniser's 80 ms grid
    if p['b']-p['a']<.07 and q['b']-p['a']>.2: p['b']=q['a']=round(p['a']+.09,2)
# pictures
k=0;pic=[];gl={i:g for g in G for i in g["rows"]}
for i,r in enumerate(R):
    n=len(disp(r[1].lstrip("|")));a=WW[k]["a"] if n else gl[i]["a"];pic.append(dict(n=ID[i],id=LABEL.get(ID[i],str(ID[i])),a=round(a,2),words=r[1].lstrip("|"),place=r[3],size=r[4]));k+=n
assert len(ID)==len(R) and k==len(WW);pic[0]["a"]=0.0;T=len(mas)/ms
for p,q in zip(pic,pic[1:]+[dict(a=T)]): p["len"]=round(q["a"]-p["a"],2)
json.dump(dict(audio=os.path.basename(wout),voice=spec,seconds=round(T,2),words=WW,pictures=pic),open(jout,"w"),indent=0,ensure_ascii=False)
full=norm(" ".join(g["text"] for g in G))
def chunks(rec):  # at pauses, 12 to 25 s
    out=[];s0=0
    for g,h in zip(G,G[1:]+[None]):
        if h is None or g["b"]-s0>14: e=T if h is None else h["a"]-.02;out+=norm(hear(rec,mas[int(s0*ms):int(e*ms)],ms).text);s0=e
    return out
for nme,rec in(("parakeet",pk()),("whisper",wh())):
    h=chunks(rec);d=[(" ".join(full[max(0,a-2):b+2])," -> "," ".join(h[max(0,c-2):e+2])) for o,a,b,c,e in SM(None,full,h,autojunk=False).get_opcodes() if o!="equal"];print(nme,len(h),"of",len(full),d)
W0=len(WW);print("words",W0,"seconds",round(T,2),"wpm",round(W0/(WW[-1]["b"]-WW[0]["a"])*60,1),"first swear",next(w for w in WW if w.get("swear")),"pictures",len(pic),"shortest",min(pic,key=lambda p:p["len"]),"longest",max(pic,key=lambda p:p["len"]))
