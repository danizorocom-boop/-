"""СЦЕНА 2. Волчица."""
from engine.stage import *
from ..cast import get
from ..looks import *
from .scene1 import Camp, camp_data, CAMP, YAW
SUN = (.45, .42, -.62); BX, BZ = .55, 11.4          # где лежит мальчик
def ash(x, z, y, n, d): d = camp_data(x, z, y, n, d); d[..., 2] = np.maximum(d[..., 2], .95*sstep(75, 30, np.hypot(x, z-6)+7*fbm(x/9, z/9, 3, seed=6))); return d
class Ruin(Camp):
    ruined = True; LOOK = {**COLD, 'sun': SUN}
    def ruins(s, grass=60000, near=700.):
        s.terrain(s.LOOK['sun'], (0, 8), near, data_fn=ash); s.sky = clouds(s.R, 12, .75, 'storm', s.LOOK['sun']); nr = lambda x, z: np.min([np.hypot(x-a, z-b) for a, b in CAMP], 0) > 3.1
        if grass: s.add_grass((0, 12), n=grass, r0=8, rmax=90, h=(.14, .30), mask=nr, width=.007)
        for i in range(3): s.prop(yurt_ruin(i), [(*s.on(x, z)[:3], y, 1.) for j, ((x, z), y) in enumerate(zip(CAMP, YAW)) if j % 3 == i])
        r = np.random.default_rng(8); s.prop(rock(5, (.10, .095, .095)), [(x, s.h(x, z)-.01, z, a, q) for x, z, a, q in zip(r.normal(0, 14, 160), 8+r.normal(0, 14, 160), r.random(160)*6, .02+.10*r.random(160)**3)]); m = MeshB(); m.tube([(-1.2, .03, 0), (0, .05, .05), (1.2, .02, 0)], .04, (.075, .065, .062), 6); s.prop(m, [(*s.on(x, z)[:3], a, q) for x, z, a, q in zip(r.normal(0, 13, 34), 8+r.normal(0, 13, 34), r.random(34)*6, .5+.7*r.random(34)) if np.hypot(x-BX, z-BZ) > 1.6])
        b = get(s.R, 'boy5'); s.b = b; s.toy = s.prop(horse_toy(), [(BX-.62, s.h(BX-.62, BZ+.42)+.010, BZ+.42, .5, 1.05)], var=0.); y = s.h(BX-.62, BZ+.42); s.toy.M = trs((BX-.62, y+.013, BZ+.42))@trs(R=rz(1.42))@trs((-BX+.62, -y-.013, -BZ-.42))
    def boy(s, t, eye=0., br=.42, **k): P = lie_child(s.b.j, s.b.k, (BX, BZ), 0., s.h(BX, BZ), t, br, **k); return P
    def ashfall(s, t, eye, tgt, n=700, alpha=.6): s.part(Particles.snow(t, eye, norm(np.subtract(tgt, eye)), n, 11., (.35, .10), .0095, (.42, .42, .43), 5, .28, alpha))
class S201(Ruin):
    """Холодное утро. Пепелище. Крошечная фигура."""
    id = '201'; dur = 9.
    def setup(s): s.ruins(); s.cr = None
    def update(s, t):
        s.actors = []; s.act(s.b, hsolve(s.b.j, s.boy(t)), eye=(0, 0, 0, 1.2)); c = s.cam(t); s.ashfall(t, c['eye'], c['target'], 900)
        for i, (x, z) in enumerate(CAMP[:9]): s.part(Particles.smoke(t+i*2.7, (x, s.h(x, z)+.3, z), 12, 12., .75, 1.6, (.4, 3.4), (.55, 0, .12), (.42, .42, .44), .20, seed=i+40)); s.part(Particles.flames(t+i, (x+.9, s.h(x, z)+.05, z+.6), .42, 7, seed=i, col=(1.5, .42, .08))); s.part(Particles.sparks(t+i*1.3, (x+.5, s.h(x, z)+.3, z), 14, 3.2, .7, 2.2, .014, seed=i))
    def cam(s, t): y = s.h(0, 20); return cam_path(t, s.dur, ((9.5, y+8.2, 33), (.5, y+.5, 4)), ((3.6, y+2.3, 20.2), (.4, y+.55, 9.0)), (40, 36), e=soft)
    def look(s, t): return {**s.LOOK, 'exp': lerp(.55, .98, smooth(0, 3, t)), 'con': .46}
    def shadow(s, t): return (0, 1, 9), 17
