"""Реквизит: юрты, лиственницы, скалы, пещера, костёр, стяг, наковальня, частицы, ткани (Верле)."""
import os, numpy as np, moderngl as mgl
from . import shaders as S
from .noise import fbm
from .mathx import *
from .world import CACHE, sstep, save_npz

class MeshB:
    """Сборщик простых сеток: вершины с цветом."""
    def __init__(s): s.v, s.n, s.c, s.f = [], [], [], []; s.k = 0
    def add(s, v, f, col, n=None, ao=1.0):
        v = np.asarray(v, float); f = np.asarray(f, int).reshape(-1, 3)
        if n is None:
            n = np.zeros_like(v); q = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]])
            for i in range(3): np.add.at(n, f[:, i], q)
            n /= np.linalg.norm(n, axis=1, keepdims=True)+1e-9
        c = np.broadcast_to(np.asarray(col, float), (len(v), 3)); a = np.broadcast_to(ao, len(v)); s.v.append(v); s.n.append(n); s.c.append(np.concatenate([c, np.minimum(a, .999)[:, None]], 1)); s.f.append(f+s.k); s.k += len(v); return s
    def tube(s, pts, r, col, seg=8, cap=True, sq=(1, 1), ao=1.0):
        pts = np.asarray(pts, float); r = np.broadcast_to(r, len(pts)); a = np.linspace(0, 2*np.pi, seg, endpoint=False); V = []; N = []
        for i, p in enumerate(pts):
            t = norm(pts[min(i+1, len(pts)-1)]-pts[max(i-1, 0)]); u = norm(np.cross(t, (0, 0, 1) if abs(t[2]) < .9 else (1, 0, 0))); w = np.cross(t, u); d = np.cos(a)[:, None]*u*sq[0]+np.sin(a)[:, None]*w*sq[1]; V.append(p+d*r[i]); N.append(d)
        V = np.concatenate(V); N = np.concatenate(N); f = []; m = len(pts)
        for i in range(m-1):
            for j in range(seg): a0, b0 = i*seg+j, i*seg+(j+1) % seg; f += [[a0, b0, b0+seg], [a0, b0+seg, a0+seg]]
        if cap:
            for i, o in ((0, 1), (m-1, 0)): c = len(V); V = np.vstack([V, pts[i]]); N = np.vstack([N, norm(pts[i]-pts[1 if i == 0 else -2])]); f += [[c, i*seg+(j+o) % seg, i*seg+(j+1-o) % seg] for j in range(seg)]
        return s.add(V, f, col, N, ao=ao if np.ndim(ao) == 0 else 1.0)
    def lathe(s, prof, col, seg=28, wob=0., seed=0):
        prof = np.asarray(prof, float); a = np.linspace(0, 2*np.pi, seg+1); V = np.stack([np.outer(prof[:, 0], np.cos(a)), np.outer(prof[:, 1], np.ones(seg+1)), np.outer(prof[:, 0], np.sin(a))], -1).reshape(-1, 3)
        if wob: V[:, [0, 2]] *= (1+wob*fbm(V[:, 0]*1.1+seed, V[:, 2]*1.1+V[:, 1]*.8, 3, seed=seed+3))[:, None]
        m = seg+1; f = [];
        for i in range(len(prof)-1):
            for j in range(seg): q = i*m+j; f += [[q, q+m, q+m+1], [q, q+m+1, q+1]]
        c = np.repeat(np.asarray(col, float).reshape(-1, 3), m if np.ndim(col) == 2 else len(V), axis=0) if np.ndim(col) == 2 else col; return s.add(V, f, c)
    def box(s, c, h, col, R=None):
        q = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)*h; R = np.eye(3) if R is None else R
        for ax in range(3):
            for sg in (-1, 1): i = [k for k in range(8) if q[k, ax]*sg > 0]; v = q[i]; n = np.zeros(3); n[ax] = sg; e = np.cross(v[1]-v[0], v[2]-v[0]); f = [[0, 1, 2], [1, 3, 2]] if e@n > 0 else [[0, 2, 1], [1, 2, 3]]; s.add(v@R.T+c, f, col, np.tile(R@n, (4, 1)))
        return s
    def arrays(s): return np.concatenate([np.concatenate(s.v), np.concatenate(s.n), np.concatenate(s.c)], 1).astype('f4'), np.concatenate(s.f).astype('u4')

class Prop:
    """Инстансированный объект. items: (x,y,z,yaw,scale[,scaleY])"""
    def __init__(s, R, mesh, items=((0, 0, 0, 0, 1),), var=.25, sway=0., snow=0., idn=0., surf='', func='', name='prop', cast=True, emi=(0, 0, 0)):
        v, f = mesh.arrays() if isinstance(mesh, MeshB) else mesh; c = R.ctx; s.R = R; s.var, s.snow, s.idn, s.cast, s.emi = var, snow, idn, cast, emi; s.M = np.eye(4)
        s.p = R.prog(name, S.PROP_VS, S.PROP_FS.replace('//PFUNC//', func).replace('//PSURF//', surf)); s.sp = R.prog('shprop', S.SH_PROP_VS, S.SH_FS); s.vb, s.ib = c.buffer(v.tobytes()), c.buffer(f.tobytes()); s.sway = sway; s.set(items)
    def set(s, items):
        rng = np.random.default_rng(3); a = np.array([[*i[:5], i[5] if len(i) > 5 else i[4]] for i in items], float).reshape(-1, 6); s.n = len(a); d = np.concatenate([a[:, :4], a[:, 4:6], rng.random((s.n, 1)), np.full((s.n, 1), s.sway)], 1).astype('f4'); b = s.R.ctx.buffer(d.tobytes())
        s.va = s.R.ctx.vertex_array(s.p, [(s.vb, '3f 3f 4f', 'in_pos', 'in_nrm', 'in_col'), (b, '4f 4f/i', 'i_t', 'i_s')], s.ib); s.vs = s.R.ctx.vertex_array(s.sp, [(s.vb, '3f 28x', 'in_pos'), (b, '4f 4f/i', 'i_t', 'i_s')], s.ib)
    def shadow(s):
        if s.cast and s.n: s.R.setu(s.sp, uShVP=s.R.U['uShVP'], uM=s.M); s.vs.render(mgl.TRIANGLES, instances=s.n)
    def draw(s, **kw):
        if s.n: s.R.use(s.p, uM=s.M, uVar=s.var, uSnowCap=s.snow, uId=s.idn, uEmi=s.emi, **kw); s.va.render(mgl.TRIANGLES, instances=s.n)

