"""Единая география фильма: карта 32x32 км. Степь на юге, Алтай на севере, скрытая долина внутри гор."""
import os, hashlib, numpy as np, moderngl as mgl
from scipy.ndimage import map_coordinates, gaussian_filter, spline_filter
from . import shaders as S
from .noise import fbm, erode, horizon_shadow
from .mathx import *
CACHE = os.path.join(os.path.dirname(__file__), '..', 'assets', 'cache'); os.makedirs(CACHE, exist_ok=True)
def save_npz(path, /, **d):
    """Кадры рендерятся параллельно: файл кэша появляется только целиком записанным."""
    t = f"{path}.{os.getpid()}.npz"; np.savez(t, **d); os.replace(t, path)
N, EXT = 1536, 32000.0; CELL = EXT/(N-1)
VALLEY = (-2600.0, -5600.0); SUMMIT_HINT = (900.0, -4300.0)
SNOWLINE = 1150.0

def sstep(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)

def _build():
    f = os.path.join(CACHE, 'altai2.npy')
    if os.path.exists(f): return np.load(f)
    a = np.linspace(-EXT/2, EXT/2, N); X, Z = np.meshgrid(a, a, indexing='ij')
    wx = X+900*fbm(X/5200, Z/5200, 3, seed=11); wz = Z+900*fbm(X/5200+9, Z/5200, 3, seed=12)
    fr = wz+900*fbm(X/3400, Z/9000, 3, seed=5)
    m = 0.10*sstep(-900, -2600, fr)+0.90*sstep(-1800, -7600, fr); m = np.maximum(m, 0.36*sstep(6500, 14500, np.abs(wx)+0.25*wz)); m = np.maximum(m, 0.30*sstep(9500, 15000, wz))
    r = fbm(wx/6800, wz/5600, 8, gain=0.44, seed=21, mode='ridged'); big = fbm(wx/8000, wz/8000, 3, seed=31); r2 = fbm(wx/2300, wz/2300, 5, gain=0.45, seed=25, mode='ridged')
    h = m*(120+3000*np.clip(r*0.80+r2*0.20-0.10, 0, None)**1.05*(0.72+0.55*big))
    dv = np.hypot((X-VALLEY[0])/1.45, Z-VALLEY[1]); k = sstep(1650, 620, dv+160*fbm(X/700, Z/700, 3, seed=8)); h = h*(1-k)+(430+22*fbm(X/420, Z/420, 4, seed=9))*k
    sm = np.hypot(X-SUMMIT_HINT[0], Z-SUMMIT_HINT[1]); h += 1150*np.exp(-(sm/900)**1.25)
    h += 34*fbm(X/1500, Z/1500, 4, seed=41)+7*fbm(X/260, Z/260, 3, seed=42)
    flat = sstep(1000, 250, np.hypot(X, Z)); h = h*(1-flat)+flat*(4*fbm(X/300, Z/300, 3, seed=43))
    e = erode((h/CELL).copy(), 1500000, 7)*CELL; w = 0.15+0.85*sstep(0.05, 0.4, m); h = h*(1-w)+e*w
    h = h.astype('f4'); np.save(f, h); return h

