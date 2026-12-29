"""СЦЕНА 3. Годы пути: степь, лес, перевал, ночь, четыре времени года."""
from engine.stage import *
from ..cast import get
from ..looks import *
OX, OZ = VALLEY
def xz(*p): return [(OX+a, OZ+b) for a, b in p]
class Way(Shot):
    """Общая основа: волчица ведёт, ребёнок идёт следом. Местные координаты (x — вперёд, z — к камере)."""
    v = .95; X0 = 0.; back = 1.15; side = .10; who = 'boy5'; org = (OX, OZ)
    def L(s, x, z, y=0.): return v3(s.org[0]+x, s.h(s.org[0]+x, s.org[1]+z)+y, s.org[1]+z)
    def walkers(s, pts, dz=.0, **k):
        P = [(s.org[0]+a, s.org[1]+b) for a, b in pts]; s.wf = get(s.R, 'wolf'); s.w = Walker(WOLF, Path(P), s.h, **k); s.b = get(s.R, s.who); s.hw = HWalker(s.b.j, Path([(a, b+dz) for a, b in P]), s.h)
    def trees(s, items, col, seed=0, n=3, **k): return [s.prop(larch(seed+i, col, **k.pop('mk', {})) if False else larch(seed+i, col, dead=k.get('dead', False)), [it for j, it in enumerate(items) if j % n == i], var=.30, sway=.0016, snow=k.get('snow', 0.)) for i in range(n)]
class S301(Way):
    """Осенняя долина. Волчица впереди, мальчик — в её следах. Она оборачивается."""
    id = '301'; dur = 9.; LOOK = {**AUTUMN, 'sun': (.74, .36, .44), 'grass_a': (.33, .26, .11), 'grass_b': (.44, .33, .15), 'tip': (.66, .52, .27), 'sun_col': (1.70, 1.30, .88), 'sat': 1.02}
    def setup(s):
        r = np.random.default_rng(5); s.terrain(s.LOOK['sun'], (OX+6, OZ)); s.sky = clouds(s.R, 21, .46, 'cumulus', s.LOOK['sun']); s.add_grass((OX+6, OZ-1), n=150000, r0=9, rmax=95, h=(.14, .34), width=.0065, mask=lambda x, z: (z-OZ < 3.1) | ((r.random(np.shape(x)) < .40) & (z-OZ < 4.4))); r = np.random.default_rng(5); s.walkers([(-8, .2), (0, 0), (8, -.6), (17, -2.6), (26, -6)], dz=.05); r = np.random.default_rng(5)
        s.prop(rock(7), [(*s.L(x, z, -.05), a, q) for x, z, a, q in zip(r.uniform(-20, 50, 46), r.uniform(-60, -4, 46), r.random(46)*6, .15+1.1*r.random(46)**3)], snow=.0); T = [(*s.L(x, z, -.1), a, q) for x, z, a, q in zip(r.uniform(-70, 110, 60), r.uniform(-150, -55, 60), r.random(60)*6, .8+.7*r.random(60))]; s.trees(T, (.46, .26, .055), 3)
    def update(s, t):
        s.actors = []; d = 8+s.v*t; P = s.w.pose(d, t); lb = smooth(3.0, 4.0, t)*(1-smooth(5.6, 6.7, t)); P.nk1[1] += .55*lb; P.nk2[1] += .65*lb; P.hd[1] += .55*lb; P.nk1[0] += .10-.10*lb; P.hd[0] += .06*lb; P.hd[2] += .10*lb; P.ear = [.1*lb, .3*lb]; s.act(s.wf, qsolve(WOLF, P), gaze=(.1*lb, 0), blink=1. if abs(t-6.2) < .07 else .2); s.wp = P.pos
        H = s.hw.pose(d-1.35, t); H.head[0] += -.10-.12*lb; s.act(s.b, hsolve(s.b.j, H), mouth=(.1+.4*smooth(4.4, 5.2, t), .05, .9), eye=(0. if abs(t-2.2) < .07 else 1., 0, .2, 1.15)); c = s.cam(t); s.part(Particles.snow(t, c['eye'], norm(np.subtract(c['target'], c['eye'])), 70, 14., (1.5, .3), .020, (.72, .42, .10), 4, .35, .9))
    def cam(s, t):
        x = s.v*t; u = smooth(5.2, 9., t); a = lerp(.05, -1.12, u); R_ = lerp(6.2, 7.4, ease(t/9)); c = s.L(x-.4+1.2*u, -.1-.9*u); return dict(eye=c+v3(np.sin(a)*R_, lerp(.95, 1.55, u)+shake(t, .02)[1], np.cos(a)*R_), target=c+v3(.25, lerp(.98, 1.32, u), 0), fov=lerp(31, 37, u))
    def shadow(s, t): return s.L(s.v*t-.2, 0, .5), 4.5
    def look(s, t): p = s.L(s.v*t, 0); return {**s.LOOK, 'dof': (6.4, 7., 5, 1.6)}