class S202(Ruin):
    """Мальчик. Слабое дыхание, пепел на ресницах."""
    id = '202'; dur = 5.; LOOK = {**COLD, 'sun': SUN, 'dof': (.80, .12, 13, 2.6), 'mist': (.02, .3, 0, .5)}
    def setup(s): s.ruins(30000, 300.)
    def update(s, t):
        s.actors = []; tr = .5*smooth(2.4, 3.2, t)*(1-smooth(3.4, 4.0, t)); P = s.boy(t); P.neck[0] += .01*np.sin(t*21)*(.3+tr); s.act(s.b, hsolve(s.b.j, P), eye=(.0+.16*tr, 0, 0, 1.2), brow=(-.15-.15*tr, .15, .9), mouth=(-.25, .14+.10*np.sin(t*2.6), .8)); s.hd = ap(hsolve(s.b.j, P)[4], s.b.hc); s.ashfall(t, s.hd+[0, .3, .8], s.hd, 500, .8)
    def cam(s, t):
        if not hasattr(s, 'hd'): s.update(0.)
        h = getattr(s, 'h0', None); s.h0 = h = s.hd.copy() if h is None else h; return cam_path(t, s.dur, (h+[.30, .20, .88], h+[.06, -.01, 0]), (h+[.18, .17, .76], h+[.05, .0, 0]), (30, 28), hand=.004, near=.05)
    def shadow(s, t): return (BX, .2, BZ), 1.3
class S203(Ruin):
    """Из тумана выходит волчица."""
    id = '203'; dur = 9.; LOOK = {**COLD, 'sun': (.20, .30, -.93), 'mist': (.052, .10, .6, .75), 'mist_col': (.60, .64, .70), 'haze_sun': (.86, .86, .84), 'haze_d': .0035, 'glow': (.35, .33, .28), 'dof': (9., 5.5, 8, 1.8)}
    def setup(s): s.ruins(60000); s.wf = get(s.R, 'wolf'); s.w = Walker(WOLF, Path([(3.3, -17), (2.6, -9), (.9, -2), (.35, 4), (.12, 10)]), s.h, s_end=24.95)
    def update(s, t):
        s.actors = []; T = 9.6; q = clamp((t-5.4)/1.6); d = 18.63+1.02*min(t, 5.4)+1.632*(q-q*q/2); stop = smooth(6.4, 7.1, t); P = s.w.pose(d, t, settle=stop)
        P.nk1[0] += .26-.10*stop; P.nk2[0] += .10; P.hd[0] += -.24+.05*stop; P.hd[1] += .10*np.sin(t*.8)*(1-stop); P.ear = [.05+.25*max(0, np.sin(t*1.7))**6, .10]; dy = np.arctan2(BX-.25-P.pos[0], BZ+.6-P.pos[2])-P.yaw; dy = (dy+np.pi) % (2*np.pi)-np.pi; low = smooth(7.3, 8.8, t); P.nk1[1] += dy*.3; P.nk2[1] += dy*.3; P.hd[1] += dy*.4; P.nk1[0] += .16*low; P.nk2[0] += .10*low; P.hd[0] += .10*low; s.act(s.wf, qsolve(WOLF, P), blink=.18 if abs(t-7.9) > .09 else 1.); s.act(s.b, hsolve(s.b.j, s.boy(t)), eye=(0, 0, 0, 1.2)); c = s.cam(t); s.ashfall(t, c['eye'], c['target'], 500)
        s.part(Particles.smoke(t, (-7, s.h(0, 0)+.1, -3), 12, 15., .10, 12., (3., 7.), (.7, 0, .3), (.66, .69, .74), .22, seed=3))
    def cam(s, t): y = s.h(BX, 14); return cam_path(t, s.dur, ((-.2, y+.40, 14.5), (.70, y+.72, 2)), ((-.05, y+.42, 14.1), (.45, y+.70, 2)), (28, 24), e=soft, hand=.012)
    def look(s, t): u = smooth(.4, 6.2, t); return {**s.LOOK, 'mist': (lerp(.215, .060, u), .10, .6, .75), 'dof': (lerp(11., 6.6, u), 4.2, 8, 1.8)}      # туман расступается
    def shadow(s, t): return (.2, .5, 7.5), 8
