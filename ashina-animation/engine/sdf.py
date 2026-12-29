"""Моделирование из полей расстояний -> маршевые кубы -> скиннинг. Анатомия задаётся капсулами/эллипсоидами, привязанными к костям."""
import numpy as np
from numba import njit, prange
from skimage.measure import marching_cubes

# примитив: kind, a(3), b(3), ra, rb, sx,sy,sz (эллипсоид), group, k(сглаживание), bone, mat, sign
@njit(parallel=True, cache=True)
def _eval(P, prim, ng, ks, kg):
    n = P.shape[0]; m = prim.shape[0]; D = np.empty(n, np.float32); G = np.empty(n, np.int16)
    for i in prange(n):
        gd = np.full(ng, 1e3); x, y, z = P[i, 0], P[i, 1], P[i, 2]; cut = np.full(ng, -1e3)
        for j in range(m):
            q = prim[j]; g = int(q[12])
            if q[0] == 0:                                            # капсула с двумя радиусами, сплюснутая по осям s
                ax, ay, az = q[1], q[2], q[3]; bx, by, bz = q[4]-ax, q[5]-ay, q[6]-az; px, py, pz = x-ax, y-ay, z-az
                L = bx*bx+by*by+bz*bz+1e-12; t = min(1.0, max(0.0, (px*bx+py*by+pz*bz)/L)); r = q[7]+(q[8]-q[7])*t
                dx, dy, dz = (px-bx*t)/q[9], (py-by*t)/q[10], (pz-bz*t)/q[11]; d = np.sqrt(dx*dx+dy*dy+dz*dz)-r; d *= min(q[9], min(q[10], q[11]))**0.5
            elif q[0] == 2: d = y-q[2]                               # полупространство (для срезов)
            else:                                                    # эллипсоид: центр a, наклон b.x (вокруг X), радиусы s
                px, py, pz = x-q[1], y-q[2], z-q[3]; c, s = np.cos(q[4]), np.sin(q[4]); py, pz = py*c+pz*s, -py*s+pz*c
                k0 = np.sqrt((px/q[9])**2+(py/q[10])**2+(pz/q[11])**2); k1 = np.sqrt((px/q[9]**2)**2+(py/q[10]**2)**2+(pz/q[11]**2)**2)+1e-9; d = k0*(k0-1)/k1
            if q[16] < 0: cut[g] = max(cut[g], -d); continue
            k = q[13]
            if k > 0:
                h = max(k-abs(gd[g]-d), 0.0)/k; gd[g] = min(gd[g], d)-h*h*k*0.25
            else: gd[g] = min(gd[g], d)
        best = 1e3; bi = 0; bd = 1e3
        for g in range(ng):
            v = max(gd[g], cut[g])
            if v < bd: bd = v; bi = g
            h = max(kg-abs(best-v), 0.0)/kg if kg > 0 else 0.0
            best = min(best, v)-h*h*kg*0.25
        D[i] = best; G[i] = bi
    return D, G

@njit(parallel=True, cache=True)
def _bones(P, prim, nb, k):
    """Близость каждой вершины к каждой кости — основа весов скиннинга."""
    n = P.shape[0]; W = np.zeros((n, nb), np.float32)
    for i in prange(n):
        bd = np.full(nb, 1e3)
        for j in range(prim.shape[0]):
            q = prim[j]
            if q[16] < 0: continue
            b = int(q[14])
            if q[0] == 0:
                bx, by, bz = q[4]-q[1], q[5]-q[2], q[6]-q[3]; px, py, pz = P[i, 0]-q[1], P[i, 1]-q[2], P[i, 2]-q[3]
                L = bx*bx+by*by+bz*bz+1e-12; t = min(1.0, max(0.0, (px*bx+py*by+pz*bz)/L)); r = q[7]+(q[8]-q[7])*t
                d = np.sqrt(((px-bx*t)/q[9])**2+((py-by*t)/q[10])**2+((pz-bz*t)/q[11])**2)-r
            else:
                r = (q[9]+q[10]+q[11])/3; px, py, pz = P[i, 0]-q[1], P[i, 1]-q[2], P[i, 2]-q[3]; c, s = np.cos(q[4]), np.sin(q[4]); py, pz = py*c+pz*s, -py*s+pz*c
                d = (np.sqrt((px/q[9])**2+(py/q[10])**2+(pz/q[11])**2)-1)*r
            if d < bd[b]: bd[b] = d
        m = bd.min()
        for b in range(nb): W[i, b] = np.exp(-(bd[b]-m)/k)
    return W

