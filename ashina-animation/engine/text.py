"""Титры: набор с трекингом, мягким свечением и побуквенным проявлением."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter
FD = '/usr/share/fonts/truetype/noto/'
_c = {}
def font(name, px): return _c.setdefault((name, px), ImageFont.truetype(FD+name+'.ttf', px))
def line(w, h, txt, y, size, name='NotoSerifDisplay-Regular', track=.0, reveal=1., spread=.0, soft=.45):
    """Маска строки (h,w) 0..1; y, size — доли высоты кадра; reveal 0..1 — проявление от центра к краям."""
    f = font(name, max(8, int(size*h))); tr = (track+spread)*size*h; ws = [f.getlength(c) for c in txt]; W = sum(ws)+tr*(len(txt)-1); x = (w-W)/2; o = np.zeros((h, w), 'f4'); asc, desc = f.getmetrics(); n = max(1, len(txt)-1); top = int(y*h-asc*.62)
    for i, c in enumerate(txt):
        u = abs(2*i/n-1); a = np.clip((reveal*(1+soft)-u)/soft, 0, 1); a = a*a*(3-2*a)
        if c != ' ' and a > 0:
            im = Image.new('L', (int(ws[i])+60, asc+desc+20), 0); xi = int(np.floor(x)); ImageDraw.Draw(im).text((30+x-xi, 5), c, font=f, fill=255); m = np.asarray(im, 'f4')/255*a; x0, y0 = xi-30, top-5; xa, ya, xb, yb = max(0, x0), max(0, y0), min(w, x0+m.shape[1]), min(h, y0+m.shape[0])
            if xb > xa and yb > ya: o[ya:yb, xa:xb] = np.maximum(o[ya:yb, xa:xb], m[ya-y0:yb-y0, xa-x0:xb-x0])
        x += ws[i]+tr
    return o
def over(img, mask, col, alpha=1., glow=0., shade=0.):
    a = img.astype('f4')/255; h = a.shape[0]; m = mask[..., None]*alpha; c = np.asarray(col, 'f4')
    if shade: s = gaussian_filter(mask, h*.02)[..., None]*alpha; a *= 1-np.clip(s*shade*2.2, 0, .75)
    if glow: g = gaussian_filter(mask, h*.012)*.6+gaussian_filter(mask, h*.04)*.9; a = a+g[..., None]*c*glow*alpha
    a = a*(1-m)+c*m; return (np.clip(a, 0, 1)*255+.5).astype('u1')
