"""СЦЕНА 4. Пещера: рождение рода. Подача мифологическая: огонь, тени, рассвет."""
from engine.stage import *
from ..cast import get, BROWS, EYES
from ..looks import *
CX, CZ = 140., -5460.
FUR = (.30, .25, .20)
def pelt(col=FUR, seed=0):
    """Шкура-подстилка."""
    m = MeshB(); a = np.linspace(0, 2*np.pi, 40, endpoint=False); r = 1+.16*np.sin(a*2+seed)+.10*np.sin(a*5+seed*2)+.05*np.sin(a*11); V = [(0, .05, 0)]+[(np.cos(q)*R_*k, h, np.sin(q)*R_*.72*k) for k, h in ((.55, .045), (.9, .035), (1., .0)) for q, R_ in zip(a, r)]; f = [[0, 1+(i+1) % 40, 1+i] for i in range(40)]
    for k in (0, 1):
        for i in range(40): p, q = 1+k*40+i, 1+k*40+(i+1) % 40; f += [[p, q, q+40], [p, q+40, p+40]]
    V = np.array(V); m.add(V, f, np.array(col)*(1+.5*fbm(V[:, 0]*7, V[:, 2]*7, 3, seed=seed))[:, None]); return m
class Cave(Shot):
    LOOK = {**CAVE, 'sun': (.10, .13, .98)}; FIRE = (0., 0.); outside = False
    def den(s, fire=True, grass=False):
        W0 = Shot._world = Shot._world or World(); W0.mod = []; s.y0 = float(W0.glob([CX], [CZ])[0])
        def m(x, z, y):
            dz = z-CZ; r = np.hypot((x-CX)/1.15, np.where(dz < 0, dz*.9, np.maximum(0, dz-30)*.9)); y = lerp(y, s.y0-.5+.43*sstep(9., 13.6, dz)-.040*np.maximum(0, dz-14)+.22*fbm(x/5, z/5, 3, seed=4)*sstep(15, 20, dz), sstep(34, 15, r)); back = sstep(-6, -34, z-CZ+.16*np.abs(x-CX))+.0; side_ = sstep(9, 30, np.abs(x-CX))*sstep(20, 2, z-CZ); return y+(58*back+26*side_*(1-back))*(1+.35*fbm(x/14, z/14, 4, seed=77))*sstep(170, 90, np.hypot(x-CX, z-CZ))
        s.terrain(s.LOOK['sun'], (CX, CZ+4), 900., mods=[m]); Y = s.y0; s.cv = s.prop(cave(), [(CX, Y, CZ, 0, 1.)], var=0., name='prop'); fx, fz = s.FIRE; s.f = v3(CX+fx, Y+.02, CZ+fz); s.floor = lambda x, z: Y+.10*float(fbm(np.array([(x-CX)/1.6]), np.array([(z-CZ)/1.6]), 4, seed=14)[0])+.8*float(sstep(7.6, 10.5, np.hypot(x-CX, (z-CZ)*.86)))*(z-CZ < 7)
        if fire: s.prop(firewood(), [(*s.f, 0, 1.25)], var=.1)
        r = np.random.default_rng(3); s.prop(rock(4, (.27, .235, .215)), [(CX+x, Y-.05, CZ+z, a, q) for x, z, a, q in zip(9.2*np.cos(np.arange(40)*2.4)*(.72+.2*r.random(40)), 10*np.sin(np.arange(40)*2.4)*(.72+.2*r.random(40)), r.random(40)*6, .10+.55*r.random(40)**2) if not (abs(x) < 3 and z > 0)])
    def fire(s, t, k=1., i=0):
        s.part(Particles.flames(t, tuple(s.f+[0, .10, 0]), 1.05*k)); s.part(Particles.sparks(t, tuple(s.f+[0, .5, 0]), int(46*k), 2.6, 1.1, .5, .009)); s.part(Particles.smoke(t, tuple(s.f+[0, 1.2, 0]), 12, 7., .55, .7, (.2, 1.6), (.1, 0, .3), (.16, .13, .12), .22, seed=3))
    def light(s, t, k=1., rad=9.): q = flick(t); return [(tuple(s.f+[.05*np.sin(t*7), .85, .05*np.cos(t*9)]), rad, tuple(np.array((1.9, .92, .36))*q*k))]
    def P(s, x, z, y=0.): return v3(CX+x, s.floor(CX+x, CZ+z)+y, CZ+z)
    def look(s, t): return {**s.LOOK, 'pl': s.light(t)}
