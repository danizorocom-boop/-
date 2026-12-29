"""Детерминированный шум (numba): рельеф, облака, текстуры."""
import numpy as np
from numba import njit, prange

@njit(cache=True, inline='always')
def _h(ix, iz, seed):
    n = (ix * 374761393 + iz * 668265263 + seed * 1442695040888963407) & 0x7fffffffffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0x7fffffffffffffff
    n = n ^ (n >> 16)
    return (n & 0xffffff) / 16777215.0

@njit(cache=True, inline='always')
def _gn(x, z, seed):
    fx = np.floor(x); fz = np.floor(z)
    ix = int(fx); iz = int(fz); x -= fx; z -= fz
    u = x*x*x*(x*(x*6-15)+10); v = z*z*z*(z*(z*6-15)+10)
    def_g = 6.283185307
    a = _h(ix, iz, seed)*def_g; b = _h(ix+1, iz, seed)*def_g
    c = _h(ix, iz+1, seed)*def_g; d = _h(ix+1, iz+1, seed)*def_g
    n00 = np.cos(a)*x + np.sin(a)*z
    n10 = np.cos(b)*(x-1) + np.sin(b)*z
    n01 = np.cos(c)*x + np.sin(c)*(z-1)
    n11 = np.cos(d)*(x-1) + np.sin(d)*(z-1)
    return ((n00*(1-u)+n10*u)*(1-v) + (n01*(1-u)+n11*u)*v) * 1.5

@njit(parallel=True, cache=True)
def _fbm(X, Z, octaves, lac, gain, seed, mode):
    out = np.zeros(X.size)
    x = X.ravel(); z = Z.ravel()
    for i in prange(x.size):
        a = 1.0; f = 1.0; s = 0.0; w = 1.0; norm = 0.0
        for o in range(octaves):
            n = _gn(x[i]*f + o*17.13, z[i]*f - o*9.71, seed+o)
            if mode == 1:                       # ridged
                n = 1.0 - abs(n)*1.6
                n = n*n*w
                w = min(1.0, max(0.0, n*1.8))
            elif mode == 2:                     # billow
                n = abs(n)*2-0.6
            s += n*a; norm += a
            a *= gain; f *= lac
        out[i] = s/norm
    return out

@njit(cache=True)
def _fbm_s(X, Z, octaves, lac, gain, seed, mode):
    out = np.zeros(X.size)
    x = X.ravel(); z = Z.ravel()
    for i in range(x.size):
        a = 1.0; f = 1.0; s = 0.0; w = 1.0; norm = 0.0
        for o in range(octaves):
            n = _gn(x[i]*f + o*17.13, z[i]*f - o*9.71, seed+o)
            if mode == 1:                       # ridged
                n = 1.0 - abs(n)*1.6
                n = n*n*w
                w = min(1.0, max(0.0, n*1.8))
            elif mode == 2:                     # billow
                n = abs(n)*2-0.6
            s += n*a; norm += a
            a *= gain; f *= lac
        out[i] = s/norm
    return out

def fbm(x, z, octaves=5, lac=2.0, gain=0.5, seed=1, mode='fbm'):
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    m = {'fbm': 0, 'ridged': 1, 'billow': 2}[mode]
    return (_fbm if x.size > 6000 else _fbm_s)(np.ascontiguousarray(x), np.ascontiguousarray(z), octaves, lac, gain, seed, m).reshape(x.shape)

def tile_noise(size=512, seed=3):
    """Бесшовная RGBA-текстура: R fbm, G мелкий fbm, B крупный, A белый шум."""
    rng = np.random.default_rng(seed)
    def spec(beta, lo, hi):
        f = np.fft.fftfreq(size)*size
        r = np.hypot(*np.meshgrid(f, f)); r[0, 0] = 1
        amp = r**(-beta)*((r >= lo) & (r <= hi))
        n = np.fft.ifft2(amp*np.exp(2j*np.pi*rng.random((size, size)))).real
        n = (n-n.mean())/n.std()
        return np.clip(n*0.18+0.5, 0, 1)
    return np.stack([spec(1.6, 2, 200), spec(1.3, 12, 256), spec(1.9, 1, 24), rng.random((size, size))], -1).astype('f4')

