"""Очередь рендера: python -m pipeline.farm [--shots 101,102] [--jobs 4] [--force]. Готовые кадры пропускаются, сбой повторяется один раз."""
import argparse, os, subprocess, sys, time
from .render import ROOT, shots
def main():
    a = argparse.ArgumentParser(); a.add_argument('--shots'); a.add_argument('--jobs', type=int, default=4); a.add_argument('--force', action='store_true'); a.add_argument('--version', default='v1'); a.add_argument('--w', type=int, default=1920); a.add_argument('--h', type=int, default=1080); A = a.parse_args()
    S = shots(A.version); q = A.shots.split(',') if A.shots else list(S); out = f'{ROOT}/renders/shots'; os.makedirs(out, exist_ok=True); q = [i for i in q if A.force or not os.path.exists(f'{out}/{i}.mp4')]; run, tries, bad, t0 = {}, {}, [], time.time(); env = {**os.environ, 'LP_NUM_THREADS': '1', 'OMP_NUM_THREADS': '1', 'NUMBA_NUM_THREADS': '1', 'OPENBLAS_NUM_THREADS': '1'}; total = len(q)
    while q or run:
        while q and len(run) < A.jobs:
            i = q.pop(0); tries[i] = tries.get(i, 0)+1; run[i] = subprocess.Popen([sys.executable, '-m', 'pipeline.render', '--shot', i, '--version', A.version, '--w', str(A.w), '--h', str(A.h)], cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, preexec_fn=lambda: os.nice(8))
        for i, p in list(run.items()):
            if p.poll() is None: continue
            o = p.stdout.read().strip(); del run[i]; ok = p.returncode == 0
            print(f'[{(time.time()-t0)/60:5.1f} мин]', 'OK  ' if ok else 'FAIL', i, o.splitlines()[-1] if o else '', f'осталось {len(q)+len(run)}/{total}', flush=True)
            if not ok:
                print(o[-1500:], flush=True); (q.append(i) if tries[i] < 2 else bad.append(i))
        time.sleep(.5)
    print('ГОТОВО' if not bad else f'ОШИБКИ: {bad}', flush=True); sys.exit(bool(bad))
if __name__ == '__main__': main()
