"""Люди: параметрическая фигура в степной одежде, скелет, походка, аналитическое лицо."""
import os, hashlib, numpy as np, moderngl as mgl
from . import shaders as S
from .sdf import Model
from .noise import fbm
from .mathx import *
from .world import sstep, CACHE, save_npz
from .quadruped import seg, ik2, about, ap, E3, Path

BONES = ['hips', 'spine', 'chest', 'neck', 'head']+[b+s for s in 'LR' for b in ('ua', 'fa', 'hd', 'th', 'sh', 'ft')]
MATS = dict(skin=1, coat=2, belt=3, pants=4, boot=5, trim=6, hat=7, hair=8, fur=9)
def skel(H=1.74, legs=1.0, sh=1.0):
    k = H/1.74; j = dict(hips=(0, .94, 0), spine=(0, 1.04, 0), chest=(0, 1.16, 0), neck=(0, 1.42, -.012), head=(0, 1.50, .004), sho=(.158*sh, 1.350, -.008), elb=(.232, 1.090, -.018), wri=(.292, .850, .028), hnd=(.312, .755, .052), hip=(.092, .905, 0), kne=(.098, .495, .018), ank=(.098, .085, -.018), toe=(.106, .02, .125))
    o = {}
    for n, p in j.items():
        x, y, z = p; y = y*legs if y < .94 else .94*legs+(y-.94)*(1.74-.94*legs)/(.80); o[n] = np.array([x, y, z])*k
    return o

DEF = dict(H=1.74, legs=1.0, head=.118, build=1.0, sh=1.0, coat=(.45, .33, .20), trim=(.25, .15, .10), belt=(.55, .10, .07), pants=(.28, .23, .19), boot=(.20, .13, .09), skin=(.62, .40, .275), hair=(.07, .055, .05), hat=None, hatc=(.35, .22, .14), furc=(.52, .44, .36), collar=False, style='short', beard=0., stache=0., hem=.56, vest=False, eye=.0, seed=1, cape=False)

