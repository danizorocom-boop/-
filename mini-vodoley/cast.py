"""Персонажи: мальчик, мама, папа, соседка. Смотрят в сторону -Y, стоят ногами на z=0."""
import math, numpy as np
from felt import *

SKIN = '#f0b596'


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, k):
    k = np.asarray(k)[:, None]
    return a * (1 - k) + b * k


class Face:
    """проекция плоских деталей лица на голову"""
    def __init__(s, geo):
        s.t = BVHTree.FromPolygons([tuple(p) for p in geo[0]], geo[1])

    def at(s, x, z, off=0.0):
        h, n, _, _ = s.t.ray_cast(Vector((x, -3, z)), Vector((0, 1, 0)))
        return np.array(h + n * off) if h else np.array((x, 0, z))


MOUTHS = {  # имя: (ширина, раскрытие, изгиб уголков, зубы, язык)
    'rest': (.85, .0, .10, 0, 0), 'smile': (1.15, .0, .42, 0, 0), 'frown': (.9, .0, -.42, 0, 0), 'smirk': (1.0, .0, .25, 0, 0),
    'm': (.7, .0, .0, 0, 0), 'e': (1.1, .42, .12, 1, 0), 'a': (1.0, .85, .10, 1, 1), 'o': (.55, .72, .0, 0, 0),
    'grin': (1.35, .5, .5, 1, 0), 'angry': (1.15, .5, -.35, 1, 0)}


def mouth(name, face, parent, w, z0, lip, lipr):
    W, O, B, teeth, tongue = MOUTHS[name]
    W *= w; O *= w; B *= w
    root = empty('mouth_' + name, parent)
    curve = lambda x: B * (x / W) ** 2 - B * .5 + (B * .5 * x / W if name == 'smirk' else 0)
    if O == 0:
        xs = np.linspace(-W, W, 15)
        pts = [face.at(x, z0 + curve(x), lipr * .35) for x in xs]
        rad = lipr * (1 - .45 * np.abs(xs / W) ** 2)
        geo = merge(*[capsule(pts[i], pts[i + 1], rad[i], rad[i + 1], 12, 10) for i in range(14)])
        mesh('lip', geo, lip, 'skin', root)
        return root
    t = np.linspace(0, 2 * np.pi, 41)[:-1]
    ox = W * np.cos(t)
    oz = np.sin(t)
    oz = np.where(oz > 0, oz * .38, oz * .9) * O * (1 - .25 * np.abs(np.cos(t)) ** 3)
    ring = [face.at(x, z0 + curve(x) + zz, lipr * .3) for x, zz in zip(ox, oz)]
    mesh('lip', merge(*[capsule(ring[i], ring[(i + 1) % 40], lipr, None, 10, 8) for i in range(40)]), lip, 'skin', root)

    def fill(k, cx, cz, off, clip=None):
        P, F = [], []
        R = np.linspace(0, 1, 7)
        for r in R:
            for x, zz in zip(ox, oz):
                X, Z = x * r * k[0] + cx, zz * r * k[1] + cz
                if clip: Z = max(Z, clip)
                P.append(face.at(X, z0 + curve(X) + Z, off))
        for j in range(6):
            for i in range(40):
                F.append((j * 40 + i, j * 40 + (i + 1) % 40, (j + 1) * 40 + (i + 1) % 40, (j + 1) * 40 + i))
        return np.array(P), F
    o = mesh('in', fill((1, 1), 0, 0, .003), '#3a0a12', 'skin', root)
    o.data.materials[0] = mat('plain', c='#3a0a12', r=.6)
    if tongue:
        o = mesh('tongue', fill((.62, .42), 0, -O * .48, .008), '#d8505c', 'skin', root)
        o.data.materials[0] = mat('plain', c='#d8505c', r=.45)
    if teeth:
        o = mesh('teeth', fill((.9, .8), 0, O * .02, .006, clip=O * .02), '#fff8ec', 'skin', root)
        o.data.materials[0] = mat('plain', c='#fff6e6', r=.3)
    return root


