"""СЦЕНА 1. Древний мир: рассвет, жизнь, угроза, гибель."""
from engine.stage import *
from ..cast import get
from ..looks import *
SUN = (.50, .115, -.86); rng = np.random.default_rng(17)
CAMP = [(0, -14), (13, -9), (-14, -7), (22, 3), (-21, 6), (9, 17), (-9, 15), (30, -14), (-31, -12), (17, -27), (-15, -28), (2, -36), (38, 10), (-38, 14), (-3, 32), (28, 27), (-26, 29), (44, -30), (-46, -30), (13, 44), (-14, 47), (52, 24), (-55, 6), (33, -46), (-30, -50), (6, -58)]
YAW = [.25+.5*np.sin(i*2.3) for i in range(len(CAMP))]
def camp_data(x, z, y, n, d):
    k = np.zeros_like(x)
    for cx, cz in CAMP: k = np.maximum(k, sstep(5.6, 3.0, np.hypot(x-cx, z-cz)))
    k = np.maximum(k, .85*sstep(8.5, 4., np.hypot(x-.5, (z-2.5)*1.2))); path = np.abs(x+6*np.sin(z*.035)-3); k = np.maximum(k, .75*sstep(1.7, .5, path)*(z > 6)*(z < 260)); d[..., 2] = np.maximum(d[..., 2], k); return d
class Camp(Shot):
    LOOK = {**DAWN, 'sun': SUN}; ruined = False; grass_kw = {}
    def base(s, focus=(0, 0), g=None, cover=.50, kind='cumulus', smoke=True, seed=3):
        s.terrain(s.LOOK['sun'], focus, data_fn=camp_data); s.sky = clouds(s.R, seed, cover, kind, s.LOOK['sun']); nr = lambda x, z: np.min([np.hypot(x-a, z-b) for a, b in CAMP], 0) > 3.1
        for c, kw in (g or []): s.add_grass(c, mask=nr, **kw)
        s.yr = [s.prop(yurt(c, i), [(*s.on(x, z)[:3], y, sc) for j, ((x, z), y) in enumerate(zip(CAMP, YAW)) if j % 3 == i for sc in [(1.0, .88, 1.08, .94)[j % 4]]]) for i, c in enumerate([(.56, .50, .41), (.50, .43, .34), (.60, .55, .47)])] if not s.ruined else [s.prop(yurt_ruin(i), [(*s.on(x, z)[:3], y, 1.) for j, ((x, z), y) in enumerate(zip(CAMP, YAW)) if j % 2 == i]) for i in range(2)]
        s.smk = [(x, s.h(x, z)+2.9, z) for x, z in CAMP[::2]] if smoke else []
    def smokes(s, t, col=(.62, .58, .58), alpha=.26, **k):
        for i, p in enumerate(s.smk): s.part(Particles.smoke(t+i*3.1, p, 16, 13., .95, 1.0, (.30, 3.4), (.75, 0, .22), col, alpha, seed=i, **k))
    def herd(s, pts, lod=1, t=0., graze=True, coats=('bay', 'dun', 'chest', 'grey', 'black')):
        for i, (x, z, yaw) in enumerate(pts):
            H = get(s.R, 'horse:'+coats[i % len(coats)], lod); k = ('g', i)
            if k not in s.cache: s.cache[k] = Walker(HORSE, Path([(x, z), (x+np.sin(yaw)*6, z+np.cos(yaw)*6)]), s.h, stride=1.0)
            cyc = np.sin(t*.35+i*1.9); P = s.cache[k].pose(1.+i*.13+.07*t*(i % 2), t, settle=0. if i % 2 else 1., amp=.4); g = 1. if (graze and i % 4 != 3) else 0.; g *= clamp(.75+.9*cyc); P.nk1[0] += .85*g; P.nk2[0] += .62*g; P.hd[0] += .10*g+.05*np.sin(t*5+i)*g; P.nk1[1] += .12*np.sin(t*.5+i*2); P.tail[0][1] += .25*np.sin(t*1.9+i*3)*max(0, np.sin(t*.6+i)); s.act(H, qsolve(HORSE, P))

