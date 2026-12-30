"""Сведение: python -m audio.mix → renders/audio/<v>/{mix,voice,music,sfx}.wav + report.json. Стемы нужны и для V2, и для локализации."""
import argparse, importlib, json, os, pickle, sys, time, yaml, numpy as np
from concurrent.futures import ProcessPoolExecutor
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import resample_poly
from .dsp import *
from pipeline.render import ROOT
from pipeline.timeline import Timeline
db = lambda x: 20*np.log10(np.sqrt((x**2).mean())+1e-7)
def job(a):
    k, v, m = a; T = Timeline(v); f = importlib.import_module('audio.'+m.get(k, k)).render; return k, f(T, f'{ROOT}/renders/tmp/score_{v}') if k == 'score' else f(T)
def ride(x, T, target, k=1., lo=-14., hi=24.):
    """Плавная рука звукорежиссёра: приводит каждый кадр к целевому уровню, переходы 0,5 с."""
    g = np.zeros(len(x), 'f4'); G = [np.clip((target[s['id']]-db(x[N(s['t0']):N(s['t1'])]))*k, lo, hi) for s in T.shots]; tt_, vv = [0], [G[0]]
    for s, a, b in zip(T.shots[1:], G, G[1:]): c = s['t0']+s['dissolve']/T.fps/2; h = max(.18, s['dissolve']/T.fps/2); tt_ += [c-h, c+h]; vv += [a, b]
    g = np.interp(np.arange(len(x))/SR, tt_+[T.dur+9], vv+[vv[-1]]); return x*(10**(g/20))[:, None], G