def eye(parent, pos, r, rz, skin, iris, lash, lid_col):
    """глаз: белок, зрачок, веки — всё вращается"""
    e = empty('eye', parent, pos)
    e.scale = (r, r * .62, r * rz)
    w = mesh('white', ellipsoid((1, 1, 1)), '#ffffff', 'skin', e)
    w.data.materials[0] = mat('plain', c='#fbf8f2', r=.18, coat=.6)
    g = empty('gaze', e)

    def cap(R, a, n=10):
        P, F = [(0, -R, 0)], []
        for j in range(1, n + 1):
            t = a * j / n
            for i in range(32):
                q = 2 * np.pi * i / 32
                P.append((R * np.sin(t) * np.cos(q), -R * np.cos(t), R * np.sin(t) * np.sin(q)))
        F += [(0, 1 + i, 1 + (i + 1) % 32) for i in range(32)]
        F += [(1 + j * 32 + i, 1 + (j + 1) * 32 + i, 1 + (j + 1) * 32 + (i + 1) % 32, 1 + j * 32 + (i + 1) % 32) for j in range(n - 1) for i in range(32)]
        return np.array(P), F
    i1 = mesh('iris', cap(1.012, .56), iris, 'skin', g)
    i1.data.materials[0] = mat('plain', c=iris, r=.15, coat=.8)
    p = mesh('pupil', cap(1.02, .36), '#070708', 'skin', g)
    p.data.materials[0] = mat('plain', c='#070708', r=.12, coat=1)
    s = mesh('spark', cap(1.035, .12), '#ffffff', 'skin', g)
    s.data.materials[0] = mat('glow', c='#ffffff', e=1.6)
    s.rotation_euler = (-.24, 0, -.24)
    lids = []
    for sign in (1, -1):
        t = empty('lidtilt', e)
        o = empty('lid', t)
        P, F = ellipsoid((1.07, 1.07, 1.07), nu=48, nv=40)
        keep = [f for f in F if all(P[i][1] > -.02 for i in f)]
        mesh('shell', (P, keep), lid_col, 'skin', o)
        a = np.linspace(0, np.pi, 25)
        rim = [(1.075 * np.cos(x), -.02, sign * 1.075 * np.sin(x)) for x in a]
        k = .075 if sign > 0 else .028
        q = mesh('lash', merge(*[capsule(rim[i], rim[i + 1], k, None, 8, 8) for i in range(24)]), lash, 'skin', o)
        q.data.materials[0] = mat('plain', c=lash, r=.5)
        lids.append((t, o))
    return dict(root=e, gaze=g, up=lids[0], lo=lids[1])


def shell_hair(head_r, c, phimax, color, parent, n=9000, thick=.06, seglen=.8, wig=.05, locks=0, lockamp=.0, tip=.02, r=.0045, kpts=9, crown=(0, 0), swirl=0., vol=None):
    """волосы-шапка: пряди текут от макушки к линии роста phimax(azimuth). azimuth 0 = лицо (-Y)"""
    rx, ry, rz = head_r
    vol = vol or (lambda a, p: 0 * a)

    def pt(a, ph, d):
        k = 1 + 0 * a
        x = np.sin(ph) * np.sin(a) * (rx + d) + crown[0] * np.cos(ph / 2) ** 2
        y = -np.sin(ph) * np.cos(a) * (ry + d) + crown[1] * np.cos(ph / 2) ** 2
        z = np.cos(ph) * (rz + d)
        return np.stack([x + c[0], y + c[1], z + c[2]], -1)
    dep = lambda a, v, ph: thick * (1 - .55 * v ** 5) * (1 + lockamp * np.cos(locks * a + 2.2 * np.sin(2 * a + 1) + 1.5 * v)) + vol(a, ph)

    def cap(u, v):
        a = 2 * np.pi * u
        ph = np.maximum(v, 1e-3) * phimax(a) * .985
        q = pt(a, ph, dep(a, v, ph) - .006)
        return q[..., 0], q[..., 1], q[..., 2]
    geo = grid(96, 40, cap)
    dark = lambda P: np.broadcast_to(rgb(color) * .55, (len(P), 3))
    mesh('haircap', geo, dark, 'felt', parent)
    a0 = RNG.uniform(0, 2 * np.pi, n)
    pm = phimax(a0)
    f0 = np.sqrt(RNG.uniform(0, 1, n)) * pm * .98
    f1 = np.minimum(f0 + seglen * RNG.uniform(.6, 1.1, n), pm + RNG.normal(0, tip, n))
    f1 = np.maximum(f1, f0 + .05)
    s = np.linspace(0, 1, kpts)[None]
    ph = f0[:, None] * (1 - s) + f1[:, None] * s
    lk = np.round(a0 * (locks or 30) / (2 * np.pi))
    wob = np.sin(lk * 12.9898) * wig
    a = a0[:, None] + wob[:, None] * s + swirl * ph + RNG.normal(0, .03, (n, 1)) * s
    v = ph / pm[:, None]
    d = dep(a, v, ph) + RNG.uniform(-.006, .014, (n, 1)) + RNG.normal(0, .008, (n, 1)) * s
    pts = pt(a, ph, d)
    C = rgb(color) * RNG.uniform(.65, 1.45, (n, 1))
    strands('hair', pts, np.clip(C, 0, 1), r, r * .5, 'hair', parent)