class S101(Camp):
    """Общий план с воздуха: камера скользит к становищу в долине."""
    id = '101'; dur = 12.
    def setup(s):
        s.base((0, 30), [((-6, 74), dict(n=120000, r0=14, rmax=230))]); s.sh = s.prop(sheep(), [(*s.on(x, z)[:3], a, .9) for x, z, a in zip(60+rng.normal(0, 12, 46), 56+rng.normal(0, 9, 46), rng.random(46)*6.3)]); r = np.random.default_rng(5); s.pts = [(-52+r.normal(0, 13), 64+r.normal(0, 10), r.random()*6.3) for _ in range(12)]
        s.folk = [('herder', (6, 95), (1, 20)), ('woman', (4, 14), (-9, 8)), ('elder', (-4, 6), (3, 3)), ('woman2', (18, 14), (26, -3)), ('girl', (-4, 24), (9, 9)), ('kid2', (-6, 26), (7, 10))]
        s.wk = [(get(s.R, n, 1), HWalker(get(s.R, n, 1).j, Path([a, b]), s.h)) for n, a, b in s.folk]
    def update(s, t):
        s.actors = []; s.smokes(t); s.herd(s.pts, t=t)
        for i, (h, w) in enumerate(s.wk): s.act(h, hsolve(h.j, w.pose(2+(.95 if i < 4 else 1.7)*t, t)))
    def cam(s, t): return cam_path(t, s.dur, ((-34, 78, 330), (30, 34, -300)), ((-10, 17, 116), (16, 12, -60)), (44, 40), e=lambda x: x*.35+.65*ease(x))
    def look(s, t): return {**s.LOOK, 'exp': lerp(.72, 1.0, smooth(0, 6, t))}
    def shadow(s, t): return (0, 2, 20), 85
class S102(Camp):
    """Уровень травы: волны ветра, пасущиеся кони, дымы становища."""
    id = '102'; dur = 7.
    def setup(s): s.base((20, 90), [((8, 103), dict(n=125000, r0=8, rmax=120, h=(.30, .60)))]); s.pts = [(4, 82, 1.3), (13, 76, -1.2), (-4, 74, 2.3), (22, 80, .6), (-13, 82, 1.0), (30, 70, 2.8), (9, 64, -.7), (-22, 72, .2)]
    def update(s, t): s.actors = []; s.smokes(t); s.herd(s.pts, 0, t)
    def cam(s, t): y = s.h(10, 98); return cam_path(t, s.dur, ((15.5, y+1.0, 98.5), (8, y+4.2, 0)), ((11.0, y+1.5, 96.5), (6, y+4.6, 0)), (36, 34), e=soft, hand=.03)
    def shadow(s, t): return (6, 1, 80), 24