class S401(Cave):
    """Высокогорье, ночь. Тёплый свет из глубины горы. Мужчина и волчица входят."""
    id = '401'; dur = 8.; LOOK = {**NIGHT, 'sun': (-.50, .50, .72), 'snow_add': .22, 'haze_d': .0016, 'exp': 1.1, 'sat': .92}
    def setup(s):
        s.den(); s.sky = clouds(s.R, 14, .30, 'streak', s.LOOK['sun']); r = np.random.default_rng(8); K = []
        for x, z, q in [(-7.4, 11.4, 4.6), (7.2, 11.0, 4.4), (-4.9, 13.0, 1.9), (5.0, 12.8, 1.7), (0.2, 10.2, 0), (-11, 9, 5.5), (11.5, 8.6, 5.6), (-15, 13, 3.), (15, 14, 2.6)]:
            if q: K.append((CX+x, s.y0-.6, CZ+z, r.random()*6, q, q*1.25))
        s.prop(rock(6, (.25, .24, .26)), K, snow=.55); s.prop(rock(12, (.25, .24, .26)), [(CX-.3, s.y0+6.3, CZ+11.2, .3, 6.2, 3.4), (CX-6.5, s.y0+7.4, CZ+8.8, 1.3, 5.2, 5.), (CX+6.2, s.y0+7.6, CZ+8.2, 2.3, 5.4, 5.)], snow=.55); s.prop(rock(3, (.25, .24, .26)), [(CX+x, s.h(CX+x, CZ+z)-.05, CZ+z, a, q) for x, z, a, q in zip(r.uniform(-16, 16, 70), r.uniform(13.5, 36, 70), r.random(70)*6, .06+.7*r.random(70)**3) if abs(x) > 1.8], snow=.5)
        s.g = lambda x, z: lerp(max(s.h(x, z), s.floor(x, z)), s.h(x, z), float(sstep(12.9, 14.6, z-CZ))); s.wf = get(s.R, 'wolf'); s.m = get(s.R, 'man'); p = [(.9, 31), (.5, 24), (.1, 17), (0, 8), (0, 2)]; s.w = Walker(WOLF, Path([(CX+a-.55, CZ+b) for a, b in p]), s.g); s.hw = HWalker(s.m.j, Path([(CX+a+.35, CZ+b) for a, b in p]), s.g); s.prop(larch(3, dead=True), [(CX+x, s.h(CX+x, CZ+z)-.1, CZ+z, a, q) for x, z, a, q in ((-10, 21, 1, .9), (12, 24, 2, .8), (-14, 29, 3, 1.1), (15.5, 31, 4, 1.))], snow=.6, sway=.002)
    def update(s, t):
        s.actors = []; d = 5.2+1.0*t; P = s.w.pose(d, t); P.hd[1] += .3*smooth(3, 4, t)*(1-smooth(5, 6, t)); s.act(s.wf, qsolve(WOLF, P)); s.act(s.m, hsolve(s.m.j, s.hw.pose(d+.2, t))); c = s.cam(t); s.part(Particles.snow(t, c['eye'], norm(np.subtract(c['target'], c['eye'])), 900, 13., (.6, .2), .012, (.60, .70, .95), 9, .6, .8)); s.fire(t, 1.4)
    def cam(s, t): return cam_path(t, s.dur, ((CX+3.6, s.y0+2.4, CZ+37), (CX, s.y0+3.4, CZ+12)), ((CX+1.5, s.y0+1.75, CZ+30.5), (CX, s.y0+2.5, CZ+10)), (36, 32), e=soft, hand=.02)
    def shadow(s, t): return (CX, s.y0+1.5, CZ+22), 11
    def look(s, t): return {**s.LOOK, 'pl': [*s.light(t, .9, 12.), (tuple(s.f+[0, 1.6, 9.5]), 8.5, tuple(np.array((1.35, .60, .21))*flick(t)))]}
