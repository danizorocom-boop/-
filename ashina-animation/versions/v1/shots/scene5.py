"""СЦЕНА 5. Народ волка: исход, костры, железо, всадники, знамя, вершина."""
from engine.stage import *
from ..cast import get, BROWS, EYES
from ..looks import *
from .scene4 import S401, CX, CZ
VX, VZ = VALLEY; GOLD = (.86, .58, .16); BLUE = (.10, .19, .42)
GALLOP = dict(stride=4.6, duty=.26, ph=dict(HL=0, HR=.12, FL=.42, FR=.56), lift=(.28, .22))
def banner(s, w=1.9, h=1.25, col=BLUE, nx=26, ny=15): c = Cloth(s.R, nx, ny, w, h, col, GOLD, taper=.35); s.cloths.append(c); return c
def sash(s, L=1.35): c = Cloth(s.R, 20, 4, L, .13, (.56, .055, .040), None, taper=.2, mass=.7); s.cloths.append(c); return c
class S501(S401):
    """Рассвет. Десять братьев выходят из горы. Волчица смотрит сверху."""
    id = '501'; dur = 6.5; LOOK = {**EPIC, 'sun': (.42, .20, .88), 'sun_col': (1.95, 1.22, .68), 'snow_add': .16, 'exp': .95, 'haze_d': .0004}; BACK = (9, 15); SL = [(0, 0), (-1.15, .7), (1.2, .8), (-2.2, 1.7), (2.3, 1.9), (-.55, 2.1), (.75, 2.5), (-1.6, 3.3), (1.75, 3.6), (.1, 4.2)]
    def setup(s):
        S401.setup(s); s.sky = clouds(s.R, 33, .5, 'cumulus', s.LOOK['sun']); O = [9, 0, 7, 3, 4, 2, 5, 1, 6, 8]; s.S = []; p = lambda x, z: [(CX+x*.55, CZ+4-z), (CX+x*.8, CZ+12-z), (CX+x*1.35, CZ+19-z), (CX+x*1.75, CZ+27-z)]
        for i, (x, z) in zip(O, s.SL): h = get(s.R, f'son{i}'); s.S.append((i, h, HWalker(h.j, Path(p(x, z)), s.g, stride=1.40+.05*np.sin(i*3))))
        s.top = tuple(s.ledge)
    def update(s, t):
        s.actors = []
        for n, (i, h, w) in enumerate(s.S): H = w.pose(8.3+1.32*t, t+n*.37, arms=.9); H.head = [-.06+.03*np.sin(t+i), .10*np.sin(t*.6+i*2), 0]; s.act(h, hsolve(h.j, H), eye=(0. if abs((t+n*.61) % 3.3-1.4) < .06 else EYES[i], .1*np.sin(i), .1, .95), brow=BROWS[i], mouth=(.08, 0, 1.))
        P = Pose(s.top, .32); P.feet = {f: dict(p=P.pos+ry(P.yaw)@v3((.092 if f[1] == 'L' else -.092), 0, .335 if f[0] == 'F' else -.465), yaw=P.yaw) for f in ('FL', 'FR', 'HL', 'HR')}; P.nk1[0] = .18; P.hd[0] = .10; P.hd[1] = .15*np.sin(t*.8); P.breath = .02*np.sin(t*2.); s.act(s.wf, qsolve(WOLF, P)); c = s.cam(t); s.part(Particles.snow(t, c['eye'], norm(np.subtract(c['target'], c['eye'])), 300, 12., (.5, .2), .010, (1.3, 1.05, .8), 9, .4, .7)); s.fire(t, .8)
    def cam(s, t): return cam_path(t, s.dur, ((CX+1.3, s.y0+.95, CZ+22.6), (CX-.1, s.y0+1.75, CZ+10)), ((CX+1.9, s.y0+1.15, CZ+29.0), (CX-.35, s.y0+3.95, CZ+11)), (34, 38), e=soft, hand=.02)
    def shadow(s, t): return (CX, s.y0+4, CZ+15), 13
    def look(s, t): return {**s.LOOK, 'pl': s.light(t, .8, 10.)}
