"""A turtle older than the stars swims between them with a whole world on its back."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, living, rain, night;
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
const vec3 SUN = normalize(vec3(.55,.62,.55));
int part;
float ell(vec3 p, vec3 r) { float k = length(p/r); return k*(k-1.)/max(length(p/(r*r)),1e-4); }
// Six-sided plates on the shell: distance to the nearest edge, and the plate's number.
vec3 plates(vec2 p) { p *= 1.55; vec2 r = vec2(1.,1.732), a = mod(p,r)-r*.5, b = mod(p-r*.5,r)-r*.5, g = dot(a,a) < dot(b,b) ? a : b, id = p-g; vec2 q = abs(g); return vec3(.5-max(q.x,dot(q,vec2(.5,.866))),id); }
float land(vec2 p) { float r = length(p), n = puff(vec3(p*2.1+3.,1.))*.6+puff(vec3(p*4.7,2.))*.28+puff(vec3(p*10.,3.))*.12; return 2.1*pow(max(n-.47+.1*(1.-r),0.),1.25)*smoothstep(1.75,1.2,r); }
const float RIM = 1.8, SEA = 1.3;
float turtle(vec3 p) {
    float sway = sin(s_*.62), d, c; part = 0; vec3 q = vec3(p.xy,abs(p.z)); d = ell(p-vec3(0.,.28,0.),vec3(2.25,.86,1.75)); vec3 h = plates(p.xz); d -= .055*smoothstep(0.,.13,h.x)*smoothstep(.1,.35,p.y); d = max(d,-.02-p.y+.1*p.x*p.x*.1)*.8; c = ell(p-vec3(0.,.04,0.),vec3(2.42,.17,1.93)); d = smin(d,c*.8,.1); c = ell(p-vec3(0.,-.06,0.),vec3(2.,.36,1.5))*.8; if (c < d) { d = c; part = 1; }
    // Head and neck reach forward and nod slowly.
    vec3 o = vec3(3.05,.24+.1*sin(s_*.31),.22*sin(s_*.23)); c = stick(p,vec3(1.7,.02,0.),o,.42,.3); vec3 v = p-o; v.xy *= rot(.12*sin(s_*.31)); c = smin(c,ell(v-vec3(.2,.04,0.),vec3(.52,.34,.34)),.15); c = smin(c,ell(v-vec3(.58,-.04,0.),vec3(.24,.19,.2)),.12); c = max(c,-(abs(v.y+.1-.05*v.x)-.008+step(v.x,.35))); c = smin(c,length(vec3(v.x-.3,v.y-.16,abs(v.z)-.24))-.095,.05); if (c < d) { d = c; part = 1; } c = length(vec3(v.x-.335,v.y-.165,abs(v.z)-.275))-.075; if (c < d) { d = c; part = 2; }
    // Flippers beat like wings.
    for (int i=0;i<2;i++) { vec3 a = i == 0 ? vec3(1.35,0.,1.25) : vec3(-1.6,-.02,1.05); float beat_ = i == 0 ? sway : sin(s_*.62+1.4); vec3 w = q-a; w.yz *= rot(-(i == 0 ? .5 : .22)*beat_); w.xz *= rot(i == 0 ? .55+.18*cos(s_*.62) : .75); float l = i == 0 ? 2.3 : 1.05, u = clamp(w.z/l,0.,1.); w.y -= (i == 0 ? .35 : .1)*beat_*u*u; w.x += .42*u*u*l*.45; c = max(length(vec2(w.x*(.5+.0*u),w.y*2.6))-(i == 0 ? .3 : .24)*sqrt(max(1.-u*u,.0))*(.7+.6*sin(3.14*min(u*1.2+.15,1.)))-.012,-w.z-.2); c = max(c,w.z-l); c = smin(c*.42,length(w)-.3,.18); if (c < d) { d = c; part = 1; } }
    c = stick(p,vec3(-2.1,0.,0.),vec3(-2.9,-.08+.07*sway,.1*sin(s_*.4)),.13,.015); if (c < d) { d = c; part = 1; }
    // The world: a disc of sea and land, with cliffs beneath it.
    float r = length(p.xz); c = max(r-RIM-.05*puff(vec3(p.xz*5.,p.y*3.))-.22*(p.y-SEA),max(p.y-SEA,.62-p.y))*.8; if (c < d) { d = c; part = 3; } if (r < RIM && p.y < 2.3 && p.y > .9) { c = max(max((p.y-SEA-land(p.xz)+.012)*.42,r-RIM),SEA-.2-p.y); if (c < d) { d = c; part = 4; } } return d;
}
vec3 gold() { return mix(vec3(1.,.8,.5),dye(.1),.2); }
vec3 aqua() { return mix(vec3(.25,.9,.95),dye(.5),.45); }
vec3 space(vec3 d) { float a = cloud(d*2.4+3.), b = cloud(d*5.3+a*1.7), k = exp(-pow(dot(d,normalize(vec3(.25,.85,-.3)))*2.3+.35*(a-.5),2.)); vec3 c = vec3(.004,.007,.02)+mix(vec3(.12,.05,.25),dye(.78)*.4,.45)*pow(b,1.6)*k*(.4+1.9*knobs.y)+mix(vec3(.02,.12,.24),dye(.55)*.3,.4)*pow(a,2.2)*(.25+1.1*knobs.y); c *= 1.-.65*smoothstep(.52,.72,cloud(d*3.7+8.))*k; float band = k*pow(puff(d*31.),3.); return c+stars(d,1.2)+vec3(.8,.85,1.)*band*.16*(.6+mood.z); }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.95+q.x*right+q.y*up), c = space(rd); float glow = .3+1.4*knobs.w, t = 1., g = grain(); bool hit = false; for (int i=0;i<100;i++) { vec3 p = eye+rd*t; float d = turtle(p); if (d < .001*t) { hit = true; break; } t += d; if (t > 16.) break; } if (!hit) t = 1e3; vec3 lamp = vec3(2.1*sin(s_*.17),2.75+.25*sin(s_*.11),2.1*cos(s_*.17)); float day = 1.-.93*night;
    if (hit) {
        vec3 p = eye+rd*t; turtle(p); int id = part; if (id == 3 && p.y > SEA-.03 && length(p.xz) < RIM) id = 4; vec2 e = vec2(1.,-1.)*(.0012+.0006*t); vec3 n = normalize(e.xyy*turtle(p+e.xyy)+e.yyx*turtle(p+e.yyx)+e.yxy*turtle(p+e.yxy)+e.xxx*turtle(p+e.xxx)+1e-9); vec3 m = reflect(rd,n); float lit = max(dot(n,SUN),0.), rim = pow(1.-max(dot(n,-rd),0.),3.), shade = 1.; if (lit > 0.) { float s = .04; for (int i=0;i<16;i++) { float h = turtle(p+n*.02+SUN*s); shade = min(shade,h*10./s); if (h < .002) { shade = 0.; break; } s += clamp(h,.04,.4); if (s > 4.) break; } } vec3 light = vec3(1.,.93,.84)*lit*shade*1.5*mix(1.,.3,night)+vec3(.2,.26,.44)*(.8+.4*n.y)+aqua()*rim*.25; vec3 base;
        if (id == 0) { vec3 h = plates(p.xz); float pitch = clamp(length(h.yz)*.21,0.,.95), level = tone(.04+pitch), ring_ = .5+.5*cos(h.x*46.); base = mix(vec3(.3,.2,.11),vec3(.14,.17,.12),puff(p*3.))*(.55+.35*ring_*smoothstep(.0,.2,h.x)+.4*puff(p*13.)); base *= smoothstep(0.,.05,h.x)*.6+.4; c = base*light*1.7; float vein = smoothstep(.05,.0,h.x)*step(.08,p.y); c += mix(aqua(),dye(.4+pitch*.5),.6)*glow*(vein*(.12+1.7*level*level+living*(.5+1.5*level))+living*(.18+.75*level)*pow(ring_,6.)*smoothstep(.02,.1,h.x)+echo(length(p.xz),2.6,.7)*vein*.6); if (living > .003 && h.x > .06) c += stars(normalize(p*vec3(1.,.6,1.)+.2),3.)*living*2.5; }
        else if (id == 1) { float scale_ = pow(1.-abs(2.*puff(p*7.)-1.),5.), spot = smoothstep(.55,.68,puff(p*2.6+5.)); base = mix(vec3(.13,.24,.2),dye(.42)*.25,.3)*(.6+.6*puff(p*5.)); base = mix(base,vec3(.34,.38,.24),smoothstep(-.1,-.35,p.y)*.6); base *= 1.-.45*scale_; c = base*light*1.7; c += aqua()*glow*(spot*(.05+.8*tone(.12+.1*abs(p.x)))*.7+rim*.12+living*spot*.5); }
        else if (id == 2) { c = vec3(.01,.012,.015)+space(m)*1.4+vec3(1.)*pow(max(dot(m,SUN),0.),60.)*1.5+gold()*.12*(.6+mood.x); }
        else { vec2 w = p.xz; float r = length(w), h = land(w), y = p.y-SEA; vec3 l = lamp-p; float near_ = max(dot(n,normalize(l)),0.)*1.7*day; vec3 sun = gold()*near_+vec3(.16,.2,.36)*(1.-.5*night)+vec3(.45,.55,.9)*night*.35*max(n.y,0.);
            if (id == 3) { base = mix(vec3(.3,.21,.15),vec3(.18,.15,.14),step(.5,fract(p.y*8.+puff(p*3.))))*(.6+.7*puff(p*8.)); c = base*(light*1.2+sun*.4); float fall = smoothstep(.45,.75,puff(vec3(atan(p.z,p.x)*9.,p.y*.8+s_*.55,1.))); c = mix(c,vec3(.55,.75,.85)*(light+.25)+aqua()*.12*glow,fall*smoothstep(.6,1.,p.y)*.85); }
            else if (h < .02) { n = normalize(vec3((puff(vec3(w*9.,s_*.3))-.5)*.35,1.,(puff(vec3(w*9.+5.,s_*.3))-.5)*.35)); m = reflect(rd,n); base = mix(vec3(.02,.16,.26),vec3(.08,.4,.42),smoothstep(.0,.02,h+.008)); c = base*sun*1.5+space(m)*.35+gold()*pow(max(dot(m,normalize(l)),0.),50.)*1.6*day; c += vec3(.8)*smoothstep(.0,.07,.07-abs(h-.012)*9.)*.12*sun; c += aqua()*echo(r,1.8,.8)*.25*glow; }
            else { base = mix(vec3(.55,.47,.3),mix(vec3(.09,.22,.06),vec3(.2,.27,.09),puff(vec3(w*9.,1.))),smoothstep(.02,.05,h)); base = mix(base,vec3(.3,.26,.24),smoothstep(.2,.34,h+.12*(1.-n.y))); base = mix(base,vec3(.95),smoothstep(.38,.46,h+.05*n.y)); c = base*sun*1.35; vec2 k = w*30.; float x = hash2(floor(k)); vec2 o = fract(k)-.5; c += mix(vec3(1.,.72,.35),dye(.1+x*.4),.25)*smoothstep(.3,.1,length(o))*step(.72,x)*smoothstep(.16,.06,h)*night*(.5+2.2*tone(fract(x*17.)*.9)); }
            // Small clouds drift over the little world.
            float k = smoothstep(.55,.75,cloud(vec3(w*2.3+vec2(s_*.05,0.),6.))); c = mix(c,vec3(.85,.88,.95)*(sun*.8+.06),k*.6*step(3.5,float(id))); }
    }
    // Water pours over the edge and turns to mist. A small sun and moon keep the days.
    { float a = dot(rd.xz,rd.xz), b = dot(eye.xz,rd.xz), rr = 1.9; float s = b*b-a*(dot(eye.xz,eye.xz)-rr*rr); if (s > 0.) for (int i=0;i<2;i++) { float z = (-b+(i == 0 ? -1. : 1.)*sqrt(s))/a; vec3 p = eye+rd*z; if (z < 0. || z > t || p.y > SEA || p.y < -.1) continue; float w = atan(p.z,p.x), n = puff(vec3(w*11.,p.y*.7+s_*.6,2.))*.6+puff(vec3(w*29.,p.y*1.6+s_*1.1,4.))*.4; float f = smoothstep(.42,.75,n)*smoothstep(-.1,.75,p.y)*smoothstep(SEA+.01,SEA-.05,p.y); c += (vec3(.5,.68,.8)*.42+aqua()*glow*(.1+.7*tone(fract(w/TAU+1.)*.9)))*f*(.6+.4*day); } }
    for (int i=0;i<2;i++) { vec3 a = i == 0 ? lamp : vec3(-lamp.x,lamp.y,-lamp.z), o = a-eye; float z = dot(o,rd), r = length(o-rd*z); if (z > t) continue; vec3 k = i == 0 ? gold()*day : vec3(.7,.8,1.); c += (vec3(1.)*.5+k)*smoothstep(i == 0 ? .1 : .075,i == 0 ? .085 : .065,r)*(i == 0 ? 1.3*day : .5+.3*puff((o-rd*z)*40.))+k*(i == 0 ? .012 : .0025+.004*night)/(r*r+.02)*(.7+.6*mood.x); }
    if (rain > .003) for (int i=0;i<16;i++) { float f = float(i), v = time*(.22+.14*hash(f))+hash(f+2.), id = floor(v), u = fract(v); vec3 a = vec3((hash(id+f*3.)-.5)*16.+7.,(hash(id+f*5.)-.3)*9.+5.,-3.-7.*hash(id+f*7.)), w = normalize(vec3(-1.,-.5,.12)), b = a+w*u*15.; vec3 z = pass_(eye,rd,b,b-w*1.9); if (z.y > t) continue; c += rain*(vec3(1.,.95,.85)*exp(-z.x*z.x*3500.)*2.+mix(aqua(),dye(hash(f)),.5)*exp(-z.x*z.x*260.)*.7)*(1.-z.z)*sin(3.1416*u); }
    c = c/(1.+.12*c); c *= 1.-.5*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class WorldTurtle:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.living = self.rain = self.night = 0.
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
        pace = .25 + 1. * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.living = kit.approach(self.living, frame.powers[0], step, 1.4)
        self.rain = kit.approach(self.rain, frame.powers[1], step, 0.9)
        self.night = kit.approach(self.night, frame.powers[2], step, 2.2)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        s = self.s
        turn, far = .55 + .8 * math.sin(s * .037), 6.7 + .7 * math.sin(s * .029)
        eye = np.array([far * math.sin(turn) + .4, 3.5 + .9 * math.sin(s * .041), far * math.cos(turn)])
        return kit.view_basis(eye, (.35 + .3 * math.sin(s * .031), .85 + .1 * math.sin(s * .027), 0.), (.08 * math.sin(s * .033), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, living=self.living, rain=self.rain, night=self.night, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return WorldTurtle(ctx, folder)
