"""Шумы. Шаги берутся из реальных касаний стоп в анимации (assets/motion), остальное — синтез + записи из общественного достояния."""
import json, os, numpy as np
from .dsp import *
from pipeline.render import ROOT
A = f'{ROOT}/assets/audio'
def wind(d, seed=0, hollow=0., gust=.6, bright=.25):
    """Ветер: три полосы шума с независимыми порывами; hollow — свист в скалах."""
    o = np.zeros((N(d), 2), 'f4')
    for c in (0, 1):
        g = smooth_rand(d, .35, seed, 1-gust, 1); g2 = smooth_rand(d, .9, seed+c+3, .5, 1); x = bp(noise(d, seed*10+c, .6), 90, 420)*1.0*g+bp(noise(d, seed*10+c+2, .4), 380, 1500)*.42*g*g2+bp(noise(d, seed*10+c+4), 1500, 7000)*bright*.30*g*g*g2
        if hollow:
            for j, f in enumerate((430, 610, 880)): x = x+bp(noise(d, seed*10+c+6+j), f*.965, f*1.035, 1)*hollow*1.1*smooth_rand(d, .5, seed+j+20, 0, 1)**2
        o[:, c] = x
    return o*.16
def fire(d, seed=0, size=1.):
    r = np.random.default_rng(seed); o = np.zeros((N(d), 2), 'f4'); rum = [bp(noise(d, seed+c, 1.), 45, 380)*smooth_rand(d, 5, seed+c+5, .5, 1)*.10*size for c in (0, 1)]; hiss = bp(noise(d, seed+9), 2500, 8000)*.010*size
    for c in (0, 1): o[:, c] = rum[c]+hiss
    for _ in range(int(d*(9+9*size))):
        t0 = r.random()*d; L = .004+.022*r.random()**2; f = 900+4200*r.random(); n = N(L*5); t = np.arange(n)/SR; x = r.standard_normal(n)*np.exp(-t/L); x = bp(x, f*.6, f*1.6, 1)*(.03+.22*r.random()**4); i = N(t0); p = r.random()*1.4-.7; e = min(n, len(o)-i)
        if e > 0: o[i:i+e] += st(x[:e].astype('f4'), p)
    return o
def step(kind, surf, v, seed):
    r = np.random.default_rng(seed); f = dict(wolf=105, human=88, horse=70)[kind]*(1+.12*r.normal()); d = dict(wolf=.22, human=.28, horse=.32)[kind]; t = tt(d); th = np.sin(2*np.pi*f*t*(1-.25*t/d))*np.exp(-t/dict(wolf=.026, human=.035, horse=.045)[kind])*dict(wolf=.35, human=.55, horse=1.)[kind]
    lo, hi, k, dec = dict(ash=(900, 4200, .22, .055), grass=(1800, 7500, .20, .075), snow=(700, 5200, .42, .075), dirt=(500, 3200, .28, .035), stone=(1200, 6000, .3, .02))[surf]; n = bp(r.standard_normal(len(t)), lo, hi)
    if surf in ('snow', 'ash'): n = n*(r.random(len(t)) < .10).astype(float)*2.2*np.minimum(1, t/.02)+n*.25   # зернистый хруст
    return ((th+n*k*np.exp(-t/dec))*v).astype('f4')
def cloth(d, rate, seed=0):
    t = tt(d); m = smooth_rand(d, rate*2, seed)**4; m2 = smooth_rand(d, rate*5, seed+1); return np.stack([bp(noise(d, seed+c+2, .5), 120, 2600)*m*(.5+.5*m2)*.42 for c in (0, 1)], -1).astype('f4')
def clang(v=1., seed=0, big=False):
    r = np.random.default_rng(seed); d = 2.8; t = tt(d); f0 = (690 if big else 1180)*(1+.02*r.normal()); x = sum(a*np.sin(2*np.pi*f0*m*(1+.001*r.normal())*t+r.random()*6)*np.exp(-t/k) for m, a, k in ((1, .5, .55), (2.32, .75, .40), (3.61, .6, .30), (4.97, .45, .20), (6.8, .35, .13), (9.1, .25, .07))); n = bp(r.standard_normal(len(t)), 1500, 12000)*np.exp(-t/.009)*1.6; th = np.sin(2*np.pi*95*t)*np.exp(-t/.05)*1.2; return ((x*.30+n*.5+th*.6)*v*.55).astype('f4')
