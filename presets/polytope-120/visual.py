"""The 120-cell: a perfect solid of 120 dodecahedra, turning in four dimensions.

It has 600 corners, 1200 edges and 720 pentagons on a sphere in 4D. We see its
shadow, cast from a point on that sphere, so straight edges become arcs and the
far side swells past the camera. The turn is a Clifford rotation, in which every
point of the shape moves at the same speed at once.
"""

import math
from itertools import permutations, product

import numpy as np

import kit

STEPS = 14


def even(order):
    return sum(order[i] > order[j] for i in range(4) for j in range(i + 1, 4)) % 2 == 0


def polytope():
    """Corners (600, 4), edges (1200, 2) and pentagons (720, 5) of the 120-cell, built from its dual."""
    phi = (1 + math.sqrt(5)) / 2
    dual = [np.eye(4)[i] * s for i in range(4) for s in (-1, 1)]
    dual += [np.array(signs) / 2 for signs in product((-1, 1), repeat=4)]
    for order in filter(even, permutations(range(4))):
        for a, b, c in product((-1, 1), repeat=3):
            dual.append(np.array([a * phi, b, c / phi, 0.])[list(order)] / 2)
    dual = np.array(dual)
    near = dual @ dual.T > phi / 2 - 1e-6
    np.fill_diagonal(near, False)
    # Each corner is the middle of four mutually neighboring points of the dual.
    cells = [(a, b, c, d) for a in range(120) for b in np.flatnonzero(near[a]) if b > a
             for c in np.flatnonzero(near[a] & near[b]) if c > b
             for d in np.flatnonzero(near[a] & near[b] & near[c]) if d > c]
    member = np.zeros((len(cells), 120), int)
    member[np.arange(len(cells))[:, None], cells] = 1
    corners = dual[cells].sum(1)
    corners /= np.linalg.norm(corners, axis=1, keepdims=True)
    shared = member @ member.T
    edges = np.argwhere(np.triu(shared == 3))
    # A pentagon is the ring of corners around one edge of the dual.
    faces = []
    for a, b in np.argwhere(np.triu(near)):
        ring = list(np.flatnonzero(member[:, a] & member[:, b]))
        loop = [ring.pop()]
        while ring:
            loop.append(next(i for i in ring if shared[loop[-1], i] == 3))
            ring.remove(loop[-1])
        faces.append(loop)
    return corners, edges, np.array(faces)


def hopf_rings(count=44, steps=96):
    """Great circles that never touch, yet every pair of them is linked."""
    rows = []
    for i in range(count):
        z = 1 - 2 * (i + .5) / count
        turn, lean = i * 2.399963, math.acos(z) / 2
        t = np.linspace(0, math.tau, steps + 1)
        ring = np.column_stack((math.cos(lean) * np.cos(t), math.cos(lean) * np.sin(t),
                                math.sin(lean) * np.cos(t + turn), math.sin(lean) * np.sin(t + turn)))
        rows.append(np.column_stack((ring[:-1], ring[1:])))
    return np.concatenate(rows)


