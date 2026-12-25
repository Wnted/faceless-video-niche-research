# Kokoro direct on onnxruntime with its own official G2P (misaki): no skipped words, blends in memory
import numpy as np,onnxruntime as o,soundfile as sf,sys,re,os
K=os.environ.get("KOKORO","models/kokoro-multi-lang-v1_0/")  # github.com/k2-fsa/sherpa-onnx, release tts-models, kokoro-multi-lang-v1_0.tar.bz2 (Apache 2.0)
NAMES="af_alloy af_aoede af_bella af_heart af_jessica af_kore af_nicole af_nova af_river af_sarah af_sky am_adam am_echo am_eric am_fenrir am_liam am_michael am_onyx am_puck am_santa bf_alice bf_emma bf_isabella bf_lily bm_daniel bm_fable bm_george bm_lewis".split()
V=np.fromfile(K+"voices.bin",np.float32).reshape(54,510,256)
so=o.SessionOptions();so.intra_op_num_threads=4
S=o.InferenceSession(K+"model.onnx",so)
TK={l.rstrip("\n").rsplit(" ",1)[0]:int(l.rsplit(" ",1)[1]) for l in open(K+"tokens.txt",encoding="utf8") if l.strip()}
from misaki import en,espeak
G={b:en.G2P(trf=False,british=b,fallback=espeak.EspeakFallback(british=b)) for b in(False,)}
def style(spec):  # "am_adam" or "am_adam*.6+am_fenrir*.4"
    s=0
    for p in spec.split("+"):
        n,_,w=p.partition("*");s=s+V[NAMES.index(n)]*float(w or 1)
    return s
def say(t,spec,speed):
    ph,_=G[False](t);ids=[TK[c] for c in ph if c in TK];bad=[c for c in ph if c not in TK]
    if bad:print("missing",bad,ph)
    st=style(spec)[len(ids)][None].astype(np.float32)
    return S.run(None,dict(tokens=np.array([[0,*ids,0]],np.int64),style=st,speed=np.array([speed],np.float32)))[0].ravel(),24000
