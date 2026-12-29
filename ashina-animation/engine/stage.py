"""Сцена и кадр: декорации, актёры, камера. Каждый кадр фильма — подкласс Shot."""
import numpy as np
from .gl import Renderer
from .mathx import *
from .world import World, Grass, clouds, VALLEY, sstep
from .quadruped import Quadruped, Walker, Path, Pose, WOLF, HORSE, solve as qsolve, head_look
from .human import Human, HWalker, HPose, stand, solve as hsolve
from .quadruped import ap, about
from .props import *
from .noise import fbm
FPS = 24

def shake(t, a=.01, f=.35, seed=0): return np.array([float(fbm(t*f+seed+i*7.3, .5, 3, seed=seed+i)) for i in range(3)])*a
def cam_path(t, dur, a, b, fov=(40, 40), e=ease, hand=.0, seed=0, **k):
    """a,b = (eye,target); плавный перелёт с опциональным «дыханием» ручной камеры."""
    u = e(t/dur) if e else clamp(t/dur); s = shake(t, hand, seed=seed) if hand else 0; return dict(eye=lerp(np.array(a[0], float), np.array(b[0], float), u)+s, target=lerp(np.array(a[1], float), np.array(b[1], float), u)+s*.5, fov=lerp(fov[0], fov[1], u), **k)
def soft(x): x = clamp(x); return x*.5+.5*x*x*(3-2*x)      # почти линейно, мягкие края

class Shot:
    id = ''; dur = 5.; world = True; preroll = 0.
    LOOK = {}
    _world = None
    def __init__(s, R): s.R = R; s.props = []; s.grass = []; s.cloths = []; s.actors = []; s.parts = []; s.fx = []; s.sky = None; s.cache = {}; s.last = None
    # --- декорации
    def terrain(s, sun, focus=(0, 0), near_r=1300., data_fn=None, mods=(), **k):
        s.W = Shot._world = Shot._world or World(); s.W.mod = list(mods); s.W.prepare(s.R, norm(sun), focus, near_r, data_fn=data_fn, **k); s.hfn = lambda x, z: s.W.h1(x, z)
        # быстрый билинейный доступ к высоте для шагов
        g = {}
        def h(x, z):
            i, j = int(np.floor(x/.25)), int(np.floor(z/.25)); u, v = x/.25-i, z/.25-j
            def q(a, b):
                if (a, b) not in g: g[a, b] = s.W.h1(a*.25, b*.25)
                return g[a, b]
            return (q(i, j)*(1-u)+q(i+1, j)*u)*(1-v)+(q(i, j+1)*(1-u)+q(i+1, j+1)*u)*v
        s.h = h; return s.W
    def add_grass(s, center, **k): s.grass.append(Grass(s.R, s.W, center, **k))
    def prop(s, mesh, items, **k): p = Prop(s.R, mesh, items, **k); s.props.append(p); return p
    def on(s, x, z, yaw=0., sc=1., dy=0.): return (x, s.h(x, z)+dy, z, yaw, sc)
    # --- переопределяется в кадрах
    def setup(s): ...
    def update(s, t): ...
    def cam(s, t): return dict(eye=(0, 2, 8), target=(0, 1, 0), fov=40)
    def look(s, t): return s.LOOK
    def shadow(s, t): return None                      # (центр, радиус)
    # --- рендер
    def sim(s, t, dt): ...                             # физика ткани (последовательно)
    def advance(s, t):
        """Гарантирует последовательную симуляцию до момента t."""
        if s.last is None or t < s.last: s.last = t-max(s.preroll, 1.6 if s.cloths else 0)
        while s.last < t-1e-6: s.last = min(t, s.last+1/FPS); s.update(s.last); s.sim(s.last, 1/FPS)
    def frame(s, t):
        R = s.R; s.parts = []
        if s.cloths: s.advance(t); s.parts = []
        s.update(t); L = s.look(t); R.begin(L, s.cam(t), t); sh = s.shadow(t)
        if sh:
            R.shadow_begin(*sh)
            for a in s.actors: a[0].shadow(a[1])
            for p in s.props: p.shadow()
            R.shadow_end()
        R.main_begin(); s.background()
        for p in s.props: p.draw()
        for i, a in enumerate(s.actors): a[0].draw(a[1], idn=1+i % 24, **a[2])
        for c in s.cloths: c.draw()
        for g in s.grass: g.draw(R)
        if s.world: s.W.draw(R)
        s.extra(t)
        for p in s.parts: R.particles(p[0], p[1], p[2], **(p[3] if len(p) > 3 else {}))
        return R.finish()
    def background(s): s.R.sky(s.sky)
    def extra(s, t): ...
    def act(s, obj, B, **k): s.actors.append((obj, B, k))
    def part(s, p, **k): s.parts.append((*p, k))

