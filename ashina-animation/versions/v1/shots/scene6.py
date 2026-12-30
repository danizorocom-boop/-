"""ТИТР И ФИНАЛЬНАЯ КАРТОЧКА."""
from engine.text import line, over
from .scene5 import *
GOLDT, CREAM = (.93, .76, .42), (.90, .86, .78)
class S601(Peak):
    """Ночь. Силуэт на вершине остаётся. Название."""
    id = '601'; dur = 8.5; LOOK = {**NIGHT, 'sun': (.46, .30, -.88), 'exp': .95, 'stars': 1.7, 'cloud_sh': 0.}
    def setup(s): s.top(); s.sky = clouds(s.R, 14, .20, 'streak', s.LOOK['sun'])
    def update(s, t): s.actors = []; s.act(s.wf, qsolve(WOLF, s.wolf(t, 0., yaw=1.75)), blink=.2, eye=1.5); c = s.cam(t); s.part(Particles.snow(t, c['eye'], norm(np.subtract(c['target'], c['eye'])), 170, 14., (1.2, .3), .0042, (.62, .72, 1.), 9, .4, .45))
    def cam(s, t): o = v3(s.px, s.top_y, s.pz); return dict(eye=o+v3(1.6, -.35-.05*t, 13.5+.25*t), target=o+v3(.2, 3.9+.05*t, 0), fov=40)
    def look(s, t): return {**s.LOOK, 'fade': 1-smooth(.1, 2.4, t)*(1-smooth(7.2, 8.4, t))}
    def frame(s, t):
        a = Peak.frame(s, t); h, w = a.shape[:2]; o = 1-smooth(7.0, 8.1, t)
        if t > .8: a = over(a, line(w, h, 'ASHINA', .335, .215, 'NotoSerifDisplay-Regular', .20, 1., .035*t/8), GOLDT, o*smooth(.9, 2.9, t), .30, .3)
        if t > 2.2: a = over(a, line(w, h, 'THE BIRTH OF A LEGEND', .475, .040, 'NotoSerifDisplay-Regular', .34, 1., .03*t/8), CREAM, o*smooth(2.3, 3.8, t), .15, .4)
        if t > 3.2: a = over(a, line(w, h, 'АШИНА: РОЖДЕНИЕ ЛЕГЕНДЫ', .545, .026, 'NotoSerifDisplay-Regular', .34, 1., .03*t/8), CREAM, o*.85*smooth(3.4, 4.8, t), .1, .4)
        return a
class S602(Shot):
    """Честная карточка: художественная адаптация, источники, авторство звука."""
    id = '602'; dur = 7.; TXT = [('Художественная адаптация одной из версий легенды о происхождении рода Ашина.', .375, .031, 1.), ('Предание сохранилось в китайских хрониках VII века («Чжоу шу», «Суй шу», «Бэй ши»).', .435, .025, .82), ('Это легенда, а не доказанная история.', .482, .025, .82), ('Голос: ElevenLabs (elevenlabs.io)  ·  Вой волков: Wikimedia Commons, общественное достояние', .590, .020, .6), ('Анимация, музыка и звук созданы программно специально для этого фильма. Версия 1.', .626, .020, .6)]
    def setup(s): ...
    def frame(s, t):
        a = np.zeros((s.R.h, s.R.w, 3), 'u1'); q = smooth(.1, 1.2, t)*(1-smooth(5.9, 6.9, t))
        for txt, y, z, k in s.TXT: a = over(a, line(s.R.w, s.R.h, txt, y, z, 'NotoSerifDisplay-Regular' if z > .03 else 'NotoSans-Regular', .02), CREAM, q*k)
        return a
SHOTS = [S601, S602]
