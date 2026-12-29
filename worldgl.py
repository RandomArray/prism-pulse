"""OpenGL renderer for `"kind": "world"` presets: sky, terrain, water, instanced parts, labels and motes.

Python presets can reuse it: `WorldVisual(ctx, lambda seed: my_world(seed))` builds
a scenery.World per seed and flies the camera rig through it.
"""

import math
from pathlib import Path

import moderngl as gl
import numpy as np

import kit
from presets import CameraControl
from scenery import ROW, CameraRig, facing, load_world, palette, unit


def shader(name):
    return (Path(__file__).with_name("shaders") / name).read_text(encoding="utf-8")


COMMON = shader("common.glsl")
QUAD = """#version 330 core
out vec2 ndc;
void main() {
    ndc = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2) * 2. - 1.;
    gl_Position = vec4(ndc, 1., 1.);
}
"""
SKY = COMMON + shader("sky.glsl")
PART_VERTEX = COMMON + """
in vec3 position, normal;
in vec3 at, half_size, ax, ay, az, tint;
in float glow, react, style, spin, bob, phase, pump;
out vec3 v_world, v_normal, v_local, v_half, v_tint;
flat out float v_glow, v_level, v_style, v_phase;
void main() {
    float lv = level(react);
    float a = spin * time;
    vec3 s = half_size * (1. + pump * lv);
    vec3 p = position * s, n = normal / s;
    mat2 r = mat2(cos(a), sin(a), -sin(a), cos(a));
    p.xz = r * p.xz;
    n.xz = r * n.xz;
    mat3 basis = mat3(ax, ay, az);
    vec3 w = at + basis * p;
    w.y += bob * sin(time * 1.7 + phase * TAU) + 1.1*quake(at,9.);
    v_world = w;
    v_normal = basis * n;
    v_local = position * half_size;
    v_half = half_size;
    v_tint = shift(tint);
    v_glow = glow;
    v_level = lv;
    v_style = style;
    v_phase = phase;
    gl_Position = vp * vec4(w, 1.);
}
"""
PART_FRAGMENT = COMMON + shader("part_fragment.glsl")
TERRAIN_VERTEX = COMMON + """
in vec3 position, normal;
out vec3 v_world, v_normal;
void main() {
    v_world = position + vec3(0.,1.1*quake(position,9.),0.);
    v_normal = normal;
    gl_Position = vp * vec4(v_world, 1.);
}
"""
TERRAIN_FRAGMENT = COMMON + shader("terrain_fragment.glsl")
WATER_VERTEX = COMMON + """
in vec3 position;
out vec3 v_world;
void main() {
    v_world = position;
    gl_Position = vp * vec4(position, 1.);
}
"""
WATER_FRAGMENT = COMMON + shader("water_fragment.glsl")
LABEL_VERTEX = COMMON + """
uniform vec3 center, right, up;
out vec2 uv;
void main() {
    uv = vec2(gl_VertexID & 1, (gl_VertexID >> 1) & 1);
    gl_Position = vp * vec4(center + right * (uv.x - .5) + up * (uv.y - .5), 1.);
}
"""
LABEL_FRAGMENT = COMMON + """
in vec2 uv;
uniform sampler2D image;
uniform vec3 tint, center;
uniform float strength;
out vec4 color;
void main() {
    float a = texture(image, uv).a;
    if (a < .02) discard;
    float fade = exp(-pow(distance(center, eye) * fog_density, 1.5));
    color = vec4(shift(tint) * a * strength * fade, 1.);
}
"""
MOTE_VERTEX = COMMON + """
in vec4 seed;
uniform float box, size, height;
out vec3 v_tint;
out float v_fade;
void main() {
    vec3 drift = vec3(.3, -.15, .2) * time;
    vec3 p = eye + (fract(seed.xyz - (eye - drift) / box) - .5) * box;
    float d = distance(p, eye);
    v_fade = (1. - smoothstep(box * .25, box * .5, d)) * smoothstep(.5, 3., d);
    v_tint = shift(palette(seed.w * .3 + size * 0.));
    gl_PointSize = clamp(height * .006 * size * (1. + 2.5 * seed.w * seed.w) / d * (1. + levels.z + 1.65*drums.z), 1., 14.);
    gl_Position = vp * vec4(p, 1.);
}
"""
MOTE_FRAGMENT = COMMON + """
in vec3 v_tint;
in float v_fade;
uniform float mote_hue;
out vec4 color;
void main() {
    float d = length(gl_PointCoord - .5);
    float a = (exp(-d*d*19.) + 2.5*exp(-d*d*110.)) * v_fade;
    color = vec4(shift(palette(mote_hue)) * mix(v_tint, vec3(1.), .4) * a * (.25 + .8 * levels.z + 1.2 * drums.z) * glow_gain, 1.);
}
"""
SHADOW_VERTEX = """#version 330 core
uniform mat4 light_vp;
in vec3 position, at, half_size, ax, ay, az;
void main() {
    gl_Position = light_vp * vec4(at + mat3(ax,ay,az) * (position * half_size), 1.);
}
"""
SHADOW_TERRAIN = """#version 330 core
uniform mat4 light_vp;
in vec3 position;
void main() { gl_Position = light_vp * vec4(position, 1.); }
"""
DEPTH = """#version 330 core
void main() {}
"""
MESHES = {"box": kit.box, "cylinder": kit.cylinder, "sphere": kit.sphere, "cone": kit.cone,
          "torus": kit.torus, "arch": kit.arch, "cliff": kit.cliff, "fir": kit.fir, "crystal": kit.crystal}
