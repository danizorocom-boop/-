"""Волчица и лошадь: анатомическая модель, риг, планировщик шагов, IK конечностей."""
import os, numpy as np, moderngl as mgl
from . import shaders as S
from .sdf import Model
from .noise import fbm
from .mathx import *
from .world import sstep, CACHE

LIMB = ['scap', 'hum', 'rad', 'mc', 'fp', 'fem', 'tib', 'mt', 'hp']
BONES = ['pelvis', 'spine', 'chest', 'neck1', 'neck2', 'head', 'jaw', 'earL', 'earR', 'tail1', 'tail2', 'tail3']+[b+s for s in 'LR' for b in LIMB]
WOLF = dict(name='wolf', pel=(0, .79, -.52), spi=(0, .785, -.30), che=(0, .785, -.04), nk1=(0, .82, .28), nk2=(0, .925, .47), hd=(0, 1.0, .60), jaw=(0, .985, .69), tl=[(0, .80, -.54), (0, .70, -.665), (0, .54, -.745), (0, .36, -.775)],
    F=[(.092, .66, .385), (.098, .495, .235), (.090, .185, .285), (.090, .048, .315), (.090, 0, .335)], H=[(.075, .745, -.44), (.105, .52, -.295), (.092, .255, -.550), (.092, .046, -.485), (.092, 0, -.465)], ear=(.054, 1.082, .635), stride=1.06, duty=.64, ph=dict(HL=0, FL=.25, HR=.5, FR=.75), lift=(.075, .06), bob=.011)
HORSE = dict(name='horse', pel=(0, 1.16, -.62), spi=(0, 1.17, -.36), che=(0, 1.15, -.02), nk1=(0, 1.16, .46), nk2=(0, 1.42, .72), hd=(0, 1.62, .86), jaw=(0, 1.56, .90), tl=[(0, 1.20, -.76), (0, 1.02, -.88), (0, .76, -.92), (0, .48, -.92)],
    F=[(.135, .98, .50), (.15, .80, .33), (.125, .45, .385), (.125, .13, .385), (.125, 0, .43)], H=[(.12, 1.08, -.52), (.165, .82, -.36), (.13, .53, -.72), (.13, .13, -.67), (.13, 0, -.62)], ear=(.045, 1.72, .83), stride=1.75, duty=.62, ph=dict(HL=0, FL=.25, HR=.5, FR=.75), lift=(.13, .11), bob=.02)

def _wolf_model():
    m = Model(BONES); c, e = m.cap, m.ell
    e('pelvis', (0, .765, -.44), (.085, .098, .14), k=.06); c('spine', (0, .772, -.40), (0, .768, -.10), .088, .102, .06, sc=(.92, 1, 1)); e('chest', (0, .725, .125), (.128, .175, .275), .10, k=.06)
    c('spine', (0, .692, -.04), (0, .704, -.34), .128, .108, .06, sc=(.9, 1, 1)); e('chest', (0, .845, .20), (.050, .055, .17), k=.05); e('chest', (0, .70, .33), (.075, .10, .09), k=.05)
    c('neck1', (0, .80, .29), (0, .925, .47), .138, .116, .07, sc=(.90, 1, 1)); c('neck2', (0, .925, .47), (0, 1.0, .60), .116, .092, .06, sc=(.95, 1, 1))
    e('head', (0, 1.030, .655), (.086, .069, .092), k=.04); c('head', (0, .998, .725), (0, .985, .852), .053, .034, .045, sc=(.95, 1, 1)); c('head', (0, 1.038, .71), (0, 1.008, .855), .028, .020, .035)
    for x in (1, -1):
        sd = 'L' if x > 0 else 'R'; q = lambda p: (p[0]*x, p[1], p[2])
        e('head', q((.058, .995, .655)), (.038, .050, .056), k=.035); e('head', q((.034, 1.060, .715)), (.026, .014, .030), -.35, k=.022)
        c('ear'+sd, q((.054, 1.068, .632)), q((.074, 1.146, .616)), .046, .0110, .014, sc=(1, 1, .42))
        F, H = WOLF['F'], WOLF['H']
        e('scap'+sd, q((.082, .745, .285)), (.040, .125, .080), .35, k=.05); c('hum'+sd, q(F[0]), q(F[1]), .060, .046, .05); c('rad'+sd, q(F[1]), q(F[2]), .050, .030, .03); c('mc'+sd, q(F[2]), q(F[3]), .030, .030, .02)
        e('fp'+sd, q((.090, .028, .345)), (.036, .027, .050), k=.02)
        for t in (-.021, -.007, .007, .021): c('fp'+sd, (x*(.090+t), .022, .365), (x*(.090+t*1.15), .016, .396-abs(t)*.35), .0125, .010, .008)
        e('pelvis', q((.055, .745, -.46)), (.055, .10, .10), k=.05); c('fem'+sd, q(H[0]), q(H[1]), .088, .058, .06, sc=(.8, 1, 1)); c('tib'+sd, q(H[1]), q(H[2]), .058, .028, .035); c('mt'+sd, q(H[2]), q(H[3]), .0275, .0275, .018)
        e('hp'+sd, q((.092, .027, -.450)), (.034, .026, .047), k=.02)
        for t in (-.02, -.007, .007, .02): c('hp'+sd, (x*(.092+t), .021, -.432), (x*(.092+t*1.15), .015, -.402-abs(t)*.35), .012, .0095, .008)
    T = WOLF['tl']; c('tail1', T[0], T[1], .036, .038, .04); c('tail2', T[1], T[2], .038, .042, .04); c('tail3', T[2], T[3], .042, .014, .04)
    c('jaw', (0, .958, .700), (0, .950, .832), .033, .021, .012, 'jaw'); e('head', (0, 1.001, .880), (.0215, .0185, .0160), k=0, grp='nose')
    return m

