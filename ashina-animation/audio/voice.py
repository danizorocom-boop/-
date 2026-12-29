"""Дикторская дорожка: разрез по паузам, лёгкое замедление (varispeed: −1 полутон), тёплая обработка, дыхание зала."""
import json, os, numpy as np
from .dsp import *
from pipeline.render import ROOT
SPEED = 2**(-1/12)            # 0.944: медленнее и на полутон ниже, без артефактов растяжения
def parts(x, n):
    """Делит реплику на n фраз по самым длинным паузам."""
    k = N(.01); e = np.sqrt(np.add.reduceat(x**2, np.arange(0, len(x), k))/k); q = e < max(e.max()*.03, 1e-4); runs = []; i = 0
    while i < len(q):
        if q[i]:
            j = i
            while j < len(q) and q[j]: j += 1
            if i > 3 and j < len(q)-3: runs.append((j-i, i, j))
            i = j
        else: i += 1
    cut = sorted((a+b)//2*k for _, a, b in sorted(runs, reverse=True)[:n-1]); return np.split(x, cut)
def trim(x):
    e = np.abs(x) > np.abs(x).max()*.012; i = np.flatnonzero(e); return x[max(0, i[0]-N(.03)):i[-1]+N(.12)]
def cues(T):
    """[(t, моно-сигнал, id, длительность)] — готовые к укладке фразы."""
    L = json.load(open(f'{ROOT}/assets/voice/{T.version}/lines.json')); npart = {}
    for c in T.narration():
        if c['part'] is not None: npart[c['line']] = max(npart.get(c['line'], 0), c['part']+1)
    cache, o = {}, []
    for c in T.narration():
        i = c['line']
        if i not in cache: x = load(f'{ROOT}/assets/voice/{T.version}/{L[i]["file"]}', ch=1); cache[i] = parts(x, npart.get(i, 1))
        x = trim(cache[i][c['part'] or 0]); n = int(len(x)/SPEED); from scipy.signal import resample_poly; y = resample_poly(x, 1059, 1000).astype('f4'); o.append((c['t'], y, i+('' if c['part'] is None else 'abc'[c['part']]), len(y)/SR))
    return o
def render(T):
    b = Bus(T.dur); info = []
    for t, x, i, d in cues(T): x = x/np.sqrt((x[np.abs(x) > .01]**2).mean())*.10; b.add(st(fade(x, .008, .04))*2**.5, t); info.append(dict(id=i, t0=round(t, 2), t1=round(t+d, 2)))
    v = b.x; v = hp(v, 62); v = peak(v, 120, 2.2, .8); v = peak(v, 330, -2.6, 1.1); v = peak(v, 3300, 1.6, .9); v = peak(v, 6800, -1.8, 2.); v = comp(v, -24, 2.6, .006, .16, 4.); w = reverb(hp(v, 180), 1.9, .085, 0., seed=5, dark=3000, pre=.028); v = v+w[:len(v)]; return v, info
