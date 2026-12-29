"""A 3D stage with an OBJ model surrounded by 96 GPU spectrum bars.

Replace model.obj with any Wavefront OBJ to put your own logo or model on stage.
"""

import math

import moderngl as gl
import numpy as np

import kit

BARS = 96

SOLID_VERTEX = """#version 330 core
in vec3 position, normal;
in float slot;
uniform mat4 view_projection;
uniform mat4 model;
uniform sampler2D audio;
uniform float bar_height, pulse;
uniform int bars;
uniform bool mirror;
out vec3 world_normal, world;
out float level, hue;
void main() {
    vec3 p = position;
    if (bars > 0) {
        float x = slot / float(bars);
        level = texture(audio, vec2(x, .25)).r;
        float angle = 6.283185 * x;
        p = p * vec3(.06, 0., .06) + vec3(0., 1., 0.) * max(position.y, 0.)
            * (.05 + level * (1.2 + 2.6 * bar_height) + .15 * pulse);
        mat2 turn = mat2(cos(angle), sin(angle), -sin(angle), cos(angle));
        p.xz = turn * (p.xz + vec2(2.4, 0.));
        p.y -= 1.;
        world_normal = vec3(turn * normal.xz, normal.y).xzy;
        hue = x;
    } else {
        level = 1.;
        hue = .5;
        world_normal = mat3(model) * normal;
        p = (model * vec4(p, 1.)).xyz;
    }
    world = p;
    if (mirror) p.y = -2. - p.y;
    gl_Position = view_projection * vec4(p, 1.);
}
"""
SOLID_FRAGMENT = """#version 330 core
in vec3 world_normal, world;
in float level, hue;
uniform vec3 eye;
uniform float tint, pulse, time;
uniform int bars;
uniform bool mirror;
out vec4 color;
vec3 palette(float h) { return .55 + .45 * cos(6.283185 * (h + vec3(0, .67, .33))); }
void main() {
    vec3 n = normalize(world_normal), v = normalize(eye - world);
    float light = .2 + .8 * max(dot(n, normalize(vec3(.3, 1., .5))), 0.);
    float rim = pow(1. - abs(dot(n, v)), 2.5);
    vec3 ink = palette(tint + .35 * hue + .2 * level);
    vec3 r = reflect(-v,n);
    float band = abs(r.y+.28*sin(4.*r.x+time*.44));
    vec3 c = ink * ink * light * .66 + ink * rim * (.64+pulse);
    c += (.46+.54*ink)*(1.45*exp(-band*11.)+.75*exp(-abs(band-.18)*52.));
    if (bars > 0) {
        float y = (world.y+1.)*8.;
        float tile = smoothstep(.04,.16,fract(y));
        c = c*.46 + ink*tile*(.33+level*1.45) + .8*max(n.y,0.);
    } else {
        c += palette(tint+.26+world.y*.22) * (.21 + .48*rim);
        c += vec3(1.,.84,.73)*pow(max(dot(r,normalize(vec3(.33,.67,.5))),0.),22.)*2.;
    }
    if (mirror) c *= .38*exp(-1.32*(world.y+1.));
    color = vec4(c, 1.);
}
"""
ROOM_VERTEX = """#version 330 core
out vec2 ndc;
void main() {
    ndc = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2)*2.-1.;
    gl_Position = vec4(ndc,0.,1.);
}
"""
ROOM_FRAGMENT = """#version 330 core
in vec2 ndc;
uniform mat4 inverse_vp;
uniform vec3 eye;
uniform float tint, pulse, time, mid;
uniform vec3 gesture;
uniform sampler2D audio;
out vec4 color;
vec3 palette(float h) { return .55+.45*cos(6.283185*(h+vec3(0,.67,.33))); }
void main() {
    vec4 far = inverse_vp*vec4(ndc,1.,1.);
    vec3 ray = normalize(far.xyz/far.w-eye);
    vec3 c = vec3(.006,.007,.021);
    vec3 ink = palette(tint+.52);
    float t = (-1.-eye.y)/min(-.001,ray.y);
    vec2 p = eye.xz+ray.xz*t;
    float r = length(p);
    float a = atan(p.y,p.x);
    float edge = min(abs(r-2.68),abs(r-2.12));
    float chase = pow(.5+.5*sin(a*6.-time*3.),4.);
    float deck = exp(-edge*32.)+exp(-abs(r-2.8)*58.)*.6;
    float rings = pow(.5+.5*cos(r*16.-time*2.),16.)*exp(-r*.24);
    c += ink*(deck*(.42+1.35*chase+pulse)+.38*rings);
    c += palette(tint+a/6.283185)*.31*exp(-abs(r-2.4)*2.);
    // Fan of sweeping beams from fixtures around the stage rim.
    for (int i=0;i<12;i++) {
        float f = float(i)/12., angle = f*6.283185;
        vec2 side = vec2(cos(angle),sin(angle));
        vec3 base = vec3(3.35*side.x,-1.,3.35*side.y);
        vec3 dir = normalize(vec3((.6+gesture.y*.3)*side.x+.43*sin(angle+time+gesture.x*.84),1.,(.6+gesture.y*.3)*side.y+.43*cos(angle+time+gesture.x*.84)));
        vec3 delta = base-eye;
        float b = dot(ray,dir);
        float h = (b*dot(ray,delta)-dot(dir,delta))/max(.001,1.-b*b);
        float depth = dot(ray,delta)+h*b;
        if (h>0. && depth>0. && depth<t) {
            float dist = length(ray*depth-delta-dir*h);
            float beam = exp(-dist/(.02+.014*h)) + .15*exp(-dist/(.15+.07*h));
            c += palette(tint+.33+f*.36)*beam*exp(-h*.21)*
                 smoothstep(0.,.19,h)*(.47+1.6*texture(audio,vec2(f,.25)).r+mid*.35);
        }
    }
    color = vec4(c,1.);
}
"""


