"""Тень облака для картины P8: волчица скрыта в ней, пока рассказчица не произнесёт «волчица».
python -m pipeline.prologue_veil [--at .285,.726] [--size .165,.271]  — центр и размер фигуры в долях кадра → versions/v1_prologue/images/P8_veil.png
Нужна, если картину P8 заменили. Когда тень сходит, задаёт поле veil в timeline.yaml."""
import argparse, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as blur
from .render import ROOT
def veil(at, size, w=1920, h=1080, seed=8):
    cx, cy, bw, bh = at[0]*w, at[1]*h, size[0]*w, size[1]*h; Y, X = np.mgrid[0:h, 0:w].astype('f4'); r = np.random.default_rng(seed)
    n = sum(np.asarray(Image.fromarray(r.random((max(3, h//s), max(3, w//s))).astype('f4')).resize((w, h), Image.BICUBIC))*k for s, k in ((520, .5), (260, .35), (130, .15))); n = (n-n.mean())/n.std()
    d = np.sqrt(((X-cx+.083*w)/(.6*w))**2+(np.where(Y < cy, (Y-cy)/(.48*h), (Y-cy)/(.83*h)))**2)+.07*n; s = np.clip((1.05-d)/.95, 0, 1); s = s*s*s*(s*(6*s-15)+10)   # широкая рваная тень на склоне
    c = blur((((X-cx)/(bw*.62))**2+((Y-cy)/(bh*.66))**2 < 1).astype('f4'), .036*w)                                                                  # гуще всего там, где стоит волчица
    return blur(1-(1-.90*s)*(1-.55*c), 4)
def main():
    a = argparse.ArgumentParser(); a.add_argument('--at', default='.285,.726'); a.add_argument('--size', default='.165,.271'); a.add_argument('--out', default=f'{ROOT}/versions/v1_prologue/images/P8_veil.png'); A = a.parse_args(); f = lambda q: tuple(map(float, q.split(',')))
    Image.fromarray((np.clip(veil(f(A.at), f(A.size)), 0, 1)*255+.5).astype('u1')).save(A.out); print(A.out)
if __name__ == '__main__': main()
