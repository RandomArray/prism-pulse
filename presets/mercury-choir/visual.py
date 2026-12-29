"""Liquid metal hangs over a pool of mercury in a round chapel. Each of ten windows sings one part of the music."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, ferro, drops, gold;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
uniform vec4 lobes[10];
uniform float heart_;
const float POOL = -1.42, GROUND = -1.72, WALL = 8.5;
vec3 pane(float i) { return mix(dye(.56+.36*sin(i*1.9)),vec3(1.,.8,.55),.3); }
// The chapel: ten tall windows between half-columns, a stone floor and an open eye in the dome.
vec3 chapel(vec3 o, vec3 d) {
    float A = dot(d.xz,d.xz), B = dot(o.xz,d.xz), C = dot(o.xz,o.xz)-WALL*WALL, t = (-B+sqrt(max(B*B-A*C,0.)))/max(A,1e-4), g = d.y < 0. ? (GROUND-o.y)/d.y : 1e3; vec3 c;
    if (g < t) { vec3 p = o+d*g; float r = length(p.xz), a = atan(p.z,p.x)/TAU*10., i = floor(a), x = fract(a)-.5; vec2 q = vec2(r*1.1,a*2.); float n = puff(vec3(p.xz*2.3,1.))*.6+puff(vec3(p.xz*9.,2.))*.4; vec2 joint = abs(fract(q)-.5); c = vec3(.15,.14,.135)*(.4+n)*(1.-.5*smoothstep(.47,.495,max(joint.x,joint.y))); c *= .5+.5*smoothstep(2.6,5.,r); float i2 = mod(i+10.,10.); c += pane(i2)*tone((i2+.5)/10.*.9)*exp(-x*x*(18.+r*3.))*smoothstep(2.6,7.5,r)*(.7+.7*n)*(.5+knobs.w); return c; }
    vec3 p = o+d*t; float y = p.y; if (y > 6.) { float up_ = (6.-o.y)/max(d.y,1e-3); vec2 h = (o+d*up_).xz; float r = length(h), a = atan(h.y,h.x)/TAU*20.; c = vec3(.3,.31,.36)*(.6+.8*smoothstep(.1,.0,abs(fract(a)-.5)-.36))*(.7+.5*fract(r*.8)); c += vec3(.7,.82,1.)*(smoothstep(2.3,2.15,r)*4.+exp(-max(r-2.2,0.)*1.)*.4); return c; }
    float a = atan(p.z,p.x)/TAU*10., i = mod(floor(a)+10.,10.), x = (fract(a)-.5)*5.34, level = tone((i+.5)/10.*.9); vec2 q = vec2(abs(x),y-.2); float n = puff(vec3(a*3.,y*1.6,3.))*.6+puff(vec3(a*13.,y*7.,5.))*.4, arch = q.y < 2.5 ? q.x-.82 : length(vec2(q.x,q.y-2.5))-.82; arch = max(arch,-q.y-.6); vec2 brick = vec2(a*5.+.5*floor(y*2.2),y*2.2); vec2 j = abs(fract(brick)-.5); vec3 stone = vec3(.17,.155,.145)*(.35+n)*(1.-.35*smoothstep(.45,.49,max(j.x,j.y)));
    float col = smoothstep(.42,.36,abs(abs(x)-2.67)); float round_ = clamp((2.67-abs(x))/.4,-1.,1.); stone = mix(stone,vec3(.25,.23,.215)*(.5+.6*n)*(.35+.65*sqrt(max(1.-round_*round_,0.))),col); vec3 ink = pane(i), light = ink*(.35+2.2*level+.3*mood.x)*(.35+1.3*knobs.w); c = stone*(.55+.35*exp(-(y+1.7)*.5)*vec3(1.,.72,.45)*1.6+light*2.4*exp(-max(arch,0.)*1.1)*smoothstep(0.,.14,arch)); c = mix(c,stone*.25,smoothstep(.16,.1,arch)*smoothstep(.0,.03,arch));
    if (arch < 0.) { vec2 g2 = vec2(x*2.4,q.y*1.6); vec2 e = abs(fract(g2)-.5); float lead = smoothstep(.44,.475,max(e.x,e.y)), h = hash2(floor(g2)+i*7.), rose_ = abs(length(vec2(x,q.y-2.3))-.42); vec3 glass = mix(ink,dye(.3+h*.5),.35)*(.55+.6*h); c = glass*(.95+4.2*level+.4*mood.x)*(.35+1.3*knobs.w)*(.75+.5*n)*(1.-.85*lead)*(1.-.8*smoothstep(.045,.03,rose_)); } return c;
}
// Distance to the nearest of 260 points spread evenly over a sphere: a spike grows from each.
float quills(vec3 p) { const float N = 260., G = 1.618034; float k = max(2.,floor(log2(max(N*TAU*.5*2.236068*(1.-p.z*p.z),1.))/log2(G+1.))), f = pow(G,k)/2.236068; vec2 F = vec2(floor(f+.5),floor(f*G+.5)), ka = 2.*F/N, kb = TAU*(fract((F+1.)*G)-(G-1.)); mat2 I = mat2(ka.y,-ka.x,kb.y,-kb.x)/(ka.y*kb.x-ka.x*kb.y); vec2 c = floor(I*vec2(atan(p.y,p.x+1e-6),p.z-1.+1./N)); float d = 8.; for (int s=0;s<4;s++) { float i = clamp(dot(F,vec2(s&1,s>>1)+c),0.,N-1.), h = TAU*fract(i*G), z = 1.-(2.*i+1.)/N; vec3 q = vec3(vec2(cos(h),sin(h))*sqrt(1.-z*z),z)-p; d = min(d,dot(q,q)); } return sqrt(d); }
float merge(float a, float b, float k) { float h = max(k-abs(a-b),0.); return min(a,b)-h*h/(4.*k); }
float map(vec3 p) { float bound = length(p*vec3(1.,1.15,1.))-2.35-.5*drops; if (bound > .3) return bound; float d = length(p*vec3(1.,1.08,1.))-heart_, k = .12+.5*knobs.y*(1.-.6*drops); for (int i=0;i<10;i++) d = merge(d,length(p-lobes[i].xyz)-lobes[i].w-.1*tone((float(i)+.5)/10.*.9),k); vec3 w = sin(p*vec3(7.,8.,6.)+vec3(s_*.7,-s_*.6,s_*.5)); d += .009*w.x*w.y*w.z; if (ferro > .003 && d < .75) { float r = length(p), m = quills(p/max(r,.01)); d -= ferro*(.03+.5*exp(-m*m*95.)*(.55+.4*mood.x+.25*sin(p.y*2.5-s_*1.2)))*smoothstep(.3,.8,r); d *= mix(1.,.42,ferro); } return d; }
float walk(vec3 o, vec3 d, float t, float far, int n) { float g = 0.; for (int i=0;i<n;i++) { g = map(o+d*t); if (g < .0009*t+.0006) return t; t += g*.9; if (t > far) return 1e3; } return g < .01 ? t : 1e3; }
vec3 normal_(vec3 p, float t) { vec2 e = vec2(1.,-1.)*(.0012+.0006*t); return normalize(e.xyy*map(p+e.xyy)+e.yyx*map(p+e.yyx)+e.yxy*map(p+e.yxy)+e.xxx*map(p+e.xxx)); }
vec3 metal() { return mix(mix(vec3(.93,.95,.98),dye(.1),.12+.35*abs(knobs.z-.5)),vec3(1.,.7,.3),gold); }
vec3 poolNormal(vec2 p) { float r = length(p); vec2 u = p/max(r,.05), g = u*(echo(r,1.3,3.)*.16+.02*sin(r*13.-s_*2.2)*exp(-r*.8)); g += (vec2(puff(vec3(p*1.5,s_*.12)),puff(vec3(p*1.5+9.,s_*.12)))-.5)*.05; return normalize(vec3(g.x,1.,g.y)); }
// What a mirror sees: the pool, its marble rim, or the chapel.
vec3 around(vec3 o, vec3 d) { if (d.y < 0.) { vec3 p = o+d*(POOL-o.y)/d.y; if (length(p.xz) < 2.8 && o.y > POOL) return chapel(p,reflect(d,poolNormal(p.xz)))*metal()*.9; } return chapel(o,d); }
vec3 body(vec3 p, vec3 d, float t, bool full) { vec3 n = normal_(p,t), r = reflect(d,n), m = metal(); float f = pow(1.-max(dot(n,-d),0.),5.); vec3 s; float k = full ? walk(p+n*.01,r,.03,4.,26) : 1e3; if (k < 900.) { vec3 q = p+r*k, n2 = normal_(q,t); s = around(q,reflect(r,n2))*m*.9; } else s = around(p,r); float ao = .5+.5*clamp(map(p+n*.18)/.18,0.,1.); return s*mix(m,vec3(1.),f)*ao*1.7+m*vec3(.03,.034,.042)*(1.2+n.y)+m*vec3(1.,.4,.1)*gold*.03; }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.75+q.x*right+q.y*up), c; float t = walk(eye,rd,2.,10.,88), pool = rd.y < 0. ? (POOL-eye.y)/rd.y : 1e3; vec3 p = eye+rd*pool; float r = length(p.xz);
    if (t < 900. && t < pool) c = body(eye+rd*t,rd,t,true); else if (r < 2.8) { vec3 n = poolNormal(p.xz), m = reflect(rd,n); float k = walk(p,m,.02,7.,56); c = (k < 900. ? body(p+m*k,m,k+pool,false) : chapel(p,m))*metal()*1.25*(.82+.18*smoothstep(2.8,2.6,r)); }
    else if (r < 3.12) { float x = (r-2.96)/.16; vec3 n = normalize(vec3(p.xz/r*x*.9,1.).xzy), m = reflect(rd,n); float v = pow(1.-abs(2.*puff(vec3(p.xz*1.8,4.))-1.),14.); c = mix(vec3(.05,.052,.058),vec3(.3,.29,.27),v*.6)*.6+chapel(p,m)*(.08+.6*pow(1.-max(dot(n,-rd),0.),4.)); }
    else { float A = dot(rd.xz,rd.xz), B = dot(eye.xz,rd.xz), D = B*B-A*(dot(eye.xz,eye.xz)-9.73), k = D > 0. ? (-B-sqrt(D))/A : -1.; vec3 h = eye+rd*k; if (k > 0. && h.y < POOL && h.y > GROUND) { float v = pow(1.-abs(2.*puff(h*1.8)-1.),14.); vec3 n = normalize(vec3(h.x,0.,h.z)); c = mix(vec3(.045,.047,.052),vec3(.2,.19,.18),v*.6)*.5+chapel(h,reflect(rd,n))*.12; } else c = chapel(eye,rd); }
    // Shafts of dusty light fall from the open eye.
    { vec3 v = eye; float s = clamp(-dot(v.xz,rd.xz)/max(dot(rd.xz,rd.xz),.01),0.,min(t,min(pool,9.))); vec3 x = v+rd*s; c += vec3(.6,.75,1.)*exp(-pow(length(x.xz)/(1.3-.05*x.y),2.)*1.6)*smoothstep(-1.6,4.,x.y+1.)*(.4+.9*puff(x*1.3+vec3(0.,-s_*.05,0.)))*.05*(t < 900. ? .5 : 1.); }
    c = c/(1.+.12*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class MercuryChoir:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.apart_ = .5
        self.s = self.age = self.ferro = self.drops = self.gold = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
            self.fog = kit.noise_volume(self.gl)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.age = frame.seed, frame.seed * 200., frame.seed * 90.
        step = self.ears.hear(frame)
        pace = .22 + .1 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.ferro = kit.approach(self.ferro, frame.powers[0], step, 1.3)
        self.drops = kit.approach(self.drops, frame.powers[1], step, 1.9)
        self.gold = kit.approach(self.gold, frame.powers[2], step, 1.7)
        self.s += step * self.pace * 2.
        self.apart_ = kit.approach(self.apart_, frame.knobs[0], step, .8)
        self.age += step

    def camera(self):
        s = self.age
        a = s * .045
        far = 5.3 + .35 * math.sin(s * .037)
        eye = np.array([far * math.sin(a), .35 + .55 * math.sin(s * .041), far * math.cos(a)])
        return kit.view_basis(eye, (0., .12, 0.), (.02 * math.sin(s * .043), 1., 0.))

    def choir(self):
        """Ten drops circle the heart of the metal, leaving it and falling back in turn."""
        w, lobes = self.s, []
        for i in range(10):
            a = i * math.tau / 10 + w * .31
            reach = .92 + .42 * math.sin(w * .9 + i * 2.4) + .55 * (self.apart_ - .5) + .55 * self.drops - .75 * self.ferro
            y = .5 * math.sin(2. * a + w * .7) + .3 * math.sin(w * .53 + i * 1.7) * (1. + self.drops)
            lobes.append((reach * math.cos(a), y, reach * math.sin(a), .31 + .09 * math.cos(i * 3. + w * .4)))
        return dict(lobes=lobes, heart_=.82 - .3 * self.drops + .12 * self.ferro + .03 * math.sin(w * .8))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, ferro=self.ferro, drops=self.drops, gold=self.gold, **self.choir(), **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return MercuryChoir(ctx, folder)
