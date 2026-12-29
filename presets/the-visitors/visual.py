"""They stand in the mist before the open door of their ship, tall and still, looking at you."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, hello, mind, starry;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
float box(vec3 p, vec3 b) { p = abs(p)-b; return length(max(p,0.))+min(max(p.x,max(p.y,p.z)),0.); }
vec3 stars(vec3 d, float size) {
    vec3 c = vec3(0.); for (int k=0;k<3;k++) { float f = float(k); vec3 g = d*(38.+40.*f), i = floor(g), o = fract(g)-.5; float h = hash3(i+f*9.); if (h < .94) continue; o -= (vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.6; float r = length(o-d*dot(o,d)), big = pow(fract(h*911.),7.); c += mix(vec3(.65,.8,1.),vec3(1.,.75,.5),fract(h*47.))*exp(-r*r*(1500.-900.*big)/size)*(.3+2.2*big)*(.7+.7*tone(fract(h*7.)*.9)); } return c;
}
float smin(float a, float b, float k) { float h = clamp(.5+.5*(b-a)/k,0.,1.); return mix(b,a,h)-k*h*(1.-h); }
float stick(vec3 p, vec3 a, vec3 b, float r0, float r1) { vec3 u = b-a, w = p-a; float h = clamp(dot(w,u)/dot(u,u),0.,1.); return length(w-u*h)-mix(r0,r1,h); }
const vec4 CREW[5] = vec4[5](vec4(0.,0.,0.,1.12),vec4(-1.15,0.,.9,.98),vec4(1.05,0.,.75,1.02),vec4(-2.35,0.,2.1,1.06),vec4(2.3,0.,2.2,.95));
float hail(int i) { return smoothstep(0.,1.,hello*1.5-.12*float(i)); }
vec3 local(vec3 p, int i) { float f = float(i); p -= CREW[i].xyz; p /= CREW[i].w; p.x -= .025*sin(s_*.4+f*1.7)*p.y; p.xz *= rot(.14*sin(s_*.23+f*2.1)-.13*CREW[i].x); return p; }
// Built facing the viewer, along positive z.
float being(vec3 p, int i) {
    float f = float(i), breath = .006*sin(s_*1.1+f); vec3 q = vec3(abs(p.x),p.y,p.z); vec3 h = p-vec3(0.,1.56,.015); h.yz *= rot(.07*sin(s_*.31+f*1.3)); vec3 hq = vec3(abs(h.x),h.y,h.z);
    float d = length((h-vec3(0.,.055,-.02))*vec3(1.,.95,.9))-.145; d = smin(d,length((h-vec3(0.,-.085,.035))*vec3(1.05,.8,1.))-.058,.1); d = smin(d,length(hq-vec3(.075,-.02,.06))-.035,.05);
    d = smin(d,stick(p,vec3(0.,1.42,0.),vec3(0.,1.2,-.012),.03,.036),.035); d = smin(d,stick(p,vec3(0.,1.13,0.),vec3(0.,.84,0.),.082+breath,.06),.07); d = smin(d,stick(q,vec3(0.,1.17,0.),vec3(.135,1.145,0.),.038,.034),.05); d = smin(d,stick(q,vec3(0.,.83,0.),vec3(.05,.8,0.),.062,.05),.05);
    float up_ = p.x > 0. ? hail(i) : 0.; vec3 elbow = mix(vec3(.19,.84,-.02),vec3(.27,.96,.08),up_), hand = mix(vec3(.17,.5,.05),vec3(.3,1.3,.17),up_), way = normalize(hand-elbow); d = smin(d,stick(q,vec3(.145,1.14,0.),elbow,.027,.02),.03); d = smin(d,stick(q,elbow,hand,.02,.014),.02); if (length(q-hand) < .3) for (int k=0;k<4;k++) { float x = (float(k)-1.5)*.55; vec3 side = normalize(cross(way,vec3(0.,0.,1.))+1e-4); vec3 tip = hand+normalize(way+side*x*(.35+.5*up_))*(.125-.012*abs(x)*4.); d = smin(d,stick(q,hand,tip,.0085,.005),.012); }
    d = smin(d,stick(q,vec3(.055,.8,0.),vec3(.07,.42,.02),.044,.029),.03); d = smin(d,stick(q,vec3(.07,.42,.02),vec3(.075,.04,-.01),.028,.02),.02); return smin(d,stick(q,vec3(.075,.025,-.02),vec3(.085,.015,.085),.022,.014),.02);
}
int who;
bool close_[5];
// Most rays pass clear of most figures, which can then be left out for the whole ray.
void aim(vec3 o, vec3 d) { for (int i=0;i<5;i++) { vec2 v = o.xz-CREW[i].xz; float t = max(-dot(v,d.xz)/max(dot(d.xz,d.xz),1e-6),0.); close_[i] = length(v+d.xz*t) < .6; } }
float crew(vec3 p) { float d = 1e3; who = 0; for (int i=0;i<5;i++) { if (!close_[i]) continue; vec3 q = local(p,i); float b = length(vec3(q.x,q.y-clamp(q.y,.2,1.55),q.z))-.42; if (b > .08) { if (b < d) { d = b; who = i; } continue; } float k = being(q,i)*CREW[i].w; if (k < d) { d = k; who = i; } } return d; }
// The ship: a curved hull, a tall doorway and a ramp.
const vec3 DOOR = vec3(0.,1.55,-3.4);
float ship(vec3 p) { vec3 q = p-vec3(0.,2.9,-9.2); float d = (length(q*vec3(.62,1.1,1.))-6.)*.72; d = max(d,-box(p-vec3(0.,1.35,-4.),vec3(.82-.12*p.y,1.75,1.6))  ); return min(d,box(p-vec3(0.,-.03,-2.9),vec3(.95,.06,.9))); }
vec3 glow() { return mix(vec3(.72,.9,1.),dye(.56),.3); }
vec3 night(vec3 d) { return mix(vec3(.02,.035,.06),vec3(.003,.006,.018),smoothstep(0.,.5,d.y))+stars(d,1.)*smoothstep(.1,.35,d.y); }
int what;
float world(vec3 p) { float a = crew(p), b = ship(p), g = p.y+.012*puff(vec3(p.xz*4.,1.)); float d = min(a*.85,min(b,g)); what = d == a*.85 ? 1 : d == g ? 0 : 2; return d; }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.9+q.x*right+q.y*up), c = night(rd); aim(eye,rd); float t = .3, power = .4+1.5*knobs.w; bool hit = false; for (int i=0;i<90;i++) { vec3 p = eye+rd*t; float d = world(p); if (d < .0008*t) { hit = true; break; } t += d; if (t > 24.) break; } if (!hit) t = 1e3; vec3 air = glow()*.05*power+vec3(.012,.02,.035); float thick = .025+.09*knobs.y;
    if (hit) {
        vec3 p = eye+rd*t; world(p); int id = what, one = who; vec2 e = vec2(1.,-1.)*(.0009+.0004*t); vec3 n = normalize(e.xyy*world(p+e.xyy)+e.yyx*world(p+e.yyx)+e.yxy*world(p+e.yxy)+e.xxx*world(p+e.xxx)+1e-9), l = DOOR-p; float r = length(l); l /= r; float back = max(dot(n,l)*.7+.3,0.)*7./(1.+r*r*.6)*power*(.8+.6*mood.x); vec3 fill = vec3(.05,.07,.11)*(.5+.5*n.y)+vec3(.16,.19,.25)*max(dot(n,normalize(vec3(.5,.6,.8))),0.)*.55;
        if (id == 1) {
            vec3 w = local(p,one); float f = float(one), rim = pow(1.-max(dot(n,-rd),0.),2.5); vec3 skin = mix(vec3(.36,.4,.4),dye(.45)*.38,.2)*(.75+.4*puff(w*9.)+.25*puff(w*31.)); c = skin*(fill*2.3+glow()*back*.8)+glow()*rim*back*.42; vec3 m = reflect(rd,n); c += glow()*pow(max(dot(m,l),0.),14.)*.7*power/(1.+r*.3);
            // Eyes: two dark almonds that mirror the light.
            vec3 h = w-vec3(0.,1.56,.015); h.yz *= rot(.07*sin(s_*.31+f*1.3)); vec2 a = vec2(abs(h.x)-.07,h.y+.005)*1.; a *= rot(-.6); float eye_ = length(a*vec2(1.,1.9))-.058; float blink = smoothstep(.985,1.,sin(s_*.7+f*2.)); if (h.z > .02) { float k = smoothstep(.003,-.002,eye_)*(1.-blink*.85); vec3 dark = glow()*.09*rim+vec3(.006,.008,.012)+night(vec3(m.x,abs(m.y),m.z))*.6+vec3(.5,.6,.7)*pow(max(dot(m,normalize(vec3(.4,.7,.6))),0.),50.)*1.3; dark += glow()*mind*(.35+.6*tone(.15*f+.1)); c = mix(c,dark,k); }
            // Patterns of light travel over the skin.
            float keep = 1.; { vec3 g = w-vec3(0.,1.56,.015); vec2 a = vec2(abs(g.x)-.07,g.y+.005)*rot(-.6); if (g.z > .0) keep = smoothstep(.002,.02,length(a*vec2(1.,1.9))-.058); } float level = tone(.08+.55*clamp(w.y/1.7,0.,1.)), vein = pow(1.-abs(2.*puff(w*8.+vec3(0.,s_*.07,0.))-1.),16.), wave = echo(abs(w.y-1.5),1.,3.); vec3 k = dye(.4+.35*w.y+.1*f); c += k*vein*keep*(.05+.5*level*level+.4*wave+mind*(.5+.8*level)); if (starry > .003) { vec3 d = normalize(rd+n*.12); vec3 inside = stars(normalize(d+.1*f),2.)*4.+mix(vec3(.02,.05,.16),dye(.6+.35*puff(d*14.+f))*.5,cloud(d*16.+f))*pow(cloud(d*19.+f*3.),2.)*2.4; c = mix(c,inside*(1.+level)+k*rim*.9,starry*.93*keep); }
        } else if (id == 0) {
            float wet = smoothstep(.35,.62,cloud(vec3(p.xz*1.1,4.))); vec3 base = vec3(.09,.09,.1)*(.5+.8*cloud(vec3(p.xz*5.,2.))); n = normalize(n+vec3(puff(vec3(p.xz*7.,s_*.13))-.5,0.,puff(vec3(p.xz*7.+9.,s_*.13))-.5)*.05); vec3 m = reflect(rd,n); aim(p,m); float f = .05+.95*pow(1.-max(dot(n,-rd),0.),5.), s = .05; c = base*(fill+glow()*back*.7); bool found = false; for (int i=0;i<30;i++) { float d = min(crew(p+m*s)*.85,ship(p+m*s)); if (d < .004) { found = true; break; } s += d; if (s > 9.) break; } float z = (DOOR.z-p.z)/min(m.z,-1e-3); vec3 at = p+m*z; float door = smoothstep(.85,.6,abs(at.x)+.12*at.y)*smoothstep(3.1,2.8,at.y)*step(0.,z); vec3 r2 = found && s < z-.7 ? vec3(.02,.025,.03) : glow()*door*2.6*power+night(vec3(m.x,abs(m.y),m.z))+air; c = mix(c,r2,(.12+.8*f)*(.35+.65*wet)); c += glow()*echo(length(p.xz),1.9,1.7)*.12*(.3+wet)+dye(.55)*mind*pow(.5+.5*sin(length(p.xz)*11.-time*3.),10.)*exp(-length(p.xz)*.4)*.35;
        } else { bool inside = p.z < -2.75 && abs(p.x) < .86 && p.y > .0 && p.y < 3.15; vec3 base = vec3(.1,.11,.125)*(.7+.5*hash2(floor(vec2(atan(p.x,p.z+9.2)*26.,p.y*2.6)))); c = base*(fill*1.6+glow()*back*.25); float a = atan(p.x,p.z+9.2)*40.; vec2 g = vec2(fract(a)-.5,(fract(p.y*1.3)-.5)*1.6); float level = tone(.05+.8*fract(floor(a)*.071)); if (!inside && p.y > 2.6) c += dye(floor(a)*.05)*smoothstep(.2,.1,length(g))*(.12+1.7*level); if (inside) c = glow()*(1.5+1.2*mood.x)*power*(.65+.35*smoothstep(3.2,.5,p.y)); }
        c = mix(air*2.,c,exp(-max(t-1.5,0.)*thick));
    }
    // Mist lit through the doorway. The figures cut long shadows out of it.
    { float grain = fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))), end = min(t,11.), part = end/20.; vec3 sum = vec3(0.); for (int i=0;i<20;i++) { vec3 p = eye+rd*(float(i)+grain)*part; if (p.z < DOOR.z || p.y < 0.) continue; vec3 l = DOOR+vec3(0.,.1,0.)-p; float r = length(l), lit = 1.; for (int k=0;k<5;k++) { float x = (CREW[k].z-p.z)/l.z; if (x > .0 && x < 1.) { vec3 w = local(p+l*x,k); w.z = 0.; if (abs(w.x) < .4 && w.y < 1.9) lit *= smoothstep(-.02,.06,min(length((w-vec3(0.,1.6,0.))*vec3(1.,.9,1.))-.15,min(stick(w,vec3(0.,1.3,0.),vec3(0.,.8,0.),.13,.09),stick(vec3(abs(w.x),w.y,0.),vec3(.05,.8,0.),vec3(.08,0.,0.),.05,.03)))); } } float ahead = pow(max(l.z/r*-1.,0.),2.); sum += glow()*lit*ahead/(1.+r*r*.16)*(.45+.9*puff(p*vec3(1.1,1.8,1.1)+vec3(s_*.06,0.,s_*.04)))*exp(-p.y*.18); } c += sum*part*power*(.12+.55*knobs.y)*(.75+.5*mood.x); }
    if (mind > .003) for (int i=0;i<5;i++) { vec3 o = CREW[i].xyz+vec3(0.,1.6*CREW[i].w,.05)-eye; float z = dot(o,rd); if (z > t+.4) continue; float r = length(o-rd*z), g = fract(time*.45+float(i)*.21); c += dye(.45+.1*float(i))*mind*(exp(-pow((r-.16-g*.9)*26.,2.))*(1.-g)*.55+.004/(r*r+.03)); }
    c = c/(1.+.13*c); c *= 1.-.6*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class TheVisitors:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.hello = self.mind = self.starry = 0.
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
        self.hello = kit.approach(self.hello, frame.powers[0], step, 1.3)
        self.mind = kit.approach(self.mind, frame.powers[1], step, 0.8)
        self.starry = kit.approach(self.starry, frame.powers[2], step, 1.2)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        s = self.s
        turn, far = .34 * math.sin(s * .053), 4.4 + .6 * math.sin(s * .037)
        eye = np.array([far * math.sin(turn), 1.22 + .22 * math.sin(s * .047), far * math.cos(turn)])
        return kit.view_basis(eye, (.15 * math.sin(s * .041), 1.24 + .06 * math.sin(s * .031), 0.), (.03 * math.sin(s * .043), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, hello=self.hello, mind=self.mind, starry=self.starry, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return TheVisitors(ctx, folder)
