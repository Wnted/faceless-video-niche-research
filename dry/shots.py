"""TEMP: frames of a dry render, one per cut (30% and 80% in) from the clip log, plus frame 0 big."""
import json,sys,subprocess,io,glob
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
out=Path("out")
def frame(p,t,w):
    r=subprocess.run(["ffmpeg","-v","error","-ss",f"{t:.2f}","-i",str(p),"-frames:v","1","-vf",f"scale={w}:-2","-f","image2pipe","-c:v","mjpeg","-"],capture_output=True)
    return Image.open(io.BytesIO(r.stdout)).convert("RGB")
for mp4 in sorted(out.glob("*.mp4")):
    dur=float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(mp4)],capture_output=True,text=True).stdout)
    land="explained" in mp4.name; step=2.0 if land else 1.0; w=184 if land else 180; h=round(w*9/16) if land else 320
    ts=[0.0]+[x*step+0.7 for x in range(int((dur-1)/step))]; per=1500//(w+2); rows=12 if land else 4
    for pi in range(0,len(ts),per*rows):
        c=ts[pi:pi+per*rows]; im=Image.new("RGB",(1500,(-(-len(c)//per))*(h+14)),(20,20,24)); d=ImageDraw.Draw(im)
        for i,t in enumerate(c):
            f=frame(mp4,t,w); im.paste(f.resize((w,h)),((i%per)*(w+2),(i//per)*(h+14))); d.text(((i%per)*(w+2),(i//per)*(h+14)+h),f"{int(t//60)}:{t%60:04.1f}",fill=(255,255,255))
        im.save(out/f"{mp4.stem}-t{pi//(per*rows)+1:02d}.jpg",quality=80)
    frame(mp4,0,540).save(out/f"{mp4.stem}-f0.jpg",quality=88)
