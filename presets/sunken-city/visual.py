"""A marble city sleeps on the sea floor, and its crystal still remembers the light."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, wake, levi, foam;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
float box(vec3 p, vec3 b) { p = abs(p)-b; return length(max(p,0.))+min(max(p.x,max(p.y,p.z)),0.); }
float stick(vec3 p, vec3 a, vec3 b, float r0, float r1) { vec3 u = b-a, w = p-a; float h = clamp(dot(w,u)/dot(u,u),0.,1.); return length(w-u*h)-mix(r0,r1,h); }
float smin(float a, float b, float k) { float h = clamp(.5+.5*(b-a)/k,0.,1.); return mix(b,a,h)-k*h*(1.-h); }
// How close a ray passes to a segment, how far along the ray, and where on the segment.
vec3 pass_(vec3 o, vec3 d, vec3 a, vec3 b) { vec3 u = b-a, w = o-a; float du = dot(d,u), dw = dot(d,w), s = clamp((dot(u,w)-du*dw)/max(dot(u,u)-du*du,1e-5),0.,1.), t = max(dot(a+u*s-o,d),0.); return vec3(length(o+d*t-a-u*s),t,s); }
float grain() { return fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))); }
float fluted(vec3 p, float r, float h) { float a = atan(p.z,p.x), d = max(length(p.xz)-r*(1.-.14*p.y/h)+.012*cos(a*14.),abs(p.y-h*.5)-h*.5); d = min(d,box(p-vec3(0.,.05,0.),vec3(r*1.35,.05,r*1.35))); return d; }
float cap(vec3 p, float r, float h) { return box(p-vec3(0.,h,0.),vec3(r*1.35,.06,r*1.35)); }
float sand(vec2 p) { return .35*puff(vec3(p*.4,1.))-.17+.03*sin(p.x*7.+3.*puff(vec3(p,4.)))+.05*puff(vec3(p*2.,2.)); }
float temple(vec3 p) {
    float b = box(p-vec3(0.,1.8,0.),vec3(2.8,2.2,3.7)); if (b > .5) return b; float d = 1e3; for (int i=0;i<3;i++) { float f = float(i); d = min(d,box(p-vec3(0.,.1+.17*f,0.),vec3(2.5-.2*f,.1,3.4-.2*f))); } vec3 q = p; q.y -= .53;
    vec3 a = vec3(abs(p.x)-1.75,q.y,p.z-.7*clamp(round(p.z/.7),-4.,4.)); d = min(d,min(fluted(a,.17,2.),cap(a,.17,2.))); a = vec3(p.x-.875*clamp(round(p.x/.875),-2.,2.),q.y,abs(p.z)-2.8); d = min(d,min(fluted(a,.17,2.),cap(a,.17,2.)));
    float roof = box(q-vec3(0.,2.2,0.),vec3(1.98,.14,3.05)); roof = max(roof,-box(q-vec3(0.,2.2,0.),vec3(1.35,.4,2.4))); float gable = max(max(q.y*.94+abs(p.x)*.34-2.86,2.3-q.y),abs(p.z)-3.1); gable = max(gable,-max(max(q.y*.94+abs(p.x)*.34-2.72,2.2-q.y),abs(p.z)-2.75)); roof = min(roof,gable);
    // Part of the roof has fallen in.
    roof = max(roof,1.15-length(p-vec3(1.1,3.3,.6))-.45*puff(p*2.2)); return min(d,roof);
}
float avenue(vec3 p) { float far = max(abs(abs(p.x)-3.7),max(1.-p.z,p.z-11.)); if (far > .9) return far-.4; float k = clamp(round(p.z/1.7),2.,5.), f = k+9.*step(0.,p.x), h = .7+2.2*hash(f); vec3 q = vec3(abs(p.x)-3.7,p.y+.1,p.z-1.7*k); float d = max(fluted(q,.2,2.9),q.y-h-.25*puff(p*4.)); return hash(f) > .72 ? min(d,cap(q,.2,2.9)) : d; }
float towers(vec3 p) {
    vec2 id = floor((p.xz+vec2(0.,3.))/6.); vec2 g = p.xz+vec2(0.,3.)-(id+.5)*6.; if (abs(id.x+.5) < 1.6 && id.y > -2.5) return 1.2; float h = 2.5+6.*hash2(id+3.), r = length(g), w = 1.+.55*hash2(id+8.), y = p.y; float d = max(r-w,y-h*.45); d = min(d,max(r-w*.72,y-h*.75)); d = min(d,max(r-w*.45,y-h)); d = min(d,length(vec3(g.x,y-h,g.y))-w*.45); d = min(d,max(r-.035,y-h-w*1.1)); for (int i=0;i<2;i++) d = min(d,max(r-w*(1.1-.28*float(i)),abs(y-h*(.45+.3*float(i)))-.08)); return d;
}
const vec3 HEART = vec3(0.,1.55,0.);
float crystal(vec3 p) { p -= HEART+vec3(0.,.08*sin(s_*.5),0.); p.xz *= rot(s_*.3); p = abs(p); return (p.x+p.z+p.y*.5-.3)*.6; }
// Something very old, on its slow way over the roofs.
float beast(vec3 p) { float x = mod(s_*.55,34.)-17.; p -= vec3(x*1.,9.1+(1.-levi)*8.,-4.5); p.y -= .45*sin(p.x*.55-s_*.7); p.z -= .7*sin(p.x*.38-s_*.45); float a = clamp(p.x,-7.,3.2), w = .06+.8*smoothstep(-7.,.5,a)*(1.-.5*smoothstep(1.4,3.6,a)); float r = length(vec3((p.x-a)*.8,p.y,p.z)); if (r > 3.) return (r-2.2)*.6; float d = r-w; vec3 q = vec3(p.x,p.y,abs(p.z)); vec3 f = q-vec3(.8,-.25,.5); f.y += .3*sin(s_*.7)*f.z; f.x += f.z*f.z*.35; d = smin(d,(length(vec3(f.x*1.9,f.y*6.,max(f.z-.2,0.)*.42))-.75)*.3,.2); f = vec3(p.x+7.1,p.y,abs(p.z)); f.x += f.z*f.z*.5; d = smin(d,(length(vec3(f.x*2.2,f.y*7.,f.z*.6))-.7)*.3,.25); return d*.6; }
int what;
float world(vec3 p) { float d = p.y > .8 ? p.y*.8-.2 : (p.y-sand(p.xz))*.8, a = min(temple(p),avenue(p))*.85; what = 0; if (a < d) { d = a; what = 1; } a = towers(p)*.65; if (a < d) { d = a; what = 2; } a = crystal(p); if (a < d) { d = a; what = 3; } if (levi > .003) { a = beast(p); if (a < d) { d = a; what = 4; } } return d; }
vec3 sea() { return mix(vec3(.02,.17,.25),dye(.52)*.2,.35); }
vec3 beam() { return mix(vec3(.6,.95,1.),dye(.5),.2); }
vec3 heart() { return mix(vec3(1.,.66,.25),dye(.1),.4); }
float ripple(vec3 p) { vec2 g = p.xz+p.y*vec2(.4,.15); float a = abs(2.*puff(vec3(g*1.5,s_*.42))-1.), b = abs(2.*puff(vec3(g*2.3+5.,s_*.55+3.))-1.); return pow(1.-min(a+.3*b,1.),7.)*2.2; }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.25+q.x*right+q.y*up); float power = .35+1.4*knobs.w, thick = .035+.085*knobs.y, t = .05, g = grain(); vec3 back = sea()*(.32+1.35*smoothstep(-.35,.95,rd.y))*(.6+.6*power), c = back; c += beam()*pow(max(rd.y,0.),5.)*.6*power; bool hit = false;
    for (int i=0;i<100;i++) { vec3 p = eye+rd*t; float d = world(p); if (d < .0012*t) { hit = true; break; } t += d; if (t > 38. || p.y > 12. && rd.y > 0.) break; } if (!hit) t = 1e3;
    if (hit) {
        vec3 p = eye+rd*t; world(p); int id = what; vec2 e = vec2(1.,-1.)*(.001+.0006*t); vec3 n = normalize(e.xyy*world(p+e.xyy)+e.yyx*world(p+e.yyx)+e.yxy*world(p+e.yxy)+e.xxx*world(p+e.xxx)+1e-9), L = normalize(vec3(-.36,1.,-.14)); float lit = max(dot(n,L),0.), shade = 1.; if (lit > 0.) { float s = .08; for (int i=0;i<10;i++) { float h = world(p+n*.02+L*s); shade = min(shade,h*7./s); if (h < .002) { shade = 0.; break; } s += clamp(h,.08,.7); if (s > 7.) break; } }
        float ao = clamp(world(p+n*.3)/.2,.25,1.); vec3 base = id == 0 ? vec3(.52,.47,.36)*(.7+.5*puff(p*6.)) : id == 4 ? vec3(.1,.17,.21) : vec3(.56,.58,.53)*(.62+.55*cloud(p*1.7)); if (id == 1 || id == 2) { float moss = smoothstep(.42,.72,cloud(p*1.1+4.)+.2*n.y); base = mix(base,mix(vec3(.1,.22,.12),dye(.3)*.3,.3)*(.5+puff(p*11.)),moss*.75); }
        c = base*(beam()*(lit*shade*(.65+1.3*ripple(p)))*power*1.6+sea()*(2.3+1.4*n.y)*ao); vec3 l = HEART-p; float r = dot(l,l), glow = .3+1.1*mood.x+2.4*wake; c += base*heart()*glow*max(dot(n,l)/sqrt(r)*.75+.25,0.)*1.9/(.5+r*.55);
        // Inlaid lines of light. They wake from the crystal outward.
        if (id < 3) { float reach = smoothstep(0.,1.,wake*1.3-length(p.xz)*.025), pitch = id == 2 ? fract(hash2(floor((p.xz+vec2(0.,3.))/6.))+p.y*.07) : clamp(length(p.xz)*.12,0.,.95), level = tone(.04+.85*pitch), line = 0.; if (id == 0) { float w = length(p.xz); line = smoothstep(.05,.02,abs(abs(p.x)-1.1))*step(3.6,p.z)+smoothstep(.06,.02,abs(w-4.9))*step(p.z,3.); } else if (id == 1) line = smoothstep(.035,.012,abs(p.y-2.73))+smoothstep(.02,.008,abs(p.y-.43)); else { vec2 v = vec2(atan(mod(p.z+3.,6.)-3.,mod(p.x,6.)-3.)*4.5,p.y*2.6), o = abs(fract(v)-.5); line = step(.5,hash2(floor(v)))*smoothstep(.34,.2,max(o.x*1.5,o.y))*step(abs(n.y),.5)*.8; } c += mix(heart(),dye(.4+pitch*.4),.5)*line*(reach*(.45+2.4*level)+.06+.35*level*mood.x+.3*echo(length(p.xz),2.2,.8)); }
        if (id == 3) c = heart()*(.55+glow*.55)*(.55+.6*pow(1.-abs(dot(n,rd)),2.))+vec3(.8)*pow(max(dot(reflect(rd,n),L),0.),20.); if (id == 4) { float spot = smoothstep(.62,.7,puff(p*3.)); c += heart()*spot*(.1+.6*tone(.1+.05*mod(p.x,14.))); }
        c = mix(back,c,exp(-t*thick));
    }
    // Shafts of light from the surface, and the glow around the crystal.
    { float end = min(t,17.), part = end/18.; vec3 sum = vec3(0.); for (int i=0;i<18;i++) { vec3 p = eye+rd*(float(i)+g)*part; vec2 v = p.xz+p.y*vec2(.36,.14); float w = smoothstep(.5,.78,puff(vec3(v*1.15,s_*.16))*.7+puff(vec3(v*2.7,s_*.23+4.))*.3); sum += beam()*w*exp(-(9.-p.y)*.1)*.14*power*(.8+.5*mood.x); vec3 l = p-HEART; sum += heart()*(.012+.045*mood.x+.12*wake)/(.16+dot(l,l)); } c += sum*part*(.4+.9*knobs.y); }
    // A school of small fish, turning together.
    for (int i=0;i<26;i++) { float f = float(i), v = s_*.21+.045*f; vec3 o = (vec3(hash(f),hash(f+31.),hash(f+67.))-.5)*vec3(1.6,.8,1.6), a = vec3(3.6*cos(v),1.9+.5*sin(v*1.7),3.9*sin(v))+o, b = a+normalize(vec3(-sin(v),.1*cos(v*1.7),cos(v)))*.13; vec3 z = pass_(eye,rd,a,b); if (z.y > t || z.y < .4) continue; float w = .017*sin(3.1416*min(z.z*.9+.12,1.)); c = mix(c,mix(back,beam()*(.35+.5*pow(.5+.5*sin(v*3.+f+s_),4.)),exp(-z.y*thick)),smoothstep(w+.0025*z.y*.4,w,z.x)*.9); }
    if (foam > .003) for (int i=0;i<34;i++) { float f = float(i), h = hash(f+5.), y = fract(time*(.09+.07*h)+hash(f)); vec3 o = vec3((hash(f+11.)-.5)*8.+.12*sin(time*2.+f),y*7.-.2,(hash(f+17.)-.5)*7.+1.)-eye; float z = dot(o,rd), size = (.03+.075*h*h)*(.6+.6*y); if (z < .3 || z > t) continue; vec3 v = rd*z-o; float r = length(v)/size; if (r < 1.15) { float rim = smoothstep(.55,.98,r)*smoothstep(1.12,1.,r); c += foam*(beam()*rim*.65+vec3(1.)*exp(-dot(vec2(dot(v,right),dot(v,up))/size-vec2(-.4,.45),vec2(dot(v,right),dot(v,up))/size-vec2(-.4,.45))*22.)*.9+dye(h)*rim*tone(h*.9)*.8)*exp(-z*thick); } }
    c = c/(1.+.12*c); c *= 1.-.5*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class SunkenCity:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.wake = self.levi = self.foam = 0.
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
        self.wake = kit.approach(self.wake, frame.powers[0], step, 2.0)
        self.levi = kit.approach(self.levi, frame.powers[1], step, 2.4)
        self.foam = kit.approach(self.foam, frame.powers[2], step, 1.0)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        s = self.s
        turn, far = .3 * math.sin(s * .047), 7.3 + .8 * math.sin(s * .037)
        eye = np.array([far * math.sin(turn), 1.25 + .4 * math.sin(s * .053), far * math.cos(turn)])
        return kit.view_basis(eye, (.4 * math.sin(s * .041), 2.05 + .2 * math.sin(s * .031), 0.), (.04 * math.sin(s * .043), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, wake=self.wake, levi=self.levi, foam=self.foam, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return SunkenCity(ctx, folder)