def yurt(col=(.62, .56, .46), seed=0):
    m = MeshB(); c = np.array(col); rope = (.24, .17, .11); r = 2.7
    m.lathe([(r, 0), (r*1.01, .5), (r*1.0, 1.0), (r*.985, 1.55), (r*.95, 1.64)], [c*.72, c*.95, c, c*1.02, c*.9], 36, .025, seed); m.lathe([(r*1.03, 1.52), (r*.80, 2.05), (r*.52, 2.50), (r*.27, 2.78), (r*.20, 2.84)], [c*.9, c*1.05, c*1.0, c*.85, c*.55], 36, .03, seed+1); m.lathe([(r*.235, 2.78), (r*.235, 2.92), (r*.18, 2.96), (r*.02, 2.90)], [(.16, .11, .08)]*4, 20)
    for y, q in ((.55, 1.022), (1.12, 1.018)): m.lathe([(r*q, y-.035), (r*q+.03, y), (r*q, y+.035)], [rope]*3, 36)
    for k in range(9): a = k/9*2*np.pi; m.tube([(np.cos(a)*r*.24, 2.84, np.sin(a)*r*.24), (np.cos(a+.18)*r*.70, 2.28, np.sin(a+.18)*r*.70), (np.cos(a)*r*1.04, 1.50, np.sin(a)*r*1.04), (np.cos(a)*r*1.03, .55, np.sin(a)*r*1.03)], .022, rope, 5)
    m.box((0, .78, r*.99), (.48, .80, .06), (.33, .12, .08)); m.box((0, .78, r*1.012), (.36, .68, .05), (.12, .08, .06))
    for x in (-.52, .52): m.box((x, .80, r*1.0), (.06, .84, .09), (.42, .27, .13))
    m.box((0, 1.62, r*.99), (.60, .07, .10), (.42, .27, .13)); return m
def yurt_ruin(seed=0):
    rng = np.random.default_rng(seed); m = MeshB(); ch = (.085, .072, .068); r = 2.6
    for k in range(22):
        a = k/22*2*np.pi; 
        if rng.random() < .22: continue
        h = 1.2+rng.random()*.5; m.tube([(np.cos(a)*r, 0, np.sin(a)*r), (np.cos(a)*r*.99, h, np.sin(a)*r*.99)], .035, ch, 5)
        if rng.random() < .62: q = .35+rng.random()*.6; m.tube([(np.cos(a)*r, h, np.sin(a)*r), (np.cos(a)*r*(1-q*.75), h+q*1.25-rng.random()*.35, np.sin(a)*r*(1-q*.75))], (.03, .018), ch, 5)
    m.lathe([(r*1.01, 0), (r*1.02, .22), (r*.99, .42)], [(.10, .085, .075)]*3, 40, .10, seed); a = np.linspace(.3, 2.2, 12); V = np.concatenate([np.stack([np.cos(a)*r*1.02, a*0+.1, np.sin(a)*r*1.02], -1), np.stack([np.cos(a)*r*(1.0-.1*rng.random(12)), .75+.75*rng.random(12), np.sin(a)*r], -1)]); f = [];
    for i in range(11): f += [[i, i+1, i+13], [i, i+13, i+12]]
    m.add(V, f, (.20, .17, .15)); return m
def larch(seed=0, col=(.16, .24, .10), dead=False):
    rng = np.random.default_rng(seed); rg2 = np.random.default_rng(seed+99); m = MeshB(); H = 9.0; b = (.20, .145, .115); bend = rng.normal(0, .25, 2); ax = lambda t: np.array([bend[0]*t*t, H*t, bend[1]*t*t]); m.tube([ax(t) for t in np.linspace(-.03, 1, 9)], np.linspace(.21, .02, 9)*np.r_[1.35, np.ones(8)], b, 8)
    c = np.array(col)
    for i in range(46):
        t = .20+.78*(i/46)**.92; a = i*2.4+rng.random()*.6; L = (1-t)**.80*2.35*(.75+.5*rng.random())+.22; p = ax(t); d = np.array([np.cos(a), -.22+.28*t, np.sin(a)]); q = p+d*L; m.tube([p, p+d*L*.55+[0, .02, 0], q], (.035*(1-t)+.01, .02*(1-t)+.006, .004), b, 4, cap=False)
        bare = dead          # голая ветка той же формы: кроны совпадают в любое время года
        s = np.cross(norm(d), (0, 1, 0)); n = 8
        for k in range(n):
            u = .25+.80*k/(n-1); w = L*.30*(1.12-u*.72)+.09; ax_ = 1 if k % 2 else -1; o = p+d*L*u+s*ax_*w*.55; j = rng.normal(0, .07, 3); v = [o-s*w+j+[0, -.16*w, 0], o+d*w*.95+j+[0, -.10, 0], o+s*w+j+[0, -.16*w, 0], o-d*w*.45+j+[0, .14, 0], o+[0, .20*w+.06, 0]+j*.5]; nn = [norm(np.array(x)-(p+[0, -.6, 0])+[0, .5, 0]) for x in v]; shade = .72+.5*u*rng.random()+.18*t; bare or m.add(v, [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [0, 2, 1], [0, 3, 2]], c*shade, np.array(nn), ao=.55+.45*u)
    return m