class S204(Ruin):
    """Лапы ступают в пепел: вес, контакт, след."""
    id = '204'; dur = 4.; LOOK = {**COLD, 'sun': (.35, .40, -.75), 'dof': (1.75, .5, 11, 2.2), 'mist': (.02, .3, 0, .5)}
    def setup(s): s.ruins(20000, 300.); s.wf = get(s.R, 'wolf'); s.w = Walker(WOLF, Path([(-6.5, 8.2), (6, 8.2)]), s.h)
    def update(s, t):
        s.actors = []; s.d = 4.2+.98*t; P = s.w.pose(s.d, t); P.nk1[0] += .35; s.act(s.wf, qsolve(WOLF, P)); pr = []
        def src(q):
            o = []; 
            for f in ('FL', 'FR', 'HL', 'HR'):
                p, _, u, st = s.w.foot(f, 4.2+.98*q); o.append(p if (u < 0 and st < .22) else p-[0, 9, 0])
            return o
        s.part(Particles.dust(t, src, 1.1, 6, (.03, .17), (.40, .40, .41), .42, rise=.16, wind=(.12, 0, .05))); c = s.cam(t); s.ashfall(t, c['eye'], c['target'], 300)
    def cam(s, t): x = -6.5+4.2+.98*t; y = s.h(0, 8.2); return dict(eye=(x+.45-.05*t, y+.20, 9.95), target=(x+.08, y+.27, 8.2), fov=36, near=.08)
    def shadow(s, t): return (-2.3+.98*t, .4, 8.2), 1.5
class S205(Ruin):
    """Сверхкрупно: янтарный глаз."""
    id = '205'; dur = 4.5; LOOK = {**COLD, 'sun': (.55, .45, .55), 'sun_col': (.80, .78, .76), 'dof': (.235, .012, 11, 3.0), 'mist': (0, .1, 0, 0), 'sat': .95, 'con': .42}
    def setup(s): s.ruins(0, 300.); s.wf = get(s.R, 'wolf:close'); s.w = Walker(WOLF, Path([(-6, 11), (6, 11)]), s.h)
    def pose(s, t): P = s.w.pose(5., t, settle=1.); P.nk1[0] += .30+.05*ease(t/4.5); P.hd[1] += .02*np.sin(t*.9); P.breath = .02*np.sin(t*2.6); return qsolve(WOLF, P)
    def update(s, t): s.actors = []; bl = .20+.8*np.exp(-((t-1.75)/.075)**2)-.10*smooth(2.4, 3.4, t); s.act(s.wf, s.pose(t), blink=bl, gaze=(-.10+.25*smooth(2.2, 2.6, t), -.35), eye=1.25); s.ashfall(t, s.cam(t)['eye'], s.cam(t)['target'], 200)
    def cam(s, t): M = s.pose(0.)[5]; e = ap(M, (.0445, 1.0325, .7290)); o = M[:3, :3]@norm(v3(.80, .10, .62)); r = lerp(.27, .215, soft(t/s.dur)); return dict(eye=e+o*r+[0, .012, 0], target=e+M[:3, :3]@v3(.0, .002, .004), fov=24, near=.02)
    def shadow(s, t): return (-1, .9, 11), 1.2
