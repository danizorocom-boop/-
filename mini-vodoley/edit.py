"""Монтаж: кадры + титр + звук -> mp4. python edit.py <папка кадров> <выход.mp4> [шаг кадров в черновике]"""
import json, pathlib, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import music
H = pathlib.Path(__file__).parent
DUR = json.loads((H / 'voice/durations.json').read_text())
src = (H / 'shots.py').read_text()          # хронометраж берётся из shots.py, без запуска Blender
i = src.index('TL = {')
TL = eval(src[i + 5:src.index('\n}\n', i) + 2], {'DUR': DUR})
FPS, W, HH = 12, 1080, 1920
frames = pathlib.Path(sys.argv[1]).resolve()
out = sys.argv[2]
step = int(sys.argv[3]) if len(sys.argv) > 3 else 1
n = {s: round(d * FPS) for s, (d, _) in TL.items()}
starts, t = {}, 0.
for s in TL:
    starts[s] = t
    t += n[s] / FPS
total = t
music.build(TL, starts, total)

# титр, как у серии: имя героя и тема выпуска
F = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'
im = Image.new('RGBA', (W, HH), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
for s, k, y, c in (('МИНИ ВОДОЛЕЙ', 106, 1530, '#fff3a8'), ('сын в аренду', 70, 1640, '#ffffff')):
    d.text((W / 2, y), s, font=ImageFont.truetype(F, k), fill=c, anchor='mm')
sh = Image.new('RGBA', im.size, (40, 8, 20, 0))
sh.putalpha(im.getchannel('A').filter(ImageFilter.GaussianBlur(14)).point(lambda v: min(255, int(v * 1.3))))
Image.alpha_composite(sh, im).save(H / 'renders/title.png')

L = ['ffconcat version 1.0']
for s in TL:
    for i in range(n[s]):
        q = frames / s / f'{i - i % step:04d}.png'
        if step > 1 and not q.exists(): q = max((frames / s).glob('*.png'))  # черновик: держим последний кадр
        if not q.exists(): sys.exit(f'нет кадра {q}')
        L += [f"file '{q}'", f'duration {1 / FPS:.6f}']
(H / 'renders/list.ffconcat').write_text('\n'.join(L) + f"\nfile '{q}'\n")
fc = (f'[0:v]fps={FPS},scale={W}:{HH}:flags=lanczos,unsharp=5:5:0.7:5:5:0,vignette=PI/9[v];'
      f'[1:v]format=rgba,fade=in:st=0.25:d=0.3:alpha=1,fade=out:st=3.5:d=0.4:alpha=1[t];'
      f"[v][t]overlay=enable='lt(t,3.95)':shortest=0:eof_action=pass,noise=alls=2:allf=t,fps=24,format=yuv420p[o]")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', H / 'renders/list.ffconcat', '-loop', '1', '-framerate', str(FPS), '-t', '4', '-i', H / 'renders/title.png', '-i', H / 'renders/mix.wav',
                '-filter_complex', fc, '-map', '[o]', '-map', '2:a', '-t', f'{total:.3f}', '-c:v', 'libx264', '-preset', 'veryfast' if step > 1 else 'slow', '-crf', '19', '-maxrate', '14M', '-bufsize', '28M',
                '-af', 'loudnorm=I=-14:TP=-1.5:LRA=9', '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], check=True)
print('готово', out, round(total, 2), 'с')
