"""One immense tree on an island in still water, under a sky full of stars."""

import math

import numpy as np

import kit

LEAVES = 52000
PIECES = 14000   # room for the largest tree
FLIES = 420
TALL = 7.


def grow(seed):
    """Grow the tree: branch segments (from, to, two radii, order) and the leaf positions."""
    rng = np.random.default_rng(int(seed * (1 << 30)))
    pieces, tips = [], []

    def limb(at, heading, radius, order, length):
        steps = max(3, 7 - order)
        bend = rng.normal(0, .1, 3)
        for i in range(steps):
            heading = heading + bend + rng.normal(0, .09 + .03 * order, 3) + [0., .085 if order else .16, 0.]
            heading /= np.linalg.norm(heading)
            after, thin = at + heading * length / steps, radius * (.93 if order else .95)
            pieces.append((*at, *after, radius, thin, order))
            at, radius = after, thin
            if order >= 4 or order == 3 and i:
                tips.append(at)
            if 0 < order < 5 and i and rng.random() < .55:
                fork(at, heading, radius * .62, order + 1, length * .7, 1)
        if order < 5:
            fork(at, heading, radius * .8, order + 1, length * .8, 7 if order == 0 else 3 if order < 3 else 2)

    def fork(at, heading, radius, order, length, count):
        side = np.cross(heading, rng.normal(size=3))
        side /= np.linalg.norm(side)
        other = np.cross(heading, side)
        start = rng.uniform(0, 6.28)
        for k in range(count):
            a = start + k * 6.283 / count + rng.normal(0, .25)
            spread = rng.uniform(.65, 1.15) if order == 1 else rng.uniform(.4, .85)
            limb(at, heading * math.cos(spread) + (side * math.cos(a) + other * math.sin(a)) * math.sin(spread),
                 max(.012, radius * rng.uniform(.75, 1.)), order, length * rng.uniform(.8, 1.15))

    limb(np.array([0., .1, 0.]), np.array([.04, 1., 0.]), .46, 0, 2.7)
    # Roots grip the island.
    for k in range(11):
        a = k * 6.283 / 11 + rng.normal(0, .15)
        at, radius = np.array([.2 * math.cos(a), .75, .2 * math.sin(a)]), .22
        for i in range(8):
            r = .35 + (i + 1) * rng.uniform(.24, .32)
            a += rng.normal(0, .11)
            after = np.array([r * math.cos(a), max(-.3, .62 * math.exp(-i * .55) - .02 * i), r * math.sin(a)])
            pieces.append((*at, *after, radius, radius * .8, 0))
            at, radius = after, radius * .8
    tips = np.array(tips)
    # Leaves cover round clumps, so the crown catches light like a cloud.
    puff = rng.normal(size=(LEAVES, 3))
    puff /= np.linalg.norm(puff, axis=1, keepdims=True)
    clump = rng.integers(len(tips), size=LEAVES)
    size = (.2 + .2 * rng.random(len(tips)))[clump, None] * rng.uniform(.55, 1., (LEAVES, 1))
    where = tips[clump] + puff * size * [1.15, .75, 1.15]
    leaves = np.column_stack((where, puff, rng.random((LEAVES, 3))))
    return np.array(pieces, "f4"), leaves.astype("f4")


