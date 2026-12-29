"""A floating fortress whose every tower grows four smaller towers, which grow four more."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, lights, molten, unfold;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
vec3 stars(vec3 d, float size) {
    vec3 c = vec3(0.); for (int k=0;k<3;k++) { float f = float(k); vec3 g = d*(38.+40.*f), i = floor(g), o = fract(g)-.5; float h = hash3(i+f*9.); if (h < .94) continue; o -= (vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.6; float r = length(o-d*dot(o,d)), big = pow(fract(h*911.),7.); c += mix(vec3(.65,.8,1.),vec3(1.,.75,.5),fract(h*47.))*exp(-r*r*(1500.-900.*big)/size)*(.3+2.2*big)*(.7+.7*tone(fract(h*7.)*.9)); } return c;
}
uniform float form, twist;
const vec3 SUN = normalize(vec3(.62,.3,.5));
const vec4 ISLE[4] = vec4[4](vec4(0.,0.,0.,1.),vec4(-5.6,-.9,-4.2,.5),vec4(5.2,1.5,-6.,.42),vec4(1.2,-2.2,-9.5,.6));
int part, level_, isle_;
// One tower: a tapering shaft with ledges and a pointed roof. Then fold to its corners, shrink, and build again.
float towers(vec3 p) {
    float k = 1., d = 1e3, c; for (int i=0;i<6;i++) {
        float a = max(abs(p.x),abs(p.z)), b = min(abs(p.x),abs(p.z)), y = p.y, w = .43-.05*y, r = max(a,(a+b)*.74); c = max(r-w,max(-1.2-y,y-1.7)); c = max(c,-max(max(b-.1,abs(mod(y,.62)-.31)-.17+.6*b*b),w-.035-a)); if (c/k < d) { d = c/k; part = 0; level_ = i; }
        c = max(r-w-.05,abs(mod(y+.31,.62)-.31)-.025); c = max(c,max(-y,y-1.75)); if (c/k < d) { d = c/k; part = 3; level_ = i; } c = max(max(r-.44,abs(y-1.74)-.07),.3-r); c = max(c,-max(abs(fract((p.x+p.z)*5.)-.5)-.22,1.755-y)); if (c/k < d) { d = c/k; part = 0; level_ = i; }
        c = max((r+.25*(y-3.25))*.95,1.68-y); if (c/k < d) { d = c/k; part = 1; level_ = i; } c = max(length(p.xz)-.018,abs(y-3.35)-.22); c = min(c,length(p-vec3(0.,3.3,0.))-.05); if (c/k < d) { d = c/k; part = 3; level_ = i; }
        p.xz = abs(p.xz)-(i == 0 ? .8 : .6); p.y -= (i == 1 ? .75 : i == 3 ? .5 : -.12)+twist*1.1; p.xz *= rot(.7854*float(i%2)+twist*(1.+float(i)*.6)); p *= form; k *= form;
    } return d;
}
float island(vec3 p) {
    float r = length(p.xz); if (length(p-vec3(0.,.3,0.)) > 4.3) return length(p-vec3(0.,.3,0.))-3.9; float d = max(towers(p),-.3-p.y)*.8, a = atan(p.z,p.x), c; float under = clamp(-p.y/2.9,0.,1.); c = max((r-2.05*pow(1.-under,.75)-.55*(puff(p*vec3(2.1,.9,2.1))-.5)*smoothstep(0.,.5,-p.y)*(1.-under)-.12*puff(p*7.)*(1.-under)+max(-p.y-2.75,0.))*.55,p.y+.02+.05*puff(p*3.)); if (c < d) { d = c; part = 2; }
    c = max(abs(r-1.93)-.05,abs(p.y-.1)-.2-.05*step(.5,fract(a*13.))); if (c*.9 < d) { d = c*.9; part = 0; level_ = 1; } float s = abs(mod(a,.7854)-.3927)*r; c = max(length(vec2(s,r-1.93))-.13,abs(p.y-.2)-.42); c = min(c,max(length(vec2(s,r-1.93))-.19+.42*(p.y-.62),.6-p.y)*.9); if (c < d) { d = c; part = p.y > .6 ? 1 : 0; level_ = 2; } return d;
}
vec3 local(vec3 p, int i) { p -= ISLE[i].xyz+vec3(0.,.1*sin(s_*.3+float(i)*2.),0.); p /= ISLE[i].w; p.xz *= rot(float(i)*.9); return p; }
float world(vec3 p) { float d = 1e3; int a = 0, b = 0, c = 0; for (int i=0;i<4;i++) { float k = island(local(p,i))*ISLE[i].w; if (k < d) { d = k; a = part; b = level_; c = i; } } part = a; level_ = b; isle_ = c; return d; }
vec3 warm() { return mix(vec3(1.,.72,.42),dye(.08),.25); }
vec3 sky(vec3 d) { float k = max(dot(d,SUN),0.), h = d.y; vec3 c = mix(mix(vec3(.72,.5,.44),dye(.9)*.6,.2),mix(vec3(.08,.16,.4),dye(.62)*.3,.25),smoothstep(-.15,.6,h)); c += warm()*(pow(k,6.)*.35+pow(k,80.)*.6)+vec3(1.,.9,.75)*smoothstep(.9988,.9991,k)*3.; c *= 1.-.72*lights; c += stars(d,1.)*smoothstep(.15,.6,h)*(.3+lights); vec2 w = d.xz/(max(h,0.)+.2); return mix(c,warm()*(.8-.55*lights),smoothstep(.52,.8,cloud(vec3(w*.55+s_*.01,3.)))*.4*smoothstep(.0,.15,h)); }
vec3 deck(vec3 d, vec3 c) { float z = (-4.6-eye.y)/d.y; if (d.y > -.005 || z < 0.) return c; vec2 p = eye.xz+d.xz*z+s_*.35; float n = cloud(vec3(p*.16,s_*.012)), m = cloud(vec3(p*.16+SUN.xz*.35,s_*.012)); vec3 k = mix(vec3(.3,.27,.42),vec3(1.05,.8,.64),clamp(.5+(n-m)*4.+(n-.5)*1.6,0.,1.))*(1.-.75*lights); return mix(c,mix(c,k,exp(-z*.016)),smoothstep(0.,.05,-d.y)); }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.4+q.x*right+q.y*up), c = deck(rd,sky(rd)); float power = .4+1.3*knobs.w, t = .5, steps = 0.; bool hit = false; for (int i=0;i<105;i++) { vec3 p = eye+rd*t; float d = world(p); if (d < .0008*t) { hit = true; break; } t += d; steps += 1.; if (t > 26.) break; }
    vec3 fire = mix(vec3(1.,.36,.08),dye(.03),.2);
    if (hit) {
        vec3 p = eye+rd*t; world(p); int id = part, lev = level_, is = isle_; vec2 e = vec2(1.,-1.)*(.0006+.0005*t); vec3 n = normalize(e.xyy*world(p+e.xyy)+e.yyx*world(p+e.yyx)+e.yxy*world(p+e.yxy)+e.xxx*world(p+e.xxx)+1e-9), m = reflect(rd,n), v = local(p,is); float ao = clamp(world(p+n*.1)/.1,.2,1.)*.65+.35, lit = max(dot(n,SUN),0.), shade = 1.; if (lit > 0.) { float s = .02; for (int i=0;i<18;i++) { float h = world(p+n*.008+SUN*s); shade = min(shade,h*14./s); if (h < .001) { shade = 0.; break; } s += clamp(h,.02,.4); if (s > 5.) break; } }
        float day = 1.-.8*lights, pitch = clamp(.08+.14*float(lev)+.06*v.y,0.,.95), level = tone(pitch); vec3 stone = vec3(.78,.7,.6)*(.6+.55*cloud(v*3.)); vec2 b = vec2(atan(v.z,v.x)*14.,v.y*26.); b.x += .5*mod(floor(b.y),2.); stone *= .88+.2*hash2(floor(b)); vec3 base = id == 0 ? stone : id == 1 ? mix(vec3(.1,.24,.38),dye(.55+.06*float(lev))*.55,.5)*(.7+.4*step(.25,fract(v.y*30.))) : id == 3 ? mix(vec3(1.,.7,.28),dye(.1),.2) : mix(vec3(.36,.29,.27),vec3(.52,.42,.36),puff(v*vec3(2.,9.,2.)))*(.55+.7*puff(v*6.)); if (id == 2 && n.y > .5) base = mix(vec3(.14,.26,.08),vec3(.27,.3,.1),puff(v*9.));
        vec3 amb = mix(vec3(.4,.29,.3),vec3(.4,.52,.8),.5+.5*n.y)*ao*.85*day+.02; c = base*(vec3(1.,.8,.56)*lit*shade*1.65*power*day+amb); if (id == 3 || id == 1) c += base*sky(m)*ao*(id == 3 ? .7 : .25)+warm()*pow(max(dot(m,SUN),0.),30.)*shade*day*.8;
        // Windows, with one pitch for each size of tower.
        if (id == 0) { vec3 w = v*vec3(15.,13.,15.)*(1.+.35*float(lev)), i3 = floor(w), o = abs(fract(w)-.5); float h = hash3(i3), x = abs(n.x) > abs(n.z) ? o.z : o.x, on = step(.72-.4*lights,h)*smoothstep(.24,.17,x)*smoothstep(.36,.29,o.y)*step(abs(n.y),.5)*step(.05,v.y); c += mix(vec3(1.,.68,.3),dye(.1+.5*fract(h*7.)),.25)*on*(.25+1.5*level+lights*(.7+1.8*tone(fract(h*13.)*.9)))*(1.-.6*lit*shade*day); } if (id == 1 || id == 3) c += dye(.4+.09*float(lev))*(.04+.7*level*level+.8*lights*level)*(id == 3 ? 1.3 : .5*smoothstep(.12,.0,abs(fract(v.y*2.)-.5)*.5)); c += warm()*echo(length(v),4.,.7)*(1.-ao)*.5;
        if (id == 2) { float crack = pow(1.-abs(2.*cloud(v*vec3(1.9,1.3,1.9)+2.)-1.),16.)*smoothstep(-.1,-.4,v.y); c += fire*crack*(molten*(1.8+2.5*mood.x)+.25+1.1*tone(clamp(-v.y*.35,0.,.9))); } c += fire*molten*(.4+.8*mood.x)*(id == 2 ? .15 : .55*exp(-max(v.y,0.)*1.1))*(1.3-ao);
        c = mix(c,sky(normalize(vec3(rd.x,.02,rd.z))),1.-exp(-max(t-7.,0.)*.045));
    } else for (int i=0;i<4;i++) { vec3 o = ISLE[i].xyz-vec3(0.,.8*ISLE[i].w,0.)-eye; float r = length(o-rd*dot(o,rd))/ISLE[i].w; c += fire*molten*.35*exp(-r*r*.28)*(1.+mood.x); }
    // Birds wheel round the towers.
    for (int i=0;i<12;i++) { float f = float(i), v = s_*(.16+.05*hash(f))+f*1.7, r = 2.7+1.6*hash(f+3.); vec3 a = vec3(r*cos(v),.4+2.8*hash(f+7.)+.3*sin(v*1.7),r*sin(v)), o = a-eye; float z = dot(o,rd); if (z < .5 || z > t) continue; vec3 w = rd*z-o; vec2 g = vec2(dot(w,right),dot(w,up)); float flap = .5+.5*sin(time*(4.+hash(f))+f*3.), y = g.y-abs(g.x)*(.7-1.1*flap)+.01; c = mix(c,vec3(.05,.05,.07),smoothstep(.006+.001*z,.002,abs(y))*step(abs(g.x),.06)); }
    c = c/(1.+.12*c); c *= 1.-.45*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class FractalCitadel:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = self.form = None
        self.s = self.age = self.lights = self.molten = self.unfold = 0.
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
        pace = .15 + 1.2 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.lights = kit.approach(self.lights, frame.powers[0], step, 1.6)
        self.molten = kit.approach(self.molten, frame.powers[1], step, 1.2)
        self.unfold = kit.approach(self.unfold, frame.powers[2], step, 2.6)
        self.s += step * self.pace
        want = 1.75 + .5 * frame.knobs[1]
        self.form = want if self.form is None else kit.approach(self.form, want, step, .9)
        self.age += step

    def camera(self):
        s = self.s
        turn, far = .35 + .75 * math.sin(s * .034), 6.1 + .6 * math.sin(s * .041)
        eye = np.array([far * math.sin(turn), 1.5 + 1.1 * math.sin(s * .047), far * math.cos(turn)])
        return kit.view_basis(eye, (.25 * math.sin(s * .037), .75 + .15 * math.sin(s * .031), 0.), (.05 * math.sin(s * .043), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, lights=self.lights, molten=self.molten, unfold=self.unfold, form=self.form, twist=self.unfold * (.4 + .3 * math.sin(self.age * .17)), **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return FractalCitadel(ctx, folder)
