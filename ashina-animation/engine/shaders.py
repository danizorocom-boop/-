"""GLSL. Весь визуальный стиль VERSION 1 живёт здесь и в versions/v1."""
COMMON = """#version 330
#define PI 3.14159265
uniform mat4 uVP; uniform vec3 uCam; uniform vec3 uSun; uniform vec3 uSunCol; uniform vec3 uAmbSky; uniform vec3 uAmbGnd;
uniform vec3 uHaze; uniform vec3 uHazeSun; uniform float uHazeD; uniform vec4 uMist; // density, falloff, base, noise
uniform vec3 uMistCol; uniform float uTime; uniform vec4 uWind; // dir.xz, strength, gust freq
uniform sampler2D uNoise; uniform sampler2D uMacro; uniform sampler2DShadow uShadow; uniform mat4 uShVP; uniform float uShOn;
uniform vec4 uPL[4]; uniform vec3 uPLC[4]; uniform float uCloudSh; uniform float uSnowAmt; uniform float uFlash;
vec3 fog(vec3 c, vec3 wp){
  vec3 d = wp-uCam; float L = length(d); vec3 v = d/max(L,1e-4);
  float sun = max(dot(v,uSun),0.0);
  vec3 hc = mix(uHaze, uHazeSun, pow(sun,5.0)*0.85);
  float hz = 1.0-exp(-pow(L*uHazeD,1.15));
  c = mix(c, hc, hz);
  if(uMist.x>0.0){
    float b = uMist.y; float k = b*v.y;
    float t = abs(k*L)<1e-3 ? L : (1.0-exp(-clamp(k*L,-30.0,30.0)))/k;
    float n = 1.0;
    if(uMist.w>0.0){ vec3 q=wp-v*L*0.35; vec4 M2=texture(uMacro, q.xz/32000.0+0.5+uTime*vec2(0.00002,0.00001)); vec4 M3=texture(uMacro, wp.xz/32000.0+0.5); float nr=1.0-smoothstep(40.0,160.0,L);
      n = max(0.05, 1.0+uMist.w*(2.2*(M2.g-0.5)+1.8*(M3.b-0.5)+nr*1.6*(texture(uNoise, wp.xz*0.021-uTime*vec2(0.006,0.0)).b-0.5))); }
    float m = 1.0-exp(-max(uMist.x*exp(-b*(uCam.y-uMist.z))*t*n,0.0));
    c = mix(c, mix(uMistCol, uHazeSun, pow(sun,4.0)*0.6), clamp(m,0.0,1.0));
  }
  return c;
}
float shadowAt(vec3 wp, float bias){
  if(uShOn<0.5) return 1.0;
  vec4 p = uShVP*vec4(wp,1.0); vec3 q = p.xyz*0.5+0.5;
  if(any(lessThan(q.xy,vec2(0.002)))||any(greaterThan(q.xy,vec2(0.998)))||q.z>1.0) return 1.0;
  float s=0.0; vec2 o=vec2(1.0/2048.0);
  s+=texture(uShadow, vec3(q.xy+vec2(-.6,-.4)*o*1.5,q.z-bias)); s+=texture(uShadow, vec3(q.xy+vec2(.6,-.5)*o*1.5,q.z-bias));
  s+=texture(uShadow, vec3(q.xy+vec2(.5,.6)*o*1.5,q.z-bias)); s+=texture(uShadow, vec3(q.xy+vec2(-.5,.5)*o*1.5,q.z-bias));
  return s*0.25;
}
float cloudShadow(vec3 wp){
  if(uCloudSh<=0.0) return 1.0;
  float n = texture(uMacro, wp.xz/32000.0+0.5+uTime*uWind.xy*0.00035).g;
  return 1.0-uCloudSh*smoothstep(0.50,0.60,n);
}
vec3 pointLights(vec3 wp, vec3 n, float cel){
  vec3 s = vec3(0.0);
  for(int i=0;i<4;i++){ if(uPL[i].w<=0.0) continue;
    vec3 d = uPL[i].xyz-wp; float L=length(d); float a = 1.0/(1.0+pow(L/uPL[i].w,2.0)*1.0);
    a *= smoothstep(uPL[i].w*9.0, uPL[i].w*3.0, L);
    float nl = dot(n,d/L); float w = cel>0.5 ? 0.12+0.88*(smoothstep(-0.02,0.10,nl)*0.65+0.35*smoothstep(0.35,0.55,nl)) : clamp(nl*0.75+0.25,0.0,1.0);
    s += uPLC[i]*a*w; }
  return s;
}
float hash1(float n){return fract(sin(n)*43758.5453);}
"""
GROUND = """
uniform vec3 uGrassA; uniform vec3 uGrassB; uniform vec3 uDirt; uniform vec3 uRock; uniform vec3 uRockB; uniform vec3 uSnowCol; uniform float uWave; uniform float uSnowAdd;
// data: x=rock, y=snow, z=dirt, w=ao*shadow
vec3 groundCol(vec3 wp, vec3 n, vec4 d){
  vec2 w2=vec2(wp.x*0.8-wp.z*0.6, wp.x*0.6+wp.z*0.8); vec4 M=texture(uMacro, wp.xz/32000.0+0.5); float far=smoothstep(60.0,900.0,length(wp-uCam));
  float e = mix(texture(uNoise, wp.xz*0.11).g*0.6+texture(uNoise,w2*0.037).g*0.4, 0.25+0.5*M.a, far);
  float a = mix(texture(uNoise, wp.xz*0.031).g*0.5+M.b*0.5, M.b, far), b = M.g*0.6+M.r*0.4;
  vec3 g = mix(uGrassA, uGrassB, smoothstep(0.32,0.68, a*0.55+b*0.45));
  g *= 0.86+0.28*smoothstep(0.35,0.65,e);
  g = mix(g, uDirt*(0.8+0.4*e), smoothstep(0.25,0.75,d.z+(e-0.5)*0.5));
  float str = texture(uNoise, vec2((wp.x+wp.z)*0.0021+M.g*2.0, wp.y*0.0123+M.b)).g;
  vec3 r = mix(uRock, uRockB, smoothstep(0.40,0.60, str*0.65+a*0.35));
  g = mix(g, r, smoothstep(0.3,0.62,d.x+(a-0.5)*0.35));
  g = mix(g, uSnowCol, smoothstep(0.38,0.60,d.y+uSnowAdd*(1.0-0.75*smoothstep(0.45,0.85,d.x))+(a-0.5)*0.3+(e-0.5)*0.12));
  return g;
}
float windWave(vec3 wp){
  vec2 u = wp.xz*0.020*uWind.w-uTime*uWind.xy*0.085*uWind.w;
  vec4 M=texture(uMacro, wp.xz/32000.0+0.5); vec2 k=(M.gb-0.5)*7.0; float d=length(wp-uCam);
  float n = texture(uNoise,u+k).b*0.6+texture(uNoise,vec2(u.x*0.8-u.y*0.6,u.x*0.6+u.y*0.8)*1.7+k.yx).r*0.4;
  return mix(smoothstep(0.46,0.66,n),0.35,smoothstep(250.0,1400.0,d));
}
"""
TERRAIN_VS = COMMON+"""
invariant gl_Position; in vec3 in_pos; in vec3 in_nrm; in vec4 in_data; uniform mat4 uM; out vec3 wp; out vec3 nn; out vec4 dt;
void main(){ vec4 p=uM*vec4(in_pos,1.0); wp=p.xyz; nn=mat3(uM)*in_nrm; dt=in_data; gl_Position=uVP*p; }"""
TERRAIN_Z_VS = """#version 330
uniform mat4 uVP; invariant gl_Position; in vec3 in_pos; uniform mat4 uM; void main(){ vec4 p=uM*vec4(in_pos,1.0); gl_Position=uVP*p; }"""
TERRAIN_FS = COMMON.replace("texture(uMacro, wp.xz/32000.0+0.5)","gM").replace("vec3 fog(","vec4 gM; vec3 fog(")+GROUND.replace("texture(uMacro, wp.xz/32000.0+0.5)","gM")+"""
in vec3 wp; in vec3 nn; in vec4 dt; layout(location=0) out vec4 o; layout(location=1) out vec4 oa; uniform float uCel;
void main(){
  vec3 n=normalize(nn); float dist=length(wp-uCam); gM=texture(uMacro, wp.xz/32000.0+0.5);
  float br = texture(uNoise, wp.xz*0.05).g-0.5; float nr=1.0-smoothstep(150.0,1500.0,dist); vec4 M=gM; br=mix(M.a-0.5,br,nr);
  vec3 dn = vec3(texture(uNoise,wp.xz*0.09).g-0.5,0.0,texture(uNoise,wp.zx*0.09+0.5).g-0.5)*nr+vec3(M.b-0.5,0.0,M.a-0.5)*0.9*dt.x;
  n = normalize(n+dn*0.5*(0.3+dt.x));
  vec3 c = groundCol(wp,n,dt);
  float grassy = (1.0-smoothstep(0.3,0.6,dt.x))*(1.0-smoothstep(0.3,0.6,dt.y))*(1.0-smoothstep(0.2,0.7,dt.z));
  c *= 1.0+uWave*0.42*grassy*(windWave(wp)-0.3);
  float sh = dt.w*cloudShadow(wp)*shadowAt(wp,0.0016);
  float nl = dot(n,uSun);
  float cel = smoothstep(0.02,0.12,nl+br*0.12)*0.55+smoothstep(0.30,0.48,nl+br*0.2)*0.30+0.15*clamp(nl,0.0,1.0);
  float lit = mix(clamp(nl,0.0,1.0), cel, uCel)*sh;
  vec3 amb = mix(uAmbGnd,uAmbSky,n.y*0.5+0.5);
  vec3 L = amb+uSunCol*lit+pointLights(wp,n,0.0);
  vec3 v=normalize(wp-uCam); float back=pow(max(dot(v,uSun),0.0),4.0);
  L += uSunCol*back*0.35*sh*grassy*uWave;
  c = fog(c*L, wp); o=vec4(c,1.0); oa=vec4(n,0.0);
}"""
GRASS_VS = COMMON+GROUND+"""
in vec2 in_v; in vec3 i_pos; in vec4 i_par; in vec4 i_data; in vec3 i_nrm; // par: yaw,height,width,rand
uniform float uGrassH; uniform vec3 uTipCol; uniform float uFadeN; out vec3 col; out vec3 wpo; out vec3 nn; uniform vec4 uTread[8];
void main(){
  vec3 wp=i_pos; float h=i_par.y*uGrassH; float y=in_v.y;
  float dcam=length(wp-uCam); h*=smoothstep(uFadeN*0.4,uFadeN,dcam);
  float g = windWave(wp); float ph=i_par.w*6.28;
  float bend = uWind.z*(0.25+1.1*g)+0.10*sin(uTime*(2.2+i_par.w*1.6)+ph)*(0.3+uWind.z);
  vec2 lean = vec2(cos(i_par.x*3.0+ph),sin(i_par.x*3.0+ph))*0.22;
  vec2 dir = uWind.xy*bend+lean;
  for(int i=0;i<8;i++){ if(uTread[i].w<=0.0) continue; vec2 d=wp.xz-uTread[i].xz; float r=length(d); float k=smoothstep(uTread[i].w,uTread[i].w*0.35,r); h*=1.0-0.72*k; dir+=d/max(r,0.02)*k*0.9; }
  float t=y*y; vec3 p = wp+vec3(dir.x*t*h, y*h*(1.0-0.28*dot(dir,dir)*y), dir.y*t*h);
  vec3 side=normalize(cross(vec3(0,1,0),normalize(uCam-wp))); 
  side=normalize(mix(side,vec3(cos(i_par.x),0,sin(i_par.x)),0.45));
  p += side*in_v.x*i_par.z*(1.0-y*0.85)*max(1.0,dcam*0.02);
  vec3 b=groundCol(wp,i_nrm,i_data);
  float sh=i_data.w*cloudShadow(wp)*shadowAt(wp+vec3(0,h*y*0.6,0),0.003);
  float nl=dot(i_nrm,uSun); float lit=(smoothstep(-0.05,0.25,nl)*0.75+0.25*clamp(nl,0.0,1.0))*sh;
  vec3 v=normalize(p-uCam); float back=pow(max(dot(v,uSun),0.0),3.0);
  vec3 L=uAmbSky*mix(0.55,1.0,y)+uSunCol*lit*mix(0.45,1.05,y)+uSunCol*back*y*y*1.1*sh+pointLights(p,vec3(0,1,0),0.0);
  vec3 c=mix(b*0.72,mix(b*1.18,uTipCol,0.22+0.3*i_par.w),y)*(0.86+0.28*i_par.w)*(1.0+0.45*uWave*(g-0.3)*y);
  c = mix(c, uSnowCol, uSnowAmt*smoothstep(0.35,0.9,y)*0.8);
  col=fog(c*L,p); wpo=p; nn=i_nrm; gl_Position=uVP*vec4(p,1.0);
}"""
GRASS_FS = """#version 330
in vec3 col; in vec3 wpo; in vec3 nn; layout(location=0) out vec4 o; layout(location=1) out vec4 oa; void main(){o=vec4(col,1.0);oa=vec4(normalize(nn),0.0);}"""
SKY_VS = """#version 330
in vec2 in_v; out vec2 p; void main(){p=in_v; gl_Position=vec4(in_v,0.99999,1.0);}"""
SKY_FS = COMMON+"""
in vec2 p; layout(location=0) out vec4 o; layout(location=1) out vec4 oa; uniform mat4 uIVP; uniform sampler2D uCloud; 
uniform vec3 uZen; uniform vec3 uHor; uniform vec3 uCloudLit; uniform vec3 uCloudDark; uniform vec4 uCloudP; // drift, opacity, yaw, scale
uniform float uSunSize; uniform float uStars; uniform vec3 uGlow;
void main(){
  vec4 a=uIVP*vec4(p,1.0,1.0); vec3 v=normalize(a.xyz/a.w-uCam);
  float e=v.y; float s=max(dot(v,uSun),0.0);
  vec3 c=mix(uHor,uZen,pow(clamp(e*1.35+0.02,0.0,1.0),0.55));
  c+=uGlow*(pow(s,6.0)*0.35+pow(s,40.0)*0.5);
  if(uSunSize>0.0) c+=uSunCol*1.6*smoothstep(1.0-uSunSize,1.0-uSunSize*0.72,s);
  if(uStars>0.0){ vec2 g=vec2(atan(v.x,v.z)*90.0,asin(clamp(v.y,-1.0,1.0))*110.0); vec2 id=floor(g); float r=hash1(dot(id,vec2(12.98,78.2))); 
    vec2 f=fract(g)-0.5-0.35*vec2(hash1(r*91.0)-0.5,hash1(r*37.0)-0.5); float tw=0.7+0.3*sin(uTime*(1.0+3.0*r)+r*40.0);
    c+=uStars*step(0.90,r)*smoothstep(0.16*(0.3+0.9*fract(r*77.0)),0.0,length(f*vec2(cos(asin(v.y)),1.0)))*tw*vec3(0.9,0.95,1.1)*smoothstep(0.02,0.25,e); }
  if(uCloudP.y>0.0 && e>-0.02){
    vec2 uv=vec2(atan(v.x,v.z)/6.2831853+uCloudP.z, clamp(asin(clamp(e,0.0,1.0))/(PI*0.5),0.0,1.0));
    vec4 k1=textureLod(uCloud,uv+vec2(uTime*uCloudP.x,0.0),0.0); 
    float al=k1.a*uCloudP.y*smoothstep(-0.01,0.03,e);
    vec3 cc=mix(uCloudDark,uCloudLit,k1.r); cc+=uGlow*k1.g*pow(s,3.0)*1.3; cc=mix(cc,uHor,smoothstep(0.22,0.0,e)*0.55);
    c=mix(c,cc,al);
  }
  float hb=smoothstep(0.16,-0.02,e); c=mix(c, mix(uHaze,uHazeSun,pow(s,5.0)*0.85), hb*clamp(uHazeD*2600.0,0.0,0.92));
  o=vec4(c,1.0); oa=vec4(0.0,0.0,0.0,0.0);
}"""
# --- персонажи: скелетная анимация + cel ---
SKIN = """
uniform mat4 uB[48];
mat4 skin(vec4 bi, vec4 bw){ return uB[int(bi.x)]*bw.x+uB[int(bi.y)]*bw.y+uB[int(bi.z)]*bw.z+uB[int(bi.w)]*bw.w; }
"""
CHAR_VS = COMMON+SKIN+"""
in vec3 in_pos; in vec3 in_nrm; in vec4 in_col; in vec4 in_bi; in vec4 in_bw; out vec3 wp; out vec3 nn; out vec4 col; out vec3 rp; out vec3 rn; flat out float mat_;
void main(){ mat4 m=skin(in_bi,in_bw); vec4 p=m*vec4(in_pos,1.0); wp=p.xyz; nn=mat3(m)*in_nrm; col=in_col; mat_=in_col.w; rp=in_pos; rn=in_nrm; gl_Position=uVP*p; }"""
CEL = """
#ifndef SHB
#define SHB 0.02
#endif

uniform float uId; uniform vec3 uRim; uniform float uShadowK; uniform vec3 uTint; uniform float uLit;
vec3 celLight(vec3 alb, vec3 wp, vec3 n, float ao, float soft){
  vec3 v=normalize(uCam-wp); float sh=shadowAt(wp+n*SHB,0.0012)*cloudShadow(wp);
  float br=(texture(uNoise,wp.xy*0.9+wp.z*0.7).g-0.5)*0.12;
  float nl=dot(n,uSun)+br;
  float k=(smoothstep(-0.02,0.05+soft,nl)*0.72+smoothstep(0.42,0.50+soft,nl)*0.28)*sh*uLit;
  vec3 amb=mix(uAmbGnd,uAmbSky,n.y*0.5+0.5)*ao;
  vec3 c=alb*(amb+uSunCol*k+pointLights(wp,n,1.0));
  float fr=1.0-max(dot(n,v),0.0); float bl=max(dot(-v,uSun),0.0);
  c+=uRim*(alb*0.6+0.25)*smoothstep(0.62,0.80,fr)*(0.25+0.75*smoothstep(-0.35,0.35,dot(n,uSun)))*(0.4+1.4*bl)*sh;
  return c*uTint;
}
"""
def swap(src, *pairs):
    """Подстановка в текст шейдера. Каждая строка обязана найтись ровно один раз: молчаливый промах = испорченный кадр."""
    for a, b in pairs:
        if src.count(a) != 1: raise ValueError(f'шейдер: «{a}» найдено {src.count(a)} раз, нужно 1')
        src = src.replace(a, b)
    return src
