"""Адаптеры озвучки. Общий интерфейс: synth(lines, out_dir) -> {id: {file, dur}}."""
import base64, json, os, subprocess, urllib.request
import numpy as np, soundfile as sf

class ElevenLabsVoice:
    """https://api.elevenlabs.io — ключ берётся из ELEVENLABS_API_KEY (либо подставляется прокси среды).
    Весь текст идёт ОДНИМ запросом с посимвольными таймкодами: единая интонация, один расход лимита."""
    name = 'elevenlabs'
    def __init__(s, voice_id='nPczCjzI2devNBz1zQrb', model='eleven_v4', settings=None):
        s.voice, s.model, s.settings = voice_id, model, settings or dict(stability=.55, similarity_boost=.8, speed=.86)
    def request(s, text):
        r = urllib.request.Request(f'https://api.elevenlabs.io/v1/text-to-speech/{s.voice}/with-timestamps?output_format=mp3_44100_128', data=json.dumps(dict(text=text, model_id=s.model, language_code='ru', voice_settings=s.settings)).encode(),
            headers={'xi-api-key': os.environ.get('ELEVENLABS_API_KEY', 'proxy-injected'), 'Content-Type': 'application/json'})
        with urllib.request.urlopen(r, timeout=300) as f: print('списано символов:', f.headers.get('character-cost')); return json.load(f)
    def synth(s, lines, out, force=False):
        os.makedirs(out, exist_ok=True); raw, al = f'{out}/narration_raw.mp3', f'{out}/narration_alignment.json'
        text = '\n\n'.join(l['text'] for l in lines)
        if force or not os.path.exists(raw):
            d = s.request(text); open(raw, 'wb').write(base64.b64decode(d['audio_base64'])); json.dump(dict(text=text, model=s.model, voice=s.voice, alignment=d['alignment']), open(al, 'w'), ensure_ascii=False)
        A = json.load(open(al)); a = A['alignment']; ch = ''.join(a['characters']); st, en = a['character_start_times_seconds'], a['character_end_times_seconds']; x = decode(raw); res = {}; pos = 0
        for l in lines:
            i = ch.find(l['text'], pos); assert i >= 0, f"таймкоды не содержат строку {l['id']}: текст изменился — нужен force"
            k = i+len(l['text'])-1; pos = k+1; j = k
            while ch[j] in '.… !?—,': j -= 1
            nxt = st[k+1] if k+1 < len(st) else en[-1]+.6
            t0, t1 = max(0, st[i]-.10), min(max(en[j]+.30, en[k]+.05), nxt+.35, len(x)/44100); y = trim(x[int(t0*44100):int(t1*44100)]); f = f"{out}/{l['id']}.wav"; sf.write(f, y, 44100); res[l['id']] = dict(file=os.path.basename(f), dur=round(len(y)/44100, 3), text=l['text'])
        json.dump(res, open(f'{out}/lines.json', 'w'), ensure_ascii=False, indent=1); return res

class SileroVoice:
    """Локальный бесплатный запасной вариант (pip install torch; модель models.silero.ai, лицензия CC BY-NC). Качество ниже ElevenLabs."""
    name = 'silero'
    def __init__(s, speaker='eugene', url='https://models.silero.ai/models/tts/ru/v4_ru.pt'): s.speaker, s.url = speaker, url
    def synth(s, lines, out, force=False):
        import torch
        os.makedirs(out, exist_ok=True); p = f'{out}/silero_ru.pt'
        if not os.path.exists(p): torch.hub.download_url_to_file(s.url, p)
        m = torch.package.PackageImporter(p).load_pickle('tts_models', 'model'); res = {}
        for l in lines: y = trim(m.apply_tts(text=l['text'], speaker=s.speaker, sample_rate=48000).numpy()); sf.write(f"{out}/{l['id']}.wav", y, 48000); res[l['id']] = dict(file=f"{l['id']}.wav", dur=round(len(y)/48000, 3), text=l['text'])
        json.dump(res, open(f'{out}/lines.json', 'w'), ensure_ascii=False, indent=1); return res

def decode(p, sr=44100): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, 'f4').copy()
def trim(x, sr=44100, thr=.006):
    w = int(.02*sr); e = np.sqrt(np.convolve(x*x, np.ones(w)/w, 'same')); k = np.where(e > thr)[0]
    if len(k) == 0: return x
    y = x[max(0, k[0]-int(.03*sr)):min(len(x), k[-1]+int(.12*sr))].copy(); f = int(.012*sr); y[:f] *= np.linspace(0, 1, f); f = int(.08*sr); y[-f:] *= np.linspace(1, 0, f); return y
PROVIDERS = {c.name: c for c in (ElevenLabsVoice, SileroVoice)}
