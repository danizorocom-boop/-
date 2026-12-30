"""Звуковая среда пролога. Картины неподвижны — пространство живёт только в звуке: ветер, вода, стадо, очаг, вьюга, дальний вой."""
from .dsp import *
from .sfx import A, wind, fire, cloth, clang
def river(d, seed=0):
    """Речной перекат: широкополосный шум воды + частые короткие «бульки» разной высоты."""
    r = np.random.default_rng(seed); o = np.stack([bp(noise(d, seed+c, .5), 260, 2600)*smooth_rand(d, 1.4, seed+c+3, .7, 1)*.10+bp(noise(d, seed+c+5), 2600, 8000)*.012 for c in (0, 1)], -1).astype('f4')
    for _ in range(int(d*26)):
        L = .02+.05*r.random(); f = 420+1500*r.random()**1.6; t = tt(L); x = np.sin(2*np.pi*(f*t+f*.9*t*t/L*.5))*np.sin(np.pi*t/L)**2*(.010+.035*r.random()**3); i = N(r.random()*(d-.1)); o[i:i+len(x)] += st(x.astype('f4'), r.random()*1.6-.8)
    return o
def herdbell(v, f, seed): t = tt(1.1); return (sum(a*np.sin(2*np.pi*f*m*t+m)*np.exp(-t/k) for m, a, k in ((1, 1, .28), (2.71, .5, .12), (5.1, .25, .05)))*v*.08).astype('f4')
def render(T):
    b, w = Bus(T.dur), Bus(T.dur); t = T.t
    def bed(x, a, g, fi=1.5, fo=1.5): b.add(fade(x, fi, fo), a, g)
    def span(i, off, d, g, **k): bed(wind(d, **k), t(i, off), g, 1.6, 2.2)
    bed(wind(14, 101, .5, .55, .25), 0, .75, 3.2, 2.6); span('P2', 0, 16, .42, seed=102, hollow=.15, bright=.3); span('P3', 0, 15, .40, seed=103, bright=.5); span('P4', 0, 17, .20, seed=104, hollow=.3); span('P5', 0, 16, .42, seed=105, bright=.45); span('P6', 0, 15, 1.3, seed=106, hollow=1.1, gust=.5, bright=.6); span('P7', 0, 18.4, .60, seed=107, hollow=.6, gust=.6); span('P8', 0, 18.5, .48, seed=108, hollow=.8, gust=.6, bright=.12)
    bed(wind(17, 109, .5, .5, .25), t('P9', -.6), .85, 1.5, 4.0)                      # этот ветер переходит в первый кадр фильма
    birds = hp(load(f'{A}/birds_breeze.ogg'), 1600); bed(birds[N(2):N(16)], t('P2', 3), .40, 3, 3); bed(birds[N(18):N(28)], t('P3', 1), .30, 2, 3); bed(river(14.5, 7), t('P2', .8), .85, 2.4, 2.4); bed(river(13, 9), t('P5', 1.5), .30, 3, 3)
    from scipy.signal import resample_poly
    ne = load(f'{A}/horse_neigh.ogg', ch=1); w.add(lp(resample_poly(ne, 11, 10), 2600), t('P3', .9), .16, .5); w.add(lp(resample_poly(ne, 7, 6), 2200), t('P5', .7), .13, -.6); r = np.random.default_rng(3); [w.add(herdbell(.25+.4*r.random(), 1250+420*r.random(), k), t('P3', .8+r.random()*12), .8, r.random()*1.6-.8) for k in range(16)]
    bed(fire(16, 11, .9), t('P4', .5), .62, 2.2, 2.2); bed(fire(13, 12, .6), t('P5', 1.), .16, 2, 3); bed(cloth(13, 1.4, 5), t('P5', 1.5), .35, 2, 3)
    g = T.word('p6', 'Тогда'); bed(fire(5.6, 13, .5), t('P6', 2.2), .30, 1.5, .5); d = 2.6; b.add((np.stack([bp(noise(d, 90+c), 1800, 9000) for c in (0, 1)], -1)*env(tt(d), [(0, 0), (.05, .16), (.5, .07), (d, 0)])[:, None]).astype('f4'), g+.1, .9)   # очаг погас
    w.add(lp(clang(.6, 17), 3800), g+3.55, .13, .4); w.add(lp(clang(.5, 19), 3200), g+4.25, .08, -.5)
    ho = hp(load(f'{A}/wolf_howls.ogg'), 180); one = lp(fade(ho[N(13.12):N(19.3)], .2, .8), 1700); two = lp(fade(ho[N(19.72):N(25.1)], .12, .9), 2400); w.add(reverb(one, 4.2, .9, .25, seed=21, size=1.8), t('P7', .2), .34, 0); w.add(reverb(lp(resample_poly(one, 21, 20, axis=0), 1500), 4.4, .95, .15, seed=23, size=2.), t('P7', 14.6), .26); w.add(reverb(two, 4.6, .8, .5, seed=25, size=2.), t('P9', 7.9), .42)
    x = b.x+reverb(w.x, 2.6, .22, 1., seed=31)[:len(b.x)]; return hp(x, 30)