def rock(seed=0, col=(.36, .34, .35), flat=.72, n=26):
    a = np.linspace(0, np.pi, n); b = np.linspace(0, 2*np.pi, n*2, endpoint=False); A, Bb = np.meshgrid(a, b, indexing='ij'); d = np.stack([np.sin(A)*np.cos(Bb), np.cos(A), np.sin(A)*np.sin(Bb)], -1); rng = np.random.default_rng(seed); r = np.ones(A.shape)
    for _ in range(16): k = norm(rng.normal(size=3)); c = .62+.32*rng.random(); q = d@k; r = np.minimum(r, np.where(q > .05, c/np.maximum(q, .05), 9))
    r = r*(1+.05*fbm(d[..., 0]*3+seed, d[..., 1]*3+d[..., 2]*2, 4, seed=seed)); V = d*r[..., None]*[1, flat, 1]; m2 = n*2; f = []
    for i in range(n-1):
        for j in range(m2): q, w = i*m2+j, i*m2+(j+1) % m2; f += [[q, w, w+m2], [q, w+m2, q+m2]]
    V = V.reshape(-1, 3); t = MeshB(); c = np.array(col)*(1+.22*fbm(V[:, 0]*2, V[:, 1]*5+V[:, 2], 3, seed=seed))[:, None]; f = np.array(f); cr = np.cross(V[f[:, 1]]-V[f[:, 0]], V[f[:, 2]]-V[f[:, 0]]); fl = (cr*V[f[:, 0]]).sum(1) < 0; f[fl] = f[fl][:, ::-1]; return t.add(V, f, c)
def clip_mesh(V, f, g):
    """Отрезает часть сетки, где g<0, ровно по изолинии."""
    V = list(V); o = f[(g[f] > 0).all(1)].tolist(); mem = {}
    def cut(a, b):
        k = (min(a, b), max(a, b))
        if k not in mem: u = g[k[0]]/(g[k[0]]-g[k[1]]); mem[k] = len(V); V.append(V[k[0]]*(1-u)+V[k[1]]*u)
        return mem[k]
    for t in f[((g[f] > 0).any(1)) & ((g[f] <= 0).any(1))]:
        P = []
        for i in range(3):
            a, b = t[i], t[(i+1) % 3]
            if g[a] > 0: P.append(a)
            if (g[a] > 0) != (g[b] > 0): P.append(cut(a, b))
        o += [[P[0], P[i], P[i+1]] for i in range(1, len(P)-1)]
    return np.array(V), np.array(o)
def cave(seed=4):
    """Пещера: купол с рельефом, вход на +Z, пол y=0. Внутренняя поверхность."""
    n, k = 150, 280; a = np.linspace(.0, np.pi*.53, n); b = np.linspace(0, 2*np.pi, k, endpoint=False); A, Bb = np.meshgrid(a, b, indexing='ij'); d = np.stack([np.sin(A)*np.sin(Bb), np.cos(A), np.sin(A)*np.cos(Bb)], -1); th = np.angle(np.exp(1j*Bb))
    r = 1+.20*fbm(d[..., 0]*2.0+seed, d[..., 2]*2.0+d[..., 1]*1.7, 5, seed=seed)-.16*np.abs(fbm(Bb*3.2, A*1.6, 5, seed=seed+3, mode='ridged'))+.035*fbm(d[..., 0]*11, d[..., 2]*11+d[..., 1]*9, 3, seed=seed+9); V = d*r[..., None]*[9.5, 7.4, 11.5]
    f = []; gate = (np.abs(th)/.36)**2+(np.clip(np.pi/2-A, 0, 9)/.62)**2-1-.25*fbm(np.sin(Bb)*9, A*6, 3, seed=9)
    ii = np.arange(n*k).reshape(n, k); a0, b0 = ii[:-1], np.roll(ii, -1, 1)[:-1]; a1, b1 = ii[1:], np.roll(ii, -1, 1)[1:]; f = np.stack([a0, b1, b0, a0, a1, b1], -1).reshape(-1, 3)
    V, f = clip_mesh(V.reshape(-1, 3), f, gate.ravel()); m = MeshB(); c = np.array([.30, .265, .25])*(1+.35*fbm(V[:, 0]*.5, V[:, 1]*1.4+V[:, 2]*.4, 4, seed=5))[:, None]; m.add(V, f, c)
    if (np.cross(V[f[:, 1]]-V[f[:, 0]], V[f[:, 2]]-V[f[:, 0]])*V[f[:, 0]]).sum(1).mean() > 0: m.f[-1] = m.f[-1][:, ::-1]; m.n[-1] = -m.n[-1]
    # внешний тоннель входа
    rng = np.random.default_rng(3)
    x = np.linspace(-1, 1, 70); X, Z = np.meshgrid(x*13, x*14, indexing='ij'); Y = .10*fbm(X/1.6, Z/1.6, 4, seed=14)+.8*sstep(7.6, 10.5, np.hypot(X, Z*.86))*(Z < 7); q = np.arange(4900).reshape(70, 70); f = np.stack([q[:-1, :-1], q[:-1, 1:], q[1:, 1:], q[:-1, :-1], q[1:, 1:], q[1:, :-1]], -1).reshape(-1, 3); m.add(np.stack([X, Y, Z], -1).reshape(-1, 3), f, np.array([.27, .23, .20])*(1+.3*fbm(X.ravel()*.7, Z.ravel()*.7, 3, seed=2))[:, None]); return m
