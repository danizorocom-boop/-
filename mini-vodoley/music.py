"""Музыка и шумы: всё синтезируется здесь, без чужих записей. Пишет voice/../renders/mix.wav"""
import json, pathlib, wave, numpy as np
H = pathlib.Path(__file__).parent
SR = 48000
RG = np.random.default_rng(5)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)


def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(t / a, 1) * np.exp(-t / d)


def pluck(m, dur=.5, br=.5):
    """пиццикато (Карплус — Стронг)"""
    f, n = hz(m), int(dur * SR)
    N = int(SR / f)
    b = RG.uniform(-1, 1, N)
    b = np.convolve(np.r_[b, b], np.ones(5) / 5, 'same')[:N]
    o = np.zeros(n)
    g = .986 if m > 55 else .992
    for i in range(0, n, N):
        k = min(N, n - i)
        o[i:i + k] = b[:k]
        b = g * (br * b + (1 - br) * np.roll(b, 1))
    return o * np.minimum(np.arange(n)[::-1] / (.03 * SR), 1)


def tuba(m, dur=.28):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = hz(m)
    w = sum(np.sin(2 * np.pi * f * k * t) / k ** 1.5 for k in range(1, 7))
    return w * np.minimum(t / .018, 1) * np.minimum((dur - t) / .07, 1) * .5


def bell(m, dur=1.):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = hz(m)
    return np.sin(2 * np.pi * f * t) * np.exp(-t / .22) * .6 + np.sin(2 * np.pi * f * 4 * t) * np.exp(-t / .06) * .25


def noise(dur, lo, hi):
    n = int(dur * SR)
    F = np.fft.rfft(RG.normal(0, 1, n))
    f = np.fft.rfftfreq(n, 1 / SR)
    F[(f < lo) | (f > hi)] = 0
    x = np.fft.irfft(F, n)
    return x / np.abs(x).max()


def boop(f0, f1, dur, d=.08):
    n = int(dur * SR)
    f = np.linspace(f0, f1, n)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, .004, d)


knock = lambda: boop(190, 110, .14, .035) + noise(.14, 200, 1500) * env(int(.14 * SR), .001, .012) * .5
pop = lambda: boop(420, 980, .09, .05)
whoosh = lambda: noise(.32, 400, 3200) * np.sin(np.linspace(0, np.pi, int(.32 * SR))) ** 2
step = lambda: boop(130, 80, .1, .03) + noise(.1, 300, 1200) * env(int(.1 * SR), .002, .015) * .35
plop = lambda: boop(260, 90, .16, .05) + noise(.16, 200, 900) * env(int(.16 * SR), .002, .03) * .5



def put(buf, x, t, g=1.):
    i = int(t * SR)
    if i >= len(buf): return
    x = x[:len(buf) - i]
    buf[i:i + len(x)] += x * g


def rd(p):
    w = wave.open(str(p))
    return np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768