class Human:
    def __init__(s, R, res=.0085, **kw):
        s.R = R; s.c = c = {**DEF, **kw}; s.j = j = skel(c['H'], c['legs'], c['sh']); k = c['H']/1.74; b = c['build']; hs = c['head']; res = res*max(.75, k); s.k = k
        key = hashlib.md5(repr((sorted((a, d) for a, d in c.items() if a not in ('coat', 'trim', 'belt', 'pants', 'boot', 'skin', 'hair', 'hatc', 'furc', 'seed')), res, 14)).encode()).hexdigest()[:12]; f = os.path.join(CACHE, f'hu_{key}.npz')
        hc = j['head']+np.array([0, .92*hs, .012]); s.hc = hc
        if os.path.exists(f): d = dict(np.load(f)); s.names = {int(a): e for a, e in zip(d['gk'], d['gn'])}
        else:
            m = Model(BONES); s.build(m, j, k, b, hs, hc); d = m.mesh(res, kg=.003*k, wk=.024*k, wmask=s.wm, pad=.04, seams=True); s.names = m.names(); save_npz(f, **d, gk=list(s.names), gn=list(s.names.values()))
        v, n, g = d['v'].astype(float), d['n'].astype(float), d['g']; col = np.zeros((len(v), 3)); mat = np.zeros(len(v), 'f4'); pal = dict(skin=c['skin'], coat=c['coat'], belt=c['belt'], pants=c['pants'], boot=c['boot'], trim=c['trim'], hat=c['hatc'], hair=c['hair'], fur=c['furc'])
        for i, nm in s.names.items(): q = g == i; col[q] = pal[nm]; mat[q] = MATS[nm]
        nz = fbm(v[:, 0]*14+v[:, 2]*9, v[:, 1]*11, 3, seed=c['seed']); q = mat != 1; col[q] *= (1+.16*nz[q])[:, None]
        cx = R.ctx; p = R.prog('human', S.CHAR_VS, S.swap(S.CHAR_FS, ('floor(col.w+0.5)', 'floor(mat_+0.5)'), ('oa=vec4(n,uId+m)', 'oa=vec4(dot(nln,nln)>0.0?normalize(nln):n,uId+m)'), ('//FACE//', FACE), ('//SURF//', SURF))); sp = R.prog('shch', S.SH_CHAR_VS, S.SH_FS); s.p, s.sp = p, sp
        vb = cx.buffer(np.concatenate([v, n, col, mat[:, None], d['bi'], d['bw']], 1).astype('f4').tobytes()); ib = cx.buffer(d['f'].tobytes())
        s.va = cx.vertex_array(p, [(vb, '3f 3f 4f 4f 4f', 'in_pos', 'in_nrm', 'in_col', 'in_bi', 'in_bw')], ib); s.vs = cx.vertex_array(sp, [(vb, '3f 12x 16x 4f 4f', 'in_pos', 'in_bi', 'in_bw')], ib)
        o = int(d['n0']); s.cpu = (v[:o], d['bi'][:o].astype(int), d['bw'][:o]); s.tufts(v[:o], n[:o], g[:o], d); s.fu = dict(uHead=(*hc, hs), uBS=k, uHem=c['hem']*c['legs']*k, uWaist=j['spine'][1], uNeckY=j['neck'][1], uTrimC=c['trim'], uVest=float(c['vest']), uOld=c['eye'], uBeard=(abs(c['beard']), c['stache'], 0.), uColl=(1.395*k, 0. if c['collar'] else .078*k*b+.012*k))
    def wm(s, v, g, m):
        W = np.ones((len(v), len(m.bones)), 'f4')
        for b, i in m.ix.items():
            if b[-1] in 'LR' and b[:2] in ('th', 'sh', 'ft'): W[:, i] = sstep(-.035*s.k, .035*s.k, v[:, 0]*(1 if b[-1] == 'L' else -1))
            if b == 'head': W[:, i] = v[:, 1] > s.j['neck'][1]
        ih = m.ix['head']; q = v[:, 1] > s.hc[1]-.55*s.c['head']; W[q] = 0; W[q, ih] = 1; return W
    def build(s, m, j, k, b, hs, hc):
        c = s.c; C, E = m.cap, m.ell; r = lambda x: x*k*b; y = lambda a: a*k; u = lambda *a: tuple(hc+np.array(a)*hs)
        # голова
        E('head', u(0, .22, -.06), (.74*hs, .80*hs, .86*hs), k=.02, grp='skin'); E('head', u(0, -.28, .16), (.60*hs, .66*hs, .64*hs), k=.25*hs, grp='skin'); C('head', u(0, -.58, .26), u(0, -.70, .44), .34*hs, .22*hs, .22*hs, 'skin'); C('head', u(0, -.02, .72), u(0, -.36, .86), .055*hs, .095*hs, .14*hs, 'skin')
        for x in (1, -1): E('head', u(.735*x, -.10, -.06), (.075*hs, .21*hs, .13*hs), k=.05*hs, grp='skin'); E('head', u(.36*x, -.27, .50), (.20*hs, .16*hs, .20*hs), k=.2*hs, grp='skin')
        C('neck', tuple(j['neck']-[0, .05*k, 0]), u(0, -.45, -.12), r(.056), r(.052), .02, 'skin')
        # торс и кафтан
        E('chest', (0, y(1.275), 0), (r(.152)*c['sh'], y(.150), r(.110)), k=.08*k, grp='coat'); E('spine', (0, y(1.09), .002), (r(.138), y(.13), r(.108)), k=.08*k, grp='coat'); E('hips', (0, y(.95), 0), (r(.158), y(.12), r(.128)), k=.08*k, grp='coat')
        hem = c['hem']*c['legs']*k
        for x, sd in ((1, 'L'), (-1, 'R')):
            q = lambda p: (p[0]*x, p[1], p[2]); hp, kn, an, to = j['hip'], j['kne'], j['ank'], j['toe']
            C('th'+sd, (x*r(.060), hp[1]+.02*k, 0), (x*r(.100), hem-.02*k, .010*k), r(.112), r(.172), .12*k, 'coat', sc=(1, 1, .90)); C('chest', (x*.03*k, y(1.405), -.01*k), q(j['sho']), r(.050), r(.052), .06*k, 'coat'); C('ua'+sd, q(j['sho']), q(j['elb']), r(.063), r(.055), .05*k, 'coat'); C('fa'+sd, q(j['elb']), q(j['wri']+[0, .012*k, 0]), r(.054), r(.047), .02*k, 'coat')
            C('fa'+sd, q(lerp(j['elb'], j['wri'], .86)), q(j['wri']), r(.051), r(.051), 0, 'trim'); d = norm(j['hnd']-j['wri']); C('hd'+sd, q(j['wri']), q(j['wri']+d*.062*k), .030*k, .036*k, .015, 'skin', sc=(.8, 1, 1)); C('hd'+sd, q(j['wri']+d*.06*k), q(j['wri']+d*.115*k+[0, 0, .012*k]), .033*k, .024*k, .015, 'skin', sc=(.75, 1, 1)); C('hd'+sd, q(j['wri']+d*.03*k+[0, 0, .022*k]), q(j['wri']+d*.075*k+[0, 0, .045*k]), .013*k, .011*k, .01, 'skin')
            C('th'+sd, q(hp), q(kn), r(.082), r(.062), .03, 'pants'); C('sh'+sd, q(kn), q(lerp(kn, an, .5)), r(.062), r(.056), .03, 'pants'); C('sh'+sd, q(lerp(kn, an, .22)), q(an), r(.058), r(.044), .03, 'boot'); C('ft'+sd, q(an+[0, -.030*k, .0]), q(to+[0, .022*k, -.03*k]), .043*k, .036*k, .03*k, 'boot'); C('ft'+sd, q(to+[0, .022*k, -.03*k]), q(to+[0, .030*k, .035*k]), .040*k, .020*k, .02*k, 'boot'); C('sh'+sd, q(lerp(kn, an, .20)), q(lerp(kn, an, .26)), r(.068), r(.066), 0, 'trim')
        E('spine', (0, j['spine'][1], .002), (r(.166), .036*k, r(.138)), k=0, grp='belt'); m.under(hem, 'coat')
        if c['collar']: E('chest', (0, y(1.405), .005), (r(.115), .050*k, r(.098)), k=0, grp='fur')
        else: C('chest', (0, y(1.395), 0), (0, y(1.428), -.004*k), r(.078), r(.066), 0, 'trim')
        if c['hat'] == 'fur': E('head', u(0, .62, -.08), (.80*hs, .62*hs, .90*hs), k=.02, grp='hat'); E('head', u(0, .42, -.06), (.92*hs, .24*hs, 1.02*hs), k=0, grp='fur')
        elif c['hat'] == 'felt': C('head', u(0, .50, -.10), u(0, 1.55, -.22), .80*hs, .16*hs, .1*hs, 'hat'); E('head', u(0, .40, -.07), (.86*hs, .13*hs, .96*hs), k=0, grp='trim')
        elif c['hat'] == 'band': E('head', u(0, .42, -.05), (.79*hs, .10*hs, .90*hs), k=0, grp='belt')
        if c['hat'] != 'felt' or 1:
            E('head', u(0, .27, -.10), (.80*hs, .82*hs, .90*hs), k=.02, grp='hair'); E('head', u(0, -.30, -.30), (.70*hs, .55*hs, .62*hs), k=.2*hs, grp='hair') if c['style'] in ('long', 'braids', 'woman') else None
            E('head', u(0, -.22, .62), (.60*hs, .72*hs, .72*hs), k=.02, grp='hair', cut=True)
        if c['style'] in ('braids', 'woman'):
            for x in (1, -1):
                P0 = np.array(u(.62*x, -.25, -.15)); P1 = np.array([.105*k*x, y(1.40), .055*k]); L = .22 if c['style'] == 'braids' else .34
                m.cap('neck', tuple(P0), tuple(P1), .16*hs, .15*hs, .02, 'hair'); m.cap('chest', tuple(P1), (.112*k*x, y(1.40-L), r(.118)), .15*hs, .10*hs, .02, 'hair')
        if c['style'] == 'top': E('head', u(0, 1.08, -.30), (.24*hs, .26*hs, .24*hs), k=.08*hs, grp='hair')
    def tufts(s, v, n, g, d):
        c = s.c; R = s.R; rng = np.random.default_rng(c['seed']+50); hs = c['head']; U = (v-s.hc)/hs; nm = {b: a for a, b in s.names.items()}; out = []
        def add(q, cnt, ln, dr, col, w, lift, jit=.18):
            i = np.where(q)[0]
            if len(i) == 0: return
            i = rng.choice(i, cnt); D = dr(U[i], n[i])+rng.normal(0, jit, (cnt, 3)); D = D-n[i]*(D*n[i]).sum(1, keepdims=True)*.85; D /= np.linalg.norm(D, axis=1, keepdims=True)+1e-6; L = ln(U[i])*hs*(.7+.6*rng.random(cnt)); C = np.asarray(col)*(.85+.5*rng.random((cnt, 1)))
            out.append(np.concatenate([v[i]-n[i]*.004, n[i], D, np.stack([L, np.full(cnt, w*hs), rng.random(cnt), np.full(cnt, lift)], -1), C, d['bi'][i], d['bw'][i]], 1))
        hr = g == nm.get('hair', -9); st = c['style']; cov = U[:, 1] < (.35 if c['hat'] in ('fur', 'felt') else 9)
        flow = lambda u, m_: np.stack([np.sign(u[:, 0]+1e-6)*(.55+.5*np.abs(u[:, 0])), -.9-.6*(u[:, 1] < .3), np.where(u[:, 2] > .25, .35, -.75)], -1)
        hq = hr & cov & (U[:, 1] > -.95) & (np.abs(U[:, 0]) < .95)
        if st == 'short': add(hq, 420, lambda u: .42+.25*(u[:, 1] < .3), flow, c['hair'], .115, .42, .35)
        elif st == 'long': add(hq & (c.get('bangs', True) | (U[:, 2] < .30+.35*np.abs(U[:, 0]))), 460, lambda u: .70+.80*(u[:, 1] < .5)*(u[:, 2] < .35)-.25*(u[:, 2] > .4), flow, c['hair'], .125, .22, .20)
        elif st == 'wild': add(hq & (c.get('bangs', True) | (U[:, 2] < .30+.35*np.abs(U[:, 0]))), 480, lambda u: .70+.5*(u[:, 1] < .4), flow, c['hair'], .13, .55, .45)
        elif st in ('braids', 'woman', 'top'): add(hq, 300, lambda u: .40+0*u[:, 0], lambda u, m_: np.stack([np.sign(u[:, 0]+1e-6)*.9, -.4+0*u[:, 0], -.8+0*u[:, 0]], -1), c['hair'], .10, .10, .08)
        sk = (g == nm['skin']) & (n[:, 2] > -.2); hc_ = np.asarray(c['hair']) if c['beard'] >= 0 else np.array([.62, .60, .58])
        if abs(c['beard']) >= .12: bl = abs(c['beard']); add(sk & (U[:, 1] < -.52) & (U[:, 1] > -1.05) & (U[:, 2] > -.05) & ~((U[:, 1] > -.66) & (np.abs(U[:, 0]) < .22) & (U[:, 2] > .5)), 300, lambda u: bl*(.6+.6*(np.abs(u[:, 0]) < .3)), lambda u, m_: np.stack([u[:, 0]*.3, -1+0*u[:, 0], .25+0*u[:, 0]], -1), hc_, .085, .25, .10)
        if c['stache'] >= .3: add(sk & (np.abs(U[:, 1]+.47) < .045) & (np.abs(U[:, 0]) < .24) & (U[:, 2] > .5), 70, lambda u: c['stache']*(.7+0*u[:, 0]), lambda u, m_: np.stack([np.sign(u[:, 0])*1.0, -.55+0*u[:, 0], .0*u[:, 0]], -1), hc_, .055, .18, .06)
        if 'fur' in nm: add(g == nm['fur'], 900, lambda u: .26+0*u[:, 0], lambda u, m_: np.stack([u[:, 0]*.3, -.6+0*u[:, 0], 0*u[:, 0]], -1), c['furc'], .075, .8, .5)
        s.nt = 0
        if out:
            a = np.concatenate(out).astype('f4'); s.nt = len(a); tp = R.prog('tuft', S.TUFT_VS, S.TUFT_FS); s.tp = tp
            s.vt = R.ctx.vertex_array(tp, [(R.ctx.buffer(np.array([-1, 0, 1, 0, -1, .5, 1, .5, 0, 1], 'f4')), '2f', 'in_v'), (R.ctx.buffer(a.tobytes()), '3f 3f 3f 4f 3f 4f 4f/i', 'i_pos', 'i_nrm', 'i_dir', 'i_par', 'i_col', 'i_bi', 'i_bw')])
    def points(s, B):
        """Вершины тела в позе B (мировые координаты) — чтобы укрыть спящего тканью или шкурой."""
        v, bi, bw = s.cpu; h = np.concatenate([v, np.ones((len(v), 1))], 1); return np.einsum('vk,vkij,vj->vi', bw, np.asarray(B)[bi], h)[:, :3]
    def shadow(s, B): s.R.setu(s.sp, uB=B, uShVP=s.R.U['uShVP']); s.vs.render(mgl.TRIANGLES)
    def draw(s, B, idn=2, eye=(1., 0., 0., 1.), brow=(0., 0., 1.), mouth=(0., 0., 1.), **kw):
        """eye: открытость, взгляд x, y, размер; brow: наклон, высота, толщина; mouth: улыбка, открытость, ширина"""
        R = s.R; R.use(s.p, uB=B, uId=idn*16., uEye=eye, uBrow=brow, uMouthP=mouth, uHairC=s.c['hair'], **s.fu, **kw); s.va.render(mgl.TRIANGLES)
        if s.nt: R.use(s.tp, uB=B, uId=idn*16., uFurK=1., uTuftMat=8., uGrav=.45, **kw); s.vt.render(mgl.TRIANGLE_STRIP, instances=s.nt)