CHAR_FS = COMMON+CEL+"""
in vec3 wp; in vec3 nn; in vec4 col; in vec3 rp; in vec3 rn; flat in float mat_; layout(location=0) out vec4 o; layout(location=1) out vec4 oa;
//FACE//
void main(){
  vec3 n=normalize(nn); if(!gl_FrontFacing) n=-n; vec3 alb=col.rgb; float m=floor(col.w+0.5); float ao=1.0; vec3 emi=vec3(0.0); vec3 nln=vec3(0.0); // nln: нормаль для контура, если она отличается от освещаемой
  //SURF//
  vec3 c=celLight(alb,wp,n,ao,0.02)+emi; o=vec4(fog(c,wp),1.0); oa=vec4(n,uId+m);
}"""
TUFT_VS = COMMON+SKIN+"""
in vec2 in_v; in vec3 i_pos; in vec3 i_nrm; in vec3 i_dir; in vec4 i_par; in vec3 i_col; in vec4 i_bi; in vec4 i_bw; // par len,width,rand,lift
uniform float uFurK; uniform float uTuftWind; uniform float uGrav; out vec3 wp; out vec3 nn; out vec3 col; out float ty;
void main(){ mat4 m=skin(i_bi,i_bw); mat3 R=mat3(m); vec3 r=(m*vec4(i_pos,1.0)).xyz; vec3 n=normalize(R*i_nrm); vec3 d=normalize(R*i_dir);
  float y=in_v.y; float L=i_par.x*uFurK; vec3 dir=normalize(d+n*i_par.w);
  float w=texture(uNoise, r.xz*0.35-uTime*uWind.xy*0.55+i_par.z*0.03).r-0.38;
  vec3 wd=vec3(uWind.x,-0.10,uWind.y)*uTuftWind*(w*1.6+0.10*sin(uTime*7.0+i_par.z*20.0));
  vec3 p=r+dir*L*y+(d*0.25-n*0.35*i_par.w)*L*y*y+wd*L*y*y+vec3(0.0,-1.0,0.0)*uGrav*L*y*y;
  vec3 side=normalize(cross(dir,n)); vec3 tov=normalize(uCam-r); vec3 s2=normalize(cross(dir,tov)); side=normalize(mix(side,s2*sign(dot(side,s2)+1e-4),0.55));
  float wd2=y<0.01?0.30:(y<0.6?1.0:0.0);
  p+=side*in_v.x*i_par.y*wd2; wp=p; nn=normalize(n+side*in_v.x*0.25+d*0.15*(i_par.z-0.5)); col=i_col*(0.80+0.26*y)*(0.88+0.24*i_par.z); ty=y; gl_Position=uVP*vec4(p,1.0); }"""