COMMON = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
uniform float season, mirror, gust;
uniform vec3 eye;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
// Summer gold, autumn fire, winter silver, spring blossom.
vec3 leafColor(float h) {
    vec3 a = mix(vec3(1.,.62,.12),vec3(.75,.95,.25),h*.6), b = mix(vec3(1.,.2,.04),vec3(1.,.5,.08),h),
         c = mix(vec3(.45,.72,1.),vec3(.9,.97,1.),h), d = mix(vec3(1.,.38,.62),vec3(1.,.82,.9),h);
    float s = mod(season,4.); vec3 v = mix(a,b,smoothstep(.2,.8,s)); v = mix(v,c,smoothstep(1.2,1.8,s)); v = mix(v,d,smoothstep(2.2,2.8,s)); v = mix(v,a,smoothstep(3.2,3.8,s));
    float t = (knobs.z-.5)*TAU; vec3 k = vec3(.57735); return max(v*cos(t)+cross(k,v)*sin(t)+k*dot(k,v)*(1.-cos(t)),0.);
}
// The real tree uses the near half of the depth range, so it always covers its reflection.
vec4 split(vec4 p) { p.z = .5*(p.z-mirror*p.w); return p; }
// Branches lean with the wind, more the higher and thinner they are.
vec3 lean(vec3 p) {
    float up_ = max(p.y,0.), a = up_*up_*(.0016+.006*gust);
    p.x += a*(sin(time*.55+p.y*.35)+gust*1.2); p.z += a*sin(time*.43+p.y*.5+1.)*.8; return p;
}
"""
BARK_VERTEX = COMMON + """
in vec3 a, b; in vec2 radii; in float order;
uniform mat4 matrix;
out vec3 at, normal; out vec2 skin; out float rank;
void main() {
    float side = float(gl_VertexID/2%9)/8.*TAU, end = float(gl_VertexID%2); vec3 p = lean(a), q = lean(b), d = normalize(q-p);
    vec3 u = normalize(cross(d,abs(d.y) < .9 ? vec3(0,1,0) : vec3(1,0,0))), v = cross(d,u);
    normal = u*cos(side)+v*sin(side); float r = mix(radii.x,radii.y,end);
    r *= 1.+.18*sin(side*3.+1.)*step(order,.5);
    at = mix(p,q,end)+d*(end-.5)*r*.3+normal*r; skin = vec2(side,mix(a.y,b.y,end)); rank = order;
    vec3 w = at; w.y *= mirror; gl_Position = split(matrix*vec4(w,1.));
}
"""
BARK_FRAGMENT = COMMON + """
in vec3 at, normal; in vec2 skin; in float rank;
out vec4 color;
void main() {
    if (at.y < -.02) discard;
    vec3 n = normalize(normal), v = normalize(eye*vec3(1,mirror,1)-at);
    float groove = .5+.5*sin(skin.x*13.+1.6*sin(at.y*3.+skin.x*2.)+sin(at.y*13.+skin.x*5.)*.7);
    vec3 c = mix(vec3(.05,.032,.026),vec3(.21,.14,.1),groove)*(.35+.65*max(dot(n,normalize(vec3(-.5,.6,.6))),0.));
    vec3 light = leafColor(.4);
    c += c*light*(1.3*smoothstep(1.,4.,at.y)+.35)*(.6+1.2*knobs.w);
    c += vec3(.35,.5,.9)*.2*pow(1.-max(dot(n,v),0.),3.);
    // Sap: light climbs from the roots, faster when the tree wakes.
    float rise = length(at-vec3(0,.2,0)), sap = pow(1.-groove,9.)*(.1+.45*mood.x+1.1*echo(rise,2.6,1.1)+powers.z*(1.2+.8*sin(rise*4.-time*5.)));
    c += light*sap*(.5+1.2*knobs.w)*(rank < 3. ? 1. : .5);
    color = vec4(c*(mirror < 0. ? .55 : 1.),1.);
}
"""
LEAF_VERTEX = COMMON + """
in vec3 place, facing, trait;
uniform mat4 matrix;
uniform float focal;
out vec3 tint; out float spin;
void main() {
    vec3 p = lean(place); float level = tone(.04+.85*trait.x);
    p += .035*vec3(sin(time*(1.+trait.y)+trait.z*40.),sin(time*1.3+trait.x*40.),cos(time*.9+trait.y*40.))*(1.+4.*gust);
    float bare = smoothstep(1.3,1.8,mod(season,4.))*(1.-smoothstep(2.2,2.7,mod(season,4.)));
    // A share of the leaves is always falling; a gust carries off many more.
    float loose = step(1.-.035-.4*gust,trait.z), fall = fract(trait.y*7.+time*(.035+.05*trait.x));
    vec3 blown = p+vec3(fall*(1.+7.*gust)+.4*sin(fall*14.+trait.x*20.),-fall*p.y*(1.-.35*gust)+.3*sin(fall*9.+trait.y*20.)*gust,.5*cos(fall*11.+trait.y*20.));
    blown.y = max(blown.y,.03); p = mix(p,blown,loose);
    vec3 center = vec3(0,4.6,0), out_ = p-center; float deep = clamp(length(out_/vec3(3.6,2.5,3.6)),0.,1.3), top = .5+.5*normalize(out_).y;
    tint = 1.4*leafColor(trait.x)*(.07+.3*deep*deep+.2*top*deep+.75*pow(.5+.5*dot(facing,normalize(vec3(-.45,.75,-.45))),2.)*(.35+.65*deep))*(.35+.9*knobs.w)*(.55+1.25*level+.4*mood.y+.9*echo(length(p),2.6,.8)+1.6*powers.z*(.6+.4*sin(time*3.+trait.y*TAU)));
    tint *= mirror < 0. ? .5 : 1.;
    spin = trait.y*TAU+time*(.3+3.*loose);
    vec3 w = p; w.y *= mirror; gl_Position = split(matrix*vec4(w,1.));
    gl_PointSize = clamp(focal*(.045+.04*trait.z)*(1.-.72*bare)/gl_Position.w,1.,40.);
}
"""
LEAF_FRAGMENT = """#version 330 core
in vec3 tint; in float spin; out vec4 color;
void main() {
    vec2 p = gl_PointCoord*2.-1.; p = mat2(cos(spin),sin(spin),-sin(spin),cos(spin))*p;
    float d = length(vec2(p.x*1.9,p.y))+.25*p.y*p.y; if (d > 1.) discard;
    color = vec4(tint*(.75+.45*p.x*sign(p.y+.2)+.25*smoothstep(.12,.0,abs(p.x))),1.);
}
"""
FLY_VERTEX = COMMON + """
uniform mat4 matrix; uniform float focal; out vec3 tint;
void main() {
    float i = float(gl_VertexID), a = hash(i)*TAU+time*.05*(hash(i+3.)-.3), r = .8+5.4*sqrt(hash(i+9.));
    vec3 p = vec3(cos(a)*r,.25+2.6*pow(hash(i+5.),2.)+.25*sin(time*.4+i),sin(a)*r); p += .3*vec3(sin(time*.31+i*2.),0.,cos(time*.27+i*3.));
    p.y += powers.z*6.*hash(i+15.)*(.6+.4*sin(time*.5+i));
    float blink = pow(.5+.5*sin(time*(.5+hash(i+7.))+i*5.),4.);
    tint = mix(vec3(1.,.8,.35),leafColor(.8),.4)*(.12+blink*(.8+1.6*tone(hash(i+11.))))*step(hash(i+1.),.15+.85*knobs.y+powers.z)*(mirror < 0. ? .45 : 1.);
    vec3 w = p; w.y *= mirror; gl_Position = split(matrix*vec4(w,1.)); gl_PointSize = clamp(focal*.1/gl_Position.w,2.,40.);
}
"""
FLY_FRAGMENT = """#version 330 core
in vec3 tint; out vec4 color;
void main() { vec2 p = gl_PointCoord*2.-1.; float d = dot(p,p); color = vec4(tint*(exp(-d*22.)*2.+max(1.-d,0.)*.14*exp(-d*3.)),1.); }
"""
SKY = COMMON + """
in vec2 uv; uniform vec3 right, up, fwd; uniform float zoom; uniform int part; out vec4 color;
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec2 p) { vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
    return mix(mix(hash2(i),hash2(i+vec2(1,0)),f.x),mix(hash2(i+vec2(0,1)),hash2(i+1.),f.x),f.y); }
