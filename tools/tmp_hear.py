import sys; sys.path[:0]=['tools','src']
import re,json,numpy as np, sherpa_onnx, make_video, quiz_theme as QT
from pathlib import Path
from voice_roundtrip import likeness
d=Path('sherpa-onnx-whisper-small.en'); f=lambda k:str(next(d.glob(f'*{k}')))
ear=sherpa_onnx.OfflineRecognizer.from_whisper(encoder=f('encoder.int8.onnx'),decoder=f('decoder.int8.onnx'),tokens=f('tokens.txt'),num_threads=4)
tts=make_video.tts_factory(1.1)
B=[q for q in json.load(open('data/original_trivia.json')) if q['theme'] in ('The Bible: Easy Mix','The Bible: Characters','The Bible: Hard')]
short={k:v['short'] for k,v in json.load(open('data/quiz_why_short.json')).items()}
i,n=map(int,sys.argv[1].split('/'))
for q in B[i::n]:
    for v in ('am_michael','bf_emma'):
        t=f"{q['q']} {q['answer'].rstrip('.')}. {short.get(q['id'],'')}"; x=np.concatenate([np.zeros(4800,np.float32),tts(t,v),np.zeros(9600,np.float32)])
        s=ear.create_stream(); s.accept_waveform(24000,x); ear.decode_stream(s); h=s.result.text.strip()
        miss=[f"{w}~{likeness(w,h)[1]}" for w in dict.fromkeys(re.findall(r"[A-Za-z']{4,}",t)) if likeness(w,h)[0]<1]
        print('HEAR',q['id'],v,'MISS',','.join(miss),'|',t,'|',h,sep='\t',flush=True)