TUFT_FS = COMMON+"\n#define SHB 0.07\n"+CEL+"""
in vec3 wp; in vec3 nn; in vec3 col; in float ty; layout(location=0) out vec4 o; layout(location=1) out vec4 oa; uniform float uTuftMat;
void main(){ vec3 n=normalize(nn); vec3 c=celLight(col,wp,n,0.72+0.28*ty,0.10); o=vec4(fog(c,wp),1.0); oa=vec4(uTuftMat==1.0?vec3(0.0,1.0,0.0):n,uId+uTuftMat); }"""
SH_CHAR_VS = "#version 330\n"+SKIN+"""uniform mat4 uShVP; in vec3 in_pos; in vec4 in_bi; in vec4 in_bw; void main(){ gl_Position=uShVP*(skin(in_bi,in_bw)*vec4(in_pos,1.0)); }"""
SH_FS = "#version 330\nvoid main(){}"
# --- реквизит (инстансы) ---
PROP_VS = COMMON+"""
in vec3 in_pos; in vec3 in_nrm; in vec4 in_col; in vec4 i_t; in vec4 i_s; // t: xyz,yaw  s: sx,sy,rand,sway
uniform mat4 uM; out vec3 wp; out vec3 nn; out vec4 col; out float rnd; out vec3 lp;
void main(){ float c=cos(i_t.w), s=sin(i_t.w); mat3 R=mat3(c,0,-s, 0,1,0, s,0,c);
  vec3 q=in_pos*vec3(i_s.x,i_s.y,i_s.x); vec3 p=(uM*vec4(R*q+i_t.xyz,1.0)).xyz;
  float w=i_s.w*uWind.z*(0.5+0.6*sin(uTime*1.3+i_s.z*6.28)+0.25*sin(uTime*3.1+i_s.z*17.0+in_pos.y*2.0))*in_pos.y*in_pos.y; p.xz+=uWind.xy*w;
  wp=p; nn=mat3(uM)*(R*(in_nrm/vec3(i_s.x,i_s.y,i_s.x))); col=in_col; rnd=i_s.z; lp=in_pos; gl_Position=uVP*vec4(p,1.0); }"""