LAYOUT = ("3f 3f 3f 3f 3f 3f 1f 1f 1f 1f 1f 1f 1f /i",
          "at", "half_size", "ax", "ay", "az", "tint", "glow", "react", "style", "spin", "bob", "phase", "pump")
TRAIL = 36


def heightfield_mesh(terrain):
    h = terrain.heights.astype("f8")
    n = len(h) - 1
    xs = terrain.origin[0] + np.arange(n + 1) * terrain.step
    zs = terrain.origin[1] + np.arange(n + 1) * terrain.step
    x, z = np.meshgrid(xs, zs)
    dz, dx = np.gradient(h, terrain.step)
    normals = np.stack((-dx, np.ones_like(h), -dz), axis=-1)
    normals /= np.linalg.norm(normals, axis=-1, keepdims=True)
    points = np.stack((x, h, z), axis=-1)
    return kit._grid_triangles(points, normals)


class WorldVisual:
    """Draws a scenery.World and flies the camera rig through it. Rebuilds when the seed changes."""

    def __init__(self, ctx, build, seed=0.):
        self.ctx = ctx
        self.build = build
        self.programs = dict(
            laser=ctx.program(vertex_shader=COMMON + shader("laser.vert"),
                              fragment_shader=COMMON + shader("laser.frag")),
            shadow=ctx.program(vertex_shader=SHADOW_VERTEX, fragment_shader=DEPTH),
            ground_shadow=ctx.program(vertex_shader=SHADOW_TERRAIN, fragment_shader=DEPTH),
            sky=ctx.program(vertex_shader=QUAD, fragment_shader=SKY),
            part=ctx.program(vertex_shader=PART_VERTEX, fragment_shader=PART_FRAGMENT),
            terrain=ctx.program(vertex_shader=TERRAIN_VERTEX, fragment_shader=TERRAIN_FRAGMENT),
            water=ctx.program(vertex_shader=WATER_VERTEX, fragment_shader=WATER_FRAGMENT),
            label=ctx.program(vertex_shader=LABEL_VERTEX, fragment_shader=LABEL_FRAGMENT),
            mote=ctx.program(vertex_shader=MOTE_VERTEX, fragment_shader=MOTE_FRAGMENT),
        )
        self.laser_vao = ctx.vertex_array(self.programs["laser"], [])
        self.sky_vao = ctx.vertex_array(self.programs["sky"], [])
        self.label_vao = ctx.vertex_array(self.programs["label"], [])
        noise = np.random.default_rng(24).integers(0, 256, (256, 256, 4), dtype=np.uint8)
        self.noise = ctx.texture((256, 256), 4, noise.tobytes())
        self.noise.build_mipmaps()
        self.mirror = None
        self.meshes = {}
        self.scene = []
        self.world = self.rig = None
        self.built = None
        self.status = None
        self.trail_buffer = ctx.buffer(reserve=(TRAIL*2 + 5) * ROW * 4, dynamic=True)
        self.trail_vao = ctx.vertex_array(self.programs["part"], [(self._mesh("crystal"), "3f 3f", "position", "normal"),
                                                                  (self.trail_buffer, *LAYOUT)])
        try:
            self.rebuild(self.seed_key(seed))
        except BaseException:
            self.release()
            raise

    @staticmethod
    def seed_key(seed):
        return int(seed * (1 << 30))

    def _mesh(self, shape, path=None):
        if shape not in self.meshes:
            data = kit.load_obj(path) if path is not None else MESHES[shape]()
            self.meshes[shape] = (self.ctx.buffer(data.tobytes()), len(data))
        return self.meshes[shape][0]

    def _release_mirror(self):
        if self.mirror is not None:
            for resource in (*self.mirror.color_attachments, self.mirror.depth_attachment, self.mirror):
                resource.release()
            self.mirror = None

    def _release_scene(self):
        self._release_mirror()
        for resource in self.scene:
            resource.release()
        self.scene = []

    def rebuild(self, seed):
        world = self.build(seed)
        ctx = self.ctx
        self._release_scene()
        self.parts = []
        casters = []
        for shape in world.rows:
            instances = world.instances(shape)
            buffer = ctx.buffer(instances.tobytes())
            vao = ctx.vertex_array(self.programs["part"], [(self._mesh(shape, world.models.get(shape)), "3f 3f",
                                                            "position", "normal"), (buffer, *LAYOUT)])
            self.scene += [vao, buffer]
            self.parts.append((vao, len(instances), shape))
            # Cache only static scenery in the depth map. Animated parts receive shadows.
            still = instances[(instances[:, 21:23] == 0).all(axis=1) & (instances[:, 24] == 0)]
            if len(still):
                casters.append((shape, still))
        self.terrain = None
        if world.terrain is not None:
            buffer = ctx.buffer(heightfield_mesh(world.terrain).tobytes())
            self.terrain = ctx.vertex_array(self.programs["terrain"], [(buffer, "3f 3f", "position", "normal")])
            self.scene += [self.terrain, buffer]
            self.ground_buffer = buffer
        self.water = None
        if world.water is not None:
            reach = 4000.
            y = world.water["level"]
            quad = np.array([[-reach, y, -reach], [reach, y, -reach], [reach, y, reach],
                             [-reach, y, -reach], [reach, y, reach], [-reach, y, reach]],
                            "f4")
            buffer = ctx.buffer(quad.tobytes())
            self.water = ctx.vertex_array(self.programs["water"], [(buffer, "3f", "position")])
            self.scene += [self.water, buffer]
        self.labels = []
        for label in world.labels:
            texture = kit.text_texture(ctx, label.text, 128)
            texture.build_mipmaps()
            self.scene.append(texture)
            self.labels.append((label, texture))
        count = world.motes["count"]
        self.motes = None
        if count:
            seeds = np.random.default_rng(seed).random((count, 4)).astype("f4")
            buffer = ctx.buffer(seeds.tobytes())
            self.motes = ctx.vertex_array(self.programs["mote"], [(buffer, "4f", "seed")])
            self.scene += [self.motes, buffer]
        self.world, self.rig, self.built = world, CameraRig(world, seed), seed

        self.plane = None
        if world.water and world.water["style"] == "water":
            self.plane = world.water["level"]
        elif world.terrain and world.terrain.style in ("street", "arena"):
            self.plane = 0.
        self._bake_shadows(casters)

    def _bake_shadows(self, casters):
        ctx = self.ctx
        points = self.world.track.points
        center = (points.min(axis=0) + points.max(axis=0)) * .5
        extent = max(80., np.linalg.norm(points - center, axis=1).max() + 80.)
        sun = self.world.sky["sun"]
        if np.linalg.norm(sun) < .01:
            sun = np.array([0., 1., 0.])
        up = (0, 0, 1) if abs(sun[1]) > .99 else (0, 1, 0)
        light = kit.look_at(center, center - sun, up)
        self.light_vp = np.diag([1/extent, 1/extent, -.5/extent, 1.]) @ light
        self.shadow = ctx.depth_texture((2048, 2048))
        self.shadow.repeat_x = self.shadow.repeat_y = False
        self.scene.append(self.shadow)
        depth = ctx.framebuffer(depth_attachment=self.shadow)
        previous = ctx.fbo
        try:
            depth.use()
            ctx.enable_only(gl.DEPTH_TEST)
            depth.clear(depth=1.)
            self._uniforms(dict(light_vp=self.light_vp))
            if self.terrain is not None:
                ground = ctx.vertex_array(self.programs["ground_shadow"],
                                          [(self.ground_buffer, "3f 12x", "position")])
                ground.render()
                ground.release()
            for shape, still in casters:
                buffer = ctx.buffer(still.tobytes())
                vao = ctx.vertex_array(self.programs["shadow"], [
                    (self._mesh(shape), "3f 12x", "position"),
                    (buffer, "3f 3f 3f 3f 3f 40x /i", "at", "half_size", "ax", "ay", "az")])
                vao.render(instances=len(still))
                vao.release()
                buffer.release()
        finally:
            ctx.disable(gl.DEPTH_TEST)
            if previous is not None:
                previous.use()
            depth.release()

    def _uniforms(self, values):
        for program in self.programs.values():
            for name, value in values.items():
                if name in program:
                    if isinstance(value, np.ndarray) and value.shape == (4, 4):
                        program[name].write(kit.gl_matrix(value))
                    else:
                        program[name] = value

    def _trail(self, view, speed_sign, gentle):
        """Bank a swept-wing skimmer with two tapered plasma jets along the actual spline."""
        rig, track = self.rig, self.world.track
        rows = np.zeros((5 if gentle else 5 + 2*TRAIL, ROW), "f4")
        hue = self.world.hues[1]
        axis = facing(view.heading * speed_sign)
        bank = rig.bank
        right = axis[:, 0]*math.cos(bank) + axis[:, 1]*math.sin(bank)
        up = np.cross(axis[:, 2], right)
        body = np.column_stack((right, axis[:, 2], up))
        rows[0, :3], rows[0, 3:6] = view.lead, (.26, 1.04, .19)
        rows[0, 6:15] = body.T.reshape(-1)
        rows[:5, 15:18], rows[:5, 19], rows[:5, 20] = (.26,.39,.62), -1, 4
        rows[:3, 18] = .33
        if not gentle:
            t = np.linspace(0., 1., TRAIL + 1)
            path = track.at(rig.s - speed_sign*(.62 + t*5.9))
        for i, sign in enumerate((-1, 1)):
            wing, motor = rows[1+i], rows[3+i]
            wing[:3] = view.lead + sign*right*.58 - axis[:, 2]*.18
            wing[3:6] = (.19, .76, .065)
            wing[6:15] = facing(sign*right*.8-axis[:, 2]*.6)[:, [0, 2, 1]].T.reshape(-1)
            motor[:3] = view.lead + sign*right*.89 - axis[:, 2]*.46
            motor[3:6] = (.105, .39, .115)
            motor[6:15] = body.T.reshape(-1)
            motor[15:21] = [*palette(hue), 2.7, 0, 1]
            if gentle:
                continue
            points = path + right*sign*(.89+.11*np.sin(t*6))[:,None]
            delta = np.diff(points, axis=0)
            length = np.linalg.norm(delta, axis=1)
            forward = delta / np.maximum(length[:,None], 1e-8)
            side = np.cross(forward, up)
            side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-8)
            jet = rows[5+i*TRAIL:5+(i+1)*TRAIL]
            jet[:, :3] = points[:-1] + delta*.5
            jet[:, 3:6:2] = (.079 - .075*t[:-1,None])
            jet[:, 4] = length*.82
            jet[:, 6:15] = np.column_stack((side, forward, np.cross(side, forward)))
            jet[:, 15:18] = palette(hue+.12*t[:-1,None])**2
            jet[:, 18] = 3.8 * (1.-t[:-1])**1.5
            jet[:, 19] = 2
        self.trail_buffer.write(rows.tobytes())
        return len(rows)

    def _opaque(self, target, vp, eye, reflected):
        ctx = self.ctx
        target.use()
        self._uniforms(dict(vp=vp, inverse_vp=np.linalg.inv(vp), eye=tuple(eye),
                            viewport=target.size, clip_y=self.plane if reflected else -1e6))
        ctx.enable_only(gl.DEPTH_TEST)
        if self.terrain is not None and not (reflected and self.world.terrain.style in ("street", "arena")):
            self.terrain.render()
        for vao, count, shape in self.parts:
            self.programs["part"]["portal"] = int(shape in ("torus", "arch"))
            vao.render(instances=count)
        # Far plane last so terrain and the skyline occlude expensive sky pixels.
        ctx.depth_func = "<="
        self.sky_vao.render(vertices=3)
        ctx.depth_func = "<"
        if self.world.laser_banks:
            ctx.enable(gl.BLEND)
            ctx.blend_func = gl.ONE, gl.ONE
            target.depth_mask = False
            try:
                self.laser_vao.render(gl.TRIANGLE_STRIP, vertices=4, instances=self.world.laser_banks*7)
            finally:
                target.depth_mask = True
                ctx.disable(gl.BLEND)

    def _reflection(self, size, vp, eye):
        dims = tuple(max(1, n // 2) for n in size)
        if self.mirror is None or self.mirror.size != dims:
            self._release_mirror()
            tex = self.ctx.texture(dims, 4, dtype="f2")
            tex.repeat_x = tex.repeat_y = False
            self.mirror = self.ctx.framebuffer([tex], self.ctx.depth_renderbuffer(dims))
        flip = np.diag([1., -1., 1., 1.])
        flip[1, 3] = self.plane * 2
        self.mirror.clear(depth=1.)
        self._opaque(self.mirror, vp @ flip, (flip @ np.append(eye, 1))[:3], True)
        self.mirror.color_attachments[0].use(3)

    def draw(self, frame, target, history, audio):
        seed = self.seed_key(frame.seed)
        if not self.world.fixed and seed != self.built:
            self.rebuild(seed)
        world, ctx = self.world, self.ctx
        control = getattr(frame, "camera", None) or CameraControl()
        view = self.rig.update(frame, control)
        width, height = frame.size
        projection = kit.perspective(view.fov, width / height, .3, 1600.)
        vp = projection @ kit.look_at(view.eye, view.target, view.up)
        sky = world.sky
        horizon = sky["horizon"]
        fog = world.fog["color"] if world.fog["color"] is not None else horizon
        terrain = world.terrain
        drums = (frame.kick, frame.snare, frame.hat, frame.sub)
        note = frame.melody_confidence*.5 + frame.melody*.5
        responses = (*frame.bands, frame.pulse, *drums, note)
        self._uniforms(dict(
            drums=drums, note=max(0., note), powers=frame.powers, power_age=frame.power_age,
            gesture=(frame.sway*2.*frame.knobs[1], frame.motif, frame.melody),
            planet=tuple(world.planet), lead=tuple(view.lead), sun=tuple(sky["sun"]),
            sun_color=tuple(sky["sun_color"]), sky_top=tuple(sky["top"]), sky_horizon=tuple(horizon),
            fog_color=tuple(fog), fog_density=world.fog["density"], time=frame.time, pulse=frame.pulse,
            glow_gain=2 * frame.knobs[3], hue=(frame.knobs[2] - .5) * math.tau, stars=sky["stars"],
            aurora=sky["aurora"], levels=(*frame.bands, frame.pulse), audio=0, box=70., size=world.motes["size"],
            height=float(height), mote_hue=world.motes["hue"], noise_map=2, reflection_map=3,
            shadow_map=4, light_vp=self.light_vp, accent=tuple(palette(world.hues[1])),
            build=0. if frame.gentle or frame.phrase_confidence < .35 else max(0., (frame.phrase_phase-.7)/.3),
            clouds=("water", "clouds", "lava").index(world.water["style"]) if world.water else 0,
            beat_phase=frame.phase if frame.bpm and not frame.gentle else frame.time * .5,
        ))
        target.use()
        audio.use(0)
        self.noise.use(2)
        self.noise.use(3)
        self.shadow.use(4)
        if self.terrain is not None:
            program = self.programs["terrain"]
            program["low"], program["high"] = tuple(terrain.low), tuple(terrain.high)
            program["heights"] = (float(terrain.heights.min()), float(terrain.heights.max()) + 1e-3)
            program["ground_hue"] = terrain.hue
            program["ground_style"] = {"grid": 0, "rock": 1, "street": 2, "arena": 3}[terrain.style]
        if self.plane is not None:
            self._reflection(frame.size, vp, view.eye)
        self._opaque(target, vp, view.eye, False)
        if self.water is not None:
            program = self.programs["water"]
            program["deep"] = tuple(world.water["color"])
            self.water.render()
        if view.shot != "ride":
            count = self._trail(view, 1. if control.speed >= 0 else -1., frame.gentle)
            self.programs["part"]["portal"] = 0
            self.trail_vao.render(instances=count)
        ctx.enable(gl.BLEND)
        ctx.blend_func = gl.ONE, gl.ONE
        program = self.programs["label"]
        forward = unit(view.target - view.eye)
        for label, texture in self.labels:
            texture.use(1)
            program["image"] = 1
            width_world = label.height * texture.width / texture.height
            if label.face is None:
                right = unit(np.cross(forward, view.up))
                up = np.cross(right, forward)
            else:
                yaw = math.radians(label.face)
                right = np.array([math.cos(yaw), 0, -math.sin(yaw)])
                up = np.array([0., 1., 0.])
            program["center"], program["right"], program["up"] = (tuple(label.at), tuple(right * width_world),
                                                                  tuple(up * label.height))
            pulse = max(0., responses[label.react]) if label.react >= 0 else 0.
            program["tint"] = tuple(label.color)
            program["strength"] = label.glow * 2 * frame.knobs[3] * (.6 + 1.2 * pulse)
            self.label_vao.render(gl.TRIANGLE_STRIP, vertices=4)
        if self.motes is not None:
            ctx.enable(gl.PROGRAM_POINT_SIZE)
            self.motes.render(gl.POINTS)
            ctx.disable(gl.PROGRAM_POINT_SIZE)
        ctx.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA
        ctx.disable(gl.BLEND | gl.DEPTH_TEST)
        self.status = (f"{world.title}  " if world.named else "") + self._status(view, control)

    @staticmethod
    def _status(view, control):
        if view.shot == "free":
            return f"Free fly  FOV {view.fov:.0f}\u00b0  (F / C: back to track)"
        director = " (director)" if control.director else ""
        speed = f"  Speed \u00d7{control.speed:.2f}" if control.speed != 1 else ""
        return f"Cam {view.shot.title()}{director}  FOV {view.fov:.0f}\u00b0{speed}"

    def release(self):
        self._release_scene()
        for resource in (self.laser_vao, self.noise, self.trail_vao, self.trail_buffer, self.sky_vao, self.label_vao,
                         *(buffer for buffer, _ in self.meshes.values()), *self.programs.values()):
            resource.release()


def from_file(ctx, path, seed=0.):
    """The `"kind": "world"` entry point. Builds (and so validates) the world.json world right away."""
    return WorldVisual(ctx, lambda key: load_world(path, key), seed)
