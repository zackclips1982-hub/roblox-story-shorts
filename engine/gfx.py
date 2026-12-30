"""GPU renderer (OpenGL 3.3, works on integrated graphics). Everything is an instanced bevelled box or cylinder.
Pipeline: shadow map -> 4x MSAA HDR scene (view distance in alpha) -> half-res AO + bloom chain -> composite (AO, depth of field, bloom, film grade)."""
import sys, os
import math, functools
import numpy as np, moderngl as gl

MATS = {n: i for i, n in enumerate('plain knit wood brick paving asphalt grass plaster fabric stripes hair leaves glow image face siding paper quilt metal shingle vstripes tile skin snow planks'.split())}
FACE_RES, FACE_LAYERS, IMG_RES, IMG_LAYERS = 512, 96, 1024, 32

@functools.lru_cache(8192)
def rgb(c):
    return tuple((int(c[i:i+2], 16)/255)**2.2 for i in (0, 2, 4))

def T(x=0, y=0, z=0, rx=0, ry=0, rz=0):
    """Rotation order: Y (turn) * X (nod) * Z (tilt)."""
    a, b, c = math.cos(rx), math.cos(ry), math.cos(rz); u, v, w = math.sin(rx), math.sin(ry), math.sin(rz)
    return np.array([[b*c+v*u*w, -b*w+v*u*c, v*a, x], [a*w, a*c, -u, y], [-v*c+b*u*w, v*w+b*u*c, b*a, z], [0, 0, 0, 1]], 'f8')

def _box(k):
    a = [(-1, -math.pi/4*(1-i/k)) for i in range(k+1)]+[(1, math.pi/4*i/k) for i in range(k+1)]
    out = []
    for ax in range(3):
        for s in (-1, 1):
            def vert(i, j):
                n = np.array([math.tan(a[i][1]), math.tan(a[j][1]), 1.0]); n /= np.linalg.norm(n); c = np.array([a[i][0], a[j][0], 1.0])
                if s < 0: n[2] *= -1; c[2] *= -1
                return [*np.roll(c, ax), *np.roll(n, ax)]
            m = len(a)-1
            for i in range(m):
                for j in range(m):
                    q = [vert(i, j), vert(i+1, j), vert(i+1, j+1), vert(i, j+1)]
                    if s < 0: q.reverse()
                    for h in (0, 1, 2, 0, 2, 3): out.append(q[h])
    return np.array(out, 'f4')

def _cyl(seg, k):
    prof = [(0., -1, 0., -1.)]+[(1., -1, math.cos(t), math.sin(t)) for t in [(-math.pi/2)*(1-i/k) for i in range(k+1)]]+[(1., 1, math.cos(t), math.sin(t)) for t in [math.pi/2*i/k for i in range(k+1)]]+[(0., 1, 0., 1.)]
    out = []
    for i in range(seg):
        for p, q in zip(prof, prof[1:]):
            def v(r, a):
                s, c = math.sin(a), math.cos(a); return [s*r[0], r[1], c*r[0], s*r[2], r[3], c*r[2]]
            a, b = 2*math.pi*i/seg, 2*math.pi*(i+1)/seg
            g = [v(p, a), v(p, b), v(q, b), v(q, a)]
            for h in (0, 1, 2, 0, 2, 3): out.append(g[h])
    return np.array(out, 'f4')

