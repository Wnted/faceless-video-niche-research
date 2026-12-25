# voice chain with STATIC gain (no loudnorm riding): master.py in.wav out.wav [LUFS]
import sys,subprocess as sp,numpy as np,soundfile as sf,pyloudnorm as L
def ff(i,o,af): sp.run(["ffmpeg","-v","error","-y","-i",i,"-ac","1","-af",af,"-ar","48000","-c:a","pcm_f32le",o],check=True)
i,o=sys.argv[1:3];G=float(sys.argv[3]) if len(sys.argv)>3 else -15
def lu(f): a,s=sf.read(f);return L.Meter(s).integrated_loudness(a)
t=o+".t.wav"
ff(i,t,f"volume={-18-lu(i):.2f}dB")
u=o+".u.wav"
ff(t,u,"highpass=f=70,equalizer=f=300:t=q:w=1:g=-1.5,equalizer=f=3200:t=q:w=1:g=2.5,treble=g=2:f=8000,acompressor=threshold=-22dB:ratio=2.2:attack=8:release=120:knee=4")
g=G-lu(u)
for _ in range(3):
    ff(u,o,f"volume={g:.2f}dB,aresample=192000,alimiter=limit=0.84:attack=4:release=60:level=0,aresample=48000");g+=G-lu(o)
a,s=sf.read(o);sf.write(o,a,s,subtype="PCM_24");import os;os.remove(t);os.remove(u);print(o,round(lu(o),2),"peak",round(20*np.log10(abs(a).max()),2))
