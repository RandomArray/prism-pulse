"""Draws the lead aircraft and its wingmen: hulls, exhaust plumes and wingtip vapor."""

import math

import moderngl as gl
import numpy as np

import kit
from fleet import MEMBRANE, NAMES, STRIDE, craft
from scenery import UP, facing, palette, unit

PLUME, VAPOR = 26, 34  # segments per ribbon
RIBBON_VERTEX = """
in vec3 position, tint;
in vec3 shape;  // across, along, kind
out vec3 v_world, v_tint, v_shape;
void main() {
    v_world = position;
    v_tint = tint;
    v_shape = shape;
    gl_Position = vp*vec4(position,1.);
}
"""
RIBBON_FRAGMENT = """
in vec3 v_world, v_tint, v_shape;
uniform float thrust;
out vec4 color;
void main() {
    float across = abs(v_shape.x), along = v_shape.y;
    float haze = exp(-pow(distance(v_world,eye)*fog_density,1.5));
    vec3 c;
    if (v_shape.z < .5) {
        // Hot core, colored sheath and slow shock diamonds.
        float core = exp(-across*across*14.), sheath = exp(-across*across*3.5)*(1.-across);
        float diamonds = .75+.25*cos(along*38.-time*3.);
        float fall = pow(1.-along,1.7);
        c = (mix(v_tint,vec3(1.),.6)*core*diamonds*1.8*pow(1.-along,2.5)+v_tint*sheath*1.1)*fall*(.7+.9*thrust)*glow_gain;
    } else {
        float wisp = .65+.35*field(vec2(along*22.-time*2.,v_shape.z*7.));
        c = v_tint*exp(-across*across*5.)*(1.-across)*smoothstep(0.,.06,along)*pow(1.-along,1.4)*wisp;
    }
    color = vec4(shift(c)*haze,1.);
}
"""


