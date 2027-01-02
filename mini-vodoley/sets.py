"""Декорации, реквизит, свет."""
import math, numpy as np
from felt import *
from PIL import ImageFont

FONT = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'


def quad(p, color, kind='felt', parent=None):
    o = mesh('q', (np.array(p, float), [(0, 1, 2, 3)]), color, kind, parent)
    return o


def wall(color, y=2.3, w=14, h=10):
    return quad([(-w, y, 0), (w, y, 0), (w, y, h), (-w, y, h)], color)


def floor(a, b=None, step=.8, n=8):
    if b is None:
        return quad([(-14, -12, 0), (14, -12, 0), (14, 3, 0), (-14, 3, 0)], a)
    for k, c in ((0, a), (1, b)):
        P, F = [], []
        for i in range(-n, n):
            for j in range(-2 * n, 4):
                if (i + j) % 2 == k:
                    m = len(P)
                    P += [(i * step, j * step, 0), ((i + 1) * step, j * step, 0), ((i + 1) * step, (j + 1) * step, 0), (i * step, (j + 1) * step, 0)]
                    F.append((m, m + 1, m + 2, m + 3))
        mesh('tiles', (np.array(P), F), c)


def arch(w, h, d, loc, color, parent=None, kind='felt', m=None, fuzzed=False):
    """арка: прямоугольник с полукруглым верхом"""
    r = w / 2
    o = [(-r, 0)] + [(r * math.cos(math.pi - a), h - r + r * math.sin(a)) for a in np.linspace(0, math.pi, 28)] + [(r, 0)]
    n = len(o)
    P = [(x, 0, z) for x, z in o] + [(x, d, z) for x, z in o]
    F = [tuple(range(n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    ob = mesh('arch', (np.array(P), F), color, kind, parent, loc, m)
    ob.data.shade_flat()
    return ob


def letters(s, size, color, parent, y, z, jitter=5, seed=3):
    """детские буквы: каждая чуть повёрнута"""
    f = ImageFont.truetype(FONT, 200)
    rg = np.random.default_rng(seed)
    W = f.getlength(s) / 200 * size * 1.06
    x = -W / 2
    for ch in s:
        w = f.getlength(ch) / 200 * size * 1.06
        if ch != ' ':
            text(ch, size * 1.36 * rg.uniform(.96, 1.1), color, parent, (x + w / 2, y, z + rg.uniform(-.06, .06) * size), (math.pi / 2, 0, 0), FONT, ext=.006, bevel=.003).rotation_euler[1] = math.radians(rg.uniform(-jitter, jitter))
        x += w


def sign(lines, size, parent=None, loc=(0, 0, 0), color='#e0b070', colors=('#b3202a', '#1d3f9e', '#1d3f9e')):
    """картонка с надписью; lines: [(текст, кегль, z)]"""
    r = empty('sign', parent, loc)
    fuzzy('card', box((size[0], .05, size[1]), (0, 0, 0), n=8), color, r, length=.012, dens=9000, maxn=14000)
    for i, (s, k, z) in enumerate(lines):
        letters(s, k, colors[i % 3], r, -.045, z, seed=3 + i)
    return r


def candy(parent, loc, c, s=.07, rot=(0, 0, 0)):
    g = merge(ellipsoid((s, s * .8, s * .8), nu=20, nv=14), capsule((s * .8, 0, 0), (s * 1.7, 0, 0), s * .15, s * .55, 12, 8), capsule((-s * .8, 0, 0), (-s * 1.7, 0, 0), s * .15, s * .55, 12, 8))
    A, B = rgb(c), rgb('#fff4e2')
    o = mesh('candy', g, lambda P: np.where(((P[:, 0] / s * 1.6 + P[:, 2] / s * .6) % 1 < .4)[:, None], B, A), 'skin', parent, loc)
    o.rotation_euler = rot
    return o


def bag(parent=None, loc=(0, 0, 0), s=1.):
    g = lathe([(z * s, r * s) for z, r in [(0, 0), (0, .2), (.12, .31), (.34, .33), (.52, .22), (.6, .07), (.66, .10), (.74, .15), (.76, .0)]])
    P, F = g
    a = np.arctan2(P[:, 1], P[:, 0])
    P[:, :2] *= (1 + .07 * np.sin(a * 7 + P[:, 2] * 9))[:, None]
    o = mesh('bag', (P, F), '#23305e', 'skin', parent, loc)
    o.data.materials[0] = mat('plain', c='#2a3a78', r=.35)
    t = [(.085 * s * math.cos(q), .085 * s * math.sin(q), .6 * s) for q in np.linspace(0, 2 * np.pi, 13)]
    mesh('tie', merge(*[capsule(t[i], t[i + 1], .02 * s, None, 8, 8) for i in range(12)]), '#ffc81e', 'felt', o)
    return o


def round_table(loc, r, h, color, legs=True):
    e = empty('table', None, loc)
    fuzzy('top', lathe([(h - .1, 0), (h - .1, r * .97), (h - .05, r), (h, r * .97), (h, 0)], nu=72), color, e, length=.016, dens=12000, maxn=45000)
    if legs:
        for i in range(4):
            a = math.pi / 4 + i * math.pi / 2
            mesh('leg', capsule((r * .7 * math.cos(a), r * .7 * math.sin(a), 0), (r * .7 * math.cos(a), r * .7 * math.sin(a), h - .1), .06), color, 'felt', e)
    return e


def toy_blocks():
    for i, (x, y, c, a) in enumerate([(.0, -1.05, '#e8332f', 10), (.28, -1.25, '#ffc81e', 40), (-.18, -1.45, '#2a62d8', 70), (.52, -.95, '#39b54a', 25)]):
        o = fuzzy('block', box((.2, .2, .2), (0, 0, .1), n=6), c, None, (x, y, 0), length=.012, dens=12000)
        o.rotation_euler = (0, 0, math.radians(a))
    b = fuzzy('ball', ellipsoid((.17, .17, .17), (0, 0, .17)), lambda P: np.where((np.sin(np.arctan2(P[:, 1], P[:, 0]) * 3) > 0)[:, None], rgb('#ff6fa5'), rgb('#fff1dc')), None, (.95, -1.15, 0), length=.014, dens=12000)
    b.rotation_euler = (.5, .4, 0)


def cup(loc, c='#ffc81e'):
    o = mesh('cup', lathe([(0, 0), (0, .09), (.02, .1), (.2, .115), (.2, .095), (.04, .08), (.04, 0)], nu=32), c, 'skin', None, loc)
    o.data.materials[0] = mat('plain', c=c, r=.25, coat=.5)
    t = [(.11 + .06 * math.sin(a), 0, .11 + .06 * math.cos(a)) for a in np.linspace(0, math.pi, 10)]
    mesh('h', merge(*[capsule(t[i], t[i + 1], .016, None, 8, 8) for i in range(9)]), c, 'skin', o).data.materials[0] = mat('plain', c=c, r=.25, coat=.5)
    return o


def window(loc, night, parent=None):
    e = empty('win', parent, loc)
    arch(1.25, 1.75, .06, (0, 0, 0), '#fff2dc', e)
    arch(1.05, 1.58, .06, (0, -.02, .08), '#ffffff', e, m=mat('glow', c='#1b2f78' if night else '#9fd6ff', e=.55 if night else 1.0))
    mesh('fr', merge(capsule((0, -.05, .1), (0, -.05, 1.6), .025), capsule((-.5, -.05, .85), (.5, -.05, .85), .025)), '#fff2dc', 'felt', e)
    if night:
        o = mesh('moon', ellipsoid((.14, .03, .14), (.22, -.05, 1.22), 24, 16), '#fff3b8', 'skin', e)
        o.data.materials[0] = mat('glow', c='#fff0b0', e=1.5)


def picture(loc, c, fig):
    e = empty('pic', None, loc)
    fuzzy('fr', box((.75, .08, .9), n=8), c, e, length=.014, dens=8000, maxn=9000)
    quad([(-.29, -.05, -.36), (.29, -.05, -.36), (.29, -.05, .36), (-.29, -.05, .36)], '#fff1d8', parent=e)
    if fig == 'cat':
        g = merge(ellipsoid((.15, .03, .13), (0, -.06, .05), 20, 12), capsule((-.1, -.06, .13), (-.12, -.06, .24), .05, .015), capsule((.1, -.06, .13), (.12, -.06, .24), .05, .015), ellipsoid((.17, .03, .2), (0, -.05, -.18), 20, 12))
        mesh('f', g, '#f08a1c', 'felt', e)
    else:
        g = merge(*[ellipsoid((.07, .02, .07), (.11 * math.cos(a), -.06, .1 + .11 * math.sin(a)), 14, 10) for a in np.linspace(0, 2 * np.pi, 7)[:-1]])
        mesh('f', g, '#e8336d', 'felt', e)
        mesh('f', merge(ellipsoid((.06, .03, .06), (0, -.07, .1), 14, 10)), '#ffc81e', 'felt', e)
        mesh('f', capsule((0, -.055, .0), (.02, -.055, -.3), .018), '#2f9e4a', 'felt', e)


def plant(loc, s=1.):
    e = empty('plant', None, loc)
    e.scale = (s, s, s)
    fuzzy('pot', lathe([(0, 0), (0, .2), (.3, .27), (.36, .29), (.36, 0)], nu=32), '#e2572b', e, length=.014, dens=9000)
    for i in range(9):
        a, k = i * 2.4, .25 + .05 * (i % 4)
        tip = (k * 1.5 * math.cos(a), k * 1.5 * math.sin(a), .75 + .12 * (i % 5))
        mesh('st', capsule((0, 0, .3), tip, .018), '#2f8f45', 'felt', e)
        o = fuzzy('leaf', ellipsoid((.13, .05, .2), nu=20, nv=14), '#37b35a' if i % 2 else '#24934a', e, tip, length=.014, dens=9000)
        o.rotation_euler = (.5 * math.sin(a), .5 * math.cos(a), a)


def kitchen(night=False):
    wall('#ee6a50')
    floor('#8fdcc0', '#35a697')
    T, T2 = '#0f8a96', '#12a3ac'
    mesh('cab', box((9, .8, 1.5), (0, 1.9, .75), n=12), T)
    mesh('ctop', box((9.2, .95, .12), (0, 1.86, 1.55), n=10), '#ffe7c4')
    for i in range(-4, 5):
        mesh('dr', box((.86, .06, 1.15), (i * .98, 1.5, .78), n=8), T2)
        mesh('kn', ellipsoid((.05, .05, .05), (i * .98 + .3, 1.44, 1.1), 14, 10), '#ffc81e')
    mesh('shelf', box((2.2, .4, .09), (-1.25, 2.1, 3.2), n=8), T)
    for i, c in enumerate(('#ffc81e', '#e8332f', '#7a4fd0', '#39b54a')):
        mesh('jar', lathe([(0, 0), (0, .13), (.05, .15), (.28, .15), (.34, .1), (.4, .1), (.4, 0)], nu=28), c, 'felt', None, (-2.0 + i * .46, 2.05, 3.25))
    window((1.15, 2.26, 2.35), night)
    mesh('pot', lathe([(0, 0), (0, .25), (.3, .26), (.33, .28), (.33, 0)], nu=32), '#c8d0da', 'skin', None, (-.55, 1.8, 1.61)).data.materials[0] = mat('plain', c='#c8d0da', r=.25, metal=.9)
    lights(night=night)


def hall():
    wall('#ef7fa6')
    floor('#2f6fd0')
    mesh('pl', box((20, .1, .3), (0, 2.25, .15), n=8), '#ffe7c4')
    lights()


def door(x=.35, c='#118a5c', y=2.15):
    e = empty('door', None, (x, y, 0))
    arch(2.05, 4.25, .1, (0, 0, 0), '#ffe7c4', e)
    arch(1.75, 4.05, .1, (0, -.07, 0), c, e)
    o = mesh('knob', ellipsoid((.075, .075, .075), (.66, -.17, 1.7), 20, 14), '#ffc81e', 'skin', e)
    o.data.materials[0] = mat('plain', c='#ffc81e', r=.25, metal=.6)
    fuzzy('mat', box((1.7, .8, .05), (0, -.75, .03), n=8), '#8a3b2a', e, length=.04, dens=9000, maxn=20000)
    return e


def gran_room():
    wall('#6f66c9')
    floor('#f2b84b')
    fuzzy('rug', lathe([(0, 0), (.0, 1.9), (.05, 1.9), (.05, 0)], nu=64), lambda P: np.where((np.hypot(P[:, 0], P[:, 1]) % .5 < .25)[:, None], rgb('#e8336d'), rgb('#fff0dc')), None, (0, -.3, 0), length=.05, dens=7000, maxn=70000)
    picture((-.95, 2.22, 3.05), '#ffc81e', 'cat')
    picture((.05, 2.22, 3.35), '#39b54a', 'flower')
    R = '#d8302f'
    s = empty('sofa', None, (.3, 1.55, 0))
    fuzzy('s1', box((2.9, 1.0, .75), (0, 0, .4), n=12), R, s, length=.018, dens=6000, maxn=30000)
    fuzzy('s2', box((2.9, .4, 1.5), (0, .45, .9), n=12), R, s, length=.018, dens=6000, maxn=30000)
    for k in (-1, 1): fuzzy('s3', capsule((k * 1.5, -.5, .85), (k * 1.5, .4, .85), .2), R, s, length=.018, dens=6000)
    plant((-1.55, 1.5, 0), 1.35)
    lights()


_keyn = {}


def area_light(loc, size, e, col, tgt):
    l = bpy.data.lights.new('a', 'AREA')
    l.size, l.energy, l.color = size, e, col
    o = link(bpy.data.objects.new('a', l))
    o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def lights(night=False):
    if night:
        area_light((-3.2, -3.5, 5.0), 1.6, 330, (1, .74, .46), (0, 0, 1.6))
        area_light((3.5, -4.5, 3.2), 3.5, 120, (.50, .60, 1), (0, 0, 1.6))
        area_light((2, 1.9, 5.0), 1.5, 120, (.55, .68, 1), (0, 0, 1.8))
    else:
        area_light((-3.2, -4.2, 5.8), 1.5, 430, (1, .93, .83), (0, 0, 1.8))
        area_light((3.5, -5.5, 2.6), 4, 130, (1, .92, .93), (0, 0, 1.6))
        area_light((2.2, 1.6, 5.6), 1.6, 130, (1, .95, .9), (0, 0, 1.8))
    w = bpy.data.worlds.new('w')
    bpy.context.scene.world = w
    nt = w.node_tree
    bg = nt.nodes.get('Background') or nt.nodes.new('ShaderNodeBackground')
    bg.inputs[0].default_value = (.35, .42, .9, 1) if night else (.95, .88, .92, 1)
    bg.inputs[1].default_value = .20 if night else .26


def cat(loc, rot=0):
    """рыжий кот с табличкой"""
    e = empty('cat', None, loc)
    e.rotation_euler = (0, 0, math.radians(rot))
    O, W = rgb('#f2902a'), rgb('#fff1de')

    def col(P):
        st = (np.sin(P[:, 2] * 34) > .45) & (P[:, 1] > -.12)
        c = np.where(st[:, None], rgb('#b8521a'), O)
        belly = (P[:, 1] < -.08) & (np.abs(P[:, 0]) < .12) & (P[:, 2] < .46)
        return np.where(belly[:, None], W, c)
    body = lathe([(0, 0), (0, .2), (.12, .25), (.3, .21), (.45, .14), (.5, 0)], nu=36)
    hd = merge(ellipsoid((.22, .18, .18), (0, -.03, .60), 32, 20), capsule((-.14, -.01, .70), (-.18, .0, .85), .075, .015), capsule((.14, -.01, .70), (.18, .0, .85), .075, .015))
    tail = [(.2 + .12 * math.sin(k * 2.2), .1, .06 + .42 * k) for k in np.linspace(0, 1, 9)]
    w = dict(length=.03, dens=15000)
    fuzzy('cb', body, col, e, **w)
    fuzzy('ch', hd, col, e, **w)
    fuzzy('ct', merge(*[capsule(tail[i], tail[i + 1], .05, None, 14, 10) for i in range(8)]), col, e, **w)
    for s in (-1, 1):
        mesh('ce', ellipsoid((.055, .03, .05), (s * .088, -.195, .63), 20, 14), '#9fe04a', 'skin', e).data.materials[0] = mat('plain', c='#b6e645', r=.15, coat=.8)
        mesh('cp', ellipsoid((.014, .012, .042), (s * .088, -.222, .63), 14, 10), '#050505', 'skin', e).data.materials[0] = mat('plain', c='#050505', r=.15, coat=.8)
        mesh('cl', merge(capsule((s * .03, -.235, .66), (s * .16, -.19, .695), .02)), '#d9761c', 'felt', e)
    mesh('cn', ellipsoid((.022, .018, .016), (0, -.222, .575), 14, 10), '#e0506a', 'skin', e)
    sign([('НЕ СДАЮСЬ', .098, 0)], (.74, .23), e, (0, -.33, .26))
    return e