def cliff(H=6.4, seed=5, hw=3.25, hh=3.95, ledge=-1.5, col=(.27, .245, .24)):
    """Скальная стена с проёмом входа и уступом сверху. Единая поверхность: ничего не висит в воздухе. → (сетка, точка уступа)."""
    u = np.linspace(-27, 27, 330); s = np.concatenate([np.linspace(0, H+3, 120), np.linspace(H+3.2, H+20, 46)]); th = np.pi/2*(1-sstep(H-.6, H+1.5, s))+.10; ds = np.diff(s, prepend=0); y0 = -1.+np.cumsum(np.sin(th)*ds); z0 = -np.cumsum(np.cos(th)*ds); U, S_ = np.meshgrid(u, s, indexing='ij'); Y = np.broadcast_to(y0, U.shape).copy(); Z = np.broadcast_to(z0, U.shape).copy(); T = np.broadcast_to(th, U.shape)
    top = sstep(H-.2, H+1.2, S_); led = np.exp(-(((U-ledge)/1.7)**2)**2)*sstep(H-1.4, H+.2, S_)*(S_ < H+5); D = .95*fbm(U/5.5+seed, S_/6.5, 4, seed=seed)+.55*fbm(U/1.9, S_/4.2, 4, seed=seed+1, mode='ridged')-.35*np.abs(fbm(U/2.6+S_/9, S_/3.1, 3, seed=seed+2)); D = D*(1-.75*top)*(1-led)+.55*led
    rise = 2.6*sstep(3.5, 13, np.abs(U-ledge))*(.7+.6*fbm(U/6, S_*0+.3, 3, seed=seed+3)); Y = Y+np.cos(T)*D+rise*sstep(1.5, H, S_); Z = Z+np.sin(T)*D+np.minimum(.020*U**2, 9)
    g = (np.abs(U)/hw)**2.4+(np.maximum(Y, 0)/hh)**2.4; g = g-.20*fbm(U*.9, Y*.9, 3, seed=seed+6); Z -= 1.9*sstep(1.75, .95, g)*(Y < hh+2)
    V = np.stack([U, Y, Z], -1).reshape(-1, 3); n, k = U.shape; q = np.arange(n*k).reshape(n, k); f = np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, :-1], q[1:, 1:], q[:-1, 1:]], -1).reshape(-1, 3); V, f = clip_mesh(V, f, (g-1).ravel()); c = np.array(col)*(1+.30*fbm(V[:, 0]*.5, V[:, 1]*1.7+V[:, 0]*.12, 4, seed=seed+9))[:, None]; m = MeshB(); m.add(V, f, c)
    if np.cross(V[f[:, 1]]-V[f[:, 0]], V[f[:, 2]]-V[f[:, 0]])[:, 1:].sum(1).mean() < 0: m.f[-1] = m.f[-1][:, ::-1]; m.n[-1] = -m.n[-1]
    i, j = np.argmin(abs(u-ledge)), np.argmin(abs(s-(H+1.75))); return m, (float(U[i, j]), float(Y[i, j]), float(Z[i, j]))
def firewood():
    m = MeshB(); rng = np.random.default_rng(2)
    for i in range(9): a = i/9*6.28; m.tube([(np.cos(a)*.42, .03, np.sin(a)*.42), (np.cos(a+.3)*.05, .26, np.sin(a+.3)*.05)], (.05, .038), (.15, .10, .075), 7)
    for i in range(13): a = i/13*6.28; V, f = rock(i, (.27, .26, .27), .7, 9).arrays(); m.add(V[:, :3]*.13+[np.cos(a)*.62, .03, np.sin(a)*.62], f, V[:, 6:9], V[:, 3:6])
    return m
def wolf_finial(gold=(.86, .58, .16)):
    """Навершие стяга: золотая волчья голова (исторический символ тюрков)."""
    f = os.path.join(CACHE, 'finial_v2.npz')
    if not os.path.exists(f):
        from .sdf import Model
        m = Model(['h']); c, e = m.cap, m.ell; e('h', (0, .10, 0), (.10, .09, .12), k=.04); c('h', (0, .08, .08), (0, .06, .24), .058, .036, .05); c('h', (0, .015, .07), (0, .0, .21), .035, .022, .012, 'jaw'); c('h', (0, -.02, -.03), (0, -.16, -.04), .075, .035, .04)
        for x in (1, -1): c('h', (x*.06, .15, -.03), (x*.085, .27, -.06), .040, .008, .015, sc=(1, 1, .5)); e('h', (x*.05, .115, .085), (.016, .012, .022), k=0, cut=True); e('h', (x*.07, .06, .02), (.045, .06, .07), k=.03)
        save_npz(f, **m.mesh(.006, kg=.004))
    d = np.load(f); m = MeshB(); return m.add(d['v'], d['f'], gold, d['n'])
