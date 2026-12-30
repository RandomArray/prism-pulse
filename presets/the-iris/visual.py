"""A living eye, close enough to wander through the fibers of its iris."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, space, wild, slit;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
vec3 stars(vec3 d, float size) {
    vec3 c = vec3(0.); for (int k=0;k<3;k++) { float f = float(k); vec3 g = d*(38.+40.*f), i = floor(g), o = fract(g)-.5; float h = hash3(i+f*9.); if (h < .94) continue; o -= (vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.6; float r = length(o-d*dot(o,d)), big = pow(fract(h*911.),7.); c += mix(vec3(.65,.8,1.),vec3(1.,.75,.5),fract(h*47.))*exp(-r*r*(1500.-900.*big)/size)*(.3+2.2*big)*(.7+.7*tone(fract(h*7.)*.9)); } return c;
}
uniform float open_;
const float DEEP = .74, RIM = .6;
float ring0() { return open_*mix(1.,.31,slit); } // where the fibers begin
float fiber(float a, float r, float f, float s) { return puff(vec3(cos(a)*f+s,sin(a)*f,r*2.2+s)); }
float pupil(vec2 q) { q = vec2(q.x*mix(1.,3.4,slit),q.y*mix(1.,.62,slit)); return length(q); }
// The relief of the iris: cords of tissue, a crinkled ring around the pupil, and open pits between.
float relief(vec2 q) { float r = length(q)/RIM, a = atan(q.y,q.x), k = (r-ring0())/(1.-ring0()), b = a+.05*sin(a*7.+k*5.)*k; float cords = 1.-abs(2.*fiber(b,k,9.,1.)-1.), thin = 1.-abs(2.*fiber(b+.02*sin(k*20.),k*1.5,26.,4.)-1.), hair = fiber(b,k*2.,60.,7.), ring_ = .3+.05*sin(a*17.+sin(a*5.)*2.)+.03*sin(a*41.), pits = smoothstep(.56,.72,puff(vec3(q*9.,2.)))*smoothstep(ring_-.02,ring_+.1,k)*smoothstep(.8,.5,k); float h = pow(cords,3.)*.55+pow(thin,2.)*.35+hair*.2; h += .55*exp(-pow((k-ring_)*11.,2.))*(.7+.5*thin)-pits*.75; h += .12*sin(k*34.+2.*fiber(a,k,4.,2.)*6.)*smoothstep(.45,.75,k)*smoothstep(1.,.8,k); return h; }
vec3 cosmos(vec2 q) { float r = length(q), a = atan(q.y,q.x), arm = pow(.5+.5*cos(2.*a+log(r+.02)*5.-s_*.16),2.5), n = cloud(vec3(q*9.,s_*.02)); vec3 c = mix(vec3(1.,.75,.45),mix(vec3(.3,.5,1.),dye(.6),.4),smoothstep(0.,.3,r))*(arm*smoothstep(.3,.7,n)*1.5+.12)*exp(-r*4.)*3.2+vec3(1.,.85,.6)*exp(-r*r*500.)*1.6; return c*(.7+.9*tone(clamp(r*2.2,0.,1.)))+stars(normalize(vec3(q*1.2,1.)),1.5)*2.5; }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*2.0+q.x*right+q.y*up), c;
    float b = dot(eye,rd), h = b*b-dot(eye,eye)+1.; vec3 p = eye+rd*(-b-sqrt(max(h,0.))), n = normalize(p); if (h < 0.) { c = vec3(.01,.004,.004); } else {
        vec3 bulge = normalize(vec3(n.xy*(1.+.55*smoothstep(.75,.35,length(p.xy))),n.z)), v = refract(rd,bulge,.76); vec2 s = (p+v*((DEEP-p.z)/v.z)).xy; float r = length(s)/RIM, a = atan(s.y,s.x), k = (r-ring0())/(1.-ring0()), R = length(p.xy)/RIM;
        // The white: wet, faintly blue, with fine branching vessels.
        float w1 = 1.-abs(2.*puff(vec3(p.xy*3.3+.6*puff(p*5.),p.z*3.))-1.), w2 = 1.-abs(2.*puff(vec3(p.xy*8.+1.5*puff(p*6.),p.z*6.+4.))-1.); float vein = pow(w1,26.)*.8+pow(w2,22.)*.5; vec3 lightdir = normalize(vec3(-.5,.75,.9)); vec3 white = mix(vec3(.86,.83,.82),vec3(.78,.24,.2),vein*smoothstep(1.02,1.5,R)*.75)*(.3+.95*max(dot(n,lightdir),0.))*(.9+.15*puff(p*9.)); white = mix(white,vec3(.75,.45,.4)*.6,smoothstep(1.35,1.75,R)*.6);
        vec2 e = vec2(.0028,0.); float t = relief(s); vec3 g = normalize(vec3(relief(s-e.xy)-relief(s+e.xy),relief(s-e.yx)-relief(s+e.yx),.07)); float away = smoothstep(0.,1.,k);
        vec3 outer = mix(vec3(.07,.3,.46),dye(.56)*.5,.4), mid = mix(vec3(.16,.5,.54),dye(.47)*.7,.35), inner = mix(vec3(.72,.38,.1),dye(.08)*.8,.3), pale = mix(vec3(.75,.88,.86),dye(.5),.15);
        vec3 ink = mix(inner,mix(mid,outer,smoothstep(.35,.95,k)),smoothstep(.16,.5,k+.16*(fiber(a,k,7.,3.)-.5)*2.)); ink = mix(ink*.28,mix(ink*1.25,pale,.42*smoothstep(.55,1.,t)),smoothstep(-.25,.85,t)); ink = mix(ink,vec3(.45,.2,.06),smoothstep(.68,.78,puff(vec3(s*14.,9.)))*.6*(1.-wild)); vec3 l = normalize(vec3(-.55,.6,.65)); float lit = max(dot(g,l),0.);
        // Light gathers on the far side of the iris, as it does behind a real cornea.
        float gather = .55+.85*pow(max(dot(normalize(s+1e-5),normalize(vec2(.55,-.6))),0.),1.5)*smoothstep(.2,.9,k); float note = tone(abs(a)/3.1416*.85); vec3 iris = ink*(.4+1.9*lit)*gather*(.75+.75*knobs.w*.8); iris += ink*note*(.25+.9*smoothstep(.3,1.,t))*(.3+.9*knobs.w)*(.5+.5*sin(k*9.-s_*.9)*.5+.25);
        float heat = fiber(a,k-s_*.09,11.,5.)*.6+fiber(a,k*2.-s_*.16,31.,8.)*.4; vec3 fire = mix(vec3(.5,.03,.0),mix(vec3(1.,.38,.05),vec3(1.,.9,.5),smoothstep(.52,.74,heat)),smoothstep(.3,.56,heat))*(.18+2.2*smoothstep(.36,.75,heat+.2*(1.-away)))*(.7+.8*note); iris = mix(iris,fire*(.35+.9*smoothstep(-.1,.8,t)),wild);
        iris *= 1.-.82*smoothstep(.8,1.02,r); iris *= smoothstep(-.02,.09,k); float hole = pupil(s)/RIM, wide_ = open_*mix(1.,1.12,slit), edge = smoothstep(wide_+.006,wide_-.012+.0,hole+.006*sin(a*23.)); vec3 black = vec3(.003,.003,.005)+cosmos(s)*space*1.3; vec3 ruff = vec3(.16,.07,.03)*smoothstep(.03,.0,abs(hole-wide_-.012))*(1.+lit); iris = mix(iris+ruff,black,edge);
        float limbus = smoothstep(.93,1.1,R+.02*(puff(vec3(a*3.,1.,1.))-.5)); c = mix(iris,white,limbus); c *= 1.-.35*exp(-pow((R-1.0)*9.,2.));
        // A window and a soft ring of light on the wet surface.
        vec3 m = reflect(rd,bulge); vec2 q2 = m.xy/max(m.z,.05); vec2 u = rot(.12)*(q2-vec2(-.42,.62)); vec2 au = abs(u)-vec2(.2,.27); float pane = smoothstep(.03,-.02,max(au.x,au.y))*smoothstep(.012,.026,abs(u.x))*smoothstep(.012,.026,abs(u.y+.02)); float f = .03+.97*pow(1.-max(dot(bulge,-rd),0.),5.); c += vec3(.82,.92,1.)*pane*(.35+.55*knobs.w)*(.8+.3*puff(vec3(u*4.,s_*.1))); c += (vec3(.1,.13,.18)+vec3(.2)*smoothstep(-.2,.9,m.y))*f; c += vec3(.9,.95,1.)*pow(max(dot(n,normalize(lightdir-rd)),0.),300.)*.5*limbus;
        c *= .3+.7*smoothstep(1.02,.35,length(p.xy*vec2(.62,1.))); }
    c = c/(1.+.12*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class TheIris:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.wide_ = .32
        self.s = self.age = self.space = self.wild = self.slit = 0.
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
        pace = .5 + .8 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.space = kit.approach(self.space, frame.powers[0], step, 2.0)
        self.wild = kit.approach(self.wild, frame.powers[1], step, 1.7)
        self.slit = kit.approach(self.slit, frame.powers[2], step, 1.8)
        self.s += step * self.pace
        want = .24 + .16 * frame.knobs[1] + .05 * self.ears.mood[0] + .3 * self.space
        self.wide_ = kit.approach(self.wide_, want, step, .7)
        self.age += step

    def camera(self):
        s = self.s
        eye = np.array([.36 * math.sin(s * .083), .22 * math.sin(s * .061 + 1.), 2.02 + .18 * math.sin(s * .047)])
        aim = np.array([.2 * math.sin(s * .071 + 2.), .13 * math.sin(s * .053), .8])
        return kit.view_basis(eye, aim, (.12 * math.sin(s * .037), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, space=self.space, wild=self.wild, slit=self.slit, open_=self.wide_, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return TheIris(ctx, folder)
