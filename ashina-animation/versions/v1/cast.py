"""ТРУППА V1 — единственный источник дизайна персонажей. Любой кадр берёт героя отсюда, поэтому внешность не меняется."""
import numpy as np
from engine.stage import Human, Quadruped
SKIN, DARK = (.60, .385, .265), (.065, .050, .045); RED = (.50, .065, .045)
CAST = dict(
    # мальчик в четырёх возрастах: пепельно-русая чёлка, светлая войлочная рубаха, КРАСНЫЙ КУШАК — сквозной знак фильма
    boy5=dict(H=1.02, legs=.90, head=.103, coat=(.50, .42, .31), trim=(.27, .17, .11), belt=RED, skin=(.64, .42, .29), hair=(.095, .070, .058), style='short', hem=.62, seed=3),
    boy10=dict(H=1.34, legs=.95, head=.108, coat=(.44, .36, .26), trim=(.25, .16, .10), belt=RED, skin=SKIN, hair=(.090, .066, .055), style='wild', hem=.60, seed=3),
    youth=dict(H=1.66, legs=1.0, head=.112, build=.95, coat=(.36, .28, .20), trim=(.22, .14, .09), belt=RED, skin=SKIN, hair=(.085, .062, .052), style='long', hem=.58, seed=3),
    man=dict(H=1.80, head=.116, build=1.05, sh=1.07, coat=(.27, .22, .18), trim=(.40, .30, .20), belt=RED, skin=SKIN, hair=(.080, .058, .050), style='long', bangs=False, beard=.14, stache=.20, collar=True, furc=(.40, .38, .37), hem=.54, seed=3),
    elder=dict(H=1.66, coat=(.33, .27, .22), trim=(.17, .12, .10), hair=(.52, .50, .48), style='braids', beard=.80, stache=.42, hat='fur', eye=1., belt=(.20, .24, .30), seed=7),
    woman=dict(H=1.62, coat=(.38, .14, .10), trim=(.55, .44, .26), belt=(.18, .22, .32), style='woman', hat='band', build=.90, sh=.90, hem=.40, seed=8),
    woman2=dict(H=1.58, coat=(.22, .27, .24), trim=(.48, .36, .20), belt=(.42, .14, .09), style='woman', hat='felt', hatc=(.45, .37, .26), build=.92, sh=.90, hem=.40, seed=9),
    herder=dict(H=1.74, coat=(.36, .29, .19), trim=(.20, .14, .10), style='braids', stache=.25, hat='fur', hatc=(.30, .20, .13), belt=(.24, .17, .12), seed=10),
    girl=dict(H=1.12, legs=.92, head=.104, coat=(.42, .20, .13), trim=(.50, .40, .25), belt=(.20, .24, .32), skin=(.64, .42, .29), hair=DARK, style='braids', hem=.52, build=.95, seed=4),
    kid2=dict(H=1.10, legs=.92, head=.104, coat=(.28, .30, .26), trim=(.20, .14, .10), belt=(.36, .26, .14), skin=(.63, .41, .28), hair=DARK, style='top', hem=.60, seed=5),
    raider=dict(H=1.78, coat=(.085, .080, .090), trim=(.14, .12, .12), belt=(.12, .08, .07), pants=(.08, .075, .08), boot=(.07, .06, .06), hat='felt', hatc=(.10, .09, .10), style='short', beard=.2, build=1.06, seed=11, skin=(.40, .27, .20)),
    rider=dict(H=1.76, coat=(.17, .24, .36), trim=(.50, .40, .24), belt=RED, hat='fur', hatc=(.26, .17, .11), style='braids', stache=.25, build=1.03, seed=12),
    rider2=dict(H=1.74, coat=(.34, .25, .16), trim=(.22, .15, .10), belt=(.18, .24, .36), hat='band', style='long', beard=.15, seed=13),
)
# Десять сыновей: рост, сложение, волосы, борода, цвет кафтана — различимы силуэтом и лицом. Десятый — Ашина: синий кафтан и красный кушак отца.
SONS = [
    dict(H=1.86, build=1.14, sh=1.10, coat=(.30, .20, .13), trim=(.16, .11, .08), style='long', bangs=False, beard=.42, stache=.35, belt=(.20, .16, .12), collar=True, seed=21),
    dict(H=1.72, build=.94, coat=(.34, .33, .28), trim=(.18, .16, .13), style='top', stache=.22, belt=(.30, .20, .10), seed=22),
    dict(H=1.78, build=1.00, coat=(.18, .22, .17), trim=(.42, .33, .18), style='braids', beard=.10, belt=(.34, .24, .12), seed=23),
    dict(H=1.69, build=1.10, sh=1.06, coat=(.38, .18, .11), trim=(.20, .11, .08), style='short', beard=.24, stache=.18, belt=(.16, .13, .11), seed=24),
    dict(H=1.82, build=.93, coat=(.24, .23, .27), trim=(.45, .43, .42), style='wild', bangs=False, belt=(.42, .32, .16), collar=True, furc=(.30, .27, .26), seed=25),
    dict(H=1.75, build=1.04, coat=(.40, .31, .18), trim=(.24, .16, .10), style='braids', hat='band', belt=(.18, .22, .30), stache=.3, seed=26),
    dict(H=1.66, build=.98, coat=(.22, .15, .12), trim=(.36, .24, .14), style='short', hat='fur', belt=(.38, .28, .14), hatc=(.24, .15, .10), seed=27),
    dict(H=1.80, build=1.08, sh=1.05, coat=(.28, .28, .30), trim=(.14, .13, .14), style='top', beard=.30, stache=.28, belt=(.30, .10, .07), seed=28),
    dict(H=1.70, build=.92, coat=(.44, .38, .28), trim=(.26, .18, .12), style='long', belt=(.20, .26, .22), seed=29),
    dict(H=1.80, build=1.03, sh=1.05, coat=(.10, .18, .36), trim=(.56, .44, .22), style='long', bangs=False, stache=.18, beard=.08, belt=RED, collar=True, furc=(.44, .43, .43), hair=(.080, .058, .050), seed=30),
]
BROWS = [(.30, -.2, 1.35), (.05, .2, .8), (.12, 0, 1.0), (.42, -.3, 1.3), (-.05, .1, .9), (.10, .1, 1.1), (.20, 0, 1.0), (.36, -.1, 1.25), (-.10, .25, .75), (.22, -.05, 1.1)]
EYES = [.92, 1.0, .96, .88, 1.08, .95, 1.0, .9, 1.1, 1.0]
_c = {}
def get(R, name, lod=0):
    k = (id(R), name, lod)
    if k not in _c:
        if name == 'wolf': _c[k] = Quadruped(R, 'wolf', **({} if not lod else dict(res=.014, ntuft=9000)))
        elif name == 'wolf:close': _c[k] = Quadruped(R, 'wolf', ntuft=170000)
        elif name.startswith('horse:'): _c[k] = Quadruped(R, 'horse', coat=name[6:], **({} if not lod else dict(res=.030, ntuft=420)))
        elif name.startswith('tot'): i = int(name[3:]); q = SONS[i]; _c[k] = Human(R, H=.74+.03*np.sin(i*2.3), legs=.80, head=.090, build=1.12, coat=tuple(np.array(q['coat'])*1.15+.03), trim=q['trim'], belt=q['belt'], skin=(.64, .42, .29), hair=q.get('hair', DARK), style='short', hem=.56, seed=q['seed'])   # те же сыновья малышами: цвет рубахи — цвет будущего кафтана
        elif name.startswith('son'): _c[k] = Human(R, **SONS[int(name[3:])], **({} if not lod else dict(res=.017)))
        else: _c[k] = Human(R, **CAST[name], **({} if not lod else dict(res=.017)))
    return _c[k]