VERT_FN = """
in vec3 c,n; in mat4 m; in vec4 sz; in vec4 col; in vec4 ex;
vec3 place(out vec3 nn){
  vec3 h=sz.xyz*.5; float r=min(sz.w,min(h.x,min(h.y,h.z)));
  vec3 p=c*(h-r)+n*r; float k=mix(1.,ex.y,clamp(p.y/sz.y+.5,0.,1.));
  p.xz*=k; nn=n; if(ex.y!=1.) nn=normalize(vec3(n.x,n.y+(1.-ex.y)*.5*(sz.x+sz.z)*.5/sz.y*length(n.xz),n.z));
  return p; }
"""
SCENE_V = "#version 330\n"+VERT_FN+"""
uniform mat4 vp; out vec3 P,N,L,LN; flat out vec4 C,X; flat out vec3 S;
void main(){ vec3 nn; vec3 p=place(nn); P=(m*vec4(p,1)).xyz; N=mat3(m)*nn; L=p; LN=nn; C=col; X=ex; S=sz.xyz; gl_Position=vp*vec4(P,1); }
"""
SHADOW_V = "#version 330\n"+VERT_FN+"uniform mat4 lvp; void main(){ vec3 q; gl_Position=lvp*m*vec4(place(q),1); }"
NOISE = """
float hs(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float ns(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(hs(i),hs(i+vec2(1,0)),f.x),mix(hs(i+vec2(0,1)),hs(i+vec2(1,1)),f.x),f.y); }
float fb(vec2 p){ return ns(p)*.54+ns(p*2.1+7.)*.29+ns(p*4.3+3.)*.17; }
"""
SCENE_F = "#version 330\n"+NOISE+"""
in vec3 P,N,L,LN; flat in vec4 C,X; flat in vec3 S; out vec4 o;
uniform vec3 eye,keyDir,keyCol,skyCol,gndCol,fogCol; uniform float fogD,time; uniform mat4 lvp; uniform sampler2DShadow sh; uniform sampler2DArray faces,imgs;
uniform vec4 lp[4]; uniform vec3 lc[4];
float shadow(vec3 n){ vec4 q=lvp*vec4(P+n*.05,1); vec3 u=q.xyz*.5+.5; if(any(greaterThan(abs(q.xyz),vec3(.995)))) return 1.;
  float s=0.; for(int i=0;i<9;i++) s+=texture(sh,vec3(u.xy+vec2(i%3-1,i/3-1)*.00085,u.z-.0012)); return s/9.; }
void main(){
  int mt=int(C.w+.5); vec3 n=normalize(N), a=C.rgb, an=abs(LN); vec3 V=normalize(eye-P); float dist=length(eye-P);
  vec2 uv=an.x>an.y&&an.x>an.z?L.zy:(an.y>an.z?L.xz:L.xy); float sd=X.w*17.3; float hgt=0.,spec=.04,gl=18.,glow=0.,wrap=.12; bool image=false;
  float det=clamp(1.5-length(fwidth(uv))*34.,0.,1.);
  if(mt==0){ a*=.95+.1*fb(uv*2.2+sd); }
  else if(mt==1){ float rib=abs(sin(uv.x*62.)); float fold=fb(vec2(uv.x*1.5+uv.y*1.1,uv.y*2.6-uv.x)+sd); float e=min(S.y*.5+L.y,9.); float cuff=smoothstep(.24,.2,e)*step(an.y,.5);
     float cb=length((L.xy-vec2(0.,S.y*.5+.12))*vec2(1.,1.15)); float cl=LN.z>.5&&S.x>1.5?smoothstep(.62,.64,cb)*smoothstep(.86,.84,cb):0.; float cr=abs(sin(atan(L.x,S.y*.5+.12-L.y)*26.)); a*=.66+.52*fold; a*=1.-(.09+.2*cuff*(1.-cl))*rib*det*(1.-cl)-cl*.3*cr*det; if(LN.z>.5&&S.x>1.5) a*=1.-.28*smoothstep(.05,.0,abs(cb-.87))-.25*smoothstep(.64,.5,cb); a*=1.-.2*smoothstep(.035,.0,abs(e-.23))*step(an.y,.5); hgt=fold*.05+(rib*.004+cl*.02)*det; spec=.01; wrap=.2; }
  else if(mt==2||mt==24){ bool w=S.x>S.y||an.y>.6; vec2 g=an.y>.6?(S.x>S.z?L.xz:L.zx):(S.x>S.y&&an.x<.6?L.xy:(S.z>S.y&&an.x>.6?L.zy:L.yx)); if(an.y<=.6&&S.y>=max(S.x,S.z)) g=an.x>.6?L.yz:L.yx;
     if(mt==24){ float id=floor(g.y/.62); sd+=id*3.7; float jt=abs(fract(g.y/.62)-.5); float ex=abs(fract(g.x/3.4+hs(vec2(id,4.)))-.5); a*=.84+.3*hs(vec2(id,floor(g.x/3.4+hs(vec2(id,4.))))); a*=1.-.6*smoothstep(.475,.495,max(jt,ex+.012*0.)); }
     float r=fb(vec2(g.x*.55+sd,g.y*5.5+sd)); float ln=.5+.5*sin((g.y*9.+r*6.+sd)*3.); a*=.72+.42*r; a*=1.-.16*ln*det; hgt=r*.03; spec=.12; gl=30.; }
  else if(mt==3){ vec2 b=uv/vec2(.62,.24); b.x+=.5*mod(floor(b.y),2.); vec2 f=fract(b); float mo=smoothstep(.0,.05,min(f.x,1.-f.x))*smoothstep(.0,.12,min(f.y,1.-f.y)); float h=hs(floor(b)+sd); a*=.72+.5*h; a=mix(vec3(.42,.36,.31),a*(.85+.3*fb(uv*9.)),mo); hgt=mo*.03; spec=.02; }
  else if(mt==4){ vec2 b=uv/vec2(1.1,.7); b.x+=.5*mod(floor(b.y),2.); vec2 f=fract(b); float mo=smoothstep(.0,.03,min(f.x,1.-f.x))*smoothstep(.0,.05,min(f.y,1.-f.y)); a*=.82+.28*hs(floor(b)); a*=.85+.28*fb(uv*4.); a=mix(a*.35,a,mo); hgt=mo*.03; }
  else if(mt==5){ float f=fb(uv*1.3); float cr=smoothstep(.022,.0,abs(fb(uv*.55+4.)-.5)*.6); a*=.82+.3*f+.22*(ns(uv*38.)-.5)*det; a*=1.-.5*cr; }
  else if(mt==6){ float f=fb(uv*.9); a*=.62+.62*f+.4*(ns(uv*vec2(30.,22.))-.4)*det; a=mix(a,a*vec3(1.35,1.2,.7),smoothstep(.55,.8,ns(uv*.4))); }
  else if(mt==7){ a*=.88+.2*fb(uv*1.1+sd); hgt=fb(uv*7.)*.012; spec=.01; }
  else if(mt==8){ float f=fb(vec2(uv.x*1.4+uv.y*.9,uv.y*2.2-uv.x)+sd); a*=.74+.42*f; hgt=f*.04; spec=.02; wrap=.2; a*=1.-.12*smoothstep(.05,.03,abs(S.y*.5+L.y-.12)); }
  else if(mt==9||mt==20){ float q=mt==9?uv.y:uv.x; if(X.x>1.5) q*=2.2; float s=smoothstep(.46,.5,abs(fract(q/.42)-.5)*2.); float f=fb(uv*2.+sd); a=mix(a,vec3(X.x>.5?.86:.04,X.x>.5?.83:.07,X.x>.5?.75:.2),s)*(.78+.36*f); hgt=f*.035; spec=.02; }
  else if(mt==10){ float s=fb(vec2(uv.x*9.+sd,uv.y*.8)); a*=.70+.52*s; a*=.86+.28*clamp(L.y/S.y+.5,0.,1.); spec=.07; gl=14.; wrap=.25; }
  else if(mt==11){ float f=fb(uv*3.+sd); float s=ns(uv*13.+sd); a*=.45+.7*f+.55*(s-.35); hgt=s*.09; wrap=.3; }
  else if(mt==12){ glow=X.z; }
  else if(mt==13){ vec4 t=texture(imgs,vec3(L.x/S.x+.5,.5-L.y/S.y,X.x)); if(LN.z>.5){ a=pow(t.rgb,vec3(2.2)); image=true; } glow=X.z; }
  else if(mt==14){ a*=.97+.05*fb(uv*3.); float an2=atan(L.x,L.z); vec2 q=vec2(.5+an2*.42,.5-L.y/S.y); if(LN.z>-.1&&LN.y<.9&&abs(q.x-.5)<.5){ vec4 t=texture(faces,vec3(q,X.x)); a=mix(a,pow(t.rgb/max(t.a,.01),vec3(2.2)),t.a); } spec=.05; gl=12.; wrap=.3; }
  else if(mt==15){ float f=fract(uv.y/.34); a*=.86+.16*fb(vec2(uv.x*.7,uv.y*6.)+sd); a*=1.-.5*smoothstep(.1,.0,f); hgt=f*.05; }
  else if(mt==16){ vec2 g=uv/vec2(1.5,1.7); g.x+=.5*mod(floor(g.y),2.); vec2 f=fract(g)-.5; float r=length(f*vec2(1.,1.3)); float th=atan(f.y,f.x); float fl=smoothstep(.02,.0,r-.10-.07*cos(th*5.)); a=mix(a*(.95+.08*fb(uv*2.)),a*.62,fl*.6); }
  else if(mt==17){ vec2 g=uv/.62; vec2 i=floor(g),f=fract(g)-.5; float h=hs(i+3.); vec3 q=h<.25?vec3(.36,.05,.035):h<.5?vec3(.035,.12,.22):h<.75?vec3(.52,.27,.06):vec3(.50,.38,.22); float dm=abs(f.x)+abs(f.y); a=mix(q,h<.5?vec3(.52,.42,.26):vec3(.34,.06,.045),smoothstep(.30,.28,dm)); float sm=smoothstep(.43,.5,max(abs(f.x),abs(f.y))); a*=(1.-.45*sm)*(.85+.25*fb(uv*7.)); hgt=(1.-dot(f,f)*2.)*.06; spec=.01; }
  else if(mt==18){ a*=.9+.15*fb(uv*2.); spec=.55; gl=60.; }
  else if(mt==19){ vec2 b=uv/vec2(.42,.3); b.x+=.5*mod(floor(b.y),2.); vec2 f=fract(b); a*=.65+.5*hs(floor(b)); a*=1.-.55*smoothstep(.16,.0,f.y)-.3*smoothstep(.06,.0,f.x); }
  else if(mt==21){ vec2 f=fract(uv/1.2); float mo=smoothstep(.0,.02,min(min(f.x,1.-f.x),min(f.y,1.-f.y))); a*=(.86+.2*fb(uv*1.6+sd))*(.62+.38*mo); spec=.10; gl=40.; }
  else if(mt==22){ a*=.94+.1*fb(uv*4.+sd); spec=.10; gl=16.; wrap=.32; }
  else if(mt==23){ a*=.9+.14*fb(uv*1.5); hgt=fb(uv*2.)*.1; wrap=.35; }
  if(hgt!=0.&&!image){ vec3 dx=dFdx(P),dy=dFdy(P); vec3 r1=cross(dy,n),r2=cross(n,dx); float dt=dot(dx,r1); vec3 g=sign(dt)*(dFdx(hgt)*r1+dFdy(hgt)*r2); n=normalize(abs(dt)*n-g*.8*det+1e-9*n); }
  float nl=dot(n,keyDir), s=nl>-.3?shadow(normalize(N)):0.; float d=max(0.,(nl+wrap)/(1.+wrap));
  vec3 amb=mix(gndCol,skyCol,n.y*.5+.5); vec3 li=amb+keyCol*d*s; vec3 H=normalize(keyDir+V); vec3 sp=keyCol*s*pow(max(dot(n,H),0.),gl)*spec*(gl*.12);
  for(int i=0;i<4;i++) if(lp[i].w>0.){ vec3 d3=lp[i].xyz-P; float q=dot(d3,d3); float at=lp[i].w/(1.+q*.35); vec3 ld=d3/sqrt(q+1e-4); li+=lc[i]*at*max(0.,(dot(n,ld)+.25)/1.25); sp+=lc[i]*at*pow(max(dot(n,normalize(ld+V)),0.),gl)*spec; }
  float rim=pow(1.-max(dot(n,V),0.),3.); li+=skyCol*rim*.35;
  vec3 c=a*li+sp; if(mt==14||mt==22) c+=a*a*vec3(.10,.03,.015)*(1.-d*s);
  c=mix(c,a*max(glow,0.),clamp(glow,0.,1.)); if(fogD>0.) c=mix(fogCol,c,exp(-pow(dist*fogD,1.6)));
  o=vec4(min(c,vec3(12.)),dist); }
"""
SKY_F = "#version 330\n"+NOISE+"""
in vec2 q; out vec4 o; uniform mat4 ivp; uniform vec3 eye,top,hor; uniform float cloud,stars,time;
void main(){ vec4 a=ivp*vec4(q,1,1); vec3 d=normalize(a.xyz/a.w-eye); float h=clamp(d.y,0.,1.); vec3 c=mix(hor,top,pow(h,.5)); vec2 u=d.xz/(max(d.y,.03)+.25)*1.6+time*.012;
 float f=smoothstep(.52,.78,fb(u*1.7)); c=mix(c,vec3(.95,.97,1.)*max(max(hor.r,hor.g),hor.b)*1.12,f*cloud*smoothstep(.02,.25,h));
 vec2 g=d.xz/(d.y+.4)*42.; float s=step(.985,hs(floor(g)))*smoothstep(.35,.0,length(fract(g)-.5)); c+=stars*s*smoothstep(.05,.3,h)*.9; o=vec4(c,400.); }
"""
QUAD_V = "#version 330\nout vec2 q; out vec2 uv; void main(){ vec2 p=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.); q=p; uv=p*.5+.5; gl_Position=vec4(p,ZZ,1); }"
AO_F = "#version 330\n"+NOISE+"""
in vec2 uv; out float o; uniform sampler2D t; uniform vec2 px; uniform vec2 tanf;
vec3 pos(vec2 u){ float d=texture(t,u).a; vec3 r=vec3((u*2.-1.)*tanf,-1.); return normalize(r)*d; }
void main(){ vec3 p=pos(uv); if(-p.z>90.){ o=1.; return; } vec3 a1=pos(uv+vec2(px.x,0))-p,a2=p-pos(uv-vec2(px.x,0)),b1=pos(uv+vec2(0,px.y))-p,b2=p-pos(uv-vec2(0,px.y));
 vec3 n=normalize(cross(abs(a1.z)<abs(a2.z)?a1:a2,abs(b1.z)<abs(b2.z)?b1:b2)); float R=.75, rs=min(R/(-p.z*tanf.y*2.),.16); ivec2 ip=ivec2(gl_FragCoord.xy)%4; float g=float((ip.x*5+ip.y*4*3+ip.x*ip.y*7)%16)/16.*6.283, s=0.;
 for(int i=0;i<11;i++){ float k=(float(i)+.6)/11.; float a=g+float(i)*2.4; vec3 v=pos(uv+vec2(cos(a)*tanf.y/tanf.x,sin(a))*rs*k)-p; float l=dot(v,v); s+=max(0.,dot(v,n)-.045-.006*-p.z)/(l+.06)*smoothstep(R*R*1.6,0.,l); }
 o=clamp(1.-s*.23,0.,1.); }
"""
BLUR_F = """#version 330
in vec2 uv; out vec4 o; uniform sampler2D t; uniform vec2 px; uniform float cut,foc;
void main(){ vec4 s=vec4(0); for(int i=0;i<4;i++){ vec2 d=(vec2(i%2,i/2)*2.-1.)*px; vec4 c=texture(t,uv+d); if(cut>0.) c.rgb*=smoothstep(cut,cut*2.2,max(c.r,max(c.g,c.b))); if(foc>0.){ float w=max(smoothstep(foc*1.08,foc*1.3,c.a),smoothstep(foc*.75,foc*.6,c.a)); c=vec4(c.rgb*w,w); } s+=c; } o=s*.25; }
"""
POST_F = "#version 330\n"+NOISE+"""
in vec2 uv; out vec4 o; uniform sampler2D t,ao,b1,b2,b3,d1,d2; uniform vec2 px; uniform float focus,dof,bloom,expo,sat,vig,time,flash; uniform vec3 tint;
vec3 aces(vec3 x){ return clamp(x*(2.51*x+.03)/(x*(2.43*x+.59)+.14),0.,1.); }
void main(){ vec2 u=uv; vec4 c=texture(t,u); float d=c.a; float a=0.; for(int i=0;i<16;i++) a+=texture(ao,u+(vec2(i%4,i/4)-1.5)*px*2.).r; a/=16.;
 float co=clamp((abs(1./d-1./focus)*focus-.35)*dof,0.,1.); if(d>focus) co=clamp((1.-focus/d-.3)*dof,0.,d>300.?0.:1.);
 vec3 x=c.rgb; if(co>.01){ vec4 b4=texture(d1,u),e4=texture(d2,u); vec3 b=mix(c.rgb,b4.rgb/max(b4.a,1e-3),smoothstep(.02,.2,b4.a)),e=mix(c.rgb,e4.rgb/max(e4.a,1e-3),smoothstep(.02,.2,e4.a)); x=co<.5?mix(x,b,co*2.):mix(b,e,co*2.-1.); }
 x*=mix(vec3(a)*vec3(1.,.97,.96)+vec3(0.,.02,.03)*(1.-a),vec3(1),.12);
 x+=bloom*(texture(b1,u).rgb*.5+texture(b2,u).rgb*.3+texture(b3,u).rgb*.3);
 x=aces(x*expo*tint); float l=dot(x,vec3(.3,.59,.11)); x=max(mix(vec3(l),x,sat),0.); x=pow(x,vec3(1./2.2));
 vec2 q=uv-.5; x*=1.-vig*dot(q,q)*1.5; x+=(hs(gl_FragCoord.xy+fract(time)*91.)-.5)*.016; x=mix(x,vec3(1),flash); o=vec4(x,1); }
"""