class S103(Camp):
    """Повседневность: старейшина у котла, женщины, бегущие дети."""
    id = '103'; dur = 7.; LOOK = {**DAWN, 'sun': (.62, .20, -.70), 'dof': (7.5, 4, 5, 2.2)}
    def setup(s):
        s.base((0, 0), [((0, 14), dict(n=70000, r0=8, rmax=70, h=(.16, .32)))]); s.prop(cauldron(), [s.on(.2, 2.6)]); s.prop(firewood(), [s.on(.2, 2.6, 0, .8)]); s.prop(rock(4), [s.on(-1.35, 2.2, 1, .30, -.02)]); y = s.h(.2, 2.6)
        for i, (n, a, b, v) in enumerate([('girl', (-7.5, 4.9), (9, 4.3), 2.35), ('boy5', (-9.6, 5.3), (9, 4.8), 2.25), ('kid2', (-11.0, 4.4), (9, 3.9), 2.3)]): h = get(s.R, n); s.cache['k', i] = (h, HWalker(h.j, Path([a, ((a[0]+b[0])/2, a[1]+.5), b]), s.h, stride=.98*h.k*1.74/1.0*.62, duty=.42, lift=.12), v)
        h = get(s.R, 'herder', 0); s.cache['hw'] = (h, HWalker(h.j, Path([(9, -3), (-9, -1.5)]), s.h)); s.cache['hh'] = Walker(HORSE, Path([(11.2, -3.2), (-9, -1.5)]), s.h)
    def update(s, t):
        s.actors = []; s.smokes(t); y = s.h(.2, 2.6); fx = (.2, y+.02, 2.6)
        e = get(s.R, 'elder'); k = e.k; P = HPose((-1.32, s.h(-1.32, 2.25)-.60*k, 2.25), 1.25); P.hips = [-.12, 0, 0]; P.spine = [.22, 0, 0]; P.chest = [.10+.012*np.sin(t*1.7), 0, 0]; P.neck = [.05, .25*np.sin(t*.7), 0]; hy = e.j['hips'][1]
        for f, x in (('L', 1), ('R', -1)): P.local[f] = dict(p=(x*.17, .60*k+.085*k, .36), pole=(x*.35, .6, 1), rot=(0, x*.2, 0))
        P.arm = {'L': [.62, .16, 1.05], 'R': [.70+.06*np.sin(t*1.3), .10, .95]}; s.act(e, hsolve(e.j, P), eye=(.85 if (t % 3.7) > .12 else 0., .2, -.2, .9), brow=(.05, 0, 1.3))
        w = get(s.R, 'woman'); P = stand(w.j, (1.05, 0, 2.15), -1.05, t, ground=s.h); a = t*1.9; P.spine = [.20, 0, 0]; P.chest = [.12, 0, 0]; P.neck = [.10, 0, 0]; c = np.array([.2, y+.86, 2.6]); P.hand['R'] = c+[.24+.10*np.cos(a), .10, -.10+.10*np.sin(a)]; P.arm['L'] = [.35, .15, .9]; s.act(w, hsolve(w.j, P), eye=(.7, 0, -.6, 1.05))
        for i in range(3): h, q, v = s.cache['k', i]; P = q.pose(v*t, t, amp=1.15, arms=1.5); P.spine[0] += .13; P.arm['L'][2] += .9; P.arm['R'][2] += .9; P.h += .03*np.sin(v*t/q.stride*4*np.pi); s.act(h, hsolve(h.j, P), mouth=(.9, .8, 1.), eye=(.9, 0, 0, 1.15))
        h, q = s.cache['hw']; P = q.pose(.95*t+2, t); s.act(h, hsolve(h.j, P)); hh = get(s.R, 'horse:dun'); s.act(hh, qsolve(HORSE, s.cache['hh'].pose(.95*t+2, t)))
        s.part(Particles.flames(t, fx, .62, 11)); s.part(Particles.smoke(t, (.2, y+.9, 2.6), 14, 6., .8, .5, (.12, 1.1), (.55, 0, .2), (.72, .66, .62), .22, seed=4)); s.part(Particles.sparks(t, fx, 22, up=1.1))
    def look(s, t): return {**s.LOOK, 'pl': [((.2, s.h(.2, 2.6)+.5, 2.6), 1.4, tuple(np.array((1.4, .62, .22))*flick(t)))]}
    def cam(s, t): y = s.h(0, 9); return cam_path(t, s.dur, ((-1.7, y+1.12, 9.3), (-.15, y+1.02, 2.)), ((1.1, y+1.20, 8.5), (.25, y+1.05, 2.)), (38, 36), e=soft, hand=.03)
    def shadow(s, t): return (0, 1, 2.5), 8
class S104(Camp):
    """Мальчик с деревянным конём. Ветер стихает. Он поднимает голову."""
    id = '104'; dur = 6.; LOOK = {**DAWN, 'sun': (.80, .26, -.42), 'dof': (1.55, .22, 13, 3.0), 'mist': (0, .05, 0, 0)}
    def setup(s): s.base((0, 60), [((0, 57), dict(n=70000, r0=3, rmax=60, h=(.20, .42), width=.007))]); s.b = get(s.R, 'boy5'); s.toy = s.prop(horse_toy(), [(0, 0, 0, 0, 1.)], var=0.)
    def update(s, t):
        s.actors = []; b = s.b; up = smooth(2.6, 3.8, t); y = s.h(0, 57); P = HPose((0, y-.42*b.k-.13, 57), .35); hy = b.j['hips'][1]; P.spine = [.24-.14*up, 0, 0]; P.chest = [.16-.08*up+.012*np.sin(t*2), 0, 0]; P.neck = [.30-.42*up, .22*up, 0]; P.head = [.16-.24*up, .25*up, .03]
        for f, x in (('L', 1), ('R', -1)): P.local[f] = dict(p=(x*.10, hy-.10, .22), pole=(x*1.0, .55, .35), rot=(.2, -x*.7, 0))
        g = .5+.5*np.sin(t*2.6); g *= 1-smooth(2.2, 2.8, t); R0 = ry(.35); c = np.array([0, y+.335, 57])+R0@v3(.02+.05*np.sin(t*2.6)*(1-up), .02+.03*g, .27); P.hand = {'R': c+R0@v3(-.015, .035, -.02), 'L': c+R0@v3(.07, -.01, -.03)}; s.toy.set([(c[0], c[1]-.03, c[2], 1.6, 1.15)]); bl = 0. if (abs(t-1.6) < .07 or abs(t-4.3) < .07) else 1.; s.act(b, hsolve(b.j, P), eye=(lerp(.62, 1.06, up)*bl, .25*up, lerp(-.8, .45, up), 1.22), brow=(-.10*up, .55*up, .9), mouth=(lerp(.5, -.12, up), .15*up, .85))
    def look(s, t): w = 1-smooth(2.0, 2.9, t); return {**s.LOOK, 'wind': (.9, .35, .05+.30*w, 1.), 'tuft_wind': .15+.85*w, 'exp': 1-.16*smooth(3.2, 5.6, t), 'sat': 1.12-.25*smooth(3.2, 5.6, t)}
    def cam(s, t): y = s.h(0, 57); return cam_path(t, s.dur, ((.62, y+.62, 58.75), (.0, y+.56, 57.05)), ((.46, y+.62, 58.42), (.0, y+.60, 57.03)), (33, 30), hand=.008, near=.08)
    def shadow(s, t): return (0, .4, 57), 1.6