class S402(Cave):
    """Десять младенцев у огня, под боком волчицы."""
    id = '402'; dur = 8.5; FIRE = (2.05, .15); BP = [(-1.34, 1.72), (-1.00, 1.60), (-.66, 1.66), (-.32, 1.58), (.02, 1.68), (-1.18, 2.18), (-.84, 2.12), (-.50, 2.17), (-.16, 2.11), (.18, 2.18)]
    def setup(s):
        s.den(); s.sky = clouds(s.R, 14, .3, 'streak', s.LOOK['sun']); s.wf = get(s.R, 'wolf'); s.m = get(s.R, 'man'); s.bs = []; 
        s.prop(pelt((.13, .10, .085), 1), [(*s.P(-.35, 2.3, .015), 0, 2.5, 1.)], var=.1); s.prop(pelt((.16, .125, .10), 5), [(*s.P(1.62, 2.05, .02), .4, 1.0, 1.)], var=.1); s.prop(rock(5, (.20, .17, .155)), [(*s.P(x, z, -.12), a, q, w) for x, z, a, q, w in ((-.9, 4.15, 1., .85, .62), (.55, 4.5, 2.4, 1.05, .85), (-2.3, 4.7, .3, .9, .95), (1.9, 4.0, 4., .55, .45), (-1.7, 3.75, 5., .32, .26))]); s.ns = s.P(-.42, 2.02, .035); s.bs = [s.prop(nest(), [(*s.ns, 0, 1.)], var=0.)]
    def update(s, t):
        s.actors = []; P = lie_wolf((CX-.10, CZ+2.92), -np.pi/2, lambda x, z: s.y0+.04, t, .36, (.06+.08*np.sin(t*.5), .26), side=-1, br=.30); q = np.sin(t*.55-.6); P.nk2[1] += .35*q; P.hd[1] += .30*q; P.ear = [.4*np.exp(-((t-2.1)/.12)**2), .4*np.exp(-((t-5.4)/.12)**2)]; s.act(s.wf, qsolve(WOLF, P), blink=1. if min(abs(t-3.), abs(t-6.6)) < .08 else .38, eye=1.1)
        S = sit(s.m.j, s.m.k, (CX+1.62, CZ+2.05), -2.25, s.y0+.05, t, .16, True, .22); S.hand['R'] = lerp(S.hand['R'], s.f+[.05, .50, .62], smooth(.6, 2., t)*(1-smooth(3.4, 4.6, t))); S.head[1] += .35*smooth(4.4, 5.6, t); S.head[0] += .16; s.act(s.m, hsolve(s.m.j, S), eye=(1., -.1, -.4, .95), brow=(-.05, .1, 1.1), mouth=(.35, 0, 1.)); s.fire(t, .75)
        for b in s.bs: k = 1+.022*np.sin(t*2*np.pi*.42); b.M = trs(s.ns)@trs(s=(1, k, 1))@trs(-s.ns)
    def cam(s, t): return cam_path(t, s.dur, ((CX-1.55, s.y0+1.18, CZ-.95), (CX+.10, s.y0+.44, CZ+2.2)), ((CX-.75, s.y0+1.00, CZ+.02), (CX-.38, s.y0+.36, CZ+2.4)), (36, 33), e=soft)
    def look(s, t): return {**s.LOOK, 'zen': (.03, .05, .13), 'hor': (.07, .10, .20), 'pl': [*s.light(t, .52, 4.3), ((CX-1.9, s.y0+1.3, CZ-.8), 4.2, tuple(np.array((.34, .20, .12))*flick(t, 2)))], 'dof': (3.1, 1.3, 5, 1.6), 'rim': (.9, .5, .25)}
