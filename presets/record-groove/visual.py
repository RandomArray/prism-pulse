"""The music itself as a landscape: following a diamond needle down the groove of a spinning record."""

import math

import numpy as np

import kit

LENGTH = 512        # samples of groove kept behind the needle
PITCH = 60          # samples per unit of length

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler2D cut;          // the wiggle pressed into the groove, by distance
uniform float run, spark, laser, press;
out vec4 color;
const float NEEDLE = 3.7, WIDE = 1.;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float puff(vec2 p) { vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
    return mix(mix(hash2(i),hash2(i+vec2(1,0)),f.x),mix(hash2(i+vec2(0,1)),hash2(i+1.),f.x),f.y); }
// The record is a huge disc, so the grooves curve gently away.
float across(vec3 p) { return p.x+.0042*p.z*p.z; }
float wiggle(float z, float lane) {
    // Our own groove plays now. Its neighbors hold what came a turn before or after.
    float s = p_(z,lane); return texture(cut,vec2(s,.5)).r;
}
float deep(float x, float z, float lane) { float w = wiggle(z,lane); return w; }
float height(vec3 p) {
    float x = across(p), lane = floor(x/WIDE+.5), y = x-lane*WIDE, w = wiggle(p.z,lane); float d = .34+.34*knobs.y, v = abs(y-w*.16); float cutIn = clamp((v-.03)/.3,0.,1.);
    return -d*(1.-cutIn*(1.35-.35*cutIn));
}
float ground(vec3 p) { return height(p)+.0035*(puff(vec2(across(p)*30.,p.z*2.))-.5); }
float box(vec3 p, vec3 b) { p = abs(p)-b; return length(max(p,0.))+min(max(p.x,max(p.y,p.z)),0.); }
// The diamond, its shank and the arm that carries it.
float stylus(vec3 p, out int id) {
    vec3 q = p-vec3(-.0042*NEEDLE*NEEDLE+wiggle(NEEDLE,0.)*.16,-.34-.34*knobs.y+.07,NEEDLE); id = 1; vec3 a = abs(q); float h = q.y, d = max(max(a.x*.8+a.z*.6,a.x*.6+a.z*.8)*.94-h*.36-.012,h-.62); float shank = max(length(q.xz)-.16,abs(h-.95)-.4); vec3 r = q-vec3(0.,1.42,0.); r.yz *= rot(-.24); float arm = max(length(r.xy)-.17,abs(r.z-2.4)-2.75); arm = min(arm,box(q-vec3(0.,2.55,5.2),vec3(.75,.5,1.6))-.08);
    if (shank < d) { d = shank; id = 2; } if (arm < d) { d = arm; id = 3; } return d;
}
vec3 studio(vec3 d) {
    // A dim listening room, all out of focus: a warm window low ahead, a long soft lamp above, and small lights.
    float power = .35+1.5*knobs.w, y = d.y, a = atan(d.x,d.z); vec3 amber = mix(vec3(1.,.58,.26),dye(.04),.35), cool = mix(vec3(.25,.5,1.),dye(.58),.5);
    vec3 c = mix(vec3(.03,.022,.03),vec3(.012,.016,.035),smoothstep(0.,.9,y))*(1.+power); c += amber*exp(-pow((y-.02)*5.,2.))*exp(-a*a*.9)*.55*power*(.75+.5*mood.x);
    c += mix(vec3(1.,.9,.78),amber,.3)*smoothstep(.16,.05,abs(y-.74-.1*a*a))*smoothstep(1.5,.8,abs(a))*1.25*power; c += cool*smoothstep(.5,.1,abs(abs(a)-1.75))*smoothstep(0.,.15,y)*smoothstep(.75,.4,y)*.75*power;
    vec2 g = vec2(a*6.,y*7.); vec2 i = floor(g); float h = hash2(i+7.), r = .2+.2*fract(h*31.), o = length(fract(g)-.5-.2*(vec2(fract(h*57.),fract(h*91.))-.5)); if (h > .5 && y > 0. && y < .62) c += mix(amber,palette(knobs.z+h*1.7),.55)*smoothstep(r,r-.07,o)*(.75+.5*smoothstep(r*.5,r,o))*(.08+.75*tone(fract(h*13.)*.9))*power*.55; return c;
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.2+q.x*right+q.y*up), c = studio(rd); float t = 0., last = 0.; bool hit = false; if (eye.y > .02) t = rd.y < 0. ? (eye.y-.02)/-rd.y*.999 : 1e3; float skip = t;
    if (t < 60.) for (int i=0;i<64;i++) { vec3 p = eye+rd*t; float h = p.y-height(p); if (h < .0015*(1.+t)) { hit = true; break; } if (t > 60. || p.y > .06 && rd.y > 0.) break; last = t; t += max(h*.42,.004*(1.+t)); }
    if (hit) for (int i=0;i<5;i++) { float m = .5*(last+t); vec3 p = eye+rd*m; if (p.y < height(p)) t = m; else last = m; } else t = 1e3;
    float s = max(0.,NEEDLE-eye.z-2.2), sharp = 9.; int id = 0; bool pin = false; float near = 9.;
    for (int i=0;i<60;i++) { int k; float d = stylus(eye+rd*s,k); near = min(near,d/(s*.05+.1)); if (d < .0015*s) { pin = true; id = k; break; } s += d*.85; if (s > min(t,16.)) break; }
    vec3 tip = vec3(-.0042*NEEDLE*NEEDLE+wiggle(NEEDLE,0.)*.16,-.3-.34*knobs.y,NEEDLE); vec3 fireC = mix(vec3(1.,.62,.25),dye(.06),.3); float power = .35+1.5*knobs.w;
    if (pin) {
        vec3 p = eye+rd*s; vec2 e = vec2(.003,0.); int k; vec3 n = normalize(vec3(stylus(p+e.xyy,k)-stylus(p-e.xyy,k),stylus(p+e.yxy,k)-stylus(p-e.yxy,k),stylus(p+e.yyx,k)-stylus(p-e.yyx,k))+1e-7); vec3 m = reflect(rd,n); float f = .06+.94*pow(1.-max(dot(n,-rd),0.),5.);
        if (id == 1) { vec3 r = studio(normalize(refract(rd,n,.45))*vec3(1.,-1.,1.)); vec3 fan = palette(dot(n,vec3(1.7,2.3,1.1))*1.6+dot(rd,n)*2.+knobs.z); c = r*1.5+studio(m)*(f*2.+.35)+fan*.16*(power+2.*mood.y)+vec3(.7,.85,1.)*.05; c += mix(fireC,fan,.4)*exp(-(p.y-tip.y)*4.)*(.35+1.3*mood.x+2.2*spark); }
        else if (id == 2) c = vec3(.5,.52,.56)*studio(m)*2.4+.02; else c = mix(vec3(.62,.42,.25),dye(.04)*.5,.2)*(studio(m)*1.7+.05)*(.8+.2*sin(p.z*60.)); t = s;
    } else if (hit) {
        vec3 p = eye+rd*t; float x = across(p), lane = floor(x/WIDE+.5); float e = .004+.0012*t; vec3 n = normalize(vec3(ground(p-vec3(e,0,0))-ground(p+vec3(e,0,0)),2.*e,ground(p-vec3(0,0,e))-ground(p+vec3(0,0,e)))); vec3 m = reflect(rd,n); if (m.y < 0.) m.y *= -.6;
        float f = .045+.95*pow(1.-max(dot(n,-rd),0.),5.), h = clamp(p.y/(.34+.34*knobs.y)+1.,0.,1.), z = p.z+run; float occ = mix(.22,1.,h);
        // Fine lathe lines smear the reflections sideways.
        vec3 mir = studio(m)*.5+studio(normalize(m+vec3(.14,0.,0.)))*.25+studio(normalize(m-vec3(.14,0.,0.)))*.25; float grain = puff(vec2(x*90.,z*1.6)); vec3 swirl = mix(dye(.1+.9*puff(vec2(x*.35,z*.13)+puff(vec2(x,z*.3))*1.3)),dye(.6),smoothstep(.45,.6,puff(vec2(x*.8+3.,z*.21)))); vec3 body = mix(vec3(.007,.007,.01),swirl*.36,press); c = body*(.5+power)*(.4+.6*h)+mir*(f*1.5+.11+.06*grain)*occ*power*.95;
        // The music glows inside the walls it was cut into.
        float w = wiggle(p.z,lane), level = abs(w), playing = exp(-abs(p.z-NEEDLE)*.55), here = lane == 0. ? 1. : .16; vec3 tune = mix(fireC,dye(.35+.35*level),smoothstep(.1,.8,level)); c += tune*here*(1.-h)*(.05+1.7*level*level)*(.25+1.4*playing)*(.4+power*.6); c += tune*here*echo(max(NEEDLE-p.z,0.),3.6,1.1)*(1.-h)*.65; c += fireC*exp(-length(p-tip)*2.6)*(.16+.8*mood.x+2.2*spark)*(.25+max(dot(n,normalize(tip+vec3(0.,.25,0.)-p)),0.));
        // A laser reads the walls as rainbows.
        vec3 l = normalize(vec3(.2,.7,.6)); float d = dot(normalize(l-rd),vec3(1.,0.,0.)); c += palette(d*5.+n.x*2.3+z*.06)*(.045*power+1.25*laser)*pow(1.-abs(n.x)*.45,2.)*occ*(.25+.85*tone(.05+.8*fract(lane*.17+.1)))*smoothstep(40.,4.,t);
        // Dust: at this scale, boulders and fibers.
        vec2 g = vec2(x,z)*1.7, i = floor(g); float r = hash2(i); if (r > .86) { vec2 o = fract(g)-.5-.5*(vec2(fract(r*77.),fract(r*191.))-.5); float dd = length(o)*(1.+.3*sin(atan(o.y,o.x)*5.+r*40.)); c = mix(c,vec3(.32,.3,.28)*(.2+power*.5)*(1.-dd*4.),smoothstep(.1*fract(r*31.)+.02,.04*fract(r*31.),dd)*.85); }
        c = mix(c,studio(normalize(vec3(rd.x,.03,rd.z)))*.8,1.-exp(-t*.03));
    }
    // Sparks fly from the point.
    if (spark > .003) for (int i=0;i<34;i++) { float f = float(i), life = .55+.6*hash(f), go = fract(time/life+hash(f+9.)), id_ = floor(time/life+hash(f+9.)), a = hash(f+id_*3.)*TAU; vec3 v = vec3(cos(a)*1.1,1.2+1.5*hash(f+id_*7.),-1.4-1.6*hash(f+id_*5.)); vec3 at = tip+vec3(0.,.05,0.)+(v*go+vec3(0.,-2.2*go*go,0.))*life; vec3 o = at-eye; float z = dot(o,rd); if (z < 0. || z > t+.1) continue; vec3 tail = normalize(v+vec3(0.,-4.4*go,0.)*life); vec3 w = o-rd*z; vec3 u = normalize(tail-rd*dot(tail,rd)); float al = dot(w,u), ac = length(w-u*al); c += fireC*spark*exp(-ac*ac*9000.-al*al*160.)*(1.-go)*3.2; }
    vec3 to = tip-eye; float r = length(cross(rd,to)); if (length(to) < t+.4) c += fireC*(.012/(r*r*3.+.02))*(.35+1.3*mood.x+2.6*spark); c *= 1.-.5*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