class S206(Ruin):
    """Она склоняется. Он открывает глаза."""
    id = '206'; dur = 10.; LOOK = {**COLD, 'sun': (.40, .40, -.70), 'glow': (.40, .34, .24), 'dof': (2.45, .45, 9, 2.0), 'mist': (.035, .25, .3, .7)}
    def setup(s): s.ruins(30000, 400.); s.wf = get(s.R, 'wolf'); s.w = Walker(WOLF, Path([(-6.2, 11.0), (3, 11.28)]), s.h, s_end=5.62)
    def update(s, t):
        s.actors = []; q = clamp(t/2.6); d = 5.62-1.5*(1-q)**1.7; st = smooth(2.0, 2.7, t); P = s.w.pose(d, t, settle=st); low = smooth(1.6, 3.6, t); sn = np.sin(t*9)*.012*smooth(3.2, 3.6, t)*(1-smooth(5.0, 5.4, t)); bk = smooth(5.6, 6.6, t)*.18
        P.nk1[0] += .25+.74*low-bk*.7; P.nk2[0] += .12+.42*low-bk*.5; P.hd[0] += -.20+.18*low+sn*3+bk*.6; P.h -= .05*low; P.che[0] += .05*low; P.hd[2] += .20*smooth(6.4, 7.6, t); P.ear = [.35*low-.2*bk, .35*low]; P.tail[0][1] += .10*np.sin(t*1.1); B = qsolve(WOLF, P); s.act(s.wf, B, blink=.22+.35*smooth(6.8, 8., t)+(.7 if abs(t-5.1) < .08 else 0), gaze=(.0, -.6))
        cheek = ap(B[5], (.055, .965, .735)); rc = smooth(6.6, 8.2, t); P2 = s.boy(t); rest = ap(hsolve(s.b.j, P2)[BIX['faL']], s.b.j['wri']) ; 
        if rc > 0: P2 = s.boy(t, reach=lerp(rest, cheek+[.02, -.075, .05], rc))
        op = smooth(5.0, 6.0, t); P2.neck[0] -= .22*smooth(5.4, 6.8, t); P2.head[1] += .30*smooth(5.6, 6.8, t); s.act(s.b, hsolve(s.b.j, P2), eye=(op*.95*(0 if abs(t-7.5) < .07 else 1), .35*op, .7*op, 1.2), brow=(-.2, .35*op, .9), mouth=(-.15+.5*smooth(8, 9.5, t), .10, .8)); c = s.cam(t); s.ashfall(t, c['eye'], c['target'], 350)
        nz = ap(B[5], (0, .985, .90)); s.part(Particles.smoke(t, tuple(nz), 6, 1.6, .10, .10, (.015, .13), (.10, 0, .02), (.80, .82, .86), .22*low, seed=6))
    def cam(s, t): y = s.h(BX, BZ); return cam_path(t, s.dur, ((-.25, y+.62, 14.35), (-.50, y+.50, 11.2)), ((.02, y+.47, 13.12), (.10, y+.405, 11.3)), (36, 32), e=ease, hand=.006)
    def shadow(s, t): return (-.6, .5, 11.3), 2.3
    def look(s, t): w = smooth(5, 9, t); return {**s.LOOK, 'sat': lerp(.78, .98, w), 'sun_col': tuple(lerp(np.array(COLD['sun_col']), np.array((1.15, .92, .70)), w))}
from engine.human import BONES as HB
BIX = {b: i for i, b in enumerate(HB)}
class S207(Ruin):
    """Она остаётся. Первый снег."""
    id = '207'; dur = 8.; LOOK = {**COLD, 'sun': (.40, .28, -.78), 'sun_col': (1.65, 1.18, .78), 'glow': (.62, .44, .26), 'haze_sun': (1.02, .86, .68), 'mist': (.013, .18, .5, .8), 'sat': 1.0}
    def setup(s): s.ruins(60000); s.wf = get(s.R, 'wolf')
    def update(s, t):
        s.actors = []; up = smooth(.8, 2.6, t); P = lie_wolf((BX-.10, BZ-.52), np.pi/2, s.h, t, .42, (.62-.75*up*(1-smooth(5.2, 7.2, t)), .30-.25*up), side=-1, br=.30); P.ear = [.1+.3*max(0, np.sin(t*1.3))**8, .1]; s.act(s.wf, qsolve(WOLF, P), blink=.3+.7*smooth(6.3, 7.2, t)); P2 = lie_child(s.b.j, s.b.k, (BX+.02, BZ-.10), 0., s.h(BX, BZ), t, .36, 1.1); s.act(s.b, hsolve(s.b.j, P2), eye=(0, 0, 0, 1.2), mouth=(.2, 0, .8)); c = s.cam(t); s.part(Particles.snow(t, c['eye'], norm(np.subtract(c['target'], c['eye'])), 1500, 13., (.9, .2), .013, (.92, .94, .98), 9, .75, .9*smooth(.5, 3.5, t)))
    def cam(s, t): y = s.h(BX, BZ); return cam_path(t, s.dur, ((.95, y+.80, 13.75), (.48, y+.38, 11)), ((2.5, y+1.75, 17.3), (.30, y+.78, 10.2)), (34, 36), e=ease)
    def look(s, t): return {**s.LOOK, 'snow_add': .30*smooth(2, 8, t)}
    def shadow(s, t): return (.3, .5, 10.5), 6
SHOTS = [S201, S202, S203, S204, S205, S206, S207]
