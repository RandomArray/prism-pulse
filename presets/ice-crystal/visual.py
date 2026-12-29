"""A single snowflake under a macro lens, growing branch by branch. No two are alike."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform float grown, fire, snow, s;
uniform vec4 plan[6];       // for each branch: how far out, how long, plate at its tip, twigs
uniform vec4 core;          // plate size, rib width, tip shape, inner ring
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float puff(vec2 p) { vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
    return mix(mix(hash2(i),hash2(i+vec2(1,0)),f.x),mix(hash2(i+vec2(0,1)),hash2(i+1.),f.x),f.y); }
float hex(vec2 p, float r) { p = abs(p); return max(p.x*.866025+p.y*.5,p.y)-r; }
// A bar from a along d (length l), narrowing toward a pointed end.
float needle(vec2 p, vec2 a, vec2 d, float l, float w) { p -= a; float x = dot(p,d), y = abs(p.x*d.y-p.y*d.x); return max(y-w*(1.-.45*clamp(x/max(l,1e-3),0.,1.)),(x-l)*.866+y*.5); }
// Fold the plane into one twelfth of the flake.
vec2 fold(vec2 p) { float a = atan(p.y,p.x), k = TAU/6.; a = abs(mod(a+k*.5,k)-k*.5); return length(p)*vec2(cos(a),sin(a)); }
// Distance to the crystal's outline, and the pattern carved into it (y).
vec2 flake(vec2 p, float grow) {
    vec2 q = fold(p); float reach = grow*1.02; const vec2 D = vec2(.5,.866025);
    float d = hex(vec2(q.y,q.x),core.x*smoothstep(0.,.3,grow)), rib = needle(q,vec2(0.),vec2(1.,0.),reach,.03*core.y); float carve = 1e3; carve = min(carve,abs(hex(vec2(q.y,q.x),core.x*.62*smoothstep(0.,.3,grow)))); carve = min(carve,abs(hex(vec2(q.y,q.x),core.x*.3))); carve = min(carve,max(q.y,q.x-reach*.96));
    d = min(d,rib); d = min(d,hex(vec2(q.y,q.x-reach+.05*core.z*grow),.05*core.z*grow+.004)); carve = min(carve,abs(hex(vec2(q.y,q.x-reach+.05*core.z*grow),.026*core.z*grow)));
    for (int i=0;i<6;i++) {
        vec4 b = plan[i]; float l = b.y*smoothstep(b.x*.92,b.x*.92+.5,reach); if (l < .003) continue; vec2 a = vec2(b.x,0.); d = min(d,needle(q,a,D,l,.021*core.y)); vec2 w = q-a; float x = dot(w,D), y = abs(w.x*D.y-w.y*D.x); carve = min(carve,max(y,max(x-l*.94,-x)));
        vec2 tip = a+D*l*.93; float plate = b.z*smoothstep(0.,.8,l/b.y); d = min(d,hex(q-tip,plate)); carve = min(carve,abs(hex(q-tip,plate*.55)));
        // Twigs at sixty degrees to the branch.
        for (int k=1;k<=2;k++) { float f = float(k)/2.7, tw = b.w*(1.-f*.72)*smoothstep(f,f+.45,l/b.y); if (tw < .003) continue; vec2 o = a+D*l*f; d = min(d,needle(q,o,vec2(1.,0.),tw,.013*core.y)); d = min(d,needle(q,o,vec2(-.5,.866025),tw,.013*core.y)); }
    }
    float ring = abs(hex(vec2(q.y,q.x),core.w))-.007; if (core.w < reach*.8) d = min(d,ring); return vec2(d,carve);
}
float height(vec2 p, vec2 f) { float in_ = clamp(-f.x/.022,0.,1.); return .02*sqrt(in_*(2.-in_))+.0085*smoothstep(.013,.002,f.y)*in_-.0035*smoothstep(.002,.012,abs(f.y-.024))*in_+.0022*(.3+1.4*knobs.y)*(puff(p*95.)+.6*puff(p*210.)-.8)*in_; }
// The blurred world behind the flake: a winter dusk full of soft lights.
vec3 scene(vec3 d) {
    vec2 p = d.xy/(abs(d.z)+.35)*1.3; vec3 c = mix(vec3(.045,.085,.19),vec3(.16,.13,.27),smoothstep(-.8,.9,p.y+.35*p.x)); c = mix(c,dye(.6+.2*p.x)*.24,.35); c += vec3(.35,.5,.75)*.22*exp(-dot(p-vec2(-.7,.6),p-vec2(-.7,.6))*1.4); c += mix(vec3(1.,.55,.28),dye(.05),.4)*.3*exp(-dot(p-vec2(.9,-.55),p-vec2(.9,-.55))*2.2)*(.7+.6*mood.x);
    for (int k=0;k<2;k++) { float z = float(k), cell = .52+.3*z; vec2 w = p+vec2(s*(.006+.005*z),time*.01*(z+1.)+z*3.); vec2 i0 = floor(w/cell); for (int y=-1;y<=1;y++) for (int x=-1;x<=1;x++) { vec2 i = i0+vec2(x,y); float h = hash2(i+z*31.); if (h > .62) continue; vec2 o = (i+.25+.5*vec2(fract(h*57.),fract(h*131.)))*cell-w; float r = .06+.12*fract(h*23.)+.04*z, l = length(o), level = tone(fract(h*7.7)*.9); c += mix(dye(fract(h*3.1)*.5+.45),vec3(1.,.85,.7),.35)*smoothstep(r,r*.82,l)*(.65+.5*smoothstep(r*.6,r*.95,l))*(.03+.2*level); } }
    return c;
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.6+q.x*right+q.y*up), c = scene(rd); float dim = 1.-.45*dot(uv-.5,uv-.5)*2.;
    // Other flakes tumble far out of focus behind.
    for (int k=0;k<7;k++) { float f = float(k), go = fract(time*(.02+.012*hash(f))+hash(f+3.)); vec2 at = vec2((hash(f+9.)-.5)*4.2+.2*sin(time*.2+f),1.5-3.*go), o = (q-at)*rot(time*.12*(hash(f+5.)-.5)+f)/(.2+.22*hash(f+6.)); if (dot(o,o) > 1.5) continue; float d = flake(o,.95).x; c += vec3(.5,.66,.95)*smoothstep(.09,-.05,d)*.085*(1.+tone(hash(f))); }
    float t = -eye.z/rd.z; vec3 p = eye+rd*t; float r = length(p.xy);
    if (t > 0. && r < 1.3) {
        vec2 f = flake(p.xy,grown); float px = t*.0016;
        c *= 1.-.3*smoothstep(.12,-.02,f.x);
        if (f.x < px*1.5) {
            vec2 e = vec2(.0022,0.); float h = height(p.xy,f); vec2 g = vec2(height(p.xy+e.xy,flake(p.xy+e.xy,grown))-h,height(p.xy+e.yx,flake(p.xy+e.yx,grown))-h)/e.x; vec3 n = normalize(vec3(-g*1.15,1.)); if (rd.z > 0.) n.z = -n.z;
            // Ice bends each color a little differently.
            float split_ = .012+.055*knobs.w+.11*fire; vec3 inside; for (int k=0;k<3;k++) { vec3 b = refract(rd,n,1./(1.31+split_*float(k-1)*1.7)); b = refract(b,normalize(vec3(g*.6,1.))*sign(n.z),1.31+split_*float(k-1)); if (dot(b,b) < .1) b = reflect(rd,n); vec3 z = scene(normalize(b+vec3(g*.5,0.))); inside[k] = z[k]; }
            float fres = .04+.96*pow(1.-max(dot(n,-rd),0.),5.); vec3 m = reflect(rd,n); vec3 key = normalize(vec3(-.5+.5*sin(s*.05),.65,.75)); vec3 back = normalize(vec3(.75,-.3+.3*sin(s*.037),.55)); vec3 b = inside*1.25+scene(m)*fres*2.;
            b += vec3(.85,.94,1.)*(pow(max(dot(m,key),0.),60.)*2.+pow(max(dot(m,key),0.),9.)*.13)+mix(vec3(1.,.72,.5),dye(.05),.4)*(pow(max(dot(m,back),0.),40.)*1.5+pow(max(dot(m,back),0.),6.)*.16);
            // Interference colors, as in a thin film, sweep outward with the kicks.
            float film = 2.4*n.x+1.8*n.y+r*2.6-time*.05; float level = tone(.04+.82*r); b += palette(film+knobs.z)*(.035+.17*knobs.w+.65*fire)*(.35+1.1*level)*(.35+length(g)*1.4); b += mix(vec3(.6,.85,1.),dye(.55),.35)*(smoothstep(.012,.002,f.y)*(.05+.32*level)+.6*echo(r,.6,5.)*(.25+length(g)));
            // Sparks of glitter.
            vec2 cell = floor(p.xy*150.); float spark = hash2(cell), tw = pow(max(sin(time*(1.+spark*2.)+spark*90.+dot(p.xy,vec2(9.))),0.),24.); b += palette(spark*3.)*step(.955,spark)*tw*(1.2+3.*mood.y+2.5*fire)*smoothstep(.55,.1,length(fract(p.xy*150.)-.5));
            float rim = smoothstep(-.013,-.001,f.x); b += vec3(.72,.88,1.)*rim*(.2+.3*level); c = mix(c,b,smoothstep(px,-px,f.x));
        } else c += vec3(.4,.6,1.)*.075*exp(-max(f.x,0.)*24.)*(1.+1.5*mood.x+2.*fire);
    }
    // Snow falls past the lens.
    for (int k=0;k<4;k++) { float z = float(k), cell = .34+.16*z; vec2 w = q+vec2(.1*sin(time*.3+z*2.+q.y*1.5)+z*3.7,time*(.13+.075*z)*(1.+snow)); vec2 i = floor(w/cell); float h = hash2(i+z*47.); if (h > .06+.55*snow) continue; vec2 o = (fract(w/cell)-.5-.5*(vec2(fract(h*61.),fract(h*177.))-.5))*cell; float rr = (.012+.017*z)*(.6+.8*fract(h*19.)), l = length(o); c += vec3(.8,.9,1.)*smoothstep(rr,rr*.35,l)*(.4-.07*z)*(.5+.7*tone(fract(h*9.)*.9)); }
    color = vec4(max(c*dim,0.),1.);
}
"""


