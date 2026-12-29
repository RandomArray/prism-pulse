"""Spheres packed inside spheres without end, carved from marble and lit from within."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, gold_, ember, breath;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
uniform float form;
vec4 trap;
// Fold space into a cell, turn it inside out through a sphere, and repeat.
float gasket(vec3 p) { float k = 1.; trap = vec4(1e3); for (int i=0;i<8;i++) { p = 2.*fract(.5*p+.5)-1.; float r = dot(p,p), f = form/max(r,1e-5); trap = min(trap,vec4(abs(p),r)); p *= f; k *= f; } return .25*abs(p.y)/k; }
// The camera carries a small clearing with it.
float world(vec3 p) { return max(gasket(p),.2-length(p-eye)); }
vec3 lamp() { return mix(vec3(1.,.8,.55),dye(.08),.35); }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.3+q.x*right+q.y*up); float t = .16, glow = 0., power = .35+1.4*knobs.w; bool hit = false; float steps = 0.; for (int i=0;i<90;i++) { vec3 p = eye+rd*t; float d = world(p); if (d < .0007*t) { hit = true; break; } glow += exp(-trap.w*9.)*min(d,.05); t += d; steps += 1.; if (t > 16.) break; }
    vec3 air = mix(vec3(.035,.045,.085),dye(.62)*.1,.45)*(1.+.8*mood.x), c = air;
    if (hit) {
        vec3 p = eye+rd*t; float e = .0006*t+.0002; world(p); vec4 tr = trap; vec2 h = vec2(1.,-1.)*e; vec3 n = normalize(h.xyy*world(p+h.xyy)+h.yyx*world(p+h.yyx)+h.yxy*world(p+h.yxy)+h.xxx*world(p+h.xxx)+1e-12); if (dot(n,rd) > 0.) n = -n; vec3 L = normalize(vec3(.55,.7,-.35)), m = reflect(rd,n); float ao = pow(clamp(tr.w*2.2,0.,1.),1.1)*(1.-steps/150.), lit = max(dot(n,L),0.), shade = 1.; float s = .02; if (lit > 0.) for (int i=0;i<16;i++) { float d = gasket(p+n*e*3.+L*s); shade = min(shade,d*12./s); if (d < .0008) { shade = 0.; break; } s += clamp(d,.015,.2); if (s > 1.6) break; }
        float vein = pow(1.-abs(2.*cloud(p*3.2+2.*tr.xyz)-1.),12.), pitch = clamp(sqrt(tr.w)*.8,0.,1.), level = tone(.05+.85*pitch); vec3 stone = mix(vec3(.74,.72,.7),dye(.3+.5*tr.x)*.8,.32)*(.7+.4*cloud(p*2.)); stone = mix(stone,vec3(.13,.13,.17),vein*.55); vec3 metal = mix(vec3(1.,.68,.26),dye(.1),.2); float leaf = max(smoothstep(.09,.05,tr.y),gold_*(.86+.14*smoothstep(.35,.6,cloud(p*5.)))); float rim = pow(1.-max(dot(n,-rd),0.),4.); vec3 near_ = lamp()*max(dot(n,-rd),0.)*.85/(1.+t*t*.7);
        c = stone*(vec3(1.,.93,.84)*lit*shade*1.25*power+air*4.5*(.6+.4*n.y)+near_*power)*ao; vec3 shine = metal*((.25+.75*lit*shade)*power*.5+near_*1.1+pow(max(dot(m,L),0.),24.)*shade*2.6+air*3.+.5*pow(.5+.5*m.y,3.)); c = mix(c,shine*mix(ao,1.,.25),clamp(leaf,0.,1.)*.92); c += vec3(.9)*pow(max(dot(m,L),0.),60.)*shade*.5+air*rim*2.;
        // Deep in the folds each depth has its own pitch and color.
        float deep = smoothstep(.2,.02,tr.w); c += dye(.35+pitch*1.1)*deep*(.1+1.9*level*level+ember*.2)*power; c += mix(vec3(1.,.28,.06),dye(.02),.2)*ember*(smoothstep(.45,.05,tr.w)*(.3+.7*mood.x)+.3*exp(-pow((tr.x-.04)*22.,2.))); c += dye(.55)*echo(t,6.,.7)*smoothstep(.12,.0,tr.z)*.7;
    }
    c = mix(air,c,exp(-t*.16)); c += (dye(.45)*(.6+1.5*mood.x)+vec3(1.,.35,.1)*ember*1.1)*glow*.3*power; c = c/(1.+.13*c); c *= 1.-.55*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class SphereCathedral:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = self.form = None
        self.s = self.age = self.gold_ = self.ember = self.breath = 0.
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
        pace = .1 + .6 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.gold_ = kit.approach(self.gold_, frame.powers[0], step, 1.3)
        self.ember = kit.approach(self.ember, frame.powers[1], step, 1.2)
        self.breath = kit.approach(self.breath, frame.powers[2], step, 1.6)
        self.s += step * self.pace
        want = 1.06 + .24 * frame.knobs[1] + self.breath * .07 * math.sin(self.age * .21)
        self.form = want if self.form is None else kit.approach(self.form, want, step, .9)
        self.age += step

    def camera(self):
        s = self.s
        eye = np.array([2.8 * math.cos(.1 + .033 * s), .4 + .22 * math.cos(.037 * s), 2.8 * math.cos(.5 + .035 * s)])
        aim = np.array([1.2 * math.cos(1.2 + .038 * s), .4 + .1 * math.cos(.022 * s), 1.2 * math.cos(2. + .054 * s)])
        return kit.view_basis(eye, aim, (.25 * math.cos(.02 * s), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, gold_=self.gold_, ember=self.ember, breath=self.breath, form=self.form, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return SphereCathedral(ctx, folder)
