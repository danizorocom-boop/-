"""Синтезированные инструменты: морин-хур, горловое пение, барабаны, дроны, свеллы. Всё строится с нуля."""
import numpy as np
from .dsp import *
def hz(m): return 440.*2**((np.asarray(m, float)-69)/12)
def _add(f0, amp_fn, d, kmax, fmax=7500., seed=0, sub=False):
    """Аддитивный синтез: гармоники с огибающей-формантой, считанной на сетке 200 Гц."""
    t = tt(d); g = np.arange(0, d+.01, .005); f = np.interp(t, g, f0); fg = f0; ph = 2*np.pi*np.cumsum(f)/SR; o = np.zeros(len(t), 'f4'); r = np.random.default_rng(seed)
    for k in range(1, kmax+1):
        if (fg*k).min() > fmax: break
        a = amp_fn(k, fg*k, g)
        if a.max() < 1e-5: continue
        o += (np.interp(t, g, a)*np.sin(k*ph+r.random()*6.28)).astype('f4')
    return o
def res(f, peaks): return sum(a*np.exp(-.5*((f-c)/w)**2) for c, w, a in peaks)
def khuur(notes, d, seed=0, vib=1., bright=1.):
    """Морин-хур. notes: (t, длит, midi, громкость 0..1). Портаменто, запаздывающее вибрато, шорох волоса, отзвук открытой струны."""
    g = np.arange(0, d+.01, .005); notes = sorted(notes); m = np.full(len(g), float(notes[0][2])); A = np.zeros(len(g)); V = np.zeros(len(g))
    for i, (t, L, p, v) in enumerate(notes):
        on = g >= t; prev = notes[i-1][2] if i else p-.6; gl = np.clip((g-t+.035)/(.11 if abs(p-prev) < 4 else .16), 0, 1); gl = gl*gl*(3-2*gl); m = np.where(g >= t-.035, prev+(p-prev)*gl, m); u = g-t; e = np.clip(u/.09, 0, 1)*np.clip((t+L-g)/.14+0, 0, 1); e = np.where((u >= 0) & (u <= L), e, 0); body = .72+.28*np.sin(np.pi*np.clip(u/max(L, .1), 0, 1))**.7; A = np.maximum(A, e*body*v); V = np.where(on, np.clip((u-.28)/.55, 0, 1), V)
    A = np.convolve(np.pad(A, 8, 'edge'), np.hanning(17)/np.hanning(17).sum(), 'valid')[:len(g)]; w = smooth_rand(g[-1]+.02, 9, seed+1, -1, 1); w = np.interp(g, np.arange(len(w))/SR, w); m = m+vib*V*.20*np.sin(2*np.pi*(5.1*g+.12*np.sin(g*1.7)))+.035*w; f0 = hz(m)
    body = [(290, 60, 1.), (440, 80, .8), (720, 130, .75), (1180, 220, .75), (1900, 380, .55), (3000, 700, .34*bright)]
    x = _add(f0, lambda k, f, t: A**(1+.05*k)*k**-.78*(.16+res(f, body)), d, 44, seed=seed); t = tt(d); a = np.interp(t, g, A); n = bp(noise(d, seed+3), 1400, 5200)*a**1.2*.045*(1+.6*np.sin(2*np.pi*np.cumsum(np.interp(t, g, f0))/SR)); s = _add(np.full(len(g), 146.83), lambda k, f, t: np.convolve(A, np.exp(-np.arange(300)/110)/110, 'full')[:len(g)]*k**-1.3*.12, d, 8, seed=seed+9); return (x*.30+n+s*.5).astype('f4')