FACE = """uniform vec4 uHead; uniform vec4 uEye; uniform vec3 uBrow; uniform vec3 uMouthP; uniform vec3 uHairC; uniform float uBS; uniform float uHem; uniform float uWaist; uniform float uNeckY; uniform vec3 uTrimC; uniform float uVest; uniform float uOld; uniform vec3 uBeard; uniform vec2 uColl;
float ln(vec2 p, vec2 a, vec2 b){ vec2 d=b-a; float t=clamp(dot(p-a,d)/dot(d,d),0.0,1.0); return length(p-a-d*t); }"""
SURF = """
  if(m==1.0 && rp.y>uHead.y-1.3*uHead.w){ vec3 h=(rp-uHead.xyz)/uHead.w; float px=fwidth(h.y)+1e-4; float sg=sign(h.x); float ax=abs(h.x);
    float front=smoothstep(0.05,0.30,rn.z)*step(0.0,h.z);
    alb=mix(alb,alb*vec3(1.05,0.80,0.76),front*0.55*smoothstep(0.24,0.05,length((h.xy-vec2(sg*0.36,-0.33))*vec2(0.9,1.3))));
    float S=uEye.w; vec2 e=vec2(ax-0.305,h.y+0.065)/S; float w=0.185; float t=clamp(e.x/w,-1.0,1.0); float open=uEye.x;
    float cu=sqrt(max(0.0,1.0-t*t)); float upl=(0.098*pow(cu,0.85)+0.018*t)*open-0.012*(1.0-open)*cu, lol=-(0.062*cu)*max(open,0.12)-0.030*(1.0-open)*cu+0.010*t;
    float inx=smoothstep(w+px,w-px,abs(e.x)); float ins=inx*smoothstep(-px,px,upl-e.y)*smoothstep(-px,px,e.y-lol)*step(0.10,open);
    vec2 g=vec2(e.x*sg-uEye.y*0.07, e.y-0.012-uEye.z*0.04); float r=length(g*vec2(1.0,0.94)); vec3 ey=vec3(0.90,0.88,0.84)*(0.72+0.28*smoothstep(0.09,0.02,e.y)); 
    vec3 ir=mix(vec3(0.30,0.17,0.09),vec3(0.10,0.055,0.04),smoothstep(-0.05,0.05,g.y)); ir=mix(ir,vec3(0.02),smoothstep(0.044+px,0.044-px,r)); ey=mix(ey,ir,smoothstep(0.092+px,0.092-px,r)); float hl=smoothstep(0.024+px,0.024-px,length(g-vec2(0.034,0.036)));
    alb=mix(alb,ey,front*ins); emi+=vec3(0.75)*hl*front*ins*uLit;
    float lash=smoothstep(0.026+px,0.012,abs(e.y-upl-0.006)-0.010*(0.5+0.5*t))*smoothstep(w+0.045,w,abs(e.x)); float lo=smoothstep(0.010+px,0.003,abs(e.y-lol))*smoothstep(w,w*0.6,abs(e.x-0.03))*0.55; float fold=smoothstep(0.009+px,0.002,abs(e.y-upl-0.052))*smoothstep(w*0.9,w*0.5,abs(e.x))*0.35*open;
    alb=mix(alb,vec3(0.055,0.035,0.035),front*max(lash,max(lo,fold)*0.8));
    vec2 b=vec2(ax-0.30,h.y-0.175-uBrow.y*0.06); float bt=clamp(b.x/0.22,-1.0,1.0); float by=0.035*(1.0-bt*bt)-uBrow.x*0.10*bt*-1.0; float bw=0.030*uBrow.z*(1.0-0.55*smoothstep(-0.2,1.0,bt)); alb=mix(alb,uHairC*1.1,front*smoothstep(bw+px,bw-px*0.5,abs(b.y-by))*smoothstep(0.24,0.20,abs(b.x))*0.92);
    float no=smoothstep(0.016+px,0.006,ln(vec2(ax,h.y),vec2(0.045,-0.405),vec2(0.085,-0.395)))*0.75; no=max(no,smoothstep(0.012+px,0.002,ln(vec2(h.x,h.y),vec2(0.075,-0.14),vec2(0.105,-0.33)))*0.22);
    float mw=0.165*uMouthP.z; float mt=clamp(h.x/mw,-1.0,1.0); float my=-0.575+uMouthP.x*0.045*(mt*mt); float mo=uMouthP.y*0.05*(1.0-mt*mt); float ml=smoothstep(0.013+px,0.004,abs(h.y-my)-mo)*smoothstep(mw+0.02,mw-0.02,abs(h.x)); float lip=smoothstep(0.012+px,0.003,abs(h.y-my+0.085+mo))*smoothstep(0.07,0.03,abs(h.x))*0.35;
    alb=mix(alb,vec3(0.24,0.10,0.09),front*max(ml*0.9,max(no,lip)));
    if(uOld>0.0){ float wr=smoothstep(0.012+px,0.003,ln(vec2(ax,h.y),vec2(0.17,-0.38),vec2(0.27,-0.60))); wr=max(wr,smoothstep(0.010+px,0.002,abs(h.y-0.36-0.02*sin(h.x*9.0)))*smoothstep(0.35,0.15,ax)); wr=max(wr,smoothstep(0.010+px,0.002,ln(vec2(ax,h.y),vec2(0.17,-0.19),vec2(0.40,-0.21)))); alb=mix(alb,alb*0.62,front*wr*uOld); }
    float hn=texture(uNoise,vec2(atan(h.x,h.y+0.3)*0.9,0.3)).r-0.5; float side=step(-0.12,h.z);                       // нарисованная основа бороды и усов: пряди растут поверх неё
    float sb=step(uBeard.x,0.12); float lim=-0.735-0.055*sb+(0.70-0.12*sb)*smoothstep(0.10+0.10*sb,0.66,ax)+0.05*hn; float bm=smoothstep(lim+0.020,lim-0.020,h.y)*side*step(mix(-1.02,-0.90+0.35*ax*ax,sb),h.y)*step(0.001,uBeard.x);
    float ms=-0.462-0.55*ax*ax-0.10*ax; float mt2=0.018+0.055*min(uBeard.y,0.4); float mu=smoothstep(mt2+px,mt2-px*2.0,abs(h.y-ms)+0.10*ax)*smoothstep(0.012,0.022,ax)*smoothstep(0.27,0.24,ax)*front*step(0.001,uBeard.y); float lk=smoothstep(0.018+px,0.004,ln(vec2(ax,h.y),vec2(0.235,-0.52),vec2(0.27,-0.66)))*step(0.12,uBeard.x)*front;
    alb=mix(alb,uHairC*(0.95+0.5*hn),max(bm,max(mu,lk))*0.94);
    ao=mix(1.0,0.72,smoothstep(-0.72,-1.0,h.y));
    float he=length((h-vec3(0.0,-0.22,0.62))/vec3(0.60,0.72,0.72)); if(h.y>-0.35 && he>0.905+0.05*hn){ alb=uHairC*(0.92+0.5*hn); m=8.0; emi=vec3(0.0); nln=h; n=normalize(normalize(uCam-wp)+vec3(0.0,0.35,0.0)+0.35*n); }   // ровная линия роста волос
  } else if(m==2.0){ float K=uBS; float y0=uNeckY-0.02*K; bool cl=uColl.y>0.0 && length(rp-vec3(0.0,uColl.x,0.0))<uColl.y;
    float fold=texture(uNoise,vec2(rp.x*2.2/K+rp.z*1.4/K,rp.y*0.55/K)).r; alb*=0.86+0.30*smoothstep(0.42,0.58,fold); 
    if(abs(rp.x)<0.21*K){ float lx=rp.x-mix(-0.02*K,0.13*K,clamp((y0-rp.y)/(y0-uWaist),0.0,1.0)); float fr=step(0.02*K,rp.z); float bnd=smoothstep(0.019*K,0.016*K,abs(lx))*fr*step(uWaist,rp.y); float sk=rp.y<uWaist?smoothstep(0.013*K,0.010*K,abs(rp.x-0.13*K))*fr:0.0; float hm=smoothstep(uHem+0.012*K,uHem+0.004*K,rp.y); alb=mix(alb,uTrimC,max(bnd,sk)); 
      float hb=smoothstep(uHem-0.045*K,uHem-0.050*K,rp.y); alb=mix(alb,uTrimC,hb); ao*=mix(0.70,1.0,smoothstep(uWaist-0.10*K,uWaist-0.04*K,rp.y)*0.0+1.0); }
    if(cl){ alb=uTrimC; m=6.0; nln=vec3(rp.x,0.25*uBS,rp.z); n=normalize(normalize(uCam-wp)+vec3(0.0,0.35,0.0)+0.35*n); }
  } else if(m==6.0 && uColl.y>0.0 && length(rp-vec3(0.0,uColl.x,0.0))<uColl.y*1.25){ alb=uTrimC; nln=vec3(rp.x,0.25*uBS,rp.z); n=normalize(normalize(uCam-wp)+vec3(0.0,0.35,0.0)+0.35*n);
  } else if(m==8.0 && rp.y>uHead.y-0.75*uHead.w){ vec3 h=(rp-uHead.xyz)/uHead.w; float hn=texture(uNoise,vec2(atan(h.x,h.y+0.3)*0.9,0.3)).r-0.5; alb=uHairC*(0.95+0.5*hn); nln=h; if(length((h-vec3(0.0,-0.22,0.62))/vec3(0.60,0.72,0.72))<1.16 && h.y>-0.35) n=normalize(normalize(uCam-wp)+vec3(0.0,0.35,0.0)+0.35*n);
  } else if(m==3.0){ alb*=0.82+0.36*step(0.5,fract(rp.y*60.0/uBS+rp.x*4.0)); }
"""

