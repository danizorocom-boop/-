"""Войлочный 3D-конструктор поверх Blender (bpy): меш + ворс, вся форма и цвет считаются кодом."""
import bpy, math, numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree

RNG = np.random.default_rng(7)


def rgb(h):
    """#hex (sRGB) -> линейный цвет"""
    h = h.lstrip('#')
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


# ---------------------------------------------------------------- материалы
_M = {}


def mat(kind, **kw):
    key = (kind, tuple(sorted(kw.items())))
    if key in _M:
        return _M[key]
    m = bpy.data.materials.new(kind)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    I = b.inputs
    if kind in ('felt', 'skin', 'hair', 'fuzz', 'skinfuzz'):
        a = nt.nodes.new('ShaderNodeAttribute')
        a.attribute_name = 'Col'
        nt.links.new(a.outputs['Color'], I['Base Color'])
    if kind in ('felt', 'fuzz'):
        I['Roughness'].default_value = .95
        I['Specular IOR Level'].default_value = .1
        I['Sheen Weight'].default_value = .25
    if kind == 'felt':
        tc = nt.nodes.new('ShaderNodeTexCoord')
        n = nt.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = 90
        n.inputs['Detail'].default_value = 3
        bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = .5
        bp.inputs['Distance'].default_value = .02
        nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
        nt.links.new(n.outputs[0], bp.inputs['Height'])
        nt.links.new(bp.outputs[0], I['Normal'])
    if kind == 'skin':
        I['Roughness'].default_value = .5
        I['Specular IOR Level'].default_value = .3
        I['Subsurface Weight'].default_value = .18
        I['Subsurface Radius'].default_value = (.12, .04, .02)
        I['Subsurface Scale'].default_value = .25
    if kind == 'skinfuzz':
        I['Roughness'].default_value = .7
    if kind == 'hair':
        I['Roughness'].default_value = .38
        I['Specular IOR Level'].default_value = .55
    if kind == 'plain':
        I['Base Color'].default_value = (*rgb(kw['c']), 1)
        I['Roughness'].default_value = kw.get('r', .5)
        I['Metallic'].default_value = kw.get('metal', 0)
        I['Coat Weight'].default_value = kw.get('coat', 0)
    if kind == 'glow':
        I['Emission Color'].default_value = (*rgb(kw['c']), 1)
        I['Emission Strength'].default_value = kw.get('e', 2)
        I['Base Color'].default_value = (*rgb(kw['c']), 1)
    _M[key] = m
    return m


# ---------------------------------------------------------------- геометрия
def link(o, parent=None):
    bpy.context.scene.collection.objects.link(o)
    if parent is not None:
        o.parent = parent
    return o


def empty(name, parent=None, loc=(0, 0, 0)):
    o = link(bpy.data.objects.new(name, None), parent)
    o.location = loc
    return o


def grid(nu, nv, fn, wrap=True, caps=True):
    """поверхность вращения: fn(u 0..1, v 0..1) -> (x,y,z)"""
    U, V = np.meshgrid(np.arange(nu) / nu, np.linspace(0, 1, nv))
    P = np.stack(fn(U, V), -1).reshape(-1, 3)
    F = [(j * nu + i, j * nu + (i + 1) % nu, (j + 1) * nu + (i + 1) % nu, (j + 1) * nu + i)
         for j in range(nv - 1) for i in range(nu)]
    return P, F


def ellipsoid(r, c=(0, 0, 0), nu=48, nv=30, p=2.0):
    """p>2 — «кубичнее»"""
    def f(u, v):
        a, b = 2 * np.pi * u, np.pi * (v - .5)
        s = lambda x: np.sign(x) * np.abs(x) ** (2 / p)
        return (c[0] + r[0] * s(np.cos(b)) * s(np.cos(a)), c[1] + r[1] * s(np.cos(b)) * s(np.sin(a)), c[2] + r[2] * s(np.sin(b)))
    return grid(nu, nv, f)


