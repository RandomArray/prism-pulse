"""70,000 particles ride chaotic flows. Transform feedback keeps the whole swarm on the GPU."""

import math

import moderngl as gl
import numpy as np

import kit

COUNT = 70_000
# Per attractor: scale to a unit-sized figure, center, and time step.
FORMS = ((.040, (0., 0., 25.), .0042), (.62, (0., 0., .65), .011), (.30, (0., 0., 0.), .03),
         (.105, (-3.2, -3.2, -3.2), .0058), (.125, (0., 0., 0.), .012))

STEP = kit.FRAME_GLSL + """
in vec4 state;
out vec4 moved;
uniform int form, former;
uniform vec4 frameA, frameB;   // center and scale
uniform vec2 steps;
uniform float morph, tick;
vec3 flow(int id, vec3 p) {
    if (id == 0) return vec3(10.*(p.y-p.x),p.x*(28.+3.*gesture.y-p.z)-p.y,p.x*p.y-2.6667*p.z);
    if (id == 1) return vec3((p.z-.7)*p.x-3.5*p.y,3.5*p.x+(p.z-.7)*p.y,
        .6+.95*p.z-p.z*p.z*p.z/3.-(p.x*p.x+p.y*p.y)*(1.+.25*p.z)+.1*p.z*p.x*p.x*p.x);
    if (id == 2) return vec3(sin(p.y),sin(p.z),sin(p.x))-(.196+.01*gesture.y)*p;
    if (id == 3) return vec3(-1.89*p.x-4.*p.y-4.*p.z-p.y*p.y,-1.89*p.y-4.*p.z-4.*p.x-p.z*p.z,-1.89*p.z-4.*p.x-4.*p.y-p.x*p.x);
    return vec3(p.y-3.*p.x+2.7*p.y*p.z,1.7*p.y-p.x*p.z+p.z,2.*p.x*p.y-9.*p.z)*.5;
}
vec3 velocity(vec3 w) {
    // Work in display units so different attractors can blend into each other.
    vec3 a = flow(form,w/frameA.w+frameA.xyz)*frameA.w*steps.x;
    if (morph < 1.) a = mix(flow(former,w/frameB.w+frameB.xyz)*frameB.w*steps.y,a,morph);
    return a;
}
void main() {
    vec3 p = state.xyz;
    float id = float(gl_VertexID);
    float dt = tick*(.8+.4*hash(id));
    vec3 k = velocity(p+.5*dt*velocity(p));
    float speed = length(k);
    p += k*dt*min(1.,.25/max(speed*dt,1e-4));
    if (powers.x > 0.) {
        float front = power_age.x*2.3;
        float push = exp(-pow((length(p)-front)*3.,2.))*powers.x*exp(-power_age.x*.7);
        vec3 off = vec3(hash(id*1.7),hash(id*2.3+1.),hash(id*3.1+2.))-.5;
        p += (normalize(p+1e-4)*.7+off*1.6)*push*tick*.09;
    }
    float life = state.w+delta*(.05+.12*hash(id*.7));
    // Reseed strays and old particles close to the origin of the figure.
    if (life > 1. || dot(p,p) > 16. || p != p) {
        vec3 r = vec3(hash(id+seed+time),hash(id*1.3+time*1.7),hash(id*2.1+time*.6))-.5;
        p = r*.5+vec3(.05);
        life = 0.;
    }
    moved = vec4(p,life);
}
"""
VERTEX = kit.FRAME_GLSL + """
in vec4 state, before;
uniform mat4 vp;
uniform float stretch;
out vec3 tint;
void main() {
    // Two vertices per instance: a streak along the direction of travel.
    vec3 v = state.xyz-before.xyz;
    float speed = length(v);
    if (speed > .3) v = vec3(0.);
    vec3 p = state.xyz-float(gl_VertexID)*v*stretch;
    gl_Position = vp*vec4(p,1.);
    float id = float(gl_InstanceID);
    float band = spectrum(fract(id*.61803)*.85);
    float hue = seed+knobs.z+.24*state.y+.16*length(state.xyz)+.12*gesture.z+min(speed*3.,.25);
    float depth = clamp(2.6/gl_Position.w,.2,1.6);
    tint = mix(palette(hue),vec3(1.),.12+.25*drums.z*step(.9,hash(id)))*(.3+1.5*band+.35*drums.w+1.5*powers.x*exp(-power_age.x*2.));
    tint *= sin(3.1416*clamp(state.w,0.,1.))*depth*depth*(.03+.1*knobs.w)*(1.-.72*powers.z)*(1.-.75*float(gl_VertexID));
}
"""
FRAGMENT = """#version 330 core
in vec3 tint;
out vec4 color;
void main() { color = vec4(tint,1.); }
"""
FADE = kit.FRAME_GLSL + """
in vec2 uv;
uniform sampler2D past;
out vec4 color;
void main() {
    vec2 p = uv-.5;
    vec3 c = texture(past,.5+rot(.002*gesture.x)*p*.9975).rgb;
    float keep = gentle ? 0. : exp(-delta/(.075+.16*knobs.y+.9*powers.z));
    vec3 room = palette(seed+knobs.z+.55)*.012*exp(-dot(p,p)*5.);
    color = vec4(c*keep+room*(1.-keep),1.);
}
"""
SHOW = """#version 330 core
in vec2 uv;
uniform sampler2D past;
out vec4 color;
void main() { vec3 c = texture(past,uv).rgb; float m = max(c.r,max(c.g,c.b)); c *= 1.5/(1.+.75*m); color = vec4(c+.12*max(m-2.,0.)/(1.+m),1.); }
"""