class S403(Shot):
    """Тени на стене: дети выбегают из тени волчицы, становятся юношами, мужчинами."""
    id = '403'; dur = 8.; world = False; LOOK = {**CAVE, 'dof': (3.2, 1.0, 5, 1.6), 'con': .42, 'exp': 1.15}; CUT = (2.75, 5.35)
    def setup(s):
        n, m_ = 120, 60; X, Y = np.meshgrid(np.linspace(-9, 9, n), np.linspace(-1.5, 6.5, m_), indexing='ij'); Z = .05*fbm(X*.9, Y*.9, 4, seed=3)+.018*fbm(X*5, Y*5, 3, seed=4)-.02; q = np.arange(n*m_).reshape(n, m_); f = np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, :-1], q[1:, 1:], q[:-1, 1:]], -1).reshape(-1, 3); m = MeshB(); c = np.array([.40, .335, .30])*(1+.35*fbm(X.ravel()*.5, Y.ravel()*1.3, 4, seed=5)+.18*fbm(X.ravel()*4, Y.ravel()*4, 3, seed=6))[:, None]; m.add(np.stack([X, Y, Z], -1).reshape(-1, 3), f, c); s.prop(m, [(0, 0, 0, 0, 1.)], var=0.); s.prop(firewood(), [(.4, -1.08, 3.0, 0, 1.0)])
        s.wf = get(s.R, 'wolf'); s.w = Walker(WOLF, Path([(0, 0), (4, 0)]), lambda x, z: 0.); s.sets = [['boy5', 'kid2']*5, ['boy10', 'youth', 'boy10', 'youth', 'boy10', 'youth', 'boy10', 'youth', 'youth', 'boy10'], [f'son{i}' for i in range(10)]]; s.V = (1.75, 1.65, 1.35); s.W2 = [[HWalker(get(s.R, a, 1).j, Path([(-20, 0), (30, 0)]), lambda x, z: 0., stride=k) for a in S] for S, k in zip(s.sets, (1.15, 1.55, None))]; s.sp = pole(2.3); s.st = 0
        s.poles = s.prop(pole(2.5), [(0, -99, 0, 0, 1.)], var=0.)
    def update(s, t):
        s.actors = []; q = flick(t); sc = 1.52*(1+.012*(q-1)*4); dark = dict(uLit=0., uAmbSky=(.030, .013, .009), uAmbGnd=(.030, .013, .009), uSunCol=(0, 0, 0), uPLC=[[0, 0, 0]]*4, uRim=(0, 0, 0)); T = lambda x, z, k=1.: np.array([[sc*k, 0, 0, x], [0, sc*k, 0, .02+.03*(q-1)], [0, 0, .004, z], [0, 0, 0, 1.]])@np.eye(4)
        P = s.w.pose(1.0, t, settle=1.); P.yaw = np.pi/2; P.nk1[0] -= .12+.05*np.sin(t*.7); P.hd[0] += .08; P.nk1[1] = .1*np.sin(t*.6); P.tail[0][1] = .2*np.sin(t*.9); B = qsolve(WOLF, P); s.act(s.wf, np.einsum('ij,bjk->bik', T(-3.3-1.0*sc*1.3, .13, 1.32), B), eye=0., blink=1., **dark)
        i = s.st; S = s.sets[i]; W2 = s.W2[i]; it = []; t0 = (0, s.CUT[0], s.CUT[1])[i]; gap = (.62, .80, .92)[i]; lead = (.8, 3.3, 3.5)[i]
        for n, (a, w) in enumerate(zip(S, W2)):
            u = lead+s.V[i]*(t-t0)-gap*n; x = u
            if x < -2.2 or x > 4.6: continue
            H = w.pose(20+x, t, arms=1.5 if i == 0 else 1.1); H.pos[0] = x; 
            for f in 'LR': H.feet[f]['p'] = H.feet[f]['p']-[20-20, 0, 0]
            h = get(s.R, a, 1); hop = (.10*abs(np.sin(t*5.2+n*1.7)) if i == 0 else 0.)
            if i == 0 and n % 3 == 1: H.arm['L'] = [2.6+.3*np.sin(t*6+n), .3, .4]
            if i > 0 and n % 2 == 0: H.arm['R'] = [.75, .05, 1.35]
            for f in 'LR': H.feet[f]['p'][1] += hop*0
            Bh = hsolve(h.j, H); Bh = np.einsum('ij,bjk->bik', T(-2.2, .10+.003*n), Bh); s.act(h, Bh, eye=(0, 0, 0, 1.), **dark)
        s.part(Particles.flames(t, (.4, -1.02, 3.0), 1.6)); s.part(Particles.sparks(t, (.4, -.6, 3.0), 60, 2.6, 1.3, .9, .008))
    def cam(s, t): u = t/s.dur; return dict(eye=(-.9+1.3*soft(u), 1.45, 6.6-.5*u), target=(-.7+1.4*soft(u), 1.42, 0), fov=40)
    def look(s, t): q = flick(t); z = sum(np.exp(-((t-c)/.22)**2) for c in s.CUT); return {**s.LOOK, 'pl': [((.4+.06*np.sin(t*7), -.35, 3.0), 9.5, tuple(np.array((3.2, 1.45, .50))*q*(1+.9*z)))]}
    def frame(s, t):
        k = sum(t > c for c in s.CUT); s.st = k; A = Shot.frame(s, t)
        for i, c in enumerate(s.CUT):
            if abs(t-c) < .30: w = smooth(-.30, .30, t-c); s.st = i+(0 if k > i else 1); B_ = Shot.frame(s, t); a, b = (B_, A) if k > i else (A, B_); return np.clip(a*(1-w)+b*w, 0, 255).astype('u1')
        return A
