"""Монтаж: кадры + титр + звук -> mp4. python edit.py <папка кадров> <выход.mp4> [шаг]"""
import ast, json, pathlib, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import music
H = pathlib.Path(__file__).parent
DUR = json.loads((H / 'voice/durations.json').read_text())
src = (H / 'shots.py').read_text()          # хронометраж берётся из shots.py, без запуска Blender
i = src.index('TL = {'); TL = eval(src[i + 5:src.index('\n}\n', i) + 2], {'DUR': DUR})
FPS, W, HH = 12, 1080, 1920
frames = pathlib.Path(sys.argv[1]); out = sys.argv[2]; step = int(sys.argv[3]) if len(sys.argv) > 3 else 1
n = {s: round(d * FPS) for s, (d, _) in TL.items()}
starts, t = {}, 0.
for s in TL: starts[s] = t; t += n[s] / FPS
total = t
music.build(TL, starts, total)
F = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'


def title(a):
    """титр, как у серии: имя героя и тема выпуска"""
    im = Image.new('RGBA', (W, HH), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for s, k, y, c in (('МИНИ ВОДОЛЕЙ', 122, 1520, '#fff3a8'), ('сын в аренду', 74, 1650, '#ffffff')):
        f = ImageFont.truetype(F, k)
        d.text((W / 2, y), s, font=f, fill=c, anchor='mm', stroke_width=0)
    al = im.getchannel('A')
    sh = Image.new('RGBA', im.size, (40, 8, 20, 0)); sh.putalpha(al.filter(ImageFilter.GaussianBlur(14)).point(lambda v: min(255, int(v * 1.3))))
    im = Image.alpha_composite(sh, im)
    im.putalpha(im.getchannel('A').point(lambda v: int(v * a)))
    return im


rg = np.random.default_rng(1)
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{HH}', '-r', str(FPS), '-i', '-', '-i', str(H / 'renders/mix.wav'),
                      '-vf', 'fps=24', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-af', 'loudnorm=I=-14:TP=-1.2:LRA=9', '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', out], stdin=subprocess.PIPE)
k = 0
yy, xx = np.mgrid[0:HH, 0:W]
vig = (1 - .20 * np.clip(np.hypot((xx / W - .5) * 1.1, (yy / HH - .5) * 1.15) - .32, 0, 1) / .5)[..., None].astype(np.float32)
for s in TL:
    for i in range(n[s]):
        im = Image.open(frames / s / f'{i - i % step:04d}.png').convert('RGB').resize((W, HH), Image.LANCZOS)
        im = im.filter(ImageFilter.UnsharpMask(2.2, 55, 2))
        t = k / FPS
        a = min(max((t - .25) / .3, 0), 1) * min(max((3.9 - t) / .4, 0), 1)
        if a > 0: im.paste(title(a), (0, 0), title(a))
        g = np.repeat(np.repeat(rg.normal(0, 2.6, (HH // 2, W // 2, 1)), 2, 0), 2, 1).astype(np.float32)
        x = np.asarray(im, np.float32) * vig + g
        p.stdin.write(np.clip(x, 0, 255).astype(np.uint8).tobytes())
        k += 1
p.stdin.close(); p.wait()
print('готово', out, round(total, 1), 'с')