PROP_FS = COMMON+CEL+"""
in vec3 wp; in vec3 nn; in vec4 col; in float rnd; in vec3 lp; layout(location=0) out vec4 o; layout(location=1) out vec4 oa; uniform float uVar; uniform float uSnowCap; uniform vec3 uEmi; uniform vec3 uSnowCol;
//PFUNC//
void main(){ vec3 n=normalize(nn); if(!gl_FrontFacing) n=-n; vec3 alb=col.rgb*(1.0+uVar*(rnd-0.5));
  float t=texture(uNoise,wp.xz*0.35+wp.y*0.27).r; alb*=0.86+0.28*t; vec3 emi=vec3(0.0);
  //PSURF//
  alb=mix(alb,uSnowCol,uSnowCap*smoothstep(0.35,0.62,n.y+(t-0.5)*0.5));
  vec3 c=celLight(alb,wp,n,col.w>=0.0&&col.w<1.0?col.w:1.0,0.06)+uEmi*alb+emi; o=vec4(fog(c,wp),1.0); oa=vec4(n,uId); }"""
SH_PROP_VS = """#version 330
in vec3 in_pos; in vec4 i_t; in vec4 i_s; uniform mat4 uShVP; uniform mat4 uM;
void main(){ float c=cos(i_t.w), s=sin(i_t.w); mat3 R=mat3(c,0,-s,0,1,0,s,0,c); gl_Position=uShVP*(uM*vec4(R*(in_pos*vec3(i_s.x,i_s.y,i_s.x))+i_t.xyz,1.0)); }"""
CLOTH_VS = COMMON+"""
in vec3 in_pos; in vec3 in_nrm; in vec4 in_col; out vec3 wp; out vec3 nn; out vec4 col; out float rnd; out vec3 lp;
void main(){ wp=in_pos; nn=in_nrm; col=in_col; rnd=0.5; lp=in_pos; gl_Position=uVP*vec4(in_pos,1.0);}"""
# --- частицы / дым / огонь ---
PART_VS = COMMON+"""
in vec2 in_v; in vec4 i_p; in vec4 i_c; in vec4 i_q; // p xyz size; c rgba; q rot, kind, seed, stretch
uniform vec3 uR; uniform vec3 uU; out vec2 uv; out vec4 col; out vec4 q; out vec3 wp;
void main(){ float c=cos(i_q.x), s=sin(i_q.x); vec2 k=vec2(in_v.x*c-in_v.y*s,in_v.x*s+in_v.y*c); if(i_q.w>0.0) k.y*=i_q.w; wp=i_p.xyz+(uR*k.x+uU*k.y)*i_p.w; uv=in_v; col=i_c; q=i_q; gl_Position=uVP*vec4(wp,1.0); }"""
PART_FS = COMMON+"""
in vec2 uv; in vec4 col; in vec4 q; in vec3 wp; layout(location=0) out vec4 o; layout(location=1) out vec4 oa; uniform sampler2D uDepth; uniform vec2 uRes; uniform vec2 uNF; uniform float uPartLit;
float lin(float d){ float z=d*2.0-1.0; return 2.0*uNF.x*uNF.y/(uNF.y+uNF.x-z*(uNF.y-uNF.x)); }
void main(){ float r=length(uv); if(r>1.0) discard; float sd=lin(texelFetch(uDepth,ivec2(gl_FragCoord.xy),0).r); float me=lin(gl_FragCoord.z);
  float a; vec3 c=col.rgb; 
  if(q.y<0.5){ a=smoothstep(1.0,0.2,r); if(sd<me) discard; }                                   // точка: снег, искра, пепел
  else if(q.y<1.5){ float n=texture(uNoise,uv*0.16+q.z*7.13+uTime*0.012*vec2(q.z-0.5,-0.6)).r*0.6+texture(uNoise,uv*0.42+q.z*3.1).r*0.4; // дым/пыль/туман
    a=smoothstep(1.0,0.1,r+ (0.5-n)*0.9)*smoothstep(1.0,0.75,r); float l=smoothstep(-0.7,0.7,uv.y+ (n-0.5)*1.6); c*=mix(0.72,1.12,smoothstep(0.35,0.6,l)); 
    a*=clamp((sd-me)/(0.35*q.w+0.3),0.0,1.0); 
    if(uPartLit>0.0){ c*=uAmbSky*1.3+uSunCol*(0.35+0.5*l)+pointLights(wp,normalize(uCam-wp),0.0); } }
  else { float y=uv.y*0.5+0.5; float n=texture(uNoise,vec2(uv.x*0.18+q.z,uv.y*0.13-uTime*0.42+q.z*5.0)).r; float w=mix(0.75,0.10,pow(y,0.8)); // пламя
    float d=abs(uv.x+(n-0.5)*1.5*y)/w; a=smoothstep(1.0,0.75,d+(n-0.5)*0.8+pow(y,3.0)); if(sd<me-0.15) discard;
    float core=smoothstep(0.85,0.35,d+y*0.75); c=mix(col.rgb,vec3(3.2,2.3,0.9)*max(col.r*0.45,0.5),core); }
  a*=col.a; if(a<0.004) discard; vec3 fc=q.y>1.5||uPartLit<0.0?c:fog(c,wp); o=vec4(fc,a); oa=vec4(0.0); }"""