class S105(Camp):
    """Гребень холма: строй чужих всадников на фоне больного солнца."""
    id = '105'; dur = 6.; LOOK = {**THREAT, 'sun': (-.10, .085, -1.)}
    def setup(s):
        hill = lambda x, z, y: y+22*np.exp(-((z+95)/42)**2)*(1+.10*np.sin(x*.05)); s.terrain(s.LOOK['sun'], (0, -40), mods=[hill], data_fn=None); s.sky = clouds(s.R, 9, .66, 'storm', s.LOOK['sun']); s.add_grass((2, -50), n=120000, r0=9, rmax=75, h=(.3, .6)); r = np.random.default_rng(3); ey = s.h(2, -36)+1.; zz = np.linspace(-55, -110, 111); crest = lambda x: zz[np.argmax((s.W.h(np.full(111, float(x)), zz)-ey)/np.hypot(zz+36, x-2))]; s.rd = [(x+r.normal(0, .5), crest(x)+r.normal(0, .8), r.random()) for x in np.linspace(-22, 24, 17)]; s.cz = crest(0.); s.cy = s.h(0, s.cz)
    def update(s, t):
        s.actors = []
        for i, (x, z, u) in enumerate(s.rd):
            hz = get(s.R, 'horse:black' if i % 3 else 'horse:bay', 1); k = ('w', i)
            if k not in s.cache: s.cache[k] = Walker(HORSE, Path([(x, z-10), (x*.96, z+16)]), s.h)
            d = max(0, 10.2*ease(clamp((t+.2-u*.5)/4.2))); P = s.cache[k].pose(d, t, settle=smooth(3.9, 4.6, t-u*.5)); P.nk1[0] += .12*np.sin(t*2+i*2)*.5; P.hd[1] = .15*np.sin(t*1.3+i); B = qsolve(HORSE, P); s.act(hz, B); m = get(s.R, 'raider', 1); s.act(m, ride(m, B, P)[0])
        s.part(Particles.dust(t, lambda q: [(x+3*np.sin(q*3+x), s.h(x, z-4)+.4, z-4) for x, z, u in s.rd[::2]], 3.6, 5, (1.2, 5.0), (.46, .34, .27), .30, rise=2.6))
    def cam(s, t): y = s.h(0, -8); return cam_path(t, s.dur, ((2, s.h(2, -34)+1.0, -34), (0, s.cy+2.6, s.cz)), ((2, s.h(2, -39)+1.1, -39), (0, s.cy+2.4, s.cz)), (25.5, 21.5), e=soft, hand=.04)
