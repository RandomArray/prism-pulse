"""A ship lost for three hundred years still sails when the moon is high."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, veil, bolt, grip;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
float box(vec3 p, vec3 b) { p = abs(p)-b; return length(max(p,0.))+min(max(p.x,max(p.y,p.z)),0.); }
float stick(vec3 p, vec3 a, vec3 b, float r0, float r1) { vec3 u = b-a, w = p-a; float h = clamp(dot(w,u)/dot(u,u),0.,1.); return length(w-u*h)-mix(r0,r1,h); }
float smin(float a, float b, float k) { float h = clamp(.5+.5*(b-a)/k,0.,1.); return mix(b,a,h)-k*h*(1.-h); }
vec3 stars(vec3 d, float size) {
    vec3 c = vec3(0.); for (int k=0;k<3;k++) { float f = float(k); vec3 g = d*(38.+40.*f), i = floor(g), o = fract(g)-.5; float h = hash3(i+f*9.); if (h < .94) continue; o -= (vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.6; float r = length(o-d*dot(o,d)), big = pow(fract(h*911.),7.); c += mix(vec3(.65,.8,1.),vec3(1.,.75,.5),fract(h*47.))*exp(-r*r*(1500.-900.*big)/size)*(.3+2.2*big)*(.7+.7*tone(fract(h*7.)*.9)); } return c;
}
float grain() { return fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))); }
const vec3 MOON = normalize(vec3(-.32,.36,-1.));
float swell() { return .45+.9*knobs.y+.5*bolt; }
float sea(vec2 p, int n) { float h = 0., a = .16*swell(), f = .55; vec2 d = vec2(.8,.6); for (int i=0;i<n;i++) { float w = dot(p,d)*f+s_*(.55+.35*float(i))+1.3*sin(dot(p,vec2(-d.y,d.x))*f*.6+float(i)); h += a*(1.-pow(abs(sin(w*.5)),.8)*1.6+.3); a *= .52; f *= 1.75; d = vec2(d.x*.72-d.y*.69,d.x*.69+d.y*.72); } return h; }
vec3 aboard(vec3 p) { p.y -= .16+.1*swell()*sin(s_*.62); p.xy *= rot(.055*swell()*sin(s_*.55+.8)); p.yz *= rot(.07*swell()*sin(s_*.43)); return p; }
int part;
float vessel(vec3 p) {
    float b = box(p-vec3(.2,1.35,0.),vec3(2.7,1.95,1.)); if (b > .5) return b; float t = p.x/2., az = abs(p.z), top = .16+.2*t*t+.27*smoothstep(-.52,-.56,t)+.1*smoothstep(.6,.64,t), w = .47*(1.-pow(clamp(t*.5+.5,0.,1.),5.))*smoothstep(-1.35,-.6,t)*sqrt(clamp((p.y+.62+.25*t*t)/.75,0.,1.));
    float d = max(max(az-w,p.y-top),max(-.6-p.y,abs(p.x)-2.02))*.55; d = max(d,-max(max(az-w+.045,abs(p.x)-1.9),top-.085-p.y)*.6); part = 0; float c = abs(p.y-top+.03)-.018; c = max(c,abs(az-w)-.03); c = max(c,abs(p.x)-2.)*.6; if (c < d) { d = c; part = 1; }
    c = stick(p,vec3(1.8,.35,0.),vec3(2.95,.8,0.),.035,.015);
    for (int i=0;i<3;i++) {
        float m = float(i), x = -1.15+1.12*m, h = i == 1 ? 3.05 : i == 0 ? 2.45 : 2.7; vec3 q = p-vec3(x,0.,0.); c = min(c,max(length(q.xz)-.034*(1.-.18*q.y),max(-q.y,q.y-h))); c = min(c,max(length(vec2(q.x,q.y-h*.62))-.07,abs(q.y-h*.62)-.025)); c = min(c,(abs(az-.36*(1.-q.y/(h*.95))-.02)+abs(abs(q.x)-.05))*.55+.004+step(h*.9,q.y)*.3);
        for (int j=0;j<3;j++) { float f = float(j), y0 = h*(.2+.25*f), y1 = y0+h*.225, half_ = .74-.15*f-.06*abs(m-1.); c = min(c,stick(vec3(q.x-.03,q.y,az),vec3(0.,y1,0.),vec3(0.,y1,half_+.05),.018,.01)); float v = clamp((q.y-y0)/(y1-y0),0.,1.), wide = half_*(1.08-.12*v), belly = .2*(.7+.3*sin(s_*.7+m+f))*(1.-pow(az/wide,2.))*sin(3.14*clamp(v*.85+.08,0.,1.)); float s = max(max(abs(q.x-.05-belly)-.007,az-wide),max(y0-q.y,q.y-y1)); float rag = puff(vec3(q.y*5.+m*3.,p.z*5.,f*4.+m)); s = max(s,(rag-.68+.1*(1.-v))*.35); s *= .6; if (s < d) { d = s; part = 2; } }
    }
    vec2 g = vec2(p.x-1.45,p.y); { float s = max(max(abs(p.z-.05*sin(g.x*3.))-.007,.42+g.x*.22-p.y),p.y-2.35+g.x*1.42); s = max(s,-(p.x-1.32-.12*p.y))*.6; if (s < d) { d = s; part = 2; } } if (c < d) { d = c; part = 1; }
    c = min(length(p-vec3(-2.08,.72,0.))-.065,length(vec3(p.x+1.95,p.y-.66,az-.3))-.045); if (c < d) { d = c; part = 3; } return d;
}
float kraken(vec3 p) { float d = 1e3; if (length(p.xz) > 4.6) return length(p.xz)-4.2; for (int i=0;i<6;i++) { float f = float(i), a = f*1.0472+.35, tall = (3.+1.5*hash(f))*grip, y = p.y+.5; if (tall < .05) continue; vec2 o = vec2(cos(a)*3.1,sin(a)*2.05), in_ = -normalize(o); float v = clamp(y/tall,0.,1.); vec2 c = o+in_*(.2+1.15*v*v*v)+.24*vec2(sin(y*2.1-s_*.9+f*2.),cos(y*1.8-s_*.75+f))*v; float r = .29*(1.-.88*v); vec2 q = p.xz-c; float s = length(vec3(q,max(y-tall,0.)))-r; float side = dot(normalize(q+1e-4),in_); s -= .028*smoothstep(.55,.9,side)*(1.-v)*pow(.5+.5*cos(y*26.),2.); d = min(d,s*.62); } return d; }
int what;
float solid(vec3 p) { float d = vessel(aboard(p)); what = 1; if (grip > .003) { float k = kraken(p); if (k < d) { d = k; what = 2; } } return d; }
vec3 pale() { return mix(vec3(.75,.85,1.),dye(.58),.18); }
vec3 ghost() { return mix(vec3(.25,1.,.72),dye(.42),.5); }
vec3 lamp() { return mix(vec3(1.,.65,.25),dye(.08),.3); }
float strike() { float x = time*.8, i = floor(x); return bolt*step(.35,hash(i))*exp(-fract(x)*4.)*smoothstep(0.,.05,fract(x)); }
vec3 sky(vec3 d) {
    float h = max(d.y,0.), m = dot(d,MOON), power = .4+1.3*knobs.w; vec3 c = mix(mix(vec3(.05,.085,.13),dye(.55)*.14,.3),vec3(.006,.012,.03),smoothstep(0.,.6,h)); float disc = smoothstep(.9973,.9977,m); c += stars(d,1.)*smoothstep(.05,.3,h)*(1.-disc); vec3 face = pale()*(.65+.6*puff(d*42.)-.25*smoothstep(.5,.7,puff(d*19.+3.))); c = mix(c,face*1.35*power,disc); c += pale()*(pow(max(m,0.),250.)*.4+pow(max(m,0.),18.)*.16)*power; vec2 w = d.xz/(h+.14); float n = cloud(vec3(w*.62+s_*vec2(.02,.006),4.)), k = smoothstep(.5-.12*bolt,.74,n)*smoothstep(.0,.12,h); vec3 lit = mix(vec3(.035,.05,.08),pale()*.62*power,pow(max(m,0.),9.)*(1.-smoothstep(.55,.8,n)*.7)); lit += vec3(.6,.7,1.)*strike()*(.25+1.2*exp(-abs(atan(d.x,-d.z)-(hash(floor(time*.8)+4.)-.5)*1.6)*3.)); c = mix(c,lit,k*.88);
    if (bolt > .003) { float i = floor(time*.8), a = atan(d.x,-d.z)-(hash(i+4.)-.5)*1.6, y = d.y; a -= .17*(puff(vec3(y*12.,i*3.1,1.))-.5)+.05*(puff(vec3(y*45.,i*5.3,2.))-.5); c += vec3(.75,.85,1.)*strike()*(exp(-abs(a)*420.)*3.+.25*exp(-abs(a)*30.)); } return c;
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.5+q.x*right+q.y*up), c = sky(rd); float power = .4+1.3*knobs.w, t = .3, g = grain(); bool hit = false, water = false; for (int i=0;i<95;i++) { vec3 p = eye+rd*t; float a = solid(p)*.9, b = p.y > .75 ? p.y-.55 : (p.y-sea(p.xz,3))*.75, d = min(a,b); if (d < .001*t) { hit = true; water = b < a; break; } t += d; if (t > 40. || p.y > 3.6 && rd.y > 0.) break; } if (!hit) { t = 1e3; if (rd.y < 0.) { t = eye.y/-rd.y; hit = water = true; } }
    vec3 flash = vec3(.6,.7,1.)*strike();
    if (hit) {
        vec3 p = eye+rd*t; if (!water) solid(p); int id = what, pc = part; if (water) {
            float e = .012+.006*t, h = sea(p.xz,6); vec3 n = normalize(vec3(h-sea(p.xz+vec2(e,0.),6),e,h-sea(p.xz+vec2(0.,e),6))); float fine = 1./(1.+t*.12); n.xz += (vec2(puff(vec3(p.xz*3.1,s_*.5)),puff(vec3(p.xz*3.1+7.,s_*.5)))-.5)*.42*fine+(vec2(puff(vec3(p.xz*9.,s_*.8)),puff(vec3(p.xz*9.+5.,s_*.8)))-.5)*.32*fine; n = normalize(n); if (dot(n,rd) > -.02) n = normalize(n-rd*(dot(n,rd)+.02)); vec3 m = reflect(rd,n); m.y = abs(m.y); float f = .03+.97*pow(1.-max(dot(n,-rd),0.),5.); c = mix(mix(vec3(.008,.03,.04),dye(.5)*.05,.3),sky(m)*.8,f); c += pale()*pow(max(dot(m,MOON),0.),220.)*1.6*power;
            // The hull's reflection, and light it lays on the water.
            float s = .05, near_ = 9.; if (length(p.xz) < 7.) for (int i=0;i<22;i++) { float d = vessel(aboard(p+m*s)); near_ = min(near_,d); if (d < .01) break; s += max(d,.03); if (s > 5.) break; } if (near_ < .012) c = mix(c,part == 2 ? ghost()*(.12+.3*veil)+pale()*.05 : vec3(.012,.018,.022),f*.85+.1); vec3 v = p-vec3(0.,.8,0.); float r = dot(v*vec3(.6,1.,1.),v); c += ghost()*(.05+.32*veil+.06*mood.x)*(f*1.2+.05)*2./(1.+r); v = p-vec3(-2.2,.8,0.); c += lamp()*(.3+.6*mood.z)*(f+.05)/(.4+dot(v,v));
            // Sea fire: tiny living lights in the crests and the wake, one color for each pitch.
            float crest = smoothstep(.12,.42,h/swell()*1.6), wake = exp(-pow((abs(p.z)-.45-.16*max(1.9-p.x,0.))*2.6,2.))*smoothstep(2.2,1.4,p.x)*exp(-max(-p.x,0.)*.12), foam = puff(vec3(p.xz*6.,s_*.3))*puff(vec3(p.xz*13.,s_*.4)); float pitch = fract(length(p.xz)*.09); c += dye(.4+.25*pitch)*(crest*.35+wake*1.5)*smoothstep(.2,.45,foam)*(.12+1.7*tone(.05+.8*pitch))+pale()*(wake*.3+crest*.05)*smoothstep(.28,.5,foam)*power*.6; c += ghost()*echo(length(p.xz),6.,.6)*.1*(crest+wake+.15); c += flash*(.05+f*.4);
        } else {
            vec2 e = vec2(1.,-1.)*(.001+.0006*t); vec3 n = normalize(e.xyy*solid(p+e.xyy)+e.yyx*solid(p+e.yyx)+e.yxy*solid(p+e.yxy)+e.xxx*solid(p+e.xxx)+1e-9), v = aboard(p); float lit = max(dot(n,MOON),0.), rim = pow(1.-max(dot(n,-rd),0.),3.); vec3 amb = vec3(.085,.12,.185)*(.8+.4*n.y)+flash*(.4+.6*max(n.z,0.)), light = pale()*lit*1.5*power+amb*1.7;
            if (id == 2) { float spot = puff(p*5.); vec3 skin = mix(vec3(.3,.1,.16),dye(.9)*.4,.4)*(.6+.8*spot); c = skin*light*1.6+pale()*pow(max(dot(reflect(rd,n),MOON),0.),30.)*.9*power+rim*vec3(.1,.16,.22); c += dye(.45+.2*p.y)*smoothstep(.6,.72,spot)*(.1+1.3*tone(.1+.25*p.y)); }
            else if (pc == 2) { float weave = .75+.3*puff(v*vec3(3.,14.,14.))+.15*step(.1,fract(v.z*4.)); float back = pow(max(dot(rd,MOON),0.),2.); vec3 cloth = vec3(.42,.45,.42)*weave; c = cloth*(light*.8+pale()*back*.75*power); float level = tone(.06+.27*v.y); float vein = pow(1.-abs(2.*puff(v*3.+vec3(0.,-s_*.12,0.))-1.),7.); c += ghost()*(.05+.09*mood.x+veil*(.35+1.1*level)+vein*(.12+.8*level)*(.6+veil)+rim*.12); }
            else if (pc == 3) c = lamp()*(1.7+1.8*mood.z);
            else { float plank = step(.12,fract(v.y*19.)); vec3 wood = mix(vec3(.13,.095,.07),vec3(.09,.12,.11),puff(v*4.))*(.55+.7*puff(v*vec3(3.,22.,9.)))*(.65+.35*plank); c = wood*light*1.7; vec2 o = vec2(abs(fract(v.x*3.4)-.5)/3.4,v.y+.03-.12*v.x*v.x*.25); if (pc == 0 && abs(v.x) < 1.6 && max(o.x,abs(o.y)) < .042) c = mix(lamp(),ghost(),veil)*(.25+1.6*tone(fract(floor(v.x*3.4)*.13+.5)*.8+.05)); if (pc == 0 && v.x < -1.86 && v.y > .1 && v.y < .5) { vec2 w = abs(fract(vec2(v.z*7.,v.y*6.))-.5); c = mix(c,lamp()*(.6+1.2*mood.y),step(max(w.x,w.y),.34)*step(abs(n.z),.6)); } c += ghost()*rim*(.12+.7*veil+.15*mood.x); vec3 l = v-vec3(-2.08,.72,0.); c += wood*lamp()*.4/(.15+dot(l,l)); }
        }
        c = mix(sky(normalize(vec3(rd.x,.02,rd.z)))*.8+flash*.1,c,exp(-pow(t*.045,1.5)));
    }
    // Mist clinging to the ship and the water.
    { float end = min(t,14.), part_ = end/12.; vec3 sum = vec3(0.); for (int i=0;i<12;i++) { vec3 p = eye+rd*(float(i)+g)*part_; float low = exp(-max(p.y,0.)*2.2), n = puff(vec3(p.x*.55+s_*.09,p.y*.9,p.z*.55)); vec3 v = p-vec3(0.,1.2,0.); sum += (pale()*.018*power*(1.+2.*pow(max(dot(rd,MOON),0.),6.))+ghost()*(.02+.02*mood.x+.13*veil)/(1.+dot(v,v)*.55))*(low+.25*veil)*smoothstep(.35,.75,n)*2.; } c += sum*part_; }
    c = c/(1.+.12*c); c *= 1.-.55*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class GhostShip:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.veil = self.bolt = self.grip = 0.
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
        self.veil = kit.approach(self.veil, frame.powers[0], step, 1.4)
        self.bolt = kit.approach(self.bolt, frame.powers[1], step, 1.5)
        self.grip = kit.approach(self.grip, frame.powers[2], step, 2.4)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        s = self.s
        turn, far = .72 + .5 * math.sin(s * .047), 5.5 + .6 * math.sin(s * .037)
        eye = np.array([far * math.sin(turn), 1.05 + .25 * math.sin(s * .053), far * math.cos(turn)])
        return kit.view_basis(eye, (.15 + .25 * math.sin(s * .041), 1.3 + .1 * math.sin(s * .031), 0.), (.05 * math.sin(s * .043), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, veil=self.veil, bolt=self.bolt, grip=self.grip, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return GhostShip(ctx, folder)