class S502(Shot):
    """Долина. Один костёр — и сотни. От сумерек к рассвету."""
    id = '502'; dur = 7.5; A = {**NIGHT, 'sun': (-.50, .20, -.84), 'exp': 1.25}; B = {**EPIC, 'sun': (-.50, .20, -.84), 'sun_col': (1.7, 1.12, .66), 'mist': (.0022, .020, 0, .8)}; LOOK = A
    def setup(s):
        s.terrain(s.A['sun'], (VX, VZ), 1500.); y0 = s.h(VX, VZ); s.y0 = y0; s.A = {**s.A, 'mist': (.0016, .020, y0+6, .7), 'mist_col': (.10, .15, .27)}; s.B = {**s.B, 'mist': (.0010, .020, y0+2, .8)}; s.sky = clouds(s.R, 21, .5, 'cumulus', s.A['sun']); r = np.random.default_rng(4); K = [(0., 0.)]; tries = 0
        a = np.arange(-460, 461, 6.); X, Z = np.meshgrid(a+VX, a+VZ); Y = s.W.h(X, Z); sl = np.hypot(np.gradient(Y, axis=0), np.gradient(Y, axis=1))/6
        while len(K) < 330 and tries < 40000:
            tries += 1; R_ = 440*r.random()**.72; q = r.random()*6.28; x, z = R_*np.cos(q), R_*np.sin(q)*.8; i, j = int((z+460)/6), int((x+460)/6)
            if 0 <= i < 153 and 0 <= j < 153 and sl[i, j] < .20 and min(np.hypot(x-a_, z-b_) for a_, b_ in K) > 13: K.append((x, z))
        K = np.array(K); o = np.argsort(np.hypot(K[:, 0], K[:, 1])*(.75+.5*r.random(len(K)))); K = K[o]; s.K = K; s.pos = np.array([[VX+x, s.W.h1(VX+x, VZ+z), VZ+z] for x, z in K]); n = len(K); s.born = np.r_[-1., .9+4.4*(np.arange(1, n)/n)**.42]; s.born[1:] += r.normal(0, .06, n-1); s.yaw = r.random(n)*6; s.sc = 1.25+.35*r.random(n); s.yr = [s.prop(yurt(c, i), [(0, -999, 0, 0, 1)], cast=False) for i, c in enumerate([(.56, .50, .41), (.50, .43, .34), (.60, .55, .47)])]; hs = MeshB(); hs.box((0, 1.1, 0), (.28, .38, .75), (.24, .15, .10)); hs.box((0, 1.75, .85), (.14, .32, .2), (.22, .14, .09)); hs.box((0, .4, 0), (.2, .4, .62), (.15, .10, .08)); m = 700; hx, hz = r.normal(0, 1, (2, m)); g = r.integers(0, 14, m); c = np.stack([np.cos(np.arange(14)*2.4)*(150+18*np.arange(14)), np.sin(np.arange(14)*2.4)*(110+12*np.arange(14))]); s.hp = np.stack([VX+c[0][g]+hx*17, VZ+c[1][g]+hz*11], -1); s.hy = s.W.h(s.hp[:, 0], s.hp[:, 1]); s.hb = 1.6+3.6*r.random(m)**.7; s.ha = r.random(m)*6; s.herd = s.prop(hs, [(0, -999, 0, 0, 1)], cast=False, var=.6)
        s.sheep = s.prop(sheep(), [(0, -999, 0, 0, 1)], cast=False)
    def update(s, t):
        g = np.clip((t-s.born)/.45, 0, 1); g = g*g*(3-2*g)*(1+.12*np.sin(np.pi*g)); on = g > 0
        for i, p in enumerate(s.yr): q = [(x, y-.1, z, a, k*(.6+.4*gg), k*gg) for (x, y, z), a, k, gg, o, j in zip(s.pos, s.yaw, s.sc, g, on, range(999)) if o and j % 3 == i]; p.set(q or [(0, -999, 0, 0, 1)])
        gh = np.clip((t-s.hb)/.5, 0, 1); w = np.sin(t*.7+s.ha)*3; hh = [(x+np.sin(a)*(t*1.6+w_), y, z+np.cos(a)*(t*1.6+w_), a, 1.25*q) for (x, z), y, a, q, w_ in zip(s.hp, s.hy, s.ha, gh, w) if q > 0]; s.herd.set(hh[::2] or [(0, -999, 0, 0, 1)]); s.sheep.set([(*h[:4], h[4]*1.3) for h in hh[1::2]] or [(0, -999, 0, 0, 1)])
        k = np.arange(len(s.pos)); fl = 1+.25*np.sin(t*9+k*1.7)+.15*np.sin(t*14+k*3.1); P = s.pos+np.stack([np.sin(s.yaw)*5.2, 1.0+0*s.yaw, np.cos(s.yaw)*5.2], -1); d = smooth(5.0, 7.3, t); a = g*(1-.72*d); a[0] = max(a[0], .9); C = np.c_[np.tile((3.6, 1.35, .32), (len(P), 1))*fl[:, None], a]; s.part((np.c_[P, 1.05*fl*(.6+.4*g)], C, np.zeros((len(P), 4)))); s.part((np.c_[P, 5.5*fl*(.6+.4*g)], np.c_[np.tile((1.2, .40, .09), (len(P), 1)), a*.26], np.zeros((len(P), 4))))
        for i in range(0, min(int(on.sum()), 60), 2): s.part(Particles.smoke(t*1.5+i*1.3, tuple(P[i]+[0, 1.5, 0]), 9, 12., 1.6, 2.5, (.7, 6.5), (1.4, 0, .5), tuple(np.array((.16, .19, .28))*(1-d)+np.array((.66, .56, .52))*d), .22, seed=i))
    def cam(s, t): y = s.y0; return cam_path(t, s.dur, ((VX+36, y+20, VZ+78), (VX, y+4, VZ-6)), ((VX+100, y+112, VZ+330), (VX-10, y+30, VZ-120)), (38, 46), e=lambda x: x*x*(3-2*x)*.8+.2*x)
    def look(s, t):
        w = smooth(4.6, 7.2, t); L = {}
        for k in {**DAWN, **s.A}:
            a, b = s.A.get(k), s.B.get(k, s.A.get(k)); L[k] = tuple(lerp(np.array(a, float), np.array(b, float), w)) if isinstance(a, tuple) else (lerp(a, b, w) if isinstance(a, (int, float)) and isinstance(b, (int, float)) else b)
        L['sun'] = s.A['sun']; L['cloud'] = (.02, *L['cloud'][1:]); L['rays'] = tuple(np.array(EPIC['rays'])*w); return L
