"""Кадры ролика. python shots.py <кадр> [--res 540x960 --spp 8 --frames 0,10 --out папка]"""
import sys, json, math, pathlib, argparse, wave, time
import numpy as np
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
from felt import *
import felt, sets, cast
H = pathlib.Path(__file__).parent
FPS = 12
DUR = json.loads((H / 'voice/durations.json').read_text())

# кадр: длительность, реплики [(id, начало)]
TL = {
    '01': (DUR['01a'] + .55, [('01a', .3)]),
    '02': (.25 + DUR['02a'] + .35 + DUR['02b'] + .35, [('02a', .25), ('02b', .6 + DUR['02a'])]),
    '03': (.35 + DUR['03a'] + .35, [('03a', .35)]),
    '04a': (.25 + DUR['04a'] + .25, [('04a', .25)]),
    '04b': (.15 + DUR['04b'] + .75, [('04b', .15)]),
    '05a': (2.1, [('05a', .2)]),
    '05b': (1.5 + DUR['05b'] + .45, [('05b', 1.5)]),
    '06a': (.35 + DUR['06a'] + .3, [('06a', .3)]),
    '06b': (.25 + DUR['06b'] + .35, [('06b', .25)]),
    '07a': (.2 + DUR['07a'] + .25, [('07a', .2)]),
    '07b': (.25 + DUR['07b'] + .5, [('07b', .25)]),
    '08': (.3 + DUR['08a'] + .55 + DUR['08b'] + .3, [('08a', .3), ('08b', .85 + DUR['08a'])]),
    '09': (.5 + DUR['09a'] + .5, [('09a', .5)]),
    '10': (.3 + DUR['10a'] + .4 + DUR['10b'] + .45 + DUR['10c'] + .9, [('10a', .3), ('10b', .7 + DUR['10a']), ('10c', 1.15 + DUR['10a'] + DUR['10b'])]),
}


def K(t, *keys):
    """ключи (время, значение) с мягким ходом"""
    if t <= keys[0][0]: return np.array(keys[0][1], float)
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t <= b:
            k = (t - a) / (b - a)
            k = k * k * (3 - 2 * k)
            return np.array(x, float) * (1 - k) + np.array(y, float) * k
    return np.array(keys[-1][1], float)


class Talk:
    """рот по громкости и тембру записи"""
    SHUT = dict(mom='frown', boy='rest', dad='rest', gran='smile', narr='m')

    def __init__(s, lid, start):
        who = next(l['who'] for l in json.loads((H / 'script.json').read_text()) if l['id'] == lid)
        w = wave.open(str(H / f'voice/{lid}.wav'))
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768
        n = w.getframerate() // FPS
        s.t0, s.seq = start, []
        for i in range(0, len(a), n):
            q = a[i:i + n]
            e = np.sqrt((q ** 2).mean())
            z = (np.diff(np.sign(q)) != 0).mean()
            s.seq.append((e, z))
        m = np.percentile([e for e, _ in s.seq], 90)
        zz = np.median([z for e, z in s.seq if e > .25 * m])
        s.seq = [s.SHUT[who] if e < .16 * m else ('e' if z > 1.35 * zz else ('o' if z < .72 * zz else ('a' if e > .55 * m else 'e'))) for e, z in s.seq]

    def __call__(s, t, rest):
        i = int(round((t - s.t0) * FPS))
        return s.seq[i] if 0 <= i < len(s.seq) else rest

    def on(s, t):
        i = int(round((t - s.t0) * FPS))
        return 0 <= i < len(s.seq) and s.seq[i] in 'aeo'


def blink(t, *at):
    return max([max(0, 1 - abs(t - a) / .13) for a in at] + [0])


def L(base, t, *at):
    return max(base, blink(t, *at) * .98)


def nod(talk, t, k=2.5):
    return k * math.sin(t * 9) if talk.on(t) else 0


sc = bpy.context.scene
CAM = link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam')))
CAM.data.sensor_fit, CAM.data.sensor_height = 'VERTICAL', 36
CAM.data.dof.use_dof = True
sc.camera = CAM


