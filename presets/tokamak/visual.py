"""Flying round the inside of a fusion reactor, beside a river of plasma held by magnets."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, ignite, lines_, burst;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
uniform float run_;
const float BIG = 6., SMALL = 2.55, HOT = 1.42;
vec3 pink() { return mix(vec3(1.,.28,.62),dye(.93),.4); }
vec3 blue() { return mix(vec3(.38,.42,1.),dye(.68),.4); }
vec3 toroid(vec3 p) { float R = length(p.xz)-BIG; return vec3(length(vec2(R,p.y*.74)),atan(p.y*.74,R),atan(p.z,p.x)); }
float hull(vec3 p) { vec3 t = toroid(p); float lip = .1*smoothstep(.86,.95,cos(t.y+1.5708)); return SMALL-t.x-lip; }
float kink(vec3 t) { return .1*sin(t.y-t.z*2.+run_*.6)+burst*.42*sin(t.y*2.-t.z*3.+run_*2.6)*sin(run_*1.7+t.z*2.); }
// Light given off at a point of the plasma: hollow in the middle, bright and stringy at the edge.
vec3 plasma(vec3 p) {
    vec3 t = toroid(p); float r = t.x+kink(t), a = t.y*3.-t.z*(9.+8.*knobs.y)*1.0, edge = exp(-pow((r-HOT)*4.6,2.)), core = exp(-r*r*1.7); if (edge+core < .01) return vec3(0.); float strand = pow(.5+.5*cos(floor(9.+8.*knobs.y)*t.z-t.y*3.+run_*1.3),3.), n = puff(vec3(t.z*7.+run_*.7,t.y*2.2,r*3.))*.6+puff(vec3(t.z*19.+run_*1.9,t.y*5.,r*7.))*.4, wisps = smoothstep(.34,.72,n);
    float note = tone(fract(t.z/TAU*2.+.5)*.85); vec3 c = mix(pink(),blue(),smoothstep(HOT-.25,HOT+.3,r))*edge*(.1+.75*wisps+.8*strand*wisps)*(.55+1.4*note); c += mix(blue(),pink(),.5)*core*.05*(.6+mood.x); c += mix(vec3(1.,.72,.35),vec3(1.,.95,.85),core)*core*core*ignite*.95*(.6+.7*n); c += vec3(1.,.8,.9)*edge*pow(wisps,3.)*burst*1.7;
    float low = exp(-pow((t.y+1.5708)*3.2,2.))*exp(-pow((t.x-2.05)*3.,2.)); return c+pink()*low*(.35+.8*mood.x)*(.5+.6*n); // the exhaust streams down to the plates
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.05+q.x*right+q.y*up), c;
    float t = .02; for (int i=0;i<60;i++) { float g = hull(eye+rd*t); if (g < .002*t) break; t += g*.92; if (t > 26.) break; }
    vec3 p = eye+rd*t, a = toroid(p); vec2 e = vec2(1.,-1.)*.004; vec3 n = normalize(e.xyy*hull(p+e.xyy)+e.yyx*hull(p+e.yyx)+e.yxy*hull(p+e.yxy)+e.xxx*hull(p+e.xxx)); float px = t*2.2/resolution.y;
    // Tiles of tungsten and graphite, each set a little differently, with bolts and coolant gaps.
    float under = smoothstep(.75,.9,cos(a.y+1.5708)); vec2 w = vec2(a.z/TAU*96.,a.y/TAU*26.); w.x += .5*mod(floor(w.y),2.); vec2 i = floor(w), f = fract(w)-.5; float h = hash2(mod(i,vec2(96.,26.))), gap = max(abs(f.x),abs(f.y)), seam = smoothstep(.455-px*1.2,.485,gap), bevel = smoothstep(.38,.47,gap)*(1.-seam); vec3 side = normalize(vec3(-p.z,0.,p.x)), over = cross(n,side); n = normalize(n+((h-.5)*.09+sign(f.x)*bevel*.35*step(abs(f.y),abs(f.x)))*side+((fract(h*37.)-.5)*.09+sign(f.y)*bevel*.35*step(abs(f.x),abs(f.y)))*over);
    float brushed = puff(vec3(w.x*1.7,w.y*22.,h*9.))*.6+puff(vec3(w.x*5.,w.y*70.,1.))*.4, bolt = smoothstep(.07,.05,length(abs(f)-vec2(.0,.0)))*step(.6,fract(h*13.)); vec3 flat_ = normalize(e.xyy*hull(p+e.xyy)+e.yyx*hull(p+e.yyx)+e.yxy*hull(p+e.yxy)+e.xxx*hull(p+e.xxx)); vec3 metal = mix(vec3(.4,.39,.4),vec3(.62,.55,.5),h)*(.65+.6*brushed); metal = mix(metal,vec3(.1,.1,.11)*(.7+.6*brushed),step(.72,fract(h*7.))*(1.-under)); metal = mix(metal,vec3(.55,.42,.3)*(.6+.7*brushed),under*.6); metal *= 1.-.9*seam; metal *= 1.-.55*bolt;
    { float w = (fract(a.z/TAU*16.)-.5)*TAU/16.*(BIG+SMALL); if (length(p.xz) > BIG && length(vec2(w,p.y)) < .66) n = flat_; }
    // The nearest part of the ring lights the wall; the ring's reflection slides along it.
    vec3 ringp = normalize(vec3(p.x,0.,p.z))*BIG, l = ringp-p; float d2 = dot(l,l), note = tone(fract(a.z/TAU*2.+.5)*.85); l /= sqrt(d2); vec3 lamp = (mix(mix(pink(),blue(),.35),vec3(.95,.85,.9),.42)*(.5+1.1*note+.5*mood.x)+vec3(1.,.8,.5)*ignite*1.1+vec3(1.,.7,.85)*burst*(.5+.5*sin(run_*7.+a.z*3.)))*(.4+1.2*knobs.w); vec3 c2 = metal*lamp*max(dot(n,l),0.)*.95+metal*vec3(.02,.025,.04); vec3 m = reflect(rd,n); vec3 s = vec3(0.); for (int k=0;k<4;k++) { float z = .7+float(k)*.85; s += plasma(p+m*z)*.85; } c2 += metal*s*(.5+.9*brushed)*(.35+1.1*knobs.w)*1.5*(1.-seam);
    // Round ports along the outer wall, some with instruments watching.
    { float pa = a.z/TAU*16., pi_ = floor(pa), pf = (fract(pa)-.5)*TAU/16.*(BIG+SMALL); vec2 o = vec2(pf,p.y); float r = length(o), at = step(BIG,length(p.xz)); if (at > .5 && r < .66) { float rim = smoothstep(.5,.54,r); float bolts = smoothstep(.035,.02,abs(r-.59))*smoothstep(.75,.9,cos(atan(o.y,o.x)*12.)); vec3 glass = vec3(.01,.014,.02)+s*.8+mix(vec3(.2,.7,1.),dye(.55),.3)*smoothstep(.3,.0,r)*(.04+.35*tone(fract(pi_*.37)*.9))+lamp*pow(max(dot(m,l),0.),20.)*.3; vec3 steel = vec3(.5,.52,.55)*(lamp*max(dot(n,l),0.)*.9+s*.8+.02)*(1.-.6*bolts); c2 = mix(glass,steel,rim)*smoothstep(.66,.63,r)+c2*.2*smoothstep(.63,.66,r); } }
    c2 += pink()*under*exp(-pow((abs(a.y+1.5708)-.24)*13.,2.))*(.25+1.3*mood.x)*(.5+brushed)*(.5+knobs.w); c = c2;
    float far = min(t,16.), g = fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))), dt = far/22.; vec3 glow = vec3(0.); for (int k=0;k<22;k++) glow += plasma(eye+rd*dt*(float(k)+g))*dt; c = c*exp(-dot(glow,vec3(.12)))+glow*(.32+.85*knobs.w)*.85;
    if (lines_ > .004) { vec3 b = vec3(0.); float last = 0.; for (int k=0;k<32;k++) { float z = dt*far*0.+far*(float(k)+g)/32.; vec3 w = toroid(eye+rd*z); float sh = exp(-pow((w.x+kink(w)-1.82)*7.,2.)), ph = fract((w.y*1.-w.z*3.)/TAU*6.+.02)-.5, run = .35+.65*pow(.5+.5*sin(w.z*5.+w.y*2.-run_*2.6),4.); b += mix(vec3(.3,.9,1.),dye(.5),.35)*sh*exp(-ph*ph*260.)*run*far/32.; } c += b*lines_*3.2; }
    c = mix(c,mix(pink(),blue(),.5)*.035,1.-exp(-t*.05));
    c = c/(1.+.12*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class Tokamak:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.ignite = self.lines_ = self.burst = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
            self.fog = kit.noise_volume(self.gl)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.age = frame.seed, frame.seed * 40., frame.seed * 90.
        step = self.ears.hear(frame)
        pace = .06 + .07 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.ignite = kit.approach(self.ignite, frame.powers[0], step, 1.8)
        self.lines_ = kit.approach(self.lines_, frame.powers[1], step, 1.3)
        self.burst = kit.approach(self.burst, frame.powers[2], step, 0.9)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        a, w = self.s, self.age
        far, y = 7.75 + .16 * math.sin(w * .053), .38 * math.sin(w * .047)
        eye = np.array([far * math.cos(a), y, far * math.sin(a)])
        ahead = a + .52 + .08 * math.sin(w * .041)
        near = 6.35 + .5 * math.sin(w * .037)
        aim = np.array([near * math.cos(ahead), .25 * math.sin(w * .043) - .15, near * math.sin(ahead)])
        return kit.view_basis(eye, aim, (.12 * math.sin(w * .033), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, ignite=self.ignite, lines_=self.lines_, burst=self.burst, run_=self.age, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return Tokamak(ctx, folder)
