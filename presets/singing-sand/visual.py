"""Two hundred thousand grains of sand draw the shapes of sound on a humming plate.

These are Chladni figures. Where the plate shakes, grains are thrown about until
they land on the still lines between. Every few seconds the note changes and the
sand walks to a new figure.
"""

import math

import numpy as np

import kit

GRID = (512, 400)
FIGURES = ((1, 4), (2, 5), (3, 5), (1, 6), (3, 7), (4, 7), (2, 7), (5, 8), (3, 8), (4, 9), (6, 9), (5, 7))

FIGURE = """
uniform vec4 old_mode, new_mode;    // two wave counts, a sign and a round part for each figure
uniform float turn_over;
float figure(vec2 p, vec4 m) {
    vec2 a = cos(m.x*3.14159265*p), b = cos(m.y*3.14159265*p);
    float square = a.x*b.y+m.z*b.x*a.y;
    vec2 q = p-.5; float r = length(q)*2.;
    float round_ = cos(r*m.y*2.6)*.8+.7*cos(atan(q.y,q.x)*(m.x*2.)+m.z)*sin(r*m.y*1.7);
    return mix(square,round_,m.w)*.5;
}
float shake(vec2 p) { return mix(figure(p,old_mode),figure(p,new_mode),turn_over); }
vec2 climb(vec2 p) {
    vec2 e = vec2(.002,0.);
    return vec2(shake(p+e)-shake(p-e),shake(p+e.yx)-shake(p-e.yx))/.004;
}
"""
MOVE = kit.FRAME_GLSL + FIGURE + """
in vec2 uv;
uniform sampler2D before;
uniform float step_, settle;
out vec4 color;
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
void main() {
    vec4 s = texelFetch(before,ivec2(gl_FragCoord.xy),0);
    vec2 p = s.xy;
    float f = shake(p); vec2 g = climb(p);
    // Down the slope of the shaking, plus a random hop as strong as the shaking itself.
    vec2 r = vec2(hash3(vec3(gl_FragCoord.xy,time*61.)),hash3(vec3(gl_FragCoord.yx+7.,time*53.)))-.5;
    vec2 go = -f*g/(1.+.06*dot(g,g))*.085*settle*step_;
    go += r*sqrt(max(step_,0.))*(.0016+.06*abs(f))*settle;
    p += clamp(go,-.03,.03);
    p = abs(p); p = 1.-abs(1.-p);
    // Height above the plate: thrown up by the shaking, falling back softly.
    float air = mix(s.z,abs(f)*(.3+.7*s.w),1.-exp(-step_*5.));
    color = vec4(p,air,s.w);
}
"""
COMMON = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
uniform vec3 eye;
vec3 dye(float h) { return palette(h+knobs.z-.5+seed*.6); }
const float HALF = 1.6;
"""
STAGE = COMMON + FIGURE + """
in vec2 uv;
uniform vec3 right, up, fwd;
out vec4 color;
float hash2(vec2 p) { vec3 q = fract(p.xyx*vec3(.1031,.11369,.13787)); q += dot(q,q.yzx+19.19); return fract((q.x+q.y)*q.z); }
vec3 room(vec3 d) {
    // A dark studio with one large soft lamp and a colored one across from it.
    float lamp = smoothstep(.62,.95,dot(d,normalize(vec3(-.5,.75,-.35)))), side = pow(max(dot(d,normalize(vec3(.8,.22,.5))),0.),5.);
    return vec3(.008,.009,.014)+dye(.62)*.02*(1.+d.y)+mix(vec3(1.,.93,.82),dye(.1),.2)*lamp*1.5+dye(.6)*side*1.1+dye(.66)*.1*smoothstep(-.3,.8,d.y);
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.);
    vec3 d = normalize(fwd*1.6+q.x*right+q.y*up);
    vec3 c = room(d)*.35+dye(.6)*.05*exp(-dot(q,q)*.8);
    float t = -eye.y/d.y;
    vec3 p = eye+d*t;
    float edge = HALF-max(abs(p.x),abs(p.z));
    if (t > 0. && edge > -.03) {
        vec2 at = p.xz/HALF*.5+.5;
        float f = shake(at), r = length(p.xz);
        // The plate bends very slightly, which is enough to bend its reflections.
        vec2 g = climb(at)*.0045*(.6+mood.x);
        vec3 n = normalize(vec3(-g.x+.002*sin(p.x*900.),1.,-g.y));
        vec3 m = room(reflect(d,n));
        float fres = .3+.7*pow(1.-max(dot(n,-d),0.),4.);
        c = m*fres*vec3(.8,.84,.95)+vec3(.012,.013,.018);
        // Loud stretches glow from within; the still lines stay dark.
        float level = tone(clamp(r*.42,0.,.9));
        c += dye(.58+.12*r)*f*f*(.16+1.1*level)*(.2+1.2*knobs.w);
        c += dye(.1)*echo(r,1.1,5.)*(.05+.3*f*f)*(.2+1.2*knobs.w);
        c *= .55+.45*smoothstep(0.,.05,edge);
        c += vec3(.5,.55,.65)*exp(-pow((edge-.004)*160.,2.))*.5;
        if (edge < 0.) c = vec3(.1,.11,.13)*(.4+m);
    } else if (t > 0.) {
        // The floor far below catches a little of the light.
        c += dye(.58)*exp(-dot(p.xz,p.xz)*.12)*.035*(1.+mood.x);
    }
    c *= 1.-.5*dot(uv-.5,uv-.5);
    color = vec4(max(c,0.),1.);
}
"""
GRAIN = COMMON + FIGURE + """
uniform sampler2D grains;
uniform mat4 vp;
uniform float shade;
out vec3 tint;
void main() {
    ivec2 size = textureSize(grains,0);
    vec4 s = texelFetch(grains,ivec2(gl_VertexID%size.x,gl_VertexID/size.x),0);
    vec2 h = (s.xy-.5)*2.*HALF; float r = length(h);
    float luck = s.w, hop = fract(luck*91.7), level = tone(clamp(r*.42,0.,.9));
    float bounce = s.z*(.05+.16*level+.1*mood.x)*abs(sin(time*(3.+4.*hop)+luck*400.));
    vec3 p = vec3(h.x,.006+bounce,h.y);
    if (powers.x > 0.) {
        // Grains rise into six copies of the figure, stacked like the floors of a tower and slowly twisting.
        float deck = floor(luck*6.), lift = (deck+.5)/6.;
        float rise = smoothstep(0.,1.,clamp(powers.x*1.6-lift*.6,0.,1.));
        p.y += rise*(.12+1.35*lift+.12*figure(s.xy,new_mode)*sin(time*.9+deck));
        p.xz = rot(rise*lift*(.9+.25*sin(time*.23)))*p.xz*(1.-.45*rise*lift*lift);
    }
    if (shade > 0.) { p.x += p.y*.45; p.z += p.y*.3; p.y = .002; }
    gl_Position = vp*vec4(p,1.);
    float d = distance(p,eye), size_ = resolution.y*(.0028+.0075*knobs.y)*(.65+.7*hop)/d;
    gl_PointSize = clamp(size_*(shade > 0. ? 1.5 : 1.),1.,16.);
    float solid_ = min(1.,size_*size_);
    if (shade > 0.) { tint = vec3(.55*solid_); return; }
    vec3 sand = mix(vec3(1.,.6,.24),vec3(1.,.82,.52),hop); sand = mix(sand,dye(.1),.14);
    if (powers.y > 0.) sand = mix(sand,palette(.9*r-.12*time+.15*hop+knobs.z)*1.6,powers.y);
    float lamp = .4+.45*hop*hop+1.6*pow(hop,24.);
    vec3 c = sand*lamp*(.62+.5*exp(-r*r*.3));
    c += sand*(level*.6*(.25+s.z)+echo(r,1.1,5.)*.6)*(.2+1.3*knobs.w);
    if (powers.x > 0.) c += dye(.5+.35*p.y)*powers.x*(.1+.5*level)*smoothstep(.05,.4,p.y);
    tint = c*solid_;
}
"""
DOT = """#version 330 core
in vec3 tint;
uniform float shade;
out vec4 color;
void main() {
    vec2 v = gl_PointCoord*2.-1.;
    float r = dot(v,v);
    if (r > 1.) discard;
    if (shade > 0.) { color = vec4(0.,0.,0.,tint.x*(1.-r)); return; }
    // Each grain is a tiny lit ball.
    float lit = max(dot(vec3(v.x,-v.y,sqrt(1.-r)),normalize(vec3(-.5,.6,.65))),0.);
    color = vec4(tint*(.3+.95*lit),1.);
}
"""


class Sand:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.ctx = ctx
        self.key = None
        self.age = self.mix = self.stay = 0.
        self.pressed = False
        self.lift = 0.
        self.old = self.new = (1., 4., 1., 0.)
        self.rng = np.random.default_rng(0)
        try:
            self.ears = kit.Listener(self.gl)
            rng = np.random.default_rng(3)
            start = np.column_stack((rng.random((GRID[0] * GRID[1], 2)), np.zeros(GRID[0] * GRID[1]), rng.random(GRID[0] * GRID[1])))
            self.grains = [self.gl.surface(GRID, "f4") for _ in range(2)]
            for grains in self.grains:
                grains.color_attachments[0].write(start.astype("f4").tobytes())
                grains.color_attachments[0].filter = ctx.NEAREST, ctx.NEAREST
            self.move = self.gl.screen(MOVE)
            self.stage = self.gl.screen(STAGE)
            self.dots = self.gl.program(GRAIN, DOT)
            self.cloud = self.gl.keep(ctx.vertex_array(self.dots, []))
        except BaseException:
            self.release()
            raise

    def _next(self):
        """Pick another figure. Its sign and roundness vary, so few ever repeat."""
        self.old = self.new
        while self.new[:2] == self.old[:2]:
            a, b = FIGURES[self.rng.integers(len(FIGURES))]
            self.new = (float(a), float(b), float(self.rng.choice((-1., 1.))), float(self.rng.random() < .35))
        self.mix, self.stay = 0., float(self.rng.uniform(9., 13.))

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key = frame.seed
            self.rng = np.random.default_rng(int(frame.seed * (1 << 30)))
            self.age = 0.
            self._next()
            self.mix = 1.
        step = self.ears.hear(frame)
        self.age += step
        self.mix = min(1., self.mix + step / 2.2)
        self.stay -= step
        self.lift = kit.approach(self.lift, frame.powers[0], step, .8)
        pressed = frame.powers[2] > .3
        if (pressed and not self.pressed or self.stay <= 0.) and self.mix >= 1.:
            self._next()
        self.pressed = pressed
        return step

    def camera(self):
        turn = self.key * math.tau + .045 * self.age
        high = 1.75 + .55 * math.sin(self.age * .061)
        far = 2.75 + .3 * math.sin(self.age * .043)
        return kit.view_basis([far * math.sin(turn), high, far * math.cos(turn)], [0., .02 + .35 * self.lift, 0.])

    def draw(self, frame, target, history, audio):
        step = self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        plate = dict(old_mode=self.old, new_mode=self.new, turn_over=self.mix * self.mix * (3 - 2 * self.mix))
        self.grains.reverse()
        self.grains[0].use()
        self.grains[1].color_attachments[0].use(2)
        kit.set_frame(self.move.program, frame, before=2, step_=step, settle=.45 + 1.6 * frame.knobs[0], **plate)
        self.move.render(vertices=3)
        target.use()
        self.grains[0].color_attachments[0].use(2)
        view = dict(eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd),
                    vp=kit.perspective(2 * math.degrees(math.atan(1 / 1.6)), frame.size[0] / frame.size[1], .1, 30.)
                    @ kit.look_at(eye, eye + fwd, up))
        kit.set_frame(self.stage.program, frame, **heard, **view, **plate)
        self.stage.render(vertices=3)
        ctx, count = self.ctx, GRID[0] * GRID[1]
        ctx.enable(ctx.BLEND | ctx.PROGRAM_POINT_SIZE)
        ctx.blend_func = ctx.SRC_ALPHA, ctx.ONE_MINUS_SRC_ALPHA
        kit.set_frame(self.dots, frame, grains=2, shade=1., **heard, **view, **plate)
        self.cloud.render(ctx.POINTS, vertices=count // 2)
        ctx.disable(ctx.BLEND)
        ctx.enable(ctx.DEPTH_TEST)
        self.dots["shade"] = 0.
        self.cloud.render(ctx.POINTS, vertices=count)

    @property
    def status(self):
        return f"Figure {self.new[0]:.0f} x {self.new[1]:.0f}"

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return Sand(ctx, folder)