def capsule(a, b, ra, rb=None, nu=28, nv=26):
    """капсула от a до b, радиус меняется от ra к rb"""
    rb = ra if rb is None else rb
    a, b = Vector(a), Vector(b)
    L = (b - a).length
    q = Vector((0, 0, 1)).rotation_difference((b - a).normalized()) if L > 1e-6 else Quaternion()
    def f(u, v):
        t = 2 * np.pi * u
        bot, top = v < .3, v > .7
        ang = np.where(bot, (v / .3 - 1) * np.pi / 2, np.where(top, (v - .7) / .3 * np.pi / 2, 0))
        k = np.clip((v - .3) / .4, 0, 1)
        r = (ra + (rb - ra) * k)
        z = np.where(bot, np.sin(ang) * ra, np.where(top, L + np.sin(ang) * rb, k * L))
        return r * np.cos(ang) * np.cos(t), r * np.cos(ang) * np.sin(t), z
    P, F = grid(nu, nv, f)
    R = np.array(q.to_matrix())
    return P @ R.T + np.array(a), F


def lathe(prof, nu=56, nv=40, sy=1.0):
    """prof: [(z, r)], сглаженный профиль, sy — сплющивание по глубине"""
    z, r = np.array(prof, float).T
    s = np.linspace(0, 1, len(z))
    def f(u, v):
        t = 2 * np.pi * u
        k = v * (len(z) - 1)
        i = np.clip(k.astype(int), 0, len(z) - 2)
        w = k - i
        w = w * w * (3 - 2 * w) * .35 + w * .65
        R = r[i] * (1 - w) + r[i + 1] * w
        Z = z[i] * (1 - w) + z[i + 1] * w
        return R * np.cos(t), R * sy * np.sin(t), Z
    return grid(nu, nv, f)


def box(size, c=(0, 0, 0), bev=.05, n=10):
    P, F = ellipsoid([s / 2 for s in size], c, 4 * n, 2 * n, p=14)
    return P, F


def merge(*parts):
    P, F, n = [], [], 0
    for p, f in parts:
        P.append(p)
        F += [tuple(i + n for i in q) for q in f]
        n += len(p)
    return np.concatenate(P), F


def raw_mesh(name, P, F):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in P], [], F)
    me.validate()
    me.update()
    return me


def remesh(P, F, voxel, smooth=6):
    """слить части в одну мягкую форму"""
    o = link(bpy.data.objects.new('tmp', raw_mesh('tmp', P, F)))
    m = o.modifiers.new('r', 'REMESH')
    m.mode = 'VOXEL'
    m.voxel_size = voxel
    s = o.modifiers.new('s', 'SMOOTH')
    s.iterations = smooth
    s.factor = .5
    dg = bpy.context.evaluated_depsgraph_get()
    me = o.evaluated_get(dg).to_mesh()
    Q = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('co', Q)
    G = [tuple(p.vertices) for p in me.polygons]
    bpy.data.objects.remove(o)
    return Q.reshape(-1, 3), G


def tint(color, P):
    if callable(color):
        return np.asarray(color(P), float)
    return np.broadcast_to(rgb(color), (len(P), 3)).copy()


def mesh(name, geo, color='#ffffff', kind='felt', parent=None, loc=(0, 0, 0), m=None):
    P, F = geo
    me = raw_mesh(name, P, F)
    me.shade_smooth()
    a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    C = np.ones((len(me.vertices), 4), np.float32)
    C[:, :3] = tint(color, P)
    a.data.foreach_set('color', C.ravel())
    me.materials.append(m or mat(kind))
    o = link(bpy.data.objects.new(name, me), parent)
    o.location = loc
    return o