def throat(d, f0, focus, amp, kind='sygyt', seed=0):
    """Горловое пение. focus: [(t, номер обертона)] — «свист»; kargyraa добавляет субоктаву и рык."""
    g = np.arange(0, d+.01, .005); foc = env(g, focus); fs = env(g, f0) if np.ndim(f0) else np.full(len(g), f0); w = np.interp(g, np.arange(N(d+.02))/SR, smooth_rand(d+.02, 7, seed, -1, 1)); fs = fs*(1+.0035*np.sin(2*np.pi*5.3*g)*np.clip(g/1.2, 0, 1)+.004*w); A = env(g, amp); kg = kind == 'kargyraa'; base = fs/2 if kg else fs; mul = 2 if kg else 1; bw = .42 if kind == 'sygyt' else .8
    def a(k, f, t):
        h = k/mul; src = (k**-.35)*(1. if (not kg or k % 2 == 0) else .72); F = .30*np.exp(-.5*((f-380)/170)**2)+.16*np.exp(-.5*((f-900)/260)**2)+.05*np.exp(-.5*((f-2700)/500)**2)+.012; W = (1.25 if kind == 'sygyt' else .55)*np.exp(-.5*((h-foc)/bw)**2)*(h > 3); return A*(src*F+W*.55)
    x = _add(base, a, d, 90 if kg else 46, 6000, seed); t = tt(d); q = bp(noise(d, seed+4), 500, 3500)*np.interp(t, g, A)*.03
    if kg: x = x*(1+.22*np.sin(2*np.pi*np.cumsum(np.interp(t, g, fs/2))/SR))
    return (np.tanh(x*1.2)*.6+q).astype('f4')
def drum(kind='taiko', v=1., seed=0):
    r = np.random.default_rng(seed); f, d, dec, clk, nz = dict(taiko=(66, 1.9, .42, .55, .30), boom=(41, 3.2, .85, .25, .16), frame=(92, 1.1, .20, .7, .42), low=(54, 2.4, .60, .3, .2), rim=(310, .28, .045, 1., .8), heart=(48, .7, .13, .12, .05))[kind]; f *= 1+.012*r.normal(); t = tt(d); x = 0
    for m, a, k in ((1, 1., 1.), (1.59, .42, .55), (2.14, .26, .42), (2.65, .15, .32), (3.5, .08, .22)): p = 2*np.pi*(f*m*t+f*m*.55*v*.045*(1-np.exp(-t/.045))); x = x+a*np.sin(p+r.random())*np.exp(-t/(dec*k))
    n = noise(d, seed+5); x = x+nz*lp(n, 900+2600*v)*np.exp(-t/.035)+clk*.35*bp(n, 1200, 5200)*np.exp(-t/.006); return (np.tanh(x*(1+.6*v))*v*np.minimum(1, t/.0012)).astype('f4')
def drone(d, notes, amp, seed=0, cut=420, mv=.35):
    """Тёмный низкий дрон: расстроенные пилы через медленно дышащий фильтр, стерео."""
    t = tt(d); r = np.random.default_rng(seed); o = np.zeros((len(t), 2), 'f4')
    for p in notes:
        for c in (0, 1):
            for dt in (-.055, .045): f = hz(p+dt+.02*r.normal()); ph = f*t+r.random()+.0015*f*np.sin(2*np.pi*.11*t+r.random()*6); o[:, c] += (2*(ph % 1)-1).astype('f4')*.25
    a, b = lp(o, cut, 4), lp(o, cut*2.6, 4); m = smooth_rand(d, .28, seed+2)[:, None]; y = a*(1-m*mv)+b*m*mv; y = y+.5*np.sin(2*np.pi*hz(min(notes))*t)[:, None]; return (y*env(t, amp)[:, None]).astype('f4')
def swell(d, seed=0, lo=2500, hi=11000): t = tt(d); x = np.stack([bp(noise(d, seed+c, .4), lo, hi) for c in (0, 1)], -1); return (x*((t/d)**3.2)[:, None]*.5).astype('f4')
def cym(d=3.5, seed=0, v=1.): t = tt(d); x = np.stack([bp(noise(d, seed+c), 3000, 14000)*np.exp(-t/.7)+.35*bp(noise(d, seed+c+7), 700, 3000)*np.exp(-t/.35) for c in (0, 1)], -1); return (x*v*.35).astype('f4')
def bell(p, d=6., v=1., seed=0): t = tt(d); f = hz(p); return (sum(a*np.sin(2*np.pi*f*m*t+i)*np.exp(-t/(d*k)) for i, (m, a, k) in enumerate(((.5, .5, .5), (1, 1, .33), (1.19, .5, .25), (1.56, .3, .2), (2.0, .4, .22), (2.66, .2, .13), (3.76, .12, .08))))*v*.25*np.minimum(1, t/.002)).astype('f4')
