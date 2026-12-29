"""Листы персонажей: ТЕ ЖЕ модели, что в фильме, в нейтральной студии. python -m pipeline.sheets [--only wolf,sons]
→ versions/v1/characters/*.jpg. Эти же картинки — референсы для внешних генераторов (image-to-video)."""
import argparse, glob, os, numpy as np
from PIL import Image, ImageDraw, ImageFont
from .render import ROOT
def font(n):
    for q in ('NotoSerif-Regular', 'DejaVuSans'):
        p = glob.glob(f'/usr/share/fonts/**/{q}.ttf', recursive=True)
        if p: return ImageFont.truetype(p[0], n)
    return ImageFont.load_default()
def main():
    a = argparse.ArgumentParser(); a.add_argument('--only'); a.add_argument('--w', type=int, default=1920); A = a.parse_args(); W, H = A.w, A.w*9//16
    from engine.gl import Renderer
    from engine import human
    from engine.stage import Shot, Pose, v3, ry, WOLF, HORSE, stand, qsolve, hsolve, MeshB
    from versions.v1.cast import get, CAST, SONS, EYES, BROWS
    R = Renderer(W, H); LK = dict(sun=(.55, .62, .60), haze_d=1e-6, mist=(0, .05, 0, 0), kuw=0, cloud_sh=0, sun_col=(.98, .90, .78), amb_sky=(.30, .315, .37), amb_gnd=(.21, .20, .20), hor=(.64, .62, .60), zen=(.50, .50, .53), glow=(0, 0, 0), cloud=(0, 0, 0, 1), rays=(0, 0, 0), sun_size=0., con=.30, vig=.16, bloom=.2, sat=1.04, wind=(.9, .2, .04, 1.), grain=0.)
    class Studio(Shot):
        id = 'st'; dur = 1.; world = False; LOOK = LK
        def setup(s): m = MeshB(); g = np.array([[-40, 0, -40], [40, 0, -40], [40, 0, 40], [-40, 0, 40]], float); m.add(g, np.array([[0, 2, 1], [0, 3, 2]]), np.tile([.52, .50, .485], (4, 1))); s.prop(m, [(0, 0, 0, 0, 1)], var=0.)
        def update(s, t): s.actors = []; s.items(s)
        def cam(s, t): return s.cm
        def shadow(s, t): return (0, .8, 0), s.rad
    S = Studio(R); S.setup()
    def man(name, x, yaw, i=None, z=0.):
        def f(s): h = get(R, name); s.act(h, hsolve(h.j, stand(h.j, v3(x, 0, z), yaw, .4, 1.0, lambda a, b: 0.)), eye=((EYES[i] if i is not None else 1.), 0, 0, .95), brow=BROWS[i] if i is not None else (0, 0, 1.))
        return f
    def quad(name, x, yaw, rest=WOLF, z=0., head=.1):
        def f(s):
            P = Pose((x, 0, z), yaw); fx, zf, zh = (.092, .335, -.465) if rest is WOLF else (.17, .42, -.70)
            P.feet = {f: dict(p=P.pos+ry(P.yaw)@v3((fx if f[1] == 'L' else -fx), 0, zf if f[0] == 'F' else zh), yaw=P.yaw) for f in ('FL', 'FR', 'HL', 'HR')}; P.nk1[0] = head; P.breath = .01; s.act(get(R, name), qsolve(rest, P), **(dict(blink=.12) if rest is WOLF else {}))
        return f
    TURN = [0., .75, 1.5708, 3.1416]
    def turn(name, w): return [man(name, (k-1.5)*w, y) for k, y in enumerate(TURN)]
    C = lambda y, h, d=9., x=0.: (dict(eye=(x, y+.12*h, d), target=(x, y, 0), fov=float(np.degrees(2*np.arctan(h/2/d)))), max(3., h*1.3))
    SH = {
     'wolf': ('Волчица — развороты. Рост в холке около 1 м. Один дизайн на весь фильм', [quad('wolf', -2.35, 1.5708), quad('wolf', -.45, .75), quad('wolf', .85, 0.), quad('wolf', 2.25, 2.5)], C(.62, 3.5)),
     'wolf_head': ('Волчица — голова', [quad('wolf:close', -1.05, 1.35, z=-.6), quad('wolf:close', .45, .45, z=-.6)], C(.90, 1.32, 5.)),
     'boy_ages': ('Герой: 5, 10, 16 и 25 лет. Красный кушак и форма лица — сквозные признаки', [man('boy5', -2.45, .25), man('boy10', -1.65, .2), man('youth', -.72, .1), man('man', .30, -.05), quad('wolf', 1.75, 1.2)], C(.84, 3.15)),
     'boy5': ('Мальчик, 5 лет', turn('boy5', .70), C(.47, 1.62)), 'man': ('Мужчина, 25 лет', turn('man', 1.25), C(.92, 2.6)),
     'ashina': ('Ашина, десятый сын: синий кафтан и отцовский красный кушак', [man('son9', (k-1.5)*1.25, y, 9) for k, y in enumerate(TURN)], C(.92, 2.6)),
     'sons': ('Десять братьев (слева направо 1–10): рост, сложение, волосы, борода и цвет кафтана различны', [man(f'son{i}', (i-4.5)*.80, .06*np.sin(i*2), i) for i in range(10)], C(.90, 4.7, 12.)),
     'folk': ('Род из первой сцены: старейшина, женщины, пастух, дети', [man(n, (k-2.5)*1.0, .15*np.sin(k*2)) for k, n in enumerate(('elder', 'woman', 'woman2', 'herder', 'girl', 'kid2'))], C(.84, 3.4, 10.)),
     'riders': ('Чужие всадники (слева) и всадники нового рода (справа)', [man('raider', -2.2, .2), man('raider', -1.1, .8), man('rider', 1.0, -.1), man('rider2', 2.1, -.4)], C(.92, 3.0)),
     'horses': ('Степные лошади: масти', [quad(f'horse:{c}', x, 1.2, HORSE, head=.05, z=z) for c, x, z in (('bay', -3.9, 0), ('dun', -1.3, 0), ('grey', 1.3, 0), ('black', 3.9, 0))], C(.98, 5.6, 14.)),
    }
    out = f'{ROOT}/versions/v1/characters'; os.makedirs(out, exist_ok=True); ft = font(W//52)
    for k, (cap, items, (cm, rad)) in SH.items():
        if A.only and k not in A.only.split(','): continue
        S.items = lambda s, it=items: [f(s) for f in it]; S.cm = cm; S.rad = rad; im = Image.fromarray(S.frame(1.)); d = ImageDraw.Draw(im); d.text((W//48, H-W//24), cap, font=ft, fill=(40, 36, 34)); im.save(f'{out}/{k}.jpg', quality=91); print(k, flush=True)
if __name__ == '__main__': main()
