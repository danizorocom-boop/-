"""Сверка: слышны ли в ГОТОВОМ миксе все слова сценария и там ли они, где стоят в монтажном листе.
python -m pipeline.asr_check <asr.json> [версия] — ответ ElevenLabs Speech-to-Text (model_id=scribe_v1, timestamps_granularity=word) по renders/audio/<v>/mix.wav."""
import json, re, sys, difflib, yaml
from .render import ROOT
from .timeline import Timeline
norm = lambda w: re.sub(r'[^а-яa-z0-9]', '', w.lower().replace('ё', 'е')); num = {'1': 'один', '10': 'десять'}
def main(p, version='v1'):
    T = Timeline(version); A = json.load(open(p)); W = [(num.get(norm(w['text']), norm(w['text'])), w['start'], w['end']) for w in A['words'] if w['type'] == 'word' and norm(w['text'])]
    ref = []
    for l in yaml.safe_load(open(f'{ROOT}/story/{T.d.get("story", "narration")}.yaml'))['lines']: ref += [(norm(w), l['id']) for w in l['text'].split() if norm(w)]
    m = difflib.SequenceMatcher(None, [r[0] for r in ref], [w[0] for w in W], autojunk=False); hit = {}
    for a, b, n in m.get_matching_blocks():
        for k in range(n): hit[a+k] = b+k
    miss = [ref[i] for i in range(len(ref)) if i not in hit]; extra = [w for i, w in enumerate(W) if i not in hit.values()]
    cues = json.load(open(f'{ROOT}/renders/audio/{version}/report.json'))['cues']; rows = []; pos = {}
    for c in cues:
        lid = c['id'][:3]; k = [i for i in hit if ref[i][1] == lid and c['t0']-.6 <= W[hit[i]][1] <= c['t1']+.6]; rows.append(dict(id=c['id'], cue=[c['t0'], c['t1']], heard=[round(W[hit[k[0]]][1], 2), round(W[hit[k[-1]]][2], 2)] if k else None, words=' '.join(W[hit[i]][0] for i in k)))
    r = dict(words=len(ref), recognised=len(hit), ratio=round(len(hit)/len(ref), 4), missing=miss, extra=extra, cues=rows); json.dump(r, open(f'{ROOT}/renders/qc/'+('asr.json' if version == 'v1' else 'asr_prologue.json'), 'w'), ensure_ascii=False, indent=1); return r
if __name__ == '__main__':
    r = main(*sys.argv[1:3]); print(r['recognised'], 'из', r['words'], 'слов; не распознано', r['missing'], 'лишнее', r['extra']); [print(c['id'], c['cue'], c['heard'], c['words']) for c in r['cues']]