class S503(Shot):
    """Кузница. Удар, искры, раскалённое железо."""
    id = '503'; dur = 6.; HIT = (.70, 1.95, 3.20, 4.45); LOOK = {**NIGHT, 'sun': (-.5, .35, -.8), 'exp': 1.05, 'sat': 1.08, 'con': .40, 'rim': (1.1, .6, .3), 'amb_sky': (.075, .095, .17), 'grass_a': (.10, .11, .08), 'grass_b': (.15, .13, .09)}
    def setup(s):
        flat = lambda x, z, y: lerp(y, s.y0+.03*fbm(x/2, z/2, 3, seed=3), sstep(16, 8, np.hypot(x-VX, z-VZ))); s.terrain(s.LOOK['sun'], (VX, VZ), 900.); s.y0 = s.W.h1(VX, VZ); s.terrain(s.LOOK['sun'], (VX, VZ), 900., mods=[flat], data_fn=lambda x, z, y, n, d: np.concatenate([d[..., :2], np.maximum(d[..., 2:3], sstep(9, 5, np.hypot(x-VX, z-VZ))[..., None]), d[..., 3:]], -1)); s.sky = clouds(s.R, 14, .4, 'cumulus', s.LOOK['sun']); y = s.y0; s.o = v3(VX, y, VZ)
        s.prop(anvil(), [(VX, y, VZ, 0, 1.)], var=.1); s.bl = s.prop(blade(), [(0, 0, 0, 0, 1.)], var=0., emi=(1.6, .55, .12)); s.hm = s.prop(hammer(), [(0, 0, 0, 0, 1.15)], var=0.); s.sm = get(s.R, 'son7'); s.s2 = get(s.R, 'son3'); f = MeshB(); f.lathe([(.75, 0), (.72, .55), (.62, .70), (.46, .72), (.42, .58), (0, .55)], [(.20, .18, .17)]*4+[(.9, .3, .08)]*2, 22, .10, 3); s.fg = v3(VX+1.25, y, VZ-1.15); s.prop(f, [(*s.fg, 0, 1.)], var=.1); s.fg2 = [v3(VX-9, 0, VZ-13), v3(VX+8, 0, VZ-17), v3(VX-2, 0, VZ-24), v3(VX+17, 0, VZ-26)]
        for p in s.fg2: p[1] = s.h(p[0], p[2])
        s.prop(f, [(*p, 0, 1.) for p in s.fg2], var=.1); s.prop(yurt((.50, .43, .34), 1), [(VX-14, s.h(VX-14, VZ-18), VZ-18, .6, 1.1), (VX+13, s.h(VX+13, VZ-24), VZ-24, -.4, 1.1), (VX+3, s.h(VX+3, VZ-33), VZ-33, .1, 1.1)]); q = pole(2.6); s.prop(q, [(VX-1.75, y, VZ-1.6, 0, 1.), (VX+2.9, y, VZ-2.2, 0, 1.)]); s.fin = s.prop(wolf_finial(), [(VX-1.75, y+2.66, VZ-1.6, .75, 1.15)], var=0., emi=(.10, .055, .010)); m = MeshB(); [m.tube([(-1.6, .25+.4*i, 0), (1.6, .25+.4*i, 0)], .03, (.25, .17, .11), 6) for i in range(4)]
        w = MeshB(); [w.box((x, 1.2, 0), (.022, .42, .008), (.42, .43, .46)) for x in np.linspace(-.9, .9, 7)]; w.tube([(-1.2, 1.66, 0), (1.2, 1.66, 0)], .03, (.25, .17, .11), 6); w.tube([(-1.15, 0, 0), (-1.15, 1.75, 0)], .035, (.25, .17, .11), 6); w.tube([(1.15, 0, 0), (1.15, 1.75, 0)], .035, (.25, .17, .11), 6); s.prop(w, [(VX+2.4, y, VZ-2.9, -.5, 1.)], var=.1)
    def ph(s, t):
        """Высота молота 0..1: медленный замах, резкий удар, отскок."""
        for a, b in zip((-.55,)+s.HIT, s.HIT+(s.HIT[-1]+1.25,)):
            if a <= t < b: u = (t-a)/(b-a); return .16*np.sin(np.pi*min(1, u/.20))*(u < .2)+smooth(.12, .62, u)*(1 if u < .82 else 1-((u-.82)/.18)**2.2)
        return 0.
    def update(s, t):
        s.actors = []; o = s.o; h = s.sm; q = s.ph(t); P = stand(h.j, o+v3(-.12, 0, -.62), .10, t, 1.7, lambda x, z: s.y0); P.h = -.045-.03*(1-q); P.hips = [.12+.10*(1-q), .10-.22*q, 0]; P.spine = [.16+.16*(1-q), .10-.25*q, 0]; P.chest = [.10+.10*(1-q), .10-.25*q, 0]; P.neck = [.10*q, .12*q, 0]; P.head = [.16+.05*(1-q), .10*q, 0]; hv = o+lerp(v3(-.02, .860, -.33), v3(-.36, 1.98, -.62), q); 
        P.hand['R'] = hv; P.pole['aR'] = v3(-.9, -.15, -.45); P.hand['L'] = o+v3(.30, .845, -.24); s.act(h, hsolve(h.j, P), eye=(.0 if min(abs(t-x-.05) for x in s.HIT) < .06 else .8, 0, -.45, .95), brow=(.35, -.2, 1.3), mouth=(-.1, 0, 1.)); dr = norm(lerp(v3(.04, -.02, 1.), v3(.25, .85, -.35), q)); up = norm(np.cross(dr, v3(1, 0, 0))); s.hm.M = trs(hv, np.stack([norm(np.cross(dr, up)), dr, up], -1))@trs(-v3(0, .10, 0)); s.bl.M = trs(o+v3(.09, .795, -.01), ry(1.62))
        h2 = s.s2; P2 = stand(h2.j, s.fg+v3(.95, 0, .10), -1.75, t, 1.3, lambda x, z: s.y0); b = np.sin(t*2.6); P2.spine = [.22+.10*b, 0, 0]; P2.arm = {'L': [1.0+.2*b, .1, .7-.3*b], 'R': [1.0+.2*b, .1, .7-.3*b]}; s.act(h2, hsolve(h2.j, P2), eye=(1, 0, -.3, .95), brow=BROWS[3])
        for k, a in enumerate(s.HIT):
            e = t-a
            if 0 <= e < 1.15:
                r = np.random.default_rng(k+3); n = 170; d = norm3(r.normal(size=(n, 3))+[0, .55, .25]); v = d*(1.2+4.6*r.random((n, 1))**1.6); x = o+v3(.05, .80, .0)+v*e*(1-.32*e)+np.array([0, -2.6, 0])*e*e; x[:, 1] = np.maximum(x[:, 1], s.y0+.01); li = .35+.8*r.random(n); al = np.clip(1-e/li, 0, 1)**.7; s.part((np.c_[x, .0085*(.6+.8*r.random(n))*(.6+.4*al)], np.c_[np.tile((4.2, 1.9, .50), (n, 1)), al], np.zeros((n, 4))))
        s.part(Particles.flames(t, tuple(s.fg+[0, .62, 0]), 1.15, 16)); s.part(Particles.sparks(t, tuple(s.fg+[0, 1.0, 0]), 70, 2.8, 1.3, .6, .009))
        for i, p in enumerate(s.fg2): s.part(Particles.flames(t+i, tuple(p+[0, .6, 0]), 1.3, 10, seed=i)); s.part(Particles.sparks(t+i, tuple(p+[0, 1.2, 0]), 30, 2.6, 1.4, .8, .016, seed=i+9))
        s.part(Particles.smoke(t, tuple(s.fg+[0, 1.8, 0]), 14, 6., .9, .8, (.25, 2.2), (.6, 0, .1), (.14, .12, .13), .25, seed=3))
    def flash(s, t): return sum(np.exp(-max(0, t-a)/.10)*(t >= a) for a in s.HIT)
    def cam(s, t): y = s.y0; sh = .010*s.flash(t)*np.sin(t*90); return cam_path(t, s.dur, ((VX+1.05, y+.98+sh, VZ+1.75), (VX-.10, y+1.12+sh, VZ-.35)), ((VX+.25, y+1.05+sh, VZ+2.25), (VX-.38, y+1.52+sh, VZ-.70)), (40, 40), e=ease, near=.06)
    def look(s, t): f = s.flash(t); return {**s.LOOK, 'dof': (2.35, 1.3, 7, 1.8), 'pl': [(tuple(s.fg+[-.1, 1.25, .5]), 5.5, tuple(np.array((1.65, .74, .26))*flick(t))), (tuple(s.o+[.1, 1.0, .25]), 2.8, tuple(np.array((.45, .17, .05))+np.array((2.4, 1.25, .5))*f)), (tuple(s.fg2[0]+[0, 1.4, 1.]), 9., (1.3, .55, .18)), (tuple(s.fg2[1]+[0, 1.4, 1.]), 9., (1.3, .55, .18))]}
    def shadow(s, t): return tuple(s.o+[0, .9, -.4]), 3.2