def context():
    """OpenGL 3.3 without a window; EGL is the way on Linux servers and containers."""
    err = None
    for k in ([{}, dict(backend='egl')] if sys.platform.startswith('linux') and os.environ.get('DISPLAY') else [dict(backend='egl'), {}] if sys.platform.startswith('linux') else [{}]):
        try: return gl.create_standalone_context(require=330, **k)
        except Exception as e: err = e
    raise RuntimeError(f'no OpenGL 3.3: {err}')

class Renderer:
    MESH = dict(box=0, cyl=1, lo=2, locyl=3)
    def __init__(self, w, h, samples=4, shadow=2048):
        g = self.g = context(); self.w, self.h = w, h
        self.name = g.info['GL_RENDERER']; g.enable(gl.DEPTH_TEST | gl.CULL_FACE)
        tex = lambda a, b, c=4: g.texture((a, b), c, dtype='f2')
        self.ms = g.framebuffer([g.renderbuffer((w, h), 4, samples=samples, dtype='f2')], g.depth_renderbuffer((w, h), samples=samples))
        self.hdr = tex(w, h); self.res = g.framebuffer([self.hdr])
        self.sm = g.depth_texture((shadow, shadow)); self.sm.compare_func = '<='; self.sm.filter = (gl.LINEAR, gl.LINEAR); self.smf = g.framebuffer(depth_attachment=self.sm)
        self.ao = g.texture((w//2, h//2), 1); self.aof = g.framebuffer([self.ao])
        mk = lambda n: [(lambda t: (t, g.framebuffer([t])))(tex(max(2, w >> i), max(2, h >> i))) for i in range(1, n+1)]
        self.down, self.up = mk(5), mk(5); self.blo = mk(5)
        self.out = g.framebuffer([g.texture((w, h), 3)])
        for t in [self.hdr, self.ao]+[x[0] for x in self.down+self.up+self.blo]: t.repeat_x = t.repeat_y = False; t.filter = (gl.LINEAR, gl.LINEAR)
        P = lambda v, f=None: g.program(vertex_shader=v, fragment_shader=f or '#version 330\nvoid main(){}')
        near, far = QUAD_V.replace('ZZ', '0.'), QUAD_V.replace('ZZ', '.99999')
        self.scene, self.shad, self.sky = P(SCENE_V, SCENE_F), P(SHADOW_V), P(far, SKY_F)
        self.paop, self.blur, self.post = P(near, AO_F), P(near, BLUR_F), P(near, POST_F)
        self.fs = {id(p): g.vertex_array(p, []) for p in (self.sky, self.paop, self.blur, self.post)}
        self.vbo = [g.buffer(m.tobytes()) for m in (_box(3), _cyl(28, 3), _box(1), _cyl(12, 1))]
        self.faces = g.texture_array((FACE_RES, FACE_RES, FACE_LAYERS), 4); self.imgs = g.texture_array((IMG_RES, IMG_RES, IMG_LAYERS), 4)
        self.nface = self.nimg = 0; self.fkeys = {}; self.ikeys = {}; self.dirty = set()
        self.dyn = [self._va(g.buffer(reserve=6000*112, dynamic=True), i) for i in range(4)]; self.dyn2 = [self._va(g.buffer(reserve=2000*112, dynamic=True), i) for i in range(4)]; self.static = {}
        self.pbo = [g.buffer(reserve=w*h*3) for _ in range(3)]; self.queue = []
    def _va(self, buf, i):
        f = '16f 4f 4f 4f/i'; a = ('m', 'sz', 'col', 'ex')
        va = self.g.vertex_array(self.scene, [(self.vbo[i], '3f 3f', 'c', 'n'), (buf, f, *a)])
        vs = self.g.vertex_array(self.shad, [(self.vbo[i], '3f 3f', 'c', 'n'), (buf, '16f 4f 16x 4f/i', 'm', 'sz', 'ex')])
        return buf, va, vs
    def _layer(self, key, make, kind):
        keys, tex, cap, res = (self.fkeys, self.faces, FACE_LAYERS, FACE_RES) if kind == 'f' else (self.ikeys, self.imgs, IMG_LAYERS, IMG_RES)
        if key not in keys:
            i = len(keys)
            if i >= cap: raise RuntimeError(f'too many different {"faces" if kind=="f" else "pictures"} in one video ({cap})')
            tex.write(np.ascontiguousarray(make(res)).tobytes(), viewport=(0, 0, i, res, res, 1)); keys[key] = i; self.dirty.add(kind)
        return keys[key]
    def face(self, key, make): return self._layer(key, make, 'f')
    def image(self, key, make): return self._layer(key, make, 'i')
    def bake(self, name, batch):
        if name not in self.static:
            self.static[name] = [[(lambda b: (self._va(b, i), len(r)))(self.g.buffer(Batch.pack(r))) if r else None for i, r in enumerate(rows)] for rows in (batch.rows, batch.noshadow)]
    def draw(self, set_name, batch, cam, env, t, flash=0.):
        """cam: eye, at, fov (vertical degrees), roll, focus, dof. env: light preset dict."""
        g = self.g
        for k in self.dirty:
            x = self.faces if k == 'f' else self.imgs; x.build_mipmaps(); x.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR); x.anisotropy = 4.
        self.dirty.clear()
        sets = [v for v in self.static[set_name][0]]; quiet = self.static[set_name][1]; draws = [(x[0], x[1]) for x in sets if x]
        for (buf, va, vs), r in zip(self.dyn, batch.rows):
            if r:
                if len(r) > 6000: raise RuntimeError('too many moving parts')
                buf.orphan(); buf.write(Batch.pack(r)); draws.append(((buf, va, vs), len(r)))
        soft = []
        for (buf, va, vs), r in zip(self.dyn2, batch.noshadow):
            if r: r = r[:2000]; buf.orphan(); buf.write(Batch.pack(r)); soft.append(((buf, va, vs), len(r)))
        eye, at = np.array(cam['eye'], 'f8'), np.array(cam['at'], 'f8')
        def look(e, a, up=(0, 1, 0), roll=0):
            z = e-a; z /= np.linalg.norm(z); x = np.cross(up, z); x /= np.linalg.norm(x); y = np.cross(z, x)
            if roll: x, y = x*math.cos(roll)+y*math.sin(roll), y*math.cos(roll)-x*math.sin(roll)
            m = np.eye(4); m[:3, :3] = [x, y, z]; m[:3, 3] = -m[:3, :3]@e; return m
        kd = np.array(env['dir'], 'f8'); kd /= np.linalg.norm(kd)
        D = float(np.linalg.norm(at-eye)); R = min(max(env.get('reach', 9), D*1.15), 30); ce = eye+(at-eye)*min(1, R/max(D, .1)*.75)
        tx = 2*R/2048; lv = look(ce+kd*40, ce, (0, 0, 1) if abs(kd[1]) > .95 else (0, 1, 0)); lv[0, 3] = round(lv[0, 3]/tx)*tx; lv[1, 3] = round(lv[1, 3]/tx)*tx
        lvp = np.diag([1/R, 1/R, -2/80, 1.])@lv; lvp[2, 3] = -2/80*lv[2, 3]-1
        W = lambda p, k, m: p[k].write(np.asarray(m).T.astype('f4').tobytes())
        self.smf.clear(depth=1.); self.smf.use(); W(self.shad, 'lvp', lvp); g.disable(gl.CULL_FACE)
        for (b, va, vs), n in draws: vs.render(instances=n)
        g.enable(gl.CULL_FACE)
        f = 1/math.tan(math.radians(cam['fov'])/2); asp = self.w/self.h; nr, fr = max(.06, float(cam.get('near', 0))), 420.
        vp = np.array([[f/asp, 0, 0, 0], [0, f, 0, 0], [0, 0, (fr+nr)/(nr-fr), 2*fr*nr/(nr-fr)], [0, 0, -1, 0]])@look(eye, at, roll=cam.get('roll', 0))
        s = self.scene; self.vp = vp; self.eye = eye; self.ms.use(); self.ms.clear(0, 0, 0, 400., depth=1.)
        W(s, 'vp', vp); W(s, 'lvp', lvp); self.sm.use(0); self.faces.use(1); self.imgs.use(2)
        V = dict(eye=eye, keyDir=kd, keyCol=env['key'], skyCol=env['sky'], gndCol=env['gnd'], fogCol=env.get('fog', (0, 0, 0)), fogD=env.get('fogd', 0.), sh=0, faces=1, imgs=2)
        for k, v in V.items(): s[k].value = tuple(map(float, v)) if hasattr(v, '__len__') else v
        L = (list(env.get('lamps', []))+list(cam.get('lamps', [])))[:4]; L += [((0, 0, 0), 0., (0, 0, 0))]*(4-len(L))
        s['lp'].value = [(*map(float, p), float(k)) for p, k, c in L]; s['lc'].value = [tuple(map(float, c)) for p, k, c in L]
        for (b, va, vs), n in draws+soft+[(x[0], x[1]) for x in quiet if x]: va.render(instances=n)
        if env.get('top'):
            W(self.sky, 'ivp', np.linalg.inv(vp)); g.depth_func = '<='
            for k, v in dict(eye=eye, top=env['top'], hor=env['hor'], cloud=env.get('cloud', 0.), stars=env.get('stars', 0.), time=t).items():
                if k in self.sky: self.sky[k].value = tuple(map(float, v)) if hasattr(v, '__len__') else v
            self.fs[id(self.sky)].render(gl.TRIANGLES, 3); g.depth_func = '<'
        g.copy_framebuffer(self.res, self.ms); g.disable(gl.DEPTH_TEST | gl.CULL_FACE)
        def full(p, fb, **u):
            fb.use()
            for k, v in u.items():
                if k in p: p[k].value = v
            self.fs[id(p)].render(gl.TRIANGLES, 3)
        self.hdr.use(0); full(self.paop, self.aof, t=0, px=(1/self.w, 1/self.h), tanf=(asp/f, 1/f))
        def chain(src, dst, cut=0., foc=0.):
            for i, (tx, fb) in enumerate(dst): src.use(0); full(self.blur, fb, t=0, px=(.5/src.width*1.6, .5/src.height*1.6), cut=cut if i == 0 else 0., foc=foc if i == 0 else 0.); src = tx
        chain(self.hdr, self.down, 0., float(cam.get('focus', D))); chain(self.hdr, self.blo, env.get('cut', 1.1))
        def smooth(src, i):
            tx, fb = self.up[i]; src.use(0); full(self.blur, fb, t=0, px=(1.3/src.width, 1.3/src.height), cut=0., foc=0.); return tx
        u2 = smooth(self.blo[4][0], 3); u1 = smooth(self.blo[3][0], 2); d2 = smooth(self.down[2][0], 1); d1 = smooth(self.down[1][0], 0)
        for i, x in enumerate((self.hdr, self.ao, self.blo[2][0], u1, u2, d1, d2)): x.use(i)
        full(self.post, self.out, t=0, ao=1, b1=2, b2=3, b3=4, d1=5, d2=6, px=(1/self.w, 1/self.h), focus=float(cam.get('focus', D)), dof=float(cam.get('dof', 1.)), bloom=env.get('bloom', .6),
             expo=env.get('expo', 1.), sat=env.get('sat', 1.15), vig=env.get('vig', .35), tint=tuple(env.get('tint', (1, 1, 1))), time=float(t), flash=float(flash))
        g.enable(gl.DEPTH_TEST | gl.CULL_FACE)
    def visible(self, p, size):
        """Is world point p on screen and not hidden? Returns (seen, x, y) with x, y in 0..1 from the top left."""
        q = self.vp@np.array([*p, 1.]); x, y = (q[0]/q[3]+1)/2, (q[1]/q[3]+1)/2
        if q[3] <= 0 or not (.04 < x < .96 and .05 < y < .985): return False, x, 1-y
        d = np.linalg.norm(np.array(p)-self.eye); hit = 0
        for dx, dy in ((0, 0), (.35, .1), (-.35, .1), (0, -.3), (0, .3)):
            e = size*self.vp[1, 1]**0/q[3]; px = int(np.clip((x+dx*e*.9)*self.w, 0, self.w-1)); py = int(np.clip((y+dy*e*.5)*self.h, 0, self.h-1))
            hit += abs(np.frombuffer(self.res.read((px, py, 1, 1), components=4, dtype='f2'), 'f2')[3]-d) < size*1.5
        return hit >= 3, x, 1-y
    def push(self):
        """Start an async readback; returns an older finished frame (bottom-up RGB bytes) or None."""
        b = self.pbo.pop(0); self.out.read_into(b, components=3, alignment=1); self.queue.append(b)
        return self.pop() if len(self.queue) > 2 else None
    def pop(self):
        if not self.queue: return None
        b = self.queue.pop(0); d = b.read(); self.pbo.append(b); return d
    def still(self): return np.frombuffer(self.out.read(components=3, alignment=1), np.uint8).reshape(self.h, self.w, 3)[::-1]

class Batch:
    """Collects boxes and cylinders. add(matrix, x,y,z, w,h,d, colour, material, r=bevel, taper=top/bottom size, layer, glow, rot)."""
    def __init__(self): self.rows = [[], [], [], []]; self.noshadow = [[], [], [], []]
    def add(self, M, x, y, z, w, h, d, col, mat='plain', shape='box', r=.04, taper=1., layer=0., glow=0., rot=(0, 0, 0), seed=None, cast=True):
        (self.rows if cast else self.noshadow)[Renderer.MESH[shape]].append((M, (x, y, z, *rot, w, h, d, r, *rgb(col), MATS[mat], layer, taper, glow, (x*3.1+y*5.7+z*7.3) % 10 if seed is None else seed)))
    @staticmethod
    def pack(rows):
        """All parts at once: matrix = parent @ T(offset, rotation)."""
        M = np.stack([q[0] for q in rows]); v = np.array([q[1] for q in rows], 'f8'); a, b, c = np.cos(v[:, 3:6]).T; u, w, s = np.sin(v[:, 3:6]).T; O = np.zeros((len(rows), 28), 'f4'); L = np.zeros_like(M)
        L[:, 0, 0] = b*c+w*u*s; L[:, 0, 1] = -b*s+w*u*c; L[:, 0, 2] = w*a; L[:, 1, 0] = a*s; L[:, 1, 1] = a*c; L[:, 1, 2] = -u; L[:, 2, 0] = -w*c+b*u*s; L[:, 2, 1] = w*s+b*u*c; L[:, 2, 2] = b*a; L[:, :3, 3] = v[:, :3]; L[:, 3, 3] = 1
        O[:, :16] = (M@L).transpose(0, 2, 1).reshape(-1, 16); O[:, 16:] = v[:, 6:]; return O.tobytes()
    def lock(self, M, p, q, w, d, col, taper=.08, mat='hair'):
        """Low-poly spike from p to q (hair, claws, grass)."""
        L, n = _lock(tuple(p), tuple(q)); self.add(M@L, 0, 0, 0, w, n, d, col, mat, 'lo', r=.015, taper=taper, seed=float(abs(p[0]*3+q[1]*5) % 10))

@functools.lru_cache(20000)
def _lock(p, q):
        p, q = np.array(p, 'f8'), np.array(q, 'f8'); v = q-p; n = np.linalg.norm(v); y = v/n; c = (p+q)/2
        z = np.array([c[0], 0, c[2]]) if abs(c[0])+abs(c[2]) > .05 else np.array([0, 0, 1.]); z = z-y*z.dot(y); z /= np.linalg.norm(z)+1e-9; x = np.cross(y, z)
        L = np.eye(4); L[:3, 0], L[:3, 1], L[:3, 2], L[:3, 3] = x, y, z, c
        return L, float(n)