class HPose:
    def __init__(s, pos=(0, 0, 0), yaw=0.):
        s.pos = np.array(pos, float); s.yaw = yaw; s.R = None; s.h = 0.; s.hips = [0., 0., 0.]; s.dh = v3(0, 0, 0); s.spine = [0., 0., 0.]; s.chest = [0., 0., 0.]; s.neck = [0., 0., 0.]; s.head = [0., 0., 0.]
        s.arm = {'L': [.08, .10, .25], 'R': [.08, .10, .25]}   # вперёд, в сторону, сгиб локтя
        s.hand = {}; s.feet = {}; s.local = {}; s.pole = {}; s.tw = {'L': 0., 'R': 0.}

def solve(j, P):
    B = np.tile(np.eye(4), (len(BONES), 1, 1)); ix = {b: i for i, b in enumerate(BONES)}; Rb = ry(P.yaw)@(P.R if P.R is not None else np.eye(3)); base = trs(P.pos, Rb)
    if P.R is not None: base = base  # поза задана в собственной системе
    M = base.copy(); M[:3, 3] += Rb@(P.dh+v3(0, P.h, 0)); hips = about(M, j['hips'], E3(P.hips)); sp = about(hips, j['spine'], E3(P.spine)); ch = about(sp, j['chest'], E3(P.chest)); nk = about(ch, j['neck'], E3(P.neck)); hd = about(nk, j['head'], E3(P.head))
    for b, m in zip(BONES[:5], (hips, sp, ch, nk, hd)): B[ix[b]] = m
    fw = Rb@v3(0, 0, 1); sd_ = Rb@v3(1, 0, 0); Rc = ch[:3, :3]
    for sd, x in (('L', 1), ('R', -1)):
        q = lambda n: v3(j[n][0]*x, j[n][1], j[n][2]); S_, E_, W_, H_ = q('sho'), q('elb'), q('wri'), q('hnd'); l1, l2 = np.linalg.norm(E_-S_), np.linalg.norm(W_-E_); a = ap(ch, S_)
        if sd in P.hand:
            t = np.asarray(P.hand[sd], float); pl = P.pole.get('a'+sd, Rc@v3(.55*x, -1, -.55)); e, w = ik2(a, t, l1, l2, pl)
        else:
            f, ab, el = P.arm[sd]; d = v3(np.sin(ab)*x, -np.cos(ab)*np.cos(f), np.cos(ab)*np.sin(f)); lat = norm(np.cross(d, v3(0, 0, 1)+v3(0, 1, 0)*np.sin(f))); e = a+Rc@d*l1; tw = P.tw[sd]
            d2 = rot(v3(1, 0, 0) if abs(d[0]) < .9 else v3(0, 1, 0), -el)@d; d2 = rot(d, tw*x)@d2; w = e+Rc@d2*l2
        s0 = v3(0, 0, 1); h = np.cross(e-a, w-e); hn = np.linalg.norm(h); s1 = Rc@v3(0, 0, 1) if hn < 1e-4 else np.cross(norm(h), norm(e-a))*0+Rc@v3(0, 0, 1)
        B[ix['ua'+sd]] = seg(S_, E_, a, e, s0, s1); B[ix['fa'+sd]] = seg(E_, W_, e, w, s0, s1+norm(w-e)*0); m = B[ix['fa'+sd]].copy(); B[ix['hd'+sd]] = m
        hp, kn, an = q('hip'), q('kne'), q('ank'); a = ap(hips, hp); l1, l2 = np.linalg.norm(kn-hp), np.linalg.norm(an-kn)
        if sd in P.local: L = P.local[sd]; t = Rb@np.asarray(L['p'], float)+P.pos; pl = Rb@np.asarray(L.get('pole', (0, 0, 1)), float); Rf = Rb@E3(L.get('rot', (0, 0, 0)))
        else:
            ft = P.feet[sd]; Fy = ry(ft['yaw']); Rf = Fy@rx(ft.get('pitch', 0.)); toe = v3(an[0], 0, j['toe'][2]*.8); t = np.asarray(ft['p'], float)+Fy@v3(0, 0, toe[2]-an[2])+Rf@(v3(an[0], an[1], an[2])-toe); pl = ry((ft['yaw']+P.yaw)/2)@v3(.12*x, 0, 1)
        k_, t2 = ik2(a, t, l1, l2, pl); B[ix['th'+sd]] = seg(hp, kn, a, k_, v3(1, 0, 0), hips[:3, 0]); B[ix['sh'+sd]] = seg(kn, an, k_, t2, v3(1, 0, 0), hips[:3, 0]); m = np.eye(4); m[:3, :3] = Rf; m[:3, 3] = t2-Rf@an; B[ix['ft'+sd]] = m
    return B

