"""Helpers for Python presets: models, text, cameras and higher-dimensional rotation.

Python presets can `import kit`. Every function returns plain NumPy data or
ModernGL objects owned by the caller, so release what you create.
"""

import math
from itertools import combinations
from pathlib import Path

import numpy as np


def load_obj(path, normalize=True):
    """Read a Wavefront OBJ into flat-shaded triangles: an (N, 6) float32 array of xyz + normal."""
    positions, normals, triangles = [], [], []
    for number, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        parts = line.split()
        if not parts:
            continue
        try:
            if parts[0] == "v":
                positions.append([float(x) for x in parts[1:4]])
            elif parts[0] == "vn":
                normals.append([float(x) for x in parts[1:4]])
            elif parts[0] == "f":
                corners = []
                for corner in parts[1:]:
                    fields = corner.split("/")
                    vertex = int(fields[0])
                    normal = int(fields[2]) if len(fields) > 2 and fields[2] else 0
                    corners.append((vertex - 1 if vertex > 0 else len(positions) + vertex,
                                    normal - 1 if normal > 0 else (len(normals) + normal if normal else None)))
                for i in range(1, len(corners) - 1):
                    triangles.append((corners[0], corners[i], corners[i + 1]))
        except (ValueError, IndexError) as exc:
            raise ValueError(f"{path}:{number}: malformed OBJ line {line!r}") from exc
    if not triangles:
        raise ValueError(f"{path}: no faces")
    points = np.asarray(positions, dtype="f8")
    try:
        tri = points[[[corner[0] for corner in t] for t in triangles]]
    except IndexError as exc:
        raise ValueError(f"{path}: face references a missing vertex") from exc
    face = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    face /= np.maximum(np.linalg.norm(face, axis=1, keepdims=True), 1e-12)
    shading = np.repeat(face[:, None], 3, axis=1)
    if normals:
        table = np.asarray(normals, dtype="f8")
        for t, corners in enumerate(triangles):
            for c, (_, n) in enumerate(corners):
                if n is not None and 0 <= n < len(table):
                    shading[t, c] = table[n] / max(np.linalg.norm(table[n]), 1e-12)
    if normalize:
        low, high = tri.reshape(-1, 3).min(axis=0), tri.reshape(-1, 3).max(axis=0)
        tri = (tri - (low + high) / 2) / max(np.max(high - low) / 2, 1e-12)
    return np.concatenate((tri, shading), axis=2).reshape(-1, 6).astype("f4")


def box():
    """A unit cube (corners at +/-1) as flat-shaded triangles: (36, 6) float32 xyz + normal."""
    faces = []
    for axis in range(3):
        for sign in (-1., 1.):
            quad = np.zeros((4, 3))
            quad[:, axis] = sign
            quad[:, (axis + 1) % 3] = [-1, 1, 1, -1]
            quad[:, (axis + 2) % 3] = [-1, -1, 1, 1]
            if sign < 0:
                quad = quad[::-1]
            normal = np.zeros(3)
            normal[axis] = sign
            for tri in (quad[[0, 1, 2]], quad[[0, 2, 3]]):
                faces.extend(np.column_stack((tri, np.tile(normal, (3, 1)))))
    return np.asarray(faces, dtype="f4")


def _grid_triangles(points, normals):
    """Two triangles per cell of a (U+1, V+1) grid of points and normals."""
    corners = [(slice(None, -1), slice(None, -1)), (slice(1, None), slice(None, -1)),
               (slice(1, None), slice(1, None)), (slice(None, -1), slice(1, None))]
    quads = [np.concatenate((points[c], normals[c]), axis=-1) for c in corners]
    triangles = np.stack([quads[i] for i in (0, 1, 2, 0, 2, 3)], axis=2)
    return triangles.reshape(-1, 6).astype("f4")


def _disc(y, segments, facing):
    angle = np.linspace(0, 2 * np.pi, segments + 1)
    rim = np.column_stack((np.cos(angle), np.full_like(angle, y), np.sin(angle)))
    if facing > 0:
        rim = rim[::-1]
    center = np.tile([0., y, 0.], (segments, 1))
    tris = np.stack((center, rim[:-1], rim[1:]), axis=1).reshape(-1, 3)
    return np.column_stack((tris, np.tile([0., facing, 0.], (len(tris), 1)))).astype("f4")