def anvil():
    m = MeshB(); st = (.20, .20, .22); m.lathe([(.34, 0), (.33, .5), (.31, .52), (0, .52)], [(.24, .165, .115), (.27, .185, .13), (.36, .26, .18), (.36, .26, .18)], 18, .05); m.box((0, .56, 0), (.13, .05, .11), st); m.box((0, .64, 0), (.08, .05, .07), st); m.box((0, .73, 0), (.20, .055, .095), st); m.tube([(.18, .735, 0), (.40, .755, 0)], (.055, .008), st, 10); return m
def hammer(): m = MeshB(); m.tube([(0, 0, 0), (0, .42, 0)], .017, (.36, .24, .14), 8); m.box((0, .42, .0), (.045, .045, .085), (.19, .19, .21)); return m
def blade(): m = MeshB(); m.box((0, 0, 0), (.030, .008, .30), (.9, .35, .10)); return m
def pole(H=4.2): m = MeshB(); m.tube([(0, 0, 0), (0, H, 0)], (.032, .024), (.33, .22, .13), 8); return m
def horse_toy():
    m = MeshB(); w = (.52, .34, .19); m.tube([(0, .055, -.05), (0, .058, .035)], .022, w, 10); m.tube([(0, .06, .035), (0, .105, .062)], (.017, .012), w, 8); m.tube([(0, .108, .058), (0, .088, .092)], (.013, .008), w, 8)
    for x in (-.012, .012):
        for z in (-.042, .03): m.tube([(x, .05, z), (x*1.2, 0, z*1.05)], (.009, .007), w, 6)
    m.tube([(0, .062, -.055), (0, .03, -.075)], (.006, .004), (.2, .1, .07), 6)
    for x in (-.007, .007): m.tube([(x, .114, .055), (x*1.3, .130, .050)], (.005, .002), w, 5)        # уши
    m.tube([(0, .112, .050), (0, .072, .022)], (.0085, .0065), (.24, .13, .08), 6); return m
def cauldron():
    m = MeshB(); k = (.13, .12, .13); m.lathe([(.02, .30), (.20, .33), (.31, .46), (.33, .62), (.35, .64), (.31, .64), (.29, .58), (.0, .56)], [k]*6+[(.30, .20, .12)]*2, 24)
    for i in range(3): a = i*2.09; m.tube([(np.cos(a)*.62, 0, np.sin(a)*.62), (0, 1.35, 0)], (.024, .018), (.25, .17, .11), 6)
    m.tube([(0, 1.3, 0), (0, .66, 0)], .008, k, 5); return m
def sheep():
    m = MeshB(); w = (.66, .62, .55); 
    V, f = rock(7, w, .82, 16).arrays(); m.add(V[:, :3]*[.24, .28, .40]+[0, .50, 0], f, w, V[:, 3:6]); m.tube([(0, .60, .34), (0, .68, .50), (0, .56, .62)], (.10, .085, .045), (.18, .14, .12), 9)
    for x in (-.11, .11):
        for z in (-.22, .22): m.tube([(x, .35, z), (x, 0, z)], (.04, .025), (.18, .14, .12), 6)
    return m