def limit(x, ceil):
    """Лимитер с упреждением 4 мс и контролем межсэмпловых пиков (×4)."""
    c = 10**(ceil/20); up = np.abs(resample_poly(x, 4, 1, axis=0)).max(-1); n = len(x); pk = up[:n*4].reshape(n, 4).max(-1); w = N(.004); need = np.minimum(1, c/(pk+1e-9)); m = -maximum_filter1d(-need, 2*w+1); g = uniform_filter1d(m, w); a = np.exp(-1/(SR*.12)); o = np.empty(n//32+1); s = 1.; gg = np.minimum.reduceat(g, np.arange(0, n, 32)); al = a**32
    for i, v in enumerate(gg): s = v if v < s else al*s+(1-al)*v; o[i] = s
    e = np.interp(np.arange(n), np.arange(len(gg))*32, o[:len(gg)]); return x*np.minimum(e, g)[:, None]
def main():
    a = argparse.ArgumentParser(); a.add_argument('--version', default='v1'); a.add_argument('--jobs', type=int, default=2); a.add_argument('--reuse', default='', help='score,sfx,voice — взять готовые стемы из renders/tmp/stems'); A = a.parse_args(); t0 = time.time(); T = Timeline(A.version); M = yaml.safe_load(open(f'{ROOT}/versions/{A.version}/mix.yaml')); out = f'{ROOT}/renders/audio/{A.version}'; os.makedirs(out, exist_ok=True)
    st_ = f'{ROOT}/renders/tmp/stems'+('' if A.version == 'v1' else '_'+A.version); os.makedirs(st_, exist_ok=True); keep = [k for k in A.reuse.split(',') if k and os.path.exists(f'{st_}/{k}.pkl')]; R = {k: pickle.load(open(f'{st_}/{k}.pkl', 'rb')) for k in keep}; todo = [(k, A.version, M.get('modules', {})) for k in ('score', 'sfx', 'voice') if k not in keep]
    if todo:
        with ProcessPoolExecutor(A.jobs) as p: new = dict(p.map(job, todo))
        [pickle.dump(v, open(f'{st_}/{k}.pkl', 'wb'), 4) for k, v in new.items()]; R.update(new)
    tl = M.get('tail', 0); n = N(T.dur+tl); (vo, cues), S = R['voice'], R['score']; fit = lambda x: np.concatenate([x, np.zeros((max(0, n-len(x)), 2), 'f4')])[:n].astype('f4'); vo = fit(vo)*10**(M['voice_db']/20); orch, g1 = ride(fit(S['orch']), T, M['orch']); fx, g2 = ride(fit(R['sfx']), T, M['sfx']); solo = fit(S['solo'])*10**(M['solo_db']/20); dr = fit(S['drone'])
    e = np.abs(vo).max(-1); e = maximum_filter1d(e[::48], 301); e = uniform_filter1d((e > .02).astype(float), 320); du = np.interp(np.arange(n), np.arange(len(e))*48, e)
    for k, x in (('orch', orch), ('solo', solo), ('sfx', fx), ('drone', dr)): x *= (10**(M['duck'][k]*du/20))[:, None].astype('f4')
    mus = orch+solo+dr; mus = comp(mus, -13, 1.8, .03, .30); bg = mus+fx
    from scipy.signal import butter, sosfiltfilt
    mid = sosfiltfilt(butter(2, [260, 5200], 'band', fs=SR, output='sos'), bg, axis=0).astype('f4'); rest = bg-mid; q = lambda x: hp(lp(x, 6000), 200); gm = np.zeros(n, 'f4')
    for c in cues:                                    # адаптивно: середина фона уступает ровно столько, чтобы реплика читалась
        i, j = N(c['t0']), min(n, N(c['t1'])); act = np.abs(vo[i:j]).max(-1) > .01; g = 0.
        for _ in range(4): s_ = db(q(vo[i:j])[act])-db(q(rest[i:j]+mid[i:j]*10**(g/20))[act]); g = float(np.clip(g-max(0, M['speech_snr_db']-s_), M['mid_duck_max'], 0))
        a_, r_ = N(.35), N(.7); x0, x1 = max(0, i-a_), min(n, j+r_); w = np.ones(x1-x0); w[:i-x0] = .5-.5*np.cos(np.linspace(0, np.pi, i-x0)); w[j-x0:] = .5+.5*np.cos(np.linspace(0, np.pi, x1-j)); gm[x0:x1] = np.minimum(gm[x0:x1], g*w); c['mid_duck_db'] = round(g, 1)
    bg = rest*(10**(gm*.35/20))[:, None]+mid*(10**(gm/20))[:, None]; mix = bg+vo; end = env(np.arange(n)/SR, [(0, 1), (T.dur-1.6, 1), (T.dur+tl-.05, 0), (T.dur+tl, 0)])[:, None]; mix = hp(mix, 25)*end
    for _ in range(3): L = lufs(mix); mix = limit(mix*10**((M['target_lufs']-L)/20), M['ceiling_db'])
    k = 10**((M['target_lufs']-L)/20)
    rep = dict(lufs=round(lufs(mix), 2), true_peak_db=round(float(20*np.log10(np.abs(resample_poly(mix, 4, 1, axis=0)).max())), 2), dur=T.dur, cues=[])
    for c in cues: i, j = N(c['t0']), N(c['t1']); v = vo[i:j]; b = bg[i:j]; act = np.abs(v).max(-1) > .01; rep['cues'].append(dict(**c, voice_db=round(float(db(v[act])), 1), bg_db=round(float(db(b[act])), 1), snr_db=round(float(db(q(v)[act])-db(q(b)[act])), 1)))
    for nm, x in (('mix', mix), ('voice', vo), ('music', mus), ('sfx', fx)): save(f'{out}/{nm}.wav', x)
    rep['shots'] = {s['id']: dict(mix=round(float(db(mix[N(s['t0']):N(s['t1'])])), 1), music=round(float(db(mus[N(s['t0']):N(s['t1'])])), 1), sfx=round(float(db(fx[N(s['t0']):N(s['t1'])])), 1), ride_orch=round(float(a_), 1), ride_sfx=round(float(b_), 1)) for s, a_, b_ in zip(T.shots, g1, g2)}
    json.dump(rep, open(f'{out}/report.json', 'w'), ensure_ascii=False, indent=1); print('LUFS', rep['lufs'], 'TP', rep['true_peak_db'], 'сек', round(time.time()-t0)); [print(c['id'], c['t0'], 'голос', c['voice_db'], 'фон', c['bg_db'], 'разборчивость, дБ', c['snr_db'], 'середина', c['mid_duck_db']) for c in rep['cues']]; print(' '.join(f"{k}:{v['mix']}/{v['music']}/{v['sfx']}({v['ride_orch']},{v['ride_sfx']})" for k, v in rep['shots'].items()))
if __name__ == '__main__': main()