def sphere(segments=24, rings=12):
    """A unit sphere with smooth normals: (N, 6) float32 xyz + normal."""
    theta, phi = np.meshgrid(np.linspace(0, np.pi, rings + 1), np.linspace(0, 2 * np.pi, segments + 1), indexing="ij")
    points = np.stack((np.sin(theta) * np.cos(phi), np.cos(theta), np.sin(theta) * np.sin(phi)), axis=-1)
    return _grid_triangles(points[::-1], points[::-1])


def cylinder(segments=24):
    """Radius 1, y from -1 to 1, capped."""
    phi, y = np.meshgrid(np.linspace(0, 2 * np.pi, segments + 1), (-1., 1.), indexing="ij")
    points = np.stack((np.cos(phi), y, np.sin(phi)), axis=-1)
    normals = points * [1, 0, 1]
    return np.concatenate((_grid_triangles(points[::-1], normals[::-1]), _disc(-1, segments, -1), _disc(1, segments, 1)))


def cone(segments=24):
    """Base radius 1 at y = -1, apex at y = 1, capped."""
    phi, v = np.meshgrid(np.linspace(0, 2 * np.pi, segments + 1), (0., 1.), indexing="ij")
    points = np.stack((np.cos(phi) * (1 - v), 2 * v - 1, np.sin(phi) * (1 - v)), axis=-1)
    normals = np.stack((2 * np.cos(phi), np.ones_like(phi), 2 * np.sin(phi)), axis=-1) / math.sqrt(5)
    return np.concatenate((_grid_triangles(points[::-1], normals[::-1]), _disc(-1, segments, -1)))


def ring(radius_x=.9, radius_y=.9, center_y=0., thickness=.1, arc=2 * np.pi, segments=64, sides=12):
    """A tube swept around an ellipse in the XY plane; the cross-section reaches z = +/-1.

    `torus()` is a closed ring and `arch()` the upper half of a tall one, both
    inside the [-1, 1] cube, so the usual per-axis size scaling applies.
    """
    t, a = np.meshgrid(np.linspace(0, arc, segments + 1), np.linspace(0, 2 * np.pi, sides + 1), indexing="ij")
    radial = np.stack((np.cos(t) / radius_x, np.sin(t) / radius_y, np.zeros_like(t)), axis=-1)
    radial /= np.linalg.norm(radial, axis=-1, keepdims=True)
    center = np.stack((radius_x * np.cos(t), center_y + radius_y * np.sin(t), np.zeros_like(t)), axis=-1)
    z = np.array([0., 0., 1.])
    points = center + radial * (thickness * np.cos(a))[..., None] + z * np.sin(a)[..., None]
    normals = radial * (np.cos(a) / thickness)[..., None] + z * np.sin(a)[..., None]
    normals /= np.linalg.norm(normals, axis=-1, keepdims=True)
    return _grid_triangles(points, normals)


def torus():
    return ring()


def arch():
    return ring(.9, 1.9, -1., arc=np.pi, segments=40)


def _facets(points):
    """Triangulate a surface of revolution with hard edges and remove pole degeneracies."""
    triangles = _grid_triangles(points[::-1], points[::-1]).reshape(-1, 3, 6)[:, :, :3]
    normals = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    lengths = np.linalg.norm(normals, axis=1)
    valid = lengths > 1e-7
    return np.column_stack((triangles[valid].reshape(-1, 3),
                            np.repeat(normals[valid] / lengths[valid, None], 3, axis=0)))


