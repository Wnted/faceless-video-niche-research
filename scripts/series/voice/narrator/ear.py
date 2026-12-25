import sherpa_onnx as so,numpy as np,soundfile as sf,re,os,glob
from scipy.signal import resample_poly
P=glob.glob("models/*parakeet*")[0]+"/";W=os.environ.get("WHISPER","models/sherpa-onnx-whisper-small.en/small.en-")
_p=_w=None
def pk():
    global _p
    _p=_p or so.OfflineRecognizer.from_transducer(encoder=P+"encoder.int8.onnx",decoder=P+"decoder.int8.onnx",joiner=P+"joiner.int8.onnx",tokens=P+"tokens.txt",num_threads=3,model_type="nemo_transducer");return _p
def wh():
    global _w
    _w=_w or so.OfflineRecognizer.from_whisper(encoder=W+"encoder.int8.onnx",decoder=W+"decoder.int8.onnx",tokens=W+"tokens.txt",num_threads=3);return _w
def hear(rec,x,sr):
    y=resample_poly(x,16000,sr).astype(np.float32) if sr!=16000 else x.astype(np.float32)
    y=np.concatenate([np.zeros(4800,np.float32),y,np.zeros(8000,np.float32)]);s=rec.create_stream();s.accept_waveform(16000,y);rec.decode_stream(s);return s.result
NUM={"42":"forty two","$42":"forty two dollars","11":"eleven","19":"nineteen","6":"six","4":"four","1":"one"}
def norm(t):
    t=re.sub(r"\$42","forty two dollars",t.lower().replace("’","'"));t=re.sub(r"\d+",lambda m:NUM.get(m[0],m[0]),t)
    return re.sub(r"[^a-z ]"," ",t.replace("'","")).split()
def words(res):  # parakeet: list (word,start) from tokens
    out=[]
    for tk,t in zip(res.tokens,res.timestamps):
        if tk.startswith((" ","▁")) or not out: out.append([tk.strip(" ▁"),t-.3])
        else: out[-1][0]+=tk
    return out
