"""Весь фильм одной командой: python -m pipeline.build [--version v1] [--from edit] [--jobs 4]. Готовое не пересчитывается; --from начинает с нужного этапа."""
import argparse, subprocess, sys, time
from .render import ROOT
def main():
    a = argparse.ArgumentParser(); a.add_argument('--version', default='v1'); a.add_argument('--from', dest='start', default='voice'); a.add_argument('--jobs', default='4'); A = a.parse_args(); v = ['--version', A.version]
    S = [('voice', ['pipeline.voice', *v]), ('prompts', ['pipeline.prompts', *v]), ('sheets', ['pipeline.sheets']), ('render', ['pipeline.farm', '--jobs', A.jobs, *v]), ('audio', ['audio.mix', *v]), ('edit', ['pipeline.edit', *v]), ('qc', ['pipeline.qc', *v]), ('storyboard', ['pipeline.storyboard', *v])]
    if A.version == 'v1_prologue': S = [('voice', ['pipeline.voice', *v]), ('docs', ['pipeline.prologue_prompts']), ('audio', ['audio.mix', *v]), ('edit', ['pipeline.prologue', '--film']), ('qc', ['pipeline.qc_prologue'])]      # фильм не пересчитывается
    names = [n for n, _ in S]; assert A.start in names, names
    for n, c in S[names.index(A.start):]:
        t = time.time(); print(f'=== {n}', flush=True); r = subprocess.run([sys.executable, '-m', *c], cwd=ROOT).returncode; print(f'=== {n}: код {r}, {time.time()-t:.0f} с', flush=True)
        if r: sys.exit(r)
if __name__ == '__main__': main()
