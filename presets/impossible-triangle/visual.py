"""Impossible triangles inside impossible triangles, still joined however they turn."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, trick, neon, rush;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
uniform float zoom_;
const float R = 2.35, H = .125, S = 3.05;
vec3 V, V0, M[3], E[3]; float tint_;
float box(vec3 p, vec3 b) { p = abs(p)-b; return length(max(p,0.))+min(max(p.x,max(p.y,p.z)),0.); }
// Three square beams along x, y and z. Their lengths are chosen so that the last ends straight behind the first.
void build() { vec3 L = V0*S, p = -vec3(L.x*2.+0.,L.y,0.)/3.-vec3(0.,0.,L.z)/3.*0., q; vec3 a = vec3(0.); p = -(vec3(L.x,0.,0.)*2.+vec3(0.,L.y,0.))/3.; for (int k=0;k<3;k++) { vec3 u = k == 0 ? vec3(1.,0.,0.) : k == 1 ? vec3(0.,1.,0.) : vec3(0.,0.,1.); q = p+u*L; M[k] = (p+q)*.5; E[k] = u*L*.5+H; p = q; } }
float beam(vec3 p, int k, vec3 off) { return box(p-M[k]-off,E[k]-.022)-.022; }
float solid(vec3 p) { float d = min(beam(p,0,vec3(0.)),min(beam(p,1,vec3(0.)),beam(p,2,vec3(0.)))); if (trick < .003) d = min(d,min(beam(p,2,-V0*S),beam(p,0,V0*S))); return d; }
float slab(vec3 o, vec3 iv, int k) { vec3 a = (M[k]-o)*iv, b = abs(iv)*E[k], lo = a-b, hi = a+b; float s = max(lo.x,max(lo.y,lo.z)), e = min(hi.x,min(hi.y,hi.z)); return s > e ? 1e4 : s; }
vec3 around(vec3 d, float h) { float y = d.y*.5+.5; vec3 c = mix(vec3(.03,.03,.06),mix(vec3(.5,.6,.9),dye(h+.1),.5),smoothstep(.2,1.,y)); c += vec3(1.4,1.25,1.05)*smoothstep(.55,.75,sin(d.x*3.+d.z*2.+1.))*smoothstep(.1,.5,d.y)*.9; return c+dye(h+.4)*exp(-abs(d.y+.15)*7.)*.5; }
void main() {
    vec2 q0 = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); float f = fract(zoom_), base = floor(zoom_), r0 = length(q0); vec3 c = mix(vec3(.012,.013,.03),dye(.62)*.09,.6)*(1.3-r0*.45); { float a = atan(q0.y,q0.x), l = log(r0+.01); vec3 g = vec3(cos(a)*2.,sin(a)*2.,l*1.6-zoom_*1.37); float k = cloud(g*1.6); c += mix(dye(.7),dye(.95),puff(g*.7))*smoothstep(.45,.8,k)*.16*(.6+mood.x); }
    for (int i=0;i<7;i++) {
        float id = float(i)-base, sc = pow(R,float(i)-5.+f+.25), wob = .16+.34*knobs.y; vec2 q = rot(s_*.05+.13*sin(s_*.11+id*1.3))*q0/sc; if (dot(q,q) > 1.35+9.*trick || (trick < .003 && dot(q,q) < .03)) continue;
        float az = .785+wob*sin(s_*.17+id*.9), el = .615+wob*.55*sin(s_*.13+id*1.3); V0 = vec3(cos(el)*sin(az),sin(el),cos(el)*cos(az)); build(); az += trick*.62; el -= trick*.12; V = vec3(cos(el)*sin(az),sin(el),cos(el)*cos(az)); vec3 rt = vec3(cos(az),0.,-sin(az)), upv = cross(V,rt); q.y += .0; vec3 o = rt*q.x+upv*q.y+V*9., rd = -V, iv = 1./rd;
        float a = slab(o,iv,0), b = slab(o,iv,1), z = slab(o,iv,2), join_ = trick < .003 ? S : 0.; int k = a < b ? 0 : 1; float t = min(a,b); if (z < 1e3) { if (t > 1e3 || (k == 0 ? z < a-join_ : z < b)) { t = z; k = 2; } } if (t > 1e3) continue;
        vec3 p = o+rd*t; vec2 e = vec2(1.,-1.)*.006; vec3 n = normalize(e.xyy*solid(p+e.xyy)+e.yyx*solid(p+e.yyx)+e.yxy*solid(p+e.yxy)+e.xxx*solid(p+e.xxx)), an = abs(n), l = normalize(vec3(.35,.9,.55)); float ao = .35+.65*clamp(solid(p+n*.16)/.16,0.,1.), sh = 1., s = .03; for (int j=0;j<9;j++) { float g = solid(p+n*.012+l*s); sh = min(sh,10.*g/s); s += clamp(g,.03,.16); if (sh < .03) break; } sh = clamp(sh,0.,1.);
        float hue = id*.11; vec3 L = V0*S, base_ = an.y > .7 ? mix(vec3(.95,.9,.8),dye(hue+.1),.45) : an.x > .7 ? mix(vec3(.7,.3,.2),dye(hue+.4),.6) : mix(vec3(.15,.25,.5),dye(hue+.7),.55); vec3 rel = p-M[k]; float along = (k == 0 ? rel.x/L.x : k == 1 ? rel.y/L.y : rel.z/L.z)+.5, path_ = (float(k)+clamp(along,0.,1.))/3.; float vein = cloud(rel*3.+id); base_ *= .75+.5*vein; base_ = mix(base_,vec3(.95,.8,.5),smoothstep(.02,.0,abs(vein-.5))*.6);
        vec3 m = reflect(rd,n); float fr = .07+.93*pow(1.-max(dot(n,V),0.),5.); vec3 s1 = base_*(vec3(1.35,1.2,1.)*max(dot(n,l),0.)*sh+vec3(.3,.34,.45)*ao)*(1.-.8*neon)+around(m,hue)*(fr*1.2+.1)*ao;
        // A bright inlay runs along every beam, carrying the music round and round the triangle.
        vec3 side = abs(rel); float lat = k == 0 ? (an.y > .7 ? side.z : side.y) : k == 1 ? (an.x > .7 ? side.z : side.x) : (an.y > .7 ? side.x : side.y); float px = 2./(resolution.y*sc); bool cap = (k == 0 ? an.x : k == 1 ? an.y : an.z) > .7; float line = cap ? 0. : smoothstep(.016+px,.012,lat), glow = cap ? 0. : exp(-lat*lat*420.), nt = tone(fract(path_*2.)*.9), run = pow(.5+.5*cos(TAU*(path_*2.-s_*.12)),14.); vec3 ink = mix(vec3(1.,.75,.4),dye(hue+path_),.65); s1 += ink*(line*(.35+1.3*nt+1.6*run)+glow*(.12+.5*nt+.6*run)*(.5+1.6*neon))*(.4+1.3*knobs.w); float rimd = smoothstep(.9,.6,max(an.x,max(an.y,an.z))); s1 += ink*rimd*neon*(.8+1.5*nt);
        c = s1*smoothstep(.0,.09,sc)*mix(1.,.75,smoothstep(.6,3.,sc)); break;
    }
    c = c/(1.+.12*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class ImpossibleTriangle:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.trick = self.neon = self.rush = 0.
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
        pace = .05 + .09 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.trick = kit.approach(self.trick, frame.powers[0], step, 2.6)
        self.neon = kit.approach(self.neon, frame.powers[1], step, 1.8)
        self.rush = kit.approach(self.rush, frame.powers[2], step, 1.8)
        self.s += step * (self.pace + .45 * self.rush)
        self.age += step

    def camera(self):
        return kit.view_basis((0., 0., 9.), (0., 0., 0.), (0., 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, trick=self.trick, neon=self.neon, rush=self.rush, zoom_=self.s, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return ImpossibleTriangle(ctx, folder)
