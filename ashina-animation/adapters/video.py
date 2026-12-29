"""Адаптеры видеогенераторов. Общий интерфейс: submit(prompt, negative, seconds, start_frame) → id; wait(id) → mp4.

ЧЕСТНЫЙ СТАТУС (проверено 29.12.2026):
  flows-veo, flows-seedance — реальные конечные точки ElevenLabs Flows (POST /v1/flows/video, GET /v1/flows/video/{id}); схема запросов взята из
  официального openapi.json. На бесплатном тарифе сервер отвечает paid_plan_required («requires a Pro plan or above»), поэтому НИ ОДИН кадр V1 ими не сделан
  и до конца (скачивание готового ролика) путь на живом ответе не проверен.
  Другие сервисы (Kling, Runway, Luma и т. п.) намеренно не описаны кодом: ключей нет, проверить нельзя. Для них — ручной путь: возьмите промпт из
  versions/v1/prompts/shots/<id>.md, скачайте клип, положите в assets/clips/v1/<id>.mp4 — монтаж подхватит его сам.

python -m adapters.video --shot 203                       # показать запрос, ничего не отправляя
python -m adapters.video --shot 203 --send [--provider flows-seedance] [--from-engine]   # отправить (платно)
--from-engine: первый кадр берётся из рендера движка — так генератор сохраняет дизайн персонажей."""
import argparse, base64, json, os, subprocess, sys, time, urllib.error, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); API = 'https://api.elevenlabs.io'
class PlanRequired(RuntimeError): pass
class Flows:
    def __init__(s): s.h = {'xi-api-key': os.environ.get('ELEVENLABS_API_KEY', 'proxy-injected'), 'Content-Type': 'application/json', 'User-Agent': 'AshinaFilmPipeline/1.0 (automated client)'}
    def _call(s, path, body=None):
        r = urllib.request.Request(API+path, data=json.dumps(body).encode() if body else None, headers=s.h)
        try:
            with urllib.request.urlopen(r, timeout=120) as f: return json.load(f)
        except urllib.error.HTTPError as e:
            t = e.read().decode(errors='replace')[:600]
            if 'paid_plan_required' in t or 'plan' in t.lower() and e.code in (401, 402, 403): raise PlanRequired(t)
            raise RuntimeError(f'HTTP {e.code}: {t}')
    def submit(s, **k): return s._call('/v1/flows/video', s.payload(**k))['id']
    def wait(s, gid, out, limit=1800):
        t0 = time.time()
        while time.time()-t0 < limit:
            r = s._call(f'/v1/flows/video/{gid}')
            if r['status'] == 'completed':
                with urllib.request.urlopen(r['content_url'], timeout=300) as f, open(out, 'wb') as g: g.write(f.read())
                return out
            if r['status'] == 'failed': raise RuntimeError(f"{r['failure_reason']}: {r['error_message']}")
            time.sleep(10)
        raise TimeoutError(gid)
class Veo(Flows):
    name = 'flows-veo'
    def payload(s, prompt, negative, seconds, seed, frame=None):
        d = dict(model_id='veo-3.1-generate-001', prompt=prompt, negative_prompt=negative, seed=seed, duration_secs=next((x for x in (4, 6, 8) if x >= seconds), 8), aspect_ratio='16:9', resolution='1080p', generate_audio=False, enhance_prompt=False)
        if frame: d['start_frame'] = frame
        return d
class Seedance(Flows):
    name = 'flows-seedance'
    def payload(s, prompt, negative, seconds, seed, frame=None):   # отдельного поля negative_prompt у модели нет — добавляем словами
        d = dict(model_id='bytedance-seedance-v2', prompt=f'{prompt} Avoid: {negative}.', seed=seed, duration_secs=int(min(15, max(4, -(-seconds//1)))), aspect_ratio='16:9', resolution='1080p', generate_audio=False)
        if frame: d['start_frame'] = frame
        return d
PROVIDERS = {c.name: c for c in (Veo, Seedance)}
def engine_frame(i):
    p = f'{ROOT}/renders/shots/{i}.mp4'; assert os.path.exists(p), f'нет рендера {p}: сначала python -m pipeline.farm --shots {i}'
    j = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-frames:v', '1', '-q:v', '2', '-f', 'image2pipe', '-c:v', 'mjpeg', '-'], capture_output=True, check=True).stdout; return dict(type='inline_base64', content_base64=base64.b64encode(j).decode(), mime_type='image/jpeg')
def main():
    a = argparse.ArgumentParser(); a.add_argument('--shot', required=True); a.add_argument('--version', default='v1'); a.add_argument('--provider', default='flows-veo', choices=PROVIDERS); a.add_argument('--send', action='store_true'); a.add_argument('--from-engine', action='store_true'); a.add_argument('--seed', type=int, default=552); A = a.parse_args(); O = json.load(open(f'{ROOT}/versions/{A.version}/prompts/prompts.json')); p = PROVIDERS[A.provider](); rc = 0
    for i in A.shot.split(','):
        o = O[i]; k = dict(prompt=o['prompt'], negative=o['negative'], seconds=o['seconds'], seed=A.seed, frame=engine_frame(i) if A.from_engine else None); d = p.payload(**k)
        if d['duration_secs'] < o['seconds']: print(f"{i}: кадр {o['seconds']} с длиннее предела модели ({d['duration_secs']} с) — генерируйте частями и склейте", file=sys.stderr)
        if not A.send: print(json.dumps({**d, **({'start_frame': '<jpeg>'} if 'start_frame' in d else {})}, ensure_ascii=False, indent=1)); continue
        try: out = f'{ROOT}/assets/clips/{A.version}'; os.makedirs(out, exist_ok=True); print(i, '→', p.wait(p.submit(**k), f'{out}/{i}.mp4'))
        except PlanRequired as e: print(f'{i}: генерация НЕ выполнена — тариф не позволяет. Ответ сервера: {e}', file=sys.stderr); rc = 3; break
    sys.exit(rc)
if __name__ == '__main__': main()
