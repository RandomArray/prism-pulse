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
vec3 seat(int i) { float f = float(i), out_ = i == 0 ? 0. : 1.-wing; vec3 p = i == 0 ? vec3(.22*sin(s_*.43),-.8+.09*sin(s_*.31),1.22+.12*sin(s_*.21)) : vec3((i == 1 ? -.52 : .5)+.1*sin(s_*.5+f*2.),-.62+.12*sin(s_*.37+f*3.),(i == 1 ? 2.5 : 3.1)+.2*sin(s_*.27+f)); return p+vec3(0.,1.6*out_*out_,-5.*out_); }
// A fighter with four wings spread in an X. Built nose first along z, at a length of about half a unit.
const float SIZE = 1.7, SPREAD = .3;
float bank(int i) { float f = float(i); return .34*sin(s_*.43+f*2.+1.6); }
int part;
float fighter(vec3 p, int i) {
    p = (p-seat(i))/SIZE; p.xy *= rot(bank(i)); float b = length(p-vec3(0.,0.,.04)); if (b > .42) return (b-.36)*SIZE;
    vec3 q = vec3(abs(p.x),p.y,p.z); float k = smoothstep(-.1,.33,p.z), wide = mix(.031,.0085,k), high = mix(.027,.008,k);
    // Eight-sided fuselage, a long nose, the canopy, a small dome behind it and the engine deck.
    vec2 h = vec2(q.x/wide,abs(p.y+.004*k)/high); float d = max((max(max(h.x,h.y),(h.x+h.y)*.72)-1.)*high*.9,abs(p.z-.09)-.24); part = 0;
    float c = max(length(vec3(q.x*1.25,p.y-.017,(p.z-.045)*.34))-.0185,.012-p.y); if (c < d) { d = c; part = 1; } c = length(p-vec3(0.,.027,-.045))-.0115; if (c < d) { d = c; part = 2; }
    c = box(p-vec3(0.,0.,-.115),vec3(.037,.021,.04))-.004; if (c < d) { d = c; part = 0; }
    vec3 w = vec3(q.x,abs(p.y),p.z); w.xy *= rot(SPREAD); float chord = mix(.062,.04,clamp(w.x/.23,0.,1.)); c = max(max(abs(w.y)-.0042+.0025*step(.44,abs(fract(w.x*22.)-.5)),abs(w.z+.075)-chord),max(w.x-.225,.02-w.x)); if (c < d) { d = c; part = 3; }
    vec3 e = w-vec3(.066,.012,-.085); float r = length(e.xy); c = max(r-.0215-.003*step(.035,e.z)+.003*step(.4,abs(fract(e.z*32.)-.5)),abs(e.z)-.078); c = max(c,-max(r-.0155,.05-abs(e.z))); if (c < d) { d = c; part = 4; }
    vec3 g = w-vec3(.227,0.,-.01); r = length(g.xy); c = min(max(r-.0072,abs(g.z+.07)-.045),max(r-.0032,abs(g.z-.03)-.14)); c = min(c,max(r-.0075,abs(g.z-.15)-.004)); if (c < d) { d = c; part = 5; } return d*SIZE*.85;
}
vec3 inside(vec3 p, int i) { p = (p-seat(i))/SIZE; p.xy *= rot(bank(i)); return p; }
int what;
int ship_, piece;
float world(vec3 p) { float d = station(p)*.72; what = 0; for (int i=0;i<3;i++) { if (i > 0 && wing < .003) break; float f = fighter(p,i); if (f < d) { d = f; what = 1; ship_ = i; piece = part; } } return d; }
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
        } else {
            // Worn white paint with squadron stripes, dark metal, glass, and light from the engines and the strips.
            vec3 m = reflect(rd,n), v = inside(p,ship_), w = vec3(abs(v.x),abs(v.y),v.z); w.xy *= rot(SPREAD); int pc = piece; float f = pow(1.-max(dot(n,-rd),0.),4.), wear = puff(v*70.)*.5+puff(v*190.)*.5; vec3 mark = mix(vec3(.72,.09,.05),dye(float(ship_)*.33),.3), base = vec3(.68,.68,.66)*(.72+.45*wear), own = vec3(0.); float gloss = .25;
            if (pc == 0) { if (abs(v.x) > .016 && v.z > .03 && v.z < .2) base = mix(base,mark,.85); base *= 1.-.5*step(.45,abs(fract(v.z*21.)-.5)); if (v.z < -.15) { base = vec3(.1); vec2 o = abs(fract(v.xy*vec2(70.,90.))-.5); base = vec3(.17,.175,.19)*(.45+.75*step(max(o.x,o.y),.4)); own += lamp()*smoothstep(.0035,.002,length(vec2(abs(v.x)-.026,v.y)))*1.5; } }
            else if (pc == 1) { base = vec3(.02,.03,.045); gloss = 1.6; if (abs(fract(v.z*17.)-.5) > .44 || abs(v.x) < .0016) { base = vec3(.45); gloss = .2; } own += lamp()*.035; }
            else if (pc == 2) base = mix(vec3(.75),blue*.6,step(.5,fract(v.z*90.)));
            else if (pc == 3) { if (w.x > .125 && w.x < .175) base = mix(base,mark,.9); if (w.x > .185 && w.x < .192) base = mix(base,mark,.9); base *= 1.-.45*max(step(.46,abs(fract(w.x*22.)-.5)),step(.46,abs(fract(v.z*24.)-.5))); }
            else if (pc == 4) { base = vec3(.34,.35,.38)*(.6+.6*wear); if (w.z > -.03) base = mix(base,mark,.75); if (w.z < -.13) { own += (blue*1.2+vec3(.5))*(.75+.7*mood.x+1.6*burn)*(.45+.55*step(.0075,length(w.xy-vec2(.066,.012))))*smoothstep(.016,.013,length(w.xy-vec2(.066,.012))); base = vec3(.06); } gloss = .7; }
            else { base = vec3(.27,.28,.3); gloss = .6; own += vec3(1.,.25,.15)*fire*step(.13,w.z)*.8; }
            float top = .5+.5*n.y; c = base*(vec3(1.,.93,.82)*sun*mix(.45,1.,shade)*2.+vec3(.34,.38,.48)*(.4+.95*top+.5*max(-n.z,0.))+blue*(abs(n.x)*.34+max(-n.z,0.)*.3)*power*(.7+.5*mood.x))+own; c += (sky(m)*.5+blue*.35*exp(-pow(m.y*5.,2.))*power+vec3(1.,.93,.82)*pow(max(dot(m,SUN),0.),40.)*1.5)*(.05+f)*gloss*1.6+vec3(.25,.33,.45)*f*.5;
        }
        c = mix(haze*(1.+2.*max(dot(rd,SUN),0.)),c,exp(-t*.045));
    }
    for (int i=0;i<3;i++) { if (i > 0 && wing < .01) break; for (int k=0;k<4;k++) { vec2 o = vec2(.066*cos(SPREAD)-.012*sin(SPREAD),.066*sin(SPREAD)+.012*cos(SPREAD))*vec2(k%2 == 0 ? -1. : 1.,k < 2 ? -1. : 1.)*SIZE; o *= rot(-bank(i)); vec3 p = seat(i)+vec3(o,-.168*SIZE), z = pass_(eye,rd,p,p-vec3(0.,0.,.14+.55*burn)); if (z.y < t+.05) c += (vec3(.9,.97,1.)*exp(-z.x*z.x*7000.)*(1.-z.z)*(1.-z.z)*.7+blue*exp(-z.x*z.x*900.)*(1.-z.z)*.2)*(.6+.8*mood.x+burn); } }
    if (fire > .003) for (int k=0;k<16;k++) { float f = float(k), beat_ = time*(1.+.6*hash(f))+hash(f+3.), id = floor(beat_), go = fract(beat_); vec3 a = vec3((hash(id+f*7.)-.5)*1.5,-1.1+.9*hash(id+f*3.),26.), b = vec3((hash(id+f*11.)-.5)*1.6,-1.+1.1*hash(id+f*13.),-6.); if (k > 10) { a.xy = seat(0).xy+vec2(mod(f,2.) < 1. ? -.37 : .37,.11*sign(mod(f,3.)-1.)); a.z = 2.2; b = vec3(a.x*.6,a.y,40.); } vec3 v = normalize(b-a), p = mix(a,b,go), z = pass_(eye,rd,p,p+v*1.3); vec3 k_ = k > 10 ? vec3(1.,.25,.18) : mix(vec3(.25,1.,.4),dye(.35),.3); if (z.y < t && z.y > .3) c += k_*fire*(exp(-z.x*z.x*5000.)*2.8+exp(-z.x*z.x*160.)*.25); }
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
        eye = np.array([.3 * math.sin(s * .19), -.52 + .1 * math.sin(s * .13), 0.])
        aim = np.array([.18 * math.sin(s * .19 - .7), -.76 + .07 * math.sin(s * .17), 3.])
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