def bundle(seed=0, body=True):
    """Спелёнатый младенец: лежит на спине, голова к +Z, лицо вверх и чуть к ногам."""
    m = MeshB(); rng = np.random.default_rng(seed); c = np.array([(.36, .30, .22), (.25, .17, .12), (.42, .37, .29), (.22, .21, .21), (.29, .23, .16)][seed % 5]); band = c*.62; sk = np.array((.50, .385, .315))
    n, k = 34, 26; u = np.linspace(0, 1, n); b = np.linspace(0, 2*np.pi, k, endpoint=False); rad = .118*np.clip(np.sin(np.pi*np.clip(u*.80+.10, 0, 1))**.55, .05, 1)*(1-.22*(1-u))*np.clip(np.sqrt(u*9), 0, 1)*np.clip(np.sqrt((1-u)*14), 0, 1); Uu, Bb = np.meshgrid(u, b, indexing='ij'); wr = 1+.016*np.sin(Uu*23+Bb*1.5+seed)+.045*fbm(Uu*5+seed, np.cos(Bb)*2+3, 3, seed=seed+5); X = np.cos(Bb)*rad[:, None]*wr*1.06; Y = np.sin(Bb)*rad[:, None]*wr*.92+.105; Z = -.30+.46*Uu; q = np.arange(n*k).reshape(n, k); q2 = np.roll(q, -1, 1); f = np.stack([q[:-1], q2[1:], q2[:-1], q[:-1], q[1:], q2[1:]], -1).reshape(-1, 3); st = (np.abs((Uu*2.2+Bb/np.pi*.5) % 1-.5) < .022)*(Uu < .92)*(Uu > .12); col = c*(.86+.30*wr[..., None]-.16)*(1-st[..., None])+band*st[..., None]
    if body: m.add(np.stack([X, Y, Z], -1).reshape(-1, 3), f, col.reshape(-1, 3))
    fn = norm(np.array([0, .80, -.60])); zz = norm(np.array([0, .60, .80])); Rf = np.stack([np.cross(fn, zz), fn, zz], -1); o = np.array([0, .150, .215]); H = MeshB(); H.lathe([(0, -.078), (.045, -.066), (.072, -.030), (.079, .008), (.070, .040), (.044, .064), (.018, .074), (0, .076)], sk, 26)
    for x in (-1, 1):
        H.tube([(x*(.030+d), .0705-.55*abs(d)-.10*abs(.030+d), -.002-.0045*(1-(d/.014)**2)) for d in np.linspace(-.014, .014, 6)], .0036, (.075, .040, .035), 5); a = np.linspace(0, 2*np.pi, 12, endpoint=False); H.add(np.array([(x*.043, .0600, -.026)]+[(x*.043+np.cos(t)*.012, .0575, -.026+np.sin(t)*.009) for t in a]), [[0, 1+(i+1) % 12, 1+i] for i in range(12)]+[[0, 1+i, 1+(i+1) % 12] for i in range(12)], (.66, .32, .25), np.tile([0, 1., 0], (13, 1)))
    H.tube([(d, .0700-.3*abs(d), -.034+.10*abs(d)) for d in np.linspace(-.011, .011, 5)], .0032, (.36, .12, .10), 5); H.tube([(0, .076, -.013), (0, .080, -.018)], .0055, sk*1.03, 8)
    C = MeshB(); C.lathe([(.0835*np.cos(q_), .0835*np.sin(q_)) for q_ in np.linspace(.20, np.pi/2, 9)], (.060, .043, .038), 28, .03, seed); va, fa = C.arrays(); up = norm(np.array([.12*np.sin(seed*2.), -.10, 1.])); sx = norm(np.cross(up, [0, 1., 0])); Rc = np.stack([sx, up, np.cross(sx, up)], -1); H.add(va[:, :3]@Rc.T, fa, va[:, 6:9], va[:, 3:6]@Rc.T)
    for i, q_ in enumerate(np.linspace(-1.1, 1.1, 13)): t0 = .40+.12*np.sin(i*2.3+seed); H.tube([(.083*np.sin(q_)*np.sin(e_+.35), .083*np.cos(e_), .083*np.sin(e_)*np.cos(q_)) for e_ in np.linspace(t0+.55, t0-.05*np.cos(i*1.7), 4)], (.012, .011, .007, .001), (.060, .043, .038), 5)
    if body: H.lathe([(.074, -.062), (.094, -.040), (.101, -.002), (.097, .030), (.086, .043), (.077, .034), (.076, .010)], c*.92, 26, .03, seed)
    v = np.concatenate([H.v[i]@np.eye(3) for i in range(len(H.v))]); 
    for i in range(len(H.v)): m.v.append((np.asarray(H.v[i])@Rf.T+o)); m.n.append(np.asarray(H.n[i])@Rf.T); m.c.append(H.c[i]); m.f.append(np.asarray(H.f[i])+m.k-0); 
    m.k += H.k; return m
def nest(col=(.30, .235, .175), n=10, dx=.178, heads=True):
    """Шкура-одеяло на n спящих: головы к +Z, в ряд по дуге; под мехом — n холмиков. heads=False — только одеяло (под ним лежат персонажи)."""
    m = MeshB(); r = np.random.default_rng(12); X0 = (np.arange(n)-(n-1)/2)*dx+r.normal(0, .012, n); arc = lambda x: -.13*(x/(n*dx/2))**2; dz = r.normal(0, .022, n); W = n*dx/2+.20; k, l = 230, 90
    U, V = np.meshgrid(np.linspace(-1, 1, k), np.linspace(0, 1, l), indexing='ij'); X = U*W; rag = .035*fbm(X*9, V*0+3, 3, seed=4); hem = .05*fbm(X*4+9, V*0, 3, seed=6); L = .60+.10*fbm(X*1.6, V*0+7, 3, seed=9); Z = arc(X)+.145+rag*(V < .02)-(L+hem)*V
    b = sum(np.exp(-((X-x-.10*V*np.sin(i*2.1))/(.082+.03*V))**2)*(.80+.2*np.sin(i*2.6)) for i, x in enumerate(X0)); prof = sstep(0, .10, V)*.35+.65*sstep(0, .3, V); prof = prof*(1-.80*sstep(.50, .98, V)); edge = sstep(1., .86, np.abs(U)); Y = .020+edge*(.075+.062*np.clip(b, 0, 1.15))*prof*(1+.10*fbm(X*7, Z*7, 3, seed=2))+edge*.016*fbm(X*16, Z*5, 3, seed=8); Y *= sstep(1.0, .93, V)*.9+.1
    q = np.arange(k*l).reshape(k, l); f = np.stack([q[:-1, :-1], q[1:, 1:], q[:-1, 1:], q[:-1, :-1], q[1:, :-1], q[1:, 1:]], -1).reshape(-1, 3); P = np.stack([X, Y, Z], -1).reshape(-1, 3); t = 1+.40*fbm(P[:, 0]*30, P[:, 2]*7, 3, seed=5)+.22*fbm(P[:, 0]*3, P[:, 2]*3, 3, seed=6); c = np.array(col)*t[:, None]; rim = (V.ravel() < .075)[:, None]; c = np.where(rim, np.array([.50, .44, .36])*t[:, None], c)
    if np.cross(P[f[:, 1]]-P[f[:, 0]], P[f[:, 2]]-P[f[:, 0]])[:, 1].mean() < 0: f = f[:, ::-1]
    m.add(P, f, c)
    xs = np.linspace(-W*.97, W*.97, 60); m.tube([(x, .055+.012*np.sin(x*17), arc(x)+.285+.015*np.sin(x*23)) for x in xs], [.074*(1+.16*np.sin(x*31)+.10*np.sin(x*53))*min(1, (W-abs(x))/.12+.25) for x in xs], (.20, .165, .135), 14)
    for i, x in enumerate(X0 if heads else []):
        a, f_ = bundle(i, False).arrays(); p, nr, cc = a[:, :3], a[:, 3:6], a[:, 6:9]; o = np.array([0, .150, .215]); w, rl = r.normal(0, .24), r.normal(0, .42); R_ = ry(w)[:3, :3]@rz(rl)[:3, :3]; k_ = .97+.05*np.sin(i*4.1); m.add((p-o)@R_.T*k_+[x, .096, arc(x)+.185+dz[i]], f_, cc, nr@R_.T)
    return m