def _horse_model():
    m = Model(BONES); c, e = m.cap, m.ell
    e('pelvis', (0, 1.10, -.50), (.20, .21, .27), k=.1); c('spine', (0, 1.05, -.40), (0, 1.03, -.05), .215, .235, .1, sc=(.88, 1, 1)); e('chest', (0, 1.02, .16), (.20, .265, .36), k=.1); e('chest', (0, 1.20, .30), (.07, .09, .22), k=.08); e('chest', (0, .98, .46), (.15, .18, .13), k=.08)
    c('neck1', (0, 1.12, .44), (0, 1.40, .70), .185, .125, .1, sc=(.62, 1, 1)); c('neck2', (0, 1.40, .70), (0, 1.58, .84), .125, .092, .08, sc=(.66, 1, 1))
    e('head', (0, 1.585, .885), (.074, .098, .105), .5, k=.05); c('head', (0, 1.56, .92), (0, 1.32, 1.13), .080, .050, .05, sc=(.8, 1, 1)); e('head', (0, 1.30, 1.145), (.050, .050, .042), .6, k=.03); c('jaw', (0, 1.50, .91), (0, 1.29, 1.10), .055, .032, .04)
    for x in (1, -1):
        sd = 'L' if x > 0 else 'R'; q = lambda p: (p[0]*x, p[1], p[2]); F, H = HORSE['F'], HORSE['H']
        c('ear'+sd, q((.045, 1.665, .85)), q((.055, 1.785, .835)), .026, .005, .012, sc=(1, 1, .6)); e('scap'+sd, q((.13, 1.05, .40)), (.055, .22, .13), .3, k=.08); c('hum'+sd, q(F[0]), q(F[1]), .095, .080, .07); c('rad'+sd, q(F[1]), q(F[2]), .076, .042, .05); c('mc'+sd, q(F[2]), q(F[3]), .037, .030, .03)
        e('mc'+sd, q(F[2]), (.042, .048, .044), k=.02); c('fp'+sd, q(F[3]), q((.125, .075, .425)), .036, .036, .02); c('fp'+sd, q((.125, .055, .432)), q((.125, .012, .445)), .046, .058, 0, 'hoof', (1, .5, 1))
        e('pelvis', q((.12, 1.05, -.56)), (.11, .20, .18), k=.08); c('fem'+sd, q(H[0]), q(H[1]), .155, .105, .09, sc=(.75, 1, 1)); c('tib'+sd, q(H[1]), q(H[2]), .090, .042, .05); c('mt'+sd, q(H[2]), q(H[3]), .040, .032, .03); c('hp'+sd, q(H[3]), q((.13, .075, -.625)), .037, .036, .02); c('hp'+sd, q((.13, .055, -.62)), q((.13, .012, -.608)), .046, .056, 0, 'hoof', (1, .5, 1))
    T = HORSE['tl']; c('tail1', T[0], T[1], .035, .03, .04); c('tail2', T[1], T[2], .03, .025, .03); c('tail3', T[2], T[3], .025, .012, .03)
    return m

def _wm(rest):
    def f(v, g, m):                       # правая нога не тянет левую; голова не тянет грудь
        W = np.ones((len(v), len(m.bones)), 'f4')
        for b, i in m.ix.items():
            if b[-1] in 'LR' and b[:3] != 'ear': W[:, i] = sstep(-.02, .03, v[:, 0]*(1 if b[-1] == 'L' else -1))
            if b == 'jaw': W[:, i] = (g == m.groups.get('jaw', -1)) if 'jaw' in m.groups else 1
        return W
    return f

