"""TEMP (dry branch only): compact candidate sheets and check of pinned clips. jobs: dry/jobs/*.json
{"mode":"search"|"verify","land":bool,"per":14,"rows":[{"key","text","q":[...]|"specs":[...]}]}"""
import sys, json, io, os, re, subprocess, tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
R=Path(__file__).resolve().parent.parent; sys.path[:0]=[str(R/"src"),str(R/"tools")]
import numpy as np
from PIL import Image, ImageDraw
import clip_candidates as CC, clip_source as CS
OUT=R/"out"; OUT.mkdir(exist_ok=True)
import requests,time
def still(u):
    for k in range(7):
        try:
            r=requests.get(u,timeout=30)
            if r.ok: return Image.open(io.BytesIO(r.content)).convert("RGB")
            if r.status_code in(403,404): return None
        except Exception: pass
        time.sleep(3*2**k if k<4 else 45)
    return None
def crop(im,land):
    a=16/9 if land else 9/16; w=min(im.width,im.height*a); h=min(im.height,im.width/a)
    return im.crop((int(im.width/2-w/2),int(im.height/2-h/2),int(im.width/2+w/2),int(im.height/2+h/2)))
def sheet(name,rows,land,W=1500,cw=None):
    cw,ch=((cw or 184),round((cw or 184)*9/16)) if land else (104,185); f=CC.font(14); fb=CC.font(15,True); fs=CC.font(11)
    per=W//(cw+2)
    def hh(r): return 40+max(1,-(-len(r["cells"])//per))*(ch+15)
    pages,cur,y=[],[],0
    for r in rows:
        if cur and y+hh(r)>1500: pages.append(cur); cur,y=[],0
        cur.append(r); y+=hh(r)
    if cur: pages.append(cur)
    for pi,rs in enumerate(pages,1):
        im=Image.new("RGB",(W,sum(map(hh,rs))+4),(20,20,24)); d=ImageDraw.Draw(im); y=0
        for r in rs:
            d.line((0,y,W,y),fill=(110,110,120)); d.text((4,y+2),r["key"]+"  "+r["text"][:170],font=fb,fill=(255,214,0)); d.text((4,y+21),r.get("sub","")[:200],font=f,fill=(150,190,255))
            for i,c in enumerate(r["cells"]):
                x=(i%per)*(cw+2); yy=y+40+(i//per)*(ch+15)
                if c["im"]: im.paste(c["im"].resize((cw,ch)),(x,yy))
                else: d.text((x+4,yy+20),"DEAD",font=fb,fill=(255,60,60))
                d.text((x,yy+ch),c["lab"],font=fs,fill=(220,220,220))
            y+=hh(r)
        im.save(OUT/f"{name}-p{pi:02d}.jpg",quality=82)
def search(j,name):
    S=CC.Search(R/".cache/clips/searches.json",150,5); land=j["land"]; per=j.get("per",14); n=0; idx={}; rows=[]
    CC.TOP=30
    for r in j["rows"]:
        items=[];seen=set(); cap=j.get('cap',28)
        for q in r["q"]:
            got=[]
            for p in("px","pb"):
                try: got+=S.top(p,q,land)[:per]
                except Exception as e: print("search failed",p,q,type(e).__name__)
            for i in got:
                if i["spec"] not in seen and len(items)<cap: seen.add(i["spec"]); items.append(dict(i))
        r["items"]=items; rows.append(r)
    S.save()
    urls=list({i["thumb"] for r in rows for i in r["items"]})
    with ThreadPoolExecutor(3) as ex: pics=dict(zip(urls,ex.map(still,urls)))
    print('no still:',sum(v is None for v in pics.values()),'of',len(pics))
    for r in rows:
        r["cells"]=[]
        for i in r["items"]:
            n+=1; t=pics[i["thumb"]]; t=crop(t,land) if t else None; idx[n]={k:i[k] for k in("spec","title","url","creator","duration","w","h")}
            if t: idx[n]["luma"]=round(float(np.asarray(t.convert("L")).mean()),1)
            r["cells"].append({"im":t,"lab":f"{n} {i['duration']}s"+("" if land else "")})
        r["sub"]=" / ".join(r["q"])
    sheet(name,rows,land,cw=j.get('cw')); (OUT/f"{name}.json").write_text(json.dumps(idx,indent=0,ensure_ascii=False))
    print(name,len(rows),"rows",n,"candidates")
def nasa(j,name):
    import urllib.parse as U
    n=0; idx={}; rows=[]
    STOP=set("image photograph photo nasa of the a and art graphic view amateur full closest approaching".split())
    def hits(q):
        for k in range(5):
            try:
                r=requests.get("https://images-api.nasa.gov/search?"+U.urlencode({"q":q,"media_type":"image","page_size":40}),timeout=30)
                if r.ok: return r.json()["collection"]["items"]
                if r.status_code in(400,404): return []
            except Exception: pass
            time.sleep(3*2**k)
        return []
    for r in j["rows"]:
        w=[x for x in r["key"].replace("'s","").split() if x.lower() not in STOP and not (x.isdigit() and len(x)==4)]
        w=["artist concept" if x.lower() in("illustration","diagram") else x for x in w]; items=[]; seen=set(); tried=[]
        cand=[" ".join(w)]+[" ".join(w[:k]) for k in range(len(w)-1,1,-1)]
        for q in dict.fromkeys(cand+r.get("q",[])):
            tried.append(q)
            for h in hits(q)[:12]:
                d=h["data"][0]
                if d["nasa_id"] not in seen and h.get("links"): seen.add(d["nasa_id"]); items.append((d,h["links"][0]["href"]))
            if len(items)>=10: break
        r["items"]=items[:10]; r["sub"]=" / ".join(tried); rows.append(r)
    urls=list({u for r in rows for _,u in r["items"]})
    with ThreadPoolExecutor(6) as ex: pics=dict(zip(urls,ex.map(still,urls)))
    for r in rows:
        r["cells"]=[]
        for d,u in r["items"]:
            n+=1; t=pics[u]; idx[n]={"spec":"nasa:"+d["nasa_id"],"title":d.get("title"),"center":d.get("center"),"credit":d.get("secondary_creator") or d.get("photographer"),"desc":(d.get("description") or "")[:300],"href":u,"size":t.size if t else None}
            r["cells"].append({"im":crop(t,True) if t else None,"lab":f"{n} {(d.get('title') or '')[:18]}"})
    sheet(name,rows,True,cw=148); (OUT/f"{name}.json").write_text(json.dumps(idx,indent=0,ensure_ascii=False)); print(name,n)
import threading
_L=threading.Lock(); _T=[0.0]
def pace(s):
    """One Pixabay API request per 2.4 s in this job: the key is shared with the real renders (100 a minute)."""
    if not s.startswith("pb:"): return
    with _L:
        w=_T[0]+2.4-time.time()
        if w>0: time.sleep(w)
        _T[0]=time.time()
def pbinfo(s):
    if not s.startswith("pb:"): return None
    pace(s)
    for k in range(4):
        try:
            r=requests.get("https://pixabay.com/api/videos/",params={"key":os.environ["PIXABAY_API_KEY"],"id":s[3:]},timeout=20)
            if r.ok:
                h=r.json()["hits"]; h=h[0] if h else None
                return h and {"url":(h["videos"].get("medium") or h["videos"]["small"])["url"].split("?")[0],"sec":h["duration"],"by":h["user"],"page":h["pageURL"],"title":h["tags"][:80]}
        except Exception as e: print(type(e).__name__)
        time.sleep(15)
    return None
def frame(p,at):
    r=subprocess.run(["ffmpeg","-v","error","-ss",str(at),"-i",str(p),"-frames:v","1","-vf","scale=640:-2","-f","image2pipe","-c:v","mjpeg","-"],capture_output=True)
    try: return Image.open(io.BytesIO(r.stdout)).convert("RGB")
    except Exception: return None
def verify(j,name):
    land=j["land"]; tmp=Path(tempfile.mkdtemp()); specs=list(dict.fromkeys(s for r in j["rows"] for s in r["specs"])); res={}
    INFO={}
    def viaurl(s):  # same path as longform_sleep.Clips: the stored url, one API call per clip
        i=INFO[s]=pbinfo(s)
        if not i: return None
        for k in range(4):
            r=requests.get(i["url"],timeout=90)
            if r.ok: q=tmp/(re.sub(r"\W","_",s)+".mp4"); q.write_bytes(r.content); return q
            time.sleep(20)
    def one(s):
        for k in range(3):
            if j.get("pbinfo") and s.startswith("pb:"): p=viaurl(s)
            else: pace(s); p=CS.resolve(s,6,tmp,land)
            if p: break
            time.sleep(65 if s.startswith("pb:") else 10)
        if not p: return s,None
        fr=[frame(p,t) for t in(0.1,2.4)]; lk=CS.look(p,land)
        d=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration:stream=width,height","-of","csv=p=0",str(p)],capture_output=True,text=True).stdout.split()
        Path(p).unlink(missing_ok=True)
        return s,(fr,lk,d)
    with ThreadPoolExecutor(4) as ex: res=dict(ex.map(one,specs))
    for r in j["rows"]:
        r["cells"]=[]; r["sub"]=" ".join(r["specs"])
        for s in r["specs"]:
            v=res[s]
            if not v: r["cells"].append({"im":None,"lab":s[:16]}); continue
            fr,lk,d=v; dk=" DARK" if lk and CS.dark(lk[0],lk[2]) else ""
            for k,f in enumerate(fr): r["cells"].append({"im":crop(f,land) if f else None,"lab":(s[:16] if k==0 else f"L{lk[0]:.0f}{dk}" if lk else "?")})
    sheet(name,j["rows"],land)
    dead=[s for s in specs if not res[s]]
    (OUT/f"{name}.json").write_text(json.dumps({"checked":len(specs),"dead":dead,"info":{s:{"luma":v[1] and round(v[1][0],1),"probe":v[2]} for s,v in res.items() if v},"pb":INFO,"notes":{s:CS.NOTES.get(s) for s in specs}},indent=0,ensure_ascii=False))
    print("VERIFY",name,"checked",len(specs),"dead",dead)
for p in [R/"dry/jobs"/f"{sys.argv[1]}.json"]:
    j=json.loads(p.read_text()); {"search":search,"verify":verify,"nasa":nasa}[j["mode"]](j,p.stem)
