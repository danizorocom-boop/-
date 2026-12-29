import numpy as np
def v3(*a): return np.array(a, float)
def norm(v): 
    v = np.asarray(v, float); return v/(np.linalg.norm(v)+1e-12)
def lerp(a, b, t): return a+(b-a)*t
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def smooth(a, b, x):
    t = clamp((x-a)/(b-a)) if b != a else float(x >= a); return t*t*(3-2*t)
def ease(x): x = clamp(x); return x*x*x*(x*(x*6-15)+10)
def look_at(eye, target, up=(0, 1, 0), roll=0.0):
    f = norm(np.subtract(target, eye)); s = norm(np.cross(f, up)); u = np.cross(s, f)
    if roll: s, u = s*np.cos(roll)+u*np.sin(roll), u*np.cos(roll)-s*np.sin(roll)
    m = np.eye(4); m[0, :3] = s; m[1, :3] = u; m[2, :3] = -f
    m[:3, 3] = -m[:3, :3] @ np.asarray(eye, float); return m
def persp(fov, aspect, n, f):
    t = 1/np.tan(np.radians(fov)/2); m = np.zeros((4, 4))
    m[0, 0] = t/aspect; m[1, 1] = t; m[2, 2] = (f+n)/(n-f); m[2, 3] = 2*f*n/(n-f); m[3, 2] = -1; return m
def ortho(l, r, b, t, n, f):
    m = np.eye(4); m[0, 0] = 2/(r-l); m[1, 1] = 2/(t-b); m[2, 2] = -2/(f-n)
    m[:3, 3] = [-(r+l)/(r-l), -(t+b)/(t-b), -(f+n)/(f-n)]; return m
def rot(axis, a):
    x, y, z = norm(axis); c, s = np.cos(a), np.sin(a); C = 1-c
    return np.array([[c+x*x*C, x*y*C-z*s, x*z*C+y*s], [y*x*C+z*s, c+y*y*C, y*z*C-x*s], [z*x*C-y*s, z*y*C+x*s, c+z*z*C]])
def rx(a): return rot((1, 0, 0), a)
def ry(a): return rot((0, 1, 0), a)
def rz(a): return rot((0, 0, 1), a)
def trs(p=(0, 0, 0), R=None, s=1.0):
    m = np.eye(4); m[:3, :3] = (np.eye(3) if R is None else R)*s; m[:3, 3] = p; return m
class Key:
    """Кривая анимации: ключи (t, value), сглаженная интерполяция (Catmull-Rom, монотонные концы)."""
    def __init__(self, *keys):
        self.t = np.array([k[0] for k in keys], float); self.v = np.array([k[1] for k in keys], float)
    def __call__(self, t):
        T, V = self.t, self.v
        if t <= T[0]: return V[0]
        if t >= T[-1]: return V[-1]
        i = int(np.searchsorted(T, t, 'right')-1); u = (t-T[i])/(T[i+1]-T[i])
        def m(k):
            if k == 0 or k == len(T)-1: return V[0]*0
            a = (V[k]-V[k-1])/(T[k]-T[k-1]); b = (V[k+1]-V[k])/(T[k+1]-T[k])
            r = (a+b)/2; return np.where(a*b <= 0, 0*r, r) if np.ndim(r) else (0. if a*b <= 0 else r)
        d = T[i+1]-T[i]; u2 = u*u; u3 = u2*u
        return (2*u3-3*u2+1)*V[i]+(u3-2*u2+u)*d*m(i)+(3*u2-2*u3)*V[i+1]+(u3-u2)*d*m(i+1)
