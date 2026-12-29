"""Монтаж: кадры + переходы + микс → MP4. python -m pipeline.edit [--version v1] [--crf 17]"""
import argparse, os, subprocess, numpy as np
from .render import ROOT
from .timeline import Timeline
def source(s, version):
    """Клип внешнего генератора (assets/clips/<v>/<id>.mp4) важнее рендера движка — так меняются отдельные кадры, не трогая остальное."""
    a = f"{ROOT}/assets/clips/{version}/{s['id']}.mp4"; return (a, True) if os.path.exists(a) else (f"{ROOT}/renders/shots/{s['id']}.mp4", False)
def reader(p, w, h, conform=False, fps=24, n=0):
    vf = ['-vf', f'fps={fps},scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},tpad=stop_mode=clone:stop=-1', '-frames:v', str(n)] if conform else []
    return subprocess.Popen(['ffmpeg', '-v', 'error', '-i', p, *vf, '-an', '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-'], stdout=subprocess.PIPE, bufsize=w*h*3)
def main():
    a = argparse.ArgumentParser(); a.add_argument('--version', default='v1'); a.add_argument('--crf', type=float, default=17.); a.add_argument('--preset', default='slow'); a.add_argument('--maxrate', default='5200k'); a.add_argument('--out'); A = a.parse_args(); T = Timeline(A.version); w, h = T.d['size']; sz = w*h*3//2; D = f'{ROOT}/renders'
    miss = [s['id'] for s in T.shots if not os.path.exists(source(s, A.version)[0])]; assert not miss, f'Нет отрендеренных кадров: {miss}'
    out = A.out or f'{D}/ASHINA_{A.version}_1080p.mp4'; aud = f'{D}/audio/{A.version}/mix.wav'
    e = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-s', f'{w}x{h}', '-r', str(T.fps), '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-i', '-', '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', A.preset, '-crf', str(A.crf), '-maxrate', A.maxrate, '-bufsize', '12M', '-profile:v', 'high', '-level', '4.1', '-pix_fmt', 'yuv420p', '-g', '48', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-t', f'{T.dur}', '-movflags', '+faststart', '-metadata', f"title={T.d['title']}", '-metadata:s:a:0', 'language=rus', out], stdin=subprocess.PIPE); tail = []; n = 0
    for k, s in enumerate(T.shots):
        nd = T.shots[k+1]['dissolve'] if k+1 < len(T.shots) else 0; src, ext = source(s, A.version); r = reader(src, w, h, ext, T.fps, s['n']); keep = []; m = 0
        for i in range(s['n']):
            b = r.stdout.read(sz); assert len(b) == sz, f"{s['id']}: файл короче на кадре {i}"; f = np.frombuffer(b, 'u1'); m += 1
            if tail and i < s['dissolve']: q = (i+1)/(s['dissolve']+1); q = q*q*(3-2*q); f = (tail[i]*(1-q)+f*q+.5).astype('u1')      # наплыв
            if i >= s['n']-nd: keep.append(f.astype('f4')); continue
            e.stdin.write(f.tobytes()); n += 1
        assert not r.stdout.read(1), f"{s['id']}: лишние кадры"; r.wait(); tail = keep
    e.stdin.close(); assert e.wait() == 0; assert n == T.frames, (n, T.frames); print(out, n, 'кадров', round(os.path.getsize(out)/1e6, 1), 'МБ')
if __name__ == '__main__': main()
