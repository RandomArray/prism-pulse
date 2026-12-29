"""Forty thousand starlings fold and pour through a sunset above still water."""

import math

import numpy as np

import kit

BIRDS = 42_000


def great_bird(rng, count):
    """Places inside one enormous bird: x along its body, z across its wings, plus how far out on a wing."""
    wings = int(count * .72)
    u, v = rng.random(wings) ** .85, rng.random(wings)
    side = rng.choice((-1., 1.), wings)
    # A swept wing whose trailing edge splits into long finger feathers.
    chord = .95 * (1 - u) ** .55 + .1
    fingers = .34 * np.maximum(0., np.sin(u * 31.)) * u ** 2
    x = .42 - .62 * np.abs(u - .3) ** 1.35 - v * (chord + fingers)
    wing = np.column_stack((x, .05 * rng.normal(size=wings) * (1 - u), side * (.1 + 2.5 * u), u))
    rest = count - wings
    x = rng.uniform(-1.25, 1.1, rest)
    a, r = rng.uniform(0, math.tau, rest), np.sqrt(rng.random(rest))
    thick = np.where(x < -.55, .07 + .5 * (-.55 - x), .21 * np.sqrt(np.clip(1 - ((x - .15) / .98) ** 2, .02, 1)))
    flat = np.where(x < -.55, .15, 1.)
    body = np.column_stack((x, np.sin(a) * r * thick * flat, np.cos(a) * r * thick, np.zeros(rest)))
    shape = np.vstack((wing, body))
    rng.shuffle(shape)
    return shape


