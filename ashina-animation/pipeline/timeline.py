"""Хронометраж: абсолютные времена кадров и реплик из versions/<v>/timeline.yaml."""
import json, os, yaml
from .render import ROOT, shots
class Timeline:
    def __init__(s, version='v1'):
        s.version = version; s.d = yaml.safe_load(open(f'{ROOT}/versions/{version}/timeline.yaml', encoding='utf8')); s.fps = s.d['fps']; C = shots(version) if os.path.isdir(f'{ROOT}/versions/{version}/shots') else {}; s.cls = C; s.shots = []; f = 0
        for x in s.d['shots']:
            n = round((x['dur'] if 'dur' in x else C[x['id']].dur)*s.fps); k, _, v = x['in'].partition(':'); dv = round(float(v)*s.fps) if k == 'dissolve' else 0; a = f-dv; s.shots.append(dict(id=x['id'], scene=x['scene'], f0=a, n=n, dissolve=dv, t0=a/s.fps, t1=(a+n)/s.fps, doc=(x.get('title') or C[x['id']].__doc__ or '').strip(), x=x)); f = a+n
        v = s.d.get('voice') or {}; s.voice = v.get('dir', version); s.slow = 2**(-v.get('semitones', -1)/12)      # папка записи и замедление голоса
        s.frames = f; s.dur = f/s.fps; s.by = {x['id']: x for x in s.shots}
        for x in s.shots:
            v = x['x'].get('veil')
            if isinstance(v, dict): x['x']['veil'] = [s.word(v['line'], v['from'])-x['t0']-.4, s.word(v['line'], v['to'])-x['t0']-.1]
    def t(s, shot, off=0.): return s.by[shot]['t0']+off
    def word(s, line, w):
        """Когда рассказчик начинает слово w реплики line (по посимвольным таймкодам записи): к словам привязаны удары музыки и свет."""
        a = json.load(open(f'{ROOT}/assets/voice/{s.voice}/narration_alignment.json'))['alignment']; c = ''.join(a['characters']); q = a['character_start_times_seconds']; i = c.index(json.load(open(f'{ROOT}/assets/voice/{s.voice}/lines.json'))[line]['text']); return next(n['t'] for n in s.narration() if n['line'] == line)+(q[c.index(w, i)]-q[i]+.03)*s.slow
    def narration(s): return [dict(line=x['line'], part=x.get('part'), t=s.t(*x['at']), shot=x['at'][0]) for x in s.d['narration']]
if __name__ == '__main__':
    import sys; T = Timeline(*sys.argv[1:2]); [print(f"{x['id']} сц.{x['scene']} {x['t0']:7.2f} – {x['t1']:7.2f}  {x['doc']}") for x in T.shots]; print(f'Итого {T.frames} кадров = {int(T.dur//60)}:{T.dur%60:05.2f}')