class Cloth:
    """Прямоугольная ткань на Верле: стяги, кушаки."""
    def __init__(s, R, nx, ny, w, h, col, trim=None, anchor='left', mass=1.0, taper=0., tail=0):
        s.R, s.nx, s.ny = R, nx, ny; s.w, s.h = w, h; s.anchor = anchor; u, v = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, ny), indexing='ij'); s.u, s.v = u, v; s.rest = np.stack([u*w, -v*h*(1-taper*u)-taper*u*h*.5, 0*u], -1); s.x = None; q = np.arange(nx*ny).reshape(nx, ny); f = np.stack([q[:-1, :-1], q[:-1, 1:], q[1:, 1:], q[:-1, :-1], q[1:, 1:], q[1:, :-1]], -1).reshape(-1, 3)
        c = np.tile(np.asarray(col, float), (nx, ny, 1)); s.f = R.ctx.buffer(f.astype('u4').tobytes()); s.nf = f.size
        if trim is not None: e = (v < .07) | (v > .93) | (u > .955); c[e] = trim
        s.c = np.concatenate([c, np.full((nx, ny, 1), .99)], -1); s.p = R.prog('cloth', S.CLOTH_VS, S.swap(S.PROP_FS, ('c+=uRim*(alb*0.6+0.25)', 'c+=uRim*alb*0.55'))); s.vb = R.ctx.buffer(reserve=nx*ny*40, dynamic=True); s.va = R.ctx.vertex_array(s.p, [(s.vb, '3f 3f 4f', 'in_pos', 'in_nrm', 'in_col')], s.f); s.mass = mass
    def step(s, anchor_pts, wind, dt, t, iters=14, ground=None, gust=.6):
        A = np.asarray(anchor_pts, float)                     # (ny,3) — закреплённая кромка u=0
        if s.x is None: d = norm(np.asarray(wind, float)+[0, -.3, 0]); s.x = A[None]+d[None, None]*(s.u[..., None]*s.w); s.x += .02*np.random.default_rng(1).normal(size=s.x.shape); s.o = s.x.copy()
        n = 2; h = dt/n; lx = s.w/(s.nx-1)
        for _ in range(n):
            nx = s.x; e1 = np.gradient(nx, axis=0); e2 = np.gradient(nx, axis=1); N = np.cross(e1, e2); N /= np.linalg.norm(N, axis=-1, keepdims=True)+1e-9; w = np.asarray(wind, float); k = fbm(nx[..., 0]*1.3-t*w[0]*1.1, nx[..., 1]*1.1+nx[..., 2]*1.3-t*w[2]*1.1, 2, seed=5); W = w*(1+gust*k[..., None])+np.cross(w, (0, 1, 0))*.55*k[..., None]+np.array([0, .25*np.linalg.norm(w), 0])*k[..., None]
            vel = (nx-s.o)/h; rel = W-vel; F = N*(rel*N).sum(-1, keepdims=True)*5.5/s.mass+rel*.55/s.mass+[0, -9.8, 0]; o = s.x; s.x = s.x+(s.x-s.o)*.985+F*h*h; s.o = o
            for _ in range(iters):
                s.x[0] = A
                for ax, L in ((0, np.linalg.norm(np.diff(s.rest, axis=0), axis=-1)), (1, np.linalg.norm(np.diff(s.rest, axis=1), axis=-1))):
                    for st in (0, 1):
                        sl = lambda a, b: (slice(a, None, 2), slice(None)) if ax == 0 else (slice(None), slice(a, None, 2)); P1 = s.x[:-1][st::2] if ax == 0 else s.x[:, :-1][:, st::2]; P2 = s.x[1:][st::2] if ax == 0 else s.x[:, 1:][:, st::2]; Lr = L[st::2] if ax == 0 else L[:, st::2]; d = P2-P1; l = np.linalg.norm(d, axis=-1)+1e-9; c = (d*((l-Lr)/l)[..., None])*.5; P1 += c; P2 -= c
            if ground is not None: s.x[..., 1] = np.maximum(s.x[..., 1], ground)
            s.x[0] = A
    def draw(s, idn=30., **kw):
        e1 = np.gradient(s.x, axis=0); e2 = np.gradient(s.x, axis=1); N = np.cross(e2, e1); N /= np.linalg.norm(N, axis=-1, keepdims=True)+1e-9; s.vb.write(np.concatenate([s.x, N, s.c], -1).astype('f4').tobytes()); s.R.use(s.p, uId=idn, uVar=0., uSnowCap=0., **kw); s.va.render(mgl.TRIANGLES)