def strands(name, pts, col, r0, r1, kind, parent, loc=(0, 0, 0)):
    """pts: (n, k, 3)"""
    n, k, _ = pts.shape
    cu = bpy.data.hair_curves.new(name)
    cu.add_curves([k] * n)
    cu.attributes['position'].data.foreach_set('vector', pts.astype(np.float32).ravel())
    ra = cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT')
    ra.data.foreach_set('value', np.tile(np.linspace(r0, r1, k), n).astype(np.float32))
    c = cu.attributes.new('Col', 'FLOAT_COLOR', 'CURVE')
    C = np.ones((n, 4), np.float32)
    C[:, :3] = col
    c.data.foreach_set('color', C.ravel())
    cu.materials.append(mat(kind))
    o = link(bpy.data.objects.new(name, cu), parent)
    o.location = loc
    return o


def sample(P, F, n, keep=None):
    """равномерные точки на поверхности с гладкими нормалями"""
    T = np.array([t for f in F for t in ([(f[0], f[1], f[2])] + ([(f[0], f[2], f[3])] if len(f) == 4 else []))])
    A, B, C = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    fn = np.cross(B - A, C - A)
    N = np.zeros_like(P)
    for i in range(3):
        np.add.at(N, T[:, i], fn)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
    w = np.linalg.norm(fn, axis=1)
    idx = RNG.choice(len(T), n, p=w / w.sum())
    u, v = RNG.random((2, n))
    s = u + v > 1
    u[s], v[s] = 1 - u[s], 1 - v[s]
    k = np.stack([1 - u - v, u, v], 1)[:, :, None]
    X = (P[T[idx]] * k).sum(1)
    Nn = (N[T[idx]] * k).sum(1)
    Nn /= np.linalg.norm(Nn, axis=1, keepdims=True) + 1e-12
    if keep is not None:
        q = keep(X)
        X, Nn = X[q], Nn[q]
    return X, Nn


def area(P, F):
    f = np.array([q[:3] for q in F])
    k = 2 if len(F[0]) == 4 else 1
    return np.linalg.norm(np.cross(P[f[:, 1]] - P[f[:, 0]], P[f[:, 2]] - P[f[:, 0]]), axis=1).sum() * k / 2


DENS = 1.0


def fuzz(name, geo, color, parent=None, loc=(0, 0, 0), length=.03, dens=15000, r=.0019, wild=.8, kind='fuzz', keep=None, down=.25, maxn=70000):
    """короткий ворс: волоски торчат, заламываются и чуть свисают"""
    P, F = geo
    n = int(min(area(P, F) * dens * DENS, maxn))
    X, N = sample(P, F, n, keep)
    n = len(X)
    D = N + RNG.normal(0, wild, (n, 3)) * .6
    D /= np.linalg.norm(D, axis=1, keepdims=True)
    D2 = D + RNG.normal(0, wild, (n, 3)) - np.array([0, 0, down])
    D2 /= np.linalg.norm(D2, axis=1, keepdims=True)
    L = (length * RNG.uniform(.45, 1.15, n))[:, None]
    p1 = X + D * L * .5
    pts = np.stack([X - N * .004, X + D * L * .25, p1, p1 + D2 * L * .5], 1)
    C = tint(color, X) * RNG.uniform(.78, 1.22, (n, 1))
    return strands(name, pts, np.clip(C, 0, 1), r, r * .45, kind, parent, loc)


def fuzzy(name, geo, color, parent=None, loc=(0, 0, 0), **kw):
    """меш и ворс на нём"""
    o = mesh(name, geo, color, 'felt', parent, loc)
    fuzz(name + '_f', geo, color, o, **kw)
    return o


def text(s, size, color, parent, loc, rot=(math.pi / 2, 0, 0), font=None, ext=.012, m=None, bevel=.004):
    cu = bpy.data.curves.new('txt', 'FONT')
    cu.body = s
    cu.size = size
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.extrude = ext
    cu.bevel_depth = bevel
    if font:
        cu.font = bpy.data.fonts.load(font, check_existing=True)
    cu.materials.append(m or mat('plain', c=color, r=.9))
    o = link(bpy.data.objects.new('txt', cu), parent)
    o.location = loc
    o.rotation_euler = rot
    return o