""".replace("""float deep(float x, float z, float lane) { float w = wiggle(z,lane); return w; }
""", "").replace("float s = p_(z,lane); return texture(cut,vec2(s,.5)).r;",
    "float s = (z+run)*%d.+lane*173.; return texture(cut,vec2(s/%d.,.5)).r;" % (PITCH, LENGTH))


class RecordGroove:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.run = self.spark = self.laser = self.press = 0.
        # Whole cycles, so the pattern joins up with itself.
        turn = np.arange(LENGTH) * math.tau / LENGTH
        self.wave = (.55 * np.sin(6 * turn) + .3 * np.sin(13 * turn + 1.) + .2 * np.sin(31 * turn)).astype("f4")
        self.cut = np.zeros(LENGTH, "f4")
        self.written = 0
        self.level = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
            self.groove = self.gl.keep(ctx.texture((LENGTH, 1), 1, self.cut.tobytes(), dtype="f4"))
            self.groove.repeat_x = True
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.run = frame.seed, frame.seed * 90., 0.
            self.written, self.level = -1, 0.
            self.cut[:] = .3 * self.wave
        step = self.ears.hear(frame)
        pace = .25 + 1.5 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.s += step * (.4 + .5 * self.pace)
        self.run += step * self.pace
        self.spark = kit.approach(self.spark, frame.powers[0], step, .3)
        self.laser = kit.approach(self.laser, frame.powers[1], step, .7)
        self.press = kit.approach(self.press, frame.powers[2], step, .9)
        self._carve(frame, step)

    def _carve(self, frame, step):
        """Cut what plays now into the groove. The wave deepens gradually on its way to the needle."""
        bass, high, tune = self.ears.mood
        loud = min(1., .12 + .75 * bass + .35 * tune)
        self.level = kit.approach(self.level, loud, step, .15)
        head = int((self.run + 5.6) * PITCH)
        for i in range(max(self.written, head - LENGTH) if self.written >= 0 else head - 1, head):
            near = np.arange(i - 80, i + 1) % LENGTH
            self.cut[near] += (self.level * self.wave[near] - self.cut[near]) * .06
        self.written = head

    def camera(self):
        s = self.s
        eye = np.array([.55 * math.sin(s * .11), .42 + .3 * math.sin(s * .083 + 1.), .4 * math.sin(s * .061)])
        aim = np.array([-.09 - .12 * math.sin(s * .11), -.03 - .085 * math.sin(s * .083 + 1.), 1.])
        return kit.view_basis(eye, eye + aim, (.13 * math.sin(s * .07), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.groove.write(self.cut.tobytes())
        self.groove.use(2)
        # The pattern repeats every LENGTH samples, so wrapping the distance there keeps it small and seamless.
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), cut=2,
                      run=math.fmod(self.run, LENGTH / PITCH * 40), spark=self.spark, laser=self.laser, press=self.press, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return RecordGroove(ctx, folder)