def wolf_coat(p, n):
    """Окрас: угольный чепрак, серебристые бока, светлый подпал. Приметы: серебряный полумесяц на груди, светлая проточина на лбу."""
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; nz = 0.5*fbm(p[:, 2]*9+p[:, 0]*5, p[:, 1]*9, 3, seed=4)+0.35*fbm(p[:, 2]*28, p[:, 1]*28+p[:, 0]*20, 2, seed=6)
    char, mid, sil, cream = (np.array(c) for c in ((.105, .106, .125), (.225, .228, .252), (.345, .345, .362), (.590, .565, .525)))
    up = n[:, 1]; top = np.where(z < .40, .80, .80+(z-.40)*.75)
    t = np.clip((y-top)/.24+.70+nz*.50+up*.30, 0, 1)[:, None]; c = sil*(1-t)+mid*t; k = sstep(.70, 1.25, (y-top)/.24+.70+nz*.55+up*.45)[:, None]; c = c*(1-k)+char*k
    leg = sstep(.50, .22, y); out = sstep(-.3, .5, n[:, 0]*np.sign(p[:, 0]))*.5+.2+nz*.4; legc = cream*.90+(sil*.95-cream*.90)*np.clip(out, 0, 1)[:, None]; c = c*(1-leg[:, None])+legc*leg[:, None]
    b = sstep(-.35, -.9, up)*sstep(.92, .72, y-np.clip(z-.4, 0, 1)*.6)*.7; b = np.maximum(b, sstep(.4, .9, n[:, 2])*sstep(.86, .76, y)*sstep(.30, .38, z)*(z < .56)*.22); c = c*(1-b[:, None])+cream*b[:, None]
    # голова
    h = sstep(.56, .64, z); mz = sstep(.70, .76, z); fc = sil*.72+mid*.28; hd = np.broadcast_to(fc, c.shape)*(1+.25*nz[:, None]); tp = sstep(1.030, 1.075, y)[:, None]; hd = hd*(1-tp)+mid*.80*tp
    ck = sstep(1.012, .975, y+nz*.03); hd = hd*(1-ck[:, None])+cream*ck[:, None]; mk = mz*sstep(1.010, .994, y); hd = hd*(1-mk[:, None])+cream*1.05*mk[:, None]; br = mz*sstep(1.006, 1.020, y)*sstep(.042, .012, x); hd = hd*(1-br[:, None]*.75)+mid*.75*br[:, None]*.75
    bl = sstep(.013, .004, np.abs(x)+.25*np.abs(y-1.075))*sstep(.66, .70, z)*sstep(1.03, 1.05, y); hd = hd*(1-bl[:, None])+cream*bl[:, None]; er = sstep(1.085, 1.115, y); hd = hd*(1-er[:, None])+(mid*.75)*er[:, None]
    c = c*(1-h[:, None])+hd*h[:, None]
    cr = sstep(.030, .012, np.abs(np.hypot(x, (y-.80))-.075))*sstep(.78, .74, y)*sstep(.36, .40, z)*(z < .56); c = c*(1-cr[:, None])+np.array([.86, .86, .90])*cr[:, None]
    tl = sstep(-.60, -.66, z); tc = mid*.95; tt = sstep(.50, .40, y); c = c*(1-tl[:, None])+(tc*(1-tt[:, None])+char*tt[:, None])*tl[:, None]
    return np.clip(c*(1+.10*nz[:, None]), 0, 1)

COATS = dict(bay=((.28, .165, .105), (.07, .05, .05)), dun=((.58, .46, .28), (.13, .10, .08)), grey=((.55, .55, .56), (.30, .30, .33)), black=((.10, .09, .10), (.05, .05, .06)), chest=((.45, .22, .10), (.40, .22, .11)), white=((.46, .45, .43), (.40, .385, .365)))
def horse_coat(p, n, kind):
    a, m = (np.array(c) for c in COATS[kind]); y = p[:, 1]; nz = fbm(p[:, 2]*5+p[:, 0]*3, y*5, 3, seed=9); c = a*(1+.25*nz[:, None]+.12*np.clip(-n[:, 1:2], 0, 1)); k = sstep(.62, .40, y)[:, None]*.85; c = c*(1-k)+m*k
    mz = sstep(1.42, 1.28, y)*sstep(.98, 1.08, p[:, 2]); c = c*(1-mz[:, None])+m*.8*mz[:, None]; return np.clip(c, 0, 1)

WOLF_SURF = """
  if(m==2.0){ alb=vec3(0.035,0.033,0.040); float g=smoothstep(0.55,0.75,dot(normalize(n+normalize(uCam-wp)),uSun)*0.5+0.5); emi+=vec3(0.10)*g; }
  else { float sd=sign(rp.x); vec3 ec=vec3(0.0445*sd,1.0325,0.7290); vec3 ax=normalize(vec3(0.47*sd,0.22,0.85)); vec3 e=rp-ec; 
    vec3 ux=normalize(vec3(-0.80*sd,-0.30,0.50)); ux=normalize(ux-ax*dot(ux,ax)); vec3 uy=cross(ax,ux)*(sd>0.0?1.0:-1.0); if(uy.y<0.0) uy=-uy; vec2 q=vec2(dot(e,ux),dot(e,uy))/0.0165; float dz=abs(dot(e,ax));
    if(dz<0.020 && abs(q.x)<2.6 && abs(q.y)<2.2){ q.y-=q.x*-0.10; float op=1.0-uBlink; float up=(0.62-0.50*q.x*q.x*0.62)*op-0.02*(1.0-op), lo=-(0.50-0.42*q.x*q.x*0.62)*max(op,0.05); 
      float ins=min(up-q.y,q.y-lo); float in1=smoothstep(-0.02,0.06,ins)*step(abs(q.x),1.10); float rimd=smoothstep(-0.62,-0.10,ins+0.10*q.x)*smoothstep(-1.95,-1.45,q.x)*smoothstep(1.75,1.4,q.x);
      alb=mix(alb,vec3(0.045,0.040,0.045),rimd*0.95); vec2 g=q-uGaze*0.25; float r=length(g*vec2(1.0,1.0)); vec3 ir=mix(vec3(1.00,0.72,0.20),vec3(0.62,0.30,0.05),smoothstep(0.25,0.62,r)); float fa=atan(g.y,g.x); ir*=0.82+0.30*texture(uNoise,vec2(fa*0.9,r*0.10)).g+0.12*sin(fa*31.0+r*9.0)*smoothstep(0.24,0.45,r); ir=mix(ir,vec3(1.1,0.85,0.35),smoothstep(0.1,-0.45,g.y)*0.5); ir=mix(ir,vec3(0.02),smoothstep(0.24,0.20,r)); ir=mix(ir,vec3(0.05,0.03,0.03),smoothstep(0.62,0.70,r));
      float hl=smoothstep(0.15,0.10,length(q-vec2(0.16,0.24))); alb=mix(alb,ir*0.55,in1); emi+=(ir*uEyeGlow*0.45+vec3(1.0)*hl*0.9)*in1*(0.35+0.65*uLit); if(in1>0.5){ n=normalize(uCam-wp); }
    } 
    float mo=smoothstep(0.0035,0.001,abs(rp.y-(0.9655+0.10*max(0.0,0.79-rp.z))))*smoothstep(0.715,0.75,rp.z)*step(rp.z,0.862); alb*=1.0-0.75*mo; 
    float ie=smoothstep(1.080,1.10,rp.y)*step(0.3,rn.z)*step(rp.z,0.67); alb=mix(alb,vec3(0.36,0.29,0.28),ie*0.7);
  }"""
