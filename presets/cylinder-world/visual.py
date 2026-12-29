"""A flight through a world built inside a spinning cylinder, with land overhead.

The ground is one height map wrapped around the inside, so rivers and mountains
climb the walls and meet above. A thread of plasma along the axis is the sun, and
slow bands of day and night travel down it.
"""

import math

import numpy as np

import kit

SIZE = 1024


def rolling(rng, size, rough, low=1.5):
    """Smooth random hills that repeat in both directions, scaled to mean 0 and deviation 1."""
    f = np.fft.fftfreq(size, 1 / size)[:, None], np.fft.rfftfreq(size, 1 / size)[None]
    k = np.sqrt(f[0] ** 2 + f[1] ** 2)
    power = np.where(k > low, np.maximum(k, 1.) ** -rough, 0.)
    wave = power * np.exp(1j * rng.uniform(0, math.tau, k.shape))
    hills = np.fft.irfft2(wave, (size, size))
    return (hills - hills.mean()) / hills.std()


def land(seed, size=SIZE):
    """Height, forest, city and river strength for every point of the ground."""
    rng = np.random.default_rng(seed)
    base, ridge, green, folk, stream = [rolling(rng, size, r, l) for r, l in ((2., 2.), (1.9, 5.), (1.8, 4.), (2.3, 4.), (2.2, 2.))]
    mountains = np.clip(base - .35, 0, None)
    height = .16 + .2 * base + mountains * (.55 + .75 * np.exp(-np.abs(ridge) * 1.6))
    river = np.exp(-(stream / .055) ** 2) * np.clip(1.4 - mountains * 1.6, 0, 1)
    height = np.where(height > 0, height * (1 - .97 * np.exp(-(stream / .2) ** 2) * np.clip(1.4 - mountains * 1.6, 0, 1)), height)
    height = height - .1 * river
    flat = np.exp(-((height - .13) / .13) ** 2)
    city = np.clip((folk - .75) * 1.6, 0, 1) * flat
    return np.stack((height, np.clip(green * .5 + .5, 0, 1), city, river), axis=-1).astype("f4")


FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform sampler2D ground;
uniform vec3 eye, right, up, fwd;
uniform float slide;
out vec4 color;
const float R = 10., ROUND = 62.8318531;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(p.xyx*vec3(.1031,.11369,.13787)); q += dot(q,q.yzx+19.19); return fract((q.x+q.y)*q.z); }
vec2 chart(vec3 p) { return vec2(atan(p.y,p.x)/6.2831853,(p.z+slide)/ROUND); }
vec4 look(vec2 c) { return textureLod(ground,c,0.); }
float sea() { return .02+powers.y*.62; }
const float LOTS = 420.;
// Towers stand on a street grid wherever there is a city.
float tower(vec2 c, float city) {
    vec2 g = c*LOTS, i = floor(g), f = abs(fract(g)-.5);
    float h = hash2(mod(i,LOTS));
    return step(max(f.x,f.y),.36)*step(.25,h)*city*(.04+.5*pow(h,5.)*city);
}
float high(vec3 p, bool fine) {
    vec2 c = chart(p); vec4 g = look(c);
    float h = max(g.x,sea());
    if (fine && g.z > .03 && g.x > sea()) h += tower(c,g.z);
    return h;
}
// Day travels down the axis in long, soft bands.
float day(float z) {
    float d = smoothstep(-.85,-.1,sin((z+slide)*.11-time*.05));
    return mix(d,0.,powers.x*.97);
}
vec3 sunColor() { return mix(vec3(1.,.86,.66),dye(.1),.22); }
vec3 airColor(float z) { return mix(vec3(.03,.045,.1)+dye(.62)*.025,mix(vec3(.42,.58,.8),dye(.58),.25)*.62,day(z)); }
vec2 tube(vec3 o, vec3 d, float r) {
    float a = dot(d.xy,d.xy), b = dot(o.xy,d.xy), c = dot(o.xy,o.xy)-r*r, q = b*b-a*c;
    if (q < 0.) return vec2(1e5);
    q = sqrt(q); return vec2(-b-q,-b+q)/max(a,1e-6);
}
vec3 surface(vec3 p, vec3 rd, float t, out float wet) {
    vec2 c = chart(p); vec4 g = look(c);
    vec3 out_ = vec3(normalize(p.xy),0.), round_ = vec3(-out_.y,out_.x,0.);
    float e = max(.075,t*.0016);
    float a = high(p,true), b = high(p+round_*e,true), l = high(p+vec3(0,0,e),true);
    float slope = length(vec2(b-a,l-a))/e;
    vec3 n = normalize(-out_-round_*(b-a)/e-vec3(0,0,1)*(l-a)/e);
    float lit = day(p.z), level = sea();
    // The nearest bright stretch of the sun lies a little way along the axis.
    vec3 sun = normalize(-out_+vec3(0,0,.85));
    float key = max(dot(n,sun),0.);
    wet = 0.;
    vec3 base;
    float speck = hash2(floor(c*5200.)), patch_ = textureLod(ground,c*7.3,0.).y;
    if (g.x <= level) {
        wet = 1.;
        base = mix(vec3(.01,.06,.085),vec3(.03,.2,.2),exp(-(level-g.x)*14.));
        base = mix(base,dye(.55)*.12,.25);
    } else {
        float above = g.x-level;
        vec3 meadow = mix(vec3(.2,.29,.07),vec3(.36,.34,.11),patch_), forest = mix(vec3(.025,.085,.03),vec3(.06,.14,.045),speck);
        // Fields make a patchwork near the rivers.
        vec2 lot = floor(c*260.); float crop = hash2(lot);
        vec3 field = mix(meadow,mix(vec3(.42,.36,.1),vec3(.16,.3,.06),crop),.75);
        base = mix(field,forest,smoothstep(.48,.62,g.y+.12*(patch_-.5)));
        if (powers.z > 0.) base = mix(base,mix(vec3(.95,.42,.58),vec3(1.,.72,.8),speck)*.75,powers.z*smoothstep(.4,.6,g.y+.3*(patch_-.5)));
        base = mix(base,vec3(.25,.21,.18)*(.7+.6*patch_),smoothstep(.5,1.,slope+above*.35));
        base = mix(base,vec3(.86,.9,.97),smoothstep(.95,1.3,above+.25*patch_-.2*slope));
        base = mix(vec3(.5,.43,.28),base,smoothstep(.0,.03,above));
    }
    vec3 night = vec3(.07,.1,.2)+dye(.62)*.05;
    vec3 col = base*(sunColor()*key*2.3+vec3(.3,.4,.55)*.75)*lit+base*night;
    if (g.z > .03 && wet < .5) {
        // Windows and streets, each district tuned to its own band.
        vec2 q = c*LOTS, i = mod(floor(q),LOTS), f = abs(fract(q)-.5);
        float street = step(.36,max(f.x,f.y)), block = hash2(floor(i/9.));
        col = mix(col,(vec3(.34,.35,.38)*(.5+.5*hash2(i))*(.3+key*1.3)*lit+night),.75*smoothstep(.03,.2,g.z)*exp(-t*.02));
        float level_ = tone(.05+.8*block), dark = 1.-.85*lit;
        float lamp = hash2(floor(c*LOTS*4.));
        vec3 glow = mix(vec3(1.,.68,.32),dye(.1+.5*block),.4);
        col += glow*dark*smoothstep(.03,.25,g.z)*(street*.35+step(.45,lamp)*1.1)*(.35+2.2*level_)*(.2+1.6*knobs.w);
        col += glow*dark*g.z*echo(abs(p.z-eye.z),7.,.3)*1.1*(.2+1.6*knobs.w);
    }
    if (wet > .5) {
        vec3 w = n+.035*(vec3(look(c*31.+time*.002).y,look(c*37.-time*.002).y,look(c*43.+time*.0015).y)-.5);
        vec3 r = reflect(rd,normalize(w));
        float f = .04+.96*pow(1.-max(dot(-rd,n),0.),5.);
        // Look up at the far side of the world.
        vec2 far = tube(p-out_*.05,r,R-.4); vec3 hit = p+r*max(far.y,0.);
        vec4 other = look(chart(hit));
        vec3 seen = mix(airColor(hit.z),mix(vec3(.1,.2,.06),vec3(.3,.27,.2),other.x)*day(hit.z)+vec3(1.,.7,.35)*other.z*(1.-day(hit.z)),.45);
        col += seen*(f+.06);
        float gleam = length(cross(p,r).xy*0.+(p.xy+r.xy*max(-dot(p.xy,r.xy)/max(dot(r.xy,r.xy),1e-4),0.)));
        col += sunColor()*lit*(exp(-gleam*gleam*5.)*.6+exp(-gleam*1.6)*.12);
    }
    return col;
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.);
    vec3 rd = normalize(fwd*1.15+q.x*right+q.y*up);
    vec2 skin = tube(eye,rd,R-1.9);
    float t = 0., last = 0.; bool hit = false;
    float limit = min(tube(eye,rd,R+.3).y,70.);
    t = min(max(dot(eye.xy,eye.xy) < 57. ? skin.y : 0.,0.),limit);
    for (int i=0;i<76;i++) {
        vec3 p = eye+rd*t;
        float d = R-high(p,t < 24.)-length(p.xy);
        if (d < .002*t+.002) { hit = true; break; }
        last = t; t += max(d*.55,.008*(1.+t*.2));
        if (t > limit) { hit = limit < 69.; t = limit; break; }
    }
    if (hit) for (int i=0;i<5;i++) {
        float m = .5*(last+t); vec3 p = eye+rd*m;
        if (R-high(p,t < 24.)-length(p.xy) < 0.) t = m; else last = m;
    }
    vec3 p = eye+rd*t;
    vec3 far = airColor(eye.z+min(t,60.)*rd.z);
    vec3 c = far; float wet;
    if (hit) c = surface(p,rd,t,wet);
    c = mix(c,far,1.-exp(-pow(t*.026,1.7)));
    // Two decks of cloud hug the ground on every side.
    for (int k=1;k>=0;k--) {
        float r = R-1.75-.5*float(k); vec2 s = tube(eye,rd,r);
        for (int j=1;j>=0;j--) {
            float at = j == 1 ? s.y : s.x;
            if (at < .05 || at > t || at > 60.) continue;
            vec3 w = eye+rd*at; vec2 o = chart(w)+vec2(time*.0006,float(k)*.37);
            float puff = look(o*2.).y*.62+look(o*5.+.3).y*.27+look(o*13.+time*.0012).y*.14;
            float cover = smoothstep(.71-.32*knobs.y,1.-.25*knobs.y,puff)*.75*exp(-at*.03);
            vec3 white = mix(vec3(.05,.06,.1),mix(vec3(1.,.98,.97),sunColor(),.3)*(.8+.5*puff),day(w.z));
            white += dye(.12)*tone(.3)*.12*(1.-day(w.z));
            c = mix(c,mix(white,far,1.-exp(-at*.028)),cover);
        }
    }
    // The sun: a thread of plasma down the axis.
    float k = clamp(-dot(eye.xy,rd.xy)/max(dot(rd.xy,rd.xy),1e-4),0.,t);
    vec3 w = eye+rd*min(k,90.); float gap = length(w.xy), shine = day(w.z);
    float core = exp(-pow(gap/(.05+.0022*k),2.));
    c += sunColor()*(core*(.12+2.8*shine)+exp(-gap*3.2)*.36*shine+exp(-gap*.8)*.1*shine)*exp(-k*.018)*(1.+.25*mood.x);
    c += dye(.1+.02*w.z)*core*(1.-shine)*(.35+1.2*tone(fract(w.z*.05)*.7))*exp(-k*.02);
    c *= 1.-.4*dot(uv-.5,uv-.5);
    color = vec4(max(c,0.),1.);
}
"""


class Cylinder:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.s, self.pace, self.age, self.key = 0., None, 0., None
        try:
            self.ears = kit.Listener(self.gl)
            self.ground = self.gl.keep(ctx.texture((SIZE, SIZE), 4, land(5).tobytes(), dtype="f4"))
            self.ground.repeat_x = self.ground.repeat_y = True
            self.view = self.gl.screen(FRAGMENT)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key = frame.seed
            self.s, self.age = 0., 0.
        step = self.ears.hear(frame)
        pace = .15 + 1.5 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.s += step * self.pace
        self.age += step
        return step

    def camera(self):
        """Fly along the axis while drifting around it. Up is always toward the sun."""
        turn = self.key * math.tau + .022 * self.age + .25 * math.sin(self.age * .037)
        out = np.array([math.cos(turn), math.sin(turn), 0.])
        side = np.array([-out[1], out[0], 0.])
        eye = out * (5.7 + .7 * math.sin(self.age * .051))
        ahead = np.array([0., 0., 1.]) + .3 * math.sin(self.age * .043) * side + (.02 + .1 * math.sin(self.age * .031)) * out
        return kit.view_basis(eye, eye + ahead, -out)

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.ground.use(2)
        kit.set_frame(self.view.program, frame, ground=2, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd),
                      slide=self.s + self.key * 60., **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return Cylinder(ctx, folder)