class Model:
    def __init__(s, bones): s.bones = list(bones); s.ix = {b: i for i, b in enumerate(s.bones)}; s.prims = []; s.groups = {}
    def g(s, name): return s.groups.setdefault(name, len(s.groups))
    def cap(s, bone, a, b, ra, rb=None, k=0.03, grp='body', sc=(1, 1, 1), cut=False):
        s.prims.append([0, *a, *b, ra, ra if rb is None else rb, *sc, s.g(grp), k, s.ix[bone], 0, -1 if cut else 1]); return s
    def ell(s, bone, c, r, tilt=0., k=0.03, grp='body', cut=False):
        s.prims.append([1, *c, tilt, 0, 0, 0, 0, *r, s.g(grp), k, s.ix[bone], 0, -1 if cut else 1]); return s
    def under(s, h, grp='body'):
        s.prims.append([2, 0, h, 0, 0, 0, 0, 0, 0, 1, 1, 1, s.g(grp), 0, 0, 0, -1]); return s
    def sym(s, fn, *names, **kw):
        """Зеркально: имена костей с суффиксом L/R, x -> -x."""
        for sd, sg in (('L', 1), ('R', -1)): fn(sd, sg)
        return s
    def _seams(s, v, n, f, g, W, group):
        """Режет треугольники точно по границе материалов: у ворота, пояса, манжет и волос ровный край вместо зубцов сетки.
        Новые вершины дописываются в конец, исходные остаются на местах (по ним растут пряди). group(p, n) -> номер группы."""
        F = f[(g[f] != g[f[:, :1]]).any(1)]; keep = f[(g[f] == g[f[:, :1]]).all(1)]
        if len(F) == 0: return v, n, f, g, W
        E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0); E = E[g[E[:, 0]] != g[E[:, 1]]]; a, b = E.T; lo = np.zeros(len(E)); hi = np.ones(len(E))
        mix = lambda A, t: A[a]*(1-t[:, None])+A[b]*t[:, None]
        for _ in range(9): t = (lo+hi)/2; q = group(mix(v, t), mix(n, t)) == g[a]; lo = np.where(q, t, lo); hi = np.where(q, hi, t)
        t = np.clip((lo+hi)/2, .04, .96); ep = mix(v, t); en = mix(n, t); eW = mix(W, t); ix = {(i, j): k for k, (i, j) in enumerate(E.tolist())}
        V, N, G, X, T, id_, nv = [], [], [], [], [], {}, len(v)
        def add(key, grp, p, m, w):
            k = (key, grp)
            if k not in id_: id_[k] = nv+len(V); V.append(p); N.append(m); G.append(grp); X.append(w)
            return id_[k]
        def cut(i, j, grp): k = ix[(i, j) if i < j else (j, i)]; return add(k, grp, ep[k], en[k], eW[k])
        for c, tri in enumerate(F.tolist()):
            gs = [int(g[i]) for i in tri]
            if len(set(gs)) == 2:
                o = next(k for k in range(3) if gs.count(gs[k]) == 1); i, j, k = tri[o], tri[(o+1) % 3], tri[(o+2) % 3]; go, gr = int(g[i]), int(g[j]); T.append((i, cut(i, j, go), cut(i, k, go))); x, y = cut(i, j, gr), cut(i, k, gr); T += [(x, j, k), (x, k, y)]
            else:
                q = np.mean([ep[ix[tuple(sorted((tri[k], tri[(k+1) % 3])))]] for k in range(3)], 0); m = n[tri].mean(0); w = W[tri].mean(0)
                for k in range(3): i, j, h, gg = tri[k], tri[(k+1) % 3], tri[(k+2) % 3], gs[k]; o = add(('c', c), gg, q, m, w); x, y = cut(i, j, gg), cut(i, h, gg); T += [(i, x, o), (i, o, y)]
        N = np.array(N); N /= np.linalg.norm(N, axis=1, keepdims=True)+1e-9
        return np.concatenate([v, V]), np.concatenate([n, N]), np.concatenate([keep, np.array(T, f.dtype)]), np.concatenate([g, np.array(G, g.dtype)]), np.concatenate([W, np.array(X, W.dtype)])
    def mesh(s, res, kg=0.004, wk=0.022, pad=0.05, wmask=None, seams=False):
        P = np.array(s.prims, float); lo = np.full(3, 1e9); hi = -lo
        for q in P:
            if q[16] < 0: continue
            if q[0] == 0:
                r = np.array(q[9:12])*max(q[7], q[8]); lo = np.minimum(lo, np.minimum(q[1:4], q[4:7])-r); hi = np.maximum(hi, np.maximum(q[1:4], q[4:7])+r)
            else: r = max(q[9:12]); lo = np.minimum(lo, q[1:4]-r); hi = np.maximum(hi, q[1:4]+r)
        lo -= pad; hi += pad; n = np.ceil((hi-lo)/res).astype(int); ax = [lo[i]+np.arange(n[i])*res for i in range(3)]
        G = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3); D, _ = _eval(G, P, len(s.groups), None, kg)
        v, f, _, _ = marching_cubes(D.reshape(n), 0.0, spacing=(res,)*3); v = v+lo; e = res*0.6
        def dv(p): return _eval(p, P, len(s.groups), None, kg)
        nr = np.stack([dv(v+np.eye(3)[i]*e)[0]-dv(v-np.eye(3)[i]*e)[0] for i in range(3)], -1); nr /= np.linalg.norm(nr, axis=1, keepdims=True)+1e-9
        v = v-nr*dv(v)[0][:, None]*0.9; grp = dv(v+nr*0.0015)[1]; W = _bones(v, P, len(s.bones), wk)
        if wmask is not None: W *= wmask(v, grp, s)
        n0 = len(v)
        if seams: c = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]]); fl = (c*nr[f[:, 0]]).sum(1) < 0; f = f.copy(); f[fl] = f[fl][:, ::-1]; v, nr, f, grp, W = s._seams(v, nr, f, grp, W/(W.sum(1, keepdims=True)+1e-9), lambda p, m: dv(p+m*0.0015)[1])
        i4 = np.argsort(-W, 1)[:, :4]; w4 = np.take_along_axis(W, i4, 1); w4 /= w4.sum(1, keepdims=True)
        # грани с правильной ориентацией
        c = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]]); fl = (c*nr[f[:, 0]]).sum(1) < 0; f[fl] = f[fl][:, ::-1]
        return dict(v=v.astype('f4'), n=nr.astype('f4'), f=f.astype('u4'), g=grp, bi=i4.astype('f4'), bw=w4.astype('f4'), W=W, n0=n0)
    def names(s): return {v: k for k, v in s.groups.items()}
