"""A dragon as long as a river winds through the evening clouds after a burning pearl."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, flame, storm, gold_;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
float stick(vec3 p, vec3 a, vec3 b, float r0, float r1) { vec3 u = b-a, w = p-a; float h = clamp(dot(w,u)/dot(u,u),0.,1.); return length(w-u*h)-mix(r0,r1,h); }
float smin(float a, float b, float k) { float h = clamp(.5+.5*(b-a)/k,0.,1.); return mix(b,a,h)-k*h*(1.-h); }
// How close a ray passes to a segment, how far along the ray, and where on the segment.
vec3 pass_(vec3 o, vec3 d, vec3 a, vec3 b) { vec3 u = b-a, w = o-a; float du = dot(d,u), dw = dot(d,w), s = clamp((dot(u,w)-du*dw)/max(dot(u,u)-du*du,1e-5),0.,1.), t = max(dot(a+u*s-o,d),0.); return vec3(length(o+d*t-a-u*s),t,s); }
vec3 stars(vec3 d, float size) {
    vec3 c = vec3(0.); for (int k=0;k<3;k++) { float f = float(k); vec3 g = d*(38.+40.*f), i = floor(g), o = fract(g)-.5; float h = hash3(i+f*9.); if (h < .94) continue; o -= (vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.6; float r = length(o-d*dot(o,d)), big = pow(fract(h*911.),7.); c += mix(vec3(.65,.8,1.),vec3(1.,.75,.5),fract(h*47.))*exp(-r*r*(1500.-900.*big)/size)*(.3+2.2*big)*(.7+.7*tone(fract(h*7.)*.9)); } return c;
}
float grain() { return fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))); }
uniform float run;
const vec3 SUN = normalize(vec3(.55,.13,-.8));
vec2 spine(float x) { return vec2(.62*sin(x*.85-s_*.95)+.22*sin(x*1.7-s_*1.3+1.),.75*sin(x*.6-s_*.7+2.)); }
vec2 bend(float x) { return (spine(x+.02)-spine(x-.02))/.04; }
float girth(float x) { return .035+.33*smoothstep(-6.5,-1.,x)*(1.-.42*smoothstep(1.,2.9,x)); }
const float NECK = 3.;
// The head has its own frame, turned to follow the neck.
vec3 headSpace(vec3 p) { vec2 b = bend(NECK)*.6; vec3 v = p-vec3(NECK,spine(NECK)), u = normalize(vec3(1.,b)), side = normalize(cross(u,vec3(0.,1.,0.))), top = cross(side,u); return vec3(dot(v,u),dot(v,top),dot(v,side)); }
float jaw() { return .06+.05*sin(s_*.6)+.17*flame; }
int part;
float head(vec3 h) {
    float b = length(h-vec3(-.1,.05,0.)); if (b > 1.5) return b-1.3; vec3 q = vec3(h.xy,abs(h.z)); float d = length((h-vec3(.03,.03,0.))*vec3(.72,1.,1.))-.2; d = smin(d,stick(h,vec3(.15,.02,0.),vec3(.62,-.04,0.),.135,.085),.08); d = smin(d,length(q-vec3(.68,.0,.055))-.055,.05); d = smin(d,stick(q,vec3(.02,.15,.12),vec3(.27,.12,.1),.055,.035),.04); d = smin(d,stick(h,vec3(.02,-.12,0.),vec3(.58,-.16-jaw(),0.),.085,.045),.05); part = 2;
    float c = min(stick(q,vec3(-.05,.17,.09),vec3(-.4,.42,.17),.042,.027),stick(q,vec3(-.4,.42,.17),vec3(-.78,.45,.24),.027,.006)); c = min(c,stick(q,vec3(-.28,.33,.14),vec3(-.36,.55,.18),.022,.006)); if (c < d) { d = c; part = 3; }
    for (int i=0;i<4;i++) { float f = float(i); c = min(stick(q,vec3(.34+.09*f,-.07,.075-.008*f),vec3(.35+.09*f,-.14-.03*step(2.5,f),.07-.008*f),.014,.002),stick(q,vec3(.32+.08*f,-.12-jaw()*.75,.06),vec3(.33+.08*f,-.06-jaw()*.7,.06),.012,.002)); if (c < d) { d = c; part = 3; } }
    c = length(q-vec3(.2,.085,.135))-.036; if (c < d) { d = c; part = 4; }
    // Mane and beard: locks swept back by the wind.
    float a = atan(h.z,h.y), back = smoothstep(.02,-.95,h.x), lock = pow(.5+.5*sin(a*9.+sin(h.x*7.-s_*2.)*.5),.7); c = (length(h.yz)-.17-.33*back*lock+.5*smoothstep(-.55,-1.15,h.x))*.45; c = max(c,h.x+.02); if (c < d) { d = c; part = 5; }
    float t = clamp((.62-h.x)/1.7,0.,1.); vec2 w = vec2(-.05+.22*sin(t*5.-s_*1.7)*t,.1+.52*sqrt(t)+.07*sin(t*7.-s_*2.)*t); c = length(vec3((h.x-clamp(h.x,-1.08,.62)),q.yz-w))*.6-.012*(1.-.7*t); if (c < d) { d = c; part = 3; } return d;
}
float dragon(vec3 p) {
    vec3 q = vec3(p.x,p.yz-spine(p.x)); float r = length(q.yz), g = girth(p.x); if (r > 1.6 && p.x < 1.5) return (r-1.1)*.6; float d = max(r-g,p.x-NECK), a = atan(q.z,q.y); part = 0;
    // Overlapping rows of scales, a softer belly, and a row of fins along the back.
    vec2 s = vec2(p.x*9.,a*3.8197); s.x += .5*mod(floor(s.y),2.); vec2 f = fract(s)-.5; float near_ = smoothstep(.35,.0,abs(d)); d -= near_*.03*g*3.*(.5-length(vec2(f.x*.8+.25,f.y)))*smoothstep(-.75,-.4,q.y/max(g,.01)); d = max(d,p.x-NECK);
    float saw = fract(p.x*3.2), fin = max(abs(q.z)-.02*(1.-saw*.5),q.y-g-.27*smoothstep(-6.5,-3.,p.x)*(1.-saw)*smoothstep(0.,.1,saw)); fin = max(max(fin,-q.y),max(p.x-NECK+.2,-6.4-p.x)); if (fin*.6 < d) { d = fin*.6; part = 1; }
    float tail = max(length(vec2(q.z*3.,q.y))-.42*smoothstep(-8.2,-7.2,p.x)*smoothstep(-6.2,-6.9,p.x)*(.65+.35*sin(p.x*17.)),-(p.x+8.2)); tail = max(tail,p.x+6.2); if (tail*.4 < d) { d = tail*.4; part = 5; }
    for (int i=0;i<2;i++) { float x = i == 0 ? 1.35 : -2.1; vec3 v = vec3(p.x-x,q.y,abs(q.z)); if (abs(v.x) > 1.2) continue; float k = sin(s_*.9+float(i)*2.+sign(q.z))*.1; vec3 knee = vec3(-.4,-.38+k,.5), foot = vec3(-.12+k,-.78,.52); float c = smin(stick(v,vec3(0.,-.12,.18),knee,.13,.075),stick(v,knee,foot,.07,.045),.05); for (int j=0;j<3;j++) c = smin(c,stick(v,foot,foot+vec3(.2,-.06-.05*float(j == 1),(float(j)-1.)*.11),.03,.006),.03); if (c < d) { d = c; part = 0; } }
    // The body ends where the head begins.
    float body = d; int was = part; float neck = p.x > 1.4 ? head(headSpace(p)) : 1e3; if (p.x > 1.4) { int k = part; bool h = p.x > NECK+.05 || neck < body; d = h ? neck : body; part = h ? k : was; } return d*.72;
}
float haze(vec3 p) { p.x += run; float n = puff(p*vec3(.32,.45,.32))*.62+puff(p*.83+3.)*.26+puff(p*2.1+vec3(0.,s_*.05,0.))*.12; return clamp((n-.6+.2*knobs.y+.17*clamp(-1.6-p.y,-1.2,2.4))*2.7,0.,1.); }
vec3 dusk() { return mix(vec3(1.,.5,.22),dye(.07),.35); }
// Lightning: at most about one strike a second, each fading smoothly.
float strike() { float x = time*.9, i = floor(x); return storm*step(.3,hash(i))*exp(-fract(x)*4.)*smoothstep(0.,.05,fract(x)); }
float fork(vec3 d) { float i = floor(time*.9), a = atan(d.x,-d.z)-(hash(i+3.)-.5)*1.5, y = d.y, w = .16*(puff(vec3(y*13.,i*3.1,1.))-.5)+.05*(puff(vec3(y*47.,i*5.3,2.))-.5), b = a-w, c = a-w-(.32-y)*.5*(hash(i+9.)-.5)-.07*(puff(vec3(y*31.,i*7.7,5.))-.5); return exp(-abs(b)*420.)+.22*exp(-abs(b)*36.)+.6*exp(-abs(c)*520.)*step(y,.32); }
vec3 sky(vec3 d) { float k = max(dot(d,SUN),0.), h = max(d.y,0.); vec3 c = mix(mix(vec3(.75,.33,.2),dye(.08)*.6,.3),mix(vec3(.05,.08,.22),dye(.62)*.15,.3),smoothstep(-.05,.5,h)); c += dusk()*(pow(k,8.)*.35+pow(k,90.)*.6)+vec3(1.,.85,.6)*smoothstep(.9982,.9986,k)*3.; c = mix(c,vec3(.045,.06,.11)+c*.05,storm*.92); c += vec3(.7,.8,1.)*strike()*(fork(d)*2.6+.1); return c+stars(d,1.)*smoothstep(.15,.6,h); }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.65+q.x*right+q.y*up), c = sky(rd); float t = 1., g = grain(), glow = .3+1.5*knobs.w; bool hit = false;
    for (int i=0;i<80;i++) { vec3 p = eye+rd*t; float d = dragon(p); if (d < .0012*t) { hit = true; break; } t += d; if (t > 18.) break; } if (!hit) t = 1e3;
    vec3 pearl = vec3(4.9+.2*sin(s_*.4),spine(4.6)*.6+vec2(.1*sin(s_*.9),0.)), mouth; { vec2 b = bend(NECK)*.6; mouth = vec3(NECK,spine(NECK))+normalize(vec3(1.,b))*.6; }
    float bolt = strike()*1.6; vec3 white = vec3(.7,.8,1.);
    if (hit) {
        vec3 p = eye+rd*t; dragon(p); int id = part; vec2 e = vec2(1.,-1.)*(.001+.0005*t); vec3 n = normalize(e.xyy*dragon(p+e.xyy)+e.yyx*dragon(p+e.yyx)+e.yxy*dragon(p+e.yxy)+e.xxx*dragon(p+e.xxx)+1e-9), m = reflect(rd,n), k = vec3(p.x,p.yz-spine(p.x)); float g2 = girth(p.x), belly = smoothstep(-.35,-.7,k.y/max(g2,.02)), rim = pow(1.-max(dot(n,-rd),0.),3.); vec3 jade = mix(vec3(.02,.24,.2),dye(.42+.03*p.x)*.45,.4), gold = vec3(.95,.62,.2);
        vec3 base = id == 0 ? mix(jade*(.55+.8*puff(p*vec3(2.,5.,5.))),vec3(.72,.55,.3),belly) : id == 1 ? mix(vec3(.75,.16,.05),dye(.02),.3) : id == 2 ? jade*1.15 : id == 3 ? vec3(.82,.75,.6) : id == 5 ? mix(vec3(.85,.3,.08),dye(.05),.3)*(.5+.8*puff(p*vec3(3.,16.,16.))) : vec3(.1); if (gold_ > .001 && id != 4) base = mix(base,gold*(id == 5 || id == 1 ? .75 : 1.),gold_*.92);
        float sun = max(dot(n,SUN),0.), dim = 1.-.85*storm; vec3 fill = mix(vec3(.2,.25,.42),vec3(.5,.28,.2),.5-.5*n.y); c = base*(vec3(1.,.72,.45)*sun*2.3*dim+fill*(1.-.5*storm)+white*bolt*max(n.y+.3,0.)); c += (sky(m)*.8+dusk()*.1)*mix(base*1.2,vec3(.5),.25)*(.12+rim)*(1.+2.4*gold_)*step(float(id),3.5)+dusk()*rim*.5*dim;
        // Light runs from head to tail between the scales, one pitch for each stretch of the body.
        if (id < 2) { float a = atan(k.z,k.y); vec2 s = vec2(p.x*9.,a*3.8197); s.x += .5*mod(floor(s.y),2.); vec2 f = fract(s)-.5; float edge = smoothstep(.33,.55,length(vec2(f.x*.8+.25,f.y))), pitch = fract((NECK-p.x)*.1), level = tone(.04+.85*pitch); c += dye(.35+.06*p.x)*edge*(1.-belly)*(1.-.75*gold_)*(.04+.9*level*level+.5*echo(NECK-p.x,9.,.7))*glow; }
        if (id == 4) c = mix(vec3(1.,.75,.25),dye(.12),.3)*(1.6+1.5*mood.z); vec3 l = pearl-p; float r = dot(l,l); c += base*dusk()*max(dot(n,l)/sqrt(r),0.)*2.4/(1.+r)*(.6+mood.x); l = mouth+vec3(1.,0.,0.)-p; r = dot(l,l); c += base*vec3(1.,.4,.1)*flame*max(dot(n,l)/sqrt(r)*.7+.3,0.)*7./(.6+r);
    }
    // Clouds, lit from the side by the low sun.
    float clear_ = 1., s = .4+g*.36; vec3 sum = vec3(0.); for (int i=0;i<48;i++) { vec3 p = eye+rd*s; if (s > min(t,34.) || clear_ < .03) break; float w = .32+s*.034; if (p.y < 3.) { float d = haze(p)*smoothstep(.4,2.6,s); if (d > .01) { float lit = clamp(.55+1.5*(d-haze(p+SUN*.6)),0.,1.3), a = 1.-exp(-d*w*.62); vec3 k = mix(mix(mix(vec3(.21,.17,.3),dye(.72)*.3,.25),vec3(1.05,.62,.42),lit*.8),vec3(.09,.12,.2)*(.4+lit),storm*.88); k += dusk()*pow(max(dot(rd,SUN),0.),6.)*.5*(1.-storm)*(1.-d*.6); float i_ = floor(time*.9); vec3 o = vec3(9.*(hash(i_+3.)-.5)*1.5,-1.,-7.); k += white*bolt*(.25+4./(1.+.16*dot(p-o,p-o))); vec3 v = p-pearl; k += dusk()*(.35+mood.x)/(1.+dot(v,v)*2.); k += vec3(1.,.4,.12)*flame*1.4/(1.+dot(p-mouth-vec3(1.4,0.,0.),p-mouth-vec3(1.4,0.,0.))); k += dye(.35+.06*p.x)*tone(clamp(fract((NECK-p.x)*.1),0.,1.)*.85+.04)*.14*glow/(1.+dot(p.yz-spine(p.x),p.yz-spine(p.x))*3.); sum += clear_*a*k; clear_ *= 1.-a; } } s += w; } c = mix(sky(rd),c,hit ? exp(-t*.012) : 1.)*clear_+sum;
    { vec3 v = pearl-eye; float z = dot(v,rd), r = length(v-rd*z); if (z < t) { vec3 k = dusk(); c += (vec3(1.,.95,.85)*smoothstep(.15,.11,r)*1.7+k*exp(-r*7.)*(.9+1.1*mood.x)+k*.02/(r*r+.05)); vec2 o = vec2(dot(rd*z-v,right),dot(rd*z-v,up)); float a = atan(o.y,o.x); c += k*exp(-pow((r-.16-.13*puff(vec3(a*4.,s_*1.5,1.)))*13.,2.))*.8; } }
    if (flame > .003) { vec2 b = bend(NECK)*.6; vec3 u = normalize(vec3(1.,b)), end = mouth+u*4.6; vec3 z = pass_(eye,rd,mouth,end); if (z.y < t+.4) { float near_ = max(z.y-.9,0.); vec3 k = vec3(0.); for (int i=0;i<14;i++) { vec3 p = eye+rd*(near_+(float(i)+g)*.13); vec3 v = p-mouth; float x = dot(v,u), r = length(v-u*x); if (x < 0. || x > 4.6) continue; float n = puff(vec3(x*2.2-time*7.,(v-u*x).yz*4.))*.6+puff(vec3(x*5.-time*11.,(v-u*x).yz*9.))*.4, w = .05+.2*x; float d = smoothstep(w,w*.2,r+w*(n-.4)*1.3)*smoothstep(4.6,2.,x); k += mix(vec3(1.,.25,.04),vec3(1.,.85,.5),d*smoothstep(2.6,.0,x))*d; } c += k*flame*.75; } }
    c = c/(1.+.13*c); c *= 1.-.45*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class CloudDragon:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.flame = self.storm = self.gold_ = 0.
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
        pace = .5 + 3. * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.flame = kit.approach(self.flame, frame.powers[0], step, 0.8)
        self.storm = kit.approach(self.storm, frame.powers[1], step, 1.6)
        self.gold_ = kit.approach(self.gold_, frame.powers[2], step, 1.5)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        s = self.age
        turn, far = .1 + .62 * math.sin(s * .057), 6.3 + .8 * math.sin(s * .041)
        eye = np.array([far * math.sin(turn) + .6, .75 + .7 * math.sin(s * .049), far * math.cos(turn)])
        return kit.view_basis(eye, (.9 + .5 * math.sin(s * .037), .05 + .12 * math.sin(s * .053), 0.), (.06 * math.sin(s * .043), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, flame=self.flame, storm=self.storm, gold_=self.gold_, run=math.fmod(self.s, 800.), **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return CloudDragon(ctx, folder)