class SpectrumStage:
    def __init__(self, ctx, folder):
        self.ctx = ctx
        self.resources = []
        try:
            self.room = self.keep(ctx.program(vertex_shader=ROOM_VERTEX, fragment_shader=ROOM_FRAGMENT))
            self.room_vao = self.keep(ctx.vertex_array(self.room, []))
            self.solid = self.keep(ctx.program(vertex_shader=SOLID_VERTEX, fragment_shader=SOLID_FRAGMENT))
            box = self.keep(ctx.buffer(kit.box().tobytes()))
            slots = self.keep(ctx.buffer(np.arange(BARS, dtype="f4").tobytes()))
            self.bars = self.keep(ctx.vertex_array(
                self.solid, [(box, "3f 3f", "position", "normal"), (slots, "1f /i", "slot")]))
            model = kit.load_obj(folder / "model.obj")
            self.model_buffer = self.keep(ctx.buffer(model.tobytes()))
            self.model = self.keep(ctx.vertex_array(
                self.solid, [(self.model_buffer, "3f 3f", "position", "normal")]))
        except BaseException:
            self.release()
            raise

    def keep(self, resource):
        self.resources.append(resource)
        return resource

    def draw(self, frame, target, history, audio):
        ctx = self.ctx
        target.clear(.008, .01, .022)
        width, height = frame.size
        orbit = frame.time * (.12 + .4 * frame.knobs[1])
        eye = np.array([6.2 * math.sin(orbit), 1.9 + .6 * math.sin(frame.time * .21), 6.2 * math.cos(orbit)])
        view_projection = kit.perspective(48, width / height) @ kit.look_at(eye, (0, -.2, 0))

        audio.use(0)
        self.room["audio"] = 0
        self.room["inverse_vp"].write(kit.gl_matrix(np.linalg.inv(view_projection)))
        self.room["eye"] = tuple(eye)
        self.room["time"] = self.solid["time"] = frame.time
        self.room["pulse"] = frame.pulse
        self.room["mid"] = frame.bands[1]+frame.hat
        self.room["gesture"] = (frame.sway, frame.motif, frame.melody)
        self.room["tint"] = frame.seed + frame.knobs[2]+.2*frame.melody
        self.room_vao.render(vertices=3)
        ctx.enable(gl.DEPTH_TEST)
        self.solid["audio"] = 0
        self.solid["view_projection"].write(kit.gl_matrix(view_projection))
        self.solid["eye"] = tuple(eye)
        self.solid["tint"] = frame.seed + frame.knobs[2]+.2*frame.melody
        self.solid["pulse"] = frame.pulse
        self.solid["bar_height"] = frame.knobs[0]

        scale = (.55 + .7 * frame.knobs[3]) * (1 + .08 * frame.sub)
        model = np.eye(4)
        model[:3, :3] = kit.rotation_nd(3, {(0, 2): frame.time * .5+.36*frame.sway, (1, 2): frame.time * .31+.43*frame.motif}) * scale
        model[1, 3] = .1
        self.solid["model"].write(kit.gl_matrix(model))
        for mirror in (True, False):
            self.solid["mirror"] = mirror
            if mirror:
                ctx.enable(gl.BLEND)
                ctx.blend_func = gl.ONE, gl.ONE
            else:
                ctx.disable(gl.BLEND)
            self.solid["bars"] = BARS
            self.bars.render(instances=BARS)
            self.solid["bars"] = 0
            self.model.render()

    def release(self):
        for resource in reversed(self.resources):
            resource.release()
        self.resources.clear()


def create(ctx, folder):
    return SpectrumStage(ctx, folder)
