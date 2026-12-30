"""Bridges and stairs join in every direction without end, and robed walkers climb them each by their own gravity."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, tip, festival, fold;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
uniform float run_;
const float C = 7.; const vec3 SUN = normalize(vec3(.55,.72,.42));
vec3 bend(vec3 p) { if (fold > .002) { vec3 q = p-eye; q.xy = rot(fold*.045*q.z)*q.xy; q.yz = rot(fold*.02*q.x)*q.yz; p = q+eye; } return p; }
float climb(float x) { return -.72+.62*clamp((abs(x)-1.)/2.45,0.,1.)*2.; }
// A stepped bridge along x, whose own "up" is y.
float bridge(vec3 q) { float x = abs(q.x), n = (x-1.)/.175, top = x < 1. ? -.72 : -.72+(floor(n)+1.)*.0886, slope = climb(x); top = min(top,.52); float side = abs(q.z), d = max(side-.62,max(q.y-top,slope-.42-q.y)*.8); float wall = max(abs(side-.66)-.07,max(q.y-slope-.3,slope-.5-q.y)*.88); float pier = x-3.5; vec2 a = vec2(x-3.5,q.y+1.55); return max(min(d,wall),.95-x); }
float node(vec3 q) { vec3 a = abs(q); float d = max(a.x,max(a.y,a.z))-1.15; if (d > .5) return d-.1; float hole = min(min(max(length(q.yz*vec2(1.,1.))-.78,0.-9.),length(q.zx)-.78),length(q.xy)-.78); vec3 r = a-vec3(.0); float square = min(min(max(a.y,a.z)-.72,max(a.z,a.x)-.72),max(a.x,a.y)-.72); d = max(d,-min(hole,square)); d = max(d,-(max(a.x,max(a.y,a.z))-.95)); vec3 e = a-1.15; float trim = length(vec2(max(e.x,-.1)+.02,max(e.y,-.1)+.02))-.07; vec3 s = a.x > a.y ? (a.y > a.z ? a : a.xzy) : (a.x > a.z ? a.yxz : a.x > 0. ? (a.y > a.z ? a.yzx : a.zyx) : a); float edge = max(length(s.xy-1.13)-.085,s.z-1.2); return min(d,edge); }
float walker(vec3 q, float lane) { float x = C*(fract(run_*(.018+.012*fract(lane*7.))+lane)-.5), y = climb(x); vec3 p = q-vec3(x,y+.02*abs(sin(x*18.)),.24*sin(lane*40.)); float h = clamp(p.y,0.,.6), body = length(vec3(p.x,p.y-h,p.z))-mix(.16,.065,h/.6); return min(body*.8,length(p-vec3(.02,.76,0.))-.09); }
float mat_;
float map(vec3 p) {
    p = bend(p); vec3 i = floor(p/C+.5), q = p-i*C; float d = node(q); d = min(d,bridge(q)); d = min(d,bridge(q.yzx)); d = min(d,bridge(q.zxy)); mat_ = 0.; float w = min(min(walker(q,hash2(i.yz+3.)),walker(q.yzx,hash2(i.zx+17.))),walker(q.zxy,hash2(i.xy+41.))); if (w < d) { d = w; mat_ = 1.; } return d;
}
float walk(vec3 o, vec3 d, float far, int n) { float t = .05; for (int i=0;i<n;i++) { float g = map(o+d*t); if (g < .0011*t) return t; t += g*.86; if (t > far) return 1e3; } return t > far*.8 ? 1e3 : t; }
vec3 sky(vec3 d) { float k = cloud(d*2.3+vec3(0.,s_*.012,0.)); vec3 c = mix(mix(vec3(1.,.72,.5),dye(.07),.2),mix(vec3(.4,.56,.8),dye(.6),.2),smoothstep(-.5,.75,d.y)); c = mix(c,vec3(1.,.93,.86),smoothstep(.45,.75,k)*.45); return c*.92+vec3(1.,.8,.5)*pow(max(dot(d,SUN),0.),20.)*.6; }
vec3 lamp(vec3 i, float w) { float h = hash3(i+5.); return mix(vec3(1.,.6,.25),dye(.05+h*.8*festival),.3+.6*festival)*(.35+1.8*tone(fract(h*9.)*.9)+2.6*festival)*(.4+1.3*w); }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.3+q.x*right+q.y*up), c;
    float far = 46., t = walk(eye,rd,far,94); vec3 air = sky(rd);
    if (t > 900.) c = air; else {
        vec3 p = eye+rd*t; float m = 0.; vec2 e = vec2(1.,-1.)*(.0012+.0007*t); map(p); m = mat_; vec3 n = normalize(e.xyy*map(p+e.xyy)+e.yyx*map(p+e.yyx)+e.yxy*map(p+e.yxy)+e.xxx*map(p+e.xxx)), w = bend(p), i = floor(w/C+.5), q = w-i*C, a = abs(n);
        float ao = clamp(map(p+n*.12)/.12,0.,1.)*.45+clamp(map(p+n*.5)/.5,0.,1.)*.55, sh = 1.; if (t < 30.) { float s = .05; for (int k=0;k<14;k++) { float g = map(p+n*.02+SUN*s); sh = min(sh,14.*g/s); s += clamp(g,.08,.9); if (sh < .02 || s > 11.) break; } sh = clamp(sh,0.,1.); } else sh = .55;
        vec2 f = a.x > a.y && a.x > a.z ? w.yz : a.y > a.z ? w.zx : w.xy; float row = floor(f.y*2.6), px = t*2.4/resolution.y; vec2 br = vec2(f.x*1.3+.5*mod(row,2.),f.y*2.6), j = .5-abs(fract(br)-.5); float mortar = smoothstep(.03+px*2.,.0,min(j.x*2.,j.y))*exp(-px*9.), h = hash2(floor(br)+row*7.), grain = puff(w*2.2)*.6+puff(w*9.)*.4;
        vec3 stone = mix(vec3(.68,.53,.4),mix(vec3(.8,.68,.55),dye(.08),.15),h*.6+.4*grain)*(.62+.6*grain)*(1.-.4*mortar); vec3 way = a.y > max(a.x,a.z) ? vec3(1.) : a.x > a.z ? vec3(.93,.96,1.05) : vec3(1.05,.97,.92); stone *= way; if (m > .5) { float k = hash3(i+floor(q*.3)); stone = mix(vec3(.5,.07,.06),mix(vec3(.08,.16,.4),dye(k),.4),step(.5,fract(k*5.)))*1.1; }
        c = stone*(vec3(1.35,1.08,.78)*max(dot(n,SUN),0.)*sh*1.15+mix(vec3(.3,.36,.5),vec3(.62,.5,.42),.5-.5*n.y)*ao*.75); vec3 l = -q; float r = length(l); vec3 glow = lamp(i,knobs.w); c += stone*glow*(.35+.65*max(dot(n,l/r),0.))*ao*2.2/(r*r+.35); c += vec3(1.,.9,.75)*pow(1.-max(dot(n,-rd),0.),4.)*.12*ao; c = mix(c,air,1.-exp(-pow(t*(.022+.035*knobs.y),1.6)));
    }
    // A lantern hangs free in the middle of every gate.
    if (fold < .3) { vec3 o = eye/C, d = rd/C; for (int k=0;k<9;k++) { float s = (float(k)+.6)*C*.72; if (s > t+3.) break; vec3 i = floor((eye+rd*s)/C+.5), v = i*C-eye; float g = dot(v,rd), r = length(v-rd*g); if (g > 0. && g < t+.15 && abs(g-s) < C*.36) c += lamp(i,knobs.w)*(smoothstep(.15,.11,r)*1.6+.02/(r*r+.03)*.6)*exp(-pow(g*(.022+.03*knobs.y),1.6))*(1.-fold*3.3); } }
    c = c/(1.+.12*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class EndlessStairs:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.tip = self.festival = self.fold = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
            self.fog = kit.noise_volume(self.gl)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.age = frame.seed, frame.seed * 700., frame.seed * 90.
        step = self.ears.hear(frame)
        pace = .55 + .7 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.tip = kit.approach(self.tip, frame.powers[0], step, 2.4)
        self.festival = kit.approach(self.festival, frame.powers[1], step, 1.3)
        self.fold = kit.approach(self.fold, frame.powers[2], step, 2.8)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        s, w = self.s, self.age
        eye = np.array([3.5 + .7 * math.sin(s * .11), 3.5 + .6 * math.sin(s * .083 + 1.), s])
        yaw, pitch, roll = .75 * math.sin(w * .053), -.28 + .3 * math.sin(w * .041), .16 * math.sin(w * .037) + math.pi / 2 * self.tip
        aim = np.array([math.sin(yaw) * math.cos(pitch), math.sin(pitch), math.cos(yaw) * math.cos(pitch)])
        return kit.view_basis(eye, eye + aim, (math.sin(roll), math.cos(roll), 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, tip=self.tip, festival=self.festival, fold=self.fold, run_=self.age, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return EndlessStairs(ctx, folder)
