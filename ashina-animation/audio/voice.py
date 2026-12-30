"""Дикторская дорожка: разрез по паузам, лёгкое замедление (varispeed: −1 полутон), тёплая обработка, дыхание зала."""
import json, os, re, numpy as np
from .dsp import *
from pipeline.render import ROOT
def parts(x, n, at=None):
    """Делит реплику на n фраз: по паузам у концов предложений (at — ожидаемые секунды), а без них — по самым длинным паузам."""
    k = N(.01); e = np.sqrt(np.add.reduceat(x**2, np.arange(0, len(x), k))/k); q = e < max(e.max()*.03, 1e-4); runs = []; i = 0
    while i < len(q):
        if q[i]:
            j = i
            while j < len(q) and q[j]: j += 1
            if i > 3 and j < len(q)-3: runs.append((j-i, i, j))
            i = j
        else: i += 1
    if at and len(runs) >= n-1: return np.split(x, sorted((min(runs, key=lambda r: abs((r[1]+r[2])/2*k/SR-q)))[1]*k+(min(runs, key=lambda r: abs((r[1]+r[2])/2*k/SR-q))[0]*k)//2 for q in at))
    cut = sorted((a+b)//2*k for _, a, b in sorted(runs, reverse=True)[:n-1]); return np.split(x, cut)
def ends(T, text, n):
    """Где внутри реплики кончаются предложения, с — по таймкодам записи."""
    S = re.split(r'(?<=[.!?…])\s+', text); p = f'{ROOT}/assets/voice/{T.voice}/narration_alignment.json'
    if n < 2 or len(S) != n or not os.path.exists(p): return None
    a = json.load(open(p))['alignment']; c = ''.join(a['characters']); i = c.index(text); st_, en = a['character_start_times_seconds'], a['character_end_times_seconds']; o, j = [], i
    for q in S[:-1]: j = c.index(q, j)+len(q); o.append((en[j-2]+st_[j+1])/2-st_[i]+.03)
    return o
def trim(x):
    e = np.abs(x) > np.abs(x).max()*.012; i = np.flatnonzero(e); return x[max(0, i[0]-N(.03)):i[-1]+N(.12)]
def cues(T):
    """[(t, моно-сигнал, id, длительность)] — готовые к укладке фразы."""
    L = json.load(open(f'{ROOT}/assets/voice/{T.voice}/lines.json')); npart = {}
    for c in T.narration():
        if c['part'] is not None: npart[c['line']] = max(npart.get(c['line'], 0), c['part']+1)
    cache, o = {}, []
    for c in T.narration():
        i = c['line']
        if i not in cache: x = load(f'{ROOT}/assets/voice/{T.voice}/{L[i]["file"]}', ch=1); cache[i] = parts(x, npart.get(i, 1), ends(T, L[i]['text'], npart.get(i, 1)))
        x = trim(cache[i][c['part'] or 0]); from scipy.signal import resample_poly; y = resample_poly(x, int(1000*T.slow), 1000).astype('f4'); o.append((c['t'], y, i+('' if c['part'] is None else 'abc'[c['part']]), len(y)/SR))
    return o
def render(T):
    b = Bus(T.dur); info = []
    for t, x, i, d in cues(T): x = x/np.sqrt((x[np.abs(x) > .01]**2).mean())*.10; b.add(st(fade(x, .008, .04))*2**.5, t); info.append(dict(id=i, t0=round(t, 2), t1=round(t+d, 2)))
    v = b.x; v = hp(v, 62); v = peak(v, 120, 2.2, .8); v = peak(v, 330, -2.6, 1.1); v = peak(v, 3300, 1.6, .9); v = peak(v, 6800, -1.8, 2.); v = comp(v, -24, 2.6, .006, .16, 4.); w = reverb(hp(v, 180), 1.9, .085, 0., seed=5, dark=3000, pre=.028); v = v+w[:len(v)]; return v, info