def cliff():
    """A fractured basalt shelf with an uneven rim, terraced overhangs and a flat crown."""
    angles = np.linspace(0., 2*np.pi, 49)[:, None]
    y = np.array([-1., -.91, -.71, -.58, -.41, -.29, -.22, .1, .16, .48, .54, .82, .96, 1., 1.])
    radius = np.array([0., .16, .23, .27, .46, .46, .6, .69, .81, .83, .93, 1., .94, .9, 0.])
    ridge = .86 + .06*np.cos(5*angles) + .05*np.sin(11*angles) + .03*np.sin(17*angles)
    r = radius * (ridge - .09*np.sin(21*angles+13*y)**2)
    height = y + .065*np.sin(9*angles+y*4)*(1-y*y)
    return _facets(np.stack((r*np.cos(angles), height, r*np.sin(angles)), axis=-1))


def crystal():
    """A hexagonal crystal with a beveled tip and a closed base."""
    angles = np.linspace(0., 2*np.pi, 7)[:, None]
    radius = np.array([0., .76, 1., .92, 0.])
    y = np.array([-1., -1., -.41, .62, 1.])
    return _facets(np.stack((radius*np.cos(angles), np.tile(y, (7, 1)), radius*np.sin(angles)), axis=-1))


def fir():
    """Tiered evergreen silhouette, instanced in groves."""
    angles = np.linspace(0., 2*np.pi, 10)[:, None]
    y = np.array([-1., -1., -.75, -.72, -.16, -.28, .29, .21, .61, .51, 1.])
    r = np.array([0., .11, .11, 1., .42, .83, .29, .63, .17, .39, 0.])
    r = r * (.9 + .1*np.cos(angles*4+y*11))
    return _facets(np.stack((r*np.cos(angles), np.tile(y, (10, 1)), r*np.sin(angles)), axis=-1))


def text_texture(ctx, text, size=96, color=(255, 255, 255)):
    """Render text with pygame into an RGBA ModernGL texture (bottom row first)."""
    import pygame as pg

    if not pg.font.get_init():
        pg.font.init()
    pixels = pg.font.Font(None, size).render(text, True, color)
    texture = ctx.texture(pixels.get_size(), 4, pg.image.tobytes(pixels, "RGBA", True))
    texture.build_mipmaps()
    return texture


def perspective(fov_degrees, aspect, near=.1, far=100.):
    f = 1 / math.tan(math.radians(fov_degrees) / 2)
    return np.array([[f / aspect, 0, 0, 0], [0, f, 0, 0],
                     [0, 0, (far + near) / (near - far), 2 * far * near / (near - far)],
                     [0, 0, -1, 0]])


def look_at(eye, target, up=(0., 1., 0.)):
    eye, target = np.asarray(eye, "f8"), np.asarray(target, "f8")
    forward = target - eye
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, up)
    right /= np.linalg.norm(right)
    view = np.eye(4)
    view[:3, :3] = [right, np.cross(right, forward), -forward]
    view[:3, 3] = -view[:3, :3] @ eye
    return view


FULLSCREEN = """#version 330 core
out vec2 uv;
void main() {
    uv = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
    gl_Position = vec4(uv * 2. - 1., 0., 1.);
}
"""
# Paste in front of your own GLSL to get the names that `set_frame` fills in.
FRAME_GLSL = """#version 330 core
const float TAU = 6.283185;
uniform vec2 resolution;
uniform float time, delta, age, pulse, transient, bpm, phase, seed;
uniform float bar_phase, phrase_phase, phrase_confidence;
uniform vec4 drums, knobs;
uniform vec3 gesture, bands, powers, power_age;
uniform float melody_hz, melody_confidence, beat_confidence;
uniform bool beat, onset, gentle;
uniform sampler2D audio;
vec3 palette(float h) { return .55 + .45 * cos(TAU * (h + vec3(0,.67,.33))); }
mat2 rot(float a) { return mat2(cos(a),sin(a),-sin(a),cos(a)); }
float spectrum(float x) { return texture(audio,vec2(clamp(x,0.,1.),.25)).r; }
float waveform(float x) { return texture(audio,vec2(clamp(x,0.,1.),.75)).r; }
float hash(float x) { return fract(sin(x*41.31+13.5)*3451.18); }
"""