def tuft(parent, base, tip, r, color, n=500, bend=(0, 0, 0)):
    """вихор: прядь из волосков, сходящихся к кончику"""
    b, t, k = np.array(base), np.array(tip), np.array(bend)
    s = np.linspace(0, 1, 8)[None, :, None]
    off = RNG.normal(0, 1, (n, 3)); off /= np.linalg.norm(off, axis=1, keepdims=True)
    off *= r * RNG.uniform(.3, 1, (n, 1))
    core = b + (t - b) * s + k * (s * (1 - s) * 4)
    pts = core + off[:, None] * (1 - s ** 1.6 * .93) * (.75 + .5 * np.sin(np.pi * s * .8))
    C = rgb(color) * RNG.uniform(.65, 1.4, (n, 1))
    strands('tuft', pts, np.clip(C, 0, 1), .005, .0025, 'hair', parent)


def hand(parent, side, kind, r, skin):
    """кисть вдоль -Z, большой палец вперёд"""
    k = r
    parts = [ellipsoid((.95 * k, .55 * k, 1.05 * k), (0, 0, -.85 * k), 24, 16), capsule((0, 0, .5 * k), (0, 0, -.5 * k), .5 * k, .62 * k)]
    curl = {'open': .18, 'fist': 1.75, 'point': 1.75, 'flat': .0}[kind]
    for i, x in enumerate((-.62, -.21, .21, .62)):
        c = curl
        if kind == 'point' and i == (1 if side > 0 else 2): c = 0.
        p = Vector((x * k * 1.1, 0, -1.55 * k))
        ang = 0
        for j, L in enumerate((.62, .52)):
            ang += c * (1 if j else .8)
            q = p + Vector((x * .16 * k * (1 - min(c, 1)), -math.sin(ang) * L * k, -math.cos(ang) * L * k))
            parts.append(capsule(p, q, .27 * k, .24 * k, 14, 12))
            p = q
    th = (-.55 if kind in ('fist', 'point') else -.35)
    s = -side
    parts.append(capsule((s * .55 * k, -.15 * k, -.5 * k), (s * (1.05 if kind in ('open', 'flat') else .6) * k, -.6 * k, -1.25 * k), .28 * k, .24 * k, 14, 12))
    g = remesh(*merge(*parts), voxel=k * .13, smooth=4)
    o = mesh('hand_' + kind, g, lambda P: mix(rgb(skin), rgb('#e88a78'), smoothstep(-1.7 * k, -2.7 * k, P[:, 2]) * .45), 'skin', parent)
    return o