def norm3(a): return a/(np.linalg.norm(a, axis=-1, keepdims=True)+1e-9)
class S504(Shot):
    """Всадники. Не орда — народ, поднявшийся в полный рост."""
    id = '504'; dur = 6.; V = 9.6; LOOK = {**EPIC, 'tuft_wind': .45, 'sun': (-.10, .24, .92), 'sun_col': (1.80, 1.22, .74), 'grass_a': (.24, .25, .09), 'grass_b': (.40, .33, .13), 'haze_d': .00016}
    def setup(s):
        flat = lambda x, z, y: lerp(y, s.y0+(y-s.y0)*.30, sstep(120, 60, np.hypot((x-VX)*.8, z-VZ))); s.terrain(s.LOOK['sun'], (VX, VZ), 1300.); s.y0 = s.W.h1(VX, VZ); s.terrain(s.LOOK['sun'], (VX, VZ), 1300., mods=[flat]); s.sky = clouds(s.R, 33, .52, 'cumulus', s.LOOK['sun']); s.add_grass((VX+8, VZ), n=170000, h=(.12, .30), strip=(VX-50, VX+75, VZ-50, VZ+6), width=.0065); s.L_ = [(0, 0, 'white', 'son9'), (-2.6, -1.9, 'bay', 'rider'), (-3.1, 1.6, 'black', 'son0'), (-5.4, -3.6, 'dun', 'rider2'), (-5.9, -.4, 'grey', 'son3'), (-6.6, 2.4, 'chest', 'rider'), (-8.6, -2.0, 'bay', 'son7'), (-9.2, -5.2, 'black', 'rider2'), (-9.6, 1.1, 'dun', 'son2'), (-12.0, -.8, 'grey', 'rider'), (-12.6, -4.0, 'chest', 'son5'), (-13.2, 2.6, 'bay', 'rider2'), (-15.8, -2.6, 'black', 'rider'), (-16.4, .8, 'white', 'rider2'), (-19., -5., 'bay', 'rider'), (-19.6, -1.2, 'dun', 'rider2')]
        s.w = [Walker(HORSE, Path([(VX-40+x, VZ+z), (VX+70+x, VZ+z*.9)]), s.h, **{**GALLOP, 'stride': 4.5+.25*np.sin(i*2.3)}) for i, (x, z, *_) in enumerate(s.L_)]; s.ban = [banner(s, 1.7, 1.0, c, 20, 12) for c in (BLUE, (.42, .07, .05))]; s.bi = (1, 6); s.pl = [s.prop(pole(3.0), [(0, 0, 0, 0, 1)], var=0.) for _ in s.ban]; s.fi = [s.prop(wolf_finial(), [(0, 0, 0, 0, 1.0)], var=0., emi=(.10, .055, .01)) for _ in s.ban]; s.an = [None]*2
    def rd(s, i, t):
        x, z, c, r = s.L_[i]; d = 18+s.V*t+.5*np.sin(t*.8+i*1.9); P = s.w[i].pose(d, t, gallop=1.); B = qsolve(HORSE, P); lod = 0 if i < 5 else 1; h = get(s.R, r, lod); up = [1.5, .45, .9] if i in s.bi else None; M, H = ride(h, B, P, lean=.26 if i else .16, ph=d/4.5*6.28+i, raise_r=up); return P, B, h, M, lod, c
    def update(s, t):
        s.actors = []; s.t = t
        for i, (x, z, c, r) in enumerate(s.L_):
            P, B, h, M, lod, c = s.rd(i, t); s.act(get(s.R, 'horse:'+c, lod), B); s.act(h, M, eye=(EYES[i % 10], .05, 0, .95), brow=(.35, -.25, 1.2), mouth=(0, .15 if i == 0 else 0, 1.))
            if i in s.bi: k = s.bi.index(i); w = ap(M[BX['faR']], h.j['hnd']*np.array([-1, 1, 1])); R_ = rz(.10)@rx(.10+.04*np.sin(t*7+i)); s.pl[k].M = trs(w, R_)@trs(v3(0, -1.0, 0)); top = w+R_@v3(0, 2.02, 0); s.fi[k].M = trs(top, R_@ry(np.pi/2)); s.an[k] = np.linspace(top-R_@v3(0, .18, 0), top-R_@v3(0, 1.18, 0), 12)
        def src(q): return [(VX-40+x+18+s.V*q-1.2, s.h(VX-22+x+s.V*q, VZ+z)+.1, VZ+z) for x, z, *_ in s.L_]
        s.part(Particles.dust(t, src, 1.8, 7, (.25, 2.1), (.62, .50, .38), .24, rise=1.3))
    def sim(s, t, dt):
        for k, c in enumerate(s.ban): c.step(s.an[k], (-8.5, .2, 1.2), dt, t)
    def cam(s, t): x = VX-40+18+s.V*t; k = shake(t, .07, 2.); u = ease(t/s.dur); X = x+lerp(6.4, 4.2, u); Z = VZ+lerp(4.6, 5.0, u); return dict(eye=(X+k[0], s.h(X, Z)+lerp(.62, .95, u)+k[1], Z), target=(x+lerp(-1.4, -.9, u), s.h(x, VZ)+1.75+k[1], VZ-.6), fov=lerp(42, 40, u))
    def shadow(s, t): return (VX-28+s.V*t, s.y0+1, VZ), 13
