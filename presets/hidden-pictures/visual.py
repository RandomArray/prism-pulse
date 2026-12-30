"""A cloud of glass beads that means nothing, until you see it from the right side and it is a picture."""

import math

import moderngl as gl
import numpy as np

import kit

BEADS, WIDE, TALL = 46000, 360, 240

COMMON = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
uniform float s_, scatter, gold;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
"""
BEAD = COMMON + """
in vec4 first, second, place;
uniform mat4 vp;
uniform vec3 eye;
uniform ivec4 which;    // the pictures now and next along x, then along z
uniform vec4 blend_;    // how far each has changed, and which way round it faces
uniform float angle;
out vec3 tint;
flat out float big;
const float HUE[8] = float[8](.93,.34,.6,.5,.07,.76,.12,.64);
float pick(int k) { return k < 4 ? first[k] : second[k-4]; }
void main() {
    vec3 p = vec3(mix(pick(which.x),pick(which.y),blend_.x)*blend_.z,place.x,mix(pick(which.z),pick(which.w),blend_.y)*blend_.w), h = place.yzw; vec3 away = normalize(p+(h-.5)*.8+.001); float loose = pow(sin(2.*angle),2.); p += loose*.55*vec3(sin(h.x*39.+s_*.21),sin(h.y*43.+s_*.17),sin(h.z*41.+s_*.19))*(.25+h.y); p += scatter*(away*(.3+1.3*h.x)+.35*vec3(sin(s_*.5+h.y*20.),sin(s_*.4+h.z*20.),sin(s_*.6+h.x*20.))); p += .006*vec3(sin(s_*.9+h.x*40.),sin(s_*.8+h.y*40.),sin(s_*.7+h.z*40.));
    float front = cos(angle); front *= front; float side = mix(HUE[blend_.y < .5 ? which.z : which.w],HUE[blend_.x < .5 ? which.x : which.y],smoothstep(.35,.65,front)), across = front > .5 ? p.x*blend_.z : p.z*blend_.w; float note = tone(fract(h.x*.5+.25*(p.y+1.))*.9), wave = echo(length(p),1.4,3.); vec3 ink = mix(dye(side+.07*p.y+.05*across),dye(side+.16),smoothstep(.6,.95,h.y)); ink = mix(ink,vec3(1.,.95,.88),.12); ink = mix(ink,mix(vec3(1.,.7,.25),vec3(1.,.86,.5),h.z),gold); tint = ink*(.7+1.1*note+.5*wave)*(.45+1.1*knobs.w);
    gl_Position = vp*vec4(p,1.); big = .0072*(.75+.5*h.z)*(.6+.8*knobs.y); gl_PointSize = max(big*2.*resolution.y*9.6*.55/gl_Position.w,1.6);
}
"""
GLASS = """#version 330 core
in vec3 tint;
out vec4 color;
void main() { vec2 v = gl_PointCoord*2.-1.; float r = dot(v,v); if (r > 1.) discard; vec3 n = vec3(v.x,-v.y,sqrt(1.-r)); float d = max(dot(n,normalize(vec3(-.5,.7,.6))),0.), s = pow(max(dot(reflect(vec3(0.,0.,-1.),n),normalize(vec3(-.5,.7,.6))),0.),22.); color = vec4(tint*(.3+1.15*d)+s*.7*(.3+tint),1.); }
"""
ROOM = COMMON + """
in vec2 uv;
uniform float clear_;
out vec4 color;
void main() { vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); float r = length(q*vec2(.7,1.)); vec3 c = mix(mix(vec3(.05,.06,.1),dye(.62)*.12,.5),vec3(.008,.008,.016),smoothstep(0.,1.5,r)); c += mix(vec3(.3,.22,.15),dye(.1)*.3,.5)*exp(-r*r*1.6)*(.12+.3*clear_)*(.6+.8*mood.x)*(.4+knobs.w); float f = q.y+1.02; c += dye(.6)*.05*exp(-abs(f)*14.)*exp(-q.x*q.x); color = vec4(c,1.); }
"""


def pictures():
    """Eight pictures as masks. Each fills the whole height, so that every row of one can be paired with a row of another."""
    x, y = np.meshgrid(np.linspace(-1.5, 1.5, WIDE), np.linspace(-1., 1., TALL))
    r, a = np.hypot(x, y), np.arctan2(y, x)

    def disc(cx, cy, rx, ry=None):
        return ((x - cx) / rx) ** 2 + ((y - cy) / (ry or rx)) ** 2 < 1

    def stroke(x0, y0, x1, y1, w0, w1=None, part=...):
        dx, dy, px, py = x1 - x0, y1 - y0, x[part], y[part]
        t = np.clip(((px - x0) * dx + (py - y0) * dy) / (dx * dx + dy * dy), 0, 1)
        return np.hypot(px - x0 - dx * t, py - y0 - dy * t) < w0 + ((w1 or w0) - w0) * t

    u, v = x * 1.12, y * 1.13 + .13
    heart = (u * u + v * v - 1) ** 3 - u * u * v ** 3 < 0
    size = lambda k: ((u * k) ** 2 + (v * k - .03 * k) ** 2 - 1) ** 3 - (u * k) ** 2 * (v * k - .03 * k) ** 3 < 0
    heart = heart & ~size(1.22) | size(1.5)

    wings = np.exp(np.sin(a)) - 2 * np.cos(4 * a) + np.sin((2 * a - np.pi) / 24) ** 5
    reach = np.hypot(x * 2.75, (y + .22) * 2.75)
    turned = np.arctan2(y + .22, x)
    wings = np.exp(np.sin(turned)) - 2 * np.cos(4 * turned) + np.sin((2 * turned - np.pi) / 24) ** 5
    butterfly = (reach < wings) & ~((np.abs(reach / np.maximum(wings, .01) - .72) < .05) & (np.abs(x) > .12))
    butterfly |= disc(0, -.1, .06, .62) | stroke(.02, .4, .3, .98, .022) | stroke(-.02, .4, -.3, .98, .022) | stroke(0, -.6, 0, -1, .02)

    tree = np.zeros_like(heart)
    limbs = [(0., -1., math.pi / 2, .6, .075)]
    while limbs:
        x0, y0, way, long, thick = limbs.pop()
        x1, y1 = x0 + math.cos(way) * long, y0 + math.sin(way) * long
        near = (slice(*np.searchsorted(y[:, 0], (min(y0, y1) - .1, max(y0, y1) + .1))), slice(*np.searchsorted(x[0], (min(x0, x1) - .1, max(x0, x1) + .1))))
        tree[near] |= stroke(x0, y0, x1, y1, thick, thick * .7, near)
        if thick < .012:
            tree[near] |= np.hypot(x[near] - x1, y[near] - y1) < .028
        else:
            limbs += [(x1, y1, way + turn, long * size, thick * .66) for turn, size in ((.62, .8), (-.55, .84), (.05, .62))]

    lid = 1.42 * np.sqrt(np.clip(1 - np.abs(y) ** 1.25, 0, 1))
    eye = (np.abs(x) < lid) & (np.abs(x) > lid - .1 - .05 * np.abs(y)) | (r < .66) & (r > .27) & ((np.sin(a * 22) > -.35) | (r > .59)) | disc(.13, .13, .08)

    cat = disc(0, -.18, .86, .8) | (np.abs(np.abs(x) - .56) < (1. - y) * .42) & (y > .05) & (y < 1.)
    cat &= ~(disc(-.34, -.02, .17, .13) | disc(.34, -.02, .17, .13)) | disc(-.34, -.02, .05, .12) | disc(.34, -.02, .05, .12)
    cat &= ~(disc(0, -.32, .08, .055) | stroke(0, -.36, 0, -.47, .02) | stroke(0, -.47, -.19, -.41, .024) | stroke(0, -.47, .19, -.41, .024))
    cat |= stroke(.5, -.32, 1.3, -.2, .014) | stroke(.5, -.4, 1.3, -.46, .014) | stroke(-.5, -.32, -1.3, -.2, .014) | stroke(-.5, -.4, -1.3, -.46, .014)

    notes = disc(-.55, -.74, .3, .235) | disc(.65, -.54, .3, .235) | stroke(-.3, -.7, -.3, .72, .045) | stroke(.9, -.5, .9, .93, .045)
    notes |= (np.abs(y - .8 - (x - .3) * .17) < .1) & (np.abs(x - .3) < .64) | (np.abs(y - .5 - (x - .3) * .17) < .06) & (np.abs(x - .3) < .62)

    skull = disc(0, .22, .8, .78) | (np.abs(x) < .5 + .1 * y) & (y < -.2)
    skull &= ~(disc(-.33, .1, .23, .21) | disc(.33, .1, .23, .21) | (np.abs(x) < (.02 - y) * .33 - .02) & (y > -.36) & (y < -.05))
    skull &= ~((np.abs(np.mod(x + .09, .18) - .09) < .016) & (y < -.55) | (np.abs(y + .72) < .018) & (np.abs(x) < .42))

    far = np.hypot(x * .72, y * .88)
    arms = np.cos(2 * (a - 4.4 * np.log(far + .09))) > .1 + .35 * far
    galaxy = (far < 1.) & arms | (r < .2)
    return [heart, tree, butterfly, eye, cat, notes, skull, galaxy]


def beads():
    """Give every bead a height, and at that height its own spot in each of the pictures."""
    rng = np.random.default_rng(5)
    masks = np.array(pictures())
    for mask in masks:
        for row in np.flatnonzero(~mask.any(axis=1)):    # a picture may not leave a row empty
            full = np.flatnonzero(mask.any(axis=1))
            mask[row] = mask[full[np.abs(full - row).argmin()]]
    count = masks.sum(axis=2).astype(float)
    share = (count / count.sum(axis=1, keepdims=True)).mean(axis=0)
    rows = rng.choice(TALL, BEADS, p=share / share.sum())
    spots = np.empty((BEADS, 8), "f4")
    for k, mask in enumerate(masks):
        size = mask.sum(axis=1)
        start = np.cumsum(size) - size
        column = np.flatnonzero(mask)[start[rows] + (rng.random(BEADS) * size[rows]).astype(int)] % WIDE
        spots[:, k] = (column + rng.random(BEADS)) / WIDE * 3 - 1.5
    height = (rows + rng.random(BEADS)) / TALL * 2 - 1
    return np.column_stack([spots, height, rng.random((BEADS, 3))]).astype("f4")


class HiddenPictures:
    def __init__(self, ctx, folder):
        self.ctx = ctx
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.scatter = self.gold = self.hurry = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.room = self.gl.screen(ROOM)
            self.bead = self.gl.program(BEAD, GLASS)
            data = self.gl.keep(ctx.buffer(beads().tobytes()))
            self.cloud = self.gl.keep(ctx.vertex_array(self.bead, [(data, "4f 4f 4f", "first", "second", "place")]))
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.age = frame.seed, math.floor(frame.seed * 7 * 13) + .12, frame.seed * 90.
        step = self.ears.hear(frame)
        pace = .05 + .07 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.scatter = kit.approach(self.scatter, frame.powers[0], step, .9)
        self.gold = kit.approach(self.gold, frame.powers[1], step, 1.3)
        self.hurry = kit.approach(self.hurry, frame.powers[2], step, .9)
        self.s += step * (self.pace + .28 * self.hurry)
        self.age += step

    def _angle(self):
        """A quarter turn for every whole step of s, lingering where a picture comes together."""
        return (self.s - .8 * math.sin(self.s * math.tau) / math.tau) * math.pi / 2

    def _pictures(self):
        """Which pictures lie along x and z. Each changes only while it is seen edge-on, so nobody can see it happen."""
        turn = self._angle() / (math.pi / 2)
        ease = lambda t: min(max(t, 0.), 1.) ** 2 * (3 - 2 * min(max(t, 0.), 1.))
        across, deep = math.floor(turn / 2), math.floor((turn + 1) / 2)    # half turns since each was last seen face-on
        a, b = turn - 2 * across, turn + 1 - 2 * deep
        mix_a, mix_b = ease((a - .88) / .24), ease((b - .88) / .24)
        which = (2 * across) % 8, (2 * across + 2) % 8, (2 * deep - 1) % 8, (2 * deep + 1) % 8
        way_a = (1 - 2 * mix_a) * (-1) ** across
        way_b = (1 - 2 * mix_b) * (-1) ** deep
        return which, (mix_a, mix_b, way_a, way_b)

    def camera(self):
        a = self._angle()
        eye = np.array([17. * math.sin(a), .7 * math.sin(a * 2) ** 2, 17. * math.cos(a)])
        return kit.view_basis(eye, (0., -.02, 0.), (0., 1., 0.))

    def draw(self, frame, target, history, audio):
        ctx, (width, height) = self.ctx, frame.size
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        which, blend = self._pictures()
        shared = dict(heard, s_=self.age, scatter=self.scatter, gold=self.gold)
        kit.set_frame(self.room.program, frame, clear_=math.cos(2 * self._angle()) ** 8, **shared)
        self.room.render(vertices=3)
        vp = kit.perspective(2 * math.degrees(math.atan(1 / 9.6 * .88 * 1.0)), width / height, 5., 40.) @ kit.look_at(eye, eye + fwd, up)
        ctx.disable(gl.BLEND)
        ctx.enable(gl.DEPTH_TEST | gl.PROGRAM_POINT_SIZE)
        ctx.point_size = 1.
        kit.set_frame(self.bead, frame, vp=vp, eye=tuple(eye), which=which, blend_=blend, angle=self._angle(), **shared)
        self.cloud.render(gl.POINTS)
        ctx.disable(gl.DEPTH_TEST | gl.PROGRAM_POINT_SIZE)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return HiddenPictures(ctx, folder)
