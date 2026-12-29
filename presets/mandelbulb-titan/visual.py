"""A living three-dimensional fractal the size of a moon.

The Mandelbulb is marched with an analytic distance estimate. The camera rides
one slow, tilted orbit that drifts near and far. Its power glides between
values, so whole continents of the surface grow and dissolve.
"""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + """
in vec2 uv;
uniform sampler2D tones;
uniform vec3 eye, right, up, fwd, lamp, mood;
uniform vec2 twist;
uniform vec4 echoes;
uniform float power;
out vec4 color;
vec4 trap;
float hash3(vec3 p) { p = fract(p*.1031); p += dot(p,p.yzx+33.33); return fract((p.x+p.y)*p.z); }
float noise(vec3 p) {
    vec3 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
    return mix(mix(mix(hash3(i),hash3(i+vec3(1,0,0)),f.x),mix(hash3(i+vec3(0,1,0)),hash3(i+vec3(1,1,0)),f.x),f.y),
               mix(mix(hash3(i+vec3(0,0,1)),hash3(i+vec3(1,0,1)),f.x),mix(hash3(i+vec3(0,1,1)),hash3(i+1.),f.x),f.y),f.z);
}
float map(vec3 p) {
    vec3 z = p; float dr = 1., r = length(z);
    trap = vec4(abs(z),r);
    for (int i=0;i<6;i++) {
        if (r > 2.) break;
        float th = acos(clamp(z.y/r,-1.,1.))*power+twist.x, ph = atan(z.z,z.x)*power+twist.y;
        float k = pow(r,power-1.);
        dr = k*power*dr+1.;
        z = k*r*vec3(sin(th)*cos(ph),cos(th),sin(th)*sin(ph))+p;
        r = length(z);
        trap = min(trap,vec4(abs(z),r));
    }
    return .5*log(max(r,1e-6))*r/dr;
}
vec3 tone(vec3 c) {
    vec3 k = vec3(.57735); float a = (knobs.z-.5)*TAU;
    return max(c*cos(a)+cross(k,c)*sin(a)+k*dot(k,c)*(1.-cos(a)),0.);
}
vec3 space(vec3 d) {
    float band = exp(-pow(dot(d,normalize(vec3(.3,.9,.4)))*2.6,2.));
    float n = noise(d*3.+seed*9.)*.6+noise(d*7.)*.3+noise(d*15.)*.1;
    vec3 c = tone(mix(vec3(.05,.09,.22),vec3(.36,.13,.26),n))*band*n*n*.8;
    for (int i=0;i<2;i++) {
        vec3 q = d*(38.+30.*float(i)), id = floor(q); float h = hash3(id+seed*31.);
        float s = length(fract(q)-.3-.4*vec3(hash3(id+3.),hash3(id+7.),hash3(id+11.)));
        c += step(.9,h)*exp(-s*s*130.)*2.2*(1.+.8*mood.y*sin(time*(1.+3.*fract(h*41.))+h*300.));
    }
    return c+tone(vec3(1.,.72,.45))*(pow(max(dot(d,lamp),0.),900.)*9.+pow(max(dot(d,lamp),0.),30.)*.16);
}
void main() {
    vec2 p = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.);
    vec3 d = normalize(fwd*1.7+p.x*right+p.y*up);
    vec3 c = space(d);
    float b = dot(eye,d), q = dot(eye,eye)-1.5625, h = b*b-q, near = 9.;
    vec3 fire = tone(vec3(1.,.36,.08)), ice = tone(vec3(.2,.55,1.));
    if (h > 0.) {
        float t = max(0.,-b-sqrt(h)), end = -b+sqrt(h), steps = 0.; bool hit = false;
        float pixel = 1.2/(resolution.y*1.7);
        for (int i=0;i<110;i++) {
            float e = map(eye+d*t);
            near = min(near,e/t);
            if (e < pixel*t) { hit = true; break; }
            t += e; steps += 1.;
            if (t > end) break;
        }
        if (hit) {
            vec3 s = eye+d*t; vec4 m = trap;
            vec2 e = vec2(1,-1)*pixel*t;
            vec3 n = normalize(e.xyy*map(s+e.xyy)+e.yyx*map(s+e.yyx)+e.yxy*map(s+e.yxy)+e.xxx*map(s+e.xxx));
            float ao = pow(clamp(1.-steps/110.,0.,1.),1.5)*clamp(m.w*1.25-.12,0.,1.);
            float key = max(dot(n,lamp),0.), shade = 1., u = .02;
            if (key > 0.) for (int i=0;i<22;i++) { float g = map(s+n*pixel*t*2.+lamp*u); shade = min(shade,9.*g/u); u += clamp(g,.012,.12); if (g < .0005 || u > 1.3) break; }
            shade = clamp(shade,0.,1.);
            // Nacre on the ridges, copper and malachite in the folds.
            vec3 base = mix(vec3(.78,.7,.62),vec3(.74,.3,.13),smoothstep(.0,.45,m.x));
            base = mix(base,vec3(.06,.36,.38),smoothstep(.12,.6,m.y)*.85);
            base = mix(base,vec3(.95,.75,.4),smoothstep(.12,.0,m.z)*.6);
            base = tone(base);
            float fres = pow(1.-max(dot(n,-d),0.),4.);
            vec3 back = normalize(-lamp+vec3(0,.4,0));
            c = base*(key*shade*vec3(1.35,1.2,1.)*1.7+ice*(.2+.2*n.y)*ao+ice*max(dot(n,back),0.)*.4*ao+.05);
            vec3 nacre = .5+.5*cos(TAU*(dot(n,d)*1.2+vec3(0,.33,.67)));
            c += (nacre*.35+.2)*fres*(ao+.2)*ice*1.4;
            c += pow(max(dot(reflect(d,n),lamp),0.),36.)*shade*key*1.1;
            // Light wells up from the deepest folds, one frequency per depth.
            float depth = clamp(1.-m.w*1.18,0.,1.);
            float level = texture(tones,vec2(clamp(length(s)*.9-.25,0.,.9),.5)).r;
            float well = pow(depth,2.2)*(.35+1.7*level+.6*mood.x)*(.2+1.6*knobs.w);
            for (int i=0;i<4;i++) { float g = length(s)-.55-echoes[i]*.42; well += exp(-g*g*130.)*exp(-echoes[i]*.9)*smoothstep(0.,.2,echoes[i])*.45*(depth+.25)*(.3+1.4*knobs.w); }
            c += fire*well*1.3;
            if (powers.y > 0.) {
                float flow = noise(s*9.-vec3(0.,time*.5,0.))*.6+noise(s*21.+time*.4)*.4;
                float lava = smoothstep(.72-.3*powers.y,1.,flow*.7+depth*.8);
                c = mix(c,c*.35,powers.y*.6)+mix(fire,vec3(1.,.85,.5),lava*lava)*lava*powers.y*3.;
            }
        }
    }
    // A thin glow hugs the silhouette.
    c += mix(ice,fire,powers.y)*exp(-near*46.)*(.05+.1*mood.x+.3*powers.y);
    color = vec4(max(c,0.),1.);
}
"""

