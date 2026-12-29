"""A 4D tesseract and its 32 edges, projected twice onto the screen."""

from itertools import product

import moderngl as gl
import numpy as np


VERTEX = """#version 330 core
in vec4 a, b;
uniform vec2 resolution;
uniform float time, shell;
uniform vec3 gesture;
uniform vec4 knobs;
out float side, along, depth;

mat2 rot(float x) { return mat2(cos(x),sin(x),-sin(x),cos(x)); }
vec3 project(vec4 p) {
    p.xw = rot(time*(.40+.8*knobs.x)) * p.xw;
    p.yz = rot(time*.36+.33*gesture.y) * p.yz;
    p.yw = rot(time*.23+.37+.5*gesture.x) * p.yw;
    vec3 q = p.xyz / (2.8-p.w);
    q.xy = rot(shell*.21)*q.xy*(1.+.8*shell);
    q.xz = rot(time*.27) * q.xz;
    float camera = 2.68-q.z;
    return vec3(q.xy/camera, camera);
}
void main() {
    vec3 x = project(a), y = project(b);
    vec2 aspect = vec2(resolution.y/resolution.x, 1.);
    vec2 start = x.xy * (1.9) * aspect;
    vec2 stop = y.xy * (1.9) * aspect;
    vec2 line = (stop-start)*resolution;
    vec2 across = vec2(-line.y,line.x) / max(.01,length(line));
    along = (gl_VertexID == 1 || gl_VertexID == 2 || gl_VertexID == 4) ? 1. : 0.;
    side = (gl_VertexID == 0 || gl_VertexID == 1 || gl_VertexID == 3) ? -1. : 1.;
    depth = mix(x.z,y.z,along);
    gl_Position = vec4(mix(start,stop,along) +
                       side*across*(8.+18.*knobs.y)*(3./depth)/resolution,0.,1.);
}
"""
FRAGMENT = """#version 330 core
in float side, along, depth;
uniform float seed, phase, pulse, shell;
uniform vec3 bands;
uniform vec4 knobs;
out vec4 color;
void main() {
    float core = exp(-side*side*28.);
    float halo = exp(-side*side*4.)*.25;
    float travel = pow(.5+.5*cos(6.28318*(along-phase)),12.);
    vec3 ink = .55+.43*cos(6.28318*(seed+knobs.z+depth*.23+vec3(0,.67,.33)));
    float gain = (core + halo) * (.46 + .35*bands.x + .16*pulse)
                 * (1. + travel * knobs.w * .8);
    float joint = exp(-min(along,1.-along)*76.-side*side*6.);
    float filament = exp(-abs(abs(side)-.26)*55.)*.34;
    vec3 light = ink*(gain+filament)*clamp(3.65-depth,.25,1.36);
    light += (.52+.48*ink)*(joint*.78+travel*core*.55+core*.28);
    color = vec4(light*exp(-shell*2.1),1.);
}
"""


class Hyperwire:
    def __init__(self, ctx):
        self.ctx = ctx
        vertices = list(product((-1., 1.), repeat=4))
        edges = [a + vertices[i | (1 << axis)]
                 for i, a in enumerate(vertices) for axis in range(4) if not i & (1 << axis)]
        self.mesh = ctx.buffer(np.asarray(edges, dtype="f4").tobytes())
        try:
            self.program = ctx.program(vertex_shader=VERTEX, fragment_shader=FRAGMENT)
            try:
                self.vao = ctx.vertex_array(self.program, [(self.mesh, "4f 4f /i", "a", "b")])
            except gl.Error:
                self.program.release()
                raise
        except gl.Error:
            self.mesh.release()
            raise

    def draw(self, frame, target, history, audio):
        target.clear(.010, .014, .028)
        self.ctx.enable(gl.BLEND)
        self.ctx.blend_func = (gl.ONE, gl.ONE)
        for name, value in (
            ("gesture", (frame.sway, frame.motif, frame.melody)), ("resolution", frame.size), ("time", frame.time), ("pulse", frame.pulse),
            ("phase", 0. if frame.gentle else frame.phase), ("bands", frame.bands),
            ("knobs", frame.knobs), ("seed", frame.seed + .18*frame.melody),
        ):
            self.program[name] = value
        for shell in (2., 1., 0.):
            self.program["shell"] = shell
            self.vao.render(gl.TRIANGLES, vertices=6, instances=32)

    def release(self):
        for resource in (self.vao, self.program, self.mesh):
            resource.release()


def create(ctx, folder):
    return Hyperwire(ctx)