class S302(Way):
    """Лиственничный лес. Столбы света. Мальчик держится за шерсть."""
    id = '302'; dur = 6.; v = .85; LOOK = {**FOREST, 'sun': (-.62, .50, -.52), 'amb_sky': (.36, .44, .40), 'amb_gnd': (.20, .22, .14), 'rim': (1.7, 1.3, .7), 'exp': 1.04, 'con': .36, 'sat': .84, 'grass_a': (.135, .165, .085), 'grass_b': (.27, .25, .13), 'tip': (.46, .42, .22)}
    def setup(s):
        r = np.random.default_rng(12); s.terrain(s.LOOK['sun'], (OX+2, OZ), data_fn=lambda x, z, y, n, d: np.concatenate([d[..., :2], np.maximum(d[..., 2:3], .52*sstep(1.6, .5, np.abs(z-OZ))[..., None]), d[..., 3:]], -1)); s.sky = clouds(s.R, 5, .3, 'cumulus', s.LOOK['sun']); s.add_grass((OX+2, OZ+1), n=90000, r0=7, rmax=48, h=(.10, .30), width=.007); s.walkers([(-9, 0), (0, 0), (9, 0), (20, 0)], dz=.44)
        T = [(x, z) for x, z in zip(r.uniform(-46, 52, 420), r.uniform(-70, 3.4, 420)) if abs(z) > 1.7]; K = []
        for x, z in T:
            if all(np.hypot(x-a, z-b) > 3.0 for a, b in K): K.append((x, z))
        s.trees([(*s.L(x, z, -.1), a, q, q*1.25) for (x, z), a, q in zip(K[:150], r.random(200)*6, .9+.7*r.random(200))], (.30, .29, .075), 8); s.fg = s.prop(larch(2, (.34, .34, .09)), [(*s.L(-1.6, 2.9, -.1), 1., .62, 1.5), (*s.L(5.6, 2.5, -.1), 2., .55, 1.4)], var=.2, sway=.0016); s.prop(rock(3, (.20, .24, .17)), [(*s.L(x, z, -.08), a, q) for x, z, a, q in zip(r.uniform(-14, 22, 30), r.uniform(-14, -1.8, 30), r.random(30)*6, .12+.5*r.random(30)**2)])
    def update(s, t):
        s.actors = []; d = 8.2+s.v*t; P = s.w.pose(d, t); P.nk1[0] += .08; P.hd[1] += .25*np.sin(t*.9+.5); B = qsolve(WOLF, P); s.act(s.wf, B, blink=1. if abs(t-3.3) < .07 else .2); H = s.hw.pose(d-.12, t, arms=.6); H.hand['R'] = ap(B[1], (.085, .865, -.12)); H.head = [-.18, -.30-.2*np.sin(t*.7), 0]; s.act(s.b, hsolve(s.b.j, H), eye=(0. if abs(t-4.3) < .07 else 1., -.25, .35, 1.2), mouth=(.35, .06, .9)); c = s.cam(t); s.part(Particles.snow(t, c['eye'], norm(np.subtract(c['target'], c['eye'])), 260, 9., (.18, .1), .007, (1.5, 1.2, .6), 7, .10, .55))
    def cam(s, t): x = s.v*t; return dict(eye=s.L(1.9+.62*x, 5.6, 1.05)+shake(t, .02), target=s.L(-.4+.92*x, 0, .74), fov=34)
    def shadow(s, t): return s.L(s.v*t-.4, .5, 1.), 7.
    def look(s, t): return {**s.LOOK, 'dof': (5.8, 3.2, 6, 1.6)}