float cloud(vec2 p) { return .5*puff(p)+.27*puff(p*2.1+3.)+.15*puff(p*4.3+7.)+.08*puff(p*8.7); }
const vec3 MOON = vec3(-.62,.42,-.66);
vec3 heaven(vec3 d) {
    vec3 c = mix(vec3(.035,.06,.13),vec3(.008,.012,.035),smoothstep(0.,.7,d.y))+mix(vec3(.12,.1,.16),dye(.55)*.16,.4)*exp(-max(d.y,0.)*5.);
    // The Milky Way.
    vec3 n = normalize(vec3(.55,.35,.76)); float band = dot(d,n); vec2 w = vec2(atan(d.z,d.x)*2.,d.y*3.);
    float milk = exp(-band*band*16.), dust = cloud(w*2.+4.);
    c += milk*(mix(vec3(.22,.2,.34),dye(.7)*.3,.35)*cloud(w*1.6)*1.3+vec3(.25,.17,.12)*exp(-band*band*90.))*smoothstep(.75,.35,dust);
    vec3 g = d*95., i = floor(g), f = fract(g)-.5; float h = hash3(i);
    c += step(.965-.03*milk,h)*exp(-dot(f,f)*38.)*mix(vec3(.7,.82,1.),vec3(1.,.85,.65),fract(h*91.))*(.3+1.2*fract(h*313.))*(.75+.25*sin(time*2.+h*900.))*smoothstep(0.,.15,d.y);
    vec3 m = normalize(MOON); float a = acos(clamp(dot(d,m),-1.,1.)); vec3 e = d-m;
    float face = smoothstep(.105,.101,a); vec2 mp = vec2(dot(e,normalize(cross(m,vec3(0,1,0)))),e.y);
    c = mix(c,vec3(.95,.9,.78)*(.62+.42*cloud(mp*26.)),face)+vec3(.55,.6,.8)*(.17*exp(-a*7.)+.3*exp(-a*30.))*(1.-face);
    // Distant hills.
    float az = atan(d.z,d.x), ridge = .035+.05*puff(vec2(az*3.+9.,1.))+.02*puff(vec2(az*11.+9.,2.)); c = mix(c,vec3(.014,.02,.036)+c*.12,smoothstep(ridge+.002,ridge-.002,d.y));
    return c;
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*zoom+q.x*right+q.y*up);
    if (part == 1) {
        // Ripples and mist over the reflected tree, then the island.
        if (rd.y > -.0005) discard;
        float t = -eye.y/rd.y; vec3 p = eye+rd*t; float r = length(p.xz), far = exp(-t*.03);
        float ring = echo(r-2.6,1.5,2.4)*exp(-max(r-2.6,0.)*.25);
        float glitter = pow(puff(p.xz*vec2(5.)+vec2(time*.25,-time*.2)),5.);
        vec3 c = leafColor(.5)*(ring*.16*(.4+knobs.w)+.02)+vec3(.5,.6,.85)*glitter*.12*far;
        float shore = 2.45+.35*sin(atan(p.z,p.x)*3.+1.)+.2*sin(atan(p.z,p.x)*7.);
        float veil = .16+.3*(1.-far);
        c += mix(vec3(.05,.07,.12),dye(.55)*.1,.3)*(1.-far)*.6;
        // A low mound of moss, traced as a shallow cap.
        vec3 o = eye+vec3(0,7.6,0); float R = 8.02, b = dot(o,rd), k = b*b-dot(o,o)+R*R; bool land = false;
        if (k > 0.) { float s = -b-sqrt(k); vec3 m = eye+rd*s; if (s > 0. && m.y > .0) { land = true; vec3 n = normalize(m+vec3(0,7.6,0)); float moss = cloud(m.xz*7.), blade = puff(m.xz*60.);
            float shade = smoothstep(.2,2.2,length(m.xz));
            c = mix(vec3(.02,.035,.02),vec3(.09,.13,.045),moss)*(.5+.8*blade)*(.5+.5*shade)+leafColor(.4)*(.045+.1*mood.x)*(.4+.9*knobs.w)*(.5+moss)*shade;
            float fallen = step(.77,puff(m.xz*26.+3.)); c += leafColor(moss)*fallen*.16*(.5+knobs.w);
            c *= smoothstep(0.,.05,m.y)*.7+.3; } }
        color = vec4(c,land ? 1. : veil); return;
    }
    if (rd.y < 0.) { vec3 p = eye-rd*eye.y/rd.y; vec2 w = p.xz*1.3; vec2 slope = vec2(puff(w*3.+time*.3),puff(w*3.+9.-time*.25))-.5;
        vec3 m = normalize(vec3(rd.x+slope.x*.03,-rd.y+.004,rd.z+slope.y*.03)); color = vec4(heaven(m)*.62,1.); return; }
    color = vec4(heaven(rd),1.);
}
"""


class WorldTree:
    def __init__(self, ctx, folder):
        self.ctx = ctx
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.season = self.gust = 0.
        self.turning = False
        try:
            self.ears = kit.Listener(self.gl)
            self.sky = self.gl.screen(SKY)
            self.bark = self.gl.program(BARK_VERTEX, BARK_FRAGMENT)
            self.leaf = self.gl.program(LEAF_VERTEX, LEAF_FRAGMENT)
            self.fly = self.gl.program(FLY_VERTEX, FLY_FRAGMENT)
            self.flies = self.gl.keep(ctx.vertex_array(self.fly, []))
            self.wood = self.gl.keep(ctx.buffer(reserve=9 * 4 * PIECES))
            self.crown = self.gl.keep(ctx.buffer(reserve=9 * 4 * LEAVES))
            self.limbs = self.gl.keep(ctx.vertex_array(self.bark, [(self.wood, "3f 3f 2f 1f/i", "a", "b", "radii", "order")]))
            self.leaves = self.gl.keep(ctx.vertex_array(self.leaf, [(self.crown, "3f 3f 3f", "place", "facing", "trait")]))
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key = frame.seed
            pieces, leaves = grow(frame.seed)
            self.count = min(PIECES, len(pieces))
            self.wood.write(pieces[:self.count].tobytes())
            self.crown.write(leaves.tobytes())
            self.s, self.season = frame.seed * 50., float(int(frame.seed * 97) % 4)
            self.goal = self.season
        step = self.ears.hear(frame)
        pace = .1 + .9 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.s += step * self.pace
        if frame.powers[0] > .3 and not self.turning:
            self.goal += 1.
        self.turning = frame.powers[0] > (.1 if self.turning else .3)
        self.season = kit.approach(self.season, self.goal, step, 1.6)
        self.gust = kit.approach(self.gust, frame.powers[1], step, .5)

    def camera(self):
        s = self.s
        far = 10.6 + 2.6 * math.sin(s * .071)
        angle = s * .085
        eye = np.array([far * math.cos(angle), 1.7 + 1.1 * math.sin(s * .059), far * math.sin(angle)])
        return kit.view_basis(eye, (0., 3.15 + .4 * math.sin(s * .043), 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        ctx, (width, height), fov = self.ctx, frame.size, 52.
        matrix = kit.perspective(fov, width / height, .1, 80.) @ kit.look_at(eye, eye + fwd, up)
        shared = dict(heard, eye=tuple(eye), season=self.season, gust=self.gust, matrix=matrix,
                      focal=height / 2 / math.tan(math.radians(fov / 2)))
        view = dict(right=tuple(right), up=tuple(up), fwd=tuple(fwd), zoom=1 / math.tan(math.radians(fov / 2)))
        ctx.disable(ctx.DEPTH_TEST | ctx.BLEND | ctx.CULL_FACE)
        kit.set_frame(self.sky.program, frame, part=0, **shared, **view)
        self.sky.render(vertices=3)
        for mirror in (-1., 1.):
            ctx.enable(ctx.DEPTH_TEST | ctx.PROGRAM_POINT_SIZE)
            kit.set_frame(self.bark, frame, mirror=mirror, **shared)
            self.limbs.render(ctx.TRIANGLE_STRIP, vertices=18, instances=self.count)
            kit.set_frame(self.leaf, frame, mirror=mirror, **shared)
            self.leaves.render(ctx.POINTS, vertices=LEAVES)
            ctx.enable(ctx.BLEND)
            ctx.blend_func = ctx.ONE, ctx.ONE
            target.depth_mask = False
            kit.set_frame(self.fly, frame, mirror=mirror, **shared)
            self.flies.render(ctx.POINTS, vertices=FLIES)
            target.depth_mask = True
            if mirror < 0:
                # Lay the water over the reflection, the real tree draws over both.
                ctx.disable(ctx.DEPTH_TEST)
                ctx.blend_func = ctx.ONE, ctx.ONE_MINUS_SRC_ALPHA
                kit.set_frame(self.sky.program, frame, part=1, **shared, **view)
                self.sky.render(vertices=3)
            ctx.disable(ctx.BLEND)
        ctx.disable(ctx.DEPTH_TEST | ctx.PROGRAM_POINT_SIZE)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return WorldTree(ctx, folder)