# --- пост ---
QUAD_VS = """#version 330
in vec2 in_v; out vec2 uv; void main(){uv=in_v*0.5+0.5; gl_Position=vec4(in_v,0.0,1.0);}"""
POST1_FS = """#version 330
in vec2 uv; out vec4 o; uniform sampler2D uC; uniform sampler2D uA; uniform sampler2D uD; uniform vec2 uRes; uniform float uKuw; uniform float uLine; uniform vec2 uNF; uniform sampler2D uK1; uniform sampler2D uK2; uniform float uFg;
float lin(float d){ float z=d*2.0-1.0; return 2.0*uNF.x*uNF.y/(uNF.y+uNF.x-z*(uNF.y-uNF.x)); }
vec3 kuw(ivec2 p,int R){ ivec2 mx=ivec2(uRes)-1; vec3 best=vec3(0.0); float bv=1e9;
  for(int q=0;q<4;q++){ ivec2 k=clamp(p-ivec2((q&1)==0?R:0,(q&2)==0?R:0),ivec2(0),mx); vec3 m=texelFetch(uK1,k,0).rgb; vec3 vv=abs(texelFetch(uK2,k,0).rgb-m*m); float v=dot(vv,vec3(1.0)); if(v<bv){bv=v;best=m;} }
  return best; }
void main(){ ivec2 p=ivec2(gl_FragCoord.xy); vec4 c=texelFetch(uC,p,0); vec4 a=texelFetch(uA,p,0); vec3 r=c.rgb;
  if(a.w<0.5 && uKuw>0.5) r=mix(c.rgb,kuw(p,int(uKuw)),0.92);
  if(uLine>0.0){ ivec2 mx=ivec2(uRes)-1; float e=0.0; float zc=lin(texelFetch(uD,p,0).r); 
    ivec2 of[4]=ivec2[4](ivec2(1,0),ivec2(-1,0),ivec2(0,1),ivec2(0,-1));
    float idm=a.w; for(int i=0;i<4;i++){ ivec2 k=clamp(p+of[i],ivec2(0),mx); vec4 b=texelFetch(uA,k,0); float z=lin(texelFetch(uD,k,0).r);
      if(max(a.w,b.w)<0.5) continue; if(abs(a.w-b.w)>0.5){ float nearer=(z<zc)?b.w:a.w; if(nearer>0.5) e=max(e,1.0);} 
      else { if(abs(z-zc)>0.06*max(1.0,zc*0.10)) e=max(e,0.8); e=max(e,0.75*smoothstep(0.75,0.25,dot(a.xyz,b.xyz))); } }
    e*=clamp(uLine*14.0/zc,0.0,1.0)*exp(-uFg*zc); r=mix(r,r*r*0.35+r*0.10,e*0.85); }
  o=vec4(r,lin(texelFetch(uD,p,0).r)); }"""
