"""Документы пролога из тех же файлов, что и сборка: промпт на каждую картину и полный режиссёрский сценарий с таймкодами.
python -m pipeline.prologue_prompts  →  versions/v1_prologue/prompts/<id>.md, prompts.json и versions/v1_prologue/PROLOGUE.md"""
import json, yaml
from .render import ROOT
from .timeline import Timeline
V = 'v1_prologue'
def build():
    P = f'{ROOT}/versions/{V}/prompts'; B = yaml.safe_load(open(f'{P}/bible.yaml')); I = yaml.safe_load(open(f'{P}/illustrations.yaml')); T = Timeline(V); N = {l['image']: l['text'] for l in yaml.safe_load(open(f'{ROOT}/story/prologue.yaml'))['lines']}; O = {}; f = lambda s: ' '.join(s.split()).rstrip('.')+'.'
    for s in T.shots:
        d = I[s['id']]; who = f(B['people']) if d.get('who') == 'people' else ''; subj = d['subject'].replace('{wolf}', ' '.join(B['wolf'].split()).removeprefix('a '))
        O[s['id']] = dict(scene=s['scene'], title=s['doc'], t=[round(s['t0'], 2), round(s['t1'], 2)], ru=d['ru'], narration=N.get(s['id'], '— (титр)'), prompt=' '.join(x for x in (f(d['shot']), f(subj), who, 'Composition: '+f(d['comp']), 'Light: '+f(d['light']), f(B['style'])) if x), negative=' '.join(B['negative'].split()), output=B['output'])
    return O
def script(O):
    T = Timeline(V); D = f'{ROOT}/versions/{V}'; M = yaml.safe_load(open(f'{D}/sound.yaml')); L = {l['id']: l for l in yaml.safe_load(open(f'{ROOT}/story/prologue.yaml'))['lines']}; W = json.load(open(f'{ROOT}/assets/voice/{T.voice}/lines.json')); tc = lambda t: f'{int(t//60)}:{t%60:04.1f}'; one = lambda s: ' '.join(s.split())
    R = ['# «Легенда о волчице»: пролог', '', f'Девять неподвижных иллюстраций, рассказчик, оригинальная музыка. Длительность {tc(T.dur)}. Сразу после пролога без паузы идёт фильм с кадра 001; сам фильм не изменён.', '', '_Файл собирается командой `python -m pipeline.prologue_prompts` из timeline.yaml, story/prologue.yaml, sound.yaml и prompts/; правьте их, а не его._', '', '## Монтажный лист', '', '| Картина | Смена | Полностью видна | До | Текст звучит | Переход |', '|---|---|---|---|---|---|']
    N = {c['shot']: c for c in T.narration()}
    for k, s in enumerate(T.shots):
        d = s['x']; full = s['t0']+(s['dissolve']/T.fps if s['dissolve'] else d.get('open', 0)); end = T.shots[k+1]['t0'] if k+1 < len(T.shots) else s['t1']; c = N.get(s['id']); R.append(f"| {s['id']} · {s['scene']} | {tc(s['t0'])} | {tc(full)} | {tc(end)} | "+(f"{tc(c['t'])}–{tc(c['t']+W[c['line']]['dur']*T.slow)}" if c else 'титр «ЛЕГЕНДА О ВОЛЧИЦЕ»')+f" | {M['transitions'][d['matte']]} |")
    R += ['', '## Сценарий', '']
    for s in T.shots:
        i, o, m, c = s['id'], O[s['id']], M['pictures'][s['id']], N.get(s['id']); R += [f"### {i}. {s['scene']} · {tc(s['t0'])}–{tc(s['t1'])}", '', f"**Картина.** {o['ru']}", '']+([f"**Рассказчик** ({L[c['line']]['mood']}). {L[c['line']]['text']}", ''] if c else [])+[f"**Музыка.** {m['music']}.", '', f"**Звук.** {m['sfx']}.", '', f"**Зачем.** {m['why']}.", '']
        if 'veil' in s['x']: R += [f"**Свет.** Картина целиком видна не сразу: волчица стоит в тени, и тень сходит с неё с {tc(s['t0']+s['x']['veil'][0])} по {tc(s['t0']+s['x']['veil'][1])}, к слову «волчица». Сама картина при этом неподвижна.", '']
    R += ['## Музыка и звук', '', one(M['concept']), '', one(M['voice']), '', '## Единый стиль иллюстраций', '', 'Блок `style` из prompts/bible.yaml дословно входит во все девять промптов:', '', '> '+one(yaml.safe_load(open(f'{D}/prompts/bible.yaml'))['style']), '', 'Готовые промпты: '+', '.join(f'[{i}](prompts/{i}.md)' for i in O)+'.', '']; open(f'{D}/PROLOGUE.md', 'w').write('\n'.join(R))
def main():
    O = build(); P = f'{ROOT}/versions/{V}/prompts'
    for i, o in O.items(): open(f'{P}/{i}.md', 'w').write('\n'.join([f'# {i} · {o["scene"]}', '', f'**На экране:** {o["t"][0]:.1f}–{o["t"][1]:.1f} с', '', f'**Картина:** {o["ru"]}', '', f'**Дикторский текст:** {o["narration"]}', '', '**Prompt**', '', '```text', o['prompt'], '```', '', '**Negative prompt**', '', '```text', o['negative'], '```', '', f'**Формат:** {o["output"]}', '']))
    json.dump(O, open(f'{P}/prompts.json', 'w'), ensure_ascii=False, indent=1); script(O); print(len(O), 'промптов, слов:', [len(o['prompt'].split()) for o in O.values()])
if __name__ == '__main__': main()
