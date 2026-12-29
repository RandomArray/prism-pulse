"""Flight through a room that cannot exist: right-angled dodecahedra filling hyperbolic space.

In ordinary space dodecahedra leave gaps. In hyperbolic space eight of them meet
at every corner, and there is exponentially more room the farther you look.
Points live on a hyperboloid in four dimensions. Rays are true geodesics, folded
back into a single cell by mirror reflections. The camera threads face to face
along smooth curves and never touches a strut.
"""

import math

import numpy as np

import kit

PHI = (1 + math.sqrt(5)) / 2
INRADIUS = math.acosh(1 / math.sqrt(1 - 1 / math.sqrt(5)))
METRIC = np.array([1., 1., 1., -1.])
CENTERS = np.array([v for a in (-1, 1) for b in (-1, 1) for v in ((0, a, b * PHI), (a, b * PHI, 0), (b * PHI, 0, a))]) / math.sqrt(1 + PHI ** 2)
# Each face as a unit spacelike 4-vector; the dot product with it is sinh(distance).
FACES = np.column_stack((CENTERS * math.cosh(INRADIUS), np.full(12, math.sinh(INRADIUS))))

FRAGMENT = kit.FRAME_GLSL + """
in vec2 uv;
uniform sampler2D tones;
uniform vec4 eye, right, up, fwd, echoes;
uniform vec3 mood;
uniform float width, wave_age;
out vec4 color;
const float C = %.9f, S = %.9f;     // cosh and sinh of the cell's inner radius
const vec2 G = vec2(%.9f,%.9f);     // a face direction, (0, x, y)
float lorentz(vec4 a, vec4 b) { return dot(a.xyz,b.xyz)-a.w*b.w; }
// The three faces nearest a point, by the cell's mirror symmetry.
vec4 face(vec3 p, int i) {
    vec3 s = vec3(p.x<0.?-1.:1.,p.y<0.?-1.:1.,p.z<0.?-1.:1.);
    vec3 n = i==0 ? vec3(0,G.x,G.y) : i==1 ? vec3(G.x,G.y,0) : vec3(G.y,0,G.x);
    return vec4(s*n*C,S);
}
vec3 near;      // sinh distances to those faces, sorted
float map(vec4 p) {
    vec3 a = abs(p.xyz);
    vec3 d = p.w*S-C*vec3(a.y*G.x+a.z*G.y,a.x*G.x+a.y*G.y,a.z*G.x+a.x*G.y);
    // Other faces can be close too; the runner-up on each axis covers them.
    vec3 e = p.w*S-C*vec3(-a.y*G.x+a.z*G.y,-a.x*G.x+a.y*G.y,-a.z*G.x+a.x*G.y);
    float lo = min(d.x,min(d.y,d.z)), hi = max(d.x,max(d.y,d.z)), mid = d.x+d.y+d.z-lo-hi;
    float other = min(e.x,min(e.y,e.z));
    if (other < mid) { hi = mid; mid = other; if (mid < lo) { float k = lo; lo = mid; mid = k; } }
    else hi = min(hi,other);
    near = vec3(lo,mid,hi);
    // Faces meet at right angles, so distance to an edge is Pythagorean.
    float strut = asinh(length(max(vec2(lo,mid),0.)))-width;
    float hub = asinh(length(max(near,0.)))-width*1.75;
    float k = .035, h = clamp(.5+.5*(hub-strut)/k,0.,1.);
    return mix(hub,strut,h)-k*h*(1.-h);
}
vec3 tone(float h) { return palette(h+knobs.z-.5+seed); }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.);
    vec4 p = eye, d = fwd*1.05+q.x*right+q.y*up;
    d /= sqrt(lorentz(d,d));
    float t = 0., e = 0.; vec3 glass = vec3(0.), glow = vec3(0.); float through = 1.; bool hit = false;
    float parity = 1.;
    const float FAR = 8.5;
    for (int i=0;i<96;i++) {
        e = map(p);
        if (e < .0012*(1.+t)) { hit = true; break; }
        float go = min(e*.92,.45);
        glow += exp(-e*30.)*go*exp(-t*.42)*tone(.08+.09*t);
        // Move along the geodesic. Keep the point and direction on the hyperboloid.
        float ch = cosh(go), sh = sinh(go);
        vec4 np = p*ch+d*sh; d = p*sh+d*ch; p = np;
        t += go;
        if (t > FAR) break;
        for (int k=0;k<3;k++) {
            vec4 f = face(p.xyz,k); float m = lorentz(p,f);
            if (m > 0.) {
                p -= 2.*m*f; d -= 2.*lorentz(d,f)*f; parity = -parity;
                if (powers.y > 0.) {
                    // Stained glass fills every doorway, thickest near its leading.
                    float rim = exp(-abs(near.y)*2.2);
                    vec3 pane = tone(.13*t+.21*parity+.3*near.z);
                    float cloud = .55+.45*sin(near.z*9.+near.y*6.+time*.4);
                    glass += through*pane*(.05+.2*rim*cloud+.12*mood.x)*powers.y*exp(-t*.3);
                    through *= 1.-.2*powers.y;
                }
            }
        }
        p /= sqrt(-lorentz(p,p));
        d += lorentz(d,p)*p; d /= sqrt(max(lorentz(d,d),1e-6));
    }
    vec3 haze = tone(.55)*.05+tone(.05)*.025;
    vec3 c = haze;
    if (hit) {
        vec3 mark = near;
        // Gradient in the tangent space at p.
        vec4 b[3]; vec3 g;
        b[0] = d;
        b[1] = vec4(1,0,0,0)+p*p.x; b[2] = vec4(0,1,0,0)+p*p.y;
        b[1] -= b[0]*lorentz(b[1],b[0]); b[1] /= sqrt(max(lorentz(b[1],b[1]),1e-6));
        b[2] -= b[0]*lorentz(b[2],b[0]); b[2] -= b[1]*lorentz(b[2],b[1]); b[2] /= sqrt(max(lorentz(b[2],b[2]),1e-6));
        float base = map(p), h = .0025*(1.+t*.5);
        for (int k=0;k<3;k++) g[k] = map(p+b[k]*h)-base;
        g = normalize(g+1e-9);
        float facing = max(-g.x,0.), rim = pow(1.-facing,3.);
        // Along each strut: a filament of light, inlaid rings and one band of the spectrum.
        float along = acosh(max(p.w,1.));
        float level = texture(tones,vec2(clamp(t/FAR*.85,0.,.9),.5)).r;
        vec3 metal = mix(tone(.02+.07*t),vec3(.85,.88,.95),.45);
        float key = max(dot(g,normalize(vec3(-.6,.35,.7))),0.), fill = max(dot(g,normalize(vec3(-.4,-.8,-.3))),0.);
        c = metal*(.07+.6*key)+tone(.55)*fill*.3+tone(.6)*rim*.65;
        c += vec3(1.)*pow(max(dot(reflect(vec3(1,0,0),g),normalize(vec3(-.6,.35,.7))),0.),30.)*.9;
        float knot = smoothstep(.42,.12,mark.z);
        float ringline = exp(-pow((mark.z-.52)*34.,2.))+exp(-pow((mark.z-.62)*60.,2.))*.6;
        float seam = exp(-pow((mark.x-mark.y)*42./max(width*12.,.4),2.));
        float light = (.3+1.8*level)*(.25+1.5*knobs.w);
        for (int i=0;i<4;i++) { float gap = t-echoes[i]*3.4; light += .7*exp(-gap*gap*2.2)*exp(-echoes[i]*.6)*smoothstep(0.,.2,echoes[i])*(.3+1.4*knobs.w); }
        c += tone(.08+.09*t)*(seam*1.3*(1.-knot)+ringline*1.2+knot*.5*facing)*light;
        if (powers.x > 0.) { float gap = t-wave_age*3.; c += mix(tone(.1),vec3(1.),.5)*exp(-gap*gap*5.)*powers.x*(1.+2.*seam)*1.6; }
        if (powers.z > 0.) {
            // Moss and blossoms creep along the struts.
            vec3 s = p.xyz/p.w*24.;
            float leaf = .5+.5*sin(s.x*2.+sin(s.y*3.))*sin(s.y*2.3+sin(s.z*2.))*sin(s.z*2.7+s.x);
            float grown = smoothstep(.75-.65*powers.z,.95-.5*powers.z,leaf);
            vec3 moss = mix(vec3(.05,.22,.06),vec3(.3,.6,.16),leaf)*(.25+key+fill*.6);
            c = mix(c,moss,grown*.92)+vec3(1.,.45,.65)*pow(leaf,16.)*powers.z*(1.+mood.y)*1.6;
        }
        c = mix(haze,c,exp(-pow(t*.31,2.)));
    }
    c = c*through+glass+glow*(.16+.3*mood.x)*(.25+1.5*knobs.w)*through;
    c *= 1.-.45*dot(uv-.5,uv-.5);
    color = vec4(max(c,0.),1.);
}
""" % (math.cosh(INRADIUS), math.sinh(INRADIUS), 1 / math.sqrt(1 + PHI ** 2), PHI / math.sqrt(1 + PHI ** 2))

