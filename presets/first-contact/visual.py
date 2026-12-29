"""A ship as wide as a city lowers itself over a lonely mountain and answers the music with light."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, speech, gate, scouts;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
// How close a ray passes to a segment, how far along the ray, and where on the segment.
vec3 pass_(vec3 o, vec3 d, vec3 a, vec3 b) { vec3 u = b-a, w = o-a; float du = dot(d,u), dw = dot(d,w), s = clamp((dot(u,w)-du*dw)/max(dot(u,u)-du*du,1e-5),0.,1.), t = max(dot(a+u*s-o,d),0.); return vec3(length(o+d*t-a-u*s),t,s); }
vec3 stars(vec3 d, float size) {
    vec3 c = vec3(0.); for (int k=0;k<3;k++) { float f = float(k); vec3 g = d*(38.+40.*f), i = floor(g), o = fract(g)-.5; float h = hash3(i+f*9.); if (h < .94) continue; o -= (vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.6; float r = length(o-d*dot(o,d)), big = pow(fract(h*911.),7.); c += mix(vec3(.65,.8,1.),vec3(1.,.75,.5),fract(h*47.))*exp(-r*r*(1500.-900.*big)/size)*(.3+2.2*big)*(.7+.7*tone(fract(h*7.)*.9)); } return c;
}
float mountain(vec3 p) {
    // A lone column of rock, fluted down its sides.
    p -= vec3(-4.6,0.,-3.); float r = length(p.xz), a = atan(p.z,p.x), wide = .95+.42*pow(clamp(2.3-p.y,0.,3.)*.6,2.)+.05*sin(a*19.+sin(p.y*3.))+.03*sin(a*43.); return max((r-wide)*.6,p.y-2.15-.12*puff(vec3(p.xz*3.,1.)));
}
float land(vec2 p) { float r = length(p); return .55*smoothstep(3.,14.,r)*puff(vec3(p*.5,3.))*1.4+.06*puff(vec3(p*2.4,1.))-.05; }
const float HOVER = 3.7;
// Tiers step down to a hub underneath, and a skyline stands on top.
float ship(vec3 p) {
    p.y -= HOVER+.12*sin(s_*.21); float r = length(p.xz), y = p.y, a = atan(p.z,p.x)+s_*.03; float d = max(r-7.2+.9*abs(y-.25),abs(y-.25)-.36); d = min(d,max(r-5.1+.7*max(-y,0.),abs(y+.22)-.3)); d = min(d,max(r-3.1,abs(y+.62)-.22)); d = min(d,max(r-1.5+.3*max(-y-.8,0.),abs(y+.98)-.24));
    if (gate > .003) d = max(d,-max(r-.85*gate,abs(y+1.1)-.4));
    // Panels and spires, repeated around the ring.
    float n = 46., k = floor(a/TAU*n), f = (fract(a/TAU*n)-.5)*TAU/n*r, h = hash(k); float x = r-5.6-1.1*hash(k+7.); d = min(d,max(max(abs(f)-.16,abs(x)-.18),max(y-.6-.75*h*h,-y))); float k2 = floor(a/TAU*23.), f2 = (fract(a/TAU*23.)-.5)*TAU/23.*r; d = min(d,max(max(abs(f2)-.22,abs(r-3.4-.9*hash(k2+3.))-.3),max(y-.7-1.7*pow(hash(k2+1.),2.),-y))); d = min(d,max(r-1.6+.5*max(y-.6,0.),max(y-3.1,-y))); return d;
}
int what;
float world(vec3 p) { float a = ship(p)*.62, b = (p.y-land(p.xz))*.75, c = mountain(p); float d = min(a,min(b,c)); what = d == a ? 1 : d == b ? 0 : 2; return d; }
// The light organ: every panel on the underside plays one pitch in its own color.
vec3 organ(vec3 p, float up_) {
    p.y -= HOVER+.12*sin(s_*.21); float r = length(p.xz), a = atan(p.z,p.x)+s_*.03, ring = floor(r/.52), count = floor(6.+ring*5.), x = a/TAU*count, id = floor(x); vec2 f = abs(vec2(fract(x)-.5,fract(r/.52)-.5)); float h = hash2(vec2(id,ring)+3.), pitch = fract(id/count*2.+ring*.13); float level = tone(.03+.85*pitch); vec3 k = mix(dye(pitch*.9),vec3(1.,.85,.65),.18);
    float beat_ = floor(time*3.2), call = step(.55,hash2(vec2(id+beat_*7.,ring+beat_*3.))); float on = step(.3,h)*(.1+2.3*level*level+speech*call*2.3+1.1*echo(r,3.2,1.1)); vec3 c = k*on*smoothstep(.45,.36,f.x)*smoothstep(.43,.33,f.y); vec2 g = vec2(a*r*9.,r*9.); float s = hash2(floor(g)); c += vec3(1.,.9,.7)*step(.94,s)*smoothstep(.25,.1,length(fract(g)-.5))*(.5+1.5*tone(fract(s*31.)*.9)); return c*(.5+1.9*knobs.w)*up_;
}
vec3 sky(vec3 d) { float h = max(d.y,0.); vec3 c = mix(mix(vec3(.05,.075,.13),dye(.6)*.12,.3),vec3(.004,.007,.02),smoothstep(0.,.5,h)); c += stars(d,1.)*smoothstep(0.,.2,h); vec2 w = d.xz/(h+.12); float n = cloud(vec3(w*1.1+s_*.02,2.)); return mix(c,vec3(.05,.065,.1),smoothstep(.52-.12*knobs.y,.75,n)*.8*smoothstep(0.,.15,h)); }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.15+q.x*right+q.y*up), c = sky(rd); float t = .05; bool hit = false; for (int i=0;i<110;i++) { vec3 p = eye+rd*t; float d = world(p); if (d < .0012*t) { hit = true; break; } t += d; if (t > 45. || p.y > 7.5 && rd.y > 0.) break; } if (!hit) t = 1e3; float power = .35+1.5*knobs.w; vec3 beam = mix(vec3(.8,.93,1.),dye(.55),.2);
    if (hit) {
        vec3 p = eye+rd*t; world(p); int id = what; vec2 e = vec2(1.,-1.)*(.0015+.0008*t); vec3 n = normalize(e.xyy*world(p+e.xyy)+e.yyx*world(p+e.yyx)+e.yxy*world(p+e.yxy)+e.xxx*world(p+e.xxx)+1e-9); vec3 moon = normalize(vec3(.5,.55,.65)); float m = max(dot(n,moon),0.);
        // What the ship throws on everything below it.
        float r = length(p.xz); vec3 glow = vec3(0.); for (int i=0;i<6;i++) { float a = float(i)*1.047+s_*.05, x = tone(.05+.15*float(i)); vec3 l = vec3(cos(a)*3.8,HOVER-.6,sin(a)*3.8)-p; float w = dot(l,l); glow += dye(float(i)*.15)*(.2+1.6*x+speech*.8)*max(dot(n,l)/sqrt(w)*.8+.2,0.)/(1.2+w*.33); } glow *= power; glow += beam*gate*(2.5*exp(-r*r*1.1)+.55/(1.+r*r*.8))*(.3+.7*max(n.y,0.));
        if (id == 1) { float a = atan(p.z,p.x)+s_*.03, y = p.y-HOVER; vec2 g = vec2(a*22.,length(p.xz)*4.+y*6.); vec3 base = vec3(.11,.12,.14)*(.6+.7*hash2(floor(g)))*(.7+.6*hash2(floor(g*3.))); c = base*(vec3(.35,.45,.65)*m*1.6+vec3(.05,.06,.09)); c += organ(p,smoothstep(-.25,-.75,n.y)); vec2 w = vec2(a*150.,y*24.); float h = hash2(floor(w)); c += mix(vec3(1.,.75,.42),dye(.5),step(.85,fract(h*17.)))*step(.72,h)*smoothstep(.36,.2,max(abs(fract(w.x)-.5),abs(fract(w.y)-.5)))*step(abs(n.y),.55)*(.25+1.7*tone(fract(h*13.)*.9))*(.5+.6*power); c += beam*gate*step(length(p.xz),1.1)*step(y,-.6)*1.6; }
        else if (id == 2) { float a = atan(p.z+3.,p.x+4.6); vec3 base = vec3(.21,.17,.14)*(.5+.7*puff(vec3(a*9.,p.y*.7,1.))+.3*puff(p*7.)); base = mix(base,vec3(.05,.09,.04),smoothstep(.6,.9,n.y)*.7); c = base*(vec3(.35,.45,.7)*m*1.2+vec3(.03,.04,.07)+glow*3.); }
        else { float road = smoothstep(.36,.33,abs(p.x-.0)); vec3 base = mix(vec3(.17,.14,.1),vec3(.08,.11,.05),puff(vec3(p.xz*1.7,5.)))*(.6+.7*puff(vec3(p.xz*8.,2.))); base = mix(base,vec3(.05),road*.7); c = base*(vec3(.35,.45,.7)*m*.9+vec3(.03,.04,.07)+glow*6.); vec2 g = vec2(abs(p.x)-.36,(fract(p.z*1.4)-.5)/1.4); c += mix(vec3(1.,.6,.25),vec3(.4,.8,1.),step(.5,fract(floor(p.z*1.4)*.5)))*exp(-dot(g,g)*1500.)*(.8+2.*echo(abs(p.z),4.,.8)+tone(.2)); c += beam*gate*exp(-pow((r-.95)*9.,2.))*.6; }
        c = mix(sky(normalize(vec3(rd.x,.03,rd.z)))+vec3(.03,.035,.05)*mood.x,c,exp(-pow(t*.03,1.6)));
    }
    // Haze around the ship takes on its colors. The open gate pours a column of light to the ground.
    { float a = (HOVER+1.7-eye.y)/rd.y, b = -eye.y/rd.y, lo = max(min(a,b),0.), hi = min(max(a,b),min(t,24.)); if (hi > lo) { float part = (hi-lo)/16., grain = fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))); vec3 sum = vec3(0.); for (int i=0;i<16;i++) { vec3 p = eye+rd*(lo+(float(i)+grain)*part); float r = length(p.xz), n = puff(p*1.3+vec3(s_*.06,0.,0.)), under = smoothstep(8.,2.,r)*exp(-max(HOVER-.6-p.y,0.)*.75)*smoothstep(HOVER+.3,HOVER-.5,p.y); float x = atan(p.z,p.x)/TAU*6.; sum += dye(floor(mod(x+s_*.05,6.))*.15)*under*n*(.05+.2*tone(.05+.15*mod(x,6.))+.12*speech)*power*(.5+knobs.y); sum += beam*gate*(exp(-pow(r/(.42+.05*(HOVER-p.y)),4.))*(.35+.5*puff(p*vec3(3.,1.,3.)+vec3(0.,time*.9,0.)))+.05/(r*r+.5))*step(p.y,HOVER-.5); } c += sum*part; } }
    // Scouts.
    for (int i=0;i<14;i++) { float f = float(i), on = i < 3 ? 1. : scouts; if (on < .003) break; float v = s_*(.22+.12*hash(f))+f*2.1; vec3 a = vec3((3.+4.*hash(f+2.))*sin(v),1.1+1.4*hash(f+5.)+.5*sin(v*1.9+f),(2.5+4.*hash(f+8.))*cos(v*.87+f)), b = vec3((3.+4.*hash(f+2.))*sin(v-.06),1.1+1.4*hash(f+5.)+.5*sin((v-.06)*1.9+f),(2.5+4.*hash(f+8.))*cos((v-.06)*.87+f)); vec3 z = pass_(eye,rd,a,b); if (z.y > t || z.y < .3) continue; vec3 k = dye(f*.17); c += on*(vec3(1.)*exp(-z.x*z.x*2600.)*exp(-z.z*8.)*1.8+k*exp(-z.x*z.x*500.)*(1.-z.z)*.9+k*.0015/(z.x*z.x+.008)*(1.-z.z))*(.5+1.1*tone(fract(f*.17)*.9)); }
    c = c/(1.+.12*c); c *= 1.-.45*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class FirstContact:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.speech = self.gate = self.scouts = 0.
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
        self.speech = kit.approach(self.speech, frame.powers[0], step, 0.5)
        self.gate = kit.approach(self.gate, frame.powers[1], step, 1.4)
        self.scouts = kit.approach(self.scouts, frame.powers[2], step, 0.9)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        s = self.s
        turn, far = .42 * math.sin(s * .047), 8.6 + 1.1 * math.sin(s * .037)
        eye = np.array([far * math.sin(turn), .85 + .3 * math.sin(s * .053), far * math.cos(turn)])
        return kit.view_basis(eye, (-.7 + .5 * math.sin(s * .041), 2.65 + .25 * math.sin(s * .031), 0.), (.05 * math.sin(s * .043), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, speech=self.speech, gate=self.gate, scouts=self.scouts, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return FirstContact(ctx, folder)