def cam(h, x, z, lens=50, tilt=0, pan=0, fy=-.3, f=.5):
    """h — высота кадра в плоскости фокуса fy; (x,z) — центр"""
    d = h * lens / 36
    CAM.data.lens = lens
    CAM.location = (x + d * math.sin(math.radians(pan)), fy - d * math.cos(math.radians(pan)), z + d * math.tan(math.radians(tilt)))
    CAM.rotation_euler = (math.radians(90 - tilt), 0, math.radians(pan))
    CAM.data.dof.focus_distance = math.hypot(d, CAM.location.z - z)
    CAM.data.dof.aperture_fstop = f


def actor(*names):
    return [cast.Char(n, cast.CAST[n]) for n in names]


CROSS = dict(lh=(.09, -.34, .87), rh=(-.07, -.43, .80), lhk='fist', rhk='fist', lpole=(-1, -.5, -.7), rpole=(1, -.5, -.7))
GRUMPY = dict(lid=.46, lidt=17, brow=(-.28, 17), lolid=.06)
SLY = dict(lid=.42, lidt=8, brow=(.05, 6), lolid=.1)
HAPPY = dict(lid=.2, lidt=-4, brow=(.35, -6), lolid=.12)


def s01(tk):
    sets.kitchen()
    sets.toy_blocks()
    sets.bag(None, (1.28, -.35, 0), 1.05)
    sets.round_table((-1.25, .75, 0), .62, .95, '#f6b52a')
    sets.cup((-1.1, .5, .95), '#e8332f')
    mom, boy = actor('mom', 'boy')
    T = tk['01a']

    def f(t):
        h = K(t, (0, (.15, -.55, 2.3)), (.35, (.04, -.86, 1.98)), (1.45, (.04, -.86, 1.98)), (1.75, (.62, -.72, 1.9)), (2.8, (.62, -.72, 1.9)), (3.1, (-.78, -.35, 2.15)), (4.6, (-.78, -.35, 2.15)))
        y = K(t, (0, -14), (1.45, -14), (1.75, 22), (2.8, 22), (3.1, -40), (4.6, -40))
        mom.pose(at=(.45, .35, 0), rot=-12, lean=(4, 0, 0), head=(float(y), 10 + nod(T, t), 0), lh=h, lhk='point', rh=(.50, -.16, 1.62), rhk='fist', rpole=(1, .5, 0),
                 mouth=T(t, 'frown'), lid=L(.48, t, 1.6, 2.95), lidt=9, brow=(0, 12), gaze=(float(y) / 45, -.5))
        bx = K(t, (0, .0), (1.5, .0), (1.8, .7), (2.8, .7), (3.15, -.9), (4.6, -.9))
        boy.pose(at=(-.55, -.55, 0), rot=8, head=(float(bx) * 9 + 4, -4, K(t, (0, 0), (3.5, 0), (4.3, -6)).item()), **CROSS, mouth='frown', **{**GRUMPY, 'lid': L(.46, t, .9, 3.0)}, gaze=(float(bx), .0 + .25 * (t > 3.4)))
        cam(float(K(t, (0, 5.15), (5, 4.9))), 0, 2.22)
    return f


def s02(tk):
    sets.kitchen()
    boy, = actor('boy')
    A, B = tk['02a'], tk['02b']
    b0 = B.t0

    def f(t):
        k = float(K(t, (b0 + .1, 0), (b0 + .6, 1)))
        g = K(t, (0, (0, .35)), (b0, (0, .35)), (b0 + .3, (-.8, .1)), (b0 + 1.5, (-.8, .1)), (b0 + 1.8, (.8, .15)), (b0 + 2.7, (.8, .15)), (b0 + 3, (0, 0)))
        m = A(t, 'rest' if t < b0 + .3 else ('smirk' if t < b0 + 2.7 else 'smile'))
        boy.pose(rot=4, head=(float(K(t, (0, -6), (b0, -6), (b0 + .6, 5), (b0 + 3, 0))), float(K(t, (0, -6), (b0 + .5, 2))) + nod(A, t), 8 * math.sin(k * 3) + 5 * (1 - k)), **CROSS,
                 mouth=m, lid=L(.36 + .1 * k, t, .1, b0 + .25, b0 + 1.65, b0 + 2.85), lidt=14 - 6 * k, lolid=.05 + .12 * k, brow=(-.12 + .3 * k, 13 - 8 * k), gaze=tuple(g))
        cam(float(K(t, (0, 2.15), (5.6, 1.72))), .0, float(K(t, (0, 1.50), (5.6, 1.56))), lens=60, f=.42)
    return f