EASE = kit.FRAME_GLSL + """
in vec2 uv;
uniform sampler2D before;
uniform float follow;
out vec4 color;
void main() {
    float level = 0.;
    for (int i=-3;i<=3;i++) level += spectrum(clamp(uv.x+float(i)*.014,0.,1.))/7.;
    color = vec4(mix(texture(before,uv).r,level,follow));
}
"""


def lorentz(a, b):
    return float((a * b * METRIC).sum())


def reflect(v, face):
    return v - 2 * lorentz(v, face) * face


class Halls:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.last = self.key = None
        self.mood = [0., 0., 0.]
        self.echoes, self.next_echo, self.kick = [100.] * 4, 0, 0.
        self.pace = None
        try:
            self.view = self.gl.screen(FRAGMENT)
            self.ease = self.gl.screen(EASE)
            self.tones = [self.gl.surface((128, 1), "f2", 1) for _ in range(2)]
        except BaseException:
            self.release()
            raise

    def _begin(self, seed):
        self.random = np.random.default_rng(int(seed * (1 << 30)))
        self.entry = int(self.random.integers(12))
        self._route()
        self.s, self.rooms, self.roll = 0., 0, 0.
        self.up = np.append(np.cross(CENTERS[self.entry], CENTERS[(self.entry + 5) % 12]), 0.)

    def _route(self):
        """A curve from the doorway we came in by to another, square to both. Straight lines are geodesics here."""
        ahead = CENTERS @ CENTERS[self.entry]
        self.exit = int(self.random.choice(np.flatnonzero(ahead < -.4)))
        reach = math.tanh(INRADIUS)
        a, b = CENTERS[self.entry] * reach, CENTERS[self.exit] * reach
        u = np.linspace(0, 1, 241)[:, None]
        # A cubic whose handles lie on each doorway's axis, so rooms join without a kink.
        flat = (1 - u) ** 3 * a + 3 * (1 - u) ** 2 * u * a * .3 + 3 * (1 - u) * u ** 2 * b * .3 + u ** 3 * b
        self.points = np.column_stack((flat, np.ones(241))) / np.sqrt(1 - (flat ** 2).sum(1))[:, None]
        chords = np.arccosh(np.maximum(1., -(self.points[1:] * self.points[:-1] * METRIC).sum(1)))
        self.length = np.concatenate(([0.], np.cumsum(chords)))

    def _place(self, s):
        p = np.array([np.interp(s, self.length, self.points[:, k]) for k in range(4)])
        return p / math.sqrt(-lorentz(p, p))

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key = frame.seed
            self._begin(frame.seed)
        step = 0. if self.last is None else max(0., min(.1, frame.time - self.last))
        self.last = frame.time
        heard = (max(frame.sub, .7 * frame.bands[0]), max(frame.hat, frame.bands[2]), frame.melody)
        for i, value in enumerate(heard):
            self.mood[i] += (value - self.mood[i]) * (1. - math.exp(-step * (3. if value > self.mood[i] else 1.1)))
        self.echoes = [min(100., age + step) for age in self.echoes]
        if frame.kick > .35 and self.kick <= .35 and min(self.echoes) > .42:
            self.echoes[self.next_echo] = 0.
            self.next_echo = (self.next_echo + 1) % 4
        self.kick = frame.kick
        pace = .06 + .42 * frame.knobs[0]
        self.pace = pace if self.pace is None else self.pace + (pace - self.pace) * (1. - math.exp(-step / .9))
        self.s += step * self.pace
        while self.s >= self.length[-1]:
            # Step through the mirror: the next room is this one reflected in the doorway.
            self.s -= self.length[-1]
            self.up = reflect(self.up, FACES[self.exit])
            self.entry = self.exit
            self.rooms += 1
            self._route()
        return step

    def camera(self, step=0.):
        """Position, right, up and forward as 4-vectors, carried along without twisting."""
        eye = self._place(self.s)
        low, high = max(0., self.s - .02), min(self.length[-1], self.s + .02)
        fwd = self._place(high) - self._place(low)
        fwd = fwd + lorentz(fwd, eye) * eye
        fwd /= math.sqrt(lorentz(fwd, fwd))
        up = self.up + lorentz(self.up, eye) * eye
        up = up - lorentz(up, fwd) * fwd
        up /= math.sqrt(lorentz(up, up))
        # The remaining direction, by completing the basis.
        basis = np.stack((eye * METRIC, fwd * METRIC, up * METRIC))
        right = np.array([(-1) ** k * np.linalg.det(np.delete(basis, k, 1)) for k in range(4)])
        right /= math.sqrt(lorentz(right, right))
        # Mirror rooms flip handedness; keep the picture continuous.
        right *= -1 if self.rooms % 2 else 1
        c, s = math.cos(.035 * step), math.sin(.035 * step)
        self.up = c * up + s * right
        return eye, right, up, fwd

    def draw(self, frame, target, history, audio):
        step = self._travel(frame)
        eye, right, up, fwd = self.camera(step)
        audio.use(0)
        self.tones.reverse()
        self.tones[0].use()
        self.tones[1].color_attachments[0].use(1)
        kit.set_frame(self.ease.program, frame, before=1, follow=1. - math.exp(-step * 3.))
        self.ease.render(vertices=3)
        target.use()
        self.tones[0].color_attachments[0].use(1)
        kit.set_frame(self.view.program, frame, tones=1, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd),
                      mood=tuple(self.mood), echoes=tuple(self.echoes), width=.035 + .11 * frame.knobs[1],
                      wave_age=frame.power_age[0])
        self.view.render(vertices=3)

    @property
    def status(self):
        return f"Room {self.rooms + 1}" if self.key is not None else None

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return Halls(ctx, folder)
