"""A gallery where the painting on the wall shows the gallery, and the painting in that, without end."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, spiral, back, dark;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
uniform float zoom_;

float limb(vec3 p, vec3 a, vec3 b, float r) { vec3 d = b-a, q = p-a; return length(q-d*clamp(dot(q,d)/dot(d,d),0.,1.))-r; }
float soft(float a, float b, float k) { float h = max(k-abs(a-b),0.)/k; return min(a,b)-h*h*k*.25; }
// A faceless wooden figure, walking toward +x with y as its up. part_ tells its clothes from its skin.
float part_;
float person(vec3 p, float ph) {
    float near = length(p-vec3(0.,.48,0.))-.62; if (near > .25) return near;
    float s = sin(ph), k = cos(ph); vec3 hip = vec3(0.,.47,.045), f1 = vec3(.17*s,.035+.08*max(k,0.),.05), f2 = vec3(-.17*s,.035+.08*max(-k,0.),-.05), k1 = mix(hip,f1,.5)+vec3(.02+.06*max(k,0.),0.,0.), k2 = mix(hip*vec3(1.,1.,-1.),f2,.5)+vec3(.02+.06*max(-k,0.),0.,0.);
    float legs = min(min(limb(p,hip,k1,.047),limb(p,k1,f1,.034)),min(limb(p,hip*vec3(1.,1.,-1.),k2,.047),limb(p,k2,f2,.034))); legs = min(legs,min(limb(p,f1,f1+vec3(.065,-.008,0.),.026),limb(p,f2,f2+vec3(.065,-.008,0.),.026)));
    float body = limb(p*vec3(1.15,1.,.92),vec3(0.,.52,0.),vec3(.012,.69,0.),.078); body = soft(body,legs,.05); vec3 e1 = vec3(-.07*s,.58,.13), e2 = vec3(.07*s,.58,-.13); float arms = min(min(limb(p,vec3(.01,.725,.095),e1,.03),limb(p,e1,vec3(.06-.13*s,.47,.125),.024)),min(limb(p,vec3(.01,.725,-.095),e2,.03),limb(p,e2,vec3(.06+.13*s,.47,-.125),.024))); body = soft(body,arms,.04);
    float head = min((length((p-vec3(.03,.9,0.))*vec3(1.05,.82,1.2))-.07)*.85,limb(p,vec3(.01,.75,0.),vec3(.02,.84,0.),.028)); part_ = head < body ? 1. : legs < body+.012 && p.y < .5 ? 2. : 0.; return min(body,head);
}
float arch(vec2 p, float w, float h) { return p.y > h-w ? length(p-vec2(0.,h-w))-w : max(abs(p.x)-w,-p.y); }
vec3 cloth(float h) { return h < .3 ? vec3(.16,.2,.3) : h < .55 ? vec3(.42,.13,.1) : h < .8 ? vec3(.2,.25,.17) : vec3(.5,.36,.16); }

const float K = 4., A = 1.7, D = 6., F = .72, PH = D*F/K, PW = PH*A;
float box(vec3 p, vec3 b) { p = abs(p)-b; return length(max(p,0.))+min(max(p.x,max(p.y,p.z)),0.); }
float mat_;
void put(inout float d, float v, float m) { if (v < d) { d = v; mat_ = m; } }
// The room: the wall with the picture lies at z = 0 and the viewer stands at z = -6.
float map(vec3 p) {
    float d = 1e3; mat_ = 0.; put(d,-p.z,1.); put(d,p.y+2.15,2.); put(d,2.75-p.y,3.); put(d,5.6-abs(p.x),4.);
    vec2 f = abs(p.xy)-vec2(PW,PH); float rim = max(f.x,f.y); if (p.z > -.6) { float g = max(abs(rim-.13)-.13,-p.z-.1-.09*cos(clamp(rim/.26,0.,1.)*9.)*.5-.05); put(d,g*.7,5.); }
    put(d,box(p-vec3(0.,-2.02,-.03),vec3(9.,.15,.05)),6.); put(d,box(p-vec3(0.,2.52,-.06),vec3(9.,.07,.12)),6.); put(d,box(p-vec3(0.,-1.32,-.02),vec3(9.,.035,.045)),6.);
    { vec3 q = p-vec3(0.,-1.72,-2.7); float s = box(q-vec3(0.,.12,0.),vec3(1.05,.07,.27))-.03; vec3 l = vec3(abs(q.x)-.92,q.y+.16,abs(q.z)-.2); s = min(s,max(length(l.xz)-.035,abs(l.y)-.28)); put(d,s,7.); }
    { vec3 q = vec3(abs(p.x)-4.45,p.y,p.z+1.); put(d,box(q-vec3(0.,-1.6,0.),vec3(.3,.56,.3))-.02,8.); put(d,box(q-vec3(0.,-1.02,0.),vec3(.37,.05,.37)),8.); float y = q.y+.97, r = .13+.2*pow(sin(clamp(y/.95,0.,1.)*3.14159),1.3)*(1.2-y*.6)+.05*smoothstep(.75,.95,y); put(d,max(length(q.xz)-r,max(-y,y-.95))*.7,9.); }
    { vec3 q = vec3(abs(abs(p.x)-3.05),p.y-2.35,p.z+.35); put(d,min(length(vec2(length(q.xz-vec2(0.,0.))-.09,max(abs(q.y+.05)-.1,0.)))-.02,box(q-vec3(0.,.2,0.),vec3(.015,.25,.015))),10.); }
    { float s = 1.72; vec3 q = p-vec3(-2.75,-2.15,-1.75); q.xz = rot(-1.25)*q.xz; float g = person(q/s,.35)*s; if (g < d) { d = g; mat_ = 11.+part_*.1; } q = p-vec3(2.95,-2.15,-1.5); q.xz = rot(-1.95)*q.xz; s = 1.62; g = person(q/s,2.9)*s; if (g < d) { d = g; mat_ = 12.+part_*.1; } }
    return d;
}
vec3 small(vec2 p, float k) { vec3 c = mix(dye(k),vec3(.9,.8,.6),.35)*.8; for (int i=0;i<4;i++) { float f = float(i); vec2 o = vec2(hash2(vec2(k*9.,f)),hash2(vec2(f,k*7.)))*1.4-.7; float r = .15+.35*hash2(vec2(f*3.,k)); c = mix(c,dye(k+.2+.17*f)*(.5+.5*hash2(vec2(f,2.))),smoothstep(r,r-.02,length(p-o))); } return c*(.8+.3*puff(vec3(p*9.,k*3.))); }
vec3 room(vec2 w, float deep) {
    vec3 o = vec3(0.,0.,-D), rd = normalize(vec3(w*F,1.)), c; float t = 1., g; for (int i=0;i<80;i++) { g = map(o+rd*t); if (g < .0012*t) break; t += g*.92; } vec3 p = o+rd*t; map(p); float m = mat_, skin = part_;
    vec2 e = vec2(1.,-1.)*.0025; vec3 n = normalize(e.xyy*map(p+e.xyy)+e.yyx*map(p+e.yyx)+e.yxy*map(p+e.yxy)+e.xxx*map(p+e.xxx)); float ao = clamp(map(p+n*.12)/.12,0.,1.)*.45+clamp(map(p+n*.5)/.5,0.,1.)*.55, gr = puff(p*3.)*.6+puff(p*11.)*.4, fine = puff(p*37.); vec3 a = vec3(.6), wall = mix(vec3(.16,.27,.25),dye(deep)*.42,.55); float gloss = .05;
    if (m < 1.5 || (m > 3.5 && m < 4.5)) { vec2 f = m < 1.5 ? p.xy : p.zy; if (f.y > -1.3) { vec2 d = fract(vec2(f.x*2.,f.y*2.+.5*mod(floor(f.x*2.),2.)))-.5; float r = length(d*vec2(1.,.8)), pt = smoothstep(.02,-.02,abs(r-.27+.07*cos(atan(d.y,d.x)*6.))-.025)+smoothstep(.09,.06,r); a = wall*(.85+.3*fine)*(1.+.55*pt); } else { vec2 d = vec2(abs(fract(f.x*.9)-.5)/.9,abs(f.y+1.67)); float q = max(d.x-.4,d.y-.22); a = mix(vec3(.8,.76,.68),wall,.18)*(1.-.35*smoothstep(.03,.0,abs(q)))*(.93+.1*fine); }
        if (m > 3.5) { vec2 q = vec2(abs(p.z+3.)-0.,p.y-.25); vec2 b = abs(q)-vec2(.95,.75); float r = max(b.x,b.y); if (r < 0.) a = small(q*vec2(sign(p.z+3.),1.),.31+.4*step(0.,p.x)); else if (r < .13) { a = vec3(.62,.44,.16)*(.7+.5*sin(r*50.)); gloss = .3; } } }
    else if (m < 2.5) { vec2 f = p.xz; float col = floor(f.x*2.4), zig = abs(fract(f.x*2.4)-.5)*(mod(col,2.) < 1. ? 1. : 1.), v = f.y*3.+(mod(col,2.) < 1. ? 1. : -1.)*(fract(f.x*2.4)-.5)*1.1, pl = floor(v), h = hash2(vec2(col,pl)); a = mix(vec3(.3,.15,.06),vec3(.55,.32,.15),h*.6+.4*puff(vec3(f*vec2(9.,3.),h*5.)))*1.05; a *= 1.-.5*max(smoothstep(.47,.5,abs(fract(v)-.5)),smoothstep(.485,.5,zig)); gloss = .22; vec2 r = abs(f-vec2(0.,-2.3))-vec2(2.1,1.35)*(.6+.8*knobs.y); float q = max(r.x,r.y); if (q < 0.) { gloss = .0; vec2 u = f*2.2; float mo = sin(u.x*3.)*sin(u.y*3.)+.5*sin(length(fract(u*.5)-.5)*22.); a = mix(mix(vec3(.4,.07,.07),dye(deep+.45)*.45,.4),mix(vec3(.75,.58,.32),dye(deep+.6),.3),smoothstep(-.1,.1,mo)*.75); a = mix(a,vec3(.1,.09,.18),smoothstep(-.32,-.3,q)*smoothstep(-.1,-.12,q)); a *= .7+.5*fine; } }
    else if (m < 3.5) { vec2 f = abs(fract(p.xz*.7)-.5); float q = max(f.x,f.y); a = vec3(.85,.81,.73)*(1.-.35*smoothstep(.36,.38,q)*smoothstep(.45,.43,q)); }
    else if (m < 5.5) { a = mix(vec3(.75,.5,.17),vec3(.95,.74,.36),gr)*(.75+.4*fine); gloss = .45; } else if (m < 6.5) { a = vec3(.88,.84,.76); gloss = .12; } else if (m < 7.5) { a = p.y > -1.68 ? mix(vec3(.4,.1,.1),dye(deep+.9)*.5,.4)*(.8+.4*fine) : vec3(.2,.1,.05); } else if (m < 8.5) { a = mix(vec3(.55,.54,.52),vec3(.85,.83,.8),smoothstep(.35,.65,cloud(p*2.5))); gloss = .2; } else if (m < 9.5) { float y = p.y; a = mix(vec3(.12,.25,.5),dye(deep+.6)*.6,.4); a = mix(a,vec3(.92,.9,.85),smoothstep(.5,.56,puff(vec3(atan(p.z+1.,abs(p.x)-4.45)*2.5,y*7.,2.)))); gloss = .4; } else if (m < 10.5) { a = vec3(1.,.85,.6); } else { float who = floor(m); a = skin > 1.5 ? vec3(.08,.08,.1) : skin > .5 ? vec3(.84,.66,.48) : who < 11.5 ? vec3(.42,.13,.1) : vec3(.18,.24,.36); a *= .8+.4*fine; }
    // Spotlights along the wall answer the music; daylight fills the room from behind.
    float open_ = mix(1.,.1,dark); vec3 back = normalize(vec3(.25,.55,-1.)); c = a*(mix(vec3(.62,.6,.56),vec3(.05,.07,.14),dark)*ao+vec3(.85,.78,.66)*max(dot(n,back),0.)*open_*(.55+.45*ao))*(.45+.9*knobs.w);
    for (int i=0;i<3;i++) { vec3 l = vec3((float(i)-1.)*3.05,2.3,-.95); vec3 v = l-p; float d2 = dot(v,v), nt = tone(.1+.35*float(i)); vec3 lc = mix(vec3(1.,.72,.4),dye(.08+.12*float(i)),.25)*(.7+1.5*nt)*(1.+1.6*dark); v /= sqrt(d2); float cone = smoothstep(.15,.95,v.y); c += a*lc*max(dot(n,v),0.)*cone*2.6/(d2+.6)*ao*(.5+knobs.w); c += gloss*lc*pow(max(dot(reflect(rd,n),v),0.),30.)*.8; } if (m > 9.5 && m < 10.5) c = vec3(1.6,1.2,.7)*(.5+tone(.45)); c += gloss*pow(1.-max(dot(n,-rd),0.),3.)*vec3(.5,.45,.4)*open_*ao; return c;
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); float grain_ = fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))), lk = log(K), r = max(length(q),1e-4); vec2 z = vec2(log(r),atan(q.y,q.x)); float n = 0.;
    // Bent by a logarithm, the frames wind into one unbroken spiral.
    bool wound = spiral > .001 && z.x+grain_*.05 < mix(-4.5,1.3,spiral); if (wound) { float b = lk/TAU; z = vec2(z.x+b*z.y,z.y-b*z.x-b*1.2)*(1./1.); }
    z.x -= zoom_*lk; n = floor(z.x/lk); vec2 w = exp(z.x-n*lk)*vec2(cos(z.y),sin(z.y)); float m = max(abs(w.x)/A,abs(w.y)), s = floor(log(m)/lk)+1.; w *= pow(K,-s); n += s; vec3 c = room(w,wound ? .45 : .45+.17*n);
    c = c/(1.+.12*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class PictureWithin:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.spiral = self.back = self.dark = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
            self.fog = kit.noise_volume(self.gl)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.age = frame.seed, frame.seed * 60., frame.seed * 90.
        step = self.ears.hear(frame)
        pace = .055 + .09 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.spiral = kit.approach(self.spiral, frame.powers[0], step, 2.6)
        self.back = kit.approach(self.back, frame.powers[1], step, 2.0)
        self.dark = kit.approach(self.dark, frame.powers[2], step, 2.0)
        self.s += step * (self.pace - .32 * self.back)
        self.age += step

    def camera(self):
        return kit.view_basis((0., 0., -6.), (0., 0., 0.), (0., 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, spiral=self.spiral, back=self.back, dark=self.dark, zoom_=self.s % 100., **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return PictureWithin(ctx, folder)
