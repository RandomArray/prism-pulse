"""A horseshoe of waterfalls thunders into a green gorge, and sunlight breaks into rainbows in the spray."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, rainbow, freeze, moon;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
vec3 stars(vec3 d, float size) {
    vec3 c = vec3(0.); for (int k=0;k<3;k++) { float f = float(k); vec3 g = d*(38.+40.*f), i = floor(g), o = fract(g)-.5; float h = hash3(i+f*9.); if (h < .94) continue; o -= (vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.6; float r = length(o-d*dot(o,d)), big = pow(fract(h*911.),7.); c += mix(vec3(.65,.8,1.),vec3(1.,.75,.5),fract(h*47.))*exp(-r*r*(1500.-900.*big)/size)*(.3+2.2*big)*(.7+.7*tone(fract(h*7.)*.9)); } return c;
}
uniform float run_;
const float R = 11., LIP = 4.6, POOL = -3.4; const vec3 SUN = normalize(vec3(.42,.5,.8));
float day() { return 1.-.9*moon; }
vec3 sunlight() { return mix(vec3(1.02,.88,.7),vec3(.32,.42,.64),moon)*(.6+.8*knobs.w); }
// How much water comes over the lip at each point of the horseshoe.
float flood(float a) { float x = a*R; return smoothstep(.4,.52,puff(vec3(x*.55,3.,1.))*.7+puff(vec3(x*1.7,8.,2.))*.3); }
float lip(float a) { return LIP+.5*(puff(vec3(a*R*.6,1.,5.))-.5)*2.; }
float rock(vec3 p, float a) { float y = p.y; vec3 q = vec3(a*R,y,2.); float beds = puff(vec3(a*3.,y*2.1,7.)); return (puff(q*.55)-.5)*2.6+(puff(q*1.5+4.)-.5)*1.1+(beds-.5)*.7+(puff(q*4.1)-.5)*.32; }
float map(vec3 p) { float r = length(p.xz), a = atan(p.x,-p.z), w = flood(a), y = p.y, top = lip(a); float face = R+rock(p,a)*(1.-.72*w)+.35*w*0.-w*(.55+.05*(top-y)); float slope = max(POOL+1.6-y,0.); face -= slope*slope*.35*(1.-w); float wood = top+(1.-w)*(.5+1.1*puff(vec3(p.xz*2.6,1.))*puff(vec3(p.xz*6.,4.))*2.)*smoothstep(0.,.8,r-face+.3)-.2*w; return max(face-r,y-wood)*.55; }
float walk(vec3 o, vec3 d) { float A = dot(d.xz,d.xz), B = dot(o.xz,d.xz), k = R-2.9, D = B*B-A*(dot(o.xz,o.xz)-k*k), t = max(D > 0. ? (-B+sqrt(D))/max(A,1e-4) : 0.,0.); for (int i=0;i<64;i++) { float g = map(o+d*t); if (g < .0025*t*.4) return t; t += g; if (t > 34.) break; } return 1e3; }
vec3 sky(vec3 d) { float y = max(d.y,0.); vec3 c = mix(vec3(.6,.72,.8),mix(vec3(.13,.32,.62),dye(.58)*.6,.2),smoothstep(0.,.65,y)); float k = cloud(vec3(d.xz/(y+.25)*1.7,s_*.02)); c = mix(c,vec3(1.,.97,.92),smoothstep(.48,.7,k)*.8); vec3 n = vec3(.012,.02,.045)+stars(d,1.4)*1.3+vec3(.05,.07,.12)*smoothstep(.5,.7,k); return mix(c*.95,n,moon); }
vec3 bow(vec3 d) { float a = degrees(acos(clamp(dot(d,-SUN),-1.,1.))); vec3 c = vec3(0.); for (int i=0;i<2;i++) { float x = i == 0 ? (a-40.3)/2.3 : (54.-a)/3.4; vec3 k = exp(-pow((vec3(x)-vec3(.82,.5,.18))*3.6,vec3(2.))); c += k*(i == 0 ? 1. : .42*rainbow); } c += vec3(.12)*smoothstep(41.,34.,a); return c; }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.35+q.x*right+q.y*up), c;
    float t = walk(eye,rd), pool = rd.y < 0. ? (POOL-eye.y)/rd.y : 1e3; vec3 sun = sunlight(), air = mix(vec3(.5,.62,.72),vec3(.05,.08,.15),moon);
    if (pool < t) { vec3 p = eye+rd*pool; float r = length(p.xz); vec2 w = p.xz; float swirl = puff(vec3(w*.9+vec2(0.,run_*.5),run_*.12)), chop = puff(vec3(w*3.+vec2(0.,run_*1.1),run_*.3)); vec3 n = normalize(vec3((swirl-.5)*.5+(chop-.5)*.3,1.,(puff(vec3(w*2.7+9.,run_*.25))-.5)*.5)), m = reflect(rd,n); float foam = smoothstep(.42,.95,puff(vec3(w*3.6+swirl*2.5,run_*.3))*.5+puff(vec3(w*9.+chop,run_*.6))*.35+smoothstep(R-8.,R-1.,r)*.6); vec3 deep = mix(vec3(.03,.16,.15),dye(.45)*.14,.25); c = deep*sun*.8+mix(vec3(.55,.66,.7),vec3(.05,.08,.13),moon)*(.06+.94*pow(1.-max(dot(n,-rd),0.),5.))*.8+sun*pow(max(dot(reflect(rd,n),SUN),0.),60.)*.5; c = mix(c,vec3(.88,.94,.96)*sun*.62,foam*.85); c = mix(c,mix(vec3(.42,.68,.8),vec3(.92,.96,1.),smoothstep(.42,.62,swirl*.6+chop*.4))*(sun*.55+air*.25),freeze*.92); t = pool; }
    else if (t > 900.) c = sky(rd);
    else {
        vec3 p = eye+rd*t; vec2 e = vec2(1.,-1.)*.02; vec3 n = normalize(e.xyy*map(p+e.xyy)+e.yyx*map(p+e.yyx)+e.yxy*map(p+e.yxy)+e.xxx*map(p+e.xxx)); float a = atan(p.x,-p.z), w = flood(a), y = p.y, top = lip(a), x = a*R, drop_ = max(top-y,0.), sh = .55+.45*smoothstep(-.1,.4,dot(normalize(vec3(p.x,0.,p.z)),-normalize(vec3(SUN.x,0.,SUN.z)))+.6);
        float bands = puff(vec3(x*.8,y*3.1,4.)); vec3 stone = mix(vec3(.13,.11,.09),vec3(.33,.27,.2),bands)*(.55+.7*puff(p*5.)); float moss = smoothstep(.45,.66,puff(p*1.3+2.)*.6+n.y*.35+.2); stone = mix(stone,mix(vec3(.07,.16,.035),vec3(.17,.28,.06),puff(p*7.)),moss); float crown = smoothstep(-.12,.1,y-top)*(1.-w); stone = mix(stone,mix(vec3(.03,.09,.025),vec3(.12,.21,.05),puff(p*6.)),crown); stone *= 1.-.45*smoothstep(.25,.7,w)*(1.-crown);
        float lit = max(dot(n,SUN),0.)*sh; c = stone*(sun*lit*1.7+air*.38*(.6+.4*n.y));
        // Falling water: each clump keeps its place in the stream while it speeds up.
        float fell = sqrt(drop_)*1.25, go = run_*2.1-fell*2.6, wob = .25*puff(vec3(x*1.2,go*.6,2.)); float s1 = puff(vec3((x+wob)*2.6,go*1.4,1.)), s2 = puff(vec3((x+wob)*7.,go*2.7,4.)), s3 = puff(vec3(x*17.,go*4.6,8.)); float strand = s1*.45+s2*.35+s3*.2, white = smoothstep(.3,.68,strand+.12*smoothstep(0.,4.,drop_)); float cover = smoothstep(.28,.62,w+.6*(strand-.5))*smoothstep(-.25,-.02,top-y+.15);
        vec3 glassy = mix(vec3(.1,.34,.33),dye(.47)*.3,.25), water = mix(glassy,vec3(.93,.97,1.),white*smoothstep(-.1,1.1,drop_)*.95+.04); float band = tone(fract(a*.32+.5)*.85); vec3 wl = water*(sun*(.35+.6*max(dot(n,SUN),0.)*sh)*1.15+air*.42); wl += mix(vec3(.3,.8,1.),dye(.55+.3*sin(a*2.)),.55)*band*(.1+.55*moon)*(.3+strand)*(.5+knobs.w); vec3 ice = mix(vec3(.3,.58,.75),vec3(.9,.97,1.),smoothstep(.35,.65,puff(vec3(x*4.5,y*.7,3.))*.7+puff(vec3(x*13.,y*1.6,3.))*.3))*(sun*(.35+.75*max(dot(n,SUN),0.))+air*.4)+sun*pow(max(dot(reflect(rd,n),SUN),0.),30.)*.6; wl = mix(wl,ice,freeze); c = mix(c,wl,cover); if (freeze > .01) c = mix(c,vec3(.85,.92,1.)*(sun*lit+air*.5),freeze*smoothstep(.15,.6,n.y+.4*puff(p*3.)-.2)*(1.-cover));
    }
    // Spray boils up from the foot of the falls and drifts through the gorge.
    float far = min(t,26.), T = 1., g = fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))); vec3 fogc = vec3(0.); float bowed = 0.; for (int i=0;i<14;i++) { float s = far*(float(i)+g)/14.; vec3 p = eye+rd*s; float r = length(p.xz), h = p.y-POOL, near = smoothstep(3.5,R-1.2,r), k = puff(p*.62+vec3(0.,-run_*.22,run_*.05))*.65+puff(p*1.7+vec3(0.,-run_*.5,0.))*.35; float rho = (exp(-h*.62)*(.2+4.2*near*near)+.07*near)*smoothstep(.28,.72,k+.12*near)*(.14+.75*knobs.y)*(1.-.75*freeze)*(1.+.35*mood.x); float da = 1.-exp(-rho*far/14.*.85); fogc += T*da*(sun*(.52+.3*smoothstep(0.,5.,h))+air*.35); bowed += T*da; T *= 1.-da; }
    c = c*T+fogc; c += bow(rd)*(.05+.75*rainbow+.12*moon)*(bowed*.8+.12)*mix(1.,.35,moon)*(.4+knobs.w)*smoothstep(3.,9.,t)*(1.-.8*freeze); c = mix(c,air*(.8+.2*day()),1.-exp(-max(t < 900. ? t-9. : 0.,0.)*.018));
    c *= mix(1.,1.15,moon);
    c = c/(1.+.12*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class GreatFalls:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.rainbow = self.freeze = self.moon = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
            self.fog = kit.noise_volume(self.gl)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.age = frame.seed, frame.seed * 60., frame.seed * 90.
        step = self.ears.hear(frame)
        pace = .8 + .7 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.rainbow = kit.approach(self.rainbow, frame.powers[0], step, 1.6)
        self.freeze = kit.approach(self.freeze, frame.powers[1], step, 2.4)
        self.moon = kit.approach(self.moon, frame.powers[2], step, 2.6)
        self.s += step * self.pace * (1. - self.freeze) ** 2
        self.age += step

    def camera(self):
        s = self.age
        eye = np.array([2.2 * math.sin(s * .047), .4 + .9 * math.sin(s * .039), 5.2 + 1.1 * math.sin(s * .031)])
        aim = np.array([-2.6 * math.sin(s * .047 + .6), .55 + .35 * math.sin(s * .043), -8.])
        return kit.view_basis(eye, aim, (.02 * math.sin(s * .037), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, rainbow=self.rainbow, freeze=self.freeze, moon=self.moon, run_=self.s, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return GreatFalls(ctx, folder)