SIGN = [('СЫН В АРЕНДУ', .165, .25), ('почти новый', .125, .02), ('1 час = 3 конфеты', .112, -.22)]


def s03(tk):
    sets.hall()
    sets.door(.3)
    sg = sets.sign(SIGN, (1.55, .92), None, (.3, 1.98, 2.55))
    boy, = actor('boy')

    def f(t):
        sg.rotation_euler = (0, math.radians(9 * math.exp(-t * 2.2) * math.cos(t * 9) - 2), 0)
        x = K(t, (0, -.30), (.5, -.55))
        rh = K(t, (0, (.30, -.1, 1.95)), (.6, (.52, -.28, 1.42)), (2.0, (.52, -.28, 1.42)), (2.35, (.28, -.12, 1.98)), (2.6, (.16, -.06, 2.03)), (2.9, (.28, -.12, 1.98)), (3.3, (.44, -.42, 1.02)), (5, (.44, -.42, 1.02)))
        rk = 'point' if .4 < t < 2.1 else 'open'
        boy.pose(at=(float(x), .55, 0), rot=float(K(t, (0, 60), (.55, 12))), head=(float(K(t, (0, 40), (.6, 14), (1.8, 14), (2.3, 0))), -3, float(K(t, (0, 0), (2.4, 0), (2.7, -7), (3.4, 5)))),
                 rh=rh, rhk=rk, rpole=(1, .6, -.3), lh=(-.33, -.16, .68), lhk='fist', lpole=(-1, .5, 0), mouth='smile' if t > 2.2 else 'grin', lid=L(.28, t, .5, 2.3, 3.9), lidt=4, lolid=.12, brow=(.3, -3),
                 gaze=tuple(K(t, (0, (.8, .8)), (1.8, (.8, .8)), (2.1, (0, 0)))), feet={-1: (-.14, 0, max(0, .1 * math.sin(t * 12)) if t < .5 else 0), 1: (.14, 0, max(0, -.1 * math.sin(t * 12)) if t < .5 else 0)})
        cam(float(K(t, (0, 4.1), (5.2, 3.35))), float(K(t, (0, 0), (5.2, -.10))), float(K(t, (0, 1.95), (5.2, 2.05))), fy=1.2, f=.6)
    return f


def s04a(tk):
    sets.hall()
    sets.door(-.35)
    sets.sign(SIGN, (1.55, .92), None, (-.35, 1.98, 2.55))
    gran, boy = actor('gran', 'boy')
    T = tk['04a']
    cs = [sets.candy(None, (0, 0, 0), c) for c in ('#e8332f', '#2a62d8', '#39b54a')]

    def f(t):
        b = abs(math.sin(t * 7)) * .07 * (t < 1.3)
        z = 1.95 if t < 1.1 else 1.5
        lh = K(t, (0, (-.35, -.5, 1.4)), (.3, (-.42, -.5, 2.05)), (1.1, (-.42, -.5, 2.05)), (1.5, (-.30, -.72, 1.42)))
        rh = K(t, (0, (.35, -.5, 1.4)), (.3, (.50, -.42, 2.05)), (1.1, (.50, -.42, 2.05)), (1.5, (.28, -.70, 1.42)))
        gran.pose(at=(.50, .2, b), rot=-28, lean=(6, 0, 0), head=(-8, 8 + nod(T, t), 5 * math.sin(t * 3)), lh=lh, rh=rh, mouth=T(t, 'grin'), lid=L(.1, t, 1.2), lidt=-5, brow=(.4, -10), lolid=.2, gaze=(-.5, -.5))
        boy.pose(at=(-.62, -.35, 0), rot=30, head=(8, -10, -3), **CROSS, mouth='smirk', **{**SLY, 'lid': L(.42, t, .8, 2.3)}, gaze=(.6, .6))
        for i, c in enumerate(cs):
            c.location = (-.15 + .17 * i, -.9, -5)
        cam(float(K(t, (0, 4.0), (3, 3.75))), -.02, 1.78, fy=0)
    return f


