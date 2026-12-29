"""An endless field of tumbling blocks: slate, brass and lit glass, adrift in sunlit dust."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, join, core, apart;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
vec3 stars(vec3 d, float size) {
    vec3 c = vec3(0.); for (int k=0;k<3;k++) { float f = float(k); vec3 g = d*(38.+40.*f), i = floor(g), o = fract(g)-.5; float h = hash3(i+f*9.); if (h < .94) continue; o -= (vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.6; float r = length(o-d*dot(o,d)), big = pow(fract(h*911.),7.); c += mix(vec3(.65,.8,1.),vec3(1.,.75,.5),fract(h*47.))*exp(-r*r*(1500.-900.*big)/size)*(.3+2.2*big)*(.7+.7*tone(fract(h*7.)*.9)); } return c;
}
const float GAP = 3.6; const vec3 SUN = normalize(vec3(.34,.3,1.));
vec3 amber() { return mix(vec3(1.,.6,.3),dye(.07),.35); }
vec3 cold() { return mix(vec3(.16,.3,.55),dye(.6),.35); }
mat2 lean(float z) { return rot(z*(knobs.x-.5)*.09+sin(z*.05+seed*6.)*.8); }
struct Block { float d, id, size; vec3 at, cell; mat2 L; };
mat3 pose(float h) { float loose = 1.-smoothstep(0.,.75,join), a = loose*(2.2*sin(s_*(.05+.07*h)+h*40.)), b = loose*(1.9*sin(s_*(.04+.06*fract(h*7.))+h*90.)); mat2 A = rot(a), B = rot(b); return mat3(A[0][0],A[0][1],0.,A[1][0],A[1][1],0.,0.,0.,1.)*mat3(1.,0.,0.,0.,B[0][0],B[0][1],0.,B[1][0],B[1][1]); }
Block block(vec3 p) {
    mat2 L = lean(p.z); p.xy = L*p.xy; vec3 cell = floor(p/GAP+.5), q = p-cell*GAP; float h = hash3(cell+floor(seed*90.)); if (abs(cell.x)+abs(cell.y) < .5) return Block(50.,h,1.,q,cell,L); float size = mix(min(.36+.62*pow(fract(h*13.),1.6)*(.45+1.1*knobs.y)+.1*tone(h*.9),1.),1.66,smoothstep(.3,.95,join)); if (fract(h*71.) < .45) size *= smoothstep(.1,.5,join); if (size < .02) return Block(50.,h,1.,q,cell,L);
    float round_ = length(q)-size*(1.733+1.25*apart); if (round_ > .12) return Block(round_,h,size,q,cell,L);
    mat3 M = pose(h); vec3 l = q*M;
    // Every block is eight smaller ones, pressed together until they are told to part.
    vec3 s = abs(l)-size*(.5+.36*apart); float half_ = size*(.5-.12*apart)-.012; vec3 b = abs(s)-half_+.02; float d = length(max(b,0.))+min(max(b.x,max(b.y,b.z)),0.)-.02; return Block(d,h,size,l,cell,L);
}
float walk(vec3 o, vec3 d, float t, float far, int n, out Block b) { for (int i=0;i<n;i++) { vec3 p = o+d*t; b = block(p); if (b.d < .0011*t+.0008) return t; vec3 v = p, w = d; v.xy = b.L*v.xy; w.xy = b.L*w.xy; vec3 e = ((step(vec3(0.),w)-.5)*GAP-(v-b.cell*GAP))/(w+vec3(1e-5)); float edge = min(abs(e.x),min(abs(e.y),abs(e.z)))+.04; t += max(min(b.d*.88,edge),.004); if (t > far) return 1e3; } return b.d < .02*t ? t : 1e3; }
vec3 haze(vec3 d) { float a = acos(clamp(dot(d,SUN),-1.,1.)), n = cloud(d*3.2+vec3(0.,0.,s_*.012)); return cold()*(.13+.42*n*n*(.6+.4*d.y))+amber()*(exp(-a*2.1)*.34*(.5+n)+exp(-a*7.)*.75)*(1.+.25*mood.x); }
vec3 heavens(vec3 d) { float a = acos(clamp(dot(d,SUN),-1.,1.)); return haze(d)+stars(d,1.)*.7+amber()*smoothstep(.052,.046,a)*5.; }
// A face divided again and again into panels, like the hull of something built.
vec3 panels(vec2 p, float h, out float id) { vec2 lo = vec2(-1.), hi = vec2(1.); id = h; for (int i=0;i<4;i++) { float r = fract(id*57.31+float(i)*.37), c = .3+.4*fract(r*31.); bool x = hi.x-lo.x > hi.y-lo.y; if (i > 0 && r < .42) break; if (x) { float m = mix(lo.x,hi.x,c); if (p.x < m) { hi.x = m; id = fract(id*7.13+.21); } else { lo.x = m; id = fract(id*3.77+.63); } } else { float m = mix(lo.y,hi.y,c); if (p.y < m) { hi.y = m; id = fract(id*5.91+.43); } else { lo.y = m; id = fract(id*9.17+.17); } } } vec2 g = min(p-lo,hi-p); return vec3(min(g.x,g.y),g); }
vec3 shade(vec3 o, vec3 d, float t, Block b, bool full) {
    vec3 p = o+d*t; vec2 e = vec2(1.,-1.)*(.0015+.0005*t); vec3 n = normalize(e.xyy*block(p+e.xyy).d+e.yyx*block(p+e.yyx).d+e.yxy*block(p+e.yxy).d+e.xxx*block(p+e.xxx).d), l = b.at/b.size, a = abs(l); vec2 f = a.x > a.y && a.x > a.z ? l.yz : a.y > a.z ? l.xz : l.xy; float side = a.x > a.y && a.x > a.z ? sign(l.x) : a.y > a.z ? 2.+sign(l.y) : 4.+sign(l.z), id, kind = fract(b.id*29.), level = tone(fract(b.id*3.)*.9), px = .0013*t/b.size; vec3 g = panels(clamp(f/(1.+.72*apart),-1.,1.),fract(b.id+side*.171),id); float seam = smoothstep(.009+px,.004,g.x), grit = puff(b.at*9.)*.55+puff(b.at*23.)*.45, wear = smoothstep(.55,.75,puff(b.at*3.+b.id*20.));
    float edge = smoothstep(.955,.985,max(min(a.x,a.y),min(max(a.x,a.y),a.z)))*(1.-apart); vec3 base; float rough, metal; if (kind < .56) { base = mix(vec3(.055,.06,.07),vec3(.16,.165,.175),fract(id*17.)*.35+.65*grit)*(.7+.6*grit); rough = .55+.3*grit; metal = .06; base = mix(base,vec3(.3,.31,.32),edge*.6*grit); } else if (kind < .82) { base = mix(vec3(.78,.5,.24),vec3(.62,.63,.66),step(.72,kind)); base *= .75+.35*fract(id*23.); rough = .16+.25*grit+.35*wear; metal = 1.; base = mix(base,base*vec3(.32,.26,.22),wear*.7); } else { base = vec3(.02,.03,.04); rough = .04; metal = .3; }
    base *= 1.-.75*seam*smoothstep(.02,.004,px); float ndl = max(dot(n,SUN),0.), sh = 1.; Block q; if (full && ndl > 0.) { float k = .12; for (int i=0;i<6;i++) { q = block(p+n*.03+SUN*k); sh = min(sh,9.*q.d/k+.1); if (sh < .03) break; k += clamp(q.d,.16,1.8); } sh = clamp(sh,0.,1.); } float ao = clamp(block(p+n*.3).d/.3,0.,1.)*.6+.4;
    vec3 r = normalize(reflect(d,n)+(vec3(puff(b.at*31.),puff(b.at*31.+5.),puff(b.at*31.+9.))-.5)*rough*.35), env = haze(r)*(1.2+.8*(1.-rough)); if (full && rough < .5) { Block m; float k = walk(p+n*.02,r,.06,16.,14,m); if (k < 900.) { float ink = fract(m.id*29.); env = mix(ink > .82 ? mix(cold(),amber(),fract(m.id*5.))*(.35+1.2*tone(fract(m.id*3.)*.9)+core) : ink > .56 ? vec3(.22,.15,.08) : vec3(.035),haze(r),1.-exp(-k*.07)); } }
    float fres = pow(1.-max(dot(n,-d),0.),5.), gloss = pow(max(dot(n,normalize(SUN-d)),0.),mix(400.,14.,rough)); vec3 c = base*(1.-metal)*(amber()*ndl*sh*7.+cold()*(.55+.45*n.y)*ao*3.2+amber()*max(.4-n.z*.6,0.)*.5*ao)+env*mix(vec3(.05),base,metal)*(1.+metal)*ao+env*fres*.6*(1.-rough)+amber()*gloss*sh*mix(4.,.5,rough)*mix(vec3(.4),base,metal);
    vec3 glow = mix(mix(vec3(.12,.5,1.),dye(.58),.3),amber()*vec3(1.,.8,.6),step(.55,fract(b.id*5.))); if (kind >= .82) { float depth = exp(-dot(f,f)*1.1); c += glow*(.3+2.2*level+1.8*core)*(.3+depth)*(.55+.45*fract(id*13.))*(1.-seam); } else c += glow*seam*step(.45,fract(id*41.))*(.12+1.7*level+2.2*core)*smoothstep(.03,.006,px); c += glow*core*(1.-ao)*1.2+glow*apart*pow(1.-clamp(length(l)*.7,0.,1.),2.)*3.; return mix(c,haze(d),1.-exp(-pow(t*.031,1.5)));
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.35+q.x*right+q.y*up), c; Block b; float t = walk(eye,rd,.1,44.,68,b); c = t < 900. ? shade(eye,rd,t,b,true) : heavens(rd);
    // Dust between the blocks, bright where the sun gets through.
    { float w = min(t,26.)/6., s = w*fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))), k = pow(max(dot(rd,SUN),0.),6.); vec3 sum = vec3(0.); for (int i=0;i<6;i++) { vec3 p = eye+rd*s; sum += w*puff(p*.55+vec3(0.,s_*.03,0.))*(amber()*k*.022+cold()*.0035); s += w; } c += sum; }
    c = c/(1.+.12*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class CubeVoid:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.join = self.core = self.apart = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
            self.fog = kit.noise_volume(self.gl)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.age = frame.seed, frame.seed * 400., frame.seed * 90.
        step = self.ears.hear(frame)
        pace = .5 + 1.9 * frame.knobs[3]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.join = kit.approach(self.join, frame.powers[0], step, 2.2)
        self.core = kit.approach(self.core, frame.powers[1], step, 1.2)
        self.apart = kit.approach(self.apart, frame.powers[2], step, 1.5)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        s = self.age
        eye = np.array([.28 * math.sin(s * .061), .24 * math.sin(s * .047), self.s])
        roll = .9 * math.sin(s * .023)
        return kit.view_basis(eye, eye + np.array([.22 * math.sin(s * .037), .17 * math.sin(s * .029), 1.]),
                              (math.sin(roll), math.cos(roll), 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, join=self.join, core=self.core, apart=self.apart, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return CubeVoid(ctx, folder)