class S303(Way):
    """Снежный перевал. Буран. Она закрывает его собой."""
    id = '303'; dur = 8.; v = .56; LOOK = {**BLIZZ, 'sun': (.3, .5, -.6)}
    def setup(s):
        W0 = World() if Shot._world is None else Shot._world; Shot._world = W0; W0.mod = []; s.org = o = find_spot(W0, (900, -5200), 1560, .30); gg = W0.glob([o[0], o[0]+60, o[0]-60], [o[1]]*3); y0 = float(gg[0]); gx = clamp((gg[1]-gg[2])/120, -.10, .10); m = lambda x, z, y: lerp(y, y0+gx*(x-o[0])+.35*fbm(x/9, z/9, 3, seed=44)+.10*fbm(x/2.2, z/2.2, 2, seed=45)+2.6*sstep(6, 34, -(z-o[1]))*(1+.5*fbm(x/11, z/11, 3, seed=8)), sstep(70, 34, np.hypot(x-o[0], z-o[1])))
        s.terrain(s.LOOK['sun'], o, 700., mods=[m]); s.sky = clouds(s.R, 31, .85, 'storm', s.LOOK['sun']); s.walkers([(-8, 0), (0, 0), (8, .2), (16, .6)], dz=.46); r = np.random.default_rng(2); s.prop(rock(9, (.20, .21, .25)), [(*s.L(x, z, -.15), a, q) for x, z, a, q in zip(r.uniform(-14, 22, 26), r.uniform(-26, -3.4, 26), r.random(26)*6, .3+1.6*r.random(26)**2)], snow=.75); m = MeshB(); m.tube([(0, 0, 0), (0, .012, 0)], (.055, .050), (.44, .50, .64), 9); s.tr = s.prop(m, [(0, -999, 0, 0, 1)], var=.1, cast=False); s.g0 = s.h; s.sink = lambda x, z: s.g0(x, z)-.050; s.w.g = s.hw.g = s.sink
    def update(s, t):
        s.actors = []; d = 8+s.v*t; P = s.w.pose(d, t); P.nk1[0] += .34; P.nk2[0] += .10; P.hd[0] += -.16; P.hd[1] += .10*np.sin(t*2.1); P.ear = [.75, .75]; P.tail[0] = [.35, .35+.12*np.sin(t*5)]; P.roll = .05; B = qsolve(WOLF, P); s.act(s.wf, B, blink=.55, fur=1.); H = s.hw.pose(d-.30, t, arms=.5); H.spine[0] += .26; H.chest[0] += .16; H.neck[0] += .18; H.hand['R'] = ap(B[1], (.09, .86, -.20)); H.arm['L'] = [1.5, -.35, 1.9]; s.act(s.b, hsolve(s.b.j, H), eye=(.35, 0, -.3, 1.), brow=(.35, -.3, 1.), mouth=(-.4, .10, .8))
        it = []
        for n in range(-9, 14):
            for f in ('FL', 'FR', 'HL', 'HR'):
                p, y = s.w.plant(f, n); q = d/s.w.stride-s.w.ph[f]-n
                if q > s.w.duty and q < 9: it.append((p[0], s.g0(p[0], p[2])+.004, p[2], y, 1.))
            for f in 'LR':
                p, y = s.hw.plant(f, n); q = (d-.30)/s.hw.stride-s.hw.ph[f]-n
                if q > s.hw.duty and q < 9: it.append((p[0], s.g0(p[0], p[2])+.004, p[2], y, 1.05))
        s.tr.set(it or [(0, -999, 0, 0, 1)]); c = s.cam(t); f = norm(np.subtract(c['target'], c['eye'])); s.part(Particles.snow(t, c['eye'], f, 2600, 9., (-7.5, 1.2), .0105, (.90, .93, 1.), 3, 1.5, .85)); s.part(Particles.snow(t, c['eye'], f, 500, 4., (-9.5, 1.6), .012, (.95, .97, 1.), 8, 1.8, .55)); s.part(Particles.smoke(t*1.6, tuple(s.L(9, -2.5, .1)), 16, 5., .12, 7., (1.2, 4.2), (-4.4, 0, .5), (.80, .84, .92), .30, seed=5))
    def cam(s, t): x = s.v*t; return dict(eye=s.L(2.9+.8*x, 5.3-.10*t, .85)+shake(t, .055, .9), target=s.L(.05+x, .1, .62), fov=lerp(36, 32, ease(t/8)))
    def shadow(s, t): return s.L(s.v*t, 0, .5), 3.
