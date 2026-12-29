"""A saucer hangs over a sleeping farm, with its beam on the corn and one surprised cow."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, lift, corn, more;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
vec3 stars(vec3 d, float size) {
    vec3 c = vec3(0.); for (int k=0;k<3;k++) { float f = float(k); vec3 g = d*(38.+40.*f), i = floor(g), o = fract(g)-.5; float h = hash3(i+f*9.); if (h < .94) continue; o -= (vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.6; float r = length(o-d*dot(o,d)), big = pow(fract(h*911.),7.); c += mix(vec3(.65,.8,1.),vec3(1.,.75,.5),fract(h*47.))*exp(-r*r*(1500.-900.*big)/size)*(.3+2.2*big)*(.7+.7*tone(fract(h*7.)*.9)); } return c;
}
uniform vec3 craft;
float smin(float a, float b, float k) { float h = clamp(.5+.5*(b-a)/k,0.,1.); return mix(b,a,h)-k*h*(1.-h); }
float saucer(vec3 p) { float r = length(p.xz), a = atan(p.z,p.x)+s_*.7; float lens = length(vec2(r,p.y*3.3))-1.; lens *= .42; lens = max(lens,-(p.y+.2)); float dome = length(p-vec3(0.,.17,0.))-.36; float rim = length(vec2(r-.98,p.y))-.035, hub = max(r-.34,abs(p.y+.2)-.05); float d = min(min(lens,rim),hub); d = smin(d,dome,.05); return d; }
float cow(vec3 p) {
    if (length(p) > .5) return length(p)-.38; float d = length((p-vec3(0.,.02,0.))*vec3(.62,1.,1.))-.105; vec3 q = vec3(p.x,p.y,abs(p.z)); d = smin(d,length((p-vec3(.2,.1,0.))*vec3(.8,1.,1.1))-.05,.06); d = smin(d,length(p-vec3(.255,.075,0.))-.03,.03); d = min(d,length((q-vec3(.18,.14,.055))*vec3(1.6,1.6,1.))-.028); vec3 l = q-vec3(p.x > 0. ? .1 : -.11,-.12,.045); float kick = .35*sin(time*2.6+(p.x > 0. ? 0. : 1.7)+(p.z > 0. ? 0. : 2.4))*lift; l.xy *= rot(kick); l.y -= clamp(l.y,-.09,.06); d = smin(d,length(l)-.017,.02); vec3 t = p-vec3(-.17,.04,0.); t.xy *= rot(.5+.4*sin(time*2.)); t.y -= clamp(t.y,-.13,0.); return min(d,length(t)-.008);
}
vec3 cowAt() { return craft+vec3(.05*sin(s_*.5),0.,.05*cos(s_*.4))-vec3(0.,mix(craft.y-.2,.8+.12*sin(s_*.9),smoothstep(0.,1.,lift)),0.); }
vec3 cowSpace(vec3 p) { p -= cowAt(); p.xz *= rot(s_*.35*lift+.8); p.xy *= rot(.45*sin(s_*.6)*lift); return p/1.7; }
float barn(vec3 p) { p -= vec3(-3.3,0.,-2.6); p.xz *= rot(-.5); vec3 q = vec3(abs(p.x),p.y,abs(p.z)); float roof = max(q.x*.62+p.y*.785-1.17,q.z-1.05); float d = max(max(q.x-.78,q.z-.98),q.x*.62+p.y*.785-1.13); d = min(d,max(roof,-(q.x*.62+p.y*.785-1.12))); vec3 s = p-vec3(1.45,0.,-.5); d = min(d,max(length(s.xz)-.34,p.y-1.75)); return min(d,length(s-vec3(0.,1.75,0.))-.34); }
float ground(vec2 p) { return .28*puff(vec3(p*.45,1.))-.14+.5*smoothstep(7.,22.,length(p))*puff(vec3(p*.22,4.)); }
// Corn stands in rows, except where circles have been pressed into it.
float pressed(vec2 p) { p = (p-craft.xz)/1.35; float r = length(p), d = min(abs(r-.95)-.12,r-.35); for (int i=0;i<6;i++) { float t = float(i)*1.0472; vec2 c = vec2(cos(t),sin(t))*1.62; float l = length(p-c); d = min(d,min(l-.2,abs(l-.36)-.045)); vec2 e = p*rot(t); d = min(d,max(abs(e.y)-.05,abs(e.x-.65)-.6)); } d = min(d,abs(r-2.2)-.07); return smoothstep(.04,-.03,d); }
float field(vec2 p) { float edge = smoothstep(-2.,-1.7,p.x+.25*p.y); return edge*smoothstep(9.,8.5,length(p)); }
float crop(vec3 p, float g) { float f = field(p.xz); if (f < .01) return 0.; float row = abs(fract(p.x*4.+.1*sin(p.z*3.))-.5)*2., n = puff(vec3(p.x*24.,p.y*5.,p.z*24.)); return f*.34*(1.-.93*corn*pressed(p.xz)-.9*smoothstep(.45,.2,length(p.xz-craft.xz))*(1.-corn))*(.72+.28*smoothstep(.95,.35,row))*(.82+.36*n); }
int what;
float world(vec3 p) { float g = ground(p.xz), d = (p.y-g-crop(p,g))*.42; what = 0; float b = barn(p)*.9; if (b < d) { d = b; what = 1; } float s = saucer(p-craft)*.9; if (s < d) { d = s; what = 2; } s = cow(cowSpace(p))*1.45; if (s < d) { d = s; what = 3; }
    // A rail fence.
    vec2 f = vec2(p.x+2.1+.25*p.z,mod(p.z,1.1)-.55); float y = p.y-g; if (abs(p.z) < 8.) { s = max(max(abs(f.x),abs(f.y))-.028,y-.36); s = min(s,max(abs(f.x)-.013,min(abs(y-.29),abs(y-.17))-.018)); if (s*.8 < d) { d = s*.8; what = 4; } } return d; }
vec3 ray_() { return mix(vec3(.55,1.,.8),dye(.45),.35); }
float cone(vec3 p) { vec3 v = p-craft; float h = -v.y; return smoothstep(1.,.82,length(v.xz)/(.26+.27*h))*step(0.,h); }
vec3 sky(vec3 d) { float h = max(d.y,0.); vec3 c = mix(mix(vec3(.09,.13,.21),dye(.6)*.2,.25),vec3(.006,.012,.035),smoothstep(0.,.55,h)); c += stars(d,1.2)*smoothstep(.02,.2,h); vec3 moon = normalize(vec3(.3,.36,-.9)); float k = dot(d,moon); c += vec3(.85,.9,1.)*(smoothstep(.9991,.9993,k)*1.1*(.7+.5*puff(d*70.))+pow(max(k,0.),60.)*.14); float band = exp(-pow(dot(d,normalize(vec3(.6,.35,.5)))*3.5,2.)); c += vec3(.07,.075,.1)*band*pow(cloud(d*5.),2.)*3.*smoothstep(.05,.4,h); vec2 w = d.xz/(h+.15); return mix(c,vec3(.045,.06,.09),smoothstep(.55,.8,cloud(vec3(w*.9+s_*.012,7.)))*.6); }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.35+q.x*right+q.y*up), c = sky(rd); float t = .05, power = .35+1.5*knobs.w; bool hit = false; for (int i=0;i<90;i++) { vec3 p = eye+rd*t; float d = world(p); if (d < .001*t) { hit = true; break; } t += d; if (t > 32. || p.y > 4.5 && rd.y > 0.) break; } if (!hit) t = 1e3;
    if (hit) {
        vec3 p = eye+rd*t; world(p); int id = what; vec2 e = vec2(1.,-1.)*(.0012+.0007*t); vec3 n = normalize(e.xyy*world(p+e.xyy)+e.yyx*world(p+e.yyx)+e.yxy*world(p+e.yxy)+e.xxx*world(p+e.xxx)+1e-9), moon = normalize(vec3(.45,.6,.3)), l = craft-vec3(0.,.25,0.)-p; float m = max(dot(n,moon),0.), r = dot(l,l); vec3 light = vec3(.42,.54,.8)*m*1.4+vec3(.06,.085,.14); light += ray_()*cone(p)*power*(1.1+.8*mood.x)*max(dot(n,normalize(l))*.7+.3,0.)*1.7; light += ray_()*max(dot(n,normalize(l))*.7+.3,0.)/(1.5+r*1.3)*power*.8;
        // The ring of lamps under the rim colors the ground as it turns.
        float a = atan(-l.z,-l.x)+s_*.7; light += dye(floor(mod(a/TAU*12.,12.))*.083)*tone(.05+.07*floor(mod(a/TAU*12.,12.)))*.7/(1.+r*.7)*power;
        if (id == 0) { float g = ground(p.xz), f = field(p.xz), h = p.y-g; vec3 base = mix(vec3(.05,.085,.03),vec3(.1,.085,.05),puff(vec3(p.xz*2.,3.)))*(.6+.8*puff(vec3(p.xz*17.,1.))); float leaf = puff(vec3(p.x*60.,h*9.,p.z*60.)); vec3 stalk = (.45+1.1*leaf)*mix(vec3(.05,.07,.02),mix(vec3(.4,.34,.1),vec3(.17,.25,.06),puff(vec3(p.xz*4.,2.))),smoothstep(.03,.3,h)); base = mix(base,stalk,f*smoothstep(.0,.04,h+corn*.03)); c = base*light*1.5; float mark = pressed(p.xz)*corn*f; c += ray_()*mark*(.35+.8*tone(clamp(length(p.xz-craft.xz)*.35,0.,.9))+.5*echo(length(p.xz-craft.xz),1.8,2.)); }
        else if (id == 1) { vec3 w = p-vec3(-3.3,0.,-2.6); w.xz *= rot(-.5); bool top = abs(w.x)*.62+w.y*.785 > 1.12 || length(w.xz-vec2(1.45,-.5)) < .37; vec3 base = top ? vec3(.16,.17,.19) : vec3(.36,.07,.05)*(.7+.4*step(.12,fract(w.x*7.+w.z*7.))); if (!top && abs(w.z) > .95) { vec2 g = vec2(abs(w.x),w.y); float door = max(g.x-.3,g.y-.62), trim = min(abs(door),max(abs(g.x-g.y*.48),door)); base = mix(base,vec3(.6),step(trim,.018)); if (length(vec2(w.x,w.y-.98)) < .1) { c = vec3(0.); base = vec3(1.,.6,.25)*4.*(.4+tone(.3)); } } c = base*light*1.25; if (base.r > 1.2) c = base*.6; }
        else if (id == 2) { vec3 v = p-craft; float r2 = length(v.xz), a2 = atan(v.z,v.x)+s_*.7; vec3 mm = reflect(rd,n); float f = .35+.65*pow(1.-max(dot(n,-rd),0.),4.); vec3 metal = vec3(.55,.58,.63)*(.85+.15*step(.06,fract(a2/TAU*24.)))*(.9+.1*step(.1,fract(r2*6.))); c = metal*(sky(vec3(mm.x,abs(mm.y),mm.z))*2.2*f+vec3(.32,.42,.62)*pow(max(dot(mm,moon),0.),12.)*1.6+light*.12); if (v.y > .19 && r2 < .4) c = mix(c,mix(vec3(1.,.8,.45),dye(.12),.3)*(.35+.9*mood.z+.5*pow(1.-max(dot(n,-rd),0.),2.)),.75);
            float x = a2/TAU*24., id2 = floor(mod(x,24.)); vec2 g = vec2((fract(x)-.5)*r2*TAU/24.,r2-.78); if (v.y < .05) { float level = tone(.04+.036*id2); c += mix(dye(id2*.0417),vec3(1.),.2)*smoothstep(.055,.04,length(g))*(.5+2.8*level); } c += ray_()*smoothstep(.34,.25,r2)*step(v.y,-.1)*3.*power; c += dye(.5)*exp(-pow((r2-1.)*30.,2.))*(.12+.35*echo(0.,1.,1.)); }
        else if (id == 3) { vec3 v = cowSpace(p); float spot = smoothstep(.5,.53,puff(v*7.+2.)); vec3 base = mix(vec3(.75,.72,.68),vec3(.05,.04,.04),spot); if (v.x > .24) base = vec3(.55,.33,.3); if (length(vec2(v.x-.215,v.y-.118)) < .011) base = vec3(.01); c = base*(light*.8+.1+.25*ray_()*lift); c += ray_()*pow(1.-max(dot(n,-rd),0.),3.)*.5*lift; }
        else c = vec3(.17,.13,.1)*light*1.3; float w = 1.-exp(-t*(.012+.055*knobs.y)); c = mix(c,vec3(.05,.07,.11)+ray_()*.025*power,w);
    }
    // The beam itself, full of drifting dust.
    { float grain = fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))), near_ = dot(craft-eye,rd), lo = max(near_-1.9,0.), hi = min(near_+1.9,t); vec3 sum = vec3(0.); if (hi > lo) { float part = (hi-lo)/20.; for (int i=0;i<20;i++) { vec3 p = eye+rd*(lo+(float(i)+grain)*part); float k = cone(p), h = craft.y-p.y; if (k <= 0.) continue; float edge = length(p.xz-craft.xz)/(.26+.27*h); sum += ray_()*k*(.35+.65*edge*edge)*(.55+.9*puff(p*vec3(3.,2.,3.)+vec3(0.,-s_*.5,0.)))*(.75+.3*sin(h*16.+time*5.)*(.3+lift))*exp(-h*.32); } c += sum*part*power*(.5+.4*mood.x+.35*lift); } }
    for (int i=0;i<7;i++) { float f = float(i); if (more < .003) break; vec3 a = vec3(5.*sin(s_*.13+f*1.9)+1.5*sin(f*7.),2.4+.9*hash(f)+.25*sin(s_*.4+f),-3.5-4.*hash(f+3.)+1.3*cos(s_*.17+f*2.)); a.y += 5.*(1.-more)*(1.-more); vec3 o = a-eye; float z = dot(o,rd); if (z > t || z < .5) continue; vec3 w = rd*z-o; vec2 g = vec2(dot(w,right),dot(w,up)); float body = length(g*vec2(1.,3.1))-.34, dome = length(g-vec2(0.,.08))-.13; float d = min(body*.4,dome); c = mix(c,vec3(.05,.06,.08)+vec3(.12,.15,.2)*smoothstep(-.05,.1,g.y),smoothstep(.006,-.006,d)*more); float x = g.x/.3; if (abs(x) < 1.) { float n = asin(x)*3.8+s_*1.5+f, id = floor(n); c += dye(id*.13)*smoothstep(.4,.1,abs(fract(n)-.5))*exp(-pow((g.y+.035)*55.,2.))*more*(.4+2.6*tone(fract(id*.17)*.9)); } c += ray_()*more*exp(-abs(g.x)/(.05+.18*max(-g.y,0.))*1.6)*smoothstep(-.02,-.12,g.y)*exp(g.y*1.1)*.28*power; }
    c = c/(1.+.12*c); c *= 1.-.5*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class NightVisit:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.lift = self.corn = self.more = 0.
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
        pace = .15 + 1. * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.lift = kit.approach(self.lift, frame.powers[0], step, 1.7)
        self.corn = kit.approach(self.corn, frame.powers[1], step, 1.6)
        self.more = kit.approach(self.more, frame.powers[2], step, 1.4)
        self.s += step * self.pace
        self.age += step

    def craft(self):
        """Where the saucer hovers. It wanders slowly over the field."""
        s = self.age
        return .35 * math.sin(s * .13), 2.05 + .1 * math.sin(s * .37), .3 * math.sin(s * .17)

    def camera(self):
        s = self.s
        turn, far = .35 + .55 * math.sin(s * .039), 4.9 + .5 * math.sin(s * .047)
        eye = np.array([far * math.sin(turn), 1.75 + .4 * math.sin(s * .053), far * math.cos(turn)])
        return kit.view_basis(eye, (-.35 + .3 * math.sin(s * .041), 1.12 + .12 * math.sin(s * .037), 0.), (.04 * math.sin(s * .031), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, lift=self.lift, corn=self.corn, more=self.more, craft=self.craft(), **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return NightVisit(ctx, folder)
