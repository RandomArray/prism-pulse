"""The Hopf fibration: a sphere in four dimensions, combed into circles that are all linked with one another."""

import math

import numpy as np

import kit

FIBERS, PIECES = 260, 200
RINGS = ((.32, 26), (.72, 44), (1.12, 58), (1.55, 62), (2.02, 44), (2.5, 26))     # latitude on the base sphere, circles

COMMON = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
uniform vec3 eye, right, up, fwd;
uniform mat4 matrix, spin;
uniform float flow, currents, gather, slow;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
vec3 space(vec3 d) { float h = d.y*.5+.5; vec3 c = mix(vec3(.004,.004,.012),mix(vec3(.02,.025,.06),dye(.65)*.06,.5),h*h); float g = exp(-pow(dot(d,normalize(vec3(.4,.8,-.3)))*2.,2.)); return c+mix(vec3(.03,.015,.05),dye(.85)*.06,.5)*g*(.6+.6*mood.x); }
"""
VERTEX = COMMON + """
in vec3 seat;       // latitude and longitude on the base sphere, and which ring
out vec3 at, side, view_; out vec2 where_; out float hue, big;
// The circle over one point of the base sphere, turned in four dimensions, then projected into ours.
vec4 circle(vec2 base, float t) { float a = base.x*.5; return spin*vec4(cos(a)*cos(t),cos(a)*sin(t),sin(a)*cos(t+base.y),sin(a)*sin(t+base.y)); }
vec3 cast_(vec4 p) { return p.xyz/(1.03-p.w); }
void main() {
    int piece = gl_VertexID/6; vec2 q = vec2[6](vec2(0,-1),vec2(1,-1),vec2(1,1),vec2(0,-1),vec2(1,1),vec2(0,1))[gl_VertexID%6]; vec2 base = seat.xy; base.x = mix(base.x+.13*sin(slow*.19+seat.z*1.3),1.5708+.22*sin(seat.y*3.),gather); base.y += slow*.05*(1.+.4*seat.z)*(mod(seat.z,2.) < 1. ? 1. : -1.);
    // More pieces where the circle swings close to the pole and grows.
    float t = (float(piece)+q.x)/PIECES.*TAU, e = .012; vec4 here = circle(base,t); vec3 p = cast_(here), d = cast_(circle(base,t+e))-cast_(circle(base,t-e)); big = length(p); vec3 v = normalize(p-eye); side = normalize(cross(d,v)); float wide = (.005+.017*knobs.y)*(1.+.3*big); at = p+side*q.y*wide; view_ = v; where_ = vec2(q.y,t); hue = seat.y/TAU; gl_Position = matrix*vec4(at,1.); if (big > 16.) gl_Position = vec4(2.,2.,2.,1.); big = smoothstep(14.,5.,big);
}
""".replace("PIECES", str(PIECES))
FRAGMENT = COMMON + """
in vec3 at, side, view_; in vec2 where_; in float hue, big; out vec4 color;
void main() {
    float x = clamp(where_.x,-1.,1.); vec3 n = normalize(normalize(side)*x-normalize(view_)*sqrt(1.-x*x+1e-4)), v = normalize(view_), m = reflect(v,n); float level = tone(.05+.85*abs(fract(hue)*2.-1.)); vec3 base = dye(hue+.05*sin(where_.y)); vec3 l = normalize(vec3(.4,.9,.35)), heart = -normalize(at+1e-4);
    vec3 c = base*(.1+.55*max(dot(n,l),0.)+.4*max(dot(n,heart),0.)/(.5+dot(at,at)*.3)); c += vec3(1.,.95,.9)*(pow(max(dot(m,l),0.),60.)*1.3+pow(max(dot(m,normalize(vec3(-.8,.2,.4))),0.),30.)*.4)*(.4+knobs.w); c += mix(vec3(.5,.7,1.),base,.5)*pow(1.-max(dot(n,-v),0.),3.)*.5;
    // Light runs around every circle in step with its neighbors.
    float run = fract(where_.y/TAU-flow*.09+hue*2.), pulse_ = exp(-pow((run-.5)*9.,2.)), beads = pow(.5+.5*sin(where_.y*9.-flow*3.+hue*TAU*3.),12.); vec3 hot = mix(base,vec3(1.),.35); c += hot*(pulse_*(.25+1.5*level)+.3+1.1*level*level+.8*echo(length(at),2.2,1.1)+currents*(beads*2.2+pulse_*1.6))*(.25+1.1*knobs.w)*(.6+.4*sqrt(1.-x*x+1e-4)); float t = length(at-eye); color = vec4(mix(space(v),c,exp(-pow(t*.105,2.))*big),1.);
}
"""
BACK = COMMON + """
in vec2 uv; uniform float zoom; out vec4 color;
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
void main() { vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 d = normalize(fwd*zoom+q.x*right+q.y*up), c = space(d); for (int k=0;k<2;k++) { vec3 g = d*(40.+50.*float(k)), i = floor(g), o = fract(g)-.5; float h = hash3(i+float(k)*9.); if (h < .95) continue; o -= (vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.6; float r = length(o-d*dot(o,d)); c += vec3(.7,.8,1.)*exp(-r*r*1500.)*(.2+pow(fract(h*911.),6.)*1.6)*(.5+tone(fract(h*7.)*.9)); } float b = length(cross(-eye,d)); c += dye(.55)*.05*exp(-b*b*.55)*(1.+1.5*mood.x)*(.4+1.2*knobs.w); color = vec4(c,1.); }
"""


def seats():
    """Where the circles stand on the base sphere: evenly around each of several rings."""
    out = [(lat, math.tau * (i + .5 * (ring % 2)) / count, ring) for ring, (lat, count) in enumerate(RINGS) for i in range(count)]
    return np.array(out, "f4")


def turn4(a, b, c):
    """A rotation in four dimensions: by a in x-w, by b in y-z and by c in x-y."""
    out = np.eye(4)
    for angle, i, j in ((a, 0, 3), (b, 1, 2), (c, 0, 1)):
        plane = np.eye(4)
        plane[i, i] = plane[j, j] = math.cos(angle)
        plane[i, j], plane[j, i] = -math.sin(angle), math.sin(angle)
        out = plane @ out
    return out


class HopfFibration:
    def __init__(self, ctx, folder):
        self.ctx = ctx
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.slow = self.flow = self.angle = self.fast = self.currents = self.gather = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.back = self.gl.screen(BACK)
            self.program = self.gl.program(VERTEX, FRAGMENT)
            self.seats = self.gl.keep(ctx.buffer(seats().tobytes()))
            self.rings = self.gl.keep(ctx.vertex_array(self.program, [(self.seats, "3f/i", "seat")]))
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.slow, self.angle = frame.seed, frame.seed * 90., frame.seed * 60., frame.seed * 6.
        step = self.ears.hear(frame)
        pace = .04 + .34 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.fast = kit.approach(self.fast, frame.powers[0], step, .9)
        self.currents = kit.approach(self.currents, frame.powers[1], step, .6)
        self.gather = kit.approach(self.gather, frame.powers[2], step, 1.6)
        self.s += step
        self.slow += step * (.4 + 2. * self.pace)
        self.flow += step * (1. + 1.5 * self.currents)
        self.angle += step * (self.pace * .55 + .8 * self.fast)

    def camera(self):
        s = self.s
        angle, far = s * .037, 5.4 + .9 * math.sin(s * .051)
        lift = .55 * math.sin(s * .043)
        eye = far * np.array([math.cos(lift) * math.sin(angle), math.sin(lift), math.cos(lift) * math.cos(angle)])
        return kit.view_basis(eye, (0., 0., 0.), (.25 * math.sin(s * .033), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        ctx, (width, height), zoom = self.ctx, frame.size, 1.55
        matrix = kit.perspective(2 * math.degrees(math.atan(1 / zoom)), width / height, .05, 60.) @ kit.look_at(eye, eye + fwd, up)
        # Swinging from side to side in x-w brings each circle past the pole, where it opens into a line.
        spin = turn4(.95 * math.sin(self.angle * .7), self.angle * .43, self.angle * .31)
        shared = dict(heard, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), matrix=matrix, spin=spin,
                      flow=self.flow, slow=self.slow, currents=self.currents, gather=self.gather, zoom=zoom)
        ctx.disable(ctx.DEPTH_TEST | ctx.BLEND | ctx.CULL_FACE)
        kit.set_frame(self.back.program, frame, **shared)
        self.back.render(vertices=3)
        ctx.enable(ctx.DEPTH_TEST)
        kit.set_frame(self.program, frame, **shared)
        self.rings.render(ctx.TRIANGLES, vertices=PIECES * 6, instances=FIBERS)
        ctx.disable(ctx.DEPTH_TEST)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return HopfFibration(ctx, folder)