class HWalker:
    def __init__(s, j, path, ground, stride=None, duty=.61, s_end=None, lift=.075, wid=.75):
        s.j, s.path, s.g = j, path, ground; H = j['neck'][1]/1.42*1.74; s.H = H; s.stride = stride or .76*H; s.duty = duty; s.end = s_end if s_end is not None else 1e9; s.lift = lift*H/1.74; s.wid = wid; s.mem = {}; s.ph = dict(L=0., R=.5)
    def plant(s, f, n):
        if (f, n) not in s.mem:
            sm = min((n+s.ph[f]+s.duty/2)*s.stride, s.end); a = s.path(sm); y = s.path.yaw(sm); x = s.j['ank'][0]*s.wid*(1 if f == 'L' else -1); p = v3(a[0]+x*np.cos(y), 0, a[1]-x*np.sin(y)); p[1] = s.g(p[0], p[2]); s.mem[f, n] = (p, y)
        return s.mem[f, n]
    def pose(s, d, t=0., settle=0., amp=1., arms=1.):
        P = HPose(); a = s.path(d); y0 = s.path.yaw(d); P.yaw = y0; ph = d/s.stride*2*np.pi; m = amp*(1-settle); H = s.H/1.74; lo = []
        for f in 'LR':
            c = d/s.stride-s.ph[f]; n = int(np.floor(c)); u = c-n
            if u < s.duty: p, y = s.plant(f, n); q = u/s.duty; pit = -.32*max(0, 1-q/.14)*m+.62*max(0, (q-.62)/.38)**1.6*m; P.feet[f] = dict(p=p.copy(), yaw=y, pitch=pit, u=-1.); lo.append(p[1])
            else:
                w = (u-s.duty)/(1-s.duty); w = w+(1-w)*settle; (p0, ya), (p1, yb) = s.plant(f, n), s.plant(f, n+1); e = w*w*(3-2*w)*.8+.2*w; p = p0+(p1-p0)*e; p[1] = lerp(p0[1], p1[1], e)+s.lift*np.sin(np.pi*w**.75)*min(1, np.linalg.norm(p1-p0)/.2); P.feet[f] = dict(p=p, yaw=lerp(ya, yb, e), pitch=(lerp(.62, -.32, w**.8)+.25*np.sin(np.pi*w))*(1-settle), u=w)
        g = s.g(a[0], a[1]); P.pos = v3(a[0], min(g, np.mean(lo) if lo else g), a[1]); sw = np.sin(ph+.35); P.h = (-.030-.018*np.cos(2*ph-.7))*H*(1 if m > .05 else 0)*m-.012*H; P.dh = v3(.018*np.sin(ph+.4)*H*m, 0, 0); P.hips = [.03*m, -.10*np.cos(ph)*m, .045*np.sin(ph+.4)*m]; P.spine = [.03*m, .05*np.cos(ph)*m, -.03*np.sin(ph+.4)*m]; P.chest = [.0+.010*np.sin(t*2.2), .13*np.cos(ph)*m, 0]; P.neck = [-.03, -.05*np.cos(ph)*m, 0]; P.head = [0, -.03*np.cos(ph)*m, 0]
        A = .46*m*arms; P.arm = {'L': [-A*np.cos(ph+.15)+.04, .10, .28+.22*m*max(0, -np.cos(ph))], 'R': [A*np.cos(ph+.15)+.04, .10, .28+.22*m*max(0, np.cos(ph))]}; return P

def stand(j, pos, yaw, t=0., wide=1.0, ground=None, turn=(0.1, -.1)):
    P = HPose(pos, yaw); 
    for f, x in (('L', 1), ('R', -1)):
        o = ry(yaw)@v3(j['ank'][0]*wide*x, 0, .03*x); p = P.pos+o
        if ground: p[1] = ground(p[0], p[2])
        P.feet[f] = dict(p=p, yaw=yaw+turn[0 if x > 0 else 1]*2, pitch=0.)
    if ground: P.pos[1] = min(P.feet[f]['p'][1] for f in 'LR')
    b = np.sin(t*1.7+pos[0]*3); P.h = -.008; P.chest = [-.01+.012*b, 0, 0]; P.neck = [.0, 0, 0]; P.arm = {'L': [.05, .13+.008*b, .22], 'R': [.02, .13+.008*b, .30]}; return P
