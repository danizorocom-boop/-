"""Набор «Легенда о волчице» для веб-страниц и игр: сжатые картины, дорожка с голосом и музыкой, расписание фраз.
python -m pipeline.web_legend  → web/legend/{p1…p9.jpg, p8d.jpg, legend.mp3, legend.data.js}; показывает их web/legend/legend.js"""
import json, os, re, subprocess, numpy as np
from PIL import Image
from .timeline import Timeline
from .prologue import V, picture
from .render import ROOT
OUT = f'{ROOT}/web/legend'; W, H = 1600, 900
FOCUS = dict(P1=36, P2=50, P3=78, P4=56, P5=62, P6=70, P7=52, P8=27, P9=50)  # что держать в кадре на вертикальном экране, % ширины
def jpg(a, name): Image.fromarray((np.clip(a, 0, 1)*255+.5).astype('u1')).resize((W, H), Image.LANCZOS).save(f'{OUT}/{name}.jpg', quality=82, optimize=True, progressive=True)
def main():
    os.makedirs(OUT, exist_ok=True); T = Timeline(V); w, h = T.d['size']; veil = np.asarray(Image.open(f'{ROOT}/versions/{V}/images/P8_veil.png').convert('L').resize((w, h), Image.BICUBIC), 'f4')[..., None]/255
    L = json.load(open(f'{ROOT}/assets/voice/{T.voice}/lines.json')); at = {c['line']: c['t'] for c in T.narration()}; D = []
    for x in T.shots:
        i = x['id']; d = x['x']; a = picture(i, w, h); jpg(a, i.lower()); s = dict(img=i.lower(), t=round(x['f0']/T.fps, 2), fade=round(x['dissolve']/T.fps, 2) if x['dissolve'] else d.get('open', 0), x=FOCUS[i], alt=d['title'], say=[])
        l = i.lower()
        if l in at:
            q = re.split(r'(?<=[.!?…])\s+(?=[А-ЯЁ])', L[l]['text']); e = [0.]+split(T, L[l]['text'], q)
            s['say'] = [[round(at[l]+t*T.slow, 2), x.replace('...', '…')] for t, x in zip(e, q)]
        if 'veil' in d: jpg(a*(1-veil), l+'d'); s['veil'] = [round(x['f0']/T.fps+v, 2) for v in d['veil']]
        D.append(s)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{ROOT}/renders/audio/{V}/mix.wav', '-t', f'{T.dur:.3f}', '-af', f'afade=t=out:st={T.dur-1.6:.3f}:d=1.6', '-c:a', 'libmp3lame', '-b:a', '112k', '-map_metadata', '-1', f'{OUT}/legend.mp3'], check=True)
    open(f'{OUT}/legend.data.js', 'w').write('// Собрано командой python -m pipeline.web_legend, руками не править.\n// t — начало картины, fade — наплыв, x — центр кадра на вертикальном экране (%), say — [секунда, фраза], veil — когда с волчицы сходит тень.\nconst LEGEND = '+json.dumps(dict(dur=round(T.dur, 2), shots=D), ensure_ascii=False, indent=1)+';\n')
    print({f: round(os.path.getsize(f'{OUT}/{f}')/1e3) for f in sorted(os.listdir(OUT))}, 'КБ')
def split(T, text, q):
    """Где внутри реплики начинаются следующие предложения, с — по таймкодам записи."""
    a = json.load(open(f'{ROOT}/assets/voice/{T.voice}/narration_alignment.json'))['alignment']; c = ''.join(a['characters']); i = c.index(text); b, e = a['character_start_times_seconds'], a['character_end_times_seconds']; o, j = [], i
    for x in q[:-1]: j = c.index(x, j)+len(x); o.append((e[j-2]+b[j+1])/2-b[i]+.03)
    return o
if __name__ == '__main__': main()
