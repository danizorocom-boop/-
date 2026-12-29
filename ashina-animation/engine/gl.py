"""Рендерер: moderngl/EGL. Работает и на GPU, и на CPU (llvmpipe)."""
import numpy as np, moderngl as mgl
from . import shaders as S, noise
from .mathx import *

DEFAULT_LOOK = dict(sun=(0.5, 0.35, 0.6), sun_col=(1.5, 1.2, 0.85), amb_sky=(0.42, 0.50, 0.68), amb_gnd=(0.26, 0.24, 0.26),
    haze=(0.72, 0.76, 0.84), haze_sun=(1.0, 0.82, 0.60), haze_d=0.00016, mist=(0, 0.05, 0, 0), mist_col=(0.8, 0.82, 0.86), wind=(0.9, 0.35, 0.35, 1.0), cloud_sh=0.25, snow_amt=0.0, snow_add=0.0,
    zen=(0.22, 0.36, 0.60), hor=(0.80, 0.80, 0.78), glow=(0.9, 0.6, 0.3), cloud_lit=(1.05, 0.98, 0.90), cloud_dark=(0.55, 0.58, 0.70), cloud=(0.0006, 0.95, 0.0, 1.0), sun_size=0.0009, stars=0.0,
    grass_a=(0.30, 0.38, 0.14), grass_b=(0.50, 0.47, 0.20), dirt=(0.42, 0.34, 0.24), rock=(0.34, 0.33, 0.36), rock_b=(0.48, 0.45, 0.45), snow_col=(0.88, 0.92, 1.0), tip=(0.75, 0.68, 0.36), wave=1.0, grass_h=1.0, grass_near=0.6,
    rim=(1.0, 0.85, 0.65), kuw=4, line=1.0, dof=(10, 5, 0, 1), bloom=0.55, rays=(0.0, 0.0, 0.0), exp=1.0, sat=1.08, con=0.30, lift=(0.012, 0.014, 0.03), gain=(1.0, 1.0, 1.0), vig=0.30, grain=0.018, fade=0.0, fade_col=(0, 0, 0), flash=0.0, cel=0.8, tuft_wind=1.0, lit=1.0, tint=(1, 1, 1))
UMAP = dict(sun_col='uSunCol', amb_sky='uAmbSky', amb_gnd='uAmbGnd', haze='uHaze', haze_sun='uHazeSun', haze_d='uHazeD', mist='uMist', mist_col='uMistCol', cloud_sh='uCloudSh', snow_amt='uSnowAmt', snow_add='uSnowAdd', zen='uZen', hor='uHor', glow='uGlow', cloud_lit='uCloudLit',
    cloud_dark='uCloudDark', cloud='uCloudP', sun_size='uSunSize', stars='uStars', grass_a='uGrassA', grass_b='uGrassB', dirt='uDirt', rock='uRock', rock_b='uRockB', snow_col='uSnowCol', tip='uTipCol', wave='uWave', grass_h='uGrassH', grass_near='uFadeN', rim='uRim', cel='uCel', tuft_wind='uTuftWind', lit='uLit', tint='uTint')

