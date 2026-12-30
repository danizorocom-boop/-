"""Контроль качества пролога в ГОТОВОМ файле. python -m pipeline.qc_prologue [--file x.mp4] → renders/qc/prologue.md, код 1 при провале.
Главные вопросы: картины правда неподвижны? сменяются по словам рассказчика? фильм после пролога не изменился?"""
import argparse, json, os, re, subprocess, sys, numpy as np
from .render import ROOT
from .timeline import Timeline
from .prologue import V, Player
w, h = 480, 270
def frames(p, a, n): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{a:.4f}', '-i', p, '-frames:v', str(n), '-vf', f'scale={w}:{h}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout, 'u1').reshape(-1, h, w, 3).astype('f4')
def pcm(p, a=0., d=None, sr=48000): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{a}', *(['-t', f'{d}'] if d else []), '-i', p, '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, 'f4')
def loud(p, a, d): e = subprocess.run(['ffmpeg', '-nostats', '-ss', f'{a}', '-t', f'{d}', '-i', p, '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr; return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', e)[-1]), float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', e)[-1])
def main():
    a = argparse.ArgumentParser(); a.add_argument('--file'); A = a.parse_args(); T = Timeline(V); F = Timeline(T.d['film']); f = A.file or f'{ROOT}/renders/ASHINA_{F.version}_prologue_1080p.mp4'; ref = f'{ROOT}/renders/ASHINA_{F.version}_1080p.mp4'; R = []; fps = T.fps
    def ck(name, ok, val): R.append((name, bool(ok), str(val))); print('OK  ' if ok else 'FAIL', name, '—', val, flush=True)
    P = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', f], capture_output=True, check=True).stdout); v = next(s for s in P['streams'] if s['codec_type'] == 'video'); D = float(P['format']['duration']); lo, hi = T.d['target']
    ck('Длительность пролога', lo <= T.dur <= hi, f'{T.dur:.1f} с'); ck('Длительность целого', abs(D-T.dur-F.dur) < .1, f'{int(D//60)}:{D%60:05.2f} = пролог {T.dur:.2f} + фильм {F.dur:.2f}'); ck('Формат и размер', (v['width'], v['height'], v['r_frame_rate'], v['pix_fmt']) == (*T.d['size'], f'{fps}/1', 'yuv420p') and os.path.getsize(f) < 100e6, f"{v['width']}×{v['height']}, {v['r_frame_rate']} к/с, {os.path.getsize(f)/1e6:.1f} МБ"); ck('Разных иллюстраций', 7 <= len(T.shots) <= 9, len(T.shots))
    Pl = Player(T); X = frames(f, 0, T.frames); small = lambda q: q.reshape(h, 1080//h, w, 1920//w, 3).mean((1, 3)); S = {s['id']: small(Pl.im[s['id']])*255 for s in T.shots}; ck('Кадров в прологе', len(X) == T.frames, len(X)); still = {}; wrong = []; late = []; sync = []
    N = {c['shot']: c for c in T.narration()}; W = json.load(open(f'{ROOT}/assets/voice/{T.voice}/lines.json'))
    for k, s in enumerate(T.shots):
        d = s['x']; i0 = s['f0']+(s['dissolve'] or round(d.get('open', 0)*fps))+2; i1 = (T.shots[k+1]['f0'] if k+1 < len(T.shots) else s['f0']+s['n'])-2
        if 'veil' in d: i1 = s['f0']+round(d['veil'][0]*fps)-1                                     # дальше с волчицы сходит тень — это проверяется отдельно
        if s['id'] == 'P9': i0, i1 = s['f0']+round(2.8*fps), s['f0']+s['n']-round(2.6*fps)
        H = X[i0:i1]; m = H.mean(0); still[s['id']] = round(float(np.abs(H-m).mean((1, 2, 3)).max()), 2)
        src = small(Pl.frame((i0+i1)//2)[0])*255; e = float(np.abs(m-src).mean()); (wrong.append((s['id'], round(e, 1))) if e > 3 else None)
        if k:                                                                                       # на сколько процентов новая картина видна, когда начинается её текст
            A_, B_ = X[s['f0']-2], X[i0+2]; q = lambda n: float(((X[n]-A_)*(B_-A_)).sum()/((B_-A_)**2).sum()); c = N.get(s['id']); mid = next((n for n in range(s['f0'], i0+3) if q(n) > .5), i0); late.append(round((mid-(s['f0']+s['dissolve']/2))/fps, 2))
            if c: sync.append((s['id'], round(100*q(round(c['t']*fps))), round((T.shots[k+1]['t0']-(c['t']+W[c['line']]['dur']*T.slow)), 2)))
    ck('Картины неподвижны', max(still.values()) < 1.2, f'наибольшее отличие любого кадра удержания от среднего, из 255: {still}'); ck('В файле те самые иллюстрации', not wrong, wrong or 'все сверены с исходниками'); ck('Смены стоят по плану', max(map(abs, late)) < .8, f'середина перехода против плана, с: {late}'); ck('Смена картины и речь', all(p > 75 and g > 0 for _, p, g in sync), 'видна к первому слову, % / пауза после последнего слова до следующей смены, с: '+', '.join(f'{i} {p}%/{g}' for i, p, g in sync))
    s = T.by['P8']; ve = s['x']['veil']; m = Pl.veil
    if m is not None: M = small(np.repeat(m, 3, 2)); M = M*(M > .5); wv = [float((X[s['f0']+round(t*fps)]*M).sum()/M.sum()) for t in (ve[0]-.2, ve[1]+.2)]; w8 = T.word('p8', 'волчица'); ck('Волчица открывается к слову «волчица»', wv[1] > 1.8*wv[0] and abs(s['t0']+ve[1]-w8) < .5, f"яркость её области {wv[0]:.0f} → {wv[1]:.0f} из 255; тень снята в {s['t0']+ve[1]:.2f} с, слово в {w8:.2f} с")
    d = np.abs(np.diff(X.mean(-1), axis=0)).mean((1, 2)); ck('Нет рывков и вспышек', d.max() < 6, f'наибольшая разница соседних кадров {d.max():.1f} из 255')
    I, tp = loud(f, 0, T.dur); I2, _ = loud(f, T.dur+5, F.dur-5); ck('Громкость', -18.5 <= I <= -15 and tp <= -.8 and abs(I-I2) < 2, f'пролог {I} LUFS, фильм {I2} LUFS, пик пролога {tp} dBTP')
    r = json.load(open(f'{ROOT}/renders/audio/{V}/report.json')); sn = [c['snr_db'] for c in r['cues']]; ck('Рассказчик над музыкой', min(sn) >= 9, f'{min(sn)}…{max(sn)} дБ в полосе речи')
    q = f'{ROOT}/renders/qc/asr_prologue.json'
    if os.path.exists(q): j = json.load(open(q)); ck('Независимое распознавание речи из готового файла', j['ratio'] >= .97, f"{j['recognised']} из {j['words']} слов")
    z = pcm(f, T.dur-2, 6); L = [20*np.log10(np.sqrt((z[i:i+12000]**2).mean())+1e-9) for i in range(0, len(z)-12000, 12000)]; ck('Стык: звук не обрывается', min(L) > -50 and max(np.abs(np.diff(L))) < 14, f'уровень по 0,25 с вокруг стыка: от {min(L):.0f} до {max(L):.0f} дБ')
    mas = f'{ROOT}/renders/tmp/ASHINA_{F.version}_master.mkv'; mas = mas if os.path.exists(mas) else ref; o = []; al = []; sh = []; gap = lambda x, y: float(np.abs(x-y).mean())
    for t in (3, 40, 90, 150, 210, 262):        # эталон — мастер фильма до сжатия: иначе сравнивались бы ошибки двух разных сжатий
        k = t*fps; m = frames(mas, (k-1.5)/fps, 3); u = frames(f, T.dur+t, 1)[0]; y = frames(ref, t, 1)[0]; e = [gap(u, q) for q in m]; o.append((round(e[1], 2), round(gap(y, m[1]), 2))); (sh.append(int(np.argmin(e))-1) if gap(m[0], m[1]) > 1 and gap(m[1], m[2]) > 1 else None)
        x1, x2 = pcm(f, T.dur+t, 1), pcm(ref, t, 1); n = min(len(x1), len(x2)); al.append(round(float(np.corrcoef(x1[:n], x2[:n])[0, 1]), 3))
    ck('Фильм после пролога: ни один кадр не сдвинут', len(sh) >= 2 and not any(sh), f'сдвиг в кадрах на движущихся местах: {sh}'); ck('Фильм после пролога: картинка и звук те же', max(a_-b for a_, b in o) < .6 and max(a_ for a_, _ in o) < 4 and min(al[1:]) > .98, f'отличие от мастера из 255 (этот файл, отдельный фильм): {o}; совпадение звука: {al} (первая проба — под хвостом ветра пролога)')
    n = sum(not r_[1] for r_ in R); os.makedirs(f'{ROOT}/renders/qc', exist_ok=True); open(f'{ROOT}/renders/qc/prologue.md', 'w').write(f'# QC пролога: {os.path.basename(f)}\n\n| Проверка | Итог | Значение |\n|---|---|---|\n'+''.join(f"| {a_} | {'пройдено' if b else '**НЕ ПРОЙДЕНО**'} | {c} |\n" for a_, b, c in R)); print('ИТОГ:', 'всё пройдено' if not n else f'не пройдено: {n}'); sys.exit(bool(n))
if __name__ == '__main__': main()