class S304(Way):
    """Ночь под скалой. Звёзды. Сон у тёплого бока."""
    id = '304'; dur = 6.; LOOK = {**NIGHT, 'sun': (-.45, .62, .45), 'grass_a': (.11, .15, .12), 'grass_b': (.17, .19, .15), 'tip': (.30, .33, .30), 'sat': .84, 'stars': 1.8}
    def setup(s):
        flat = lambda x, z, y: lerp(y, s.y0+.05*fbm(x/3, z/3, 3, seed=5), sstep(9, 4.5, np.hypot(x-OX, z-OZ))); W0 = Shot._world = Shot._world or World(); W0.mod = []; s.y0 = W0.h1(OX, OZ); s.terrain(s.LOOK['sun'], (OX, OZ), 900., mods=[flat]); s.sky = clouds(s.R, 14, .22, 'streak', s.LOOK['sun']); r = np.random.default_rng(6); s.add_grass((OX, OZ+2), n=50000, r0=5, rmax=40, h=(.10, .26), width=.006, mask=lambda x, z: np.hypot((x-OX)/1.25, z-OZ+.2) > 1.0)
        s.prop(rock(11, (.24, .24, .27)), [(OX-1.9, s.y0-.5, OZ-1.35, .4, 1.15, 1.5), (OX-1.1, s.y0-.4, OZ-2.3, 2.2, 1.3, 2.3), (OX+.3, s.y0-.5, OZ-2.0, 4.0, 1.1, 1.5), (OX-3.1, s.y0-.3, OZ-.3, 1.1, .8, .9), (OX+1.6, s.y0-.25, OZ-1.7, 5., .7, .6), (OX-2.6, s.y0-.2, OZ+1.0, 5., .45, .4)], snow=.06); s.prop(rock(5, (.20, .20, .22)), [(*s.L(x, z, -.02), a, q) for x, z, a, q in zip(r.normal(0, 3, 60), r.normal(1, 2.2, 60), r.random(60)*6, .02+.12*r.random(60)**3) if np.hypot(x, z) > 1.5]); s.wf = get(s.R, 'wolf'); s.b = get(s.R, s.who)
    def update(s, t):
        s.actors = []; up = smooth(.4, 1.6, t)*(1-smooth(4.2, 5.8, t)); P = lie_wolf((OX, OZ-.35), np.pi/2, s.h, t, .42, (.55-.62*up, .28-.20*up), side=-1, br=.28); P.ear = [.4*np.exp(-((t-1.2)/.12)**2), .4*np.exp(-((t-2.9)/.12)**2)]; s.act(s.wf, qsolve(WOLF, P), blink=.35+.65*smooth(5.0, 5.8, t), eye=1.3); C = lie_child(s.b.j, s.b.k, (OX+.12, OZ+.07), 0., s.h(OX, OZ), t, .34, 1.15); s.act(s.b, hsolve(s.b.j, C), eye=(0, 0, 0, 1.2), mouth=(.25, 0, .8))
    def cam(s, t): y = s.y0; return cam_path(t, s.dur, ((OX+1.35, y+.70, OZ+2.5), (OX-.02, y+.36, OZ)), ((OX+1.75, y+.62, OZ+3.4), (OX-.8, y+1.42, OZ-1.6)), (31, 46), e=ease)
    def shadow(s, t): return (OX, s.y0+.5, OZ-.5), 4.5