class S404(Cave):
    """Десять братьев у огня. В проёме пещеры встаёт солнце."""
    id = '404'; dur = 7.5; LOOK = {**CAVE, 'sun': (.10, .105, .99), 'sun_col': (1.55, .90, .46), 'zen': (.10, .18, .36), 'hor': (.70, .46, .30), 'glow': (.60, .30, .12), 'haze': (.50, .48, .62), 'haze_sun': (.85, .50, .27), 'haze_d': .00011, 'cloud': (.0005, .9, .1, 1), 'cloud_lit': (.85, .56, .40), 'cloud_dark': (.38, .36, .48), 'amb_sky': (.12, .11, .14), 'amb_gnd': (.075, .06, .06), 'rays': (.30, .17, .08), 'rim': (1.5, .95, .5), 'cloud_sh': .0}
    ST = [(-2.75, 1.9, 0), (-1.95, 2.7, 0), (-1.05, 3.1, 0), (1.0, 3.2, 0), (1.95, 2.75, 0), (2.8, 1.95, 0), (-2.35, .55, 1), (-1.35, 1.65, 1), (1.45, 1.6, 1), (.0, 3.5, 0)]
    def setup(s): s.den(); s.sky = clouds(s.R, 21, .42, 'cumulus', s.LOOK['sun']); s.S = [get(s.R, f'son{i}') for i in range(10)]; s.wf = get(s.R, 'wolf'); s.prop(pelt(FUR, 1), [(*s.P(x, z, .0), a, .62) for x, z, a in ((-2.35, .55, 0), (-1.35, 1.65, 1), (1.45, 1.6, 2), (2.5, .4, 1.))])
    def update(s, t):
        s.actors = []
        for i, (x, z, st) in enumerate(s.ST):
            h = s.S[i]; yaw = np.arctan2(-x, -z)+.12*np.sin(i*2.); p = s.P(x, z); tw = smooth(3.6+.12*i, 5.2+.12*i, t)
            if st: H = sit(h.j, h.k, (p[0], p[2]), yaw, s.y0+.05, t, seed=i)
            else: H = stand(h.j, p, yaw, t, 1.15, s.floor); H.chest[1] += .5*tw*np.sign(-x if x else 1); H.arm['L'] = [.35, .12, 1.45] if i % 3 == 0 else H.arm['L']; H.arm['R'] = [.40, .10, 1.55] if i % 3 == 0 else H.arm['R']
            H.head[1] += .10*np.sin(t*.5+i)+.55*tw*(1 if x < 0 else -1)*(0 if st else 1); H.head[0] += .10*(1-tw); s.act(h, hsolve(h.j, H), eye=(0. if abs((t+i*.77) % 3.1-1.5) < .06 else EYES[i], 0, -.1, .95), brow=BROWS[i], mouth=(.1, 0, 1.))
        P = lie_wolf((CX+2.55, CZ+.45), -2.1, lambda x, z: s.y0+.03, t, .30, (.05, .10), side=1, br=.3); P.nk1[1] *= .4; P.nk2[1] *= .3; s.act(s.wf, qsolve(WOLF, P), blink=.3); s.fire(t, .8)
    def look(s, t): return {**s.LOOK, 'pl': s.light(t, .72, 8.)}
    def cam(s, t): return cam_path(t, s.dur, ((CX-.9, s.y0+1.05, CZ-6.4), (CX, s.y0+1.75, CZ+5)), ((CX-.15, s.y0+1.25, CZ-3.3), (CX+.05, s.y0+1.62, CZ+5)), (42, 40), e=ease)
    def shadow(s, t): return (CX, s.y0+2.5, CZ+3), 14
