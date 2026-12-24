import json,re,sys
from pathlib import Path
R=Path('.').resolve()
sys.path[:0]=['src','tools']
import numpy as np, sherpa_onnx, make_video, voice_check as V, say_map
d=Path('sherpa-onnx-whisper-small.en'); f=lambda k:str(next(d.glob('*'+k)))
ear=sherpa_onnx.OfflineRecognizer.from_whisper(encoder=f('encoder.int8.onnx'),decoder=f('decoder.int8.onnx'),tokens=f('tokens.txt'),num_threads=4)
tts=make_video.tts_factory(); voice=sys.argv[1]
def hear(t):
  x=np.concatenate([np.zeros(4800,np.float32),tts(t,voice),np.zeros(9600,np.float32)]); s=ear.create_stream(); s.accept_waveform(24000,x); ear.decode_stream(s); return s.result.text.strip()
b=[q for q in json.load(open(R/'data/original_trivia.json')) if q['theme']=='The Bible']
for q in b:
  t=f"{q['q']} The answer is {q['answer']}."; print(q['id'],'|',t,'\n      =>',hear(t),flush=True)
  print('   why |',q['why'],'\n      =>',hear(q['why']),flush=True)
for f_ in ('022','023'):
  for t in V.script_texts(json.load(open(R/f'scripts/longform_explained/to_check/{f_}.json'))):
    if re.search('Dabbahu|Gabho|Hayli|Erta|Krafla|Envisat|SuitSat|Danakil|McCandless',t): print(f_,'|',t,'\n      =>',hear(t),flush=True)