HORSE_SURF = """
  if(m==3.0) alb=vec3(0.10,0.085,0.075);
  else { float sd=sign(rp.x); vec3 e=rp-vec3(0.068*sd,1.555,0.955); e.z*=0.8; float r=length(e.yz); if(abs(e.x)<0.03&&r<0.028){ alb=mix(vec3(0.03,0.025,0.025),alb,smoothstep(0.020,0.027,r)); emi+=vec3(0.7)*smoothstep(0.006,0.004,length(e.yz-vec2(0.007,0.004)))*uLit; } 
    vec3 g=rp-vec3(0.035*sd,1.315,1.165); alb*=1.0-0.7*smoothstep(0.016,0.010,length(g.yz)); }"""

def comb(p, n, rest):
    """Направление роста шерсти: от носа к хвосту, вниз по бокам и лапам."""
    x, y, z = p.T; w = rest['name'] == 'wolf'; d = np.stack([np.sign(x)*.12, -.30+0*y, -1+0*z], -1)
    lg = sstep(*((.62, .48) if w else (.95, .70)), y); d = d*(1-lg[:, None])+np.stack([0*x, -1+0*y, -.15+0*z], -1)*lg[:, None]
    nk = sstep(*((.34, .46) if w else (.5, .65)), z)*sstep(*((.70, .80) if w else (1.0, 1.2)), y); d = d*(1-nk[:, None])+np.stack([np.sign(x)*.30, -.75+0*y, -.72+0*z], -1)*nk[:, None]
    if w:
        h = sstep(.60, .66, z); d = d*(1-h[:, None])+np.stack([np.sign(x)*(.35+3*np.abs(x)), -.25-(1.03-y)*4, -1+0*z], -1)*h[:, None]; e = sstep(1.080, 1.095, y); d = d*(1-e[:, None])+np.array([0, 1, -.1])*e[:, None]
        t = sstep(-.60, -.66, z); d = d*(1-t[:, None])+np.stack([x*0, -1+0*y, -.35+0*z], -1)*t[:, None]
    d[:, 1] -= 1.3*np.abs(n[:, 2])*(1 if w else 0)*(z < .60); d = d-n*(d*n).sum(1, keepdims=True); return d/(np.linalg.norm(d, axis=1, keepdims=True)+1e-6)

def wolf_fur(p, n):
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; L = np.full(len(p), .068); L = np.where(z < .1, L, .060+.035*sstep(.1, .34, z)); L = np.where((z > .36) & (y > .70), .122, L); L = L*(1-sstep(.56, .36, y)*.62); L = np.where(y < .20, .018, L)
    h = sstep(.60, .67, z); hl = np.where(y < 1.0, .060, .024)*sstep(.73, .65, z)+.009; L = L*(1-h)+hl*h; L = np.where((y > 1.085) & (z > .55), .014, L); L = np.where(z < -.60, .100-.045*sstep(.50, .36, y), L); L = np.where((y < .60) & (y > .42) & (z < -.36), .060, L); L = np.where((n[:, 1] < -.35) & (y > .5) & (z < .4), .088, L)
    L = np.where(np.linalg.norm(np.stack([x-.0445, y-1.0325, (z-.7400)*np.where(z > .73, .50, 1.)], -1), axis=1) < .0215, .0, L); L = np.where((z > .800) | (y < .05), 0, L); return L

