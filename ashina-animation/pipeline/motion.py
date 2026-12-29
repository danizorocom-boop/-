"""Прогон анимации без рендера: моменты касания стоп (шаги в звуке) и тест скольжения опорной стопы (QC).
python -m pipeline.motion --shots 203,301 → assets/motion/<v>/<id>.json"""
import argparse, json, os, time, numpy as np
from .render import ROOT, shots
def run(R, C, step=1/24):
    from engine import quadruped as Q, human as H
    s = C(R); s.setup(); of, op, wp = Q.Walker.foot, H.HWalker.pose, Q.Walker.pose; inp = [0]; ev, seen, stance, track = [], set(), [], {}; now = [0.]; qi = {b: i for i, b in enumerate(Q.BONES)}; hi = {b: i for i, b in enumerate(H.BONES)}
    def note(key, kind, f, p, uf):
        if key not in seen: seen.add(key); ev.append([round(now[0], 3), kind, f, *np.round(p, 3).tolist()])
        stance.append((key, kind, p, uf))
    def foot(self, f, d, settle=0.):
        r = of(self, f, d, settle)
        if inp[0] and r[2] < 0: note((id(self), f, int(np.floor(d/self.stride-self.ph[f]))), self.r['name'], f, r[0], r[3])
        return r
    def pose(self, d, t=0., settle=0., *a, **k):
        for f in 'LR':
            c = d/self.stride-self.ph[f]; n = int(np.floor(c))
            if c-n < self.duty: note((id(self), f, n), 'human', f, self.plant(f, n)[0], (c-n)/self.duty)
        return op(self, d, t, settle, *a, **k)
    def wpose(self, *a, **k):
        inp[0] = 1
        try: return wp(self, *a, **k)
        finally: inp[0] = 0
    Q.Walker.foot, H.HWalker.pose, Q.Walker.pose = foot, pose, wpose
    try:
        for i in range(int(round(C.dur/step))):
            now[0] = i*step; stance.clear(); s.parts = []; s.update(now[0]); pads = []
            for obj, B, k in s.actors:
                if isinstance(obj, Q.Quadruped):
                    for f in ('FL', 'FR', 'HL', 'HR'): q = np.array(obj.rest[f[0]][4], float); q[0] *= 1 if f[1] == 'L' else -1; pads.append(Q.ap(np.asarray(B)[qi[('fp' if f[0] == 'F' else 'hp')+f[1]]], q))
                elif hasattr(obj, 'j'):
                    for f in 'LR': q = np.array(obj.j['ank'], float); q[0] *= 1 if f == 'L' else -1; pads.append(Q.ap(np.asarray(B)[hi['ft'+f]], q))
            if not pads: continue
            pads = np.array(pads)
            for key, kind, p, uf in stance:
                if not (.05 < uf < .85 if kind == 'horse' else .12 < uf < .55): continue
                d = np.linalg.norm(pads[:, [0, 2]]-p[[0, 2]], axis=1); j = d.argmin()
                if d[j] < (.30 if kind == 'horse' else .16): track.setdefault(key, []).append((kind, *pads[j]))
    finally: Q.Walker.foot, H.HWalker.pose, Q.Walker.pose = of, op, wp
    drift = {}; bad = []
    if not C.world: track = {}                      # театр теней: фигуры проецируются на стену, мировых стоп нет
    for k, v in track.items():
        a = np.array([x[1:] for x in v])
        if len(a) >= (2 if v[0][0] == 'horse' else 3): q = float(np.hypot(*(a[:, [0, 2]].max(0)-a[:, [0, 2]].min(0)))); drift.setdefault(v[0][0], []).append(q); (q > .03) and bad.append([k[1], *np.round(a.mean(0), 2).tolist(), round(q, 3)])
    e0 = [e for e in ev if e[0] > .02]; return dict(id=C.id, dur=C.dur, steps=e0, slip_bad=bad, slip_mm={k: dict(n=len(v), median=round(1000*float(np.median(v)), 1), p95=round(1000*float(np.percentile(v, 95)), 1), max=round(1000*max(v), 1)) for k, v in drift.items()})
def main():
    a = argparse.ArgumentParser(); a.add_argument('--shots', required=True); a.add_argument('--version', default='v1'); A = a.parse_args(); from engine.gl import Renderer; R = Renderer(64, 36); S = shots(A.version); out = f'{ROOT}/assets/motion/{A.version}'; os.makedirs(out, exist_ok=True)
    for i in A.shots.split(','): t = time.time(); r = run(R, S[i]); json.dump(r, open(f'{out}/{i}.json', 'w')); print(i, 'касаний', len(r['steps']), 'скольжение, мм', r['slip_mm'], r['slip_bad'][:6], f'{time.time()-t:.0f} c', flush=True)
if __name__ == '__main__': main()