def breath(d, seed=0, f=(500, 2600)): t = tt(d); return (bp(noise(d, seed), *f)*np.sin(np.pi*np.clip(t/d, 0, 1))**1.5*.12).astype('f4')
def crickets(d, seed=0):
    t = tt(d); o = np.zeros((len(t), 2), 'f4')
    for j, (f, r_, p) in enumerate(((4250, 2.1, -.7), (4620, 1.7, .6), (3980, 2.6, .1))): g = (np.sin(2*np.pi*r_*t+j) > .25)*(.5+.5*np.sin(2*np.pi*31*t+j)); o += st((np.sin(2*np.pi*f*t)*lp(g.astype(float), 90)*.02*smooth_rand(d, .3, seed+j, .4, 1)).astype('f4'), p)
    return o
SURF = {'203': 'ash', '204': 'ash', '206': 'ash', '301': 'grass', '302': 'grass', '303': 'snow', '305': 'grass', '401': 'snow', '501': 'snow', '102': 'grass', '103': 'dirt', '105': 'dirt', '106': 'dirt', '107': 'dirt', '504': 'grass'}
STEP = {'203': .75, '204': 1.5, '206': .9, '301': .55, '302': .7, '303': .8, '305': .5, '401': .6, '501': .26, '102': .35, '103': .10, '105': .13, '106': .34, '107': .40, '504': .15}
def render(T):
    b, w = Bus(T.dur), Bus(T.dur); t = T.t; end = lambda i: T.by[i]['t1']
    def bed(x, a, g, fi=.5, fo=.5): b.add(fade(x, fi, fo), a, g)
    def span(i, j, fn, g, pre=.4, post=.4, off=0., fi=None, fo=None, **k): a, z = t(i, off)-pre, end(j)+post; bed(fn(z-a, **k), a, g, fi or max(.05, pre*2), fo or max(.05, post*2))
    # воздух
    span('001', '103', wind, .55, 0, .3, seed=1, gust=.45, bright=.3, fi=3.); bed(fade(wind(2.6, 2, 0, .3), .1, 2.2), t('104'), .55, .3, 1.8); span('105', '105', wind, .9, .8, .2, seed=3, hollow=.35, gust=.4); span('106', '107', wind, .5, .1, .1, seed=4)
    span('108', '205', wind, .62, .1, 1., seed=5, hollow=.75, gust=.7, bright=.15); span('206', '207', wind, .34, .8, .6, seed=6, hollow=.3); span('301', '301', wind, .55, .5, .1, seed=7, bright=.55); span('302', '302', wind, .28, .1, .1, seed=8, bright=.6); span('303', '303', wind, 1.5, .15, .5, seed=9, hollow=1.2, gust=.45, bright=.6); span('304', '304', wind, .20, .3, .4, seed=10); span('305', '305', wind, .45, .4, .6, seed=11, bright=.5)
    span('401', '401', wind, .85, .6, .3, seed=12, hollow=.8); span('501', '501', wind, .45, .4, .1, seed=13, hollow=.3); span('502', '502', wind, .30, .1, .1, seed=14); span('504', '504', wind, .7, .1, .1, seed=15, gust=.3, bright=.6); span('505', '506', wind, .55, .1, .5, seed=16, gust=.5); span('507', '601', wind, .62, .5, 1.5, seed=17, hollow=.6, gust=.6, fo=4.)
    birds = hp(load(f'{A}/birds_breeze.ogg'), 1600); bed(birds[N(2):N(2)+N(end('103')-t('101', 5))], t('101', 5), .55, 3, .6); bed(birds[N(22):N(24.4)], t('104'), .5, .1, 1.2); bed(birds[N(8):N(14.2)], t('302'), .45, .6, .6); bed(crickets(6.4, 3), t('304', .1), .55, 1., 1.); bed(crickets(4.2, 5), t('502'), .4, .4, 1.6)
    # огонь
    bed(fire(7, 1, .6), t('103'), .5, .1, .1); bed(fire(5.2, 2, 1.), t('106', 2.), .18, 2., .1); bed(fire(7.05, 3, 2.6), t('107'), .95, .05, .04); bed(fire(6., 4, .5), t('108'), .34, .05, 3.)
    bed(fire(8., 5, .5), t('401'), .22, 5., .5); bed(fire(9.2, 6, .7), t('402'), .50, .5, .6); bed(fire(8.4, 7, .9), t('403', -.2), .50, .5, .5); bed(fire(17.6, 8, .8), t('404', -.3), .40, .6, .8); bed(fire(6., 9, 1.8), t('503'), .60, .05, .05); bed(fire(6.5, 10, .7), t('502', 1.), .22, 1.5, .3)
    # шаги из анимации
    for i, s in SURF.items():
        p = f'{ROOT}/assets/motion/{T.version}/{i}.json'
        if not os.path.exists(p): continue
        L = json.load(open(p))['steps']; r = np.random.default_rng(int(i)); lim = .92 if len(L) < 60 else .55
        for k, (u, kind, foot, x, y, z) in enumerate(L):
            if r.random() > lim and len(L) > 60: continue
            sf = s
            if i == '305': q = u; sf = 'snow' if 7.8 > q > 3.6 else 'grass'
            v = STEP[i]*(1.7 if kind == 'horse' and i in ('106', '107', '504', '105') else 1)*(.8+.4*r.random())*(.65 if kind == 'human' and i not in ('501', '103') else 1.)
            if i == '203': v *= .35+.75*min(1, u/6)
            w.add(step(kind, sf, v, k+int(i)*7), t(i, u), 1., float(np.clip(r.normal(0, .3), -.8, .8)))
    # звери и люди
    ne = load(f'{A}/horse_neigh.ogg', ch=1); from scipy.signal import resample_poly
    w.add(resample_poly(ne, 11, 10), t('102', 4.0), .10, .6); w.add(resample_poly(ne, 6, 5), t('105', 4.2), .16, -.5); w.add(ne, t('106', 1.4), .30, .4); w.add(resample_poly(ne, 9, 8), t('106', 3.3), .22, -.6); w.add(resample_poly(ne, 21, 20), t('504', 1.1), .16, -.4)
    ho = hp(load(f'{A}/wolf_howls.ogg'), 180); main = fade(ho[N(19.72):N(25.1)], .12, .9); two = fade(ho[N(13.12):N(19.3)], .2, .8)
    far = lp(two, 1500); w.add(reverb(far, 3.8, .9, .25, seed=21, size=1.8), t('202', .5), .20); w.add(reverb(main, 3.8, .55, .95, seed=22, size=1.8), t('507', 6.25), 1.25); w.add(reverb(lp(resample_poly(two, 21, 20, axis=0), 2600), 4.2, .8, .55, seed=23, size=2.), t('508', 5.7), .55)
    for k, u in enumerate((3.3, 3.72, 4.15, 4.6, 5.0)): b.add(breath(.24, 30+k, (900, 4200)), t('206', u), 1.6*(1-.1*k), .15)
    b.add(breath(1.1, 40, (700, 3000)), t('206', 5.5), 1.1, -.2); [b.add(breath(1.3, 45+k, (260, 1400)), t('205', .5+k*1.75), 1.5) for k in range(2)]; [b.add(breath(.8, 50+k, (1200, 4500)), t('202', .5+k*1.5), .55) for k in range(3)]; b.add(breath(1.4, 55, (300, 1500)), t('507', 5.0), 1.1)
    # железо, ткань
    for k, u in enumerate(T.cls['503'].HIT): w.add(clang([.9, .85, .95, 1.][k], k, True), t('503', u), .85, .05); b.add(breath(.35, 60+k, (400, 1800)), t('503', u-.45), .9)
    r = np.random.default_rng(5); [w.add(lp(clang(.5, 9+k), 5000), t('503', u), .09, p) for k, (u, p) in enumerate(((.25, -.8), (1.2, .7), (1.55, -.8), (2.6, .7), (2.85, -.8), (3.9, .7), (4.1, -.8), (5.2, .7), (5.4, -.8)))]
    bed(cloth(6, 2.4, 1), t('504'), .5, .1, .1); bed(cloth(9, 1.5, 2), t('505'), 1.0, 1.2, .1); bed(cloth(6.4, 1.7, 3), t('506'), .65, .1, .5); b.add(fade(bp(noise(1.6, 77, .5), 150, 1600)*np.sin(np.pi*tt(1.6)/1.6)**2*.25), t('505', 1.6), .8)
    for u, v in ((.4, .5), (1.05, .4), (1.7, .45), (2.35, .35)): b.add(step('human', 'stone', v, int(u*10))*1., t('104', u), .35)      # деревянный конь
    b.add(lp(noise(4.5, 88, 1.4), 140, 3)*env(tt(4.5), [(0, 0), (1.2, .30), (2.2, .18), (4.5, 0)]), t('105', .2), .9)
    x = b.x+reverb(w.x, 2.2, .16, 1., seed=31)[:len(b.x)]; return hp(x, 30)
