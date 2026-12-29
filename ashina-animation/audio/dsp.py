"""Базовый синтез и обработка (numpy/scipy), 48 кГц, стерео float32."""
import numpy as np, subprocess
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve, lfilter
SR = 48000
def N(d): return int(round(d*SR))
def tt(d): return np.arange(N(d))/SR
def st(x, pan=0.): a = (pan+1)*np.pi/4; return np.stack([x*np.cos(a), x*np.sin(a)], -1)*1.0 if x.ndim == 1 else x
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, min(hi, SR*.49)], 'band', fs=SR, output='sos'), x, axis=0)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x, axis=0)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x, axis=0)
def peak(x, f, db, q=1.):
    A = 10**(db/40); w = 2*np.pi*f/SR; al = np.sin(w)/2/q; b = [1+al*A, -2*np.cos(w), 1-al*A]; a = [1+al/A, -2*np.cos(w), 1-al/A]; return lfilter(np.array(b)/a[0], np.array(a)/a[0], x, axis=0)
def env(t, pts): p = np.asarray(pts, float); return np.interp(t, p[:, 0], p[:, 1])
def fade(x, a=.01, b=.01):
    x = np.array(x, dtype='f4'); na, nb = min(N(a), len(x)), min(N(b), len(x)); s = (slice(None),)+(None,)*(x.ndim-1)
    if na: x[:na] *= (.5-.5*np.cos(np.linspace(0, np.pi, na)))[s]
    if nb: x[-nb:] *= (.5+.5*np.cos(np.linspace(0, np.pi, nb)))[s]
    return x
def noise(d, seed=0, color=0.):
    r = np.random.default_rng(seed); n = N(d); X = np.fft.rfft(r.standard_normal(n)); f = np.fft.rfftfreq(n, 1/SR); f[0] = f[1] if n > 1 else 1; x = np.fft.irfft(X*f**(-color/2), n); return (x/(x.std()+1e-9)).astype('f4')
def smooth_rand(d, rate, seed=0, lo=0., hi=1.):
    """Плавная случайная кривая (порывы, дрейф)."""
    r = np.random.default_rng(seed); k = max(4, int(d*rate)+4); p = r.random(k); t = tt(d)*rate; i = np.minimum(t.astype(int), k-2); u = t-i; u = u*u*(3-2*u); return lo+(hi-lo)*(p[i]*(1-u)+p[i+1]*u)
def ir(rt=2.8, seed=1, pre=.02, dark=4200, size=1.):
    """Импульс зала: плотный шумовой хвост с частотно-зависимым затуханием + ранние отражения."""
    d = rt*1.25; t = tt(d); r = np.random.default_rng(seed); o = np.zeros((N(pre)+len(t), 2))
    for c in (0, 1):
        x = r.standard_normal(len(t)); y = 0
        for lo, hi, k in ((60, 250, 1.10), (250, 1000, 1.), (1000, 4000, .72), (4000, 12000, .38)): y = y+bp(x, lo, hi)*np.exp(-6.91*t/(rt*k))*(1. if lo < 4000 else dark/9000)
        y *= 1-np.exp(-t/.012); o[N(pre):, c] = y
        for q in range(9): j = N(.008+.085*size*r.random()**1.3); o[j, c] += (.9*np.exp(-q*.12))*r.choice([-1, 1])*3
    return (o/np.sqrt((o**2).sum(0).mean())).astype('f4')
_ir = {}
def reverb(x, rt=2.8, wet=.25, dry=1., **k):
    q = (rt, tuple(sorted(k.items()))); h = _ir.setdefault(q, ir(rt, **k)); x = st(x) if x.ndim == 1 else x; y = np.stack([fftconvolve(x[:, c], h[:, c]) for c in (0, 1)], -1); y *= wet; y[:len(x)] += x*dry; return y.astype('f4')
def comp(x, thr=-20., ratio=3., att=.008, rel=.18, makeup=0.):
    m = np.abs(x).max(-1) if x.ndim > 1 else np.abs(x); k = 48; e = np.maximum.reduceat(m, np.arange(0, len(m), k)); a, r = np.exp(-k/SR/att), np.exp(-k/SR/rel); g = np.empty(len(e)); s = 0.
    for i, v in enumerate(e): s = a*s+(1-a)*v if v > s else r*s+(1-r)*v; g[i] = s
    db = 20*np.log10(g+1e-7); gr = np.minimum(0, (thr-db)*(1-1/ratio))+makeup; G = 10**(np.interp(np.arange(len(m)), np.arange(len(e))*k, gr)/20); return x*(G[:, None] if x.ndim > 1 else G)
class Bus:
    """Дорожка фильма: кладём звуки по абсолютному времени."""
    def __init__(s, dur, tail=6.): s.x = np.zeros((N(dur+tail), 2), 'f4'); s.dur = dur
    def add(s, x, t, g=1., pan=0.):
        x = st(np.asarray(x, 'f4'), pan) if np.ndim(x) == 1 else x; i = N(t)
        if i < 0: x = x[-i:]; i = 0
        n = min(len(x), len(s.x)-i)
        if n > 0: s.x[i:i+n] += x[:n]*g
def load(path, sr=SR, ch=2):
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', str(ch), '-ar', str(sr), '-'], capture_output=True, check=True).stdout; x = np.frombuffer(b, 'f4').copy(); return x.reshape(-1, ch) if ch > 1 else x
def save(path, x): import soundfile as sf; sf.write(path, np.clip(x, -1, 1), SR, subtype='PCM_24')
def lufs(x):
    """Интегральная громкость BS.1770 (K-взвешивание, двойной гейт)."""
    x = st(x) if x.ndim == 1 else x; w = 2*np.pi*1681.97/SR; A = 10**(3.99984/40); q = .70717; al = np.sin(w)/2/q; c = np.cos(w); b = np.array([A*((A+1)+(A-1)*c+2*np.sqrt(A)*al), -2*A*((A-1)+(A+1)*c), A*((A+1)+(A-1)*c-2*np.sqrt(A)*al)]); a = np.array([(A+1)-(A-1)*c+2*np.sqrt(A)*al, 2*((A-1)-(A+1)*c), (A+1)-(A-1)*c-2*np.sqrt(A)*al]); y = lfilter(b/a[0], a/a[0], x, axis=0); y = hp(y, 38.1); p = np.add.reduceat((y**2).sum(-1), np.arange(0, len(y), N(.1)))[:-1]/N(.1); m = np.convolve(p, np.ones(4)/4, 'valid') if len(p) > 4 else p; L = -.691+10*np.log10(m+1e-12); g = m[L > -70]
    if not len(g): return -70.
    r = -.691+10*np.log10(g.mean())-10; g = m[(L > -70) & (L > r)]; return float(-.691+10*np.log10(g.mean()))