from engine.human import BONES as HB
BX = {b: i for i, b in enumerate(HB)}
class S505(Shot):
    """Знамя. Красный кушак мальчика — на древке, под золотой волчьей головой."""
    id = '505'; dur = 9.; LOOK = {**EPIC, 'sun': (.62, .20, -.62), 'cloud_sh': 0., 'exp': 1.0}
    def setup(s):
        W0 = Shot._world = Shot._world or World(); W0.mod = []; s.c = c = find_spot(W0, (-1500, -5200), 1050, .25); s.y0 = float(W0.glob([c[0]], [c[1]])[0]); s.terrain(s.LOOK['sun'], c, 1200., mods=[lambda x, z, y: lerp(y, s.y0+.12*fbm(x/3, z/3, 3, seed=2), sstep(12, 5, np.hypot(x-c[0], z-c[1])))]); s.sky = clouds(s.R, 21, .48, 'cumulus', s.LOOK['sun']); s.add_grass(c, n=60000, r0=5, rmax=60, h=(.14, .34), width=.0065); s.m = get(s.R, 'son9'); s.o = v3(c[0], s.y0, c[1]); s.pl = s.prop(pole(4.3), [(0, 0, 0, 0, 1)], var=0.); s.fi = s.prop(wolf_finial(), [(0, 0, 0, 0, 1.30)], var=0., emi=(.10, .055, .01)); s.ban = banner(s, 2.6, 1.55, BLUE, 34, 20); s.sa = sash(s, 1.7); s.cloths[-1].h = .13
    def rig(s, t): u = ease(clamp((t-.7)/3.2)); a = lerp(-1.12, -.045, u)+.015*np.sin(t*1.3)*u; base = s.o+lerp(v3(.34, .02, .72), v3(.10, .02, .40), u); return base, rz(-.03)@rx(lerp(-.62, -.02, u)+.012*np.sin(t*1.3)*u), u
    def update(s, t):
        s.actors = []; b, R_, u = s.rig(t); s.pl.M = trs(b, R_); top = b+R_@v3(0, 4.36, 0); s.fi.M = trs(top, R_@ry(np.pi/2+.35)); s.an = np.linspace(b+R_@v3(0, 4.05, 0), b+R_@v3(0, 2.55, 0), 20); s.an2 = np.linspace(b+R_@v3(0, 4.22, 0), b+R_@v3(0, 4.10, 0), 4); h = s.m; P = stand(h.j, s.o+v3(0, 0, -.05), .35, t, 1.5, lambda x, z: s.y0); q = smooth(1.2, 2.3, t); P.hand['L'] = b+R_@v3(0, lerp(1.12, 1.36, u), 0); P.hand['R'] = lerp(ap(hsolve(h.j, P)[BX['faR']], h.j['wri']*np.array([-1, 1, 1])), b+R_@v3(0, lerp(.95, 1.10, u), 0), q); P.spine = [.16*(1-u)-.02, .16, 0]; P.chest = [.02, .10, 0]; P.head = [-.05-.26*smooth(2.4, 4.0, t), .30-.2*u, 0]; P.neck = [-.10*u, 0, 0]; s.act(h, hsolve(h.j, P), eye=(0. if abs(t-2.) < .06 else .95, .2, .30*u, .95), brow=BROWS[9], mouth=(.10, 0, 1.))
    def sim(s, t, dt): w = np.array([6.6, .1, 1.6])*(1+.12*np.sin(t*1.1)); s.ban.step(s.an, w, dt, t); s.sa.step(s.an2, w*1.15, dt, t)
    def cam(s, t):
        o = s.o; u = ease(clamp((t-1.6)/6.4)); top = o+v3(.5, 4.2, .3); return dict(eye=lerp(o+v3(-.55, 1.50, 2.25), o+v3(-1.05, 2.15, 5.0), u)+shake(t, .012), target=lerp(o+v3(.12, 1.50, 0), top+v3(.45, -.78, 0), smooth(.0, .86, u)), fov=lerp(33, 38, u), near=.08)
    def shadow(s, t): return tuple(s.o+[.4, 2.2, 0]), 4.2
    def look(s, t): u = ease(clamp((t-1.6)/6.4)); return {**s.LOOK, 'dof': (lerp(2.3, 5.6, u), 1.6, 6, 1.6)}
