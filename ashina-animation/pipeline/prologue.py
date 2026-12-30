"""Пролог из НЕПОДВИЖНЫХ иллюстраций и его склейка с фильмом.
python -m pipeline.prologue                → renders/PROLOGUE_1080p.mp4 (только пролог)
python -m pipeline.prologue --film         → ещё и renders/ASHINA_v1_prologue_1080p.mp4: пролог, затем без паузы нетронутый фильм с кадра 001
python -m pipeline.prologue --still 13,52  → проверочные кадры в renders/tmp/prologue

Картины не масштабируются, не панорамируются и не оживляются. Между ними не «слайдовый» наплыв, а проявление: у каждой пары картин своя карта времени,
снятая с самой картины (свет, тень, огонь, края), поэтому новая сцена проступает из старой, как краска на холсте."""
import argparse, os, subprocess, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from .render import ROOT
from .timeline import Timeline
V = 'v1_prologue'; BT = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']; TM = f'{ROOT}/renders/tmp'
ss = lambda x: np.clip(x, 0, 1)**2*(3-2*np.clip(x, 0, 1))
def picture(i, w, h):
    a = Image.open(f'{ROOT}/versions/{V}/images/{i}.png').convert('RGB'); k = max(w/a.width, h/a.height)
    if (a.width, a.height) != (w, h): a = a.resize((round(a.width*k), round(a.height*k)), Image.LANCZOS); x, y = (a.width-w)//2, (a.height-h)//2; a = a.crop((x, y, x+w, y+h))
    return np.asarray(a, 'f4')/255
def rank(x):
    """Карта → равномерная 0…1: переход идёт с постоянной скоростью, какой бы ни была картина."""
    s = x[::8, ::8].ravel(); q = np.sort(s); return np.interp(x, q, np.linspace(0, 1, len(q))).astype('f4')