class Quadruped:
    _cache = {}
    def __init__(s, R, kind='wolf', coat=None, res=None, ntuft=None, seed=1):
        s.rest = r = WOLF if kind == 'wolf' else HORSE; s.kind = kind; s.R = R; w = kind == 'wolf'; res = res or (.0068 if w else .016)
        f = os.path.join(CACHE, f'{kind}_{res}_v11.npz')
        if os.path.exists(f): d = dict(np.load(f)); s.names = {int(k): v for k, v in zip(d['gk'], d['gn'])}
        else:
            m = _wolf_model() if w else _horse_model(); d = m.mesh(res, kg=.004 if w else .006, wk=.020 if w else .035, wmask=_wm(r)); s.names = m.names(); np.savez(f, **d, gk=list(s.names), gn=list(s.names.values()))
        v, n, g = d['v'].astype(float), d['n'].astype(float), d['g']; mat = np.array([{'body': 1, 'jaw': 1, 'nose': 2, 'hoof': 3}[s.names[i]] for i in g], 'f4'); col = wolf_coat(v, n) if w else horse_coat(v, n, coat or 'bay')
        if w: col = np.where((g == [k for k, a in s.names.items() if a == 'jaw'][0])[:, None], np.array([.70, .68, .64]), col)
        c = R.ctx; p = R.prog('q'+kind, S.CHAR_VS, (S.CHAR_FS.replace('oa=vec4(n,uId+m)', 'oa=vec4(m==1.0?vec3(0.0,1.0,0.0):n,uId+m)') if w else S.CHAR_FS).replace('//FACE//', 'uniform float uBlink; uniform vec2 uGaze; uniform float uEyeGlow;').replace('//SURF//', WOLF_SURF if w else HORSE_SURF)); s.p = p; sp = R.prog('shch', S.SH_CHAR_VS, S.SH_FS)
        vb = c.buffer(np.concatenate([v, n, col, mat[:, None], d['bi'], d['bw']], 1).astype('f4').tobytes()); ib = c.buffer(d['f'].tobytes()); s.va = c.vertex_array(p, [(vb, '3f 3f 4f 4f 4f', 'in_pos', 'in_nrm', 'in_col', 'in_bi', 'in_bw')], ib); s.vs = c.vertex_array(sp, [(vb, '3f 24x 16x 0f 4f 4f'.replace('24x 16x 0f', '12x 16x'), 'in_pos', 'in_bi', 'in_bw')], ib); s.sp = sp
        rng = np.random.default_rng(seed); A = np.linalg.norm(np.cross(v[d['f'][:, 1]]-v[d['f'][:, 0]], v[d['f'][:, 2]]-v[d['f'][:, 0]]), axis=1)
        if w: ntuft = ntuft or 30000; wt = A*(1+2.5*(v[d['f'][:, 0], 2] > .60)+.6*(v[d['f'][:, 0], 2] > .3)); t = d['f'][rng.choice(len(A), ntuft, p=wt/wt.sum())]; k = t[:, 0]; pts = v[t].mean(1); ln = wolf_fur(pts, n[k]); dr = comb(pts, n[k], r); cc = wolf_coat(pts, n[k]); ln = ln*(.75+.5*rng.random(len(k))); wd = np.clip(ln*.15, .0028, .0125)*min(1., (30000/ntuft)**.55); lf = np.full(len(k), .20)
        else:
            ntuft = ntuft or 1700; mc = np.array(COATS[coat or 'bay'][1]); ctr = (np.abs(v[:, 0]) < .03) & (n[:, 1] > .1) & (v[:, 2] > .30) & (v[:, 2] < .92) & (v[:, 1] > 1.22); tl = v[:, 2] < -.84; a = rng.choice(np.where(ctr)[0], ntuft//2); b = rng.choice(np.where(tl)[0], ntuft//2); k = np.concatenate([a, b]); pts = v[k]; ln = np.concatenate([(.17+.12*rng.random(len(a)))*np.where(v[a][:, 2] > .80, .55, 1), .30+.22*rng.random(len(b))]); sg = np.where(rng.random(len(k)) < .8, 1., -1.)
            dr = np.concatenate([np.stack([sg[:len(a)]*.7, np.full(len(a), -.55), np.full(len(a), -.35)], -1), np.stack([rng.normal(0, .10, len(b)), np.full(len(b), -1.), np.full(len(b), -.12)], -1)]); dr = dr-n[k]*(dr*n[k]).sum(1, keepdims=True); dr /= np.linalg.norm(dr, axis=1, keepdims=True); cc = np.broadcast_to(mc, (len(k), 3))*(1+.4*rng.random((len(k), 1))); wd = np.full(len(k), .016); lf = np.concatenate([np.full(len(a), .35), np.full(len(b), .10)])
        q = ln > .004; k = k[q]; u = rng.random(len(ln)); ins = np.concatenate([pts, n[_ := (t[:, 0] if w else np.concatenate([a, b]))], dr, np.stack([ln, wd, u, lf], -1), cc, d['bi'][_], d['bw'][_]], 1)[q].astype('f4'); s.nt = len(ins); tp = R.prog('tuft', S.TUFT_VS, S.TUFT_FS); s.tp = tp
        s.vt = c.vertex_array(tp, [(c.buffer(np.array([-1, 0, 1, 0, -1, .5, 1, .5, 0, 1], 'f4')), '2f', 'in_v'), (c.buffer(ins.tobytes()), '3f 3f 3f 4f 3f 4f 4f/i', 'i_pos', 'i_nrm', 'i_dir', 'i_par', 'i_col', 'i_bi', 'i_bw')])
    def shadow(s, B): s.R.setu(s.sp, uB=B, uShVP=s.R.U['uShVP']); s.vs.render(mgl.TRIANGLES)
    def draw(s, B, idn=1, blink=0.20, gaze=(0, 0), eye=1.0, fur=1.0, **kw):
        R = s.R; R.use(s.p, uB=B, uId=idn*16., uBlink=blink, uGaze=gaze, uEyeGlow=eye, **kw); s.va.render(mgl.TRIANGLES)
        if fur > 0: R.use(s.tp, uB=B, uId=idn*16., uFurK=fur, uTuftMat=1.0, **kw); s.vt.render(mgl.TRIANGLE_STRIP, instances=s.nt)

# ---------- поза ----------
def frame(a, b, side):
    y = norm(b-a); x = norm(side-y*(side@y)); return np.stack([x, y, np.cross(x, y)], -1)
def seg(a0, b0, a, b, s0, s1):
    Rm = frame(np.asarray(a, float), np.asarray(b, float), s1)@frame(np.asarray(a0, float), np.asarray(b0, float), s0).T; m = np.eye(4); m[:3, :3] = Rm; m[:3, 3] = a-Rm@np.asarray(a0, float); return m
def ik2(a, c, l1, l2, pole):
    d = c-a; L = np.linalg.norm(d); Lc = min(max(L, abs(l1-l2)+1e-3), (l1+l2)*0.999); u = d/(L+1e-9); x = (l1*l1-l2*l2+Lc*Lc)/(2*Lc); h = np.sqrt(max(l1*l1-x*x, 0)); p = norm(pole-u*(pole@u)); return a+u*x+p*h, a+u*Lc
def about(M, piv, R_): m = np.eye(4); m[:3, :3] = R_; piv = np.asarray(piv, float); m[:3, 3] = piv-R_@piv; return M@m
def ap(M, p): return M[:3, :3]@np.asarray(p, float)+M[:3, 3]

class Pose:
    """Параметры позы. Углы в радианах, добавляются к позе стойки."""
    def __init__(s, pos=(0, 0, 0), yaw=0.):
        s.pos = np.array(pos, float); s.yaw = yaw; s.pitch = 0.; s.h = 0.; s.roll = 0.; s.pel = [0., 0., 0.]; s.che = [0., 0., 0.]; s.dpel = v3(0, 0, 0); s.dche = v3(0, 0, 0); s.nk1 = [0., 0., 0.]; s.nk2 = [0., 0., 0.]; s.hd = [0., 0., 0.]; s.jaw = 0.; s.ear = [0., 0.]; s.tail = [[0., 0.], [0., 0.], [0., 0.]]; s.feet = {}; s.scap = {'L': (0., 0.), 'R': (0., 0.)}; s.pole = {}; s.breath = 0.
E3 = lambda a: ry(a[1])@rx(a[0])@rz(a[2])     # (pitch, yaw, roll); +pitch = вниз носом

def solve(rest, P):
    """Поза -> матрицы костей."""
    r = rest; B = np.tile(np.eye(4), (len(BONES), 1, 1)); ix = {b: i for i, b in enumerate(BONES)}
    root = trs(P.pos+v3(0, P.h, 0), ry(P.yaw)@rx(P.pitch)@rz(P.roll)); fw = ry(P.yaw)@v3(0, 0, 1); side = ry(P.yaw)@v3(1, 0, 0)
    c = root.copy(); c[:3, 3] += c[:3, :3]@(P.dche); chest = about(c, r['che'], E3(P.che)); q = root.copy(); q[:3, 3] += q[:3, :3]@(P.dpel); pel = about(q, r['pel'], E3(P.pel)); B[ix['chest']] = chest; B[ix['pelvis']] = pel
    a, b = ap(pel, r['spi']), ap(chest, r['che']); B[ix['spine']] = seg(r['spi'], r['che'], a, b, v3(1, 0, 0), norm(pel[:3, 0]+chest[:3, 0]))
    if P.breath: m = np.eye(4); k = P.breath; m[:3, :3] = np.diag([1+k, 1+k*.6, 1]); cc = v3(0, .74 if r is WOLF else 1.03, .1); m[:3, 3] = cc-m[:3, :3]@cc; B[ix['chest']] = chest@m
    n1 = about(chest, r['nk1'], E3(P.nk1)); n2 = about(n1, r['nk2'], E3(P.nk2)); hd = about(n2, r['hd'], E3(P.hd)); B[ix['neck1']], B[ix['neck2']], B[ix['head']] = n1, n2, hd; B[ix['jaw']] = about(hd, r['jaw'], rx(P.jaw))
    for sd, x in (('L', 1), ('R', -1)): e = r['ear']; B[ix['ear'+sd]] = about(hd, (e[0]*x, e[1], e[2]), rx(-P.ear[0 if x > 0 else 1])@rz(-x*P.ear[0 if x > 0 else 1]*.5))
    t = pel
    for i in range(3): t = about(t, r['tl'][i], ry(P.tail[i][1])@rx(P.tail[i][0])); B[ix[f'tail{i+1}']] = t
    for sd, x in (('L', 1), ('R', -1)):
        for pre, nm, par, key in (('F', ('hum', 'rad', 'mc', 'fp'), chest, 'F'), ('H', ('fem', 'tib', 'mt', 'hp'), pel, 'H')):
            J = [v3(j[0]*x, j[1], j[2]) for j in r[key]]; ft = P.feet[pre+sd]; up = v3(0, 1, 0); hip = ap(par, J[0])
            if pre == 'F': dz, dy = P.scap[sd]; hip = hip+fw*dz+up*dy; sc = par.copy(); sc[:3, 3] += fw*dz+up*dy; B[ix['scap'+sd]] = sc
            f = np.asarray(ft['p'], float); yaw = ft.get('yaw', P.yaw); Fy = ry(yaw); Rp = Fy@rx(ft.get('pitch', 0.)); toe = J[4]+v3(0, 0, .05 if r is WOLF else .02); base = f+Fy@(toe-J[4]); fet = base+Rp@(J[3]-toe)
            mt = Fy@rx(ft.get('lean', 0.))@(J[2]-J[3]); cp = fet+mt; l1, l2 = np.linalg.norm(J[1]-J[0]), np.linalg.norm(J[2]-J[1]); pole = P.pole.get(pre+sd, (-fw+.10*x*side if pre == 'F' else fw+.22*x*side+.1*up)); kn, cp2 = ik2(hip, cp, l1, l2, pole); fet = fet+(cp2-cp)*0.0; sv = side
            B[ix[nm[0]+sd]] = seg(J[0], J[1], hip, kn, v3(1, 0, 0), sv); B[ix[nm[1]+sd]] = seg(J[1], J[2], kn, cp2, v3(1, 0, 0), sv); B[ix[nm[2]+sd]] = seg(J[2], J[3], cp2, fet, v3(1, 0, 0), sv); m = np.eye(4); m[:3, :3] = Rp; m[:3, 3] = fet-Rp@J[3]; B[ix[nm[3]+sd]] = m
    return B

class Path:
    """Путь по земле: сплайн через точки (x,z), параметр — расстояние."""
    def __init__(s, pts, n=600):
        pts = np.array(pts, float); u = np.linspace(0, len(pts)-1, n); from scipy.interpolate import CubicSpline
        q = CubicSpline(np.arange(len(pts)), pts)(u) if len(pts) > 2 else pts[0]+(pts[1]-pts[0])*(u/(len(pts)-1))[:, None]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; s.q, s.L, s.len = q, L, L[-1]
    def __call__(s, d):
        if d < 0: h = s.yaw(0); return s.q[0]+d*v3(np.sin(h), np.cos(h))
        if d > s.len: h = s.yaw(s.len); return s.q[-1]+(d-s.len)*v3(np.sin(h), np.cos(h))
        return np.array([np.interp(d, s.L, s.q[:, 0]), np.interp(d, s.L, s.q[:, 1])])
    def yaw(s, d): d = clamp(d, 1e-3, s.len-1e-3); a = np.array([np.interp(d-.15, s.L, s.q[:, i]) for i in (0, 1)]); b = np.array([np.interp(d+.15, s.L, s.q[:, i]) for i in (0, 1)]); v = b-a; return np.arctan2(v[0], v[1])

class Walker:
    """Планировщик шагов: каждая постановка лапы — фиксированная точка мира на всю фазу опоры."""
    def __init__(s, rest, path, ground, stride=None, duty=None, ph=None, s_end=None, lift=None, wid=.72, seed=0):
        s.r, s.path, s.g = rest, path, ground; s.stride = stride or rest['stride']; s.duty = duty or rest['duty']; s.ph = ph or rest['ph']; s.end = s_end if s_end is not None else 1e9; s.lift = lift or rest['lift']; s.wid = wid; s.mem = {}
    def plant(s, f, n):
        k = (f, n)
        if k not in s.mem:
            J = s.r[f[0]][4]; off = J[2]+(-.02 if f[0] == 'F' else .03)*0; x = J[0]*s.wid*(1 if f[1] == 'L' else -1); sm = min((n+s.ph[f]+s.duty/2)*s.stride, s.end); a = s.path(sm+off); y = s.path.yaw(sm+off); p = np.array([a[0]+x*np.cos(y), 0, a[1]-x*np.sin(y)]); p[1] = s.g(p[0], p[2]); s.mem[k] = (p, y)
        return s.mem[k]
    def foot(s, f, d, settle=0.):
        """-> точка, yaw, u (−1 опора, 0..1 перенос), доля опоры"""
        c = d/s.stride-s.ph[f]; n = int(np.floor(c)); u = c-n
        if u < s.duty: p, y = s.plant(f, n); return p.copy(), y, -1., u/s.duty
        w = (u-s.duty)/(1-s.duty); w = w+(1-w)*settle; (a, ya), (b, yb) = s.plant(f, n), s.plant(f, n+1); e = w*w*(3-2*w)*.75+.25*w; p = a+(b-a)*e; L = s.lift[0 if f[0] == 'F' else 1]*min(1, np.linalg.norm(b-a)/.3); p[1] = lerp(a[1], b[1], e)+L*np.sin(np.pi*w**.8)**1.1; return p, ya+np.angle(np.exp(1j*(yb-ya)))*e, w, 1.
    def pose(s, d, t=0., settle=0., amp=1.0, gallop=0.):
        r = s.r; w = r is WOLF; P = Pose(); a = s.path(d); y0 = s.path.yaw(d); P.yaw = y0; P.pos = v3(a[0], 0, a[1]); fz, hz = r['F'][4][2], r['H'][4][2]; q1, q2 = s.path(d+fz), s.path(d+hz); g1, g2 = s.g(q1[0], q1[1]), s.g(q2[0], q2[1]); yw = lambda k: np.angle(np.exp(1j*(s.path.yaw(d+k)-y0)))
        P.pos[1] = lerp(g2, g1, -hz/(fz-hz)); P.pitch = -np.arctan2(g1-g2, fz-hz)*.85; ph = d/s.stride*2*np.pi; m = amp*(1-settle); fr = (s.ph['FL']+s.duty/2)*2*np.pi; hr = (s.ph['HL']+s.duty/2)*2*np.pi; bob = r['bob']
        P.dche = v3(.010*np.cos(ph-fr)*m, bob*np.cos(2*(ph-fr))*m, 0); P.dpel = v3(.012*np.cos(ph-hr)*m, bob*.9*np.cos(2*(ph-hr))*m, 0)
        P.che = [0., yw(fz)*.8+.035*np.sin(ph-fr)*m, .035*np.cos(ph-fr)*m]; P.pel = [0., yw(hz)*.8+.05*np.sin(ph-hr)*m, -.055*np.cos(ph-hr)*m]; P.nk1 = [0., -.02*np.sin(ph-fr)*m+yw(fz+.4)*.3, 0.]; P.nk2 = [.02*np.cos(2*(ph-fr)+.6)*m, 0., 0.]; P.hd = [-.03*np.cos(2*(ph-fr)+.4)*m, -.02*np.sin(ph-fr)*m, 0.]
        P.tail = [[.05, .06*np.sin(ph-hr-.5)*m], [.02, .09*np.sin(ph-hr-1.2)*m], [-.04, .11*np.sin(ph-hr-1.9)*m]]; P.breath = .012*np.sin(t*2*np.pi*.45)
        if gallop:
            G = gallop; P.pitch += .085*np.sin(ph+.4)*G; P.h += .05*np.sin(ph-1.0)*G; P.che[0] += .07*np.sin(ph+.9)*G; P.pel[0] += -.13*np.sin(ph+.9)*G; P.nk1[0] += .10*np.sin(ph+2.2)*G+.22*G; P.nk2[0] += .05*np.sin(ph+2.0)*G; P.hd[0] += -.25*G; P.tail = [[-.55*G, .05*np.sin(ph)], [-.25*G+.12*np.sin(ph), 0.], [.10*np.sin(ph-1), 0.]]
        k = 1. if w else 1.
        for f in ('FL', 'FR', 'HL', 'HR'):
            p, yy, u, st = s.foot(f, d, settle); J = r[f[0]]; hipz = J[0][2]-J[4][2]; b = s.path(d+J[0][2]); along = (b[0]-p[0])*np.sin(y0)+(b[1]-p[2])*np.cos(y0)-hipz*0; ang = np.arctan2(along-hipz, J[0][1]); F = f[0] == 'F'
            if u < 0:
                lean = ang*(.75 if F else .95); pit = 0.
                if st > .80: q = (st-.80)/.20*m if m else 0; q *= q; pit = q*(.45 if F else .55); lean += q*(.10 if F else .25)
            else: a0 = (.55 if F else .70)*k; q = np.sin(np.pi*min(1, u*1.12)**.75) if u < .9 else 0; e0 = lerp(.40, -.22 if F else -.28, u*u*(3-2*u)); lean = e0+q*(1.05 if F else .55)*(1+.4*gallop); pit = lerp(.45, -.12, u)+q*(1.0 if F else .55)*(1+.3*gallop); lean *= (1-settle); pit *= (1-settle)
            P.feet[f] = dict(p=p, yaw=yy, lean=lean, pitch=pit, u=u)
            if F: P.scap[f[1]] = (clamp(-along*.13, -.05, .05)*m*(1 if w else 1.3), (.016*np.cos(np.pi*(st-.5)) if u < 0 else -.010*np.sin(np.pi*u))*m*(1 if w else 1.5))
        return P

def head_look(P, target, amt=1., rest=WOLF, lim=1.2):
    """Повернуть шею и голову к точке мира."""
    d = np.asarray(target, float)-(P.pos+ry(P.yaw)@v3(0, rest['hd'][1]+P.h, rest['hd'][2])); d = ry(-P.yaw)@d; yaw = clamp(np.arctan2(d[0], d[2]), -lim*1.6, lim*1.6)*amt; pit = clamp(-np.arctan2(d[1], np.hypot(d[0], d[2])), -.8, 1.0)*amt
    P.nk1[1] += yaw*.32; P.nk2[1] += yaw*.33; P.hd[1] += yaw*.35; P.hd[0] += pit*.7; P.nk2[0] += pit*.2; P.hd[2] += -yaw*.10; return P