class Char:
    def __init__(s, name, c):
        s.n, s.c = name, c
        s.root = empty(name)
        s.hip = empty(name + '_hip', s.root, (0, 0, c['hip']))
        s.body()
        s.neck = empty(name + '_neck', s.hip, (0, 0, c['neck_z'] - c['hip']))
        n = c['neck_r']
        mesh('neck', capsule((0, 0, -.1), (0, 0, c['neck_l'] + .1), n * 1.05, n), c['skin'], 'skin', s.neck)
        s.head = empty(name + '_head', s.neck, (0, 0, c['neck_l']))
        s.make_head()
        s.arms = {}
        for side in (-1, 1):
            s.arms[side] = s.make_arm(side)
        s.legs = {} if c.get('skirt') else {side: s.make_leg(side) for side in (-1, 1)}
        if c.get('skirt'):
            for side in (-1, 1): s.shoe(s.root, (side * c['hipw'], -.05, 0))

    # ---- тело
    def body(s):
        c = s.c
        z0 = c['hip']
        geo = lathe([(z - z0, r) for z, r in c['torso']], sy=c.get('depth', .78))
        fuzzy('torso', geo, c['sweater'], s.hip, **c.get('wool', {}))
        cz, cr = c['collar']
        t = np.linspace(0, 2 * np.pi, 25)
        ring = [(cr * np.cos(a), cr * .9 * np.sin(a), cz - z0) for a in t]
        fuzzy('collar', merge(*[capsule(ring[i], ring[i + 1], c.get('collar_t', .05), None, 14, 10) for i in range(24)]), c['collar_c'], s.hip, **c.get('wool', {}))
        if c.get('skirt'):
            g = lathe([(z - z0, r) for z, r in c['skirt'][0]], sy=.85)
            fuzzy('skirt', g, c['skirt'][1], s.hip, **c.get('wool', {}))

    def make_arm(s, side):
        c = s.c
        S = empty('sh', s.hip, (side * c['sh'][0], 0, c['sh'][1] - c['hip']))
        l1, l2, r1, r2 = c['arm']
        up, lo = empty('up', S), empty('lo', S)
        col = c.get('sleeve', c['sweater'])
        w = c.get('wool', {})
        fuzzy('uparm', capsule((0, 0, 0), (0, 0, -l1), r1, r2), col, up, **w)
        fuzzy('loarm', capsule((0, 0, 0), (0, 0, -l2 + r2 * .5), r2, r2 * .92), col, lo, **w)
        cu = [(r2 * .8 * np.cos(a), r2 * .8 * np.sin(a), -l2 - r2 * .05) for a in np.linspace(0, 2 * np.pi, 17)]
        fuzzy('cuff', merge(*[capsule(cu[i], cu[i + 1], r2 * .34, None, 10, 8) for i in range(16)]), c['collar_c'], lo, **w)
        wr = empty('wr', lo, (0, 0, -l2 - r2 * .45))
        hands = {k: hand(wr, side, k, c['hand'], c['skin']) for k in ('open', 'fist', 'point')}
        return dict(S=S, up=up, lo=lo, wr=wr, hands=hands, side=side)

    def make_leg(s, side):
        c = s.c
        l1, l2, r1, r2 = c['leg']
        H = empty('hipj', s.root)
        up, lo = empty('thigh', H), empty('shin', H)
        fuzzy('th', capsule((0, 0, .02), (0, 0, -l1), r1, r2), c['pants'], up, length=.018, dens=12000)
        fuzzy('sn', capsule((0, 0, 0), (0, 0, -l2 + .02), r2, r2 * .95), c['pants'], lo, length=.018, dens=12000)
        ft = empty('foot', s.root)
        s.shoe(ft, (0, 0, 0))
        return dict(up=up, lo=lo, foot=ft, side=side)

    def shoe(s, parent, loc):
        r, col, sole = s.c['shoe']
        g = remesh(*merge(ellipsoid((.72 * r, 1.25 * r, .55 * r), (0, -.45 * r, .5 * r)), capsule((0, .1 * r, .5 * r), (0, .1 * r, 1.1 * r), .62 * r)), voxel=r * .12)
        g = (np.column_stack([g[0][:, :2], np.maximum(g[0][:, 2], .02)]), g[1])
        fuzzy('shoe', g, col, parent, loc, length=.014, dens=14000)

    # ---- голова
    def make_head(s):
        c = s.c
        r = np.array(c['head'])
        C = np.array((0, 0, r[2] * .93))
        s.hr, s.hc = r, C
        P, F = ellipsoid(r, C, 64, 44, p=c.get('hp', 2.15))
        zz = (P[:, 2] - C[2]) / r[2]
        k = 1 + c.get('cheek', .06) * np.exp(-((zz + .35) / .35) ** 2) - c.get('chin', .1) * smoothstep(-.35, -1, zz)
        P[:, 0] *= k
        P[:, 1] *= 1 + (k - 1) * .5
        s.face = Face((P, F))
        nx, nz, nr = c['nose']
        y = s.face.at(0, C[2] + nz)[1]
        e = c['ear']
        parts = [(P, F), ellipsoid((nr * nx, nr * .9, nr * c.get('nose_h', 1)), (0, y - nr * .42, C[2] + nz), 24, 16)]
        if c.get('nose_bridge'):
            parts.append(capsule((0, s.face.at(0, C[2] + nz + c['nose_bridge'])[1] + .03, C[2] + nz + c['nose_bridge']), (0, y - nr * .5, C[2] + nz), nr * .45, nr * .7))
        for sd in (-1, 1):
            parts.append(ellipsoid((e * .5, e * .42, e), (sd * (r[0] * 1.02), .02, C[2] - .04), 24, 16))
        geo = remesh(*merge(*parts), voxel=min(r) * .055, smooth=3)
        sk = rgb(c['skin']); bl = rgb(c.get('blush', '#e8604f'))
        ex, ez, er = c['eye'][:3]
        bx, bz = c.get('blush_at', (ex * 1.35, ez - er * 1.9))

        def col(Q):
            q = Q - C
            front = smoothstep(.0, -.2, q[:, 1])
            b = np.exp(-(((np.abs(q[:, 0]) - bx) / (er * .95)) ** 2 + ((q[:, 2] - bz) / (er * .75)) ** 2)) * front * c.get('blush_k', .7)
            n = np.exp(-((q[:, 0] / (nr * 1.3)) ** 2 + ((q[:, 2] - nz) / (nr * 1.1)) ** 2)) * front * .35
            ea = smoothstep(r[0] * .98, r[0] * 1.12, np.abs(q[:, 0])) * .35
            return mix(np.broadcast_to(sk, (len(Q), 3)), bl, np.clip(b + n + ea, 0, 1))
        mesh('headm', geo, col, 'skin', s.head)
        s.eyes = {}
        for sd in (-1, 1):
            p = s.face.at(sd * ex, C[2] + ez)
            lid = np.clip(rgb(c['skin']) * np.array(c.get('lidk', (.97, .88, .86))), 0, 1)
            s.eyes[sd] = eye(s.head, p + np.array((0, er * .16, 0)), er, c['eye'][3], c['skin'], c['iris'], c['lash'], lambda Q, lid=lid: np.broadcast_to(lid, (len(Q), 3)))
        s.brows = {}
        bw, bh, br = c['brow']
        for sd in (-1, 1):
            p0 = s.face.at(sd * ex, C[2] + ez + bh)
            o = empty('brow', s.head, p0)
            xs = np.linspace(-bw, bw, 8)
            pts = [s.face.at(sd * ex + x, C[2] + ez + bh - (x / bw) ** 2 * bw * .22, br * .45) - p0 for x in xs]
            g = merge(*[capsule(pts[i], pts[i + 1], br * (1 - .3 * abs(xs[i] / bw)), None, 10, 8) for i in range(7)])
            fuzzy('br', g, c['brow_c'], o, length=.022, dens=16000, r=.0022, wild=.4)
            s.brows[sd] = (o, p0)
        mw, mz, lr = c['mouth']
        s.mouths = {k: mouth(k, s.face, s.head, mw, C[2] + mz, c['lip'], lr) for k in MOUTHS}
        c['hair'](s)

    # ---- поза
    def bone(s, up, lo, L1, L2, A, B, pole):
        """двухкостная кинематика: A->B, локоть в сторону pole"""
        A, B, pole = Vector(A), Vector(B), Vector(pole)
        d = B - A
        D = min(max(d.length, abs(L1 - L2) + .01), (L1 + L2) * .998)
        u = d.normalized()
        x = (L1 * L1 - L2 * L2 + D * D) / (2 * D)
        h = math.sqrt(max(L1 * L1 - x * x, 0))
        p = (pole - u * pole.dot(u))
        p = p.normalized() if p.length > 1e-5 else Vector((0, 1, 0))
        E = A + u * x + p * h
        W = A + u * D

        def orient(frm, to, ref):
            z = (frm - to).normalized()
            y = (ref - z * ref.dot(z)).normalized()
            xx = y.cross(z)
            return Matrix((xx, y, z)).transposed()
        back = Vector((0, 1, 0))
        for o, a, b in ((up, A, E), (lo, E, W)):
            z = (a - b).normalized()
            ref = back if abs(z.y) < .9 else Vector((0, 0, 1 if z.y < 0 else -1))
            o.location = a
            o.rotation_mode = 'QUATERNION'
            o.rotation_quaternion = orient(a, b, ref).to_quaternion()
        return E, W

    def pose(s, at=(0, 0, 0), rot=0, lean=(0, 0, 0), head=(0, 0, 0), lh=None, rh=None, lhk='open', rhk='open', lhr=(0, 0, 0), rhr=(0, 0, 0), lpole=None, rpole=None,
             mouth='rest', brow=(0, 0), lid=.25, lidt=0, lolid=.0, gaze=(0, 0), crouch=0, feet=None, sit=None):
        """углы в градусах; кисти — координаты относительно ног персонажа; side -1 = левая на экране"""
        c = s.c
        R = math.radians
        s.root.location = at
        s.root.rotation_euler = (0, 0, R(rot))
        hz = c['hip'] - crouch
        s.hip.location = (0, 0, hz)
        s.hip.rotation_euler = tuple(R(a) for a in lean)
        s.head.rotation_euler = (R(head[1]), R(head[2]), R(head[0]))
        s.neck.rotation_euler = (R(head[1] * .3), R(head[2] * .3), 0)
        l1, l2, r1, r2 = c['arm']
        for side, t, hk, hr, pole in ((-1, lh, lhk, lhr, lpole), (1, rh, rhk, rhr, rpole)):
            a = s.arms[side]
            sh = Vector((side * c['sh'][0], 0, c['sh'][1] - c['hip']))
            if t is None:
                T = Vector((side * (c['sh'][0] + .1 * (l1 + l2)), -.06, sh.z - (l1 + l2) * .97))
            else:
                T = Vector((t[0], t[1], t[2] - c['hip']))
            s.bone(a['up'], a['lo'], l1, l2, (0, 0, 0), T - sh, pole or (side * .5, .6, -.5))
            a['wr'].rotation_euler = tuple(R(x) for x in hr)
            for k, o in a['hands'].items(): o.hide_render = k != hk
        for side, L in s.legs.items():
            f = (feet or {}).get(side, (side * c['hipw'], 0, 0))
            ank = c['shoe'][0] * .8
            H = Vector((side * c['hipw'] * .8, 0, hz))
            s.bone(L['up'], L['lo'], c['leg'][0], c['leg'][1], H, Vector((f[0], f[1], f[2] + ank)), (side * .15, -1, .1))
            L['foot'].location = f
            L['foot'].rotation_euler = (0, 0, R(side * 12))
        for sd, e in s.eyes.items():
            e['gaze'].rotation_euler = (R(-gaze[1] * 30), 0, R(gaze[0] * 32))
            t, o = e['up']
            t.rotation_euler = (0, R(-sd * lidt), 0)
            o.rotation_euler = (R(8 + lid * 92), 0, 0)
            t, o = e['lo']
            t.rotation_euler = (0, R(sd * lidt * .3), 0)
            o.rotation_euler = (R(-4 - lolid * 80), 0, 0)
        for sd, (o, p0) in s.brows.items():
            o.location = (p0[0], p0[1] - .004, p0[2] + brow[0] * c['eye'][2])
            o.rotation_euler = (0, R(-sd * brow[1]), 0)
        for k, m in s.mouths.items():
            for ch in m.children: ch.hide_render = k != mouth