class Squadron:
    """The lead craft and two wingmen, who fall into line where the course is tight."""

    def __init__(self, ctx, common, shader):
        self.ctx = ctx
        self.gl = kit.Resources(ctx)
        self.meshes = {}
        self.pose = self.wings = []
        try:
            self.body = self.gl.program(common + shader("craft.vert"), common + shader("craft.frag"))
            self.ribbon = self.gl.program(common + RIBBON_VERTEX, common + RIBBON_FRAGMENT)
            self.buffer = self.gl.keep(ctx.buffer(reserve=3 * 8 * (VAPOR + 1) * 6 * 9 * 4, dynamic=True))
            self.ribbons = self.gl.keep(ctx.vertex_array(self.ribbon, [(self.buffer, "3f 3f 3f", "position", "tint", "shape")]))
        except BaseException:
            self.release()
            raise
        self.reset(None, 0)

    def reset(self, world, seed):
        """A new world brings a new craft and livery."""
        random = np.random.default_rng(seed + 77)
        self.world = world
        self.design = float(random.random())
        self.first = NAMES.index(world.craft) if world is not None and world.craft else int(random.integers(len(NAMES)))
        hue = world.hues if world is not None else (.6, .9)
        tone = random.choice((.86, .5, .09), p=(.5, .25, .25))
        self.paint = tuple(tone * (.72 + .28 * palette(hue[0])))
        self.livery = tuple(palette(hue[1]))
        self.spread = [1., 1.]
        self.thrust = 0.
        self.beat = 0.

    def _mesh(self, name):
        if name not in self.meshes:
            vertices = craft(name).vertices.reshape(-1, STRIDE)
            clear = vertices[:, 6] == MEMBRANE
            buffer = self.gl.keep(self.ctx.buffer(np.concatenate((vertices[~clear], vertices[clear])).tobytes()))
            vao = self.gl.keep(self.ctx.vertex_array(self.body, [(buffer, "3f 3f 2f", "position", "normal", "kind")]))
            self.meshes[name] = (vao, int((~clear).sum()), int(clear.sum()))
        return self.meshes[name]

    def update(self, rig, view, frame, control):
        """Place the formation for this frame."""
        dt = min(.1, max(0., frame.delta))
        track, world, way = self.world.track, self.world, 1. if control.speed >= 0 else -1.
        self.name = NAMES[(self.first + control.craft) % len(NAMES)]
        self.craft = craft(self.name)
        push = min(1., .25 + .5 * max(frame.sub, .8 * frame.bands[0]) + .8 * frame.powers[2])
        self.thrust += (push - self.thrust) * (1. - math.exp(-dt * 4.))
        pace = {"dragonfly": 21., "manta": 2.6}.get(self.name, 0.) * (.35 if frame.gentle else 1.)
        self.beat = (self.beat + dt * pace * (1. + .5 * self.thrust)) % math.tau
        # The music rocks the aircraft, not the camera.
        lean = 0. if frame.gentle else .16 * frame.sway * 2 * frame.knobs[1]
        bank = rig.bank * 1.45 + lean
        self.bank = bank

        def pose(s, x, y, roll):
            ahead = unit(track.tangent(s - 1.2) + track.tangent(s) + track.tangent(s + 1.2)) * way
            axis = facing(ahead)
            at = track.at(s) + axis[:, 0] * x + UP * y
            c, k = math.cos(roll), math.sin(roll)
            return at, np.column_stack((axis[:, 0] * c + axis[:, 1] * k, axis[:, 1] * c - axis[:, 0] * k, axis[:, 2])), s, x, y

        riding = view.shot == "ride"
        poses = [] if riding else [pose(rig.s, 0., 0., bank)]
        for i, side in enumerate((-1., 1.)):
            wide, back = 3.5 + .25 * math.sin(frame.time * .5 + 2 * i), (8.5 if riding else -2.7)
            probes = []
            for reach in (0., 3.5, 7.):
                s = rig.s + way * (back + reach)
                right = unit(np.cross(UP, track.tangent(s) * way))
                probes.append(track.at(s) + right * side * wide + UP * .5)
            probes = np.array(probes)
            room = min(world.clearance(probes, limit=2.4).min(),
                       (probes[:, 1] - world.floor(probes[:, 0], probes[:, 2])).min())
            target = 1. if room > 2.2 else 0.
            self.spread[i] += (target - self.spread[i]) * (1. - math.exp(-dt * (4. if target == 0. else 1.1)))
            open_ = self.spread[i] ** 2 * (3 - 2 * self.spread[i])
            line = (8.5 + 4.5 * i) if riding else (-4.2 if i == 0 else 4.6)
            poses.append(pose(rig.s + way * (back * open_ + line * (1 - open_)), side * wide * open_,
                              (.45 + .15 * math.sin(frame.time * .7 + 3 * i)) * open_, bank * .9))
        self.pose = poses
        self.way = way

    def draw_bodies(self, uniforms, reflected=False):
        vao, solid, clear = self._mesh(self.name)
        flap = {"dragonfly": .42, "manta": -.085}.get(self.name, 0.)
        kit.set_uniforms(self.body, paint=self.paint, livery=self.livery, thrust=self.thrust, design=self.design,
                         wingbeat=self.beat, flap=flap, spin_angle=(uniforms["time"] * .7) % math.tau,
                         blink=max(0., math.sin(uniforms["time"] * 2.6)) ** 12)
        for only_clear in (False, True):
            if only_clear and (not clear or reflected):
                break
            if only_clear:
                self.ctx.enable(gl.BLEND)
                self.ctx.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA
            for at, basis, *_ in self.pose:
                model = np.eye(4)
                model[:3, :3], model[:3, 3] = basis, at
                self.body["model"].write(kit.gl_matrix(model))
                vao.render(vertices=clear if only_clear else solid, first=solid if only_clear else 0)
            if only_clear:
                self.ctx.disable(gl.BLEND)

    def _ribbon(self, points, widths, eye, tint, kind):
        """A strip that turns toward the camera, as (N, 9) triangles."""
        along = np.linspace(0, 1, len(points))
        side = np.cross(np.gradient(points, axis=0), eye - points)
        side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-8)
        rows = np.zeros((2, len(points), 9))
        for k, sign in enumerate((-1., 1.)):
            rows[k, :, :3] = points + side * sign * widths[:, None]
            rows[k, :, 3:6], rows[k, :, 6], rows[k, :, 7], rows[k, :, 8] = tint, sign, along, kind
        a, b = rows
        return np.stack((a[:-1], b[:-1], b[1:], a[:-1], b[1:], a[1:]), axis=1).reshape(-1, 9)

    def draw_trails(self, view, target, frame):
        """Exhaust and vapor follow the course the craft has flown."""
        track, strips = self.world.track, []
        rush = frame.powers[2]
        for at, basis, s, x, y in self.pose:
            for places, count, length in ((self.craft.engines, PLUME, 2.1 + 1.9 * self.thrust + 4. * rush),
                                          (self.craft.tips, VAPOR, 8. + 9. * rush)):
                engine = count == PLUME
                strength = 1. if engine else min(.42, .1 + .5 * abs(self.bank) + .3 * rush)
                t = np.linspace(0, 1, count + 1)
                back = s - self.way * t * length
                spine = track.at(back)
                heading = track.at(back + .4) - track.at(back - .4)
                right = np.cross(UP, heading * self.way)
                right /= np.maximum(np.linalg.norm(right, axis=1, keepdims=True), 1e-8)
                for place in places:
                    offset = basis @ np.asarray(place[:3])
                    start = at + offset
                    # Blend from the exact nozzle into the flown path.
                    lateral = float(np.dot(start - spine[0], right[0]))
                    path = spine + right * lateral
                    path = path + (start - path[0])
                    radius = place[3] if engine else .028
                    widths = radius * (1.25 - .95 * t) if engine else radius * (1 + 3 * t)
                    tint = np.asarray(self.livery) if engine else np.array([.75, .85, 1.]) * strength
                    strips.append(self._ribbon(path, widths, view.eye, tint, 0. if engine else 1.))
        data = np.concatenate(strips).astype("f4")
        self.buffer.write(data.tobytes())
        kit.set_uniforms(self.ribbon, thrust=self.thrust)
        self.ctx.enable(gl.BLEND)
        self.ctx.blend_func = gl.ONE, gl.ONE
        target.depth_mask = False
        try:
            self.ribbons.render(vertices=len(data))
        finally:
            target.depth_mask = True
            self.ctx.disable(gl.BLEND)

    def release(self):
        self.gl.release()