def s04b(tk):
    sets.hall()
    sets.door(.6)
    boy, = actor('boy')
    T = tk['04b']
    cs = [sets.candy(None, (0, 0, 0), c, .062, (.3 * i, .5, 1.2 * i)) for i, c in enumerate(('#e8332f', '#2a62d8', '#39b54a'))]

    def f(t):
        up = float(K(t, (0, 0), (.25, 1)))
        hx, hy, hz = .13, -.62, .88 + .14 * up
        bump = sum(.03 * math.exp(-((t - .95 - .18 * i) / .07) ** 2) for i in range(3))
        boy.pose(rot=0, head=(2, -2 + nod(T, t), -6), rh=(hx, hy + .12, hz - bump), rhk='open', rhr=(-4, 0, 0), rpole=(1, .2, -.8), lh=(-.34, -.14, .68), lhk='fist', lpole=(-1, .5, 0),
                 mouth=T(t, 'smirk' if t < 1.3 else 'smile'), lid=L(.42 if t < .9 else .3, t, .9), lidt=8, lolid=.1, brow=(.1, 7), gaze=(0, 0) if t < .9 else (.15, -.75))
        for i, c in enumerate(cs):
            q = (t - .60 - .18 * i) / .35
            z1 = hz + .075 + (.05 if i == 2 else 0)
            z = 2.5 - (2.5 - z1) * min(max(q, 0), 1) ** 2
            c.location = (hx + (-.05, .035, -.01)[i], hy - .05 + (0, -.03, .03)[i], z - (bump if q > 1 else 0) if q > 0 else 9)
        cam(2.1, 0, 1.42, lens=60, f=.45)
    return f


def s05a(tk):
    sets.gran_room()
    boy, gran = actor('boy', 'gran')
    bg = sets.bag(None, (0, 0, 0), .95)

    def f(t):
        x = -1.25 + 1.15 * t
        w = t * 2 * np.pi * 1.35
        ft = {}
        for s, p in ((-1, 0), (1, np.pi)):
            ft[s] = (s * .11, -.22 * math.cos(w + p), .12 * max(0, math.sin(w + p)))
        boy.pose(at=(x, -.75, .035 * abs(math.sin(w))), rot=62, lean=(10, 3 * math.sin(w), 0), head=(-38, 2, 4 * math.sin(w)), feet=ft, lh=(-.16, -.20, 1.14), lhk='fist', lpole=(-1, -.2, -.5),
                 rh=(.34, -.22 * math.cos(w), .62), rhk='fist', mouth='m', lid=L(.5, t, 1.1), lidt=10, brow=(-.05, 10), gaze=(-.2, .1))
        bg.location = (x - .44, -.62, .55 + .03 * math.sin(w * 2))
        bg.rotation_euler = (.1, .45 + .08 * math.sin(w), 0)
        gran.pose(at=(.55, .95, 0), crouch=.35, rot=-8, head=(float(K(t, (0, -25), (2, 8))), 2, 4 * math.sin(t * 6)), rh=(.62 + .1 * math.sin(t * 11), -.3, 2.0), lh=(-.15, -.62, 1.25), mouth='smile', **HAPPY, gaze=(float(K(t, (0, -.8), (2, .3))), -.4))
        cam(3.7, 0, 1.6, fy=-.6)
    return f


