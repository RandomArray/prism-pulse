"""A drift through living neurons whose signals race along every branch."""

import math

import numpy as np

import kit

BOX, NEURONS, MOTES = 13., 56, 6000     # the forest repeats every BOX units around the camera


def grow(rng):
    """One neuron as rows of start, start radius, end, end radius, headings at both, path length and kind.

    Kind 0 is a dendrite, 1 an axon and 2 a ball at the start point: the cell body or a spine.
    """
    still = (0., 1., 0., 0., 1., 0.)
    rows = [(0., 0., 0., .27, 0., 0., 0., .27, *still, 0., 2.)]

    def branch(at, heading, radius, path, depth, kind):
        length = rng.integers(13, 22) if kind == 0 else rng.integers(40, 56)
        bend = rng.normal(0, .05, 3)
        heading = heading / np.linalg.norm(heading)
        for i in range(length):
            before = heading
            bend = .8 * bend + rng.normal(0, .045 if kind == 0 else .025, 3)
            heading = heading + bend
            heading /= np.linalg.norm(heading)
            step = .1 if kind == 0 else .12
            after = at + (before + heading) * step / 2
            # Dendrites leave the body thick and thin out quickly; axons carry beads of myelin.
            thin = max(.009, radius * (.95 if depth else .89))
            bead = [.012, .026, .03, .03, .026][i % 5]
            a, b = (radius, thin) if kind == 0 else (bead, [.012, .026, .03, .03, .026][(i + 1) % 5])
            rows.append((*at, a, *after, b, *before, *heading, path, float(kind)))
            if kind == 0 and depth and rng.random() < .35:
                spine = rng.normal(size=3)
                spine = at + spine / np.linalg.norm(spine) * (radius + .012)
                rows.append((*spine, .013, *spine, .013, *still, path, 2.))
            at, path, radius = after, path + step, thin
            if radius > .012 and depth < 2 and i > 3 and rng.random() < .05:
                branch(at, heading + rng.normal(0, .5, 3), radius * .8, path, depth + 1, kind)
        if depth < 2 and kind == 0:
            for _ in range(2):
                branch(at, heading + rng.normal(0, .5, 3), max(.012, radius * .85), path, depth + 1, kind)
        elif kind == 1:
            for _ in range(4):
                branch(at, heading + rng.normal(0, .6, 3), .013, path, 3, 0)

    arms = rng.integers(4, 7)
    for i in range(arms):
        y = 1 - 2 * (i + .5) / arms
        turn = i * 2.399963 + rng.normal(0, .3)
        out = np.array([math.sqrt(1 - y * y) * math.cos(turn), y, math.sqrt(1 - y * y) * math.sin(turn)])
        branch(out * .13, out, .13, .13, 0, 0)
    out = rng.normal(size=3)
    out /= np.linalg.norm(out)
    branch(out * .2, out, .05, .2, 0, 1)
    return np.array(rows, "f4")


def forest(seed):
    """Every branch of the forest: sixteen floats for the segment, then its neuron's place and number."""
    rng = np.random.default_rng(seed)
    kinds = [grow(rng) for _ in range(9)]
    # Spread the bodies out evenly by keeping the loneliest of several candidates.
    places = [rng.uniform(0, BOX, 3)]
    while len(places) < NEURONS:
        options = rng.uniform(0, BOX, (14, 3))
        gap = np.abs(options[:, None] - np.array(places))
        gap = np.linalg.norm(np.minimum(gap, BOX - gap), axis=2).min(1)
        places.append(options[gap.argmax()])
    parts = []
    for i, place in enumerate(places):
        rows = kinds[i % len(kinds)].copy()
        basis, _ = np.linalg.qr(rng.normal(size=(3, 3)))
        for k in (0, 4, 8, 11):
            rows[:, k:k + 3] = rows[:, k:k + 3] @ basis
        parts.append(np.column_stack((rows, np.tile([*place, (i + .5) / NEURONS], (len(rows), 1)))))
    return np.concatenate(parts).astype("f4")