class Renderer:
    def __init__(s, w=1920, h=1080):
        s.w, s.h = w, h
        s.ctx = mgl.create_standalone_context(backend='egl'); c = s.ctx
        s.progs = {}; s.quad = c.buffer(np.array([-1, -1, 3, -1, -1, 3], 'f4'))
        s.card = c.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], 'f4'))
        n = noise.tile_noise(); s.noise = c.texture((n.shape[1], n.shape[0]), 4, n.tobytes(), dtype='f4'); s.noise.build_mipmaps(); s.noise.filter = (mgl.LINEAR_MIPMAP_LINEAR, mgl.LINEAR)
        m = noise.macro(); s.macro = c.texture((m.shape[1], m.shape[0]), 4, m.tobytes()); s.macro.build_mipmaps(); s.macro.filter = (mgl.LINEAR_MIPMAP_LINEAR, mgl.LINEAR); s.macro.use(4)
        s.black = c.texture((1, 1), 4, b'\0'*4)
        def T(w, h, comp=4, dt='f2', flt=mgl.LINEAR):
            t = c.texture((w, h), comp, dtype=dt); t.filter = (flt, flt); t.repeat_x = t.repeat_y = False; return t
        s.tC, s.tA = T(w, h), T(w, h, 4, 'f2', mgl.NEAREST); s.tD = c.depth_texture((w, h)); s.tD.compare_func = ''; s.tD.filter = (mgl.NEAREST, mgl.NEAREST)
        s.fMain = c.framebuffer([s.tC, s.tA], s.tD); s.fBlend = c.framebuffer([s.tC, s.tA])
        s.tP = T(w, h); s.fP = c.framebuffer([s.tP])
        q = (w//4, h//4); s.tB = [T(*q), T(*q)]; s.fB = [c.framebuffer([t]) for t in s.tB]; e = (w//12, h//12); s.tE = [T(*e), T(*e)]; s.fE = [c.framebuffer([t]) for t in s.tE]
        s.tK = [T(w, h, 4, 'f4', mgl.NEAREST) for _ in range(4)]; s.fK = [c.framebuffer(s.tK[:2]), c.framebuffer(s.tK[2:])]
        s.tR = T(*q); s.fR = c.framebuffer([s.tR]); s.tO = c.texture((w, h), 3); s.fO = c.framebuffer([s.tO])
        s.tS = c.depth_texture((2048, 2048)); s.tS.compare_func = '<='; s.tS.filter = (mgl.LINEAR, mgl.LINEAR); s.fS = c.framebuffer(depth_attachment=s.tS)
        s.qvaos = {}; s.frame = 0
    def prog(s, name, vs, fs):
        if name not in s.progs: s.progs[name] = s.ctx.program(vertex_shader=vs, fragment_shader=fs)
        return s.progs[name]
    @staticmethod
    def setu(p, **kw):
        for k, v in kw.items():
            if k in p:
                u = p[k]
                if isinstance(v, np.ndarray) and v.ndim == 2 and v.shape == (4, 4): u.write(v.T.astype('f4').tobytes())
                elif isinstance(v, np.ndarray) and v.ndim == 3:
                    n = u.array_length; m = np.zeros((n, 4, 4), 'f4'); m[:len(v)] = v[:n].transpose(0, 2, 1); u.write(m.tobytes())
                elif np.ndim(v) == 2: u.write(np.asarray(v, 'f4').tobytes())
                else: u.value = tuple(float(a) for a in v) if np.ndim(v) else (int(v) if u.fmt.endswith('i') or u.gl_type in (0x8B5E, 0x8B62) else float(v))
    def begin(s, look, cam, t):
        """look — словарь стиля, cam — dict(eye,target,fov,roll,near,far)."""
        L = {**DEFAULT_LOOK, **look}; s.L = L; s.cam = cam; s.t = t
        s.near, s.far = cam.get('near', 0.15), cam.get('far', 30000)
        V = look_at(cam['eye'], cam['target'], roll=cam.get('roll', 0)); P = persp(cam['fov'], s.w/s.h, s.near, s.far); s.V, s.P, s.VP = V, P, P@V
        w = np.array(L['wind'], float); w[:2] = w[:2]/(np.hypot(*w[:2])+1e-9); s.sun = norm(L['sun']); pls = L.get('pl', [])
        s.U = dict(uVP=s.VP, uCam=tuple(cam['eye']), uSun=tuple(s.sun), uTime=t, uWind=tuple(w), uNoise=0, uMacro=4, uShadow=1, uCloud=2, uDepth=3, uShOn=0.0, uShVP=np.eye(4), uFlash=L['flash'],
                   uPL=[(list(p[0])+[p[1]]) for p in pls]+[[0, 0, 0, 0]]*(4-len(pls)), uPLC=[p[2] for p in pls]+[[0, 0, 0]]*(4-len(pls)), uTread=(L.get('tread', [])+[[0, 0, 0, 0]]*8)[:8],
                   uIVP=np.linalg.inv(s.VP), uR=tuple(V[0, :3]), uU=tuple(V[1, :3]), uRes=(s.w, s.h), uNF=(s.near, s.far), uM=np.eye(4), uShadowK=1.0, uVar=0.25, uSnowCap=0.0, uEmi=(0, 0, 0), uFurK=1.0, uTuftMat=0.0, uId=0.0, uPartLit=1.0, uBlink=0.0, uGrav=0.0)
        for k, u in UMAP.items(): s.U[u] = L[k]
        s.noise.use(0); s.tS.use(1)
    def shadow_begin(s, center, radius):
        c = np.asarray(center, float); eye = c+s.sun*radius*3
        s.U['uShVP'] = ortho(-radius, radius, -radius, radius, 0.1, radius*6)@look_at(eye, c, up=(0, 1, 0) if abs(s.sun[1]) < 0.98 else (1, 0, 0)); s.U['uShOn'] = 1.0
        s.fS.use(); s.fS.clear(depth=1.0); s.ctx.enable_only(mgl.DEPTH_TEST); s.ctx.polygon_offset = (2.0, 2.0)
    def shadow_end(s): s.ctx.polygon_offset = (0, 0)
    def main_begin(s):
        s.fMain.use(); s.fMain.clear(0, 0, 0, 0, depth=1.0); s.ctx.enable_only(mgl.DEPTH_TEST)
    def use(s, p, **kw): s.setu(p, **s.U); s.setu(p, **kw); return p
    def fsq(s, name, fs, target, **kw):
        p = s.prog(name, S.QUAD_VS, fs)
        if name not in s.qvaos: s.qvaos[name] = s.ctx.vertex_array(p, [(s.quad, '2f', 'in_v')])
        target.use(); s.ctx.disable(mgl.DEPTH_TEST | mgl.BLEND); s.setu(p, **kw); s.qvaos[name].render(mgl.TRIANGLES)
    def sky(s, cloud_tex):
        p = s.prog('sky', S.SKY_VS, S.SKY_FS)
        if 'sky' not in s.qvaos: s.qvaos['sky'] = s.ctx.vertex_array(p, [(s.quad, '2f', 'in_v')])
        (cloud_tex or s.black).use(2); s.ctx.depth_func = '<='; s.use(p); s.qvaos['sky'].render(mgl.TRIANGLES); s.ctx.depth_func = '<'
    def particles(s, P, C, Q, lit=1.0, additive=False):
        n = len(P)
        if not n: return
        p = s.prog('part', S.PART_VS, S.PART_FS); ey = np.asarray(s.cam['eye']); o = np.argsort(-((P[:, :3]-ey)**2).sum(1))
        d = np.concatenate([P, C, Q], 1)[o].astype('f4'); b = s.ctx.buffer(d.tobytes())
        va = s.ctx.vertex_array(p, [(s.card, '2f', 'in_v'), (b, '4f 4f 4f/i', 'i_p', 'i_c', 'i_q')])
        s.fBlend.use(); s.tD.use(3); s.ctx.disable(mgl.DEPTH_TEST); s.ctx.enable(mgl.BLEND)
        # id-буфер не трогаем: частицы пишут только цвет
        s.ctx.fbo.color_mask = ((True,)*4, (False,)*4)
        s.ctx.blend_func = (mgl.SRC_ALPHA, mgl.ONE) if additive else (mgl.SRC_ALPHA, mgl.ONE_MINUS_SRC_ALPHA)
        s.use(p, uPartLit=lit); va.render(mgl.TRIANGLE_STRIP, instances=n); s.fBlend.color_mask = ((True,)*4,)*2
        s.ctx.disable(mgl.BLEND); va.release(); b.release(); s.fMain.use(); s.ctx.enable(mgl.DEPTH_TEST)
    def finish(s, extra_fade=0.0):
        L = s.L; s.frame += 1
        kr = int(L['kuw']*s.h/1080) if L['kuw'] else 0; s.tC.use(0)
        if kr > 0: s.fsq('kbox', S.KBOX_FS, s.fK[0], uC=0, uC2=1, uR=kr, uV=0); s.tK[0].use(0); s.tK[1].use(1); s.fsq('kbox', S.KBOX_FS, s.fK[1], uC=0, uC2=1, uR=kr, uV=1)
        s.tC.use(0); s.tA.use(1); s.tD.use(2); s.tK[2].use(5); s.tK[3].use(6)
        s.fsq('post1', S.POST1_FS, s.fP, uC=0, uA=1, uD=2, uK1=5, uK2=6, uRes=(s.w, s.h), uKuw=L['kuw']*s.h/1080 if L['kuw'] else 0, uLine=L['line'], uFg=float(L['mist'][0]*np.exp(-L['mist'][1]*(float(np.asarray(s.cam['eye'])[1])-L['mist'][2]))) if L['mist'][0] else 0., uNF=(s.near, s.far))
        s.tP.use(0); s.fsq('bright', S.BRIGHT_FS, s.fB[0], uC=0, uPx=(4/s.w, 4/s.h), uFar=s.far*0.2)
        rays = 0.0; sp = s.VP@np.append(np.asarray(s.cam['eye'])+s.sun*1000, 1); s.tB[0].use(0)
        if max(L['rays']) > 0 and sp[3] > 0:
            suv = (sp[0]/sp[3]*0.5+0.5, sp[1]/sp[3]*0.5+0.5); d = max(abs(suv[0]-0.5), abs(suv[1]-0.5)); rays = 1-smooth(0.55, 1.3, d)
            if rays > 0: s.fsq('ray', S.RAY_FS, s.fR, uC=0, uSunP=suv)
        for (ta, fa), (tb, fb), sz in (((s.tB[0], s.fB[0]), (s.tB[1], s.fB[1]), (s.w//4, s.h//4)), ((s.tE[0], s.fE[0]), (s.tE[1], s.fE[1]), (s.w//12, s.h//12))):
            if ta is s.tE[0]: s.tB[0].use(0); s.fsq('blur', S.BLUR_FS, fa, uC=0, uDir=(0, 0))
            for d, src, dst in (((1/sz[0], 0), ta, fb), ((0, 1/sz[1]), tb, fa)): src.use(0); s.fsq('blur', S.BLUR_FS, dst, uC=0, uDir=d)
        s.tP.use(0); s.tB[0].use(1); s.tE[0].use(2); s.tR.use(3); dof = L['dof']
        s.fsq('final', S.FINAL_FS, s.fO, uC=0, uB=1, uB2=2, uRay=3, uRes=(s.w, s.h), uDof=(dof[0], dof[1], dof[2]*s.h/1080, dof[3]), uBloom=L['bloom'], uRayC=tuple(np.array(L['rays'])*rays), uExp=L['exp'], uSat=L['sat'], uCon=L['con'], uLift=L['lift'], uGain=L['gain'],
              uVig=L['vig'], uGrain=L['grain'], uFrame=s.frame % 97, uFade=max(L['fade'], extra_fade), uFadeC=L['fade_col'])
        s.noise.use(0); s.tS.use(1)
        return np.frombuffer(s.fO.read(components=3, alignment=1), 'u1').reshape(s.h, s.w, 3)[::-1]