class S106(Camp):
    """Копыта. Низкая камера летит рядом, пыль закрывает мир."""
    id = '106'; dur = 5.; LOOK = {**THREAT, 'sun': (-.55, .10, -.83), 'haze_d': .0016, 'dof': (5.2, 2.6, 6, 2.)}; V = 11.5
    def setup(s):
        s.terrain(s.LOOK['sun'], (0, 0)); s.sky = clouds(s.R, 9, .66, 'storm', s.LOOK['sun']); s.add_grass((0, 0), n=200000, h=(.12, .30), strip=(-46, 42, -34, 3.6), width=.0065); s.lane = [(0, 0.), (-2.3, 1.7), (-4.6, -.9), (-6.9, 2.6), (-9.6, .2), (-12.4, 3.0), (-3.4, -3.8), (-8.0, -3.4)]; s.w = [Walker(HORSE, Path([(-42+o, z-1.5), (60+o, z-1.5)]), s.h, stride=5.2, duty=.24, ph=dict(HL=0, HR=.12, FL=.42, FR=.56), lift=(.30, .24)) for z, o in s.lane]
    def update(s, t):
        s.actors = []; s.pos = []
        for i, w in enumerate(s.w):
            d = 8+s.V*t+1.2*np.sin(t*.8+i*2)+i*1.37; P = w.pose(d, t, gallop=1.); B = qsolve(HORSE, P); s.act(get(s.R, ('horse:black', 'horse:bay', 'horse:black', 'horse:grey')[i % 4], 0 if i < 2 else 1), B); m = get(s.R, 'raider', 1); s.act(m, ride(m, B, P, lean=.55, ph=d/5.2*6.28)[0])
        src = lambda q: [(-42+o+8+s.V*q+i*1.37-.4+k, s.h(-42+o+8+s.V*q, z-1.5)+.12, z-1.5) for i, (z, o) in enumerate(s.lane) for k in (0, 1.0)]
        s.part(Particles.dust(t, src, 1.7, 8, (.25, 2.3), (.44, .33, .26), .30, rise=1.4))
    def cam(s, t): x = -42+8+s.V*t+1.5; y = s.h(x, 4); k = shake(t, .09, 2.2); return dict(eye=(x+2.0-.5*t+k[0], y+.50+k[1], 3.4+k[2]), target=(x-.6+k[0], y+.98+k[1], -1.5), fov=42)
    def shadow(s, t): return (-42+8+s.V*t, 1, -3), 13
class S107(Camp):
    """Становище горит. Силуэты за дымом. Маленькая фигура перед огнём. Насилие остаётся за кадром."""
    id = '107'; dur = 7.; LOOK = {**BURN, 'sun': (-.3, .35, -.9)}
    def setup(s):
        s.base((0, 0), [((0, 26), dict(n=110000, r0=8, rmax=60, h=(.14, .3), width=.006))], .62, 'storm', False, 9); s.fires = [(0, -14, 2.6), (13, -9, 2.2), (-14, -7, 2.4), (22, 3, 1.8), (-21, 6, 2.0), (17, -27, 2.6), (-15, -28, 2.6)]
        s.w = [Walker(HORSE, Path([(-34*q, z), (34*q, z-3)]), s.h, stride=4.6, duty=.26, ph=dict(HL=0, HR=.12, FL=.42, FR=.56), lift=(.28, .22)) for q, z in ((1, -4.5), (-1, -2.0), (1, -7.0))]; b = get(s.R, 'boy5'); s.b = b; s.bw = HWalker(b.j, Path([(-3.8, 14.5), (-.8, 11.2), (-.35, 9.6)]), s.h, stride=.80, duty=.45, s_end=4.75, lift=.10)
    def update(s, t):
        s.actors = []; b = s.b; T = 2.3; q = min(t/T, 1); d = 4.75*(1-(1-q)**1.6); st = smooth(T-.45, T+.05, t); P = s.bw.pose(d, t, settle=st, amp=1.1, arms=1.3); br = .02*np.sin(t*6)*st; P.chest = [.05+br, 0, 0]; P.spine[0] += .12*(1-st); P.arm['L'] = [lerp(P.arm['L'][0], .1, st), .12+.05*st, .5]; P.arm['R'] = [lerp(P.arm['R'][0], .1, st), .12+.05*st, .5]; P.head = [-.12*st, .25*np.sin(t*.9)*st, 0]; s.act(b, hsolve(b.j, P))
        for i, (w, t0, v) in enumerate(zip(s.w, (.4, 2.4, 3.6), (9.5, 9.0, 10.))):
            d = max(0, (t-t0))*v+2
            if t > t0-.3 and d < 62: P = w.pose(d, t, gallop=1.); B = qsolve(HORSE, P); s.act(get(s.R, 'horse:black', 1), B); m = get(s.R, 'raider', 1); s.act(m, ride(m, B, P, lean=.35, ph=d/4.6*6.28, raise_r=[1.9, .35, .5] if i != 1 else None)[0])
        for i, (x, z, a) in enumerate(s.fires): y = s.h(x, z); s.part(Particles.flames(t+i, (x, y+1.35, z), a*1.55, 26, seed=i, col=(2.3, .70, .13))); s.part(Particles.flames(t+i*2.1, (x+.6, y+.2, z+2.4), a*.95, 14, seed=i+9, col=(2.3, .70, .13))); s.part(Particles.smoke(t+i*2, (x, y+3.2, z), 24, 7., 2.6, 2.2, (.9, 5.2), (1.7, 0, .8), (.115, .085, .085), .50, seed=i), lit=0.)
        s.part(Particles.sparks(t, (0, s.h(0, -8)+1, -8), 170, 3.4, 2.7, 26, .035, wind=(1.8, 0, .8))); s.part(Particles.smoke(t, (-9, s.h(0, 2)+.2, 1), 14, 6., .5, 9., (1.8, 5.), (2.6, 0, .4), (.22, .12, .09), .22, seed=31), lit=0.)
    def look(s, t): f = [((x, s.h(x, z)+2.0, z+1.8), 7.0, tuple(np.array((2.6, .98, .30))*flick(t, i*3))) for i, (x, z, a) in enumerate(s.fires[:4])]; return {**s.LOOK, 'pl': f, 'exp': lerp(1.0, .92, t/7)}
    def cam(s, t): y = s.h(0, 13); return cam_path(t, s.dur, ((-.7, y+1.0, 15.2), (.1, y+1.55, 0)), ((-.5, y+.92, 12.6), (.0, y+1.65, 0)), (42, 40), e=soft, hand=.05)
    def shadow(s, t): return (0, 1, 6), 14