COMMON = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
vec3 dye(float h) { return palette(h+knobs.z-.5+seed*.7); }
"""
BRANCH = COMMON + """
in vec4 a, b, home;
in vec3 from, to;
in vec2 trait;
uniform mat4 vp;
uniform vec3 eye;
uniform float thickness, box;
out vec3 at, sideways, facing;
out vec2 across;
flat out vec2 who;
out float path, far;
void main() {
    vec2 q = vec2[6](vec2(0,-1),vec2(1,-1),vec2(1,1),vec2(0,-1),vec2(1,1),vec2(0,1))[gl_VertexID];
    vec3 place = eye+mod(home.xyz-eye+box*.5,box)-box*.5;
    // The whole neuron sways like something under water, most at its tips.
    vec3 sway = .035*vec3(sin(time*.31+home.w*40.),sin(time*.27+home.w*70.),cos(time*.23+home.w*90.));
    vec3 A = place+a.xyz*(1.+sway), B = place+b.xyz*(1.+sway);
    float ra = a.w*thickness, rb = b.w*thickness;
    vec3 p, view;
    if (trait.y > 1.5) {
        A = place+a.xyz*(1.+sway);
        view = normalize(eye-A);
        vec3 r = normalize(cross(vec3(0,1,0),view)), u = cross(view,r);
        vec2 c = vec2(q.x*2.-1.,q.y);
        ra = a.w*mix(1.,thickness,.4);
        p = A+(r*c.x+u*c.y)*ra*1.2;
        across = c*1.2; sideways = r; facing = view;
    } else {
        // Neighbors share the heading where they meet, so branches bend without seams.
        vec3 axis = normalize(q.x < .5 ? from : to);
        p = mix(A,B,q.x);
        view = normalize(eye-p);
        sideways = normalize(cross(axis,view)+1e-5);
        facing = normalize(cross(sideways,axis));
        float r = mix(ra,rb,q.x)*smoothstep(.12,.55,distance(eye,p));
        // Never thinner than a pixel: fade it instead of letting it flicker.
        p += sideways*q.y*max(r,distance(eye,p)*.55/resolution.y);
        across = vec2(q.y,0.);
    }
    at = p; who = vec2(home.w,trait.y); far = distance(eye,p);
    path = trait.x+(trait.y > 1.5 ? 0. : q.x*(trait.y > .5 ? .12 : .1));
    gl_Position = vp*vec4(p,1.);
}
"""
SKIN = COMMON + """
in vec3 at, sideways, facing;
in vec2 across;
flat in vec2 who;
in float path, far;
uniform vec3 eye;
out vec4 color;
float grain(vec3 p) { return sin(p.x*31.+sin(p.y*23.))*sin(p.y*29.+sin(p.z*27.))*sin(p.z*33.+sin(p.x*21.)); }
void main() {
    float r = dot(across,across);
    bool body = who.y > 1.5;
    if (body && r > 1.) discard;
    float depth = sqrt(max(1.-r,0.));
    vec3 n = body ? normalize(sideways*across.x+cross(facing,sideways)*across.y+facing*depth) : normalize(sideways*across.x+facing*depth);
    n = normalize(n+.13*grain(at*(body ? .8 : 2.)));
    vec3 v = normalize(eye-at);
    float rim = pow(1.-max(dot(n,v),0.),2.2);
    float key = max(dot(n,normalize(vec3(.4,.75,.35))),0.);
    float family = hash(who.x*97.);
    // Three stains, as under a fluorescence microscope.
    float h = family < .45 ? .52 : family < .78 ? .86 : .12;
    h += .05*sin(who.x*50.);
    if (powers.y > 0.) h += powers.y*(path*.23+.1*time);
    vec3 stain = dye(h), other = dye(h+.3);
    // Mottled membrane, darker where it is thick, with filaments showing through.
    float mottle = .5+.5*grain(at*.55+who.x*9.), thread = .5+.5*sin(across.x*11.+grain(at*.4)*2.5);
    vec3 c = stain*(.05+.3*key)*(.35+mottle)+mix(stain,vec3(.8,.9,1.),.4)*rim*.85;
    // Each cell answers one part of the spectrum.
    float level = tone(.04+.8*family);
    float gain = .3+1.7*knobs.w;
    float wait = hash(who.x*311.)*.7;
    float wave = echo(path+wait*2.4+.25,2.5,2.6);
    // Now and then a cell fires on its own.
    float rest = fract(time*.11+who.x*7.3)*9.;
    wave += .7*exp(-pow((path+.4-rest*1.1)*3.2,2.));
    if (powers.x > 0.) wave += powers.x*(.12+pow(.5+.5*sin(path*5.-time*6.+who.x*60.),7.)*1.3);
    c += mix(other,vec3(1.),.35)*wave*(.2+.9*depth*depth)*(.6+.4*thread)*gain*(body ? .6 : 1.7);
    c += mix(stain,other,.35*mottle)*level*.75*(.12+.4*mottle+.48*thread)*gain;
    if (body) {
        float bright = smoothstep(.05,.2,path) > 0. ? .4 : 1.;
        float core = bright*exp(-dot(across-vec2(.12,.08),across-vec2(.12,.08))*7.);
        c += mix(other,vec3(1.,.95,.85),.5)*core*(.25+.8*level+.5*mood.x+wave)*gain*.8;
    }
    float fog = exp(-pow(far*.21,2.))*smoothstep(6.3,5.2,far);
    c = mix(dye(.56)*(.06+.04*mood.x),c,fog);
    color = vec4(c,1.);
}
"""
MOTE = COMMON + """
uniform mat4 vp;
uniform vec3 eye;
out vec3 tint;
void main() {
    float i = float(gl_VertexID);
    vec3 r = vec3(hash(i),hash(i+.37),hash(i+.71));
    vec3 p = r*9.+vec3(sin(time*.09+r.y*30.),.6*sin(time*.07+r.z*30.),cos(time*.08+r.x*30.))*.6;
    p = eye+mod(p-eye+4.5,9.)-4.5;
    float d = max(distance(p,eye),.05);
    gl_Position = vp*vec4(p,1.);
    float s = resolution.y*(.009+.012*r.x*r.x+.035*powers.z*r.y)/d;
    gl_PointSize = clamp(s,1.,resolution.y*.03);
    float lit = .3+.9*tone(.45+.5*r.z)+2.6*powers.z*(.6+.4*sin(time*2.+i));
    tint = mix(dye(.12+.4*r.y),vec3(1.),.3)*lit*min(1.,s*s)*smoothstep(4.4,2.6,d)*smoothstep(.15,.7,d)*(.4+knobs.w);
}
"""
DOT = """#version 330 core
in vec3 tint;
out vec4 color;
void main() {
    vec2 v = gl_PointCoord*2.-1.;
    float d = dot(v,v);
    if (d > 1.) discard;
    color = vec4(tint*exp(-d*3.),1.);
}
"""
DEEP = COMMON + """
in vec2 uv;
uniform vec3 right, up, fwd;
out vec4 color;
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.);
    vec3 d = normalize(fwd*1.6+q.x*right+q.y*up);
    // Out-of-focus cells far behind.
    float haze = 0.;
    vec3 w = d*2.6;
    for (int i=0;i<4;i++) { w += .6*sin(w.yzx*1.7+vec3(0.,1.3,2.1)+time*.02); haze += .25*(.5+.5*sin(w.x)*sin(w.y+1.)*sin(w.z+2.)*1.6); }
    vec3 c = dye(.56)*.055+dye(.86)*pow(haze,3.)*.2+dye(.5)*pow(1.-haze,3.)*.2;
    color = vec4(c*(1.+.6*mood.x)*(1.-.4*dot(uv-.5,uv-.5)),1.);
}
"""


class Forest:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.ctx = ctx
        self.s, self.pace, self.key = 0., None, None
        try:
            self.ears = kit.Listener(self.gl)
            segments = forest(7)
            self.count = len(segments)
            buffer = self.gl.keep(ctx.buffer(segments.tobytes()))
            self.branches = self.gl.program(BRANCH, SKIN)
            self.tree = self.gl.keep(ctx.vertex_array(self.branches, [(buffer, "4f 4f 3f 3f 2f 4f /i", "a", "b", "from", "to", "trait", "home")]))
            self.motes = self.gl.program(MOTE, DOT)
            self.dust = self.gl.keep(ctx.vertex_array(self.motes, []))
            self.deep = self.gl.screen(DEEP)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key = frame.seed
            self.offset = np.array([.13, .57, .91]) * BOX + frame.seed * BOX
            self.s = 0.
        step = self.ears.hear(frame)
        pace = .08 + .5 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.s += step * self.pace
        return step

    def _at(self, s):
        return self.offset + np.array([1.9 * math.sin(s * .31), 1.1 * math.sin(s * .23 + 1.), -s])

    def camera(self):
        eye = self._at(self.s)
        ahead = self._at(self.s + 2.2) - eye
        ahead += np.array([.9 * math.sin(self.s * .17), .5 * math.sin(self.s * .13), 0.])
        lean = .25 * math.sin(self.s * .11)
        return kit.view_basis(eye, eye + ahead, (math.sin(lean), math.cos(lean), 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        view = dict(eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), box=BOX,
                    vp=kit.perspective(64, frame.size[0] / frame.size[1], .05, 30.) @ kit.look_at(eye, eye + fwd, up),
                    thickness=.5 + frame.knobs[1])
        kit.set_frame(self.deep.program, frame, **heard, **view)
        self.deep.render(vertices=3)
        self.ctx.enable(self.ctx.DEPTH_TEST)
        kit.set_frame(self.branches, frame, **heard, **view)
        self.tree.render(vertices=6, instances=self.count)
        self.ctx.enable(self.ctx.BLEND | self.ctx.PROGRAM_POINT_SIZE)
        self.ctx.blend_func = self.ctx.ONE, self.ctx.ONE
        target.depth_mask = False
        kit.set_frame(self.motes, frame, **heard, **view)
        self.dust.render(self.ctx.POINTS, vertices=MOTES)
        target.depth_mask = True

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return Forest(ctx, folder)