# ------------------------------------------------------------- узоры
def waves(base, line, z0, amp=.05, per=.2, gap=.11, w=.021, half=.21, front=True):
    """две волны Водолея на груди"""
    B, L = rgb(base), rgb(line)

    def f(P):
        x, y, z = P.T
        tri = (2 * np.abs(((x / per) % 1) - .5) - .5) * 2 * amp
        k = np.zeros(len(P))
        for dz in (gap / 2, -gap / 2):
            k = np.maximum(k, smoothstep(w * 1.5, w * .8, np.abs(z - z0 - dz - tri)))
        k *= (np.abs(x) < half) * (y < 0)
        return mix(np.broadcast_to(B, (len(P), 3)), L, k)
    return f


def dots(base, dot, step=.24, r=.07):
    B, D = rgb(base), rgb(dot)

    def f(P):
        a = np.arctan2(P[:, 0], -P[:, 1]) * .36
        row = np.round(P[:, 2] / step)
        u = a / step + (row % 2) * .5
        du, dv = (u - np.round(u)) * step, P[:, 2] - row * step
        return mix(np.broadcast_to(B, (len(P), 3)), D, smoothstep(r * 1.15, r * .9, np.hypot(du, dv)))
    return f


def stripes(a, b, h=.16, ph=0.):
    A, B = rgb(a), rgb(b)
    return lambda P: np.where(((P[:, 2] / h + ph) % 1 < .5)[:, None], A, B)