def frame_uniforms(frame):
    """The documented GLSL names and their values for this frame."""
    return dict(
        resolution=frame.size, time=frame.time, delta=frame.delta, age=frame.age, bands=frame.bands,
        pulse=frame.pulse, transient=frame.transient, bpm=frame.bpm, phase=frame.phase, beat=frame.beat,
        onset=frame.onset, gentle=frame.gentle, seed=frame.seed, knobs=frame.knobs, audio=0,
        bar_phase=frame.bar_phase, phrase_phase=frame.phrase_phase, phrase_confidence=frame.phrase_confidence,
        drums=(frame.kick, frame.snare, frame.hat, frame.sub), gesture=(frame.sway, frame.motif, frame.melody),
        melody_hz=frame.melody_hz, melody_confidence=frame.melody_confidence,
        beat_confidence=frame.beat_confidence, powers=frame.powers, power_age=frame.power_age)


def set_uniforms(program, **values):
    """Set the uniforms the compiler kept and ignore the rest. 4x4 matrices are transposed for you."""
    for name, value in values.items():
        if name in program:
            if isinstance(value, np.ndarray) and value.ndim == 2:
                program[name].write(gl_matrix(value))
            else:
                program[name] = value


def set_frame(program, frame, **extra):
    """Fill in every frame uniform that `program` declares, plus your own. Bind `audio` to unit 0."""
    set_uniforms(program, **frame_uniforms(frame), **extra)


class Resources:
    """Owns GL objects so a preset can release everything, even if setup fails halfway."""

    def __init__(self, ctx):
        self.ctx = ctx
        self.owned = []

    def keep(self, resource):
        self.owned.append(resource)
        return resource

    def program(self, vertex, fragment, varyings=()):
        if varyings:
            return self.keep(self.ctx.program(vertex_shader=vertex, varyings=varyings))
        return self.keep(self.ctx.program(vertex_shader=vertex, fragment_shader=fragment))

    def screen(self, fragment):
        """A full-screen pass: render it with `vertices=3`."""
        return self.keep(self.ctx.vertex_array(self.program(FULLSCREEN, fragment), []))

    def surface(self, size, dtype="f2", components=4, repeat=False):
        """An off-screen floating-point image to draw into. Sample `.color_attachments[0]`."""
        texture = self.keep(self.ctx.texture(size, components, dtype=dtype))
        texture.repeat_x = texture.repeat_y = repeat
        target = self.keep(self.ctx.framebuffer([texture]))
        previous = self.ctx.fbo
        target.clear()
        if previous is not None:
            previous.use()
        return target

    def release(self):
        for resource in reversed(self.owned):
            resource.release()
        self.owned.clear()