SKY = """
uniform vec3 sun;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(p.xyx*vec3(.1031,.11369,.13787)); q += dot(q,q.yzx+19.19); return fract((q.x+q.y)*q.z); }
float puff(vec2 p) { vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(hash2(i),hash2(i+vec2(1,0)),f.x),mix(hash2(i+vec2(0,1)),hash2(i+1.),f.x),f.y); }
float puffs(vec2 p) { float s = 0., a = .5; for (int i=0;i<5;i++) { s += a*puff(p); p = mat2(1.6,1.2,-1.2,1.6)*p+7.3; a *= .5; } return s; }
// Clear evening air, thin high clouds lit from below, and stars once it is dark.
vec3 sky(vec3 d) {
    float h = max(d.y,0.), near = max(dot(d,sun),0.);
    float turn = knobs.z-.5+(seed-.5)*.16;
    vec3 gold = mix(vec3(1.,.56,.2),palette(.09+turn),.35), rose = mix(vec3(.86,.3,.34),palette(.95+turn),.35), blue = mix(vec3(.11,.16,.42),palette(.66+turn),.3);
    vec3 c = mix(gold,rose,smoothstep(.0,.2,h));
    c = mix(c,blue,smoothstep(.1,.62,h))*.62;
    c += gold*(pow(near,7.)*.4+pow(near,60.)*.5);
    vec2 w = d.xz/(h+.14);
    float cloud = smoothstep(.46,.86,puffs(w*vec2(.55,1.35)+time*.008+seed*40.))*smoothstep(.02,.16,h);
    c = mix(c,mix(rose*.42,gold*1.25,pow(near,2.5)),cloud*.72);
    float dusk = powers.y;
    if (dusk > 0.) {
        vec3 night = mix(vec3(.035,.06,.13),vec3(.004,.008,.03),smoothstep(0.,.5,h))+rose*.1*exp(-h*9.);
        vec3 cell = floor(d*170.), f = fract(d*170.)-.5;
        float star = hash2(cell.xy+cell.z*31.);
        night += step(.988,star)*exp(-dot(f,f)*16.)*vec3(.8,.9,1.)*(.4+1.4*hash2(cell.yz+3.));
        float band = exp(-pow(dot(d,normalize(vec3(.5,.45,-.7)))*3.4,2.));
        night += vec3(.12,.11,.2)*band*puffs(d.xy*5.+d.z*3.)*1.2;
        c = mix(c,night*(1.-.5*cloud),dusk);
    }
    c += mix(vec3(1.,.9,.7),gold,.2)*smoothstep(.99935,.9997,near)*3.*(1.-dusk);
    return c;
}
"""
SCENE = kit.FRAME_GLSL + kit.LISTEN_GLSL + SKY + """
in vec2 uv;
uniform vec3 eye, right, up, fwd, heart;
uniform sampler2D mirror;
out vec4 color;
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.);
    vec3 d = normalize(fwd*1.45+q.x*right+q.y*up);
    // Far hills, two ridges deep.
    float a = atan(d.x,-d.z);
    float ridge = .028+.05*puffs(vec2(a*3.+9.,1.)), closer = .006+.045*puffs(vec2(a*5.+30.,4.));
    vec3 c;
    if (d.y > 0.) {
        c = sky(d);
        vec3 haze = sky(normalize(vec3(d.x,.03,d.z)));
        float px = 1.5/resolution.y;
        c = mix(c,haze*vec3(.5,.42,.55),smoothstep(px,-px,d.y-ridge));
        c = mix(c,haze*vec3(.2,.16,.25),smoothstep(px,-px,d.y-closer));
    } else {
        float t = eye.y/max(-d.y,.002);
        vec3 p = eye+d*t;
        // Ripples: slow swell, fine wind, and soft rings that each kick sends from below the flock.
        float fade = exp(-t*.02);
        vec2 r = vec2(puff(p.xz*1.1+time*.22)-.5,puff(p.zx*1.3-time*.19)-.5)*.05+(vec2(puff(p.xz*5.+time*.7),puff(p.zx*5.3-time*.6))-.5)*.035;
        vec2 out_ = p.xz-heart.xz; float far = length(out_);
        r += out_/max(far,.1)*echo(far,5.5,.55)*.05*sin(far*5.)*exp(-far*.05);
        vec3 n = normalize(vec3(r.x*fade,1.,r.y*fade));
        vec3 m = reflect(d,n); m.y = abs(m.y)+.002;
        c = sky(m);
        vec3 haze = sky(normalize(vec3(m.x,.03,m.z)));
        c = mix(c,haze*vec3(.2,.16,.25),smoothstep(.01,-.01,m.y-closer)*.9);
        c = mix(c,haze*vec3(.5,.42,.55),smoothstep(.01,-.01,m.y-ridge)*.4);
        float fresnel = .16+.84*pow(1.-max(-dot(d,n),0.),3.);
        c = c*mix(fresnel,1.,.3)*.9+dye(.6)*.012;
        // The flock's reflection, broken up by the same ripples.
        vec4 bird = texture(mirror,clamp(uv+n.xz*vec2(.9,1.6),.001,.999));
        c = c*(1.-.75*bird.a)+bird.rgb*.6;
    }
    // Reeds at the near shore.
    for (int k=0;k<2;k++) {
        float scale = k == 0 ? 46. : 30.;
        float x = q.x*scale+a*(k == 0 ? 60. : 90.), i = floor(x);
        for (int j=-1;j<=1;j++) {
            float h = hash(i+float(j)+float(k)*77.), clump = smoothstep(.35,.75,puff(vec2((i+float(j))*.09+float(k)*9.,3.)));
            float tall = clump*(.14+.3*h), y = q.y+1.02;
            float bend = (.5+.9*hash(h*31.)-.7)*y*y*scale*.5+.12*y*sin(time*.6+h*9.+q.x*2.);
            float dx = x-(i+float(j)+.5+(h-.5)*.6)-bend*(1.+.4*mood.x);
            float w = .075*(1.-y/max(tall,.01));
            float seed_ = smoothstep(.02,.0,abs(y-tall*.93)-.022)*.12*step(.6,hash(h*71.));
            float stem = smoothstep(.05,0.,abs(dx)-max(w,seed_))*step(y,tall);
            c = mix(c,vec3(.012,.009,.016)*(1.+k),stem);
        }
    }
    c *= 1.-.4*dot(uv-.5,uv-.5);
    color = vec4(max(c,0.),1.);
}
"""
BIRD = kit.FRAME_GLSL + kit.LISTEN_GLSL + SKY + """
in vec4 home, shape;
uniform mat4 vp;
uniform vec3 eye, heart, drift, falcon;
uniform float spread, flight, reflected;
out vec4 tint;
// Folding a cloud of points through slow waves makes the sheets and ropes of a real flock.
vec3 place(vec3 h, float t) {
    vec3 p = h*vec3(1.5,.75,1.1);
    p.xz = rot(.9*sin(t*.13)+p.y*1.1*sin(t*.17+1.))*p.xz;
    p.xy = rot(.5*sin(t*.11+2.)+p.z*.5)*p.xy;
    p += .62*sin(p.yzx*1.7+vec3(t*.37,t*.31+2.,t*.29+4.));
    p += .34*sin(p.zxy*2.9+vec3(-t*.43,t*.51+1.,t*.47+3.));
    p += .15*sin(p.yzx*6.1+vec3(t*.8,-t*.7,t*.9));
    p.x += .6*p.y*sin(t*.19); p.y *= .62+.25*sin(t*.23);
    return p*spread;
}
vec3 giant(vec4 s, float t) {
    float beat = sin(t*1.15-s.w*1.5);
    vec3 p = s.xyz;
    p.y += s.w*(.12+.95*beat*s.w)*.95; p.z *= 1.-.16*s.w*abs(beat);
    p.y += .1*sin(t*1.15+2.4);
    p.xz = rot(-.5+.25*sin(t*.12))*p.xz;
    p.yz = rot(.35)*p.yz;
    return p*spread*1.05;
}
vec3 fly(float t) {
    vec3 p = place(home.xyz,t);
    if (powers.z > 0.) {
        // Birds arrive one after another.
        float come = smoothstep(0.,1.,clamp(powers.z*1.7-home.w*.7,0.,1.));
        p = mix(p,giant(shape,t),come);
    }
    p += heart+drift*(t-flight);
    if (powers.x > 0.) {
        // The flock tears open around a diving falcon.
        vec3 away = p-falcon; float d = length(away);
        p += away/max(d,.05)*powers.x*1.7*exp(-d*d*.22);
    }
    p += .035*sin(vec3(t*2.3,t*2.9,t*2.1)+home.w*vec3(91.,57.,73.));
    return p;
}
void main() {
    vec3 p = fly(flight), ahead = fly(flight+.05)-p;
    vec3 f = normalize(ahead+1e-5), r = normalize(cross(f,vec3(0,1,0))+1e-5);
    // Birds bank into their turns.
    vec3 later = fly(flight+.35)-p-ahead*7.;
    float bank = clamp(dot(later,r)*2.6,-1.1,1.1);
    vec3 u = cross(r,f);
    r = r*cos(bank)+u*sin(bank); u = cross(r,f);
    float size = .03*(.8+.5*home.w), d = distance(eye,p);
    float beat = sin(time*(9.+4.*home.w)+home.w*400.)*step(.25,fract(home.w*17.+time*.13));
    // Two wings and a body, nine corners in all.
    int k = gl_VertexID;
    vec3 v;
    if (k < 6) {
        float s = k < 3 ? -1. : 1.; int c = k%3;
        v = c == 0 ? vec3(.38,0,0) : c == 1 ? vec3(-.32,0,0) : vec3(-.28,.75*beat,s*1.35);
    } else v = k == 6 ? vec3(.95,0,0) : k == 7 ? vec3(-.75,0,.2) : vec3(-.75,0,-.2);
    // Keep far birds at least a pixel wide, but let them fade.
    float want = resolution.y*size*1.9/d, grow = max(1.,1.9/want);
    vec3 at = p+(f*v.x+u*v.y+r*v.z)*size*grow;
    if (reflected > 0.) at.y = -at.y;
    gl_Position = vp*vec4(at,1.);
    if (reflected > 0. && p.y < .02) gl_Position = vec4(2.,2.,2.,1.);
    vec3 view = normalize(p-eye);
    vec3 air = sky(normalize(vec3(view.x,abs(view.y)*.6+.05,view.z)));
    vec3 ink = vec3(.02,.014,.024);
    // Waves of light roll through the flock as birds turn their undersides to the sun.
    float from = length(p-heart), level = tone(clamp(.05+from*.24/spread,0.,.9));
    float wave = echo(from,3.2*spread,1.5/spread);
    float glint = pow(abs(sin(bank*1.3+home.w*.8+beat*.35)),3.);
    vec3 gold = mix(vec3(1.,.62,.28),dye(.08+.09*from),.4);
    vec3 c = ink+gold*(wave*.6*(.35+.65*glint)+level*level*.16+.1*glint)*(.1+1.3*knobs.w);
    // At night the birds themselves are the light.
    vec3 fire = dye(.42+.13*from+.12*sin(home.w*6.))*(.22+1.4*level+1.6*wave)+vec3(.6,.8,1.)*.1;
    c = mix(c,fire*(.35+1.2*knobs.w),powers.y);
    c = mix(c,air*.7,(1.-exp(-d*.035))*(1.-powers.y));
    tint = vec4(c,1./(grow*grow));
}
"""
INK = """#version 330 core
in vec4 tint;
out vec4 color;
void main() { color = vec4(tint.rgb*tint.a,tint.a); }
"""