def rhombs(a, b, c, h=.34, w=.5):
    A, B, L = rgb(a), rgb(b), rgb(c)

    def f(P):
        u = np.arctan2(P[:, 0], -P[:, 1]) * .42 / w * 2
        v = P[:, 2] / h * 2
        p, q = (u + v) / 2, (u - v) / 2
        k = (np.floor(p) + np.floor(q)) % 2
        o = np.where((k > 0)[:, None], A, B)
        ln = np.minimum(np.abs((p + .5) % 1 - .5), np.abs((q + .5) % 1 - .5)) < .045
        return np.where(ln[:, None], L, o)
    return f


# ------------------------------------------------------------- причёски
def hair_boy(s):
    col = '#c2501c'

    def pm(a):
        d = np.abs(np.arctan2(np.sin(a), np.cos(a)))
        fringe = .96 + .045 * np.sin(a * 11) + .05 * np.sin(a * 5 + 1)
        return fringe + (1.30 - fringe) * smoothstep(.7, 1.1, d) + .75 * smoothstep(1.75, 2.3, d)
    shell_hair(s.hr, s.hc, pm, col, s.head, n=15000, thick=.085, locks=15, lockamp=.28, wig=.16, tip=.05, r=.0045, crown=(.05, .05), vol=lambda a, p: .05 * np.cos(p / 1.3) ** 2)
    z = s.hc[2] + s.hr[2] + .1
    tuft(s.head, (.03, .04, z - .08), (.20, -.02, z + .24), .075, col, 800, (-.06, 0, .05))
    tuft(s.head, (-.02, .05, z - .08), (-.12, .04, z + .17), .06, col, 600, (.03, 0, .03))
    tuft(s.head, (.10, .05, z - .09), (.33, .05, z + .07), .055, col, 500, (0, 0, .06))


