"""The true shapes of an atom: standing waves of chance, turning slowly from one state into the next."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform float s_, super_, dots, lift;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
// How close a ray passes to a segment, how far along the ray, and where on the segment.
vec3 pass_(vec3 o, vec3 d, vec3 a, vec3 b) { vec3 u = b-a, w = o-a; float du = dot(d,u), dw = dot(d,w), s = clamp((dot(u,w)-du*dw)/max(dot(u,u)-du*du,1e-5),0.,1.), t = max(dot(a+u*s-o,d),0.); return vec3(length(o+d*t-a-u*s),t,s); }
vec3 stars(vec3 d, float size) {
    vec3 c = vec3(0.); for (int k=0;k<3;k++) { float f = float(k); vec3 g = d*(38.+40.*f), i = floor(g), o = fract(g)-.5; float h = hash3(i+f*9.); if (h < .94) continue; o -= (vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.6; float r = length(o-d*dot(o,d)), big = pow(fract(h*911.),7.); c += mix(vec3(.65,.8,1.),vec3(1.,.75,.5),fract(h*47.))*exp(-r*r*(1500.-900.*big)/size)*(.3+2.2*big)*(.7+.7*tone(fract(h*7.)*.9)); } return c;
}
float grain() { return fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))); }
uniform float turn_;
uniform int from_, to_;
// Wave functions of hydrogen, in real form. Each is scaled to fill the same space and to peak near one.
float psi(vec3 p, int k) {
    float r = length(p);
    if (k == 0) { p *= 2.2; r *= 2.2; return p.z*exp(-r*.5)*1.36; }
    if (k == 1) { p *= 3.8; return (3.*p.z*p.z-dot(p,p))*exp(-length(p)/3.)*.1026; }
    if (k == 2) { p *= 3.8; return p.x*p.y*exp(-length(p)/3.)*.4105; }
    if (k == 3) { p *= 6.2; r = length(p); return p.z*(5.*p.z*p.z-3.*r*r)*exp(-r*.25)*.00582; }
    if (k == 4) { p *= 6.2; return p.x*p.y*p.z*exp(-length(p)*.25)*.0604; }
    if (k == 5) { p *= 7.2; r = length(p); return p.z*(p.x*p.x-p.y*p.y)*exp(-r*.25)*.0302; }
    if (k == 6) { p *= 8.4; r = length(p); return (12.-r)*(p.x*p.x-p.y*p.y)*exp(-r*.25)*.0161; }
    if (k == 7) { p *= 8.8; r = length(p); float z = p.z*p.z; return (35.*z*z-30.*z*r*r+3.*r*r*r*r)*exp(-r*.2)*.0000426; }
    p *= 8.8; r = length(p); float x = p.x*p.x, y = p.y*p.y; return (x*x-6.*x*y+y*y)*exp(-r*.2)*.00034;
}
float wave(vec3 p) { float a = psi(p,from_), b = psi(p,to_), w = a*cos(turn_*1.5708)+b*sin(turn_*1.5708); if (super_ > .003) { float v = 0.; for (int k=0;k<4;k++) v += psi(p,k*2+1)*cos(time*(.5+.23*float(k))+float(k)*1.6)*.62; w = mix(w,v,super_); } return w; }
vec3 plus() { return mix(vec3(.2,.75,1.),dye(.5),.6); }
vec3 minus() { return mix(vec3(1.,.35,.5),dye(.98),.6); }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.4+q.x*right+q.y*up); float b = dot(eye,rd), miss2 = dot(eye,eye)-b*b, glow = .35+1.4*knobs.w, g = grain(); vec3 c = mix(vec3(.008,.012,.03),dye(.65)*.03,.4)*(1.+1.5*exp(-miss2*.1)); float R = 5.4, e = R*R-miss2, dense = .45+1.1*knobs.y;
    // A faint lattice of light far behind gives the emptiness a scale.
    { vec2 w = vec2(atan(rd.x,rd.z)*9.,asin(rd.y)*9.); vec2 o = abs(fract(w)-.5); c += plus()*.02*(smoothstep(.02,.0,.5-max(o.x,o.y)))+stars(rd,.8)*.3; }
    if (e > 0.) {
        float lo = -b-sqrt(e), part = 2.*sqrt(e)/56., clear_ = 1.; vec3 sum = vec3(0.); for (int i=0;i<56;i++) {
            float z = lo+(float(i)+g)*part; vec3 p = eye+rd*z; float w = wave(p), d = w*w, r = length(p); if (d > .004) {
                vec3 k = w > 0. ? plus() : minus(); float level = tone(clamp(.05+r*.24,0.,.95)); vec3 h = vec3(.05,0.,0.); vec3 n = vec3(wave(p+h.xyy),wave(p+h.yxy),wave(p+h.yyx))-w; n *= -sign(w)/max(length(n),1e-5); float rim = pow(1.-abs(dot(n,rd)),2.), lit = .45+.55*max(dot(n,normalize(vec3(.4,.8,.5))),0.);
                // Surfaces of equal chance shine inside the cloud like the layers of a pearl.
                float s = sqrt(d), skin = exp(-pow((s-.17)*26.,2.))*.9+exp(-pow((s-.42)*17.,2.))*1.1+exp(-pow((s-.72)*14.,2.))*1.3; float a = 1.-exp(-(d*.3+skin*(.12+1.5*rim))*part*2.2*dense*(1.-.85*dots)); vec3 l = k*(.32*lit+.75*rim)*(.45+1.3*level)*(.8+.4*sin(s*60.))+vec3(1.)*pow(max(dot(reflect(rd,n),normalize(vec3(.4,.8,.5))),0.),24.)*skin*.45+k*echo(r,3.8,.7)*.5; sum += clear_*a*l; clear_ *= 1.-a;
                // Measured, the cloud becomes points. Where the wave is strong, more of them appear.
                if (dots > .003) { vec3 u = p*13.; vec3 id = floor(u); float when = time*1.1+hash3(id+3.)*6., life = fract(when), x = hash3(id+floor(when)*.731); if (x < d*.95) { vec3 o = fract(u)-.5-(vec3(fract(x*71.),fract(x*193.),fract(x*417.))-.5)*.4; float m = length(o-rd*dot(o,rd)); sum += clear_*dots*(k+.25)*exp(-m*m*42.)*sin(3.1416*life)*(1.1+1.6*level)*part*9.; } } }
        } c = c*clear_+sum*glow*1.6;
    }
    // The nucleus, and photons that arrive to lift the atom to its next state.
    { float r2 = max(miss2,0.); if (b < 0.) c += vec3(1.,.92,.8)*(.0035/(r2+.0012)*.3+.02/(r2+.05))*(.6+1.2*mood.x)*glow; } if (lift > .003) for (int i=0;i<5;i++) { float f = float(i), u = fract(time*.42+f*.2), a = f*2.51; vec3 dir = normalize(vec3(cos(a),.6*sin(f*1.9),sin(a))), o = dir*(6.5*(1.-u)), s = normalize(cross(dir,vec3(.2,1.,.1))); vec3 z = vec3(1e3); for (int k=0;k<6;k++) { float v = float(k)*.17; vec3 p0 = o+dir*v+s*.16*sin(v*15.-time*7.)*exp(-pow((v-.5)*2.6,2.)), p1 = o+dir*(v+.17)+s*.16*sin((v+.17)*15.-time*7.)*exp(-pow((v-.33)*2.6,2.)); vec3 y = pass_(eye,rd,p0,p1); if (y.x < z.x) z = y; } c += lift*mix(vec3(1.,.95,.7),dye(.13*f),.4)*(exp(-z.x*z.x*2500.)*1.6+exp(-z.x*z.x*130.)*.4)*smoothstep(0.,.15,u); } if (lift > .003) { float f = fract(time*.42), r = sqrt(miss2); c += plus()*lift*exp(-pow((r-f*4.6)*4.5,2.))*(1.-f)*.45; }
    c = c/(1.+.13*c); c *= 1.-.5*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


ORDER = (1, 4, 0, 6, 3, 2, 7, 5, 8)      # neighbours differ clearly in shape


class ElectronClouds:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.clock = self.super_ = self.dots = self.lift = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.age = frame.seed, frame.seed * 200., frame.seed * 90.
            self.clock = frame.seed * 99.
        step = self.ears.hear(frame)
        pace = .15 + 1. * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.super_ = kit.approach(self.super_, frame.powers[0], step, 1.5)
        self.dots = kit.approach(self.dots, frame.powers[1], step, 1.2)
        self.lift = kit.approach(self.lift, frame.powers[2], step, 0.8)
        self.s += step * self.pace
        self.clock += step * (1. + 3. * self.lift)
        self.age += step

    def camera(self):
        s = self.s
        turn, lift, far = .4 + s * .031, .3 + .4 * math.sin(s * .037), 7.3 + .6 * math.sin(s * .029)
        eye = far * np.array([math.sin(turn) * math.cos(lift), math.sin(lift), math.cos(turn) * math.cos(lift)])
        return kit.view_basis(eye, (0., 0., 0.), (.2 * math.sin(s * .033), 1., 0.))

    def states(self):
        """Which two shapes are on show, and how far the first has turned into the second."""
        place = self.clock / 11.
        k, part = int(place), min(max((place % 1. - .6) / .4, 0.), 1.)
        return dict(from_=ORDER[k % len(ORDER)], to_=ORDER[(k + 1) % len(ORDER)], turn_=part * part * (3. - 2. * part))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd),
                      s_=self.age, super_=self.super_, dots=self.dots, lift=self.lift, **self.states(), **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return ElectronClouds(ctx, folder)