def s05b(tk):
    sets.gran_room()
    sets.round_table((0, -.95, 0), 1.05, .92, '#1fa79a', False)
    boy, gran = actor('boy', 'gran')
    T = tk['05b']
    pl = mesh('plate', lathe([(0, 0), (0, .25), (.03, .38), (.05, .39), (.03, 0)], nu=48), '#fff6e6', 'skin', None, (-.10, -1.05, .93))
    pl.data.materials[0] = mat('plain', c='#fff6e6', r=.25, coat=.5)
    pan = lambda z, s: fuzzy('pancake', lathe([(0, 0), (0, .25), (.022, .275), (.045, .25), (.045, 0)], nu=40), lambda P: cast.mix(np.broadcast_to(rgb('#c46a1c'), (len(P), 3)), rgb('#f7cf7a'), cast.smoothstep(.17, .25, np.hypot(P[:, 0], P[:, 1]))), None, (-.10 + .02 * math.sin(s * 9), -1.05 + .015 * math.cos(s * 7), z), length=.008, dens=9000)
    for i in range(6): pan(.96 + i * .047, i)
    fly = pan(3, 7)
    bt = mesh('butter', box((.1, .1, .05), n=6), '#ffe04a', 'skin', fly, (0, 0, .07))

    def f(t):
        z = .96 + 6 * .047 + 2.2 * (1 - min(max((t - .3) / .38, 0), 1) ** 2)
        fly.location = (-.10, -1.05, float(z))
        ch = (.5 + .5 * math.sin(t * 17)) if t < 1.35 else 0
        boy.pose(at=(-.10, -.02, .1), rot=0, head=(0, 3 * ch + nod(T, t), 4 * math.sin(t * 4) if t < 1.3 else -5), lh=(-.34, -.62, .92), rh=(.34, -.62, .92), lhk='fist', rhk='fist', lpole=(-1, 0, -.5), rpole=(1, 0, -.5),
                 mouth=T(t, 'smile' if t > 2.7 else ('m' if ch > .5 else 'smirk')), lid=L(.75 if t < 1.3 else .36, t, 1.35), lidt=-6 if t < 1.3 else 8, lolid=.28 if t < 1.3 else .1, brow=(.3, -5) if t < 1.3 else (.05, 7), gaze=(0, -.2) if t < 1.3 else (0, .0))
        gran.pose(at=(.62, .55, 0), rot=-22, lean=(8, 0, 0), head=(-14, 12, 6), lh=K(t, (0, (-.50, -.72, 1.95)), (.6, (-.50, -.78, 1.75)), (1.1, (-.16, -.6, 1.45))), rh=(.16, -.62, 1.42), mouth='smile', **HAPPY, gaze=(-.5, -.7))
        cam(float(K(t, (0, 3.0), (3.2, 2.6))), .1, 1.62, fy=-.5, tilt=4, f=.5)
    return f


def s06a(tk):
    sets.hall()
    sets.door(0, '#2b62c8')
    mom, dad = actor('mom', 'dad')
    T = tk['06a']

    def f(t):
        mom.pose(at=(-.45, -.1, 0), rot=10, lean=(float(K(t, (0, 0), (.3, 7))), 0, 0), head=(0, 2 + nod(T, t), 3), rh=K(t, (0, (.3, -.3, 1.9)), (.3, (.18, -.95, 2.3))), rhk='point', lh=(-.52, -.14, 1.62), lhk='fist', lpole=(-1, .5, 0),
                 mouth=T(t, 'frown'), lid=L(.4, t, 1.35), lidt=14, brow=(-.15, 18), gaze=(0, -.2))
        dad.pose(at=(.50, .45, 0), rot=-8, lean=(float(K(t, (0, 0), (.3, 5))), 0, 0), head=(-4, 4, -3), lh=(-.48, -.18, 1.7), rh=(.48, -.18, 1.7), lhk='fist', rhk='fist', lpole=(-1, .5, 0), rpole=(1, .5, 0), mouth='frown', lid=L(.35, t, .6), lidt=8, brow=(-.1, 14), gaze=(0, -.3))
        cam(float(K(t, (0, 3.6), (.35, 3.3), (1.7, 3.2))), 0, 2.95, fy=-.2, f=.55)
    return f


def paper(parent=None):
    e = empty('paper', parent)
    mesh('sheet', box((.62, .015, .85), n=8), '#fffaf0', 'felt', e)
    sets.letters('ДОГОВОР', .098, '#1d3f9e', e, -.012, .30, 2)
    for i in range(5):
        mesh('ln', capsule((-.22, -.012, .15 - i * .085), (.22 - .1 * (i == 4), -.012, .15 - i * .085), .009, None, 8, 8), '#8d8fa6', 'felt', e)
    mesh('seal', ellipsoid((.085, .012, .085), (.15, -.015, -.30), 24, 12), '#e8332f', 'felt', e)
    return e


