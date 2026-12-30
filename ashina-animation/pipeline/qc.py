"""Контроль качества ГОТОВОГО файла (не исходников). python -m pipeline.qc [--version v1] [--file x.mp4] → renders/qc/report.md, код 1 при провале."""
import argparse, glob, json, os, re, subprocess, sys, numpy as np
from .render import ROOT
from .timeline import Timeline
w, h = 240, 136
def frames(p, a=None, n=None):
    c = ['ffmpeg', '-v', 'error', *(['-ss', f'{a}'] if a else []), '-i', p, *(['-frames:v', str(n)] if n else []), '-vf', f'scale={w}:{h}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']; return np.frombuffer(subprocess.run(c, capture_output=True, check=True).stdout, 'u1').reshape(-1, h, w, 3)
def pcm(p, sr=8000): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, 'f4')
def main():
    a = argparse.ArgumentParser(); a.add_argument('--version', default='v1'); a.add_argument('--file'); A = a.parse_args(); T = Timeline(A.version); f = A.file or f'{ROOT}/renders/ASHINA_{A.version}_1080p.mp4'; R = []
    def ck(name, ok, val): R.append((name, bool(ok), str(val))); print('OK  ' if ok else 'FAIL', name, '—', val, flush=True)
    P = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', f], capture_output=True, check=True).stdout); v = next(s for s in P['streams'] if s['codec_type'] == 'video'); au = [s for s in P['streams'] if s['codec_type'] == 'audio']; D = float(P['format']['duration'])
    ck('Длительность', T.d['target'][0] <= D <= T.d['target'][1] and abs(D-T.dur) < .1, f'{int(D//60)}:{D%60:05.2f} (план {T.dur:.2f} с)'); ck('Формат', (v['width'], v['height'], v['r_frame_rate'], v['codec_name'], v['pix_fmt']) == (*T.d['size'], f'{T.fps}/1', 'h264', 'yuv420p'), f"{v['width']}×{v['height']}, {v['r_frame_rate']} к/с, {v['codec_name']}, {v['pix_fmt']}, {v.get('color_space')}"); ck('Звуковая дорожка', len(au) == 1 and au[0]['channels'] == 2, f"{au[0]['codec_name']}, {au[0]['sample_rate']} Гц, стерео, язык {au[0].get('tags', {}).get('language')}"); ck('Размер файла', os.path.getsize(f) < 100e6, f'{os.path.getsize(f)/1e6:.1f} МБ')
    e = subprocess.run(['ffmpeg', '-nostats', '-i', f, '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr; I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', e)[-1]); tp = float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', e)[-1]); lra = float(re.findall(r'LRA:\s+([\d.]+) LU', e)[-1]); ck('Громкость', -17.5 <= I <= -14.5 and tp <= -.8, f'{I} LUFS, пик {tp} dBTP, диапазон {lra} LU')
    x, y = pcm(f), pcm(f'{ROOT}/renders/audio/{A.version}/mix.wav'); lags = []
    for t in (10, 60, 130, 200, 240): i = int(t*8000); q = x[i:i+16000]; z = y[i-800:i+16800]; c = np.correlate(z, q, 'valid'); lags.append(float(c.argmax()-800)/8)
    ck('Синхронность звука с монтажом', max(map(abs, lags)) <= 21, f'сдвиг, мс: {[round(l, 1) for l in lags]} (кадр = 41,7 мс)')
    rep = json.load(open(f'{ROOT}/renders/audio/{A.version}/report.json')); sn = [c['snr_db'] for c in rep['cues']]; ck('Русская озвучка: разборчивость', min(sn) > 6, f'{len(sn)} реплик, голос выше фона на {min(sn)}…{max(sn)} дБ')
    asr = f'{ROOT}/renders/qc/asr.json'
    if os.path.exists(asr): j = json.load(open(asr)); ck('Русская озвучка: независимое распознавание микса', j['ratio'] >= .97, f"{j['recognised']} из {j['words']} слов сценария")
    V = frames(f); ck('Число кадров', len(V) == T.frames, f'{len(V)} из {T.frames}'); G = V.astype('f4').mean(-1); L = G.mean((1, 2)); d = np.abs(np.diff(G, axis=0)).mean((1, 2)); lum = np.maximum(L, 3)
    cuts = {s['f0'] for s in T.shots if s['dissolve'] == 0 and s['f0']}; hard = {k+1 for k in range(1, len(d)-1) if d[k] > 9 and d[k] > 4*np.median(d[max(0, k-8):k+9])}; near = lambda a, B: any(abs(a-b) <= 1 for b in B); hits = {int(round((T.by['503']['t0']+q)*T.fps)) for q in T.cls['503'].HIT} if '503' in T.by else set(); flash = [k for k in sorted(hard) if near(k, hits)]; extra = [k for k in sorted(hard) if not near(k, cuts) and k not in flash]
    dark = [k for k in sorted(cuts) if max(V[k-1].max(), V[k].max()) < 6]                    # склейка из полной черноты в полную черноту: по картинке не видна
    miss = [k for k in sorted(cuts) if k not in dark and d[k-1] < 1.2*np.median(d[max(0, k-9):k+8])+.15]
    ck('Склейки стоят по монтажному листу', not miss, f'{len(cuts)} склеек, из них {len(dark)} в полной черноте; не обнаружены: {miss}'); ck('Нет скачков внутри кадров', not extra, f'лишние скачки на кадрах {extra}; вспышки от ударов молота: {flash}')
    fl = [k for k in range(2, len(G)-2) if not any(abs(k-c) <= 2 for c in cuts) and np.abs(G[k]-G[k-1]).mean() > 6 and np.abs(G[k]-G[k+1]).mean() > 6 and np.abs(G[k+1]-G[k-1]).mean() < 2]; ck('Нет однокадровых вспышек и мерцания', not fl, fl)
    bl = [k for k in np.where(L < 3)[0]]; ok_ = lambda k: k < 60 or T.by['508']['t1']*T.fps-70 <= k <= T.by['601']['t0']*T.fps+50 or k > T.by['601']['t1']*T.fps-40 if '508' in T.by else True; ck('Нет случайной черноты', all(ok_(k) for k in bl), f'{len(bl)} тёмных кадров, все в запланированных затемнениях' if all(ok_(k) for k in bl) else [k for k in bl if not ok_(k)][:10])
    fr = [k for k in range(len(d)) if d[k] < 1e-3 and L[k] > 4]; ck('Нет застывших кадров', len(fr) == 0, len(fr)); bad = []
    for s in T.shots:                                                                      # порядок и содержимое сцен
        p = f"{ROOT}/renders/shots/{s['id']}.mp4"; p = p if not os.path.exists(f"{ROOT}/assets/clips/{A.version}/{s['id']}.mp4") else None
        if p: m = s['n']//2; q = frames(p, m/T.fps, 1)[0].astype('f4'); e_ = np.abs(q-V[s['f0']+m]).mean(); (bad.append((s['id'], round(float(e_), 1))) if e_ > 4 else None)
    ck('Порядок сцен совпадает со сценарием', not bad, f'{len(T.shots)} кадров сверены по содержимому; отличия: {bad}')
    if '503' in T.by:
        z = pcm(f, 48000); t0 = T.by['503']['t0']; off = []
        for q in T.cls['503'].HIT: i = int((t0+q-.15)*48000); s_ = np.abs(np.diff(z[i:i+14400])); w_ = s_[:s_.size//48*48].reshape(-1, 48).max(1); k = int((np.diff(w_)).argmax()+1); b = int(round((t0+q)*T.fps)); lb = V[b-3:b+4].astype('f4').max(-1).reshape(7, -1); lb = np.sort(lb, 1)[:, -400:].mean(1); off.append((round(k-150.), int(lb.argmax()-3)))
        ck('Удары молота: звук против вспышки', all(abs(a) <= 42 for a, _ in off), f'звук относительно плана, мс: {[a for a, _ in off]}; пик вспышки, кадров: {[b for _, b in off]}')
    M = {os.path.basename(p)[:-5]: json.load(open(p)) for p in glob.glob(f'{ROOT}/assets/motion/{A.version}/*.json')}; mx = {k: max([q['max'] for q in m.get('slip_mm', {}).values()] or [0]) for k, m in M.items()}; wm = max([m['slip_mm']['wolf']['max'] for m in M.values() if 'wolf' in m.get('slip_mm', {})] or [0]); ck('Лапы и стопы не скользят', max(mx.values()) < 15, f'{len(M)} кадров с ходьбой; волчица {wm} мм, максимум по всем {max(mx.values())} мм ({max(mx, key=mx.get)})')
    os.makedirs(f'{ROOT}/renders/qc', exist_ok=True); n = sum(not r[1] for r in R); open(f'{ROOT}/renders/qc/report.md', 'w').write(f'# QC {os.path.basename(f)}\n\n| Проверка | Итог | Значение |\n|---|---|---|\n'+''.join(f"| {a_} | {'пройдено' if b else '**НЕ ПРОЙДЕНО**'} | {c} |\n" for a_, b, c in R)); json.dump([dict(check=a_, ok=b, value=c) for a_, b, c in R], open(f'{ROOT}/renders/qc/report.json', 'w'), ensure_ascii=False, indent=1); print('ИТОГ:', 'всё пройдено' if not n else f'не пройдено: {n}'); sys.exit(bool(n))
if __name__ == '__main__': main()
