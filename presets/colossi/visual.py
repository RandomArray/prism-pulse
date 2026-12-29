"""Machines taller than towers stride out of the morning mist, and the ground waits for each step."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, seek, ray_, blast;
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
uniform float run;
const vec3 SUN = normalize(vec3(.38,.17,-1.));
const float CYCLE = 3.6;      // ground covered by one full stride
const vec4 HERD[4] = vec4[4](vec4(-.6,0.,0.,1.),vec4(-6.8,0.,-7.5,1.1),vec4(6.4,0.,-8.5,.95),vec4(1.6,0.,-18.,1.25));
// Where a foot is: carried back with the ground while it stands, then lifted forward in one arc.
vec3 foot(int w, int k) { float f = float(w), u = fract(run/(CYCLE*HERD[w].w)+f*.37+float(k)/3.), a = 1.5708+float(k)*2.0944; vec3 p = vec3(cos(a)*2.,0.,sin(a)*1.5); float swing = clamp((u-.68)/.32,0.,1.), z = mix(.5-u/.68,-.5+smoothstep(0.,1.,swing),step(.68,u)); p.z += z*CYCLE*.68; p.y = 1.05*pow(sin(3.14159*swing),1.5); return p; }
vec3 frame_(vec3 p, int w) { p = (p-HERD[w].xyz)/HERD[w].w; return p; }
vec3 hull(int w) { float f = float(w), u = run/(CYCLE*HERD[w].w)+f*.37; return vec3(.13*sin(TAU*u),5.+.09*cos(TAU*3.*u),0.); }
int part, who;
float walker(vec3 p, int w) {
    p = frame_(p,w); float b = max(length(p.xz)-3.7,p.y-6.7); if (b > .4) return b*HERD[w].w; vec3 h = hull(w); float d = 1e3, c; part = 0;
    for (int k=0;k<3;k++) { vec3 f = foot(w,k); float a = 1.5708+float(k)*2.0944; vec3 out_ = vec3(cos(a),0.,sin(a)), hip = h+out_*.62+vec3(0.,-.2,0.), knee = mix(hip,f,.38)+out_*.95+vec3(0.,1.05,0.), ankle = f+vec3(0.,.34,0.); d = min(d,stick(p,hip,knee,.115,.085)); d = min(d,stick(p,knee,ankle,.1,.045)); d = min(d,length(p-knee)-.17); d = min(d,length(p-hip)-.19); c = stick(p,mix(hip,knee,.15)+vec3(0.,-.17,0.),mix(knee,ankle,.22),.03,.03); d = min(d,c); d = min(d,max(length(p.xz-f.xz)-.3+.5*(p.y-f.y),max(f.y-p.y,p.y-f.y-.22))*.8); vec3 mid = mix(knee,ankle,.45); d = min(d,length(p-mid)-.105); }
    vec3 q = p-h; float r = length(q.xz*vec2(1.,.86)); c = (length(vec3(q.x,q.y*1.9-.1,q.z*.86))-1.02)*.55; c = max(c,-(q.y+.33)); c = min(c,max(r-1.12,abs(q.y+.02)-.055)); c = min(c,max(r-.5,abs(q.y+.42)-.14)); c = smin(c,length((q-vec3(0.,.52,-.12))*vec3(1.,1.25,.8))-.46,.12); c = min(c,stick(q,vec3(.3,.8,-.4),vec3(.36,1.5,-.5),.025,.008)); if (c < d) { d = c; part = 1; }
    c = length(q-vec3(0.,.06,1.02))-.25; if (c < d) { d = c; part = 2; } for (int k=0;k<3;k++) { float f = float(k); vec3 v = q-vec3((f-1.)*.32,-.5,.1*f); v.xz += .13*vec2(sin(v.y*2.3+s_*.8+f*2.),cos(v.y*1.9+s_*.65+f))*clamp(-v.y,0.,1.5); c = max(length(v.xz)-.034*(1.+v.y*.3),max(v.y,-1.7-.3*f-v.y))*.7; if (c < d) { d = c; part = 0; } } return d*HERD[w].w;
}
float ground(vec2 p) { return .3*puff(vec3(p*.22,1.))-.15; }
// Pines and a few cottages, small beside the feet.
float trees(vec3 p) { float z = mod(p.z+run,256.); vec2 v = vec2(p.x,z)/.8, id = floor(v), o = fract(v)-.5; float h = hash2(id), wood = puff(vec3(id*.16,3.)); if (abs(p.x) < 1.1 || wood < .5 && h < .985) return .25; o -= (vec2(fract(h*17.),fract(h*53.))-.5)*.4; float y = p.y-ground(vec2(p.x,z)), r = length(o)*.8; if (h > .985) return max(box(vec3(o.x*.8,y-.08,o.y*.8),vec3(.13,.1,.09)),(y+abs(o.x*.8)*.8-.26)*.7); float tall = .32+.4*fract(h*91.); return max((r-.15*(1.-y/tall)*(.75+.35*fract(y*11.)))*.75,y-tall); }
int what;
float world(vec3 p) { float g = p.y > .4 ? p.y-.2 : p.y-ground(vec2(p.x,mod(p.z+run,256.))), d = g*.9; what = 0; if (p.y < .95) { float t = trees(p)*.75; if (t < d) { d = t; what = 2; } } for (int i=0;i<4;i++) { float w = walker(p,i); if (w < d) { d = w; what = 1; who = i; } } return d; }
vec3 dawn() { return mix(vec3(1.,.62,.36),dye(.07),.35); }
vec3 eyeglow() { return mix(vec3(.5,.9,1.),dye(.52),.4); }
vec3 sky(vec3 d) { float k = max(dot(d,SUN),0.), h = max(d.y,0.), power = .4+1.3*knobs.w; vec3 c = mix(mix(vec3(.55,.42,.38),dye(.06)*.5,.3),mix(vec3(.1,.16,.28),dye(.6)*.22,.3),smoothstep(0.,.6,h))*(.45+.55*power); c += dawn()*(pow(k,6.)*.32+pow(k,60.)*.45)*power+vec3(1.,.85,.65)*smoothstep(.9985,.9989,k)*2.6*power; vec2 w = d.xz/(h+.16); float n = cloud(vec3(w*.5+s_*.008,5.)); return mix(c,mix(vec3(.24,.22,.28),dawn(),pow(k,3.)*.8)*power,smoothstep(.5,.78,n)*.55*smoothstep(0.,.12,h)); }
vec3 gaze(int w) { float f = float(w); return normalize(vec3(.42*sin(s_*.23+f*2.),-.52+.08*sin(s_*.31+f),1.)); }
vec3 lens(int w) { return HERD[w].xyz+(hull(w)+vec3(0.,.06,1.2))*HERD[w].w; }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.35+q.x*right+q.y*up), back = sky(rd), c = back; float power = .4+1.3*knobs.w, t = .2, g = grain(), thick = .012+.05*knobs.y; bool hit = false; for (int i=0;i<100;i++) { vec3 p = eye+rd*t; float d = world(p); if (d < .0011*t) { hit = true; break; } t += d; if (t > 48. || p.y > 9. && rd.y > 0.) break; } if (!hit) t = 1e3;
    vec3 burnt; { vec3 o = lens(0), v = gaze(0); burnt = o+v*(o.y/-v.y); }
    if (hit) {
        vec3 p = eye+rd*t; world(p); int id = what, pc = part, w = who; vec2 e = vec2(1.,-1.)*(.001+.0006*t); vec3 n = normalize(e.xyy*world(p+e.xyy)+e.yyx*world(p+e.yyx)+e.yxy*world(p+e.yxy)+e.xxx*world(p+e.xxx)+1e-9), m = reflect(rd,n); float lit = max(dot(n,SUN),0.), rim = pow(1.-max(dot(n,-rd),0.),3.), shade = 1.; if (lit > 0.) { float s = .05; for (int i=0;i<13;i++) { vec3 a = p+n*.03+SUN*s; float h = 1e3; for (int k=0;k<4;k++) h = min(h,walker(a,k)); shade = min(shade,h*9./s); if (h < .003) { shade = 0.; break; } s += clamp(h,.1,1.5); if (s > 26.) break; } }
        vec3 light = dawn()*lit*shade*2.4*power+vec3(.2,.22,.29)*(.8+.5*n.y)*(.5+.5*power); vec3 far = vec3(0.); for (int k=0;k<4;k++) { vec3 o = lens(k), v = p-o; float r = length(v), a = dot(v/r,gaze(k)); far += eyeglow()*smoothstep(.955,.985,a)*seek*5./(1.+r*r*.12)*max(dot(n,-v/r),.15); } light += far*(.7+.7*mood.x);
        if (id == 1) { vec3 v = frame_(p,w)-hull(w); float f = float(w), plate = hash3(floor(v*vec3(5.,7.,5.)+20.)), wear = cloud(frame_(p,w)*2.); vec3 base = mix(vec3(.2,.21,.23),vec3(.3,.26,.21),wear)*(.7+.45*plate); base = mix(base,vec3(.32,.15,.07),smoothstep(.55,.75,wear)*.5); c = base*light*1.3+sky(m)*(.05+.4*rim); if (pc == 1) { float a = atan(v.z,v.x), y = v.y; float slot = fract(a*7.64), id2 = mod(floor(a*7.64),48.); float level = tone(.05+.018*id2); c += mix(dawn(),dye(.45+.01*id2),.6)*smoothstep(.12,.2,slot)*smoothstep(.88,.8,slot)*smoothstep(.028,.018,abs(y+.02))*step(1.,length(v.xz))*(.2+2.6*level); c += eyeglow()*smoothstep(.36,.3,length(v.xz))*step(v.y,-.5)*(.4+1.4*mood.x); }
            if (pc == 2) { float r = length(v-vec3(0.,.06,1.27)); c = eyeglow()*(1.1+1.6*mood.x+1.5*seek+2.*ray_)*(.4+.6*smoothstep(.22,.05,r)); if (r > .17 && r < .2) c *= .2; } if (pc == 0) { vec3 fp = frame_(p,w); float band = smoothstep(.02,.012,abs(fract(fp.y*1.4)-.5)/1.4); c += dye(.5+.05*fp.y)*band*(.06+1.1*tone(.05+.13*fp.y)); } }
        else { vec2 v = vec2(p.x,mod(p.z+run,256.)); if (id == 2) { float h = hash2(floor(v/.8)); vec3 base = mix(vec3(.035,.06,.035),vec3(.06,.075,.03),fract(h*7.)); if (h > .985) { base = vec3(.3,.26,.22); } c = base*light*1.3+dawn()*rim*.08*power; if (h > .985 && n.y < .3 && p.y-ground(v) < .14) c += mix(vec3(1.,.6,.25),dye(.08),.2)*(.5+tone(.3))*step(.5,fract((p.x+p.z+run)*11.)); }
            else { float field = puff(vec3(floor(v/vec2(2.6,3.4))*.7,2.)), rows = .75+.35*sin((field > .5 ? v.x : v.y)*34.); vec3 base = mix(vec3(.11,.105,.055),vec3(.07,.095,.04),step(.5,field))*rows*(.6+.8*puff(vec3(v*3.,1.))); float river = smoothstep(.3,.22,abs(p.x+.35*sin(v.y*.24544)+.2*sin(v.y*.09817*5.))); c = base*light*1.5; c = mix(c,sky(vec3(m.x,abs(m.y),m.z))*.75,river*(.35+.6*rim)); }
            // Each footfall sends a ring through the grass.
            for (int k=0;k<3;k++) { float u = fract(run/CYCLE+float(k)/3.), a = 1.5708+float(k)*2.0944; vec2 o = HERD[0].xz+vec2(cos(a)*2.,sin(a)*1.5+(.5-u/.68)*CYCLE*.68); float r = length(p.xz-o); if (u < .68) { c += dawn()*exp(-pow((r-.35-u*4.2)*4.,2.))*(1.-u/.68)*.09*(1.+2.*mood.x); c *= 1.-.45*exp(-r*r*7.); } } c += eyeglow()*blast*exp(-pow((fract(length(p.xz-HERD[0].xz)*.11-time*.5)-.5)*7.,2.))*exp(-length(p.xz)*.09)*.3; float hot = length(p.xz-burnt.xz); c += vec3(1.,.4,.12)*ray_*(3.5*exp(-hot*hot*9.)+.8/(1.+hot*hot*2.5)); }
        c = mix(back*.92+vec3(.02),c,exp(-t*thick*(1.+1.2*exp(-max(p.y,0.)*.6))));
    }
    // Light through the mist: long shadows from the walkers, and their searchlights.
    { float end = min(t,30.), part_ = end/22.; vec3 sum = vec3(0.); for (int i=0;i<22;i++) { vec3 p = eye+rd*(float(i)+g)*part_; float n = puff(vec3(p.x*.28+s_*.04,p.y*.5,(p.z+run*.6)*.28)), d = exp(-max(p.y,0.)*.42)*smoothstep(.2,.8,n)*2.; float lit = 1.; for (int k=0;k<4;k++) { vec3 v = p+SUN*((HERD[k].z-p.z)/SUN.z); if (HERD[k].z > p.z) continue; vec3 h = HERD[k].xyz+hull(k)*HERD[k].w; lit *= smoothstep(.7,1.25,length((v-h).xy*vec2(.9,1.6))/HERD[k].w); } sum += dawn()*d*lit*pow(max(dot(rd,SUN),0.),3.)*.024*power*(.8+.5*mood.x); if (seek > .003) for (int k=0;k<3;k++) { vec3 v = p-lens(k); float r = length(v), a = dot(v/r,gaze(k)); sum += eyeglow()*smoothstep(.978,.99,a)*seek*(.35+n)*.14/(1.+r*.2)*(.7+.6*mood.x); } } c += sum*part_*(.35+1.1*knobs.y); }
    for (int k=0;k<4;k++) { vec3 o = lens(k)-eye; float z = dot(o,rd), r = length(o-rd*z); if (z < t+.6) c += eyeglow()*(.012+.02*mood.x+.03*seek)/(r*r+.02)*exp(-z*thick)*HERD[k].w; if (blast > .003) { float f = fract(time*.5+float(k)*.23); c += eyeglow()*blast*exp(-pow((r-.4-f*3.4)*5.,2.))*(1.-f)*(1.-f)*.5*exp(-z*thick); } }
    if (ray_ > .003) { vec3 z = pass_(eye,rd,lens(0),burnt); if (z.y < t+.3) c += (vec3(1.,.9,.75)*exp(-z.x*z.x*1600.)*2.4+vec3(1.,.32,.08)*(exp(-z.x*z.x*90.)*.7+.004/(z.x*z.x+.02)))*ray_*(.8+.4*mood.x); vec3 o = burnt-eye; float r = length(o-rd*dot(o,rd)); c += vec3(1.,.45,.15)*ray_*(.03/(r*r+.04)); }
    c = c/(1.+.12*c); c *= 1.-.5*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class Colossi:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.seek = self.ray_ = self.blast = 0.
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
        pace = .25 + 1.5 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.seek = kit.approach(self.seek, frame.powers[0], step, 1.2)
        self.ray_ = kit.approach(self.ray_, frame.powers[1], step, 0.8)
        self.blast = kit.approach(self.blast, frame.powers[2], step, 1.0)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        s = self.age
        turn, far = .34 * math.sin(s * .043), 9.8 + .9 * math.sin(s * .037)
        eye = np.array([far * math.sin(turn), 1.2 + .4 * math.sin(s * .053), far * math.cos(turn)])
        return kit.view_basis(eye, (.5 * math.sin(s * .041), 3.2 + .2 * math.sin(s * .031), 0.), (.03 * math.sin(s * .047), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, seek=self.seek, ray_=self.ray_, blast=self.blast, run=math.fmod(self.s, 256.), **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return Colossi(ctx, folder)
