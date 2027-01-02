"""Озвучка локальными голосами Piper. python make_voice.py <папка с голосами> [id реплик]"""
import json,subprocess,sys,pathlib,wave
V=pathlib.Path(sys.argv[1]); H=pathlib.Path(__file__).parent; O=H/'voice'
# голос, темп (больше = медленнее), сдвиг тона в полутонах
CAST={'mom':('irina',.95,0),'boy':('irina',1.18,5),'gran':('irina',1.05,-3),'dad':('denis',1.0,-1),'narr':('dmitri',1.0,-1)}
D=O/'durations.json'; out=json.loads(D.read_text()) if D.exists() else {}; only=sys.argv[2:]
for l in json.loads((H/'script.json').read_text()):
    if only and l['id'] not in only: continue
    v,ls,st=CAST[l['who']]; raw=O/'raw.wav'; f=O/f"{l['id']}.wav"
    subprocess.run([sys.executable,'-m','piper','-m',V/f'{v}.onnx','-c',V/f'{v}.onnx.json','--length-scale',str(ls),'--sentence-silence','0.22','-f',raw],input=l['text'].encode(),check=True,capture_output=True)
    k=2**(st/12); sr=wave.open(str(raw)).getframerate()
    trem=',tremolo=f=6:d=0.25' if l['who']=='gran' else ''
    af=f"asetrate={int(sr*k)},aresample=48000{trem},silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,loudnorm=I=-17:TP=-2:LRA=7,aresample=48000"
    subprocess.run(['ffmpeg','-v','error','-y','-i',raw,'-af',af,'-ac','1',f],check=True)
    w=wave.open(str(f)); out[l['id']]=round(w.getnframes()/w.getframerate(),2)
(O/'raw.wav').unlink(); (O/'durations.json').write_text(json.dumps(out,indent=1)); print(out,'total',round(sum(out.values()),1))