def s06b(tk):
    sets.gran_room()
    gran, boy = actor('gran', 'boy')
    T = tk['06b']
    pp = paper()

    def f(t):
        u = float(K(t, (1.55, 0), (1.95, 1)))
        rh = K(t, (0, (.42, -.5, 1.1)), (1.55, (.42, -.5, 1.1)), (1.95, (.34, -.74, 1.16)))
        gran.pose(at=(.26, .25, 0), rot=-4, lean=(3, 0, 0), head=(-4, 2 + nod(T, t), float(K(t, (0, 0), (1.9, 8)))), rh=rh, rhk='fist', rpole=(1, .2, -.6), lh=(-.52, -.35, 1.35), lhk='open', lpole=(-1, .4, 0), mouth=T(t, 'smile'), lid=L(.34, t, 1.5, 3.1), lidt=6, brow=(.15, 4), lolid=.12, gaze=(0, .2))
        bpy.context.view_layer.update()
        p = gran.arms[1]['wr'].matrix_world.translation
        pp.location = (p.x - .06, p.y - .14, p.z + .30)
        pp.rotation_euler = (.05, math.radians(6 - 30 * (1 - u) + 1.5 * math.sin(t * 5)), 0)
        if u < .02: pp.location = (0, 0, -9)
        boy.pose(at=(-.62, -.55, 0), rot=10, head=(float(K(t, (0, 0), (1.6, 0), (2, 16), (3, 0))), float(K(t, (0, -4), (2.5, -4), (2.7, 6), (2.9, -4))), 0), **CROSS, mouth='smirk' if t < 1.8 else 'smile', **{**SLY, 'lid': L(.42, t, .7, 2.6)}, gaze=tuple(K(t, (0, (0, .3)), (1.6, (0, .3)), (2, (.8, .7)), (3, (0, .2)))))
        cam(float(K(t, (0, 3.75), (4, 3.5))), -.04, 1.72, fy=-.3)
    return f


def s07a(tk):
    sets.hall()
    sets.door(0, '#2b62c8')
    mom, dad = actor('mom', 'dad')
    T = tk['07a']

    def f(t):
        q = .05 * math.sin(t * 14) * T.on(t)
        dad.pose(at=(.38, -.1, 0), rot=-4, lean=(4, 0, 0), head=(-3, 2 + nod(T, t, 4), 4 * math.sin(t * 5)), lh=K(t, (0, (-.5, -.2, 1.8)), (.3, (-.62, -.62, 2.32))) + np.array((0, 0, q)), rh=K(t, (0, (.5, -.2, 1.8)), (.3, (.60, -.62, 2.32))) + np.array((0, 0, -q)), lpole=(-.6, .3, -1), rpole=(.6, .3, -1),
                 mouth=T(t, 'frown'), lid=L(.16, t, 1.2), lidt=-8, brow=(.25, -12), gaze=(0, -.2))
        mom.pose(at=(-.62, .45, 0), rot=12, head=(float(K(t, (0, 0), (.6, 24))), 2, 0), lh=(.1, -.45, 2.05), rh=(-.1, -.5, 1.98), lhk='fist', rhk='fist', lpole=(-1, .1, -.5), rpole=(1, .1, -.5), mouth='frown', lid=L(.5, t, .9), lidt=10, brow=(.05, 10), gaze=tuple(K(t, (0, (0, 0)), (.6, (.7, 0)))))
        cam(3.0, 0, 3.02, fy=-.2, f=.5)
    return f


def s07b(tk):
    sets.gran_room()
    boy, = actor('boy')
    T = tk['07b']

    def f(t):
        u = float(K(t, (.1, 0), (.4, 1), (1.45, 1), (1.75, .2)))
        boy.pose(rot=0, lean=(0, 0, 0), head=(0, -3 + nod(T, t), -10 * u), lh=(-.40 - .08 * u, -.40, .78 + .20 * u), rh=(.40 + .08 * u, -.40, .78 + .20 * u), lhr=(-25, 0, 0), rhr=(-25, 0, 0), lpole=(-.5, .3, -1), rpole=(.5, .3, -1),
                 mouth=T(t, 'smirk'), lid=L(.45, t, .15, 1.6), lidt=3, lolid=.08, brow=(.3, -2), gaze=(0, .1))
        cam(float(K(t, (0, 2.1), (2, 1.95))), 0, 1.45, lens=60, f=.42)
    return f