class Particles:
    """Детерминированные системы частиц: состояние — функция времени, поэтому любой кадр можно рендерить отдельно."""
    @staticmethod
    def snow(t, eye, fw, n=1400, R_=16., wind=(1.2, .4), size=.016, col=(.95, .97, 1.), seed=1, fall=1.0, alpha=.9):
        r = np.random.default_rng(seed); p = r.random((n, 3)); s = .6+.8*r.random(n); ph = r.random(n)*6.28; B = np.array([2*R_, 1.2*R_, 2*R_]); c = np.asarray(eye, float)+np.asarray(fw)*R_*.75
        q = p*B; q[:, 0] += wind[0]*t*s+.25*np.sin(t*1.7+ph); q[:, 2] += wind[1]*t*s+.25*np.cos(t*1.3+ph); q[:, 1] -= fall*t*s; q = np.mod(q-c+B/2, B)-B/2+c; d = np.linalg.norm(q-np.asarray(eye), axis=1); a = alpha*sstep(.35, 1.1, d)*sstep(R_*1.1, R_*.6, d); P = np.c_[q, size*s*(1+d*.012)]; return P, np.c_[np.tile(col, (n, 1)), a], np.c_[np.zeros((n, 4))]
    @staticmethod
    def smoke(t, src, n=26, life=9., rise=1.1, spread=.8, size=(.25, 2.6), wind=(.8, 0, .3), col=(.50, .49, .50), alpha=.38, seed=1):
        r = np.random.default_rng(seed); k = np.arange(n)/n; a = np.mod(t/life+k, 1.); rd = r.random((n, 4)); A = a*life; x = np.stack([src[0]+wind[0]*A*(.3+a)+spread*(rd[:, 0]-.5)*a*2, src[1]+rise*A*(1-.28*a), src[2]+wind[2]*A*(.3+a)+spread*(rd[:, 1]-.5)*a*2], -1); s = size[0]+(size[1]-size[0])*a**.8
        return np.c_[x, s], np.c_[np.tile(col, (n, 1)), alpha*sstep(0, .08, a)*(1-a)**1.2], np.c_[rd[:, 2]*6.28+t*.12*(rd[:, 3]-.5), np.ones(n), rd[:, 3]+np.floor(t/life+k)*.37 % 1, np.ones(n)]
    @staticmethod
    def dust(t, srcs, life=2.2, per=7, size=(.3, 1.5), col=(.55, .46, .36), alpha=.34, seed=1, rise=.7, wind=(0, 0, 0)):
        """srcs: функция времени -> точки рождения (m,3); частица помнит место своего рождения."""
        P, C, Q = [], [], []; r = np.random.default_rng(seed)
        for i in range(per):
            c = t/life+i/per; g = np.floor(c); a = c-g; t0 = t-a*life; X = np.asarray(srcs(t0), float).reshape(-1, 3); rd = np.random.default_rng(int(seed*1000+g*31+i)).random((len(X), 4)); x = X+np.stack([(rd[:, 0]-.5)*(.4+a), rise*a*(.4+rd[:, 1]), (rd[:, 2]-.5)*(.4+a)], -1)+np.asarray(wind)*a*life
            P.append(np.c_[x, np.full(len(X), size[0]+(size[1]-size[0])*a**.7)*(.7+.6*rd[:, 3])]); C.append(np.c_[np.tile(col, (len(X), 1)), np.full(len(X), alpha*min(1, a*8)*(1-a)**1.3)]); Q.append(np.c_[rd[:, 0]*6.28, np.ones(len(X)), rd[:, 1], np.ones(len(X))])
        return np.concatenate(P), np.concatenate(C), np.concatenate(Q)
    @staticmethod
    def sparks(t, src, n=60, life=1.6, up=1.6, spread=.5, size=.011, col=(3.2, 1.5, .4), seed=2, wind=(.3, 0, 0), g=-.2):
        r = np.random.default_rng(seed); rd = r.random((n, 5)); a = np.mod(t/life*(.6+.8*rd[:, 0])+rd[:, 1], 1.); A = a*life; x = np.stack([src[0]+(rd[:, 2]-.5)*spread*(.4+a*2)+wind[0]*A+.10*np.sin(A*6+rd[:, 4]*9), src[1]+up*A*(.6+.8*rd[:, 0])+.5*g*A*A, src[2]+(rd[:, 3]-.5)*spread*(.4+a*2)+wind[2]*A], -1); return np.c_[x, size*(1-.6*a)], np.c_[np.tile(col, (n, 1)), sstep(0, .05, a)*(1-a)], np.zeros((n, 4))
    @staticmethod
    def flames(t, src, s=1., n=15, seed=3, col=(2.6, .85, .16)):
        r = np.random.default_rng(seed); rd = r.random((n, 4)); fl = 1+.18*np.sin(t*9+rd[:, 0]*9)+.12*np.sin(t*15+rd[:, 1]*7); a = rd[:, 0]*6.28; q = .24*s*np.sqrt(rd[:, 1]); h = s*(.34+.32*rd[:, 2]*(1-q/(.3*s)))*fl; x = np.stack([src[0]+np.cos(a)*q, src[1]+h*.92, src[2]+np.sin(a)*q], -1); return np.c_[x, np.full(n, .17*s)*(.8+.5*rd[:, 3])], np.c_[np.tile(col, (n, 1)), np.full(n, .85)], np.c_[.10*np.sin(t*5+rd[:, 0]*9), np.full(n, 2.), rd[:, 3]*7, h/(.17*s)]
def flick(t, s=0): return 1+.10*np.sin(t*11.3+s)+.07*np.sin(t*17.9+s*2)+.05*np.sin(t*29+s*3)