class S506(Shot):
    """Род. Гребень холма: стяги, всадники, рассвет."""
    id = '506'; dur = 6.; LOOK = {**EPIC, 'sun': (.10, .10, -.99), 'cloud_sh': 0., 'rays': (.20, .12, .05), 'mist': (0, .05, 0, 0), 'grass_a': (.16, .17, .08), 'grass_b': (.26, .22, .10), 'sun_size': .0009}
    def setup(s):
        hill = lambda x, z, y: y+17*np.exp(-((z+70)/36)**2)*(1+.12*np.sin(x*.045+1)); s.terrain(s.LOOK['sun'], (0, -40), mods=[hill]); s.sky = clouds(s.R, 21, .5, 'cumulus', s.LOOK['sun']); s.add_grass((0, -40), n=90000, r0=10, rmax=75, h=(.2, .45), width=.0075); r = np.random.default_rng(6); ey = s.h(0, -26)+1.4; zz = np.linspace(-34, -100, 133); crest = lambda x: zz[np.argmax((s.W.h(np.full(133, float(x)), zz)-ey)/np.hypot(zz+26, x))]; s.rd = []
        for i, x in enumerate(np.linspace(-34, 34, 25)): s.rd.append((x+r.normal(0, .35), crest(x)+r.normal(0, .5)-.3, r.random(), ('bay', 'black', 'grey', 'dun', 'chest')[i % 5] if i != 12 else 'white', ('rider', 'son0', 'rider2', 'son7', 'rider', 'son3', 'rider2')[i % 7] if i != 12 else 'son9'))
        s.ix = [0, 3, 5, 8, 10, 12, 14, 16, 19, 21, 24]; s.ban = [banner(s, 1.9+(.6 if i == 12 else 0), 1.15+(.35 if i == 12 else 0), BLUE if k % 2 else (.44, .07, .05), 16, 10) for k, i in enumerate(s.ix)]; P = [(s.rd[i][0]+.55, s.h(s.rd[i][0], s.rd[i][1]), s.rd[i][1]+.2) for i in s.ix]; s.bp = P; s.prop(pole(4.6), [(*p, 0, 1.) for p in P], var=0.); s.prop(wolf_finial(), [(p[0], p[1]+4.65, p[2], .5, 1.45) for p in P], var=0., emi=(.08, .045, .01)); s.sm = r.random((40, 3))
        s.fr = s.prop(pole(4.2), [(-40+80*q[0], s.h(-40+80*q[0], -78-8*q[1])-1.5, -78-8*q[1], 0, 1.) for q in s.sm], var=0.)
    def update(s, t):
        s.actors = []
        for i, (x, z, u, c, r) in enumerate(s.rd):
            k = ('w', i); lod = 0 if i == 12 else 1
            if k not in s.cache: s.cache[k] = Walker(HORSE, Path([(x, z), (x+.1, z+8)]), s.h, stride=1.2)
            P = s.cache[k].pose(1.+u, t, settle=1.); P.nk1[0] += .10*np.sin(t*1.3+i*2)+.08*max(0, np.sin(t*2.1+i)); P.hd[1] = .2*np.sin(t*1.1+i*1.4); P.tail[0][1] += .3*np.sin(t*1.7+i); B = qsolve(HORSE, P); s.act(get(s.R, 'horse:'+c, lod), B); h = get(s.R, r, lod); s.act(h, ride(h, B, P, lean=.02)[0], brow=(.2, -.1, 1.1))
        s.part(Particles.smoke(t, (-20, s.h(0, -60)+.5, -66), 16, 12., .35, 60., (4., 12.), (1.6, 0, .4), (.95, .62, .40), .10, seed=2))
    def sim(s, t, dt):
        for k, (c, p) in enumerate(zip(s.ban, s.bp)): c.step(np.linspace((p[0], p[1]+4.4, p[2]), (p[0], p[1]+4.4-c.h, p[2]), 10), (5.6+np.sin(t+k), .1, 1.4), dt, t+k*2.3, iters=9)
    def cam(s, t): y = s.h(0, -30); return cam_path(t, s.dur, ((-9, s.h(-9, -30)+1.0, -30), (-4.5, s.h(0, -66)+3.0, -66)), ((3.5, s.h(3.5, -26)+2.2, -26), (1.0, s.h(0, -66)+3.7, -66)), (30, 26), e=soft, hand=.02)