class World:
    def __init__(s):
        s.H = _build(); s.Hc = spline_filter(s.H, 3, output='f4', mode='nearest'); s.mod = []; s._vaos = None; s._att = None
        gx, gz = np.gradient(s.H, CELL); s.nrm = np.stack([-gx, np.ones_like(gx), -gz], -1); s.nrm /= np.linalg.norm(s.nrm, axis=-1, keepdims=True)
        s.curv = gaussian_filter(s.H, 3)-s.H
    def glob(s, x, z, order=1):
        return map_coordinates(s.Hc if order > 1 else s.H, [(np.asarray(x, float)+EXT/2)/CELL, (np.asarray(z, float)+EXT/2)/CELL], order=order, mode='nearest', prefilter=False)
    def summit(s):
        c = [int((SUMMIT_HINT[i]+EXT/2)/CELL) for i in (0, 1)]; w = 40; sub = s.H[c[0]-w:c[0]+w, c[1]-w:c[1]+w]; i, j = np.unravel_index(sub.argmax(), sub.shape)
        return (c[0]-w+i)*CELL-EXT/2, (c[1]-w+j)*CELL-EXT/2
    def h(s, x, z):
        """Высота ближнего рельефа (то, по чему ходят персонажи)."""
        x = np.asarray(x, float); z = np.asarray(z, float); y = s.glob(x, z, 3)
        y = y+0.55*fbm(x/38, z/38, 3, seed=61)+0.10*fbm(x/6, z/6, 2, seed=62)
        for f in s.mod: y = f(x, z, y)
        return y
    def h1(s, x, z): return float(s.h(np.array([x]), np.array([z]))[0])
    def attrs(s, x, z, y, n, curv=None):
        rk = sstep(0.80, 0.62, n[..., 1]+0.07*fbm(x/90, z/90, 3, seed=71)); sn = sstep(-450, 450, y-SNOWLINE+260*fbm(x/700, z/700, 3, seed=72))*sstep(0.52, 0.78, n[..., 1])
        return rk, sn, np.zeros_like(rk)
    def shadow_map(s, sun):
        k = hashlib.md5(np.round(sun, 3).tobytes()).hexdigest()[:10]; f = os.path.join(CACHE, f'sh_{k}.npy')
        if os.path.exists(f): return np.load(f)
        o = horizon_shadow(s.H, CELL, sun[0], max(sun[1], 0.02), sun[2], 90); np.save(f, o); return o
    def prepare(s, R, sun, focus=(0, 0), near_r=1300.0, near_n=520, data_fn=None):
        ctx = R.ctx; p = R.prog('terrain', S.TERRAIN_VS, S.TERRAIN_FS); s.sh = s.shadow_map(np.asarray(sun, float)); s.data_fn = data_fn
        a = np.linspace(-EXT/2, EXT/2, N, dtype='f4'); X, Z = np.meshgrid(a, a, indexing='ij')
        if s._att is None:
            f = os.path.join(CACHE, 'attrs.npy')
            if os.path.exists(f): s._att = np.load(f)
            else: rk, sn, dr = s.attrs(X, Z, s.H, s.nrm); s._att = np.stack([rk, sn, dr, np.clip(1-s.curv/70, .55, 1.08)], -1).astype('f4'); np.save(f, s._att)
        d2 = (X-focus[0])**2+(Z-focus[1])**2; Y = s.H.astype('f4').copy(); q = d2 < (near_r*.82)**2; Y[q] -= 60*sstep(near_r*0.82, near_r*0.55, np.sqrt(d2[q]))
        dd = s._att.copy(); dd[..., 3] *= s.sh*.92; dd = (np.clip(dd, 0, 1)*255).astype('u1')
        if s._vaos is None:
            T = 59; s.tiles = []; idx = []; off = 0; nt = (N-1)//T
            for i in range(nt):
                for j in range(nt):
                    lod = []
                    for st in (1, 2, 4, 8):
                        g = np.arange(0, T, st); g2 = np.minimum(g+st, T); I, J = np.meshgrid(g, g, indexing='ij'); I2, J2 = np.meshgrid(g2, g2, indexing='ij'); q = lambda a, b: (i*T+a)*N+(j*T+b)
                        f = np.stack([q(I, J), q(I, J2), q(I2, J2), q(I, J), q(I2, J2), q(I2, J)], -1).ravel().astype('u4'); idx.append(f); lod.append((off, len(f))); off += len(f)
                    c = np.array([(i+.5)*T*CELL-EXT/2, 0, (j+.5)*T*CELL-EXT/2]); hh = s.H[i*T:i*T+T+1, j*T:j*T+T+1]; c[1] = (hh.min()+hh.max())/2; s.tiles.append((c, np.hypot(T*CELL*0.71, (hh.max()-hh.min())/2), lod))
            s._ib = ctx.buffer(np.concatenate(idx).tobytes())
        s._vaos = ctx.vertex_array(p, [(ctx.buffer(np.concatenate([np.stack([X, Y, Z], -1).reshape(-1, 3), s.nrm.reshape(-1, 3)], 1).astype('f4').tobytes()), '3f 3f', 'in_pos', 'in_nrm'), (ctx.buffer(dd.tobytes()), '4f1', 'in_data')], s._ib); s.pz = R.prog('terrain_z', S.TERRAIN_Z_VS, S.SH_FS); s._vz = ctx.vertex_array(s.pz, [(ctx.buffer(np.stack([X, Y, Z], -1).reshape(-1, 3).astype('f4').tobytes()), '3f', 'in_pos')], s._ib)
        # ближняя сетка
        u = np.linspace(-1, 1, near_n); w = np.sign(u)*np.abs(u)**2.3*near_r; X, Z = np.meshgrid(w+focus[0], w+focus[1], indexing='ij'); Y = s.h(X, Z); s.near = (focus, near_r)
        hx = np.gradient(Y, w+focus[0], axis=0); hz = np.gradient(Y, w+focus[1], axis=1); n = np.stack([-hx, np.ones_like(hx), -hz], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
        dat = s.near_data(X, Z, Y, n); Yb = Y+0.6*sstep(near_r*0.5, near_r*0.8, np.hypot(X-focus[0], Z-focus[1]))
        vb = np.concatenate([np.stack([X, Yb, Z], -1), n, dat], -1).astype('f4').reshape(-1, 10); M = near_n
        I, J = np.meshgrid(np.arange(M-1), np.arange(M-1), indexing='ij'); q = lambda a, b: a*M+b; ib = np.stack([q(I, J), q(I, J+1), q(I+1, J+1), q(I, J), q(I+1, J+1), q(I+1, J)], -1).ravel().astype('u4')
        bv, bi = ctx.buffer(vb.tobytes()), ctx.buffer(ib.tobytes()); s.vnear = ctx.vertex_array(p, [(bv, '3f 3f 4f', 'in_pos', 'in_nrm', 'in_data')], bi); s.vnz = ctx.vertex_array(s.pz, [(bv, '3f 28x', 'in_pos')], bi)
    def near_data(s, X, Z, Y, n):
        rk, sn, dr = s.attrs(X, Z, Y, n); sh = map_coordinates(s.sh, [(X+EXT/2)/CELL, (Z+EXT/2)/CELL], order=1, mode='nearest'); d = np.stack([rk, sn, dr, sh], -1)
        if s.data_fn: d = s.data_fn(X, Z, Y, n, d)
        return np.clip(d, 0, 1.2)
    def draw(s, R):
        p = R.use(R.progs['terrain']); e = np.asarray(R.cam['eye'], float); M = R.VP
        planes = [M[3]+M[0], M[3]-M[0], M[3]+M[1], M[3]-M[1], M[3]+M[2]]
        vis = []
        for c, r, lod in s.tiles:
            c4 = np.append(c, 1)
            if any(pl@c4 < -r*np.linalg.norm(pl[:3]) for pl in planes): continue
            d = max(np.linalg.norm(c-e)-r, 0); k = 0 if d < 5200 else 1 if d < 10500 else 2 if d < 18000 else 3
            vis.append(lod[k])
        # предпроход глубины: дорогой шейдер земли считается ровно один раз на видимый пиксель
        R.setu(s.pz, uVP=R.U['uVP'], uM=np.eye(4)); f = R.fMain; f.color_mask = ((False,)*4,)*2; [s._vz.render(mgl.TRIANGLES, vertices=n, first=a) for a, n in vis]; s.vnz.render(mgl.TRIANGLES); f.color_mask = ((True,)*4,)*2; R.ctx.depth_func = '<='
        for a, n in vis: s._vaos.render(mgl.TRIANGLES, vertices=n, first=a)
        s.vnear.render(mgl.TRIANGLES); R.ctx.depth_func = '<'

class Grass:
    """Поле инстансированных травинок с волнами ветра. Плотность падает с расстоянием, ширина растёт."""
    def __init__(s, R, world, center, n=130000, r0=9.0, rmax=170.0, h=(0.30, 0.62), seed=5, mask=None, width=0.0085, strip=None):
        g = np.random.default_rng(seed); m = int(n*1.5); u = g.random(m); r = rmax*u**1.45+0.15; a = g.random(m)*2*np.pi; x = center[0]+r*np.cos(a); z = center[1]+r*np.sin(a)
        if strip: x = strip[0]+(strip[1]-strip[0])*g.random(m); z = strip[3]-(strip[3]-strip[2])*g.random(m)**1.5; r = np.abs(z-strip[3])
        y = world.h(x, z)
        e = 0.4; hx = (world.h(x+e, z)-world.h(x-e, z))/(2*e); hz = (world.h(x, z+e)-world.h(x, z-e))/(2*e); nn = np.stack([-hx, np.ones_like(hx), -hz], -1); nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
        d = world.near_data(x, z, y, nn); cl = fbm(x/2.2, z/2.2, 2, seed=seed+3); keep = (d[:, 0] < 0.42) & (d[:, 2]+0.25*g.random(m) < 0.55) & (cl+g.random(m)*0.9 > 0.05) & (d[:, 1] < 0.55)
        if mask is not None: keep &= mask(x, z)
        k = np.where(keep)[0][:n]; ht = (h[0]+(h[1]-h[0])*g.random(m))*(0.75+0.5*np.clip(cl+0.5, 0, 1)); wd = width*(1+r/9.0)*(0.7+0.6*g.random(m)); ht = ht*(1+np.clip(r-60, 0, 200)*0.0015)
        i = np.concatenate([np.stack([x, y-0.02, z], -1), np.stack([g.random(m)*6.28, ht, wd, g.random(m)], -1), d, nn], 1)[k].astype('f4'); s.n = len(k); p = R.prog('grass', S.GRASS_VS, S.GRASS_FS)
        s.va = R.ctx.vertex_array(p, [(R.ctx.buffer(np.array([-1, 0, 1, 0, -1, .45, 1, .45, 0, 1], 'f4')), '2f', 'in_v'), (R.ctx.buffer(i.tobytes()), '3f 4f 4f 3f/i', 'i_pos', 'i_par', 'i_data', 'i_nrm')]); s.p = p
    def draw(s, R): R.use(s.p); s.va.render(mgl.TRIANGLE_STRIP, instances=s.n)

def clouds(R, seed=1, cover=0.5, kind='cumulus', sun=(0.5, 0.3, 0.6), W=2048, Hh=768):
    """Запечённое небо (азимут × высота). R освещённость, G тонкие светящиеся края, A плотность."""
    sun = norm(sun); key = hashlib.md5(repr((seed, cover, kind, np.round(sun, 2).tolist(), W, Hh, 6)).encode()).hexdigest()[:10]; f = os.path.join(CACHE, f'cl_{key}.npy')
    if not os.path.exists(f):
        az = np.linspace(-np.pi, np.pi, W, endpoint=False); el = np.linspace(0, np.pi/2, Hh)**1.0; A, E = np.meshgrid(az, el)
        def dens(A, E):
            x, y, z = np.cos(E)*np.sin(A), np.sin(E), np.cos(E)*np.cos(A)
            if kind == 'streak': k = 1/(y+0.16); u, v = x*k*0.9, z*k*0.32; return fbm(u+0.5*fbm(u*0.8, v*0.8, 3, seed=seed+5), v, 6, seed=seed)*1.1+cover-0.5
            k = 1/(y+0.24); u, v = x*k*1.18+seed*3.1, z*k*1.18-seed*1.7; w = fbm(u*0.6, v*0.6, 3, seed=seed+7); d = fbm(u+0.35*w, v+0.5*w, 7, gain=0.52, seed=seed)
            b = fbm(u*1.4, v*1.9, 5, seed=seed+20, mode='billow'); s_ = {'cumulus': 0.35, 'storm': 0.25}[kind]
            return d*1.15-s_*b*0.5+cover-0.5+(0.10*np.exp(-((E-0.16)/0.10)**2) if kind == 'cumulus' else 0)
        d0 = dens(A, E); al = sstep(0.0, 0.16, d0); sa, se = np.arctan2(sun[0], sun[2]), np.arcsin(sun[1]); da = np.sin(sa-A)*(1+.35*np.cos(sa-A)); de = se-E+0.12; L = np.hypot(da*np.cos(E), de)+0.35
        lit = 0
        for q in (0.018, 0.045, 0.09): lit = lit+np.clip(0.5+(d0-dens(A+da/L*q, E+de/L*q+q*0.5))*3.2, 0, 1)
        lit = lit/3; lit = 0.62*sstep(0.40, 0.56, lit)+0.38*lit; lit = lit*(1-0.45*sstep(0.12, 0.5, d0)); edge = al*sstep(0.30, 0.04, d0)
        o = np.stack([lit, edge, d0*0+0.5, al], -1)
        np.save(f, (np.clip(o, 0, 1)*255).astype('u1'))
    o = np.load(f); t = R.ctx.texture((o.shape[1], o.shape[0]), 4, o.tobytes()); t.filter = (mgl.LINEAR, mgl.LINEAR); t.repeat_y = False; return t
