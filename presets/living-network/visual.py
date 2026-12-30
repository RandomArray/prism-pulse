"""A quarter of a million tiny creatures follow each other's trails and grow into living, glowing roads."""

import math

import moderngl as gl
import numpy as np

import kit

CROWD, FIELD = 512, (1280, 720)     # creatures per side of their image, and the size of the ground they roam
FOODS = 7

SHARED = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
uniform sampler2D beings, trail;
uniform float s_, feast, scatter, throb;
uniform vec3 food[7];
const vec2 FIELD = vec2(1280.,720.);
float rnd(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
"""
# Each creature keeps its place, its heading and its colony in one pixel.
LIVE = SHARED + """
out vec4 color;
uniform float tick;
uniform bool birth;
// Which colony holds a place. The borders drift, so roads are always being rebuilt.
float land(vec2 u) { return .5+.25*sin(u.x*TAU*2.+seed*30.+s_*.021)*sin(u.y*TAU+seed*17.-s_*.017)+.25*sin(u.x*TAU+u.y*TAU*2.+seed*9.+s_*.013); }
// Three slow gusts wander about and muddle whoever they pass.
float gust(vec2 p) { float g = 0.; for (int i=0;i<3;i++) { float f = float(i); vec2 c = FIELD*fract(vec2(.31*f+s_*.0083*(1.+.3*f),.57*f+.3*sin(s_*.03+f*2.))), d = abs(p-c); d = min(d,FIELD-d); g += exp(-dot(d,d)*.00007); } return min(g,1.); }
float smell(vec2 p, float kind) { vec2 t = texture(trail,p/FIELD).rg; float own = mix(t.r,t.g,kind), other = mix(t.g,t.r,kind), lure = 0.; for (int i=0;i<7;i++) { vec2 d = abs(p-food[i].xy); d = min(d,FIELD-d); lure += food[i].z*exp(-dot(d,d)*.00022); } return min(own,2.2)-1.1*other+lure*(.03+.6*feast); }
void main() {
    ivec2 me = ivec2(gl_FragCoord.xy); vec2 id = vec2(me); if (birth) { float h = rnd(id+seed*91.), a = TAU*rnd(id+7.3+seed*13.); int k = int(h*7.); color = vec4(vec2(h,rnd(id+3.1+seed))*FIELD,a,step(.5,land(vec2(h,rnd(id+3.1+seed))))); return; }
    vec4 b = texelFetch(beings,me,0); float r = rnd(id+fract(tick*.137)*311.), reach = 9.+14.*knobs.y, turn = .42, see = .5; vec2 p = b.xy;
    float f = smell(p+reach*vec2(cos(b.z),sin(b.z)),b.w), l = smell(p+reach*vec2(cos(b.z+see),sin(b.z+see)),b.w), m = smell(p+reach*vec2(cos(b.z-see),sin(b.z-see)),b.w);
    float go = f >= max(l,m) ? 0. : f < min(l,m) ? (r < .5 ? 1. : -1.) : l > m ? 1. : -1.; b.z += turn*go*(.5+r)+(scatter*1.9+gust(p)*2.4)*(r-.5)+(rnd(id+tick)-.5)*.12; b.z = mod(b.z,TAU); b.xy = mod(p+vec2(cos(b.z),sin(b.z))*(1.05+1.7*scatter),FIELD); if (rnd(id*1.7+fract(tick*.0731)*517.) < .003) { b.xy = vec2(rnd(id+tick*.31),rnd(id.yx+tick*.17))*FIELD; b.w = step(.5,land(b.xy/FIELD)); } color = b; // some die, and hatch elsewhere to found new roads
}
"""
STEP = SHARED + """
flat out vec2 kind;
void main() { ivec2 k = ivec2(gl_VertexID%512,gl_VertexID/512); vec4 b = texelFetch(beings,k,0); kind = vec2(1.-b.w,b.w); gl_Position = vec4(b.xy/FIELD*2.-1.,0.,1.); gl_PointSize = 1.; }
"""
PRINT = """#version 330 core
flat in vec2 kind;
out vec4 color;
void main() { color = vec4(kind*.13,0.,1.); }
"""
FADE = SHARED + """
in vec2 uv;
out vec4 color;
void main() { vec2 e = 1./FIELD, c = texture(trail,uv).rg, n = vec2(0.); for (int y=-1;y<=1;y++) for (int x=-1;x<=1;x++) n += texture(trail,uv+vec2(x,y)*e).rg/9.; color = vec4(mix(c,n,.4)*(.945+.02*knobs.x),0.,1.); }
"""
VIEW = SHARED + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
const float WIDE = 12.8;    // one pixel of the field is a hundredth of a unit
vec2 mark(vec2 w) { return texture(trail,w/vec2(12.8,7.2)).rg; }
float tall(float t) { return 1.-exp(-t*.75); }
float height(vec2 w) { vec2 m = mark(w); return .15*tall(m.r+m.g); }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 d = normalize(fwd*1.6+q.x*right+q.y*up), c = vec3(0.); float down = min(d.y,-.05), t0 = (.16-eye.y)/down, t1 = -eye.y/down, t = t0, last = t0; bool hit = false;
    for (int i=0;i<22;i++) { t = mix(t0,t1,(float(i)+.5)/22.); vec3 p = eye+d*t; if (p.y < height(p.xz)) { hit = true; break; } last = t; } if (!hit) t = t1; else for (int i=0;i<5;i++) { float m = .5*(last+t); vec3 p = eye+d*m; if (p.y < height(p.xz)) t = m; else last = m; }
    vec3 p = eye+d*t; vec2 w = p.xz, m = mark(w), e = vec2(.014,0.); float h = height(w), px = t/resolution.y; vec3 n = normalize(vec3(height(w-e.xy)-height(w+e.xy),2.*e.x,height(w-e.yx)-height(w+e.yx))); float all = m.r+m.g, k = tall(all), mix_ = m.g/max(all,.001);
    vec3 a = mix(vec3(1.,.58,.12),dye(.1),.35), b = mix(vec3(.12,.75,1.),dye(.55),.35), ink = mix(a,b,smoothstep(.3,.7,mix_)), key = normalize(vec3(-.5,.75,-.45)), hv = normalize(key-d);
    float dirt = puff(vec3(w*2.,1.))*.5+puff(vec3(w*7.,3.))*.3+puff(vec3(w*23.,5.))*.2; vec3 soil = mix(vec3(.012,.014,.02),vec3(.05,.045,.05),dirt); vec3 gn = normalize(n+vec3(puff(vec3(w*11.,2.))-.5,0.,puff(vec3(w*11.,8.))-.5)*.5*(1.-k)); soil = soil*(.35+1.1*max(dot(gn,key),0.))+vec3(.3,.4,.6)*pow(max(dot(gn,hv),0.),24.)*.05;
    float lure = 0.; vec3 lamps = vec3(0.); for (int i=0;i<7;i++) { vec2 g = w-food[i].xy*.01; g -= vec2(12.8,7.2)*floor(g/vec2(12.8,7.2)+.5); float r = length(g), near = food[i].z*exp(-r*r*3.); lure += near; lamps += (i%2 == 0 ? a : b)*near; }
    float wave = 0.; for (int i=0;i<7;i++) { vec2 g = w-food[i].xy*.01; g -= vec2(12.8,7.2)*floor(g/vec2(12.8,7.2)+.5); wave += echo(length(g),1.1,3.)*exp(-length(g)*.7); } // kicks travel out along the roads
    float flow = pow(.5+.5*sin(length(w-food[0].xy*.01)*9.-s_*2.4),4.); vec3 jelly = ink*(.16+.6*max(dot(n,key),0.)+.35*pow(1.-max(dot(n,-d),0.),2.)); jelly += vec3(.9,.95,1.)*pow(max(dot(n,hv),0.),70.)*.8; float glow = k*k*(.28+1.5*lure+1.1*wave+throb*(1.2*flow+.3)+.3*mood.x)*(.35+1.3*knobs.w); c = mix(soil,jelly*.6,smoothstep(.12,.5,k)); c += ink*glow+mix(ink,vec3(1.),.6)*pow(k,6.)*(.25+lure+wave+throb*flow)*(.3+knobs.w); c += ink*.05*all*exp(-k*2.)+lamps*.05*(1.-k)*dirt;
    c = mix(c,mix(vec3(.012,.016,.03),ink*.02,.3),1.-exp(-max(t-3.2,0.)*.16)); c = c/(1.+.12*c); c *= 1.-.5*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class LivingNetwork:
    def __init__(self, ctx, folder):
        self.ctx = ctx
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.feast = self.scatter = self.throb = self.owed = 0.
        self.tick = 0
        try:
            self.ears = kit.Listener(self.gl)
            self.fog = kit.noise_volume(self.gl)
            self.live, self.fade, self.view = (self.gl.screen(x) for x in (LIVE, FADE, VIEW))
            self.prints = self.gl.program(STEP, PRINT)
            self.feet = self.gl.keep(ctx.vertex_array(self.prints, []))
            self.beings = [self.gl.surface((CROWD, CROWD), "f4") for _ in range(2)]
            self.trail = [self.gl.surface(FIELD, "f2", 2, repeat=True) for _ in range(2)]
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.s, self.age = frame.seed * 200., frame.seed * 90.
        step = self.ears.hear(frame)
        pace = .1 + .12 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.feast = kit.approach(self.feast, frame.powers[0], step, 1.)
        self.scatter = kit.approach(self.scatter, frame.powers[1], step, .5)
        self.throb = kit.approach(self.throb, frame.powers[2], step, .8)
        self.s += step * self.pace
        self.age += step
        return step

    def camera(self):
        s, w = self.s, self.age
        eye = np.array([s * 1.3, 2.5 + .45 * math.sin(w * .043), s * .9])
        yaw = .55 + .5 * math.sin(w * .031)
        return kit.view_basis(eye, eye + (math.sin(yaw), -1.12, math.cos(yaw)), (0., 1., 0.))

    def foods(self, levels):
        """Seven places worth visiting wander slowly, each as tempting as its part of the music."""
        s, out = self.age, []
        for i in range(FOODS):
            a, b = i * 2.39996 + (self.key or 0.) * 20., .021 + .004 * i
            out.append(((640. + 520. * math.sin(a + s * b)) % FIELD[0], (360. + 300. * math.cos(a * 1.7 + s * b * 1.3)) % FIELD[1], levels[i]))
        return out

    def pass_(self, stage, images, frame, **values):
        images[1].use()
        kit.set_frame(stage.program, frame, **values)
        stage.render(vertices=3)
        images.reverse()

    def grow(self, frame, shared):
        """One heartbeat: everyone looks, turns and steps, then old trails fade and new prints land."""
        self.tick = (self.tick + 1) % 4096
        self.beings[0].color_attachments[0].use(3)
        self.trail[0].color_attachments[0].use(4)
        self.pass_(self.live, self.beings, frame, tick=float(self.tick), birth=False, **shared)
        self.pass_(self.fade, self.trail, frame, **shared)
        self.beings[0].color_attachments[0].use(3)
        self.trail[0].use()
        self.ctx.enable(gl.BLEND)
        self.ctx.blend_func = gl.ONE, gl.ONE
        kit.set_uniforms(self.prints, **shared)
        self.feet.render(gl.POINTS, vertices=CROWD * CROWD)
        self.ctx.disable(gl.BLEND)

    def draw(self, frame, target, history, audio):
        step = self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        bass, high, tune = self.ears.mood
        levels = [.35 + .65 * x for x in (bass, tune * .5 + .5 * bass, high, .5 * (bass + high), abs(tune), high, bass)]
        self.fog.use(2)
        self.ctx.disable(gl.BLEND)
        new, self.key = self.key != frame.seed, frame.seed
        shared = dict(heard, beings=3, trail=4, food=self.foods(levels), s_=self.age, feast=self.feast,
                      scatter=self.scatter, throb=self.throb)
        if new:
            for image in self.trail:
                image.clear()
            self.pass_(self.live, self.beings, frame, tick=0., birth=True, **shared)
            for _ in range(110):
                self.grow(frame, shared)
        self.owed = min(3., self.owed + step * 45.)
        while self.owed >= 1.:
            self.owed -= 1.
            self.grow(frame, shared)
        target.use()
        self.trail[0].color_attachments[0].use(4)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2, **shared)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return LivingNetwork(ctx, folder)