class S305(Way):
    """Годы. Одно непрерывное движение; каждый ствол на переднем плане перелистывает время года и возраст."""
    id = '305'; dur = 16.; v = 1.10; WIPE = (3.6, 7.8, 11.9); LOOK = {**DAY, 'sun': (.70, .46, .42)}; ZT = 4.55; CZ = 6.7
    SEAS = [dict(who='boy5', back=1.32, dz=.06), dict(who='boy10', back=1.38, dz=.05), dict(who='youth', back=1.20, dz=-.30), dict(who='man', back=.28, dz=-.62)]
    def setup(s):
        flat = lambda x, z, y: lerp(y, s.y0+(y-s.y0)*.25, sstep(60, 25, np.hypot(x-OX-9, z-OZ))); W0 = Shot._world = Shot._world or World(); W0.mod = []; s.y0 = W0.h1(OX, OZ); s.terrain(s.LOOK['sun'], (OX+9, OZ), 1300., mods=[flat]); r = np.random.default_rng(9); s.wf = get(s.R, 'wolf'); s.w = Walker(WOLF, Path([(OX-9, OZ), (OX+30, OZ)]), s.h); s.H = [(get(s.R, q['who']), HWalker(get(s.R, q['who']).j, Path([(OX-9, OZ+q['dz']), (OX+30, OZ+q['dz'])]), s.h)) for q in s.SEAS]
        K = []
        for x, z in zip(r.uniform(-30, 55, 500), -4.5-46*r.random(500)**1.5):
            if all(np.hypot(x-a, z-b) > 3.4 for a, b in K) and len(K) < 46: K.append((x, z))
        T = [(*s.L(x, z, -.1), a, q, q*1.1) for (x, z), a, q in zip(K, r.random(99)*6, .75+.5*r.random(99))]; F = [(*s.L(x, z, -.1), a, q) for x, z, a, q in zip(r.uniform(-90, 120, 70), r.uniform(-190, -70, 70), r.random(70)*6, .8+.8*r.random(70))]
        common = [s.prop(rock(7), [(*s.L(x, z, -.05), a, q) for x, z, a, q in zip(r.uniform(-10, 34, 26), r.uniform(-20, -2, 26), r.random(26)*6, .12+.6*r.random(26)**2)])]; bark = (.20, .145, .115); m = MeshB(); m.tube([(0, -.4, 0), (.01, .6, 0), (0, 1.6, .01), (.02, 3.2, 0), (0, 6, 0)], (.215, .19, .18, .17, .15), bark, 14); wx = [s.v*w for w in s.WIPE]; s.tx = [s.camx(w) for w in s.WIPE]; common.append(s.prop(m, [(*s.L(x, s.ZT), i*2., 1.) for i, x in enumerate(s.tx)], var=.1)); s.tm = common[-1]
        s.props = []; s.sets = []
        for col, dead, sn in (((.3, .3, .3), True, .9), ((.24, .34, .11), False, 0.), ((.12, .21, .065), False, 0.), ((.48, .27, .05), False, 0.)): s.props = []; s.trees(T+F, col, 4, dead=dead, snow=sn); s.sets.append(common+s.props)
        fl = MeshB()
        for k, (a, b, h_) in enumerate(((0, 0, .16), (.09, .04, .12), (-.06, .08, .14), (.03, -.09, .10))): fl.tube([(a, 0, b), (a, h_, b)], .003, (.20, .34, .10), 4); fl.lathe([(.002, 0), (.022, .012), (.026, .020), (.004, .014)], ((1.0, .86, .30), (.98, .95, .92), (.75, .50, .95), (1.0, .60, .30))[k], 7); n = len(fl.v[-1]); fl.v[-1] = np.asarray(fl.v[-1])+[a, h_, b]
        s.props = []; s.sets[1].append(s.prop(fl, [(*s.L(x, z), a, .7+.8*q) for x, z, a, q in zip(r.uniform(-8, 30, 420), 3.2-22*r.random(420)**1.4, r.random(420)*6, r.random(420)) if abs(z) > .8], var=.2)); s.props = []
        s.add_grass((OX, OZ), n=150000, h=(.12, .30), strip=(OX-14, OX+38, OZ-46, OZ+4.0), width=.0065); s.sk = [clouds(s.R, a, b, c, s.LOOK['sun']) for a, b, c in ((41, .75, 'storm'), (42, .42, 'cumulus'), (43, .55, 'cumulus'), (44, .50, 'streak'))]
        s.LK = [{**COLD, **dict(sun=s.LOOK['sun'], sun_col=(1.05, 1.02, 1.05), snow_add=1.15, snow_col=(.84, .88, .97), hor=(.76, .80, .87), zen=(.34, .44, .60), haze=(.68, .73, .82), haze_d=.00030, mist=(0, .05, 0, 0), sat=.90, grass_a=(.42, .37, .27), grass_b=(.50, .44, .32), tip=(.72, .70, .66), grass_h=.55, cloud_sh=.2, con=.34)},
                {**DAY, **dict(sun=s.LOOK['sun'], grass_a=(.17, .26, .09), grass_b=(.29, .34, .13), tip=(.52, .56, .26), snow_add=.10, sat=1.05)}, {**DAY, **dict(sun=s.LOOK['sun'], sun_col=(1.75, 1.40, .95), grass_a=(.24, .26, .08), grass_b=(.42, .36, .13), tip=(.78, .66, .30), grass_h=1.5, hor=(.90, .84, .72))}, {**AUTUMN, **dict(sun=s.LOOK['sun'], grass_h=1.1)}]; s.st = 0
    def camx(s, t): return s.v*t-.10
    def update(s, t):
        s.actors = []; d = 9+s.v*t; P = s.w.pose(d, t); q = np.sin(t*.55+.6); P.nk1[0] += .10; P.hd[1] += .16*q; i = s.st; tg = smooth(12.9, 13.8, t)*(1-smooth(15., 15.9, t)) if i == 3 else 0.; P.nk2[1] += .35*tg; P.nk2[0] -= .22*tg; P.hd[1] += .30*tg; P.hd[0] -= .22*tg; s.act(s.wf, qsolve(WOLF, P), blink=1. if min(abs(t-x) for x in (2.1, 6.0, 9.9, 14.4)) < .07 else .2)
        h, w = s.H[i]; q = s.SEAS[i]; H = w.pose(d-q['back'], t); H.head[1] += (-.30*tg if i == 3 else 0.); H.head[0] += .14*tg-(.10 if i < 2 else 0); s.act(h, hsolve(h.j, H), eye=(0. if min(abs(t-x) for x in (1.6, 5.3, 9.3, 13.2)) < .07 else 1., .0, .1 if i < 2 else 0, 1.15 if i < 2 else .95), brow=(.10*i-.1, 0, .85+.12*i), mouth=(.25 if i != 2 else .1, .03, .9)); c = s.cam(t); f = norm(np.subtract(c['target'], c['eye']))
        if i == 0: s.part(Particles.snow(t, c['eye'], f, 1500, 11., (-1.2, .3), .013, (.95, .97, 1.), 3, .9, .9))
        if i == 1: s.part(Particles.snow(t, c['eye'], f, 90, 9., (.5, .2), .012, (1.0, .92, .90), 5, .22, .8))
        if i == 2: s.part(Particles.snow(t, c['eye'], f, 160, 9., (.3, .2), .007, (1.4, 1.25, .8), 6, -.10, .6))
        if i == 3: s.part(Particles.snow(t, c['eye'], f, 230, 10., (1.5, .3), .019, (.90, .52, .10), 7, .75, .95))
    def look(s, t): return {**s.LK[s.st], 'dof': (6.9, 5.5, 5, 1.6)}
    def cam(s, t): x = s.camx(t); y = s.y0+(s.h(OX+x, OZ)-s.y0)*.7; return dict(eye=(OX+x, y+1.02+.12*ease(t/16), OZ+s.CZ), target=(OX+x-.18, y+lerp(.72, .92, ease(t/16)), OZ), fov=lerp(31, 33, ease(t/16)))
    def shadow(s, t): return s.L(s.v*t-.3, 0, 1.), 6.
    def one(s, t, i): s.st = i; s.props = s.sets[i]; s.sky = s.sk[i]; return Shot.frame(s, t)
    def frame(s, t):
        c = s.cam(t); V = look_at(c['eye'], c['target']); P = persp(c['fov'], s.R.w/s.R.h, .15, 1000)@V; X = []
        for x in s.tx: p = P@np.append(s.L(x, s.ZT, 1.), 1); X.append((p[0]/p[3]*.5+.5) if p[3] > 0 else 9.)
        on = [k for k, x in enumerate(X) if -.12 < x < 1.12]; i = sum(x < .5 for x in X)
        if not on: return s.one(t, i)
        k = on[0]; A, B = s.one(t, k), s.one(t, k+1); c = int(np.clip(X[k], 0, 1)*s.R.w); o = A.copy(); o[:, c:] = B[:, c:]; return o
SHOTS = [S301, S302, S303, S304, S305]