EASE = kit.FRAME_GLSL + """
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


class Titan:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.last = None
        self.angle = self.grow = self.near = self.morph = 0.
        self.mood = [0., 0., 0.]
        self.echoes, self.next_echo, self.kick = [100.] * 4, 0, 0.
        try:
            self.view = self.gl.screen(FRAGMENT)
            self.ease = self.gl.screen(EASE)
            self.tones = [self.gl.surface((128, 1), "f2", 1) for _ in range(2)]
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.last is None:
            self.last, self.angle, self.grow = frame.time, frame.seed * math.tau, frame.seed * 40
        step = max(0., min(.1, frame.time - self.last))
        self.last = frame.time
        heard = (max(frame.sub, .7 * frame.bands[0]), max(frame.hat, frame.bands[2]), frame.melody)
        for i, value in enumerate(heard):
            self.mood[i] += (value - self.mood[i]) * (1. - math.exp(-step * (3. if value > self.mood[i] else 1.1)))
        self.echoes = [min(100., age + step) for age in self.echoes]
        if frame.kick > .35 and self.kick <= .35 and min(self.echoes) > .42:
            self.echoes[self.next_echo] = 0.
            self.next_echo = (self.next_echo + 1) % 4
        self.kick = frame.kick
        self.angle += step * (.02 + .16 * frame.knobs[0])
        self.grow += step * (.05 + .25 * self.morph)
        self.morph += (frame.powers[0] - self.morph) * (1. - math.exp(-step / 1.2))
        self.near += (frame.powers[2] - self.near) * (1. - math.exp(-step / 1.4))
        return step

    def camera(self):
        """One slow orbit whose height and distance breathe over minutes, not beats."""
        far = 2.0 + .22 * math.sin(self.angle * .41) - .6 * self.near
        tilt = .42 * math.sin(self.angle * .37 + 1.)
        out = np.array([math.cos(self.angle) * math.cos(tilt), math.sin(tilt), math.sin(self.angle) * math.cos(tilt)])
        eye = out * far
        # Look toward the limb, so the surface fills one side of the frame.
        side = np.array([-math.sin(self.angle), 0., math.cos(self.angle)])
        fwd = -out + side * (.1 + .24 * self.near)
        fwd /= np.linalg.norm(fwd)
        right = np.cross(fwd, (0., 1., 0.))
        right /= np.linalg.norm(right)
        return eye, right, np.cross(right, fwd), fwd

    def draw(self, frame, target, history, audio):
        step = self._travel(frame)
        eye, right, up, fwd = self.camera()
        lamp = right * .75 + up * .55 - fwd * .45
        lamp /= np.linalg.norm(lamp)
        audio.use(0)
        self.tones.reverse()
        self.tones[0].use()
        self.tones[1].color_attachments[0].use(1)
        kit.set_frame(self.ease.program, frame, before=1, follow=1. - math.exp(-step * 3.))
        self.ease.render(vertices=3)
        target.use()
        self.tones[0].color_attachments[0].use(1)
        power = 4. + 8. * frame.knobs[1] + .9 * math.sin(self.grow * .8) - 3.2 * self.morph * (.5 + .5 * math.sin(self.grow * 2.1))
        kit.set_frame(self.view.program, frame, tones=1, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd),
                      lamp=tuple(lamp), mood=tuple(self.mood), echoes=tuple(self.echoes), power=max(2.2, power),
                      twist=(self.grow * .35, self.grow * .22))
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return Titan(ctx, folder)
