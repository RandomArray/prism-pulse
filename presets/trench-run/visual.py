"""Low and fast down a canyon of machinery on the surface of a battle station."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, fire, wing, burn;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
float box(vec3 p, vec3 b) { p = abs(p)-b; return length(max(p,0.))+min(max(p.x,max(p.y,p.z)),0.); }
// How close a ray passes to a segment, how far along the ray, and where on the segment.
vec3 pass_(vec3 o, vec3 d, vec3 a, vec3 b) { vec3 u = b-a, w = o-a; float du = dot(d,u), dw = dot(d,w), s = clamp((dot(u,w)-du*dw)/max(dot(u,u)-du*du,1e-5),0.,1.), t = max(dot(a+u*s-o,d),0.); return vec3(length(o+d*t-a-u*s),t,s); }
vec3 stars(vec3 d, float size) {
    vec3 c = vec3(0.); for (int k=0;k<3;k++) { float f = float(k); vec3 g = d*(38.+40.*f), i = floor(g), o = fract(g)-.5; float h = hash3(i+f*9.); if (h < .94) continue; o -= (vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.6; float r = length(o-d*dot(o,d)), big = pow(fract(h*911.),7.); c += mix(vec3(.65,.8,1.),vec3(1.,.75,.5),fract(h*47.))*exp(-r*r*(1500.-900.*big)/size)*(.3+2.2*big)*(.7+.7*tone(fract(h*7.)*.9)); } return c;
}
uniform float run;
const float LAP = 256.;     // the surface repeats after this distance, and so does `run`
const vec3 SUN = vec3(-.45,.62,.64);
float cellHash(vec2 i, float size) { i.y = mod(i.y,LAP/size); return hash2(i+size*61.); }
float plates(vec2 p, float size) { p.y /= 2.; p /= size; vec2 f = abs(fract(p)-.5); float h = cellHash(floor(p),size*2.); return h-.3*h*step(.47,max(f.x,f.y)); }
float bars(vec3 p) { float z = mod(p.z+run,16.)-8., k = floor(mod(p.z+run,LAP)/16.), y = -.12-.1*hash(k); return min(box(vec3(p.x,p.y-y,z),vec3(1.2,.05,.13)),box(vec3(p.x,p.y-y-.1,z-.02),vec3(1.2,.025,.05))); }
float station(vec3 p) {
    float z = p.z+run, a = abs(p.x), k = .45+1.1*knobs.y; vec2 top = vec2(p.x,z), side = vec2(p.y+5.*sign(p.x),z);
    float wall = 1.-a-k*(.1*plates(side,.5)+.05*plates(side+7.,.125)), roof = p.y-k*(.16*pow(plates(top+3.,1.),3.)*2.2+.09*plates(top,.5)+.03*plates(top,.125)), floor_ = p.y+1.45-k*(.08*plates(top,.5)+.035*plates(top+9.,.125))*smoothstep(.12,.2,a);
    float d = min(max(wall,roof),floor_); d = min(d,length(vec2(a-.9,p.y+1.18))-.05); d = min(d,length(vec2(a-.95,p.y+.42))-.035); return min(d,bars(p));
}
vec3 seat(int i) { float f = float(i), out_ = i == 0 ? 0. : 1.-wing; vec3 p = i == 0 ? vec3(.22*sin(s_*.43),-.72+.13*sin(s_*.31),2.6+.3*sin(s_*.21)) : vec3((i == 1 ? -.42 : .42)+.1*sin(s_*.5+f*2.),-.62+.12*sin(s_*.37+f*3.),(i == 1 ? 1.9 : 3.4)+.2*sin(s_*.27+f)); return p+vec3(0.,1.6*out_*out_,-5.*out_); }
// A small fighter: a needle nose and four wings that carry engines.
float fighter(vec3 p, int i) { p = (p-seat(i))/1.7; float f = float(i); p.xy *= rot(.28*sin(s_*.43+f*2.+1.6)); float b = length(p); if (b > .4) return (b-.32)*1.7; vec3 q = vec3(abs(p.x),abs(p.y),p.z); float body = max(length(q.xy*vec2(1.,1.15))-mix(.034,.009,smoothstep(-.05,.25,p.z)),abs(p.z-.06)-.2); vec3 w = q; w.xy *= rot(-.35); float wing_ = max(max(abs(w.y)-.0035,abs(w.z+.07)-.055+.12*w.x),w.x-.2); vec3 e = w-vec3(.075,0.,-.09); float pod = max(length(e.xy)-.017,abs(e.z)-.075); vec3 g = w-vec3(.2,0.,-.02); float gun = max(length(g.xy)-.0045,abs(g.z)-.12); return 1.7*min(min(body,wing_),min(pod,gun)); }
int what;
float world(vec3 p) { float d = station(p)*.72; what = 0; float f = fighter(p,0); if (wing > .003) f = min(f,min(fighter(p,1),fighter(p,2))); if (f < d) { d = f; what = 1; } return d; }
vec3 lamp() { return mix(vec3(1.,.62,.3),dye(.05),.35); }
vec3 sky(vec3 d) { vec3 c = stars(d,1.); float k = max(dot(d,SUN),0.); c += vec3(1.,.93,.8)*(pow(k,1500.)*10.+pow(k,30.)*.2); float b = dot(d,normalize(vec3(.55,.35,.75))); vec3 blue = mix(vec3(.3,.55,1.),dye(.6),.3); float r = acos(clamp(b,-1.,1.)); vec2 g = vec2(dot(d,vec3(.8,0.,-.6)),d.y-.35)/.3; if (r < .3) { vec3 n = vec3(g,sqrt(max(1.-dot(g,g),0.))); c = mix(vec3(.02,.08,.2),vec3(.7,.75,.8),smoothstep(.4,.7,puff(n*6.)*.6+puff(n*15.)*.4))*max(dot(n,normalize(vec3(-.75,.5,.35))),0.)*1.1; } c += blue*exp(-abs(r-.3)*50.)*.4*smoothstep(-.6,.8,dot(g,vec2(-.75,.5))); return c; }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*(1.05-.25*burn)+q.x*right+q.y*up), c = sky(rd); float t = .02, power = .3+1.5*knobs.w; bool hit = false; vec3 blue = mix(vec3(.35,.7,1.),dye(.58),.35), haze = mix(vec3(.05,.065,.1),dye(.62)*.08,.4)*(1.+.7*mood.x);
    for (int i=0;i<100;i++) { vec3 p = eye+rd*t; float d = world(p); if (d < .0008*(1.+t*1.5)) { hit = true; break; } t += d; if (t > 46. || p.y > .7 && rd.y > 0.) break; } if (!hit) t = 1e3;
    if (hit) {
        vec3 p = eye+rd*t; world(p); int id = what; vec2 e = vec2(1.,-1.)*(.0008+.0007*t); vec3 n = normalize(e.xyy*world(p+e.xyy)+e.yyx*world(p+e.yyx)+e.yxy*world(p+e.yxy)+e.xxx*world(p+e.xxx)+1e-9); float z = p.z+run, sun = max(dot(n,SUN),0.), shade = 1.; if (sun > 0.) { float s = .02; for (int i=0;i<20;i++) { float h = station(p+n*.012+SUN*s); shade = min(shade,h*20./s); if (h < .001) { shade = 0.; break; } s += clamp(h,.04,.4); if (p.y+SUN.y*s > .4) break; } }
        if (id == 0) {
            vec2 g = abs(n.y) > .6 ? vec2(p.x,z) : abs(n.z) > .6 ? vec2(p.x+p.y*3.,z) : vec2(p.y+5.*sign(p.x),z); float tint = plates(g,.25), h = cellHash(floor(g/.0625),.0625), wear = puff(vec3(g*2.,1.)); vec3 base = mix(vec3(.26,.28,.31),vec3(.48,.49,.51),tint)*(.6+.7*wear); float ao = clamp(station(p+n*.12)/.12,.15,1.)*mix(.35,1.,smoothstep(-1.5,.1,p.y)); c = base*(vec3(1.,.93,.82)*sun*shade*1.8+vec3(.05,.065,.1)*ao);
            // Work lights, and long strips that carry the beat down the trench.
            float block = cellHash(floor(g/.5)+3.,.5), level = tone(.05+.85*block); vec2 o = abs(fract(g/.0625)-.5); c += mix(lamp(),blue,step(.7,fract(h*19.)))*step(.9-.12*block,h)*smoothstep(.3,.15,max(o.x,o.y))*(.3+2.2*level)*power*exp(-t*.05); float strip = smoothstep(.022,.01,abs(p.y+.8))*step(.9,abs(p.x))*step(abs(n.y),.6); float wave = echo(p.z,9.,.55); c += blue*strip*(.25+2.2*wave+.8*tone(clamp(p.z*.035,0.,.9)))*power; c += base*blue*exp(-abs(p.y+.8)*3.)*step(.6,abs(p.x))*(.15+.7*wave)*power*.7;
            for (int i=0;i<3;i++) { if (i > 0 && wing < .01) break; vec3 l = seat(i)-vec3(0.,0.,.25)-p; float r = dot(l,l); c += base*blue*max(dot(n,l)/sqrt(r),0.)/(r*7.+.25)*(.5+burn)*1.2; }
        } else { vec3 m = reflect(rd,n); c = mix(vec3(.55,.56,.58),dye(.0)*.6,step(.72,fract((p.x+p.y)*14.))*.5)*(vec3(1.,.93,.82)*sun*mix(.35,1.,shade)*1.5+vec3(.22,.26,.34)+blue*pow(1.-max(dot(n,-rd),0.),3.)*.6)+sky(m)*.15; }
        c = mix(haze*(1.+2.*max(dot(rd,SUN),0.)),c,exp(-t*.045));
    }
    for (int i=0;i<3;i++) { if (i > 0 && wing < .01) break; for (int k=0;k<4;k++) { float a = .35, f = float(i); vec2 o = vec2(k%2 == 0 ? -1. : 1.,k < 2 ? -1. : 1.)*vec2(cos(a),sin(a))*.1275; o *= rot(-.28*sin(s_*.43+f*2.+1.6)); vec3 p = seat(i)+vec3(o,-.28), z = pass_(eye,rd,p,p-vec3(0.,0.,.18+.5*burn)); if (z.y < t+.05) c += (vec3(.9,.97,1.)*exp(-z.x*z.x*16000.)*(1.-z.z)*2.2+blue*exp(-z.x*z.x*2200.)*(1.-z.z)*.8)*(.6+.8*mood.x+burn); } }
    if (fire > .003) for (int k=0;k<16;k++) { float f = float(k), beat_ = time*(1.+.6*hash(f))+hash(f+3.), id = floor(beat_), go = fract(beat_); vec3 a = vec3((hash(id+f*7.)-.5)*1.5,-1.1+.9*hash(id+f*3.),26.), b = vec3((hash(id+f*11.)-.5)*1.6,-1.+1.1*hash(id+f*13.),-6.); if (k > 10) { a.xy = seat(0).xy+vec2(mod(f,2.) < 1. ? -.18 : .18,.06*(mod(f,3.)-1.)); a.z = 2.8; b = vec3(a.x*.6,a.y,40.); } vec3 v = normalize(b-a), p = mix(a,b,go), z = pass_(eye,rd,p,p+v*1.3); vec3 k_ = k > 10 ? vec3(1.,.25,.18) : mix(vec3(.25,1.,.4),dye(.35),.3); if (z.y < t && z.y > .3) c += k_*fire*(exp(-z.x*z.x*5000.)*2.8+exp(-z.x*z.x*160.)*.25); }
    // Speed lines when the burner is lit.
    if (burn > .003) { vec2 u = q-vec2(dot(vec3(0,0,1),right),dot(vec3(0,0,1),up))*1.; float a = atan(u.y,u.x), h = hash(floor(a*40.)), r = length(u); c += blue*burn*step(.55,h)*exp(-pow(fract(a*40.)-.5,2.)*26.)*smoothstep(.35,1.4,r)*smoothstep(.5,1.,fract(h*9.+r*.7-time*(2.+h*2.)))*.5; }
    c = c/(1.+.12*c); c *= 1.-.5*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class TrenchRun:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.fire = self.wing = self.burn = 0.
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
        pace = .4 + 5.2 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.fire = kit.approach(self.fire, frame.powers[0], step, 0.3)
        self.wing = kit.approach(self.wing, frame.powers[1], step, 1.2)
        self.burn = kit.approach(self.burn, frame.powers[2], step, 0.9)
        self.s += step * self.pace * (1. + 1.8 * self.burn)
        self.age += step

    def camera(self):
        s = self.age
        eye = np.array([.3 * math.sin(s * .19), -.62 + .17 * math.sin(s * .13), 0.])
        aim = np.array([.18 * math.sin(s * .19 - .7), -.68 + .1 * math.sin(s * .17), 3.])
        return kit.view_basis(eye, aim, (.2 * math.sin(s * .11), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, fire=self.fire, wing=self.wing, burn=self.burn, run=math.fmod(self.s, 256.), **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return TrenchRun(ctx, folder)
