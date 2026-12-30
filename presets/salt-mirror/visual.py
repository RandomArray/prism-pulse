"""A traveller with a lantern stands on a flooded salt flat that mirrors the whole Milky Way."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, fall, rise, dawn;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
vec3 stars(vec3 d, float size) {
    vec3 c = vec3(0.); for (int k=0;k<3;k++) { float f = float(k); vec3 g = d*(38.+40.*f), i = floor(g), o = fract(g)-.5; float h = hash3(i+f*9.); if (h < .94) continue; o -= (vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.6; float r = length(o-d*dot(o,d)), big = pow(fract(h*911.),7.); c += mix(vec3(.65,.8,1.),vec3(1.,.75,.5),fract(h*47.))*exp(-r*r*(1500.-900.*big)/size)*(.3+2.2*big)*(.7+.7*tone(fract(h*7.)*.9)); } return c;
}
float milk(vec3 d, out float along) { // the band of the galaxy; along runs from -1 to 1 beside its heart
    vec3 n = normalize(vec3(.8,.42,-.3)), h = normalize(cross(n,vec3(-.35,.2,1.))), k = cross(h,n); float b = dot(d,n), l = atan(dot(d,k),dot(d,h)); along = l/3.14159; float a = cloud(d*7.), e = cloud(d*17.+4.), core = exp(-l*l*1.5), wide = mix(38.,15.,core);
    float band = exp(-b*b*wide)*(.3+.7*core)*(.45+1.1*a), lane = exp(-pow((b+.09*(a-.5)+.015)*mix(17.,13.,core),2.))*smoothstep(.36,.62,e*.6+a*.4)*1.5+smoothstep(.55,.75,a)*exp(-b*b*60.)*.7; return band*exp(-lane*1.6);
}
vec3 meteors(vec3 d) { vec3 c = vec3(0.); vec2 q = d.xz/(1.+d.y); for (int i=0;i<9;i++) { float f = float(i), t = s_*(.42+.05*f)+f*.37, k = floor(t), u = fract(t), h = hash(k*3.1+f*7.); vec2 a = vec2(hash(h*91.)-.5,hash(h*57.)-.5)*1.5, v = vec2(.45,.22+.2*h)*.9, w = q-a-v*u; float s = clamp(dot(w,-v)/dot(v,v),0.,.45), r = length(w+v*s); c += mix(vec3(.7,.9,1.),vec3(1.,.8,.55),h)*exp(-r*r*90000.)*(1.-s/.45)*smoothstep(0.,.1,u)*smoothstep(1.,.6,u)*3.; } return c; }
vec3 sky(vec3 d) {
    float az = atan(d.x,d.z), hill = .018+.05*pow(puff(vec3(cos(az)*5.,sin(az)*5.,3.)),1.6)+.008*puff(vec3(cos(az)*22.,sin(az)*22.,6.)); vec3 v = d; v.yz = rot(.12+s_*.0035)*v.yz; float l, m = milk(v,l), power = (1.7+2.8*knobs.w)*(1.+1.5*rise)*(1.-.93*dawn), y = max(d.y,0.);
    vec3 c = mix(vec3(.03,.055,.1),vec3(.01,.018,.045),smoothstep(0.,.6,y)); vec3 dust = mix(mix(vec3(.4,.52,.95),dye(.62),.3),mix(vec3(1.,.74,.5),dye(.08),.3),exp(-l*l*9.)); c += dust*m*power*(.34+.75*tone(abs(l)*1.1)); c += mix(vec3(1.,.25,.4),dye(.95),.4)*smoothstep(.66,.8,puff(v*13.))*m*power*.5;
    // Countless faint stars crowd the band; brighter ones are scattered everywhere.
    for (int k=0;k<2;k++) { vec3 g = v*(150.+110.*float(k)), i = floor(g), o = fract(g)-.5; float h = hash3(i+float(k)*7.); o -= (vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.5; o -= v*dot(o,v); c += mix(vec3(.7,.83,1.),vec3(1.,.82,.6),fract(h*47.))*step(.86-m*.5,h)*exp(-dot(o,o)*38.)*(.05+.5*fract(h*13.)*fract(h*29.))*power; }
    c += stars(v,1.7)*1.5*power; if (fall > .004) c += meteors(d)*fall;
    c += mix(vec3(.05,.13,.1),dye(.4)*.1,.3)*exp(-abs(y-.16)*8.)*1.3*(.6+.5*mood.y)*(1.-dawn); float sun = pow(.5+.5*cos(az-3.6),5.); c += mix(vec3(.5,.2,.09),dye(.05)*.3,.25)*exp(-y*13.)*(.3+.9*sun)*(1.+1.5*dawn);
    vec3 morning = mix(vec3(1.,.55,.32),mix(vec3(.62,.42,.6),vec3(.16,.27,.52),smoothstep(.12,.7,y)),smoothstep(0.,.2,y)); morning *= .45+.75*sun; morning += vec3(1.,.72,.4)*smoothstep(.3,1.,sun)*exp(-y*9.)*.9; morning = mix(morning,vec3(.95,.55,.5),smoothstep(.5,.75,cloud(vec3(d.xz/(d.y+.12)*1.3,s_*.02)))*.4*smoothstep(0.,.2,y)); c = mix(c,morning,dawn*.85);
    return mix(c,mix(vec3(.006,.009,.017),morning*.32,dawn),smoothstep(.0025,-.0025,d.y-hill));
}
const vec3 LAMP = vec3(.52,1.02,.12);
vec3 flame() { return mix(vec3(1.,.55,.2),dye(.07),.35)*(.7+.9*mood.x+.5*mood.z); }
float seg(vec3 p, vec3 a, vec3 b, float r) { vec3 q = p-a, u = b-a; return length(q-u*clamp(dot(q,u)/dot(u,u),0.,1.))-r; }
float map(vec3 p) { vec3 q = p; q.x += .03*sin(s_*.7+p.y*2.)*(1.3-p.y)*.6; float y = clamp(q.y,0.,1.4), r = mix(.36,.12,pow(y/1.4,.8)), d = (length(q.xz*vec2(1.,1.18))-r-.012*sin(atan(q.z,q.x)*9.)*(1.4-y))*.85; d = max(d,abs(p.y-.7)-.7); d = min(d,length((p-vec3(0.,1.52,.02))*vec3(1.,.85,1.))-.135); vec3 h = p-vec3(0.,1.6,0.); d = min(d,max(length(h.xz)-.34+h.y*1.4,abs(h.y-.05)-.09)*.7); d = min(d,seg(p,vec3(.12,1.12,.02),vec3(.5,1.2,.1),.05)); d = min(d,seg(p,vec3(.52,0.,.1),vec3(.52,1.75,.1),.016)); return d; }
float walk(vec3 o, vec3 d) { vec3 k = o-vec3(.1,.9,0.); float b = dot(k,d), h = b*b-dot(k,k)+1.1; if (h < 0.) return 1e3; float t = max(-b-sqrt(h),0.); for (int i=0;i<44;i++) { float g = map(o+d*t); if (g < .0015) return t; t += g; if (t > -b+sqrt(h)) break; } return 1e3; }
vec3 person(vec3 p, vec3 d) { vec2 e = vec2(1.,-1.)*.002; vec3 n = normalize(e.xyy*map(p+e.xyy)+e.yyx*map(p+e.yyx)+e.yxy*map(p+e.yxy)+e.xxx*map(p+e.xxx)), l = LAMP-p; float r = dot(l,l); vec3 cloth = mix(vec3(.2,.06,.05),vec3(.3,.2,.1),step(1.5,p.y)); return cloth*(flame()*max(dot(n,l)/sqrt(r),0.)*.55/(r+.06)+vec3(.12,.17,.28)*(.6+.4*n.y)*(1.+knobs.w)+vec3(1.,.6,.4)*dawn*(.35+.3*n.y))+vec3(.2,.3,.5)*pow(1.-max(dot(n,-d),0.),4.)*.25; }
vec3 lantern(vec3 o, vec3 d) { vec3 k = LAMP-o; float t = max(dot(k,d),0.), r = length(o+d*t-LAMP); return flame()*(smoothstep(.075,.05,r)*3.+.012/(r*r+.012)*.5+.05*exp(-r*1.6)); }
// Salt dries into plates with raised seams. Returns how far the nearest seam is.
float seam(vec2 p) { vec2 i = floor(p), f = fract(p); float a = 9., b = 9.; for (int y=-1;y<=1;y++) for (int x=-1;x<=1;x++) { vec2 g = vec2(x,y); float h = hash2(i+g), r = length(g+vec2(h,fract(h*57.))*.8+.1-f); if (r < a) { b = a; a = r; } else b = min(b,r); } return b-a; }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.25+q.x*right+q.y*up), c;
    float t = walk(eye,rd);
    if (t < 900.) c = person(eye+rd*t,rd); else if (rd.y > 0.) c = sky(rd); else {
        float k = -eye.y/rd.y; vec3 p = eye+rd*k; float r = length(p.xz), px = k*1.6/resolution.y/max(-rd.y,.02); vec2 g = p.xz/max(r,.05)*echo(r,.9,3.2)*.05*(.3+1.4*knobs.y)*exp(-r*.12)+.0035*knobs.y*vec2(sin(p.x*5.+p.z*3.+s_),sin(p.z*6.-p.x*2.-s_*1.1))*exp(-k*.12); vec3 n = normalize(vec3(g.x,1.,g.y)), m = reflect(rd,n); m.y = abs(m.y);
        float f = mix(.5,1.,pow(1.-max(-rd.y,0.),3.)), w = walk(p+vec3(0.,.002,0.),m); c = (w < 900. ? person(p+m*w,m) : sky(m))*f*vec3(.93,.96,1.)+lantern(p,m)*f;
        float e = seam(p.xz*.85+.12*vec2(puff(p*3.),puff(p*3.+5.))), dry = smoothstep(.45,.6,puff(vec3(p.xz*.55,4.))*.75+puff(vec3(p.xz*2.3,2.))*.25), fade = exp(-px*9.), line_ = smoothstep(.075+px,.02,e)*dry*fade; vec3 l = LAMP-p; float q2 = dot(l,l); vec3 salt = vec3(.85,.9,1.)*(.6+.8*puff(p*19.))*(vec3(.1,.14,.22)*(.6+knobs.w)*(1.+rise)+flame()*l.y/sqrt(q2)*.32/(q2+.3)+vec3(.75,.5,.42)*dawn*.6); c = mix(c,salt,line_*.85); c += flame()*.012/(q2*.5+.6)*(1.-line_);
        c = mix(c,sky(vec3(rd.x,.0,rd.z)),1.-exp(-max(k-60.,0.)*.004)); }
    if (t > 900. || length(LAMP-eye) < t+.4) c += lantern(eye,rd);
    c = c/(1.+.12*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class SaltMirror:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.fall = self.rise = self.dawn = 0.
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
        pace = .06 + .1 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.fall = kit.approach(self.fall, frame.powers[0], step, 1.2)
        self.rise = kit.approach(self.rise, frame.powers[1], step, 2.0)
        self.dawn = kit.approach(self.dawn, frame.powers[2], step, 3.0)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        s = self.s
        a = .5 + .7 * math.sin(s * .19)
        far = 4.7 + .6 * math.sin(s * .23)
        eye = np.array([far * math.sin(a), .62 + .22 * math.sin(s * .31), far * math.cos(a)])
        return kit.view_basis(eye, (.35 * math.sin(s * .13), 1.75 + .25 * math.sin(s * .17), 0.), (0., 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, fall=self.fall, rise=self.rise, dawn=self.dawn, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return SaltMirror(ctx, folder)