KBOX_FS = """#version 330
layout(location=0) out vec4 o; layout(location=1) out vec4 o2; uniform sampler2D uC; uniform sampler2D uC2; uniform int uR; uniform int uV; // разделяемое окно (R+1)² для фильтра Кувахары: средние и средние квадраты
void main(){ ivec2 p=ivec2(gl_FragCoord.xy), mx=textureSize(uC,0)-1; vec3 m=vec3(0.0),m2=vec3(0.0);
  if(uV==0) for(int i=0;i<=uR;i++){ vec3 c=min(texelFetch(uC,ivec2(min(p.x+i,mx.x),p.y),0).rgb,vec3(4.0)); m+=c; m2+=c*c; }
  else for(int i=0;i<=uR;i++){ ivec2 k=ivec2(p.x,min(p.y+i,mx.y)); m+=texelFetch(uC,k,0).rgb; m2+=texelFetch(uC2,k,0).rgb; }
  o=vec4(m/float(uR+1),1.0); o2=vec4(m2/float(uR+1),1.0); }"""
BRIGHT_FS = """#version 330
in vec2 uv; out vec4 o; uniform sampler2D uC; uniform vec2 uPx; uniform float uFar;
void main(){ vec4 s=texture(uC,uv+uPx*vec2(.5,.5))+texture(uC,uv+uPx*vec2(-.5,.5))+texture(uC,uv+uPx*vec2(.5,-.5))+texture(uC,uv+uPx*vec2(-.5,-.5)); s*=0.25; 
  vec3 c=min(s.rgb,vec3(6.0)); float l=max(c.r,max(c.g,c.b)); vec3 b=c*smoothstep(0.80,1.5,l); o=vec4(b, texture(uC,uv).a>uFar? smoothstep(0.95,1.7,l)*1.4:0.0); }"""