def hair_mom(s):
    col = '#4a1230'

    def pm(a):
        d = np.abs(np.arctan2(np.sin(a), np.cos(a)))
        return .92 + .75 * smoothstep(.5, 1.5, d) + .35 * smoothstep(1.8, 2.5, d)
    shell_hair(s.hr, s.hc, pm, col, s.head, n=9000, thick=.045, locks=40, lockamp=.05, wig=.02, r=.004)
    R = .40
    top = s.hc + np.array((0, .06, s.hr[2] + R * .82))
    shell_hair((R, R * .95, R * .92), top, lambda a: 2.95 + 0 * a, col, s.head, n=15000, thick=.03, locks=26, lockamp=.35, wig=.05, swirl=.75, seglen=1.1, r=.0042)
    t = np.linspace(0, 2 * np.pi, 25)
    zz = top[2] - R * .9
    ring = [(.21 * np.cos(a), .06 + .21 * np.sin(a), zz) for a in t]
    fuzzy('band', merge(*[capsule(ring[i], ring[i + 1], .045, None, 12, 10) for i in range(24)]), '#ffc21a', s.head, length=.03)
    for sd in (-1, 1):
        o = mesh('earring', ellipsoid((.055, .055, .055), (sd * s.hr[0] * 1.12, -.02, s.hc[2] - .25), 20, 14), '#ffc21a', 'skin', s.head)
        o.data.materials[0] = mat('plain', c='#ffc21a', r=.25, coat=.6)


def hair_dad(s):
    col = '#1b2140'

    def pm(a):
        d = np.abs(np.arctan2(np.sin(a), np.cos(a)))
        return .84 + .05 * np.sin(a + .6) + (.66 + .10 * np.sin(a)) * smoothstep(.55, 1.15, d) + .42 * smoothstep(1.7, 2.3, d)
    shell_hair(s.hr, s.hc, pm, col, s.head, n=11000, thick=.07, locks=22, lockamp=.12, wig=.06, r=.0042, crown=(-.06, .02), vol=lambda a, p: .09 * np.exp(-((p - .55) / .4) ** 2) * (1 + np.cos(a - .5)) / 2)
    f, C = s.face, s.hc
    for sd in (-1, 1):  # усы
        a = f.at(sd * .01, C[2] - .155, .03); b = f.at(sd * .19, C[2] - .20, .035)
        tuft(s.head, a, b + np.array((sd * .05, 0, .045)), .062, col, 1100, (0, -.02, -.02))


def hair_gran(s):
    col = '#b79be0'
    parts = []
    r, C = s.hr, s.hc
    for ph, n, k in ((.0, 1, .2), (.55, 6, .2), (1.02, 9, .19), (1.45, 11, .17), (1.9, 9, .15)):
        for i in range(n):
            a = 2 * np.pi * (i + .5 * (n % 2)) / n
            d = abs(math.atan2(math.sin(a), math.cos(a)))
            if ph > 1.3 and d < 1.0: continue
            if ph > 1.8 and d < 1.6: continue
            if 1.0 < ph < 1.1 and d < .5: continue
            p = C + np.array((math.sin(ph) * math.sin(a) * (r[0] + .06), -math.sin(ph) * math.cos(a) * (r[1] + .05), math.cos(ph) * (r[2] + .08)))
            parts.append(ellipsoid((k, k, k), p, 20, 14))
    fuzzy('curls', merge(*parts), col, s.head, length=.075, dens=5200, r=.0036, wild=1.3, down=0, maxn=45000)
    for sd in (-1, 1):  # очки
        ex, ez, er = s.c['eye'][:3]
        c0 = s.face.at(sd * ex, C[2] + ez)
        t = np.linspace(0, 2 * np.pi, 33)
        ring = [(c0[0] + er * 1.5 * np.cos(a), c0[1] - er * .78 + abs(c0[0] + er * 1.5 * np.cos(a)) * .12, c0[2] + er * 1.45 * np.sin(a)) for a in t]
        g = merge(*[capsule(ring[i], ring[i + 1], .013, None, 8, 8) for i in range(32)], capsule(ring[0 if sd > 0 else 16], (sd * r[0] * 1.04, 0, c0[2]), .011))
        if sd > 0: g = merge(g, capsule(ring[16], (-ring[16][0], ring[16][1], ring[16][2]), .012))
        mesh('glasses', g, '#e8336d', 'skin', s.head).data.materials[0] = mat('plain', c='#e8336d', r=.25, coat=.7)


