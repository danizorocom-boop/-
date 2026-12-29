"""Сборка промптов: bible.yaml + shots.yaml + хронометраж → отдельный самодостаточный файл на каждый кадр.
python -m pipeline.prompts [--version v1]  →  versions/<v>/prompts/shots/<id>.md и prompts.json"""
import argparse, json, os, yaml
from .render import ROOT
from .timeline import Timeline
FIELDS = [('Subject', 'subject'), ('Character appearance', None), ('Environment', 'env'), ('Lighting', 'light'), ('Camera angle', 'angle'), ('Camera movement', 'move'), ('Character movement', 'action'), ('Animation direction', 'anim'), ('Cinematic composition', 'comp'), ('Visual style', None), ('Atmosphere', 'mood')]
def build(version='v1'):
    P = f'{ROOT}/versions/{version}/prompts'; B = yaml.safe_load(open(f'{P}/bible.yaml')); S = yaml.safe_load(open(f'{P}/shots.yaml')); T = Timeline(version); out = {}
    for s in T.shots:
        d = S[s['id']]; who = ' '.join(B['characters'][w].strip()+'.' for w in d['who'])+(' '+d['extra']+'.' if d.get('extra') else ''); val = {n: (d[k] if k else None) for n, k in FIELDS}
        val['Character appearance'] = who.strip() or 'No characters in this shot.'; val['Visual style'] = B['style'].strip(); val['Duration'] = f"{s['n']/T.fps:g} seconds ({s['n']} frames at {T.fps} fps)"; val['Negative prompt'] = B['negative'].strip()+(', '+d['neg'] if d.get('neg') else '')
        text = ' '.join(f"{n}: {v.rstrip('.')}." for n, v in val.items() if n not in ('Negative prompt', 'Duration')); out[s['id']] = dict(scene=s['scene'], fields=val, prompt=text, negative=val['Negative prompt'], seconds=s['n']/T.fps, continuity=d['link'], characters=d['who'])
    return out
def main():
    a = argparse.ArgumentParser(); a.add_argument('--version', default='v1'); A = a.parse_args(); O = build(A.version); D = f'{ROOT}/versions/{A.version}/prompts'; os.makedirs(f'{D}/shots', exist_ok=True)
    for i, o in O.items():
        L = [f'# Shot {i} — scene {o["scene"]}', '']+[f'**{n}:** {v}\n' for n, v in o['fields'].items()]+['---', f'**Continuity:** {o["continuity"]}', '', '**Single-string version (paste into a generator):**', '', '```text', o['prompt'], '```', '']; open(f'{D}/shots/{i}.md', 'w').write('\n'.join(L))
    json.dump(O, open(f'{D}/prompts.json', 'w'), ensure_ascii=False, indent=1); u = {o['fields'][n] for o in O.values() for n in ('Subject',)}; print(len(O), 'промптов; уникальных Subject:', len(u), '; длина строки', min(len(o['prompt']) for o in O.values()), '–', max(len(o['prompt']) for o in O.values()))
if __name__ == '__main__': main()