def ride(human, horse_B, P, lean=.12, t=0., reins=True, ph=0., raise_r=None, seat=None):
    """Посадка всадника: таз на спине лошади, стремена, поводья."""
    k = human.s if hasattr(human, 's') and not callable(human.s) else human.k; j = human.j; M = horse_B[1]; sp = ap(M, (0, 1.265, -.12)) if seat is None else seat; Rb = horse_B[2][:3, :3]; H = HPose((0, 0, 0), 0.); fw = norm(Rb[:, 2]*[1, .5, 1]); up = v3(0, 1, 0); x = norm(np.cross(up, fw)); H.R = np.stack([x, np.cross(fw, x), fw], -1); H.pos = sp-H.R@v3(0, j['hips'][1]-.075*k, 0)
    H.hips = [lean*.4, 0, 0]; H.spine = [lean*.5+.03*np.sin(ph), 0, 0]; H.chest = [lean*.4, 0, 0]; H.neck = [-lean*.8, 0, 0]; hy = j['hips'][1]
    for f, q in (('L', 1), ('R', -1)): H.local[f] = dict(p=(q*.30, hy-.60*k, .10), pole=(q*.55, .15, 1), rot=(.05, q*.25, q*.10))
    if reins:
        n = ap(horse_B[3], (0, 1.34, .52))
        for f, q in (('L', 1), ('R', -1)): H.hand[f] = n+x*q*.07+up*.05
    if raise_r is not None: H.hand.pop('R', None); H.arm['R'] = raise_r
    return hsolve(j, H), H

def lie_wolf(pos, yaw, ground, t=0., curl=.45, head=(.55, .35), side=1, br=.35):
    """Волчица лежит, свернувшись; side — в какую сторону голова."""
    P = Pose((pos[0], ground(pos[0], pos[1]), pos[1]), yaw); P.h = -.535; P.roll = -.10*side; P.che = [0, curl*side, 0]; P.pel = [.05, -curl*side, -.35*side]; P.nk1 = [head[0], .55*side, 0]; P.nk2 = [.15, .50*side, 0]; P.hd = [head[1], .25*side, .10*side]; P.tail = [[.55, -.5*side], [.30, -.75*side], [.05, -.75*side]]; P.breath = .030*np.sin(t*2*np.pi*br); fw, sd = ry(yaw)@v3(0, 0, 1), ry(yaw)@v3(1, 0, 0)
    for f, (a, b, ln, pl) in dict(FL=(.70, .13, -1.42, (-1.2, -.62, .55)), FR=(.62, -.11, -1.42, (-1.2, -.62, .55)), HL=(.0, .27, -1.45, (.75, -.42, 1.)), HR=(-.03, -.25, -1.45, (.75, -.42, 1.))).items():
        x = 1 if f[1] == 'L' else -1
        if f[0] == 'H' and x == -side: pl = (.5, -1.5, -.8); b *= .45      # дальняя лапа подобрана под живот
        c = curl*side*(1 if f[0] == 'F' else -.6); q = ry(c)@v3(b, 0, a); p = P.pos+ry(yaw)@q; p[1] = ground(p[0], p[2])+.012; P.feet[f] = dict(p=p, yaw=yaw+c, lean=ln, pitch=0.); P.pole[f] = fw*pl[0]*.6+sd*x*pl[2]+v3(0, pl[1]+.5, 0)
    return P