COMMON = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
uniform mat4 vp, spin;
uniform vec3 eye;
uniform float thickness;
vec3 dye(float h) { return palette(h+knobs.z-.5+seed*.8); }
// The shadow of a point on the 4D sphere. The last value is how much it is magnified.
vec4 shadow(vec4 p) {
    p = spin*p;
    float k = 1./max(1.012-p.w,.012);
    return vec4(p.xyz*k,k);
}
// Which great circle of the Hopf fibration runs through a point, as a direction.
vec3 fiber(vec4 p) { return vec3(2.*(p.x*p.z+p.y*p.w),2.*(p.y*p.z-p.x*p.w),p.x*p.x+p.y*p.y-p.z*p.z-p.w*p.w); }
float hue(vec4 p) { vec3 f = fiber(p); return .5+.16*f.x+.16*f.y+.2*f.z; }
"""
TUBE = COMMON + """
in vec4 a, b;
uniform float ring;
uniform bool ball;
out vec3 at, sideways, facing;
out vec4 origin;
out float across, along, size;
void main() {
    vec2 q = vec2[6](vec2(0,-1),vec2(1,-1),vec2(1,1),vec2(0,-1),vec2(1,1),vec2(0,1))[gl_VertexID%6];
    float steps = ring > 0. ? 1. : float(STEPS), i = float(gl_VertexID/6);
    vec4 o0 = normalize(mix(a,b,i/steps)), o1 = normalize(mix(a,b,(i+1.)/steps));
    vec4 A = shadow(o0), B = shadow(o1);
    along = (i+q.x)/steps;
    origin = mix(o0,o1,q.x);
    origin = normalize(origin);
    vec4 here = shadow(origin);
    // Take the heading from the curve itself, so neighbors meet without a seam.
    vec4 ahead = (b-a)*.01;
    vec3 axis = normalize(shadow(normalize(origin+ahead)).xyz-shadow(normalize(origin-ahead)).xyz+1e-7);
    vec3 view = normalize(eye-here.xyz);
    sideways = normalize(cross(axis,view)+1e-5);
    facing = normalize(cross(sideways,axis));
    // Slimmer in the middle of an edge, so corners read as joints.
    float r = here.w*thickness*(ring > 0. ? .55*ring : .72+.35*pow(abs(along*2.-1.),6.));
    float d = distance(eye,here.xyz);
    if (ball) {
        here = A; along = q.x*2.-1.; r = here.w*thickness*1.5; origin = o0;
        view = normalize(eye-A.xyz); facing = view;
        axis = normalize(cross(vec3(.03,1,.02),view)); sideways = cross(view,axis);
    }
    d = distance(eye,here.xyz);
    r = min(r,d*(ball ? .2 : .16));
    size = r;
    at = here.xyz+sideways*q.y*max(r,d*.6/resolution.y);
    if (ball) at += axis*along*r;
    across = q.y;
    gl_Position = vp*vec4(at,1.);
    if (max(A.w,B.w) > 26.) gl_Position = vec4(2.,2.,2.,1.);
}
""".replace("STEPS", str(STEPS))
CHROME = COMMON + """
in vec3 at, sideways, facing;
in vec4 origin;
in float across, along, size;
uniform float ring;
uniform bool ball;
out vec4 color;
vec3 studio(vec3 d) {
    // Something for the metal to reflect: a soft lamp overhead, a warm horizon and thin light strips.
    float strip = pow(max(0.,cos(d.y*9.+d.x*2.)),24.);
    return dye(.62)*(.06+.2*max(-d.y,0.))+dye(.08)*exp(-abs(d.y)*5.)*.45+vec3(1.,.97,.9)*smoothstep(.55,.95,d.y)*1.1+strip*.35;
}
void main() {
    float r2 = across*across+(ball ? along*along : 0.);
    if (r2 > 1.) discard;
    vec3 n = normalize(sideways*across+facing*sqrt(1.-r2)+(ball ? cross(facing,sideways)*-along : vec3(0.)));
    vec3 v = normalize(eye-at);
    float d = distance(eye,at), rim = pow(1.-max(dot(n,v),0.),3.);
    float h = hue(origin);
    vec3 stain = dye(h);
    vec3 c = studio(reflect(-v,n))*mix(stain,vec3(.9),.3)*(.5+.8*rim)+stain*.05;
    float gain = .25+1.5*knobs.w;
    // Light flows around the shape along the fibers. Each fiber carries its own note.
    float level = tone(.05+.8*fract(h*1.7));
    float flow = pow(.5+.5*sin(atan(origin.y,origin.x)*5.+atan(origin.w,origin.z)*5.-time*1.1),4.);
    float core = pow(max(1.-abs(across),0.),1.5);
    c += stain*core*(.25+1.3*level+.55*flow*(.4+mood.x))*gain;
    c += mix(stain,vec3(1.),.5)*core*echo(acos(clamp(origin.w,-1.,1.)),1.3,2.6)*gain*1.1;
    if (ring > 0.) c = (c*.4+mix(dye(h+.4),vec3(1.),.25)*(.35+core+1.4*level))*ring;
    float joint = ball ? .8*pow(1.-r2,1.5) : ring > 0. ? 0. : smoothstep(.09,.0,min(along,1.-along));
    c += mix(stain,vec3(1.,.95,.85),.6)*joint*(.25+.7*level+.4*mood.y)*gain;
    c *= exp(-d*.075);
    color = vec4(c,1.);
}
"""
PANE = COMMON + """
in vec4 a;
in vec3 trait;
out vec3 at;
out vec4 origin;
out float edge;
flat out float who;
void main() {
    vec4 p = shadow(normalize(a));
    at = p.xyz; origin = a; edge = trait.x; who = trait.y;
    gl_Position = vp*vec4(at,1.);
    if (p.w > 22.) gl_Position = vec4(1e6,1e6,1e6,1.);
}
"""
GLASS = COMMON + """
in vec3 at;
in vec4 origin;
in float edge;
flat in float who;
out vec4 color;
void main() {
    vec3 n = normalize(cross(dFdx(at),dFdy(at))+1e-9), v = normalize(eye-at);
    float rim = pow(1.-abs(dot(n,v)),2.);
    float h = hue(normalize(origin));
    float level = tone(.05+.85*hash(who*3.1));
    vec3 c = dye(h+.08)*(.012+.05*rim+.05*level*(.3+pow(edge,3.)));
    c += powers.y*mix(dye(h+.3*hash(who)),vec3(1.),.1)*(.05+.17*level+.12*rim)*(.5+.5*edge);
    color = vec4(c*exp(-distance(eye,at)*.09)*(.4+1.2*knobs.w),1.);
}
"""
SPACE = COMMON + """
in vec2 uv;
uniform vec3 right, up, fwd;
out vec4 color;
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.);
    vec3 d = normalize(fwd*1.5+q.x*right+q.y*up);
    vec3 w = d*2.;
    float haze = 0.;
    for (int i=0;i<4;i++) { w += .7*sin(w.yzx*1.9+float(i)+time*.02); haze += .125*(1.+sin(w.x+w.y)); }
    vec3 c = mix(dye(.66)*.012,dye(.58)*.07,pow(haze,2.5))+dye(.05)*.05*pow(max(0.,1.-abs(d.y)),6.)*haze;
    c += dye(.5)*exp(-dot(q,q)*1.6)*.05*(.5+mood.x);
    vec3 cell = floor(d*90.);
    float star = hash(dot(cell,vec3(1.,57.,113.)));
    c += step(.9965,star)*exp(-dot(fract(d*90.)-.5,fract(d*90.)-.5)*14.)*(.3+.7*hash(star*99.));
    color = vec4(c,1.);
}
"""


class Polytope:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.ctx = ctx
        self.key = self.flow = None
        self.angle = self.age = 0.
        try:
            self.ears = kit.Listener(self.gl)
            corners, edges, faces = polytope()
            self.tubes = self.gl.program(TUBE, CHROME)
            self.edge_count, rings = len(edges), hopf_rings()
            self.ring_count = len(rings)
            bars = self.gl.keep(ctx.buffer(np.hstack((corners[edges[:, 0]], corners[edges[:, 1]])).astype("f4").tobytes()))
            loops = self.gl.keep(ctx.buffer(rings.astype("f4").tobytes()))
            self.frame_vao = self.gl.keep(ctx.vertex_array(self.tubes, [(bars, "4f 4f /i", "a", "b")]))
            self.ring_vao = self.gl.keep(ctx.vertex_array(self.tubes, [(loops, "4f 4f /i", "a", "b")]))
            balls = self.gl.keep(ctx.buffer(np.hstack((corners, corners)).astype("f4").tobytes()))
            self.ball_vao = self.gl.keep(ctx.vertex_array(self.tubes, [(balls, "4f 4f /i", "a", "b")]))
            panes = self.gl.keep(ctx.buffer(self._panes(corners, faces).tobytes()))
            self.panes = self.gl.program(PANE, GLASS)
            self.pane_vao = self.gl.keep(ctx.vertex_array(self.panes, [(panes, "4f 3f", "a", "trait")]))
            self.space = self.gl.screen(SPACE)
        except BaseException:
            self.release()
            raise

    @staticmethod
    def _panes(corners, faces, rows=4):
        """Pentagons split finely enough to bulge with the sphere."""
        out = []
        for number, face in enumerate(faces):
            ring = corners[face]
            middle = ring.mean(0)
            for i in range(5):
                a, b = ring[i] - middle, ring[(i + 1) % 5] - middle

                def point(r, k):
                    return (*(middle + (a * (r - k) + b * k) / rows), r / rows, float(number), 0.)
                for r in range(rows):
                    for k in range(r + 1):
                        out += [point(r, k), point(r + 1, k), point(r + 1, k + 1)]
                        if k < r:
                            out += [point(r, k), point(r + 1, k + 1), point(r, k + 1)]
        return np.array(out, "f4")

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key = frame.seed
            self.angle, self.age = frame.seed * math.tau, 0.
        step = self.ears.hear(frame)
        flow = .03 + .2 * frame.knobs[0]
        self.flow = flow if self.flow is None else kit.approach(self.flow, flow, step, .9)
        self.angle += step * self.flow
        self.age += step
        return step

    def camera(self):
        t = self.age * .05 + (self.key or 0.) * 9.
        far = 4.1 + .9 * math.sin(self.age * .06)
        eye = far * np.array([math.cos(t) * math.cos(.35 * math.sin(t * .7)), math.sin(.35 * math.sin(t * .7)),
                              math.sin(t) * math.cos(.35 * math.sin(t * .7))])
        return kit.view_basis(eye, np.zeros(3), (.2 * math.sin(t * .5), 1., 0.))

    def _spin(self, frame):
        a, extra = self.angle, frame.powers[0]
        turn = kit.rotation_nd(4, {(0, 1): a, (2, 3): a})
        tilt = kit.rotation_nd(4, {(0, 3): a * .37 + math.pi * extra, (1, 2): a * .37})
        return tilt @ turn

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        view = dict(eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), spin=self._spin(frame),
                    vp=kit.perspective(60, frame.size[0] / frame.size[1], .05, 80.) @ kit.look_at(eye, eye + fwd, up),
                    thickness=.008 + .022 * frame.knobs[1])
        kit.set_frame(self.space.program, frame, **heard, **view)
        self.space.render(vertices=3)
        self.ctx.enable(self.ctx.DEPTH_TEST)
        kit.set_frame(self.tubes, frame, ring=0., ball=False, **heard, **view)
        self.frame_vao.render(vertices=6 * STEPS, instances=self.edge_count)
        self.tubes["ball"] = True
        self.ball_vao.render(vertices=6, instances=600)
        self.tubes["ball"] = False
        if frame.powers[2] > 0.:
            self.tubes["ring"] = frame.powers[2]
            self.ring_vao.render(vertices=6, instances=self.ring_count)
        self.ctx.enable(self.ctx.BLEND)
        self.ctx.blend_func = self.ctx.ONE, self.ctx.ONE
        target.depth_mask = False
        kit.set_frame(self.panes, frame, **heard, **view)
        self.pane_vao.render()
        target.depth_mask = True

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return Polytope(ctx, folder)