class Garden:
    def __init__(self, ctx, folder):
        self.ctx = ctx
        self.gl = kit.Resources(ctx)
        self.canvas = None
        self.form = None
        self.former, self.morph, self.beats, self.armed = 0, 1., 0, True
        try:
            rng = np.random.default_rng(7)
            data = np.column_stack((rng.normal(0, .3, (COUNT, 3)), rng.random(COUNT))).astype("f4")
            self.buffers = [self.gl.keep(ctx.buffer(data.tobytes())) for _ in range(2)]
            self.stepper = self.gl.program(STEP, None, varyings=["moved"])
            self.program = self.gl.program(VERTEX, FRAGMENT)
            self.steps = [self.gl.keep(ctx.vertex_array(self.stepper, [(b, "4f", "state")])) for b in self.buffers]
            self.draws = [self.gl.keep(ctx.vertex_array(self.program, [
                (self.buffers[i], "4f /i", "state"), (self.buffers[1 - i], "4f /i", "before")])) for i in range(2)]
            self.fade, self.show = self.gl.screen(FADE), self.gl.screen(SHOW)
        except BaseException:
            self.release()
            raise
        self.front = 0

    def _canvas(self, size):
        if self.canvas is None or self.canvas.size != size:
            if self.canvas is not None:
                self.canvas.release()
            self.canvas = kit.Resources(self.ctx)
            self.canvas.size = size
            self.canvas.pair = [self.canvas.surface(size) for _ in range(2)]
        return self.canvas.pair

    def _choose(self, frame):
        if self.form is None:
            self.form = self.former = int(frame.seed * 997) % len(FORMS)
        self.beats += frame.beat
        fired = frame.powers[1] > .3 and self.armed
        self.armed = frame.powers[1] < .1
        if self.morph >= 1. and (fired or self.beats >= 32):
            self.former, self.form = self.form, (self.form + 1 + self.beats % 3) % len(FORMS)
            self.morph, self.beats = 0., 0
        self.morph = min(1., self.morph + frame.delta / 2.2)

    def draw(self, frame, target, history, audio):
        ctx = self.ctx
        self._choose(frame)
        audio.use(0)
        a, b = FORMS[self.form], FORMS[self.former]
        ease = self.morph * self.morph * (3 - 2 * self.morph)
        tick = min(2., frame.delta * 60) * (.35 + .9 * frame.knobs[0] + .5 * frame.sub) * (.4 if frame.gentle else 1.)
        kit.set_frame(self.stepper, frame, form=self.form, former=self.former, morph=ease, tick=tick,
                      frameA=(*a[1], a[0]), frameB=(*b[1], b[0]), steps=(a[2], b[2]))
        back = 1 - self.front
        self.steps[self.front].transform(self.buffers[back], gl.POINTS, vertices=COUNT)
        self.front = back

        first, second = self._canvas(frame.size)
        second.use()
        first.color_attachments[0].use(1)
        kit.set_frame(self.fade.program, frame, past=1)
        self.fade.render(vertices=3)
        width, height = frame.size
        angle = frame.time * .13 + frame.seed * 6
        eye = 2.75 * np.array([math.cos(angle), .34 * math.sin(frame.time * .11), math.sin(angle)])
        vp = kit.perspective(50, width / height, .05, 30.) @ kit.look_at(eye, (0, 0, 0), (.12 * frame.sway, 1., 0.))
        ctx.enable(gl.BLEND)
        ctx.blend_func = gl.ONE, gl.ONE
        kit.set_frame(self.program, frame, vp=vp, stretch=1.6 + 2.5 * frame.knobs[1])
        self.draws[self.front].render(gl.LINES, vertices=2, instances=COUNT)
        ctx.disable(gl.BLEND)
        self.canvas.pair.reverse()

        target.use()
        second.color_attachments[0].use(1)
        self.show.program["past"] = 1
        self.show.render(vertices=3)

    def release(self):
        if self.canvas is not None:
            self.canvas.release()
        self.gl.release()


def create(ctx, folder):
    return Garden(ctx, folder)