class Peak(Shot):
    LOOK = {**EPIC, 'sun': (.46, .13, -.88), 'sun_col': (2.1, 1.30, .72), 'snow_col': (.74, .80, .94), 'cloud_sh': 0., 'amb_sky': (.34, .40, .58)}
    def top(s):
        W0 = Shot._world = Shot._world or World(); W0.mod = []; s.px, s.pz = W0.summit(); s.y0 = float(W0.glob([s.px], [s.pz])[0])+3.
        def m(x, z, y): r = np.hypot((x-s.px)/1.3, z-s.pz); y = lerp(y, s.y0-np.abs(r)*.16-.010*r*r+.30*fbm(x/2.4, z/2.4, 4, seed=7)+sstep(4.5, 13, r)*(3.6*fbm(x/11, z/11, 4, seed=31, mode='ridged')-1.9+1.1*fbm(x/3.1, z/3.1, 4, seed=32)), sstep(34, 7, r)); return y
        s.terrain(s.LOOK['sun'], (s.px, s.pz), 1100., mods=[m], data_fn=lambda x, z, y, n, d: np.concatenate([np.maximum(d[..., :1]*np.where(np.hypot(x-s.px, z-s.pz) < 6, .4, 1.)[..., None], (sstep(.86, .66, n[..., 1])*(np.hypot(x-s.px, z-s.pz) < 60))[..., None]), np.maximum(d[..., 1:2], (.85*sstep(.62, .84, n[..., 1])*(np.hypot(x-s.px, z-s.pz) < 45))[..., None]), d[..., 2:]], -1)); s.sky = clouds(s.R, 21, .5, 'cumulus', s.LOOK['sun']); r = np.random.default_rng(7); s.wf = get(s.R, 'wolf')
        s.prop(rock(9, (.21, .20, .23)), [(s.px-.15, s.y0-.62, s.pz-.05, .5, 1.75, .92)]+[(s.px+x, s.h(s.px+x, s.pz+z)-.12, s.pz+z, a, q) for x, z, a, q in zip(r.normal(0, 5, 26), r.normal(1, 4, 26), r.random(26)*6, .15+.8*r.random(26)**2) if np.hypot(x, z) > 2.4]+[(s.px+x, s.h(s.px+x, s.pz+z)-.35*q, s.pz+z, a, q) for x, z, a, q in zip(r.normal(0, 17, 70), r.normal(5, 17, 70), r.random(70)*6, .6+2.6*r.random(70)**2) if np.hypot(x, z) > 8.5], snow=.62); s.top_y = s.y0+.02
    def wolf(s, t, howl, x=0., z=0., yaw=0., tail=0.):
        """Стойка на вершине и вой: голова запрокидывается, горло открывается, рёбра работают."""
        g = lambda f: s.top_y; P = Pose((s.px+x, s.top_y, s.pz+z), yaw); fw = lambda a, b: P.pos+ry(yaw)@v3(a, 0, b); k = howl
        P.feet = {'FL': dict(p=fw(.088, .345), yaw=yaw), 'FR': dict(p=fw(-.088, .285), yaw=yaw), 'HL': dict(p=fw(.092, -.40), yaw=yaw), 'HR': dict(p=fw(-.092, -.50), yaw=yaw)}; P.nk1 = [.10-.62*k, .05*np.sin(t*.5)*(1-k), 0]; P.nk2 = [.02-.50*k, .10*np.sin(t*.5+.4)*(1-k), 0]; P.hd = [-.05-.14*k, .10*np.sin(t*.5+.7)*(1-k), 0]; P.jaw = .30*k*(1+.10*np.sin(t*5.5)); P.ear = [.10+.85*k]*2; P.breath = lerp(.016*np.sin(t*2.1), .035+.010*np.sin(t*4.7), k); P.che[0] = -.04*k; P.tail = [[.10+.05*np.sin(t*.9), .08*np.sin(t*.8)], [.05, .10*np.sin(t*.8-.5)], [0, .12*np.sin(t*.8-1.)]]; return P
    def shadow(s, t): return (s.px, s.y0+.5, s.pz), 6