def design(seed):
    """Choose a flake: six pairs of branches per arm and the plate at its heart."""
    rng = np.random.default_rng(int(seed * (1 << 30)))
    out = np.sort(rng.uniform(.17, .9, 6))
    out = .5 * out + .5 * np.linspace(.2, .88, 6)
    shape = rng.uniform(.5, 1.)
    long = np.minimum((1.02 - out) * rng.uniform(.4, .95, 6), .12 + .42 * shape * np.sin(np.pi * out))
    long = np.minimum(long, out * .8)
    plates = rng.uniform(.008, .034, 6) * rng.choice([.45, 1.], 6)
    # Leave gaps, so the arms read as separate feathers.
    long[rng.choice(6, 2, replace=False)] *= rng.uniform(0, .3, 2)
    twigs = long * rng.uniform(.12, .34, 6)
    core = (rng.uniform(.09, .24), rng.uniform(.75, 1.35), rng.uniform(.3, 1.35), rng.choice([9., rng.uniform(.28, .5)]))
    return np.column_stack((out, long, plates, twigs)), core


class IceCrystal:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.fire = self.snow = self.grown = 0.
        self.melting = self.held = False
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.number = frame.seed, frame.seed * 60., 0
            self.plan, self.core = design(frame.seed)
            self.grown, self.melting = .45, False
        step = self.ears.hear(frame)
        pace = .1 + 1.1 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.s += step * self.pace
        self.fire = kit.approach(self.fire, frame.powers[1], step, .6)
        self.snow = kit.approach(self.snow, frame.powers[2], step, .9)
        if frame.powers[0] > .3 and not self.held:
            self.melting = True
        self.held = frame.powers[0] > (.1 if self.held else .3)
        if self.melting:
            self.grown = max(0., self.grown - step * .75)
            if self.grown == 0.:
                self.number += 1
                self.plan, self.core = design((frame.seed + self.number * .618034) % 1.)
                self.melting = False
        else:
            self.grown = kit.approach(self.grown, 1., step, 6.) if self.grown > .3 else self.grown + step * .13

    def camera(self):
        s = self.s
        far = 1.42 + .3 * math.sin(s * .053)
        eye = np.array([.85 * math.sin(s * .067), .6 * math.sin(s * .049 + 1.), far])
        target = np.array([.3 * math.sin(s * .041), .22 * math.sin(s * .057), 0.])
        turn = s * .022
        return kit.view_basis(eye, target, (math.sin(turn), math.cos(turn), 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        if "plan" in self.view.program:
            self.view.program["plan"].write(self.plan.astype("f4").tobytes())
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), s=self.s,
                      grown=self.grown, core=self.core, fire=self.fire, snow=self.snow, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return IceCrystal(ctx, folder)
