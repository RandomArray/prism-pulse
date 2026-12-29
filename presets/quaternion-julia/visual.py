"""A slice of a four-dimensional fractal, polished like shell, floats over a dark mirror."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, heart, gold;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
uniform vec4 seed4;         // the Julia constant
uniform float slice_;
const float FLOOR = -1.42; const vec3 KEY = normalize(vec3(.42,.86,.3));
float julia(vec3 p, out vec4 trap) { vec4 z = vec4(p,slice_), c = seed4; float dr = 1., m = dot(z,z); trap = vec4(1e3); for (int i=0;i<9;i++) { dr *= 4.*m; z = vec4(z.x*z.x-dot(z.yzw,z.yzw),2.*z.x*z.yzw)+c; m = dot(z,z); trap = min(trap,vec4(abs(z.x),abs(z.y),length(z.yz),m)); if (m > 6.) break; } return .25*sqrt(m/max(dr,1e-14))*log(max(m,1e-14)); }
// The knife passes slowly back and forth through the shape while it is open.
vec4 knife() { vec3 e = normalize(eye), n = normalize(e+vec3(e.z,.25,-e.x)*(.45+.25*sin(s_*.11))); return vec4(n,mix(1.6,.12*sin(s_*.17),smoothstep(0.,1.,heart))); }
float map(vec3 p, out vec4 trap) { float d = julia(p,trap); vec4 k = knife(); return heart > .003 ? max(d,dot(p,k.xyz)-k.w) : d; }
bool cut_(vec3 p) { vec4 k = knife(); return heart > .003 && dot(p,k.xyz)-k.w > -.004; }
float walk(vec3 o, vec3 d, int n, out vec4 trap, out float near) { near = 1.; trap = vec4(1.); float b = dot(o,d), h = b*b-dot(o,o)+2.1; if (h < 0.) return 1e3; h = sqrt(h); float t = max(-b-h,.0), far = -b+h; if (far < 0.) return 1e3; for (int i=0;i<n;i++) { float g = map(o+d*t,trap); near = min(near,g/(.02+.02*t)); if (g < .0007*t+.0003) return t; t += g*.92; if (t > far) return 1e3; } return 1e3; }
vec3 lamps(vec3 d) { float a = atan(d.x,d.z); vec3 c = mix(vec3(.05,.052,.06),vec3(.16,.18,.22),smoothstep(-.3,.6,d.y)); c += vec3(1.,.95,.88)*smoothstep(.66,.86,dot(d,KEY))*4.; c += mix(vec3(.45,.68,1.),dye(.58),.3)*smoothstep(.3,.02,abs(a+1.5))*smoothstep(.75,.45,abs(d.y-.1))*(2.4+.8*mood.x); c += mix(vec3(1.,.6,.36),dye(.08),.3)*smoothstep(.22,.02,abs(a-2.1))*smoothstep(.8,.5,abs(d.y-.05))*2.8; return c; }
vec3 ember() { return mix(vec3(1.,.42,.12),dye(.06),.35); }
vec3 shell(vec3 p, vec3 d, float t, vec4 trap, bool full) {
    vec4 q; vec2 e = vec2(1.,-1.)*(.0006+.0006*t); vec3 n; bool open_ = cut_(p); if (open_) n = knife().xyz; else n = normalize(e.xyy*map(p+e.xyy,q)+e.yyx*map(p+e.yyx,q)+e.yxy*map(p+e.yxy,q)+e.xxx*map(p+e.xxx,q));
    float ao = .15+clamp(map(p+n*.05,q)/.05,0.,1.)*.25+clamp(map(p+n*.2,q)/.2,0.,1.)*.6, k = sqrt(trap.w), face = max(dot(n,-d),0.), fres = pow(1.-face,5.); float sh = 1.; if (full) { float s = .02; for (int i=0;i<16;i++) { float g = map(p+n*.004+KEY*s,q); sh = min(sh,11.*g/s); s += clamp(g,.015,.16); if (sh < .02 || s > 1.6) break; } sh = clamp(sh,0.,1.); }
    // Growth lines, like the bands of a shell, follow the orbit of each point.
    float band = .5+.5*sin(k*21.+trap.x*7.), line_ = smoothstep(.05,.008,trap.y); vec3 pearl = mix(vec3(.86,.78,.68),mix(vec3(.1,.3,.34),dye(.5),.22),smoothstep(.25,.85,k)); pearl = mix(pearl,mix(vec3(.62,.24,.14),dye(.02),.35),smoothstep(.34,.08,trap.z)); pearl *= .78+.32*band; vec3 film = .5+.5*cos(TAU*(face*1.35+k*.9+vec3(0.,.33,.67)+knobs.z)); vec3 r = reflect(d,n), base = pearl, spec = vec3(.05)+.1*film; float metal = 0.;
    base = mix(base,vec3(1.,.7,.27),line_*.85); spec = mix(spec,vec3(1.,.72,.32),line_); metal = line_; vec3 au = vec3(1.,.66,.24)*(.82+.25*band); base = mix(base,au,gold); spec = mix(spec,au,gold); metal = mix(metal,1.,gold);
    vec3 env = lamps(r); float block = smoothstep(0.,.25,map(p+r*.18,q)+.02); vec3 c = base*(1.-metal)*(vec3(1.,.94,.86)*max(dot(n,KEY),0.)*sh*2.3+vec3(1.,.93,.86)*max(dot(n,-d),0.)*.5*ao+vec3(.42,.52,.7)*(.55+.45*n.y)*ao+vec3(.4,.27,.19)*(.5-.5*n.y)*ao); c += env*(spec+(1.-spec)*fres)*(.25+.75*block)*ao*mix(1.,1.5,metal); c += film*pow(1.-face,2.)*.2*ao*(1.-gold); c += (spec+.1)*pow(max(dot(n,normalize(KEY-d)),0.),130.)*sh*4.;
    float level = tone(clamp(k*.8,0.,1.)*.9); c += ember()*pow(1.-ao,2.5)*(.12+1.1*level)*(.4+1.3*knobs.w)*(1.+2.*gold); // light trapped in the folds
    if (open_) { vec4 u; vec3 z = p-n*.01; julia(z,u); float m = sqrt(u.w), ring = pow(.5+.5*cos(m*46.-s_*.9),5.), web = smoothstep(.05,.0,min(u.x,u.y)); vec3 ink = mix(ember(),mix(vec3(.25,.6,1.),dye(.6),.4),smoothstep(.12,.5,m)); c = ink*(.06+.75*ring*(.3+1.3*tone(clamp(m,0.,1.)*.9))+.3*web*smoothstep(.95,.5,m))*(.5+.8*knobs.w)+vec3(1.,.7,.4)*exp(-m*9.)*.8+env*(.04+fres)*.6; }
    return c;
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*2.15+q.x*right+q.y*up), c; vec4 trap; float near, t = walk(eye,rd,110,trap,near);
    float cone = 0.; { vec3 top = KEY*5.; vec3 v = eye-top; float s = clamp(-dot(v,rd),1.,9.); vec3 x = v+rd*s; float along = -dot(x,KEY), off = length(x+KEY*along); cone = exp(-pow(off/(.35+.2*along),2.)*1.4)*smoothstep(0.,1.,along)*(.5+.7*cloud(x*.9+vec3(0.,s_*.03,s_*.02))); }
    if (t < 900.) c = shell(eye+rd*t,rd,t,trap,true); else {
        c = mix(vec3(.018,.021,.03),mix(vec3(.075,.09,.125),dye(.6)*.1,.3),exp(-abs(rd.y+.05)*3.2)*(.6+.8*exp(-dot(q,q)*.5))); if (rd.y < 0.) {
            vec3 p = eye+rd*((FLOOR-eye.y)/rd.y); float r = length(p.xz), z = distance(p,eye); vec2 w = p.xz; vec3 n = normalize(vec3((puff(vec3(w*1.6,s_*.1))-.5)*.05+w.x/max(r,.1)*echo(r,1.1,2.6)*.07,1.,(puff(vec3(w*1.6+7.,s_*.1))-.5)*.05+w.y/max(r,.1)*echo(r,1.1,2.6)*.07)), m = reflect(rd,n); vec4 u; float x, k = walk(p,m,64,u,x); vec3 s = k < 900. ? shell(p+m*k,m,k+z,u,false) : lamps(m)*.6; float f = .22+.78*pow(1.-max(-rd.y,0.),4.); vec2 l = w-KEY.xz/KEY.y*FLOOR; float pool = exp(-dot(l,l)*.42), sh = 1., b = .1; if (pool > .03) { vec4 v; for (int i=0;i<12;i++) { float g = map(p+KEY*b,v); sh = min(sh,6.*g/b); b += clamp(g,.08,.5); if (sh < .02 || b > 3.4) break; } } sh = clamp(sh,0.,1.);
            vec3 lit = vec3(.16,.15,.14)*pool*(.12+.88*sh)*2.2*(.7+.6*puff(vec3(w*5.,3.))); vec3 warm = ember()*(.02+.05*tone(.12))*exp(-r*r*.5)*(1.+2.*heart+2.*gold); c = mix(lit+warm+s*f,c,1.-exp(-max(z-4.,0.)*.16)); }
        c += mix(vec3(.4,.6,1.),dye(.55),.4)*exp(-near*3.)*.05*(.4+knobs.w); }
    c += vec3(1.,.93,.82)*cone*.07*(t < 900. ? .5 : 1.);
    c = c/(1.+.12*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class QuaternionJulia:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.w = .5
        self.s = self.age = self.wheel = self.heart = self.gold = self.turn4 = 0.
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
        pace = .04 + .16 * frame.knobs[1]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.heart = kit.approach(self.heart, frame.powers[0], step, 1.8)
        self.gold = kit.approach(self.gold, frame.powers[1], step, 1.5)
        self.turn4 = kit.approach(self.turn4, frame.powers[2], step, 1.4)
        self.s += step * self.pace * (1. + 1.5 * self.turn4)
        self.w = kit.approach(self.w, frame.knobs[0], step, .8)
        self.wheel += step * .8 * self.turn4
        self.age += step

    def camera(self):
        s = self.age
        a = s * .06
        far = 3.1 + .25 * math.sin(s * .041)
        eye = np.array([far * math.sin(a), .42 + .42 * math.sin(s * .047), far * math.cos(a)])
        return kit.view_basis(eye, (0., -.08, 0.), (.03 * math.sin(s * .037), 1., 0.))

    def shape(self):
        """The Julia constant wanders on a slow path through four dimensions."""
        s = self.s
        c = [-.15, .55, .25, .1]
        for i, (start, rate) in enumerate(((.5, 1.1), (3.9, 1.7), (1.4, 1.3), (1.1, 2.3))):
            c[i] += .2 * math.cos(start + s * rate)
        return dict(seed4=tuple(c), slice_=1.1 * (self.w - .5) + .35 * math.sin(self.wheel))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, heart=self.heart, gold=self.gold, **self.shape(), **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return QuaternionJulia(ctx, folder)