def s08(tk):
    sets.kitchen(True)
    mom, boy = actor('mom', 'boy')
    A, B = tk['08a'], tk['08b']
    b0 = B.t0

    def f(t):
        o = float(K(t, (b0 + .75, 0), (b0 + 1.1, 1)))
        mom.pose(at=(.56, .1, 0), crouch=.95, rot=-32, lean=(12, 0, 0), head=(-8, 2 + nod(A, t), 6), lh=(-.18, -.66, 1.80 - 0), rh=(.18, -.66, 1.80), lhk='open', rhk='open', mouth=A(t, 'rest' if o < .5 else 'smile'),
                 lid=L(.18, t, .1, 2.0), lidt=-8, brow=(.35 + .15 * o, -12), lolid=.05 + .1 * o, gaze=(-.5, -.35))
        th = float(K(t, (A.t0 + 1.3, 0), (A.t0 + 1.6, 1), (b0 + .6, 1), (b0 + .8, 0)))
        boy.pose(at=(-.55, -.35, 0), rot=26, head=(8 - 14 * th, -6 - 4 * th + nod(B, t), -6 * th + 5 * o),
                 lh=K(t, (0, (-.34, -.14, .68)), (b0 + .7, (-.34, -.14, .68)), (b0 + 1.1, (-.62, -.42, 1.12))),
                 rh=K(t, (0, (.3, -.2, .7)), (A.t0 + 1.25, (.3, -.2, .7)), (A.t0 + 1.55, (.10, -.50, 1.20)), (b0 + .7, (.10, -.50, 1.20)), (b0 + 1.1, (.62, -.42, 1.12))), rhk='point' if .5 < th else 'open', lpole=(-1, .3, -.6), rpole=(1, .3, -.6),
                 mouth=B(t, 'rest' if t < b0 else 'grin'), lid=L(.38 - .15 * o, t, .9, b0 + .7), lidt=8 - 12 * o, brow=(.05 + .35 * o, 6 - 12 * o), lolid=.08 + .1 * o, gaze=tuple(K(t, (0, (.6, .5)), (A.t0 + 1.3, (.6, .5)), (A.t0 + 1.6, (-.4, .9)), (b0 - .1, (-.4, .9)), (b0 + .1, (.6, .5)))))
        cam(float(K(t, (0, 3.75), (4.6, 3.45))), 0, 1.90, fy=-.2)
    return f


def s09(tk):
    sets.kitchen(True)
    mom, dad, boy = actor('mom', 'dad', 'boy')

    def f(t):
        u = float(K(t, (0, 0), (.5, 1)))
        sw = 2.2 * math.sin(t * 2.4)
        mom.pose(at=(-1.02 + .16 * u, .02, 0), crouch=.98, rot=30, lean=(6, 3 * u + sw, 0), head=(4, 8, 13 * u + sw), rh=K(t, (0, (.30, -.75, 1.9)), (.5, (.40, -.60, 1.98))), lh=K(t, (0, (-.4, -.7, 2.0)), (.5, (.12, -.84, 2.10))), lpole=(-1, 0, -.6), rpole=(1, .6, -.5),
                 mouth='smile', lid=.93 if t > .4 else .3, lidt=-8, brow=(.35, -8), lolid=.12)
        dad.pose(at=(1.06 - .16 * u, .05, 0), crouch=1.02, rot=-30, lean=(6, -3 * u + sw, 0), head=(-4, 8, -13 * u + sw), lh=K(t, (0, (-.30, -.75, 2.0)), (.5, (-.40, -.60, 2.02))), rh=K(t, (0, (.4, -.7, 2.1)), (.5, (-.10, -.88, 1.92))), lpole=(-1, .6, -.5), rpole=(1, 0, -.6),
                 mouth='smile', lid=.93 if t > .5 else .3, lidt=-8, brow=(.3, -8), lolid=.12)
        peek = 1.9 < t < 3.5
        boy.pose(at=(.0, -.30, 0), rot=sw, head=(0, -4, sw), lh=(-.44, -.34, 1.02), rh=(.44, -.34, 1.02), lhk='fist', rhk='fist', lpole=(-1, 0, -.6), rpole=(1, 0, -.6), mouth='grin' if t < .6 else 'smile', lid=(.34 if peek else .95) if t > .4 else .3, lidt=-4 if not peek else 6, lolid=.25, brow=(.35, -6), gaze=(0, .1))
        cam(float(K(t, (0, 4.1), (4, 3.75))), .02, 1.93, fy=-.3)
    return f