def build(TL, starts, total):
    n = int(total * SR)
    V, M, S = np.zeros(n), np.zeros(n), np.zeros(n)
    who = {l['id']: l['who'] for l in json.loads((H / 'script.json').read_text())}
    lev = dict(narr=1.0, boy=.95, mom=.95, dad=1.0, gran=1.0)
    for s, (d, lines) in TL.items():
        for i, t in lines:
            put(V, rd(H / f'voice/{i}.wav'), starts[s] + t, lev[who[i]])
    # --- музыка: хитрая полька, 116 уд/мин, ре минор -> фа мажор в обнимашках
    beat = 60 / 116
    A = [(50, 57, [62, 65]), (45, 52, [61, 64]), (50, 57, [62, 65]), (45, 52, [61, 67]), (43, 50, [62, 67]), (50, 57, [62, 65]), (45, 52, [61, 64]), (50, 57, [62, 65])]
    mel = [[74, 0, 77, 76, 74, 0, 69, 0], [73, 0, 76, 74, 73, 0, 69, 0], [74, 76, 77, 79, 81, 0, 77, 0], [79, 0, 76, 0, 73, 0, 69, 0],
           [70, 0, 74, 0, 79, 77, 76, 74], [77, 0, 74, 0, 69, 0, 0, 0], [73, 74, 76, 73, 69, 0, 73, 0], [74, 0, 69, 0, 74, 0, 0, 0]]
    F = [(53, 48, [65, 69]), (46, 53, [65, 70]), (48, 55, [64, 70]), (53, 48, [65, 69])]
    fm = [[77, 0, 81, 0, 84, 0, 81, 0], [82, 0, 81, 79, 77, 0, 0, 0], [79, 0, 82, 0, 76, 0, 79, 0], [77, 0, 0, 0, 72, 0, 77, 0]]
    h0, h1 = starts['09'] - .05, starts['10']
    bar = 4 * beat
    t, k = 0., 0
    while t < total - .9:
        if t < h0 - .01:
            b, m = A[k % 8], mel[k % 8]
            end = h0
        elif t < h1 - .01:
            if t < h0 + bar * .99 and k < 1000: t, k = h0, 1000
            b, m = F[(k - 1000) % 4], fm[(k - 1000) % 4]
            end = h1
        else:
            if k >= 1000: t, k = h1, 0
            b, m = A[k % 8], mel[k % 8]
            end = total - .9
        for q in range(4):
            tq = t + q * beat
            if tq >= end: break
            put(M, tuba((b[0] if q % 2 == 0 else b[1]) - 12), tq, .55)
            for c in b[2]: put(M, pluck(c, .22), tq + beat / 2, .5)
            put(M, noise(.05, 5000, 12000) * env(int(.05 * SR), .001, .012), tq + beat / 2, .10)
        for e, p in enumerate(m):
            te = t + e * beat / 2
            if p and te < end: put(M, pluck(p, .5, .6), te, .9); (k >= 1000) and put(M, bell(p + 12, .8), te, .16)
        t += bar; k += 1
    for i, p in enumerate((62, 65, 69, 74)): put(M, pluck(p, .9), total - .85 + .0 * i, .7)
    put(M, tuba(38, .5), total - .85, .7)
    # --- шумы
    T = starts
    for i, (s, x) in enumerate(zip(list(T)[1:], list(T.values())[1:])):
        if s in ('03', '05a', '08', '10'): put(S, whoosh(), x - .16, .22)
    for x in (.35, 1.75, 3.1): put(S, whoosh(), T['01'] + x - .1, .12)
    for x in (0, .14, .28): put(S, knock(), T['03'] + x, .5)
    put(S, pop(), T['03'] + 2.35, .3)
    for i in range(3): put(S, bell((86, 90, 93)[i], .5), T['04b'] + .95 + .18 * i, .35)
    for i in range(5): put(S, step(), T['05a'] + .15 + i * .37, .4)
    put(S, plop(), T['05b'] + .68, .7)
    put(S, whoosh(), T['06b'] + 1.55, .2)
    put(S, pop(), T['06b'] + 1.95, .35)
    for i, x in enumerate((.45, .55)): put(S, plop(), T['09'] + x, .3)
    for i, m_ in enumerate((89, 93, 96, 101)): put(S, bell(m_, .9), T['09'] + .6 + i * .09, .16)
    put(S, pop(), T['10'] + .1, .3)
    # --- сведение: музыка уступает голосу
    a = np.abs(V)
    w = int(.05 * SR)
    e = np.convolve(a, np.ones(w) / w, 'same')
    g = 1 - .58 * np.clip(e / .05, 0, 1)
    w = int(.18 * SR)
    g = np.convolve(g, np.ones(w) / w, 'same')
    M *= .17 / (np.sqrt((M ** 2).mean()) + 1e-9) * .55
    x = V * 1.0 + M * g + S * .55
    d = int(.021 * SR); wet = np.zeros(n)
    for j, q in ((1, .10), (2.3, .07), (3.7, .05)):
        o = int(d * j); wet[o:] += x[:-o] * q
    x = x + wet
    x = np.tanh(x * 1.05)
    o = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    (H / 'renders').mkdir(exist_ok=True)
    with wave.open(str(H / 'renders/mix.wav'), 'wb') as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes(o.tobytes())