def matte(kind, img, seed=0):
    """Когда проявится каждая точка новой картины: 0 — первой, 1 — последней."""
    h, w = img.shape[:2]; r = np.random.default_rng(seed); L = gaussian_filter(img.mean(-1), h/45); warm = gaussian_filter(img[..., 0]-img[..., 2], h/30); n = sum(gaussian_filter(r.standard_normal((h//4, w//4)), (s, s*2.2))*s for s in (3, 9, 26)); n = np.asarray(Image.fromarray(n.astype('f4')).resize((w, h), Image.BICUBIC)); n = rank(n)
    y, x = np.mgrid[0:h, 0:w].astype('f4'); e = np.hypot((x/w-.5)*1.1, y/h-.5)
    m = dict(mist=lambda: 1-rank(L), ink=lambda: rank(L), night=lambda: 1-rank(L), ember=lambda: .55*(1-rank(L))+.45*(1-rank(warm)), frost=lambda: .5*(1-rank(e))+.5*(1-rank(L)))[kind](); return rank(gaussian_filter(m*.78+n*.22, h/160))
def reveal(m, q, soft=.62): return ss((q*(1+soft)-m)/soft)[..., None]
class Player:
    def __init__(s, T):
        s.T = T; s.w, s.h = T.d['size']; s.im = {x['id']: picture(x['id'], s.w, s.h) for x in T.shots}; s.mt = {x['id']: matte(x['x']['matte'], s.im[x['id']], k) for k, x in enumerate(T.shots)}; s.lin = lambda a: a**2.2; s.cache = {}
        p = f'{ROOT}/versions/{V}/images/P8_veil.png'; s.veil = np.asarray(Image.open(p).convert('L').resize((s.w, s.h), Image.BICUBIC), 'f4')[..., None]/255 if os.path.exists(p) else None
        from engine.text import line; s.title = [(line(s.w, s.h, 'ЛЕГЕНДА О ВОЛЧИЦЕ', .315, .098, 'NotoSerifDisplay-Regular', .16, 1., 0.), (.93, .84, .66))]
    def still(s, x, t):
        """Картина x в момент t от её начала: сама картина постоянна, меняются только снятие тени (veil) и титр."""
        a = s.im[x['id']]; d = x['x']; key = [x['id']]
        if 'veil' in d and s.veil is not None: q = float(ss((t-d['veil'][0])/(d['veil'][1]-d['veil'][0]))**1.9); key.append(q); a = a*(1-s.veil*(1-q)) if q < 1 else a
        if x['id'] == 'P9':
            o = float(ss((t-.35)/2.2)*(1-ss((t-(x['n']/s.T.fps-2.4))/1.6))); key.append(o)
            if o > 0:
                from engine.text import over
                b = (np.clip(a, 0, 1)*255).astype('u1')
                for m, c in s.title: b = over(b, m, c, o, .30, .3)
                a = np.asarray(b, 'f4')/255
        return a, tuple(key)
    def frame(s, f):
        T = s.T; L = [x for x in T.shots if x['f0'] <= f < x['f0']+x['n']]; x = L[-1]; i = f-x['f0']; t = i/T.fps; a, key = s.still(x, t); d = x['x']
        if len(L) > 1:
            b, _ = s.still(L[0], (f-L[0]['f0'])/T.fps); q = (i+1)/(x['dissolve']+1); m = s.mt[x['id']]; key = None
            if d['matte'] == 'night':       # старая картина гаснет, новая проступает из темноты
                o = 1-ss(q/.62); a = s.lin(b)*o*o+s.lin(a)*reveal(m, np.clip((q-.34)/.66, 0, 1))
            else: k = reveal(m, q); a = s.lin(b)*(1-k)+s.lin(a)*k
            a = a**(1/2.2)
        elif 'open' in d and t < d['open']: a = a*reveal(s.mt[x['id']], (i+1)/(d['open']*T.fps+1), .8); key = None
        if 'close' in d and i >= x['n']-round(d['close']*T.fps): a = a*(1-ss((i-(x['n']-round(d['close']*T.fps))+1)/round(d['close']*T.fps))); key = None
        return a, key
    def bytes(s, f):
        """RGB24 кадра; одинаковые кадры не пересчитываются — удержание картины побайтно неподвижно."""
        a, key = s.frame(f)
        if key is not None and s.cache.get('k') == key: return s.cache['b']
        b = (np.clip(a, 0, 1)*255+.5).astype('u1').tobytes(); s.cache = dict(k=key, b=b); return b
def master(T, out, part=None):
    P = Player(T); f0, f1 = part or (0, T.frames); e = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{P.w}x{P.h}', '-r', str(T.fps), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '8', '-threads', '2', *BT, out], stdin=subprocess.PIPE)
    for f in range(f0, f1): e.stdin.write(P.bytes(f))
    e.stdin.close(); assert e.wait() == 0; return out
def encode(src, aud, out, dur, size, title, passlog, preset='slow'):
    kb = int(size*8000/dur*.995-256); v = ['-c:v', 'libx264', '-preset', preset, '-b:v', f'{kb}k', '-maxrate', f'{int(kb*3)}k', '-bufsize', f'{kb*5}k', '-aq-mode', '3', '-profile:v', 'high', '-level', '4.1', '-pix_fmt', 'yuv420p', '-g', '96', *BT, '-passlogfile', passlog]
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *src, '-an', *v, '-pass', '1', '-f', 'null', '-'], check=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *src, '-i', aud, '-map', '0:v', '-map', '1:a', *v, '-pass', '2', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-t', f'{dur}', '-movflags', '+faststart', '-metadata', f'title={title}', '-metadata:s:a:0', 'language=rus', out], check=True); print(out, round(os.path.getsize(out)/1e6, 1), 'МБ, видео', kb, 'кбит/с', flush=True)
def join_audio(T, F, out):
    """Микс фильма не меняется; хвост пролога (ветер) ложится поверх его первых секунд — тишины на стыке нет."""
    from audio.dsp import load, save, N
    p, f = (load(f'{ROOT}/renders/audio/{v}/mix.wav') for v in (V, T.d['film'])); n = N(T.dur); x = np.zeros((n+N(F.dur), 2), 'f4'); x[n:n+len(f)] += f[:N(F.dur)]; m = min(len(p), len(x)); x[:m] += p[:m]; save(out, x); return float(np.abs(x).max())
def main():
    a = argparse.ArgumentParser(); a.add_argument('--film', action='store_true'); a.add_argument('--still'); a.add_argument('--part'); a.add_argument('--jobs', type=int, default=3); a.add_argument('--size', type=float, default=94.); a.add_argument('--master', action='store_true', help='взять готовый мастер пролога'); A = a.parse_args(); T = Timeline(V); os.makedirs(TM, exist_ok=True); mas = f'{TM}/PROLOGUE_master.mkv'
    if A.still:
        P = Player(T); D = f'{TM}/prologue'; os.makedirs(D, exist_ok=True)
        for t in map(float, A.still.split(',')): Image.frombytes('RGB', (P.w, P.h), P.bytes(round(t*T.fps))).save(f'{D}/{t:06.2f}.jpg', quality=92)
        return
    if A.part: k, n = map(int, A.part.split('/')); master(T, f'{TM}/PROLOGUE_{k}.mkv', (T.frames*k//n, T.frames*(k+1)//n)); return
    if not A.master:
        import sys
        R = [subprocess.Popen([sys.executable, '-m', 'pipeline.prologue', '--part', f'{k}/{A.jobs}'], cwd=ROOT) for k in range(A.jobs)]; assert not any([r.wait() for r in R]); l = f'{TM}/PROLOGUE.txt'; open(l, 'w').writelines(f"file '{TM}/PROLOGUE_{k}.mkv'\n" for k in range(A.jobs)); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', l, '-c', 'copy', mas], check=True); [os.remove(f'{TM}/PROLOGUE_{k}.mkv') for k in range(A.jobs)]
    encode(['-i', mas], f'{ROOT}/renders/audio/{V}/mix.wav', f'{ROOT}/renders/PROLOGUE_1080p.mp4', T.dur, 24., T.d['title'], f'{TM}/x264_prologue')
    if A.film:
        F = Timeline(T.d['film']); fm = f"{TM}/ASHINA_{T.d['film']}_master.mkv"; assert os.path.exists(fm), 'нет мастера фильма: сначала python -m pipeline.edit'; aud = f'{TM}/join.wav'; print('пик склейки', round(join_audio(T, F, aud), 3)); l = f'{TM}/join.txt'; open(l, 'w').write(f"file '{mas}'\nfile '{fm}'\n"); encode(['-f', 'concat', '-safe', '0', '-i', l], aud, f"{ROOT}/renders/ASHINA_{T.d['film']}_prologue_1080p.mp4", T.dur+F.dur, A.size, F.d['title'], f'{TM}/x264_join')
if __name__ == '__main__': main()