def s10(tk):
    sets.kitchen()
    dad, boy = actor('dad', 'boy')
    A, B, N = tk['10a'], tk['10b'], tk['10c']
    sg = sets.sign([('ПАПА', .25, .13), ('недорого', .155, -.14)], (1.0, .66))
    for s in (-1, 1): mesh('str', capsule((s * .42, .02, .3), (s * .20, .20, .82), .014, None, 8, 8), '#b3202a', 'felt', sg)
    kot = sets.cat((.0, -.62, 0), 4)
    n0 = N.t0

    def f(t):
        c = float(K(t, (n0 + .2, 0), (n0 + .55, 1)))
        d2 = float(K(t, (n0 + .5, 0), (n0 + .85, 1)))
        gy = -24 * (1 - d2)
        dad.pose(at=(.48, .3, 0), rot=-6, head=(gy, 12 - 10 * d2 + nod(A, t), float(K(t, (0, 0), (B.t0 + .4, 0), (B.t0 + .9, -7), (n0 + .9, 0)))), lh=(-.56, -.36, 2.04), rh=(.56, -.36, 2.04), lhk='fist', rhk='fist', lpole=(-1, .2, -.5), rpole=(1, .2, -.5),
                 mouth=A(t, 'rest' if t < B.t0 else 'frown'), lid=L(.2, t, .2, B.t0 + .7, n0 + .6, n0 + 2.6), lidt=-10, brow=(.3, -14), gaze=(-.7 * (1 - d2), -.6 * (1 - d2)))
        sg.location = (.44, -.36, 2.12)
        sg.rotation_euler = (math.radians(-4), math.radians(1.5 * math.sin(t * 2)), math.radians(-6))
        kot.rotation_euler = (0, 0, math.radians(4 + float(K(t, (0, 0), (B.t0, 0), (B.t0 + .3, -16), (n0 + .6, -16), (n0 + .9, 0)))))
        look = float(K(t, (0, .2), (.5, 1), (B.t0 + .1, 1), (B.t0 + .7, .4)))
        boy.pose(at=(-.66, -.35, 0), rot=12, head=(float(20 * look * (1 - c)) - 4 * c, -10 * (1 - c) + nod(B, t), -4 + 8 * c * math.sin(min(t - n0, 1.5))), **CROSS, mouth=B(t, 'rest' if t < B.t0 else ('smirk' if t < n0 + 1.9 else 'smile')),
                 lid=L(.42, t, .9, n0 + .35, n0 + 2.0), lidt=8, lolid=.1, brow=(.05 + .35 * float(K(t, (n0 + 1.8, 0), (n0 + 2.1, 1))), 6), gaze=(.7 * look * (1 - c), .7 * (1 - c)))
        cam(float(K(t, (0, 4.85), (n0, 4.65), (n0 + 3.5, 4.35))), -.05, float(K(t, (0, 2.05), (n0 + 3.5, 1.95))), fy=-.2)
    return f


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('shot'); ap.add_argument('--res', default='540x960'); ap.add_argument('--spp', type=int, default=8)
    ap.add_argument('--frames'); ap.add_argument('--out', default='renders/frames'); ap.add_argument('--threads', type=int, default=0); ap.add_argument('--step', type=int, default=1)
    a = ap.parse_args()
    dur, lines = TL[a.shot]
    tk = {i: Talk(i, s) for i, s in lines}
    f = globals()['s' + a.shot](tk)
    n = round(dur * FPS)
    W, Hh = map(int, a.res.split('x'))
    r, c = sc.render, sc.cycles
    r.engine = 'CYCLES'
    c.samples, c.use_denoising, c.denoiser = a.spp, True, 'OPENIMAGEDENOISE'
    c.use_adaptive_sampling = False
    sc.cycles_curves.shape = 'RIBBONS'
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces = 2, 1, 1, 4
    c.sample_clamp_indirect = 4
    r.use_persistent_data = True
    c.denoising_quality = 'BALANCED'
    c.denoising_prefilter = 'FAST'
    r.resolution_x, r.resolution_y = W, Hh
    sc.view_settings.view_transform = 'Standard'
    if a.threads: r.threads_mode, r.threads = 'FIXED', a.threads
    out = pathlib.Path(a.out) / a.shot
    out.mkdir(parents=True, exist_ok=True)
    fr = [int(x) % n for x in a.frames.split(',')] if a.frames else range(0, n, a.step)
    for i in fr:
        p = out / f'{i:04d}.png'
        if not a.frames and p.exists(): continue
        t0 = time.time()
        f(i / FPS)
        r.filepath = str(p.with_suffix('.tmp.png'))
        bpy.ops.render.render(write_still=True)
        p.with_suffix('.tmp.png').rename(p)
        print(f'{a.shot} {i}/{n} {time.time() - t0:.1f}s', flush=True)