# Paste after FRAME_GLSL to use what a `Listener` hears.
LISTEN_GLSL = """
uniform sampler2D tones;
uniform vec3 mood;      // eased bass, highs and melody
uniform vec4 echoes;    // seconds since the last four kicks
float tone(float x) { return texture(tones,vec2(clamp(x,0.,1.),.5)).r; }
// Soft waves that each kick sends out, at a distance d from where they start.
float echo(float d, float speed, float sharp) {
    vec4 gap = (d-echoes*speed)*sharp;
    return dot(exp(-gap*gap),exp(-echoes*.6)*smoothstep(0.,.2,echoes));
}
"""
_EASE = FRAME_GLSL + """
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


def approach(value, target, step, seconds):
    """Ease `value` toward `target`, covering about two thirds of the gap every `seconds`."""
    return value + (target - value) * (1. - math.exp(-step / seconds))


class Listener:
    """Turns music into slow light: an eased mood, a smoothed spectrum and waves launched by kicks.

    Nothing it returns jumps, so a scene can follow the music without shaking.
    """

    def __init__(self, resources):
        self.last = None
        self.mood = [0., 0., 0.]
        self.echoes, self.next_echo, self.kick = [100.] * 4, 0, 0.
        self.ease = resources.screen(_EASE)
        self.tones = [resources.surface((128, 1), "f2", 1) for _ in range(2)]
        self.elapsed = 0.

    def hear(self, frame):
        """Call once per frame. Returns the seconds since the previous call, at most 0.1."""
        step = 0. if self.last is None else max(0., min(.1, frame.time - self.last))
        self.last, self.elapsed = frame.time, step
        heard = (max(frame.sub, .7 * frame.bands[0]), max(frame.hat, frame.bands[2]), frame.melody)
        for i, value in enumerate(heard):
            self.mood[i] = approach(self.mood[i], value, step, .33 if value > self.mood[i] else .9)
        self.echoes = [min(100., age + step) for age in self.echoes]
        if frame.kick > .35 and self.kick <= .35 and min(self.echoes) > .42:
            self.echoes[self.next_echo] = 0.
            self.next_echo = (self.next_echo + 1) % 4
        self.kick = frame.kick
        return step

    def listen(self, frame, target, audio, unit=1):
        """Update the smoothed spectrum, bind it to `unit` and return the uniforms for LISTEN_GLSL."""
        audio.use(0)
        self.tones.reverse()
        self.tones[0].use()
        self.tones[1].color_attachments[0].use(unit)
        set_frame(self.ease.program, frame, before=unit, follow=1. - math.exp(-self.elapsed * 3.))
        self.ease.render(vertices=3)
        target.use()
        self.tones[0].color_attachments[0].use(unit)
        return dict(tones=unit, mood=tuple(self.mood), echoes=tuple(self.echoes))


def view_basis(eye, target, up=(0., 1., 0.)):
    """Eye, right, up and forward as arrays, for a ray-marched camera."""
    view = look_at(eye, target, up)
    return np.asarray(eye, "f8"), view[0, :3], view[1, :3], -view[2, :3]


def gl_matrix(matrix):
    """Bytes for a `uniform mat4` (or matN) written with `program[name].write(...)`."""
    return np.asarray(matrix, dtype="f4").T.tobytes()


def rotation_nd(dimensions, angles):
    """Compose rotations in every coordinate plane of N-D space.

    `angles` maps plane pairs such as (0, 3) for XW to radians. Unlisted planes
    stay fixed. Use it to tumble tesseracts, 5-cubes or any point cloud on the CPU.
    """
    matrix = np.eye(dimensions)
    for (a, b), angle in angles.items():
        if not (0 <= a < dimensions and 0 <= b < dimensions and a != b):
            raise ValueError(f"invalid rotation plane {(a, b)} in {dimensions}D")
        step = np.eye(dimensions)
        c, s = math.cos(angle), math.sin(angle)
        step[a, a] = step[b, b] = c
        step[a, b], step[b, a] = -s, s
        matrix = step @ matrix
    return matrix


def hypercube(dimensions):
    """Vertices and edge index pairs of an N-dimensional cube with corners at +/-1."""
    count = 1 << dimensions
    vertices = np.array([[1. if i & (1 << axis) else -1. for axis in range(dimensions)]
                         for i in range(count)])
    edges = [(a, b) for a, b in combinations(range(count), 2) if bin(a ^ b).count("1") == 1]
    return vertices, np.array(edges)


def project_down(points, distance=3.):
    """Perspective-project N-D points one dimension at a time until three remain."""
    points = np.asarray(points, "f8")
    while points.shape[1] > 3:
        points = points[:, :-1] / (distance - points[:, -1:])
    return points


def noise_volume(gl, size=64, seed=3):
    """Smooth 3D noise that wraps in every direction, so one texture lookup replaces dozens of hashes."""
    wave = np.fft.fftfreq(size) * size
    x, y, z = np.meshgrid(wave, wave, wave, indexing="ij")
    far = np.sqrt(x * x + y * y + z * z)
    # Soft lumps of many sizes. A narrow band of sizes would look like fingerprints.
    keep = np.exp(-(far / 9.) ** 2) * (far > 1.5)
    noise = np.fft.ifftn(np.fft.fftn(np.random.default_rng(seed).normal(size=(size,) * 3)) * keep).real
    noise = (np.clip(.5 + .2 * noise / noise.std(), 0, 1) * 255).astype("u1")
    texture = gl.keep(gl.ctx.texture3d((size,) * 3, 1, noise.tobytes()))
    texture.repeat_x = texture.repeat_y = texture.repeat_z = True
    return texture