class S405(S404):
    """Лица. Десять характеров. Последний — Ашина."""
    id = '405'; dur = 10.; DX = .66
    def setup(s): s.den(fire=False); s.f = v3(CX, s.y0-.4, CZ-1.8); s.sky = clouds(s.R, 21, .42, 'cumulus', s.LOOK['sun']); s.S = [get(s.R, f'son{i}') for i in range(10)]; s.wf = get(s.R, 'wolf'); s.X = [(i-4.5)*s.DX+(.18 if i == 9 else 0) for i in range(10)]
    def camx(s, t): return lerp(s.X[0]-.15, s.X[9]+.06, ease(clamp(t/6.7))*.75+.25*clamp(t/6.7))
    def update(s, t):
        s.actors = []; cx = s.camx(t)
        for i, x in enumerate(s.X):
            z = 1.6+.16*np.sin(i*2.6)-(.30*smooth(6.2, 7.6, t)+.02 if i == 9 else 0); near = np.exp(-((x-cx)/.55)**2); yaw = np.pi+.22*np.sin(i*1.9)*(1-near*.5); h = s.S[i]; H = stand(h.j, s.P(x, z), yaw, t, 1.1, s.floor); H.pos[1] = s.y0; 
            for f in 'LR': H.feet[f]['p'][1] = s.y0
            up = smooth(-.75, .05, cx-x); H.head[0] += .26*(1-up); H.head[1] += -.35*(x-cx)*near*.6+.05*np.sin(t*.8+i); e = EYES[i]*lerp(.55, 1., up); 
            if i == 9: r = smooth(6.8, 8.0, t); H.head[0] += .14*(1-r)-.06*r; H.neck[0] -= .05*r; H.chest[0] -= .04*r
            s.act(h, hsolve(h.j, H), eye=(0. if abs((t+i*1.37) % 3.7-1.2) < .065 else e, .3*(x-cx)*near if i < 9 else 0, -.12*(1-up)+.05, .95), brow=BROWS[i], mouth=((.05, -.1, .2, -.25, .1, .3, 0, -.15, .2, .12)[i], 0, 1.))
        P = Pose((CX+s.X[9]+1.05, s.y0, CZ+2.15), np.pi+.35); P.feet = {f: dict(p=v3(*(P.pos+ry(P.yaw)@v3((.092 if f[1] == 'L' else -.092), 0, .335 if f[0] == 'F' else -.465))), yaw=P.yaw) for f in ('FL', 'FR', 'HL', 'HR')}; P.nk1[1] = P.nk2[1] = .12; P.hd[1] = .15+.1*np.sin(t*.7); P.nk1[0] = .05-.12*smooth(7, 8.4, t); P.breath = .02*np.sin(t*2.2); s.act(s.wf, qsolve(WOLF, P), blink=1. if abs(t-8.3) < .08 else .22); s.part(Particles.sparks(t, (CX+cx, s.y0+.3, CZ-.2), 40, 3.4, .75, 2.4, .006))
    def cam(s, t):
        x = s.camx(t); hh = [h.j['neck'][1]+.11*h.k for h in s.S]; y = np.interp(x, s.X, hh); y = lerp(1.60, y, .6)+.02; q = smooth(6.4, 10, t); return dict(eye=(CX+x-.10*(1-q)+.04, s.y0+y-.02-.03*q, CZ+.02-.10*q+.26*0), target=(CX+x+.02, s.y0+y+.015*q, CZ+1.6), fov=lerp(26, 22.5, q), near=.05)
    def look(s, t): x = s.camx(t); return {**s.LOOK, 'dof': (1.52-.18*smooth(6.4, 7.6, t), .42, 9, 2.2), 'pl': [((CX+x-.7, s.y0+.55, CZ-.5), 5.5, tuple(np.array((1.15, .60, .28))*flick(t))), ((CX+x+1.6, s.y0+1.2, CZ-1.2), 6., (.26, .18, .14))], 'rays': (.16, .09, .04)}
SHOTS = [S401, S402, S403, S404, S405]