@njit(cache=True)
def erode(h, n_drops, seed, inertia=0.06, cap=5.0, dep=0.25, ero=0.28, evap=0.015, steps=70):
    """Капельная гидравлическая эрозия: превращает шум в правдоподобные горы."""
    np.random.seed(seed)
    N = h.shape[0]; M = h.shape[1]
    for d in range(n_drops):
        x = np.random.random()*(N-3)+1; y = np.random.random()*(M-3)+1
        dx = 0.0; dy = 0.0; v = 1.0; w = 1.0; s = 0.0
        for k in range(steps):
            i = int(x); j = int(y); u = x-i; t = y-j
            a = h[i, j]; b = h[i+1, j]; c = h[i, j+1]; e = h[i+1, j+1]
            gx = (b-a)*(1-t)+(e-c)*t; gy = (c-a)*(1-u)+(e-b)*u
            hh = a*(1-u)*(1-t)+b*u*(1-t)+c*(1-u)*t+e*u*t
            dx = dx*inertia-gx*(1-inertia); dy = dy*inertia-gy*(1-inertia)
            L = np.sqrt(dx*dx+dy*dy)
            if L < 1e-9: break
            dx /= L; dy /= L
            x += dx; y += dy
            if x < 1 or y < 1 or x >= N-2 or y >= M-2: break
            i2 = int(x); j2 = int(y); u2 = x-i2; t2 = y-j2
            nh = (h[i2, j2]*(1-u2)*(1-t2)+h[i2+1, j2]*u2*(1-t2)+h[i2, j2+1]*(1-u2)*t2+h[i2+1, j2+1]*u2*t2)
            dh = nh-hh
            c_ = max(-dh, 0.002)*v*w*cap
            if s > c_ or dh > 0:
                q = min(dh, s) if dh > 0 else (s-c_)*dep
                s -= q
            else:
                q = -min((c_-s)*ero, -dh)
                s -= q
            h[i, j] += q*(1-u)*(1-t); h[i+1, j] += q*u*(1-t); h[i, j+1] += q*(1-u)*t; h[i+1, j+1] += q*u*t
            v = np.sqrt(max(0.0, v*v-dh*4)); w *= 1-evap
    return h

@njit(parallel=True, cache=True)
def horizon_shadow(h, cell, sx, sy, sz, steps):
    """Запечённая тень от солнца по карте высот (мягкая). sx,sz — направление на солнце в осях карты."""
    N, M = h.shape; out = np.ones((N, M), np.float32)
    L = np.sqrt(sx*sx+sz*sz)+1e-6; dx = sx/L; dz = sz/L; slope = sy/L
    for i in prange(N):
        for j in range(M):
            occ = 1.0; st = 1.5; dist = st
            for k in range(steps):
                x = i+dx*dist; y = j+dz*dist
                if x < 0 or y < 0 or x >= N-1 or y >= M-1: break
                a = int(x); b = int(y); u = x-a; t = y-b
                hh = h[a, b]*(1-u)*(1-t)+h[a+1, b]*u*(1-t)+h[a, b+1]*(1-u)*t+h[a+1, b+1]*u*t
                clear = (h[i, j]+slope*dist*cell-hh)/(dist*cell)
                occ = min(occ, clear*14+0.5)
                dist += st; st *= 1.05
                if occ <= 0: occ = 0.0; break
            out[i, j] = min(1.0, max(0.0, occ))
    return out

def macro(n=2048):
    """Неповторяющаяся карта вариаций на весь мир 32x32 км: R 3км, G 600м, B 140м, A 45м."""
    import os
    f = os.path.join(os.path.dirname(__file__), '..', 'assets', 'cache', 'macro.npy')
    if os.path.exists(f): return np.load(f)
    a = np.linspace(-16000, 16000, n); X, Z = np.meshgrid(a, a, indexing='xy'); o = []
    for L, k in ((3000, 3), (600, 4), (140, 3), (45, 2)):
        v = fbm(X/L, Z/L, k, seed=int(L)); o.append(np.clip(0.5+0.9*v, 0, 1))
    m = (np.stack(o, -1)*255).astype('u1'); np.save(f, m); return m
