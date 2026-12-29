"""Drifting down a still river through a cave of flowing limestone, under thousands of glowworms."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, bloom_, veins, day_;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
float grain() { return fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))); }
float ridge(float v) { return 1.-abs(2.*v-1.); }
const float WATER = -.72;
vec2 path(float z) { return vec2(sin(z*.15+seed*6.)*1.7,.12*sin(z*.11)); }
float size_() { return .72+.55*knobs.x; }
float shell(vec3 p) { float k = size_(); vec3 q = p*k+vec3(0.,seed*4.,0.); return dot(sin(q),cos(q.yzx))/k; }
float map(vec3 p) { float g = abs(shell(p))*.72-(.07+.24*knobs.y), n = puff(p*1.7); g += .2*(n-.5)+.045*sin(p.y*7.+n*9.)*.5; vec2 v = p.xy-path(p.z); return max(g,1.02+.25*(n-.5)-length(v*vec2(.92,1.))); }
float find(vec3 o, vec3 d, float t, float far, int n) { float h = 0.; for (int i=0;i<n;i++) { h = map(o+d*t); if (h < .0014*t+.0006) return t; t += h*.72; if (t > far) return 1e3; } return h < .03*t ? t : 1e3; }
vec3 worm() { return mix(vec3(.12,.7,1.),dye(.52),.45); }
vec3 ember() { return mix(vec3(1.,.36,.1),dye(.04),.35); }
// Glowworms: points of cold light on the undersides of the rock, each with its own note.
vec3 worms(vec3 p, vec3 n, float t) {
    float hang = smoothstep(-.02,-.6,n.y)*smoothstep(-.3,.4,p.y-WATER-.2); if (hang < .01) return vec3(0.); vec3 c = vec3(0.); for (int k=0;k<2;k++) { float f = 5.5+6.*float(k); vec3 g = p*f, i = floor(g); float h = hash3(i+float(k)*7.); float there = step(.46-.2*bloom_,h*.6+.55*smoothstep(.36,.66,puff(p*.7+5.))); vec3 o = fract(g)-.5-(vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.5; float r2 = dot(o,o)/(f*f), px = .0011*t; float glow = exp(-r2/(5e-5+px*px*1.5))*(1.1e-4/(1.1e-4+px*px))*1.4+exp(-r2*330.)*.1; c += there*glow*pow(max(1.-3.2*dot(o,o),0.),2.)*(.35+1.7*tone(fract(h*9.)*.9)+1.6*bloom_)*(.75+.25*sin(s_*(.4+h)+h*40.)); } return worm()*c*hang*7.;
}
vec3 rock(vec3 p, vec3 rd, float t, bool full) {
    vec2 e = vec2(1.,-1.)*(.004+.0012*t); vec3 n = normalize(e.xyy*map(p+e.xyy)+e.yyx*map(p+e.yyx)+e.yxy*map(p+e.yxy)+e.xxx*map(p+e.xxx)); float ao = clamp(map(p+n*.12)/.12,0.,1.)*.45+clamp(map(p+n*.5)/.5,0.,1.)*.55; float fine = smoothstep(9.,2.,t); if (full) { vec3 q = p*vec3(8.,11.,8.); float b = puff(q); n = normalize(n-vec3(puff(q+vec3(.5,0.,0.))-b,puff(q+vec3(0.,.5,0.))-b,puff(q+vec3(0.,0.,.5))-b)*1.5*fine-vec3(puff(q*2.9+vec3(.5,0.,0.))-puff(q*2.9),0.,puff(q*2.9+vec3(0.,0.,.5))-puff(q*2.9))*.7*fine); }
    float layer = puff(vec3(p.x*.5,p.y*5.+1.5*puff(p*1.1),p.z*.5)), stain = puff(p*.9+9.), wet = smoothstep(.4,.62,puff(p*vec3(1.6,.5,1.6)+2.)); vec3 base = mix(vec3(.3,.235,.175),vec3(.62,.54,.43),layer); base = mix(base,vec3(.4,.2,.1),smoothstep(.52,.72,stain)*.65); base = mix(base,vec3(.2,.24,.15),smoothstep(.45,.95,n.y)*.4); base *= .55+.45*puff(p*15.)+.45*puff(p*37.); base *= 1.-.55*pow(ridge(puff(p*2.3+4.)),22.);
    // A lantern at the bow, cold light from above, and the river's glow from below.
    vec3 l = eye+fwd*.7+vec3(0.,.22,0.)-p; float r2 = dot(l,l); l /= sqrt(r2); float lamp = max(dot(n,l),0.)/(.8+r2*.42); vec3 hv = normalize(l-rd); float spec = pow(max(dot(n,hv),0.),mix(18.,110.,wet))*mix(.12,1.5,wet)/(.6+r2*.5); vec3 c = base*vec3(1.,.66,.36)*lamp*3.5*ao+vec3(1.,.75,.5)*spec*ao; float under = .5+.5*n.y; c += base*worm()*(.34+.4*mood.x+1.1*bloom_)*(.35+.65*under)*ao+base*vec3(.05,.07,.1)*(1.-under)*ao; c += pow(1.-max(dot(n,-rd),0.),4.)*worm()*.09*ao*wet;
    c += worms(p,n,t); float vein = pow(ridge(puff(p*1.15+.35*puff(p*3.3))),24.); if (veins > .003) c += ember()*vein*veins*(1.2+4.*tone(fract(p.z*.11)*.9)); c += base*ember()*veins*.12*ao;
    if (day_ > .003) { float shaft = smoothstep(.55,.72,puff(vec3(p.x*.55-p.y*.12,1.,p.z*.42))); c += base*vec3(1.,.9,.7)*day_*(shaft*2.4*max(n.y*.8+.3,0.)+.16*under)*ao; } return c;
}
vec3 mist() { return worm()*(.024+.02*mood.x+.05*bloom_)+vec3(.14,.13,.1)*day_+ember()*.03*veins; }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.25+q.x*right+q.y*up), c = mist(); float g = grain(), sea = rd.y < 0. ? (WATER-eye.y)/rd.y : 1e3, t = find(eye,rd,.05,min(sea,34.),96), end = min(min(t,sea),34.);
    if (t < sea && t < 900.) c = rock(eye+rd*t,rd,t,true); else if (sea < 34.) {
        vec3 p = eye+rd*sea; float fade = 1./(1.+sea*.25); vec2 r = vec2(puff(vec3(p.xz*2.3,s_*.18))-puff(vec3(p.xz*2.3+vec2(.2,0.),s_*.18)),puff(vec3(p.xz*2.3,s_*.18))-puff(vec3(p.xz*2.3+vec2(0.,.2),s_*.18))); vec2 bow = p.xz-eye.xz-vec2(0.,1.2); r += normalize(bow+1e-4)*sin(length(bow)*11.-s_*2.4)*(.012+.1*echo(length(bow),1.4,1.1))*exp(-length(bow)*.35); vec3 n = normalize(vec3(r.x*.55*fade,1.,r.y*.55*fade)), m = reflect(rd,n); m.y = abs(m.y)+.01; float k = find(p,m,.04,20.,52); vec3 s = k < 900. ? rock(p+m*k,m,k+sea,false) : mist(); s = mix(s,mist(),1.-exp(-k*.05)); float f = .04+.96*pow(1.-max(dot(n,-rd),0.),4.);
        // The bed shows through clear shallows.
        vec3 d = refract(rd,n,.75), bed = p+d*(.35+.5*puff(vec3(p.xz*.8,3.))); float stones = puff(vec3(bed.xz*3.1,1.))*.6+puff(vec3(bed.xz*8.,4.))*.4, web = pow(ridge(puff(vec3(bed.xz*2.6,s_*.15))),9.); vec3 l = eye+fwd*.7-bed; vec3 floor_ = mix(vec3(.16,.14,.1),vec3(.42,.36,.26),smoothstep(.35,.65,stones))*(vec3(1.,.66,.36)*3./(.6+dot(l,l)*.6)*(.55+1.4*web)+worm()*(.05+.35*bloom_)*(.6+web)+vec3(.5,.5,.4)*day_*(.3+web)); c = mix(floor_*vec3(.35,.75,.72),s,f)+worm()*echo(length(bow),1.4,1.6)*.025;
    }
    c = mix(c,mist(),1.-exp(-end*.045)); // The air: haze round the lantern, and sun through holes in the roof.
    if (day_ > .003) { float w = min(end,16.)/12., s = w*g; vec3 sum = vec3(0.); for (int i=0;i<12;i++) { vec3 p = eye+rd*s; float shaft = smoothstep(.55,.72,puff(vec3(p.x*.55-p.y*.12,1.,p.z*.42))); sum += w*(vec3(1.,.88,.66)*shaft*day_*.16*(.6+.8*puff(p*2.+vec3(0.,s_*.1,0.)))); s += w; } c += sum; }
    c = c/(1.+.12*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class GyroidCavern:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.bloom_ = self.veins = self.day_ = 0.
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
        pace = .22 + .75 * frame.knobs[3]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.bloom_ = kit.approach(self.bloom_, frame.powers[0], step, 1.4)
        self.veins = kit.approach(self.veins, frame.powers[1], step, 1.6)
        self.day_ = kit.approach(self.day_, frame.powers[2], step, 2.4)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        s, z = self.age, self.s
        here, near = self.path(z), self.path(z + 2.6)
        eye = np.array([here[0] + .12 * math.sin(s * .071), here[1] - .02 + .05 * math.sin(s * .053), z])
        aim = (near[0], near[1] + .12 + .1 * math.sin(s * .037), z + 2.6)
        return kit.view_basis(eye, aim, (.05 * math.sin(s * .043), 1., 0.))

    def path(self, z):
        """The river's course. The shader holds the same curve."""
        return math.sin(z * .15 + (self.key or 0.) * 6.) * 1.7, .12 * math.sin(z * .11)

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, bloom_=self.bloom_, veins=self.veins, day_=self.day_, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return GyroidCavern(ctx, folder)