class S507(Peak):
    """Вершина. Та же волчица, годы спустя. Она поднимает голову — и воет."""
    id = '507'; dur = 11.; HOWL = 6.6
    def setup(s): s.top(); s.w = Walker(WOLF, Path([(s.px-4.2, s.pz+1.2), (s.px-1.6, s.pz+.5), (s.px, s.pz)]), lambda x, z: s.top_y)
    def howl(s, t): return smooth(s.HOWL-1.1, s.HOWL+.35, t)
    def update(s, t):
        s.actors = []; k = s.howl(t); P = s.wolf(t, k, yaw=1.95); P.nk1[0] += .16*np.exp(-((t-s.HOWL+1.3)/.45)**2); B = qsolve(WOLF, P); s.act(s.wf, B, blink=lerp(.24, .97, smooth(s.HOWL-.5, s.HOWL+.1, t)) if abs(t-3.1) > .08 else 1., eye=1.1); c = s.cam(t); s.part(Particles.snow(t, c['eye'], norm(np.subtract(c['target'], c['eye'])), 420, 10., (2.6, .5), .008, (1.25, 1.0, .8), 9, .45, .75)); m = ap(B[5], (0, .985, .90)); a = lerp(.10, .30, k); s.part(Particles.smoke(t, tuple(m), 14, 1.9, lerp(.12, .65, k), .16, (.02, .30), (.55, 0, .1), (1.05, .88, .76), a, seed=6))
    def cam(s, t): o = v3(s.px, s.top_y, s.pz); u = soft(t/s.dur); k = smooth(s.HOWL-1.4, s.HOWL+1.2, t); return dict(eye=o+lerp(v3(.75, .62, 3.2), v3(1.25, .55, 2.75), u)+shake(t, .012), target=o+lerp(v3(.28, .80, 0), v3(.40, 1.06, 0), k), fov=lerp(34, 31, u), near=.08)
    def look(s, t): return {**s.LOOK, 'dof': (3.0, 1.2, 6, 1.6)}
class S508(Peak):
    """Камера отлетает. Волчица — точка над бесконечной степью. Вой. Темнота."""
    id = '508'; dur = 12.
    def setup(s): s.top()
    def update(s, t):
        s.actors = []; k = 1-.85*smooth(3.4, 5.0, t)+.85*smooth(6.0, 7.2, t); s.act(s.wf, qsolve(WOLF, s.wolf(t+11, min(1, k), yaw=2.55)), blink=.9); c = s.cam(t); s.part(Particles.snow(t, c['eye'], norm(np.subtract(c['target'], c['eye'])), 260, 12., (2.6, .5), .008, (1.25, 1.0, .8), 9, .45, .6))
        for i in range(7): a = t*.10+i*1.9; R_ = 60+22*i; s.part(Particles.smoke(t*.6+i*4, (s.px+np.cos(a)*R_*3, s.y0-130-12*i, s.pz-np.sin(a)*R_*3-150), 5, 40., .5, 160., (40, 95), (3.5, 0, 1.), (1.0, .82, .74), .16, seed=i))
    def cam(s, t): o = v3(s.px, s.top_y, s.pz); u = t/s.dur; q = u*u*(3-2*u)*.75+.25*u*u; d = 3.4*np.exp(q*3.55); a = .28+.42*q; return dict(eye=o+v3(np.sin(a)*d, .95+d*.105+d*d*.00075, np.cos(a)*d), target=o+v3(0, .72+d*.035, 0)+v3(0, 0, -1)*d*.5, fov=lerp(36, 46, q), near=.2)
    def look(s, t): return {**s.LOOK, 'fade': smooth(9.6, 11.9, t)}
SHOTS = [S501, S502, S503, S504, S505, S506, S507, S508]
