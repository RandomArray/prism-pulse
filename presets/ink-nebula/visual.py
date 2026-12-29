"""A real incompressible fluid. The music stirs it, and glowing ink shows every current."""

import math

import moderngl as gl
import numpy as np

import kit

FLOW, DYE = (240, 136), (960, 540)
PRESSURE_STEPS = 18
HEAD = kit.FRAME_GLSL + """
in vec2 uv;
uniform sampler2D field, flow, pressure;
uniform float dt;
out vec4 color;
const float ASPECT = 16./9.;
"""
# Velocity is in screen heights per second.
FORCE = HEAD + """
uniform vec4 jets[6];    // position, direction
uniform vec2 strength[6];
void main() {
    vec2 px = 1./vec2(textureSize(field,0));
    vec2 v0 = texture(field,uv).xy;
    vec2 v = texture(field,uv-v0*dt/vec2(ASPECT,1.)).xy*exp(-dt*.32);
    vec2 p = (uv-.5)*vec2(ASPECT,1.);
    // Vorticity confinement returns the small curls that the grid smears away.
    float l = texture(field,uv-vec2(px.x,0.)).z, r = texture(field,uv+vec2(px.x,0.)).z;
    float b = texture(field,uv-vec2(0.,px.y)).z, t = texture(field,uv+vec2(0.,px.y)).z;
    vec2 g = vec2(abs(r)-abs(l),abs(t)-abs(b));
    g /= length(g)+1e-3;
    v += dt*(.05+.42*knobs.y)*vec2(g.y,-g.x)*texture(field,uv).z*.05;
    for (int i=0;i<6;i++) {
        vec2 q = p-jets[i].xy;
        v += dt*jets[i].zw*strength[i].x*exp(-dot(q,q)*190.);
    }
    float d = length(p);
    vec2 out_ = p/max(d,.02);
    if (powers.x > 0.) v += dt*out_*exp(-pow((d-power_age.x*.55)*8.,2.))*powers.x*6.*exp(-power_age.x*1.6);
    v += dt*powers.y*(vec2(-p.y,p.x)*7.*exp(-d*d*3.)-p*2.2);
    v.y -= dt*powers.z*.5*texture(flow,uv).a;
    vec2 wall = smoothstep(vec2(0.),px*3.,uv)*smoothstep(vec2(0.),px*3.,1.-uv);
    color = vec4(clamp(v*wall.x*wall.y,-3.,3.),0.,1.);
}
"""
CURL = HEAD + """
void main() {
    vec2 px = 1./vec2(textureSize(field,0));
    vec2 l = texture(field,uv-vec2(px.x,0.)).xy, r = texture(field,uv+vec2(px.x,0.)).xy;
    vec2 b = texture(field,uv-vec2(0.,px.y)).xy, t = texture(field,uv+vec2(0.,px.y)).xy;
    float s = .5/px.y;
    color = vec4(.5*(r.x-l.x+t.y-b.y),0.,((r.y-l.y)-(t.x-b.x))*s,1.);
}
"""
JACOBI = HEAD + """
void main() {
    vec2 px = 1./vec2(textureSize(field,0));
    float s = texture(field,uv-vec2(px.x,0.)).x+texture(field,uv+vec2(px.x,0.)).x
             +texture(field,uv-vec2(0.,px.y)).x+texture(field,uv+vec2(0.,px.y)).x;
    color = vec4((s-texture(pressure,uv).x)*.25,0.,0.,1.);
}
"""
PROJECT = HEAD + """
uniform sampler2D curl;
void main() {
    vec2 px = 1./vec2(textureSize(field,0));
    vec2 g = vec2(texture(pressure,uv+vec2(px.x,0.)).x-texture(pressure,uv-vec2(px.x,0.)).x,
                  texture(pressure,uv+vec2(0.,px.y)).x-texture(pressure,uv-vec2(0.,px.y)).x);
    color = vec4(texture(field,uv).xy-.5*g,texture(curl,uv).z,1.);
}
"""
INK = HEAD + """
uniform vec4 jets[6];
uniform vec2 strength[6];
void main() {
    vec2 v = texture(flow,uv).xy;
    vec4 c = texture(field,uv-v*dt/vec2(ASPECT,1.))*exp(-dt*(.62-.46*knobs.w));
    vec2 p = (uv-.5)*vec2(ASPECT,1.);
    for (int i=0;i<6;i++) {
        vec2 q = p-jets[i].xy;
        float w = exp(-dot(q,q)*420.)*strength[i].y*dt;
        float hue = seed+knobs.z+float(i)*.13+time*.021+.1*gesture.z;
        c += vec4(palette(hue)*palette(hue+.04)*2.2,1.)*w;
    }
    if (powers.x > 0.) {
        float d = length(p);
        c += vec4(mix(vec3(1.,.75,.4),palette(seed+knobs.z+d*1.4),.55),.6)*exp(-pow((d-.05-power_age.x*.3)*15.,2.))
            *step(power_age.x,.7)*powers.x*dt*2.6;
    }
    if (powers.z > 0.) {
        float lane = floor(p.x*17.);
        float id = hash(lane+floor(time*2.7)*13.);
        vec2 q = vec2(fract(p.x*17.)-.5,(p.y-.46)*9.);
        c += vec4(palette(seed+knobs.z+id*.6),1.)*step(.52,id)*exp(-dot(q,q)*9.)*powers.z*dt*20.;
    }
    color = min(c,vec4(7.));
}
"""
SHOW = HEAD.replace("in vec2 uv;", "in vec2 uv;\n#define screen uv") + """
void main() {
    vec2 px = 1.6/vec2(textureSize(field,0));
    vec2 uv = .5+(screen-.5)*.93;  // keep the still water by the walls out of frame
    vec4 c = texture(field,uv);
    float l = texture(field,uv-vec2(px.x,0.)).a, r = texture(field,uv+vec2(px.x,0.)).a;
    float b = texture(field,uv-vec2(0.,px.y)).a, t = texture(field,uv+vec2(0.,px.y)).a;
    // Treat density as height, so the ink reads as lit, folded cloud.
    vec3 n = normalize(vec3((l-r),(b-t),.55));
    vec2 p = (uv-.5)*vec2(ASPECT,1.);
    vec3 lamp = normalize(vec3(-.5+.4*sin(time*.17),.65,.55));
    float light = .5+.75*max(dot(n,lamp),0.);
    vec3 ink = c.rgb/(1.+.32*max(c.r,max(c.g,c.b)));
    vec3 space = vec3(.004,.006,.018)+palette(seed+knobs.z+.6)*.022*(1.-length(p));
    vec2 s = p*85.;
    float id = hash(dot(floor(s),vec2(1.,157.)));
    vec2 f = fract(s)-.5;
    space += step(.97,id)*exp(-dot(f,f)*40.)*(.45+drums.z);
    float cover = 1.-exp(-c.a*1.3);
    vec3 o = space*(1.-cover)+ink*light*.92;
    o += pow(max(dot(reflect(-lamp,n),vec3(0.,0.,1.)),0.),26.)*cover*vec3(.9,.95,1.)*(.13+.25*drums.y);
    float speed = length(texture(flow,uv).xy);
    o += ink*speed*.35;
    color = vec4(o,1.);
}
"""