LIE_R = np.stack([v3(0, 1, 0), v3(-1, 0, 0), v3(0, 0, 1)], -1)
def lie_child(j, k, pos, yaw, y, t=0., br=.45, curl=1., reach=None, hands=True):
    """Ребёнок лежит на боку, свернувшись. Голова — к −X в собственной системе (yaw поворачивает)."""
    P = HPose((0, 0, 0), yaw); P.R = LIE_R; hy = j['hips'][1]; P.pos = np.array([pos[0], y+.105*k*1.74/1.0*.62+.022, pos[1]])+ry(yaw)@v3(hy, 0, 0); b = np.sin(t*2*np.pi*br); P.hips = [.12*curl, 0, 0]; P.spine = [.24*curl+.012*b, 0, 0]; P.chest = [.22*curl+.020*b, 0, 0]; P.neck = [.20*curl, 0, .10]; P.head = [.10, 0, .10]
    for f, x in (('L', 1), ('R', -1)): P.local[f] = dict(p=(x*.055+.02, hy-.40*k-(.0 if x > 0 else .06), .20*k-(.02 if x > 0 else .10)), pole=(.12*x, .35, 1), rot=(.5, 0, 0))
    P.arm = {'L': [.95, .02, 1.55], 'R': [1.15, -.05, 1.75]}
    if hands:
        for f, q in (('L', (-.40*k, .035, .34*k)), ('R', (-.62*k, .030, .34*k))): P.hand[f] = v3(pos[0], y, pos[1])+ry(yaw)@v3(*q)
    if reach is not None: P.hand['L'] = np.asarray(reach, float)
    return P
def find_spot(W, near, alt, slope=.22, rad=2500, step=60):
    """Поиск естественной площадки на карте: нужная высота и пологость."""
    a = np.arange(-rad, rad+1, step); X, Z = np.meshgrid(a+near[0], a+near[1]); y = W.glob(X, Z); g = np.hypot(W.glob(X+40, Z)-W.glob(X-40, Z), W.glob(X, Z+40)-W.glob(X, Z-40))/80; c = g*3+np.abs(y-alt)/500+np.hypot(X-near[0], Z-near[1])/rad*.6+(g > slope)*2; i = np.unravel_index(c.argmin(), c.shape); return float(X[i]), float(Z[i])

def sit(j, k, pos, yaw, y, t=0., seat=.16, cross=True, lean=.10, seed=0):
    """Сидя: cross — по-степному, скрестив ноги; иначе на бревне (seat — высота таза в долях k)."""
    hy = j['hips'][1]; P = HPose((pos[0], y+seat*k-hy, pos[1]), yaw); fy = hy-seat*k+.075*k; b = np.sin(t*1.6+seed); P.hips = [-.12 if cross else -.05, 0, 0]; P.spine = [.10+lean+.010*b, .03*np.sin(t*.4+seed), 0]; P.chest = [.06+.012*b, 0, 0]; P.neck = [-.06, 0, 0]; P.head = [.04, .06*np.sin(t*.33+seed*2), 0]
    for f, x in (('L', 1), ('R', -1)):
        if cross: P.local[f] = dict(p=(-x*.10*k, fy, (.34 if x > 0 else .24)*k), pole=(x*1.2, .35, .55), rot=(.9, x*.9, 0)); P.hand[f] = P.pos+ry(yaw)@v3(x*.25*k, fy+.13*k, .30*k)
        else: P.local[f] = dict(p=(x*.13*k, fy-.02*k, .44*k+.05*x*k), pole=(x*.25, .5, 1), rot=(0, x*.2, 0)); P.hand[f] = P.pos+ry(yaw)@v3(x*.10*k, hy+.10*k, .36*k)
    return P