class Murmuration:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.ctx = ctx
        self.key = self.rate = None
        self.flight = self.age = 0.
        self.mirror = self.mirror_gl = None
        try:
            self.ears = kit.Listener(self.gl)
            rng = np.random.default_rng(11)
            home = rng.normal(size=(BIRDS, 3))
            home *= (rng.random(BIRDS) ** .45 / np.linalg.norm(home, axis=1))[:, None]
            data = np.column_stack((home, rng.random(BIRDS), great_bird(rng, BIRDS))).astype("f4")
            buffer = self.gl.keep(ctx.buffer(data.tobytes()))
            self.birds = self.gl.program(BIRD, INK)
            self.flock = self.gl.keep(ctx.vertex_array(self.birds, [(buffer, "4f 4f /i", "home", "shape")]))
            self.scene = self.gl.screen(SCENE)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key = frame.seed
            self.flight, self.age = frame.seed * 500., 0.
        step = self.ears.hear(frame)
        rate = .35 + 1.3 * frame.knobs[0]
        self.rate = rate if self.rate is None else kit.approach(self.rate, rate, step, .9)
        self.flight += step * self.rate
        self.age += step
        return step

    def heart(self, t):
        """The middle of the flock."""
        return np.array([1.6 * math.sin(t * .09), 4.3 + .5 * math.sin(t * .13 + 1.), 1.1 * math.cos(t * .07)])

    def camera(self):
        turn = self.age * .03 + self.key * math.tau
        eye = np.array([9.2 * math.sin(turn), .85 + .2 * math.sin(self.age * .05), 9.2 * math.cos(turn)])
        aim = self.heart(self.flight) * [.55, .3, .55] + [0., .45, 0.]
        return kit.view_basis(eye, aim)

    def _mirror(self, size):
        """A half-size picture of the flock upside down, for the water."""
        if self.mirror is None or self.mirror.size != size:
            if self.mirror_gl is not None:
                self.mirror_gl.release()
            self.mirror_gl = kit.Resources(self.ctx)
            self.mirror = self.mirror_gl.surface(size)
        return self.mirror

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        heart = self.heart(self.flight)
        # The sun sits near the far shore, roughly behind the flock.
        low = math.atan2(fwd[0], fwd[2]) + .3 + .12 * math.sin(self.age * .04)
        sun = np.array([math.sin(low), .1, math.cos(low)])
        dive = min(1., frame.power_age[0] / 2.4)
        falcon = heart + [4.4 - 8.8 * dive, 2.2 - 3.6 * dive, .4]
        view = dict(eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), heart=tuple(heart),
                    sun=tuple(sun / np.linalg.norm(sun)), falcon=tuple(falcon), flight=self.flight,
                    drift=tuple((self.heart(self.flight + .5) - self.heart(self.flight - .5))),
                    spread=1.5 + 1.9 * frame.knobs[1],
                    vp=kit.perspective(2 * math.degrees(math.atan(1 / 1.45)), frame.size[0] / frame.size[1], .1, 80.)
                    @ kit.look_at(eye, eye + fwd, up))
        mirror = self._mirror((max(1, frame.size[0] // 2), max(1, frame.size[1] // 2)))
        self.ctx.blend_func = self.ctx.ONE, self.ctx.ONE_MINUS_SRC_ALPHA
        mirror.use()
        mirror.clear()
        self.ctx.enable(self.ctx.BLEND)
        kit.set_frame(self.birds, frame, reflected=1., **heard, **view)
        # A third of the birds is plenty for a rippled reflection.
        self.flock.render(vertices=9, instances=BIRDS // 3)
        self.ctx.disable(self.ctx.BLEND)
        target.use()
        mirror.color_attachments[0].use(2)
        kit.set_frame(self.scene.program, frame, mirror=2, **heard, **view)
        self.scene.render(vertices=3)
        self.ctx.enable(self.ctx.BLEND)
        kit.set_frame(self.birds, frame, reflected=0., **heard, **view)
        self.flock.render(vertices=9, instances=BIRDS)

    def release(self):
        if self.mirror_gl is not None:
            self.mirror_gl.release()
            self.mirror_gl = None
        self.gl.release()


def create(ctx, folder):
    return Murmuration(ctx, folder)
