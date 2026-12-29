"""ПРОЛОГ. Темнота перед рассветом."""
from engine.stage import *
from engine.text import line, over
from ..looks import *
CREAM = (.93, .88, .78)
class S001(Shot):
    """Предрассветная тьма, звёзды гаснут над хребтом. Надпись."""
    id = '001'; dur = 5.5; LOOK = {**NIGHT, 'sun': (.50, .115, -.86), 'mist': (.0014, .05, 4, .5), 'mist_col': (.09, .12, .22), 'glow': (.30, .17, .12), 'hor': (.13, .15, .24), 'exp': .85}
    def setup(s): s.terrain(s.LOOK['sun'], (0, 0)); s.sky = clouds(s.R, 3, .40, 'cumulus', s.LOOK['sun'])
    def cam(s, t): return dict(eye=(-34, 62+1.6*t, 380-5*t), target=(30, 92-3*t, -300), fov=42)
    def look(s, t): return {**s.LOOK, 'fade': 1-smooth(0, 2.2, t)}
    def frame(s, t):
        a = Shot.frame(s, t); h, w = a.shape[:2]; q = smooth(.9, 2.1, t)*(1-smooth(4.3, 5.2, t))
        if q > 0: a = over(a, line(w, h, 'По мотивам древнетюркского предания', .47, .050, 'NotoSerifDisplay-Italic', .02, 1., .012*t/5), CREAM, q, .12, .5)
        return a
SHOTS = [S001]
