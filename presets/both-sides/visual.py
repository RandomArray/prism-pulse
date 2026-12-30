"""An endless spiral stair, walked on from above and from below."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, flip, candle, fall;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
uniform float run_;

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

float grain_() { return fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))); }
const float S = 3.84, TURN = 11.52, RO = 6., RI = 3.7, N = 72.;
float mat_, id_;
float map(vec3 p) {
    float r = length(p.xz), a = atan(p.z,p.x)/TAU, h = p.y-a*TURN, k = floor(h/S+.5), q = h-k*S, f = fract(a*N), off = (.5-f)*.16, arc = (f-.5)*TAU/N*r; mat_ = 0.;
    float d = max((abs(q-off)-.13)*.85,RI-r); float rim = abs(r-RI-.09); if (rim > .3) d = min(d,rim-.15); else { d = min(d,length(vec2(rim,(abs(q)-.68)*.9))-.045); d = min(d,max(length(vec2(arc,rim))-.02,abs(q)-.68)); d = min(d,max(abs(q)-.19,abs(r-RI-.03)-.05)*.85); }
    // Windows stand upright for one crowd or the other, by turns.
    if (RO-r > .35) d = min(d,RO-r-.2); else { float g = floor(a*18.)+.5, wa = (a-g/18.)*TAU*r, wy = p.y-g/18.*TURN-S*.5; wy -= S*floor(wy/S+.5); float flip = mod(g-.5,2.) < 1. ? 1. : -1., hole = arch(vec2(wa,wy*flip+.72),.42,1.5), wall = RO-r; d = min(d,max(wall,-hole)); d = min(d,length(vec2(hole-.07,wall))-.06); }
    if (r > RI-.3) for (int i=0;i<2;i++) { float way = i == 0 ? 1. : -1., M = 13., x = a*M-way*run_*.055+float(i)*.4, c = floor(x), ca = (c+.5+way*run_*.055-float(i)*.4)/M, hh = p.y-ca*TURN, kk = floor(hh/S+.5), y = hh-kk*S, da = (a-ca)*TAU*r; vec3 l = vec3(da*way,y*way-.15,(r-4.95-.25*sin(c*2.+kk))*way); float g2 = l.y < -.6 ? 1. : person(l,run_*3.2+c*2.); g2 = min(g2,max(TAU/M*.5*r-abs(da),0.)+.3); if (g2 < d) { d = g2; mat_ = 1.; id_ = mod(c,M)+kk*7.+float(i)*31.; } }
    return d;
}
vec3 dusk() { return mix(vec3(1.05,.95,.8),vec3(.07,.1,.22),candle)*(.45+1.1*knobs.w); }
void main() {
    vec2 q_ = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.0+q_.x*right+q_.y*up), c;
    float t = .05, g; vec3 p; bool out_ = false; for (int i=0;i<104;i++) { p = eye+rd*t; g = map(p); if (g < .001*t) break; t += g*.88; p = eye+rd*t; if (length(p.xz) > RO+.45) { out_ = true; break; } if (t > 60.) break; }
    vec3 air = mix(mix(vec3(.86,.78,.68),dye(.1),.18),mix(vec3(.16,.13,.16),dye(.7)*.2,.3),candle)*(.45+.8*knobs.w); air = mix(air,air*mix(vec3(1.25,1.05,.8),vec3(.8,.92,1.2),.5-.5*sin(rd.y*1.5)),.8);
    if (out_) { float k = cloud(vec3(rd.xz*2.,rd.y*2.+s_*.01)); c = mix(mix(vec3(.55,.74,1.1),dye(.6),.15)*1.2,vec3(1.3,1.2,1.05),smoothstep(.4,.7,k))*mix(vec3(1.),vec3(.06,.09,.22),candle)*(.6+.9*knobs.w); }
    else if (t > 60.) c = air; else {
        map(p); float who = mat_, id = id_, skin = part_; vec2 e = vec2(1.,-1.)*(.0009+.0006*t); vec3 n = normalize(e.xyy*map(p+e.xyy)+e.yyx*map(p+e.yyx)+e.yxy*map(p+e.yxy)+e.xxx*map(p+e.xxx));
        float r = length(p.xz), a = atan(p.z,p.x)/TAU, h = p.y-a*TURN, k = floor(h/S+.5), q = h-k*S, f = fract(a*N), st = floor(a*N); vec3 rad = vec3(p.x,0.,p.z)/r;
        float ao = clamp(map(p+n*.1)/.1,0.,1.)*.4+clamp(map(p+n*.4)/.4,0.,1.)*.35+clamp(map(p+n*1.1)/1.1,0.,1.)*.25; float gr = puff(p*2.)*.6+puff(p*8.)*.4, fine = puff(p*31.); vec3 stone = mix(vec3(.66,.56,.46),vec3(.9,.82,.7),gr)*(.82+.3*fine);
        float px = t*2./resolution.y; if (r > RO-.03) { float row = floor(p.y*2.5), br = a*60.+.5*mod(row,2.); vec2 j = vec2(min(fract(br),1.-fract(br))*.62,min(fract(p.y*2.5),1.-fract(p.y*2.5))*.4); stone *= 1.-.4*smoothstep(.014+px,.0,min(j.x,j.y))*exp(-px*20.); stone *= .85+.22*hash2(vec2(mod(floor(br),60.),row)); stone = mix(stone,stone*vec3(.95,.86,.78),.5); } else if (who < .5 && r > RI+.12) { float tint = q > 0. ? 0. : 1.; stone *= mix(vec3(1.06,.98,.88),vec3(.86,.94,1.08),tint); stone *= .9+.14*hash2(vec2(st,k)); }
        if (who > .5) stone = (skin > 1.5 ? vec3(.09,.09,.12) : skin > .5 ? vec3(.84,.66,.48) : cloth(fract(id*.381)))*(.8+.4*fine);
        // Daylight comes in at every window and fades across the shaft.
        vec3 l = vec3(0.); for (int i=-1;i<2;i++) { float ga = (floor(a*18.)+.5+float(i))/18., wy = p.y-ga*TURN-S*.5; float cy = p.y-(wy-S*floor(wy/S+.5)); vec3 w = vec3(cos(ga*TAU)*(RO-.1),cy,sin(ga*TAU)*(RO-.1))-p; float d2 = dot(w,w); l += dusk()*vec3(1.,.95,.88)*max(dot(n,w)/sqrt(d2)*.75+.25,0.)*.55/(d2+.7); }
        l += dusk()*(.36+.5*max(dot(n,-rad),0.)*smoothstep(3.,6.,r)+.22*abs(n.y))*mix(vec3(1.05,.95,.8),vec3(.8,.92,1.15),.5+.5*n.y); c = stone*l*ao;
        // Light runs along the stairs: the upper side carries the low notes, the underside the high ones.
        float pos = fract((a+k/3.)*1.5), note = tone(q > 0. ? pos*.45 : .5+pos*.45); vec3 glow = q > 0. ? mix(vec3(1.,.6,.26),dye(.07),.45) : mix(vec3(.32,.66,1.),dye(.58),.45); if (who < .5 && r < RO-.05 && r > RI) { float riser = 1.-abs(n.y); c += stone*glow*note*(.1+.75*riser+.8*exp(-(r-RI)*4.))*(.5+.8*knobs.w)*ao; } c += stone*glow*note*exp(-abs(abs(q)-.2)*2.2)*exp(-(r-RI)*.5)*.3*ao;
        if (candle > .004) { float b = floor(a*36.)+.5; vec3 cp = vec3(cos(b/36.*TAU)*(RI+.45),0.,sin(b/36.*TAU)*(RI+.45)); float base = b/36.*TURN, hh = p.y-base, kk = floor(hh/S+.5), sd = q > 0. ? 1. : -1.; cp.y = base+kk*S+sd*.36; vec3 v = cp-p; float d2 = dot(v,v); c += stone*vec3(1.,.55,.2)*candle*(.5+1.1*note)*max(dot(n,v)/sqrt(d2)*.7+.3,0.)*.34/(d2+.06)*ao; if (who < .5 && abs(r-RI-.09) < .09 && abs(abs(q)-.68) < .07) c += vec3(1.,.6,.25)*candle*pow(.5+.5*cos(fract(a*36.)*TAU+3.14159),30.)*2.; }
        c += vec3(1.,.95,.85)*pow(1.-max(dot(n,-rd),0.),4.)*.1*ao*(1.-.8*candle); c = mix(c,air,1.-exp(-pow(t*(.022+.03*knobs.y),1.7)));
    }
    // Shafts of light lean in from the windows.
    { float v = 0.; for (int i=0;i<7;i++) { float z = min(t,14.)*(float(i)+grain_())/7.; vec3 w = eye+rd*z; float a = atan(w.z,w.x)/TAU, r = length(w.xz), g2 = (floor(a*18.)+.5)/18., wy = w.y-g2*TURN-S*.5+(RO-r)*.45; wy -= S*floor(wy/S+.5); v += smoothstep(.5,.2,abs(a-g2)*TAU*r)*smoothstep(.8,.45,abs(wy))*smoothstep(2.,6.,r); } c += dusk()*vec3(1.,.9,.74)*v*.14*(.1+.9*knobs.y)*(.6+.6*puff(p*2.)); }
    c = c/(1.+.12*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class BothSides:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.flip = self.candle = self.fall = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
            self.fog = kit.noise_volume(self.gl)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.age = frame.seed, frame.seed * 300., frame.seed * 90.
        step = self.ears.hear(frame)
        pace = .22 + .3 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.flip = kit.approach(self.flip, frame.powers[0], step, 2.6)
        self.candle = kit.approach(self.candle, frame.powers[1], step, 1.9)
        self.fall = kit.approach(self.fall, frame.powers[2], step, 2.2)
        self.s += step * (self.pace - 3.2 * self.fall)
        self.age += step

    def camera(self):
        s, w = self.s, self.age
        a = -w * .045
        eye = np.array([2.5 * math.cos(a), s, 2.5 * math.sin(a)])
        look = a + math.pi + .5 * math.sin(w * .031)
        pitch = .62 * math.sin(w * .047 + .6)
        roll = math.pi * self.flip + .08 * math.sin(w * .037)
        aim = np.array([math.cos(look) * math.cos(pitch), math.sin(pitch), math.sin(look) * math.cos(pitch)])
        side = np.array([-math.sin(look), 0., math.cos(look)])
        return kit.view_basis(eye, eye + aim, side * math.sin(roll) + np.array([0., math.cos(roll), 0.]))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, flip=self.flip, candle=self.candle, fall=self.fall, run_=self.age, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return BothSides(ctx, folder)
