import sys,random,tempfile
from pathlib import Path
sys.path.insert(0,'src')
import scene, thumbs, clip_source as CS
from PIL import Image,ImageDraw
import render as R
ids=open('chk.txt').read().split(); ims=[]
tmp=tempfile.mkdtemp()
for n,i in enumerate(ids):
    bg,fp=scene.still('x',tmp,set(),random.Random(1),n,['pb:'+i],None,[0])
    if scene.LAST_PICK[0] is None or CS.spec_of(scene.LAST_PICK[0])!='pb:'+i: print('MISSING',i); continue
    im=Image.new('RGB',(640,206)); c=Image.open(fp).convert('RGB').resize((320,180)); im.paste(c,(0,26)); im.paste(bg.resize((320,180)),(320,26))
    ImageDraw.Draw(im).text((4,2),f"{i} luma {scene.LAST_LOOK[0][0]:.0f} {scene.LAST_LOOK[1] or ''}",font=R.font('Bold',18),fill=(255,220,0)); ims.append(im)
    if i in sys.argv[1].split(','):
        for st in thumbs.STYLES: thumbs.make(f'out/th-{i}-{st}.jpg','YOUR BRAIN AT 3 AM',st,fp,None,1,thumb_text='YOUR BRAIN AT 3 AM')
for p in range(0,len(ims),24):
    b=ims[p:p+24]; o=Image.new('RGB',(1920,206*((len(b)+2)//3)))
    for k,x in enumerate(b): o.paste(x,(k%3*640,k//3*206))
    o.save(f'out/chk-{p//24}.jpg',quality=85)
