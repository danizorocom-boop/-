"""Озвучка: python -m pipeline.voice [--version v1] [--provider elevenlabs|silero] [--force]. Без --force уже записанные реплики не трогаются (и лимит не тратится)."""
import argparse, os, yaml
from .render import ROOT
from adapters.voice import PROVIDERS
def main():
    a = argparse.ArgumentParser(); a.add_argument('--version', default='v1'); a.add_argument('--provider', default='elevenlabs', choices=PROVIDERS); a.add_argument('--force', action='store_true'); A = a.parse_args()
    d = yaml.safe_load(open(f'{ROOT}/versions/{A.version}/timeline.yaml')); vc = d.get('voice') or {}; out = f"{ROOT}/assets/voice/{vc.get('dir', A.version)}"; L = yaml.safe_load(open(f"{ROOT}/story/{d.get('story', 'narration')}.yaml"))['lines']
    if os.path.exists(f'{out}/lines.json') and not A.force: print('реплики уже записаны:', out); return
    r = PROVIDERS[A.provider](**({'voice_id': vc['id']} if 'id' in vc and A.provider == 'elevenlabs' else {})).synth(L, out, A.force); print(len(r), 'реплик,', round(sum(x['dur'] for x in r.values()), 1), 'с')
if __name__ == '__main__': main()
