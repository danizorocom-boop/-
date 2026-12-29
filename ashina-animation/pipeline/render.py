"""Рендер кадров: python -m pipeline.render --shot 101 [--still 1.0,4.0] [--w 1920 --h 1080]"""
import argparse, importlib, os, subprocess, sys, time
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def shots(version='v1'):
    o = {}
    for m in sorted(os.listdir(f'{ROOT}/versions/{version}/shots')):
        if m.startswith('scene') and m.endswith('.py'):
            for c in importlib.import_module(f'versions.{version}.shots.{m[:-3]}').SHOTS: o[c.id] = c
    return o
def encoder(path, w, h, fps=24, crf=11):
    return subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(fps), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', str(crf), '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', path], stdin=subprocess.PIPE)
def main():
    a = argparse.ArgumentParser(); a.add_argument('--shot', required=True); a.add_argument('--version', default='v1'); a.add_argument('--still'); a.add_argument('--w', type=int, default=1920); a.add_argument('--h', type=int, default=1080); a.add_argument('--out'); a.add_argument('--range'); A = a.parse_args(); sys.path.insert(0, ROOT)
    from engine.gl import Renderer
    S = shots(A.version); R = Renderer(A.w, A.h); ids = list(S) if A.shot == 'all' else A.shot.split(',')
    for i in ids:
        t0 = time.time(); s = S[i](R); s.setup(); t1 = time.time()
        if A.still:
            from PIL import Image
            ts = [float(x) for x in A.still.split(',')] if A.still != 'mid' else [s.dur*.2, s.dur*.8]; out = A.out or f'{ROOT}/renders/tmp'; os.makedirs(out, exist_ok=True)
            for k, t in enumerate(ts): t2 = time.time(); Image.fromarray(s.frame(min(t, s.dur))).save(f'{out}/{i}_{k}.jpg', quality=90); print(i, 't', round(t, 2), 'setup', round(t1-t0, 1), 'frame', round(time.time()-t2, 2), flush=True)
        else:
            n = round(s.dur*24); f0, f1 = (int(x) for x in A.range.split(':')) if A.range else (0, n); out = A.out or f'{ROOT}/renders/shots'; os.makedirs(out, exist_ok=True); p = f'{out}/{i}'+(f'.{f0:05d}' if A.range else '')+'.mp4'; e = encoder(p+'.part.mp4', A.w, A.h)
            for f in range(f0, f1): R.frame = f; e.stdin.write(s.frame(f/24).tobytes())
            e.stdin.close(); assert e.wait() == 0; os.replace(p+'.part.mp4', p); print(i, f1-f0, 'кадров', round(time.time()-t1, 1), 'с', flush=True)
        S[i] = None; del s
if __name__ == '__main__': main()