class Fluid:
    def __init__(self, ctx, folder):
        self.ctx = ctx
        self.gl = kit.Resources(ctx)
        try:
            self.passes = {name: self.gl.screen(code) for name, code in dict(
                force=FORCE, curl=CURL, jacobi=JACOBI, project=PROJECT, ink=INK, show=SHOW).items()}
            self.flow = [self.gl.surface(FLOW) for _ in range(2)]
            self.press = [self.gl.surface(FLOW) for _ in range(2)]
            self.curl = self.gl.surface(FLOW)
            self.dye = [self.gl.surface(DYE) for _ in range(2)]
        except BaseException:
            self.release()
            raise
        self.warm = False

    def _run(self, name, destination, frame, dt, jets, strength, **textures):
        vao = self.passes[name]
        values = {}
        for unit, (key, surface) in enumerate(textures.items(), 1):
            surface.color_attachments[0].use(unit)
            values[key] = unit
        destination.use()
        kit.set_frame(vao.program, frame, dt=dt, **values)
        if "jets" in vao.program:
            vao.program["jets"].write(jets.tobytes())
            vao.program["strength"].write(strength.tobytes())
        vao.render(vertices=3)

    def _step(self, frame, time, dt):
        jets, strength = np.zeros((6, 4), "f4"), np.zeros((6, 2), "f4")
        accents = (frame.kick, frame.sub, frame.snare, frame.bands[1], frame.hat, frame.bands[2])
        for i, accent in enumerate(accents):
            # Nozzles roam on Lissajous paths and fire along the direction of travel.
            a, b = .23 + .05 * i, .31 - .035 * i
            offset = i * 1.7 + frame.seed * 20
            jets[i, 0] = .66 * math.sin(time * a + offset)
            jets[i, 1] = .36 * math.sin(time * b + offset * 1.9)
            heading = math.atan2(math.cos(time * b + offset * 1.9) * b, math.cos(time * a + offset) * a)
            heading += .9 * math.sin(time * 1.9 + i * 2.) + frame.sway * .5
            push = (4 + 17 * frame.knobs[0]) * (.25 + 1.6 * accent) * (.3 if frame.gentle else 1.)
            jets[i, 2:] = math.cos(heading), math.sin(heading)
            strength[i] = push, 1.3 + 6.5 * accent
        run = lambda name, to, **textures: self._run(name, to, frame, dt, jets, strength, **textures)
        run("force", self.flow[1], field=self.flow[0], flow=self.dye[0])
        self.flow.reverse()
        run("curl", self.curl, field=self.flow[0])
        for _ in range(PRESSURE_STEPS):
            run("jacobi", self.press[1], field=self.press[0], pressure=self.curl)
            self.press.reverse()
        run("project", self.flow[1], field=self.flow[0], pressure=self.press[0], curl=self.curl)
        self.flow.reverse()
        run("ink", self.dye[1], field=self.dye[0], flow=self.flow[0])
        self.dye.reverse()

    def draw(self, frame, target, history, audio):
        audio.use(0)
        if not self.warm:
            # Let a few seconds of current develop before the first visible frame.
            self.warm = True
            for i in range(40):
                self._step(frame, frame.time - (40 - i) / 20, 1 / 20)
        self._step(frame, frame.time, min(.033, max(.004, frame.delta)) * (.5 if frame.gentle else 1.))
        target.use()
        blank = np.zeros((6, 4), "f4")
        self._run("show", target, frame, 0., blank, blank, field=self.dye[0], flow=self.flow[0])

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return Fluid(ctx, folder)
