"""A flight between walls of thundercloud, toward the light at the far end."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, volt_, cyclone, gold_;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
float grain() { return fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))); }
uniform float run;
const vec3 SUN = normalize(vec3(.16,.2,1.));
vec2 path(float z) { return vec2(1.5*sin(z*.13),.6*sin(z*.17+2.)); }
// Positive inside the cloud, negative in the open nave along the route.
float mass(vec3 p) {
    vec3 q = vec3(p.xy-path(p.z),p.z); if (cyclone > .002) q.xy = rot(cyclone*(1.9*exp(-length(q.xy)*.3)+.1*sin(q.z*.3)-s_*.25))*q.xy; float r = length(q.xy*vec2(.72,.95)), n = puff(q*vec3(.5,.5,.42))+.55*puff(q*1.13+4.);
    return (r-2.75+.35*sin(q.z*.5)+.5*cyclone)*.62+(n-.8+.3*(knobs.y-.5))*2.5;
}
// Cauliflower heads: rounded lumps with sharp creases between them, at many sizes.
float carve(vec3 p, float t) { vec3 w = p+vec3(0.,s_*.03,s_*.05); float b = abs(2.*puff(w*1.9)-1.)*.62; b += abs(2.*puff(w*4.3+2.)-1.)*.3; if (t < 11.) b += abs(2.*puff(w*9.1+5.)-1.)*.17; if (t < 5.) b += abs(2.*puff(w*19.+1.)-1.)*.09; return b; }
vec3 warm() { return mix(mix(vec3(1.,.66,.4),dye(.98),.18),vec3(1.,.6,.24),gold_*.8); }
vec3 cold() { return mix(vec3(.3,.42,.66),dye(.62)*.7,.25); }
vec3 sky(vec3 d) { float k = max(dot(d,SUN),0.); vec3 c = mix(mix(cold()*.3,vec3(.05,.09,.2),smoothstep(-.1,.7,d.y)),warm()*(.6+.35*gold_),pow(k,5.)*.85); return c+warm()*(pow(k,30.)*.4+pow(k,350.)*1.4)*(1.+.5*gold_); }
// At most about one strike a second, and each fades smoothly.
float strike() { float x = time*.8, i = floor(x); return volt_*step(.2,hash(i))*exp(-fract(x)*3.6)*smoothstep(0.,.06,fract(x)); }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.15+q.x*right+q.y*up), back = sky(rd), sum = vec3(0.), elec = mix(vec3(.72,.82,1.),dye(.68),.3); float clear_ = 1., t = .25+.2*grain(), k = max(dot(rd,SUN),0.), flash = strike(), id = floor(time*.8);
    vec3 bolt = vec3(path(run+6.),run+6.)+vec3(3.2*(step(.5,hash(id+4.))*2.-1.),.6,0.), hum = vec3(path(run+8.),run+8.)+vec3(-2.6,.6*sin(s_*.2),0.); float phase_ = .3+1.6*pow(k,5.);
    for (int i=0;i<76;i++) {
        vec3 p = eye+rd*t; float m = mass(p); if (m < -.05) { t += max(.07+t*.012,-m*.42); if (t > 30.) break; continue; }
        float d = clamp((m-carve(p,t))*4.2,0.,1.), w = .05+t*.021;
        if (d > .01) {
            // How much cloud stands between this point and the sun, and how open it is to the sky.
            float a = max(mass(p+SUN*.45)-.42,0.), b = max(mass(p+SUN*1.3)-.42,0.), up_ = max(mass(p+vec3(0.,.7,0.))-.4,0.), lit = exp(-a*2.6-b*1.7), soft = exp(-(a+b)*.35)*.28, crease = clamp(1.25-carve(p,t)*.95+.6*(m-.5),.25,1.2);
            vec3 c = warm()*(lit*.85+soft*.45)*(.3+phase_*.75)*(1.+.5*gold_)+cold()*(.06+.3*exp(-up_*1.4))*crease; c *= mix(1.,1.-exp(-d*2.6),.45);
            vec3 v = p-bolt, u = p-hum; float level = tone(clamp(.08+.12*(p.y-eye.y+3.),0.,.95)); c += elec*(flash*(.05+3./(1.+dot(v,v)*.7))+(.05+.55*mood.x)*(.3+knobs.w)*(.5+level)*1.1/(1.+dot(u,u)*.55)+.5*(.3+knobs.w)*echo(p.z-run,5.,.5)*exp(-(p.z-run)*.12)*.25);
            c = mix(back,c,exp(-t*t*.0032)); float alpha = 1.-exp(-d*w*8.5); sum += clear_*alpha*c; clear_ *= 1.-alpha; if (clear_ < .015) break;
        }
        t += w; if (t > 30.) break;
    }
    vec3 c = sum+back*clear_;
    // The channel itself, jagged and forked, seen through thinner cloud.
    if (flash > .004) { vec3 v = bolt-eye; float z = dot(v,fwd); vec2 at = vec2(dot(v,right),dot(v,up))/z*1.15, h = q-at; float j = .2*(puff(vec3(h.y*3.,id*3.1,1.))-.5)+.09*(puff(vec3(h.y*9.,id*5.3,2.))-.5)+.03*(puff(vec3(h.y*29.,id,3.))-.5), x = abs(h.x-j), y = abs(h.x-j-(h.y-.25)*.7*(hash(id+8.)-.5)-.12*(puff(vec3(h.y*11.,id*7.7,5.))-.5)); c += elec*flash*(exp(-x*330.)*3.+exp(-x*28.)*.35+exp(-y*420.)*1.4*step(h.y,.25))*smoothstep(1.1,.5,abs(h.y))*(.3+.7*clear_+.35); }
    c = c/(1.+.16*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


def path(z):
    return 1.5 * math.sin(z * .13), .6 * math.sin(z * .17 + 2.)


class StormCathedral:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.volt_ = self.cyclone = self.gold_ = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
            self.fog = kit.noise_volume(self.gl)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.age = frame.seed, frame.seed * 200., frame.seed * 90.
        step = self.ears.hear(frame)
        pace = .45 + 1.5 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.volt_ = kit.approach(self.volt_, frame.powers[0], step, 0.7)
        self.cyclone = kit.approach(self.cyclone, frame.powers[1], step, 1.8)
        self.gold_ = kit.approach(self.gold_, frame.powers[2], step, 1.6)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        z = math.fmod(self.s, 4000.)
        eye = np.array([*path(z), z])
        aim = np.array([*path(z + 4.5), z + 4.5])
        return kit.view_basis(eye, aim, (.1 * math.sin(self.age * .07), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, volt_=self.volt_, cyclone=self.cyclone, gold_=self.gold_, run=math.fmod(self.s, 4000.), **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return StormCathedral(ctx, folder)