BLUR_FS = """#version 330
in vec2 uv; out vec4 o; uniform sampler2D uC; uniform vec2 uDir; void main(){ vec4 s=texture(uC,uv)*0.2; float w[4]=float[4](0.17,0.12,0.07,0.04); for(int i=1;i<=4;i++){ s+=(texture(uC,uv+uDir*float(i)*1.4)+texture(uC,uv-uDir*float(i)*1.4))*w[i-1]; } o=s; }"""
RAY_FS = """#version 330
in vec2 uv; out vec4 o; uniform sampler2D uC; uniform vec2 uSunP; void main(){ vec2 d=(uSunP-uv)*0.95/40.0; vec2 q=uv+d*fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5); float s=0.0,w=1.0,t=0.0; for(int i=0;i<40;i++){ s+=texture(uC,clamp(q,0.0,1.0)).a*w; t+=w; w*=0.965; q+=d; } o=vec4(vec3(s/t),1.0); }"""
FINAL_FS = """#version 330
in vec2 uv; out vec4 o; uniform sampler2D uC; uniform sampler2D uB; uniform sampler2D uB2; uniform sampler2D uRay; uniform vec2 uRes; uniform vec4 uDof; // focus, range, maxpx, _
uniform float uBloom; uniform vec3 uRayC; uniform float uExp; uniform float uSat; uniform float uCon; uniform vec3 uLift; uniform vec3 uGain; uniform float uVig; uniform float uGrain; uniform float uFrame; uniform float uFade; uniform vec3 uFadeC;
float coc(float z){ return clamp((abs(z-uDof.x)-uDof.y)/max(z,0.3)*uDof.w,0.0,1.0)*uDof.z; }
vec3 base(vec2 p){ vec4 c=texture(uC,p); if(uDof.z<=0.0) return c.rgb; float r=coc(c.a); vec3 s=c.rgb; float w=1.0; vec2 px=1.0/uRes;
  if(uDof.z>0.0){ float R=max(r,uDof.z*0.5); if(R>0.7) for(int i=0;i<22;i++){ float a=float(i)*2.39996+0.6; float q=sqrt((float(i)+0.5)/22.0); vec2 k=p+vec2(cos(a),sin(a))*q*R*px; vec4 t=texture(uC,k); float rr=coc(t.a); float in_=(t.a<c.a-0.05*c.a)?rr:min(rr,r); float ww=smoothstep(q*R-1.2,q*R+0.3,in_)*(1.0+0.6*smoothstep(0.8,2.0,max(t.r,t.g))); s+=min(t.rgb,vec3(3.0))*ww; w+=ww; } }
  return s/w; }
float luma(vec3 c){return dot(c,vec3(.299,.587,.114));}
void main(){ vec2 px=1.0/uRes; vec3 c=base(uv);
  if(uDof.z<=0.0||coc(texture(uC,uv).a)<0.7){ // FXAA-подобное сглаживание
    vec3 n=texture(uC,uv+vec2(0,px.y)).rgb,s=texture(uC,uv-vec2(0,px.y)).rgb,e=texture(uC,uv+vec2(px.x,0)).rgb,w=texture(uC,uv-vec2(px.x,0)).rgb;
    float lc=luma(c),ln=luma(n),ls=luma(s),le=luma(e),lw=luma(w); float mn=min(lc,min(min(ln,ls),min(le,lw))),mxx=max(lc,max(max(ln,ls),max(le,lw)));
    if(mxx-mn>max(0.03,mxx*0.10)){ vec2 g=vec2(-(ln-ls),(le-lw)); float L=max(length(g),1e-4); g=g/L*px*0.75; vec3 a1=0.5*(texture(uC,uv+g).rgb+texture(uC,uv-g).rgb); c=mix(c,a1*0.75+0.25*0.25*(n+s+e+w),0.75); } }
  c+=(texture(uB,uv).rgb*0.55+texture(uB2,uv).rgb*0.75)*uBloom+texture(uRay,uv).rgb*uRayC;
  c*=uExp; c=(c*(2.51*c*0.8+0.10))/(c*(2.43*c*0.8+0.55)+0.14); c=clamp(c,0.0,1.0);
  c=pow(c,vec3(1.0/1.12)); float l=luma(c); c=mix(vec3(l),c,uSat); c=mix(c,c*c*(3.0-2.0*c),uCon); c=c*uGain+uLift*(1.0-c)*(1.0-l);
  vec2 q=uv-0.5; c*=1.0-uVig*smoothstep(0.16,0.80,dot(q,q)*1.45);
  float g=fract(sin(dot(floor(gl_FragCoord.xy/1.5)+uFrame*vec2(17.0,31.0),vec2(12.9898,78.233)))*43758.5453)-0.5; c+=g*uGrain*(1.0-0.6*l);
  o=vec4(mix(clamp(c,0.0,1.0),uFadeC,uFade),1.0); }"""