# ------------------------------------------------------------- состав
BOY = dict(hip=.56, neck_z=1.13, neck_l=.07, neck_r=.11, skin='#f4bd9c', depth=.8, hipw=.14,
           torso=[(.47, .0), (.47, .24), (.53, .30), (.70, .32), (.88, .29), (1.02, .24), (1.12, .16), (1.15, .0)],
           sweater=waves('#0fa3a3', '#ffc81e', .23), sleeve='#0fa3a3', collar=(1.12, .14), collar_c='#ffc81e', collar_t=.045,
           wool=dict(length=.032, dens=17000), sh=(.25, 1.0), arm=(.30, .29, .108, .092), hand=.068, pants='#e2572b', leg=(.24, .24, .13, .115), shoe=(.15, '#2c3fb5', ''),
           head=(.50, .45, .455), cheek=.09, chin=.12, nose=(1.0, -.095, .055), ear=.13, eye=(.175, .0, .112, 1.0), iris='#2a1a12', lash='#3a1710', blush_k=.62,
           brow=(.095, .165, .014), brow_c='#8f3212', mouth=(.115, -.245, .0115), lip='#cf4a3c', hair=hair_boy)
MOM = dict(hip=1.55, neck_z=2.66, neck_l=.26, neck_r=.085, skin='#f7cdb4', depth=.72, hipw=.16,
           torso=[(1.42, .0), (1.42, .30), (1.55, .36), (1.85, .36), (2.15, .37), (2.42, .33), (2.58, .22), (2.66, .13), (2.68, .0)],
           sweater=dots('#0b8f5a', '#ffe9d2'), collar=(2.64, .13), collar_c='#ff7fa8', wool=dict(length=.036, dens=11000),
           skirt=([(1.56, .0), (1.56, .32), (1.3, .40), (.7, .50), (.22, .56), (.20, .0)], '#7a2bb0'),
           sh=(.32, 2.42), arm=(.52, .48, .125, .105), hand=.078, shoe=(.17, '#ffc21a', ''),
           head=(.37, .36, .47), cheek=.05, chin=.28, nose=(.8, -.09, .042), nose_h=1.2, nose_bridge=.12, ear=.105, eye=(.145, .03, .098, .92), iris='#2f6b4a', lash='#14080f', lidk=(.9, .72, .86),
           blush_at=(.215, -.13), blush_k=.6, brow=(.085, .165, .013), brow_c='#4a1230', mouth=(.095, -.245, .021), lip='#d3122e', hair=hair_mom)
DAD = dict(hip=1.62, neck_z=2.80, neck_l=.20, neck_r=.105, skin='#eab08c', depth=.72, hipw=.17,
           torso=[(1.48, .0), (1.48, .34), (1.6, .40), (1.9, .42), (2.3, .42), (2.6, .36), (2.74, .22), (2.80, .13), (2.82, .0)],
           sweater=rhombs('#f08a1c', '#f6e2bd', '#c2281f'), sleeve='#f08a1c', collar=(2.77, .15), collar_c='#c2281f', wool=dict(length=.034, dens=11000),
           sh=(.37, 2.56), arm=(.56, .52, .135, .115), hand=.09, pants='#27357e', leg=(.78, .74, .17, .135), shoe=(.20, '#5a3020', ''),
           head=(.37, .37, .50), cheek=.05, chin=.14, nose=(1.0, -.06, .085), nose_h=1.15, nose_bridge=.14, ear=.13, eye=(.14, .08, .09, 1.0), iris='#3a66c8', lash='#2a1a18',
           blush_at=(.22, -.12), blush_k=.4, brow=(.095, .165, .026), brow_c='#1b2140', mouth=(.10, -.285, .016), lip='#b5543f', hair=hair_dad)
GRAN = dict(hip=1.15, neck_z=2.02, neck_l=.13, neck_r=.10, skin='#f2c4ae', depth=.85, hipw=.17,
            torso=[(1.0, .0), (1.0, .42), (1.15, .50), (1.4, .50), (1.68, .44), (1.88, .32), (2.0, .17), (2.03, .0)],
            sweater='#f0588c', collar=(2.0, .16), collar_c='#fff0dc', wool=dict(length=.055, dens=9500, r=.0021),
            skirt=([(1.2, .0), (1.2, .44), (.9, .52), (.5, .58), (.2, .60), (.18, .0)], stripes('#3a4fc4', '#2b3a9a', .2)),
            sh=(.40, 1.78), arm=(.40, .38, .15, .125), hand=.082, shoe=(.18, '#c2281f', ''),
            head=(.42, .40, .42), cheek=.1, chin=.1, nose=(1.1, -.07, .07), ear=.11, eye=(.15, .03, .085, 1.0), iris='#54707e', lash='#4a3550',
            blush_k=.85, brow=(.08, .17, .018), brow_c='#a58fd0', mouth=(.10, -.225, .018), lip='#e0305a', hair=hair_gran)
CAST = dict(boy=BOY, mom=MOM, dad=DAD, gran=GRAN)
