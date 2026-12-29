"""A bird made of fire crosses the ash of an old world, and seeds fall burning from its wings."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, rise, blue_, ash;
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
uniform float run, beat_;
vec3 burn(float h) { h = clamp(h,0.,1.4); vec3 a = mix(vec3(.55,.03,.01),vec3(1.,.3,.04),smoothstep(0.,.45,h)); a = mix(a,vec3(1.,.72,.25),smoothstep(.35,.8,h)); a = mix(a,vec3(1.,.96,.85),smoothstep(.75,1.2,h)); a = mix(a,a*(.6+.8*dye(.05+.1*h)),.22); return mix(a,mix(mix(vec3(.02,.05,.6),vec3(.05,.5,1.),smoothstep(0.,.55,h)),vec3(.85,.97,1.),smoothstep(.6,1.1,h)),blue_); }
float lick(vec3 p) { return puff(p)*.62+puff(p*2.3+vec3(0.,4.,1.))*.38; }
// Height of a wing over its span. The tip follows the shoulder, a little late.
float arch_(float x) { return x*(.34*sin(beat_)+.08)+.2*x*x*sin(beat_-.95)*.55-.05*x*x; }
float body(vec3 p) {
    vec3 q = vec3(abs(p.x),p.y,p.z); float d = length((p-vec3(0.,0.,-.05))*vec3(1.,1.05,.42))-.2; d *= .8; vec3 h = vec3(0.,.2+.03*sin(s_*.6),.92); d = smin(d,stick(p,vec3(0.,.02,.3),h,.12,.075),.12); d = smin(d,length((p-h-vec3(0.,.02,.03))*vec3(1.1,1.1,.8))-.09,.05); d = min(d,stick(p,h+vec3(0.,.0,.1),h+vec3(0.,-.055,.27),.042,.004)); for (int i=0;i<3;i++) { float f = float(i); d = min(d,stick(p,h+vec3(0.,.07,-.02-.03*f),h+vec3((f-1.)*.05,.24-.03*f+.02*sin(s_*2.+f),-.22-.09*f),.016,.004)); } return d;
}
// A wing as a thin sheet: distance, then heat, then which feather.
vec3 wing(vec3 p) {
    float x = abs(p.x), y = p.y-.06-arch_(x), lead = .34+.32*sin(min(x*1.25,1.9))-.2*x*x*.55, span = 2.35, u = clamp(x/span,0.,1.), chord = .5+.45*sin(3.14*min(u*.8+.12,1.)), back = lead-p.z, n = lick(vec3(p.x*2.2,back*2.6-time*1.3*(.6+knobs.y),y*2.+s_*.2)); float finger = u > .52 ? .62*pow(abs(sin((x-.0)*9.2)),.6) : .22*pow(abs(sin(x*12.)),.7); float tail_ = chord*(1.+.55*u)-.42*finger*(.4+u)+.55*(n-.45)*(.4+knobs.y); float edge = max(max(-back,back-tail_),x-span+.12*finger); float d = max(abs(y)-.022*(1.-.7*u),edge); float quill = abs(fract(x*7.5+back*(1.2-2.2*u))-.5); float heat = 1.12-.72*clamp(back/max(tail_,.05),0.,1.)-.18*u+.35*(n-.5)+.12*smoothstep(.12,.0,quill); return vec3(d*.5,heat,floor(x*7.5+back*(1.2-2.2*u))); }
vec2 plume_(vec3 p) { float d = 1e3, u_ = 0.; for (int i=0;i<5;i++) { float f = float(i)-2., l = 3.1-.32*abs(f), u = clamp((-p.z-.35)/l,0.,1.); vec2 c = vec2(f*(.05+.24*u)+.2*u*sin(u*4.2-s_*1.3+f),-.02+.26*u*sin(u*3.6-s_*1.1+f*.7)-.12*u); vec2 v = p.xy-c; float w = .035+.05*u+.11*smoothstep(.78,.92,u)*smoothstep(1.,.93,u); float n = lick(vec3(p.x*4.,p.z*2.4+time*2.,f*3.)); float r = max(length(v*vec2(.8,1.6))-w*(.7+.7*n),abs(p.z+.35+l*.5)-l*.5); if (r < d) { d = r; u_ = u; } } return vec2(d*.55,u_); }
int part; vec3 info;
float bird(vec3 p) { float b = length(p*vec3(.8,1.,.55)-vec3(0.,0.,-.3))-2.4; if (b > .3) return b; float d = body(p); part = 0; vec3 w = wing(p); info = w; if (w.x < d) { d = w.x; part = 1; } vec2 t = plume_(p); if (t.x < d) { d = t.x; part = 2; info = vec3(t.x,t.y,0.); } return d; }
vec3 land(vec3 d) { float h = d.y, a = atan(d.x,d.z); vec3 c = mix(mix(vec3(.42,.15,.07),dye(.03)*.3,.3),vec3(.012,.012,.028),smoothstep(-.02,.5,h)); vec2 w = d.xz/(abs(h)+.14); float n = cloud(vec3(w.x*.5,1.,w.y*.5+run*.05)); c = mix(c,mix(vec3(.055,.04,.05),burn(.3)*.3,smoothstep(.3,-.1,h)),smoothstep(.42,.7,n)*.75*smoothstep(-.02,.1,h)); c += stars(d,1.)*smoothstep(.15,.5,h)*smoothstep(.55,.4,n);
    // Burnt mountains, with rivers of fire on their slopes.
    for (int i=0;i<3;i++) { float f = float(i), x = a*(2.6+f)+f*9., m = (.17-.055*f)*pow(1.-abs(2.*puff(vec3(x,f*3.,2.))-1.),1.3)*1.6+.03*puff(vec3(x*5.,f,3.))-.05-.05*f; if (h > m) continue; float r = puff(vec3(x*3.+h*9.,h*13.,f*5.)); vec3 k = mix(vec3(.035,.022,.025),vec3(.013,.01,.014),f*.5)*(.6+.9*r)+burn(.2)*.05*exp(-(m-h)*14.); float lava = pow(1.-abs(2.*cloud(vec3(x*2.1+h*2.,h*4.5+s_*.012,f*7.+1.))-1.),46.)*smoothstep(-.12,.0,h)*smoothstep(0.,.03,m-h); k += burn(.45)*lava*(.12+.7*tone(.45+.4*sin(x*1.3))); c = k; } // Below them lies a plain of ash with embers still in its cracks.
    if (h < -.03) { vec2 v = d.xz/-h*.35; v.y += run*.12; float r = cloud(vec3(v*1.3,2.)), crack = pow(1.-abs(2.*cloud(vec3(v*.9,5.))-1.),40.); vec3 k = vec3(.05,.034,.034)*(.35+1.1*r)+burn(.4)*crack*(.1+.5*mood.x)+burn(.25)*.1*exp(-dot(v-vec2(0.,run*.12),v-vec2(0.,run*.12))*.5); c = mix(c,k,smoothstep(-.03,-.07,h)*(1.-.75*exp(h*9.))); } return c; }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.75+q.x*right+q.y*up), c = land(rd); float t = 1.5, g = grain(), glow = .45+1.2*knobs.w, halo = 0.; vec3 fire = vec3(0.); bool hit = false; for (int i=0;i<76;i++) { vec3 p = eye+rd*t; float d = bird(p); if (d < .0012*t) { hit = true; break; } float w = min(d,.35); float n = lick(p*vec3(1.6,1.6,1.1)+vec3(0.,-time*.7,time*1.5)); fire += burn(.5*n+.25*exp(-d*3.))*max(exp(-d*(9.-3.5*knobs.y))-.04,0.)*n*w*1.5; t += max(d*.85,.004); if (t > 12.) break; } if (!hit) t = 1e3;
    if (hit) {
        vec3 p = eye+rd*t; bird(p); int id = part; vec3 k = info; vec2 e = vec2(1.,-1.)*(.0012+.0006*t); vec3 n = normalize(e.xyy*bird(p+e.xyy)+e.yyx*bird(p+e.yyx)+e.yxy*bird(p+e.yxy)+e.xxx*bird(p+e.xxx)+1e-9); float rim = pow(1.-max(abs(dot(n,rd)),0.),2.); if (id == 0) { float n1 = lick(p*vec3(7.,7.,4.)+vec3(0.,0.,time*1.4)); c = burn(.55+.55*n1+.3*rim)*(.75+.5*mood.x); vec3 h = vec3(.066,.235+.03*sin(s_*.6),.975); if (length(vec3(abs(p.x),p.yz)-h) < .026) c = vec3(.02)+vec3(1.)*pow(rim,2.); if (p.z > 1.04) c = burn(.35)*.55+.1; float feather = pow(.5+.5*sin(p.z*34.+atan(p.x,p.y)*5.),3.); c *= .92+.14*feather; }
        else if (id == 1) { float level = tone(clamp(.04+k.z*.048,0.,.95)); float quill = abs(fract(abs(p.x)*7.5+(.34+.32*sin(min(abs(p.x)*1.25,1.9))-.11*p.x*p.x-p.z)*(1.2-2.2*clamp(abs(p.x)/2.35,0.,1.)))-.5); c = burn(k.y*1.15+.3*level-.42)*(.5+.6*k.y+.95*level*level)*(.72+.4*smoothstep(.5,.3,quill)); c += burn(1.1)*smoothstep(.06,.0,quill)*.22*k.y; c += burn(.9)*echo(abs(p.x),2.4,.9)*.55; }
        else { float level = tone(.05+.85*k.y), eye_ = smoothstep(.78,.86,k.y)*smoothstep(1.,.95,k.y); c = burn(1.-.75*k.y+.4*level)*(.6+.9*level*level+.35*(1.-k.y)); c += mix(burn(1.2),dye(.5),.5)*eye_*(.4+1.6*level); }
        c *= glow*.62;
    } c += fire*glow*.42*(.75+.6*mood.x);
    { float r = length(eye-rd*dot(eye,rd)); c += burn(.4)*(.008+.008*mood.x+.03*rise)/(r*r*.35+.16)*glow; }
    // Rebirth: rings of flame roll outward from the heart.
    if (rise > .003) for (int i=0;i<3;i++) { float f = fract(time*.32+float(i)/3.), R = .3+f*5.5, b = dot(eye,rd), e = b*b-dot(eye,eye)+R*R; float x = length(eye-rd*b)/R; if (x < 1.02) { vec3 p = eye+rd*(-b-sqrt(max(e,0.))); float n = lick(p*3.4/(.5+f)+vec3(0.,-time*1.3,float(i)*5.)); c += burn(1.1-f*.7+1.4*(n-.5))*rise*1.6*pow(x,3.5)*smoothstep(.4,.75,n)*(1.-f)*(1.-f)*1.3; } }
    // Embers fall behind and drift past.
    for (int i=0;i<34;i++) { float f = float(i), on = i < 14 ? 1. : ash; if (on < .003) break; float v = fract(s_*(.05+.06*hash(f))*(1.+ash)+hash(f+9.)); vec3 a = vec3((hash(f+1.)-.5)*5.5+.25*sin(s_+f),1.4*(hash(f+3.)-.3)-2.6*v*(.4+hash(f+6.)),2.5-8.*v), z = pass_(eye,rd,a,a+vec3(0.,.03,.14)); if (z.y > t || z.y < .4) continue; c += on*burn(.55+.5*hash(f+4.))*exp(-z.x*z.x*9000./(1.+z.y*.3))*(1.-v)*(.7+2.*tone(hash(f+7.)*.9)); }
    c = c/(1.+.13*c); c *= 1.-.5*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class Phoenix:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.rise = self.blue_ = self.ash = 0.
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
        pace = .4 + 2. * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.rise = kit.approach(self.rise, frame.powers[0], step, 1.0)
        self.blue_ = kit.approach(self.blue_, frame.powers[1], step, 1.4)
        self.ash = kit.approach(self.ash, frame.powers[2], step, 1.2)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        s = self.age
        turn, far = .55 + .65 * math.sin(s * .047), 4.9 + .5 * math.sin(s * .037)
        eye = np.array([far * math.sin(turn), 1.6 + .8 * math.sin(s * .053), far * math.cos(turn)])
        return kit.view_basis(eye, (.15 * math.sin(s * .041), .12 + .1 * math.sin(s * .031), -.35), (.08 * math.sin(s * .043), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, rise=self.rise, blue_=self.blue_, ash=self.ash, run=math.fmod(self.s, 320.), beat_=math.fmod(self.s * 1.25, math.tau), **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return Phoenix(ctx, folder)