class S108(Camp):
    """Деревянный конь в пепле. Огонь гаснет. Тишина."""
    id = '108'; dur = 7.; ruined = True; LOOK = {**COLD, 'sun': (.5, .5, -.6), 'dof': (.62, .06, 15, 2.5), 'grain': .02}
    def setup(s):
        s.ash = lambda x, z, y, n, d: camp_data(x, z, y, n, np.concatenate([d[..., :2], np.full(d[..., 2:3].shape, .9), d[..., 3:]], -1)); s.terrain(s.LOOK['sun'], (0, 11), data_fn=s.ash, near_r=200); s.sky = clouds(s.R, 12, .75, 'storm', s.LOOK['sun']); y = s.h(.0, 11); s.y = y
        s.toy = s.prop(horse_toy(), [(0, y+.013, 11, .5, 1.1)], var=0.); s.toy.M = np.eye(4); a = trs((0, y+.013, 11))@trs(R=rz(1.42)@ry(.0))@trs((0, -y-.013, -11)); s.toy.M = a; r = np.random.default_rng(4); s.prop(rock(5, (.13, .12, .12)), [(x, s.h(x, z)-.004, z, a_, q) for x, z, a_, q in zip(r.normal(0, .35, 40), 11+r.normal(0, .35, 40)-.05, r.random(40)*6, .004+.014*r.random(40)**2)]); m = MeshB(); [m.tube([(-.05, 0, -.5), (.02, 0, .5)], .025, (.07, .06, .06), 7)]; s.prop(m, [(-.38, y+.03, 10.6, .5, 1), (.55, y+.03, 10.3, -.7, 1.2)]); s.prop(yurt_ruin(2), [s.on(-4.5, 1.5, .3)])
    def update(s, t):
        s.parts = []; s.part(Particles.snow(t, (0, s.y+.4, 11.6), (0, 0, -1), 700, 3.2, (.18, .05), .0045, (.36, .35, .35), 5, .16, .85)); e = 1-smooth(.5, 4.5, t)
        if e > .01: s.part(Particles.sparks(t, (-.1, s.y, 10.75), 26, 1.5, .5, .7, .0035, (2.2*e, .8*e, .2*e)))
    def look(s, t): e = 1-smooth(.2, 4.5, t); return {**s.LOOK, 'pl': [((-.5, s.y+.35, 10.4), .7, tuple(np.array((2.2, .75, .2))*e*flick(t)))], 'exp': lerp(.62, .95, smooth(0, 5, t))}
    def cam(s, t): return cam_path(t, s.dur, ((.20, s.y+.17, 11.60), (0, s.y+.045, 11.0)), ((.10, s.y+.25, 11.70), (0, s.y+.05, 11.0)), (34, 32), near=.03)
    def shadow(s, t): return (0, .1, 11), .8
SHOTS = [S101, S102, S103, S104, S105, S106, S107, S108]
