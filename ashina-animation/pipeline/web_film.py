"""Набор «Ашина» для веб-страниц и игр: семь глав фильма со звуком и субтитрами и короткие немые петли для картин.
python -m pipeline.web_film [--only ch|loop]  → web/film/{1…7.mp4, 1…7.jpg, <петля>.mp4, <петля>.jpg, film.data.js}; показывает их web/film/film.js"""
import argparse, json, os, re, subprocess
from concurrent.futures import ThreadPoolExecutor
from .timeline import Timeline
from .render import ROOT
OUT = f'{ROOT}/web/film'; V = 'v1'; SRC = f'{ROOT}/renders/ASHINA_v1_1080p.mp4'; MIX = f'{ROOT}/renders/audio/{V}/mix.wav'
# глава: название, первый и последний кадр, кадр и секунда для обложки
CH = [('Имя народа', '101', '108', ('103', 3.4)), ('Волчица', '201', '207', ('206', 6.5)), ('Зимы и вёсны', '301', '305', ('301', 4.2)), ('Пещера', '401', '403', ('401', 4.5)),
      ('Десять братьев', '404', '501', ('404', 3.6)), ('Сотни костров', '502', '504', ('504', 3.0)), ('Знамя', '505', '601', ('505', 7.6))]
# петля: кадр, начало, длина, наплыв конца на начало; всё в секундах
LOOP = dict(dawn=('101', 5.2, 5.6, 1), camp=('103', .4, 5.4, .9), boy=('104', .3, 4.6, .8), ridge=('105', 1.6, 3.6, .6), charge=('106', .3, 4, .5), burn=('107', .4, 5.4, .9), toy=('108', .6, 5.2, .9), ash=('201', 1.9, 5.8, 1), eye=('205', .2, 3.4, .6),
            forest=('302', .4, 4.6, .8), autumn=('301', .4, 5, .9), snow=('303', .6, 5.6, .9), cave=('401', 1.4, 5.4, .9), brothers=('404', 1, 5, .9), fires=('502', 2.2, 3, .8), smith=('503', .3, 4.8, .5), ride=('504', .6, 4.4, .6), banner=('505', 5.4, 2.8, .6), guard=('506', .3, 4.4, .8), howl=('507', 5.4, 4.6, .8))
X = ['-c:v', 'libx264', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-map_metadata', '-1']
def ff(*a): subprocess.run(['ffmpeg', '-v', 'error', '-y', *map(str, a)], check=True)
def jpg(t, name, w, q=5): ff('-ss', f'{t:.3f}', '-i', SRC, '-frames:v', 1, '-vf', f'scale={w}:-2:flags=lanczos', '-q:v', q, f'{OUT}/{name}.jpg')
def say(T):
    """Фразы фильма: [начало, конец, текст, кадр] по таймкодам записи."""
    L = json.load(open(f'{ROOT}/assets/voice/{T.voice}/lines.json')); a = json.load(open(f'{ROOT}/assets/voice/{T.voice}/narration_alignment.json'))['alignment']; c = ''.join(a['characters']); b, e = a['character_start_times_seconds'], a['character_end_times_seconds']; o = []
    for n in T.narration():
        text = L[n['line']]['text']; j = i = c.index(text); q = re.split(r'(?<=[.!?…])\s+(?=[А-ЯЁ])', text); p = []
        for x in q: j = c.index(x, j); p.append((b[j], e[j+len(x)-2], x)); j += len(x)
        if n['part'] is not None: p = [p[n['part']]]
        o += [[n['t']+(s-p[0][0]+.05)*T.slow, n['t']+(z-p[0][0]+.05)*T.slow, x.replace('...', '…'), n['shot']] for s, z, x in p]
    return o
def main():
    P = argparse.ArgumentParser(); P.add_argument('--only', choices=['ch', 'loop']); A = P.parse_args(); os.makedirs(OUT, exist_ok=True); T = Timeline(V); S = say(T); jobs, D = [], []
    for k, (title, a, z, (ps, po)) in enumerate(CH, 1):
        # режем там, где кончается наплыв; если на нём уже звучит голос, захватываем и его, а чужой кадр прячем в затемнение
        i, j = T.shots.index(T.by[a]), T.shots.index(T.by[z]); w = [x for x in S if x[3] in [y['id'] for y in T.shots[i:j+1]]]; m0 = T.by[a]['t0']+T.by[a]['dissolve']/T.fps; m1 = T.shots[j+1]['t0']
        t0 = min(m0, w[0][0]-.5); t1 = max(m1, w[-1][1]+.7); d = t1-t0; fi = max(.5, m0-t0); fo = max(.7, t1-m1+.4)
        D.append(dict(title=title, dur=round(d, 2), say=[[round(s-t0, 2), round(min(d, max(e-t0+.9, s-t0+1.6)), 2), x] for s, e, x, _ in w]))
        jobs.append(('ch', lambda k=k, t0=t0, d=d, fi=fi, fo=fo, p=T.t(ps, po): (ff('-ss', f'{t0:.3f}', '-i', SRC, '-ss', f'{t0:.3f}', '-i', MIX, '-t', f'{d:.3f}', '-map', '0:v', '-map', '1:a', '-vf', f'scale=1280:-2:flags=lanczos,fade=t=in:d={fi:.3f},fade=t=out:st={d-fo:.3f}:d={fo:.3f}',
            '-af', f'afade=t=in:d=0.4,afade=t=out:st={d-1.1:.3f}:d=1.1', *X, '-crf', 28, '-maxrate', '1050k', '-bufsize', '2600k', '-c:a', 'aac', '-b:a', '112k', '-ac', 2, f'{OUT}/{k}.mp4'), jpg(p, k, 640))))
    for n, (sh, a, d, f) in LOOP.items():
        assert a >= 0 and a+d+f <= T.by[sh]['n']/T.fps+.01, n; t = T.t(sh, a)
        g = f"[0:v]scale=768:-2:flags=lanczos,split[p][q];[p]trim={f}:{d+f},setpts=PTS-STARTPTS[a];[q]trim=0:{f},setpts=PTS-STARTPTS[b];[a][b]xfade=transition=fade:duration={f}:offset={d-f:.3f}"
        jobs.append(('loop', lambda n=n, t=t, d=d, f=f, g=g: (ff('-ss', f'{t:.3f}', '-t', d+f+.1, '-i', SRC, '-filter_complex', g, '-an', *X, '-crf', 28, '-t', d, f'{OUT}/{n}.mp4'), ff('-i', f'{OUT}/{n}.mp4', '-frames:v', 1, '-q:v', 5, f'{OUT}/{n}.jpg'))))
    with ThreadPoolExecutor(2) as E: list(E.map(lambda j: j[1](), [j for j in jobs if A.only in (None, j[0])]))
    open(f'{OUT}/film.data.js', 'w').write('// Собрано командой python -m pipeline.web_film, руками не править.\n// chapters: главы 1.mp4…7.mp4, say — [появление, исчезновение, фраза] в секундах; loops — немые петли для картин.\nconst FILM = '+json.dumps(dict(chapters=D, loops=list(LOOP)), ensure_ascii=False, indent=1)+';\n')
    print({f: round(os.path.getsize(f'{OUT}/{f}')/1e3) for f in sorted(os.listdir(OUT))}, 'КБ')
if __name__ == '__main__': main()
