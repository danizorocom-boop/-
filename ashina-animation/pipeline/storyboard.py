"""Раскадровка и shot list из монтажного листа и готовых кадров. python -m pipeline.storyboard → versions/<v>/storyboard/*.jpg, SHOTLIST.md, versions/<v>/environments/*.jpg"""
import argparse, io, os, subprocess, yaml
from PIL import Image, ImageDraw
from .render import ROOT
from .timeline import Timeline
from .sheets import font
NAMES = {0: 'Пролог', 1: 'Древний мир', 2: 'Встреча с волчицей', 3: 'Годы выживания', 4: 'Пещера и рождение рода', 5: 'Род Ашина', 6: 'Титры'}
ENV = {'101': 'steppe_settlement', '102': 'pasture', '107': 'burning_camp', '201': 'ruins', '301': 'autumn_valley', '302': 'larch_forest', '303': 'snow_pass', '304': 'night_steppe', '401': 'cave_outside', '404': 'cave_inside', '502': 'clan_valley', '503': 'forge', '508': 'summit'}
def grab(p, t, w=None): return Image.open(io.BytesIO(subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', p, '-frames:v', '1', *(['-vf', f'scale={w}:-2'] if w else []), '-f', 'image2pipe', '-c:v', 'png', '-'], capture_output=True, check=True).stdout))
def main():
    a = argparse.ArgumentParser(); a.add_argument('--version', default='v1'); A = a.parse_args(); T = Timeline(A.version); V = f'{ROOT}/versions/{A.version}'; P = yaml.safe_load(open(f'{V}/prompts/shots.yaml')); W, H = 480, 270; ft, fs = font(19), font(16); lines = {l['id']: l['text'] for l in yaml.safe_load(open(f'{ROOT}/story/narration.yaml'))['lines']}; nar = {}
    for c in T.d['narration']: nar.setdefault(c['at'][0], []).append(c['line']+(chr(97+c['part']) if 'part' in c else ''))
    for sc in sorted({s['scene'] for s in T.shots}):
        S = [s for s in T.shots if s['scene'] == sc]; im = Image.new('RGB', (W*3+48, 70+len(S)*(H+76)), (24, 23, 24)); d = ImageDraw.Draw(im); d.text((14, 16), f'Сцена {sc}. {NAMES.get(sc, "")}' if sc else 'Пролог', font=font(28), fill=(235, 220, 190))
        for r, s in enumerate(S):
            y = 66+r*(H+76); p = f"{ROOT}/renders/shots/{s['id']}.mp4"; D = s['n']/T.fps
            for k, q in enumerate((.08, .5, .92)): im.paste(grab(p, D*q, W).resize((W, H)), (12+k*(W+12), y))
            d.text((14, y+H+6), f"{s['id']} · {D:g} с · {int(s['t0']//60)}:{s['t0']%60:05.2f} · {s['doc']}", font=ft, fill=(240, 236, 228)); d.text((14, y+H+34), f"Камера: {P[s['id']]['move']}"[:165], font=fs, fill=(170, 165, 158))
        os.makedirs(f'{V}/storyboard', exist_ok=True); im.save(f'{V}/storyboard/scene_{sc}.jpg', quality=86)
    os.makedirs(f'{V}/environments', exist_ok=True)
    for i, n in ENV.items(): D = T.by[i]['n']/T.fps; grab(f'{ROOT}/renders/shots/{i}.mp4', D*(.5 if i != '508' else .55)).convert('RGB').save(f'{V}/environments/{n}.jpg', quality=88)
    o = [f'# Shot list V1 — «{T.d["title"]}»', '', f'{len(T.shots)} кадров, {T.frames} кадров при {T.fps} к/с, {int(T.dur//60)}:{T.dur%60:05.2f}. Файл собирается автоматически: `python -m pipeline.storyboard`. Источники: `timeline.yaml`, `prompts/shots.yaml`.', '']
    for sc in sorted({s['scene'] for s in T.shots}):
        o += [f'## {"Сцена "+str(sc)+". " if sc else ""}{NAMES.get(sc, "")}', '', '| Кадр | Начало | Длина | Переход | Что происходит | Ракурс | Движение камеры | Диктор |', '|---|---|---|---|---|---|---|---|']
        for s in (x for x in T.shots if x['scene'] == sc): q = P[s['id']]; o.append(f"| {s['id']} | {int(s['t0']//60)}:{s['t0']%60:05.2f} | {s['n']/T.fps:g} с | {'наплыв '+format(s['dissolve']/T.fps, 'g')+' с' if s['dissolve'] else 'склейка'} | {s['doc']} | {q['angle']} | {q['move']} | {', '.join(nar.get(s['id'], [])) or '—'} |")
        o.append('')
    o += ['## Реплики', '']+[f'- **{k}** — {v}' for k, v in lines.items()]; open(f'{V}/SHOTLIST.md', 'w').write('\n'.join(o)+'\n'); print('раскадровка готова')
if __name__ == '__main__': main()
