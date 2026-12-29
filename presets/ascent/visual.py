"""A rocket climbs on a mile of fire, up through the clouds toward the dark."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, full, split, edge;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
vec3 stars(vec3 d, float size) {
    vec3 c = vec3(0.); for (int k=0;k<3;k++) { float f = float(k); vec3 g = d*(38.+40.*f), i = floor(g), o = fract(g)-.5; float h = hash3(i+f*9.); if (h < .94) continue; o -= (vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.6; float r = length(o-d*dot(o,d)), big = pow(fract(h*911.),7.); c += mix(vec3(.65,.8,1.),vec3(1.,.75,.5),fract(h*47.))*exp(-r*r*(1500.-900.*big)/size)*(.3+2.2*big)*(.7+.7*tone(fract(h*7.)*.9)); } return c;
}
float grain() { return fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))); }
uniform float run;
const vec3 SUN = normalize(vec3(-.75,.3,.5));
// Two boosters stand beside the core. Letting go, they tip outward and fall behind.
vec3 loose(vec3 p) { float a = smoothstep(0.,1.,split); p.x = abs(p.x)-.44-1.9*a*a; p.y += 2.6*a*a; p.z -= .3*a; p.xy *= rot(-.5*a); return p; }
int part;
float rocket(vec3 p) {
    float r = length(p.xz), y = p.y; if (r > 1.2 && split < .01) return r-.95; float nose = .24*sqrt(max(1.-pow(clamp((y-2.5)/.95,0.,1.),1.7),0.)); float d = max(max(r-(y > 2.5 ? nose : .24),-2.3-y),y-3.45)*.8; part = 0; d = min(d,max(r-.25,abs(abs(y-1.1)-.22)-.02)); float c = 1e3;
    for (int i=0;i<2;i++) { vec3 q = i == 0 ? p : vec3(p.z,p.y,p.x); vec3 v = vec3(abs(q.x)-.25,y+2.,q.z); c = min(c,max(max(abs(v.z)-.012,v.x-.26*clamp((.35-v.y)/.6,0.,1.)),max(v.y-.35,-v.y-.42))); } if (c*.8 < d) { d = c*.8; part = 1; }
    c = 1e3; for (int i=0;i<5;i++) { float a = float(i)*1.2566; vec3 v = p; v.xz -= .13*vec2(cos(a),sin(a)); float w = .035+.035*smoothstep(-2.3,-2.55,y); c = min(c,max(max(length(v.xz)-w,w-.012-length(v.xz)),max(-2.55-y,y+2.28))); } if (c < d) { d = c; part = 2; }
    vec3 b = loose(p); r = length(b.xz); y = b.y; nose = .15*sqrt(max(1.-pow(clamp((y-.55)/.55,0.,1.),1.6),0.)); c = max(max(r-(y > .55 ? nose : .15),-2.25-y),y-1.1)*.8; if (c < d) { d = c; part = 3; } c = max(abs(r-.07-.06*smoothstep(-2.2,-2.48,y))-.01,max(-2.48-y,y+2.2)); if (c < d) { d = c; part = 2; } if (split < .5) { c = max(length(vec2(abs(y+.7)-1.2,b.z))-.022,abs(b.x+.2)-.1); if (c < d) { d = c; part = 2; } } return d;
}
vec3 fire(float hot) { return mix(mix(vec3(1.,.36,.08),dye(.05),.25),vec3(1.,.93,.8),hot); }
float haze(vec3 p) { p.y += run; float band = puff(vec3(3.,p.y*.11,5.)), n = puff(p*vec3(.3,.42,.3))*.6+puff(p*.8+3.)*.27+puff(p*2.1)*.13; return clamp((n+.38*band-.86+.24*knobs.y)*2.7,0.,1.)*(1.-smoothstep(0.,.8,edge)); }
vec3 sky(vec3 d) {
    float k = max(dot(d,SUN),0.), h = d.y; vec3 day = mix(mix(vec3(.62,.6,.62),dye(.08)*.8,.25),mix(vec3(.06,.16,.4),dye(.6)*.3,.25),smoothstep(-.25,.75,h)); day = mix(day,vec3(.3,.36,.46),smoothstep(-.1,-.9,h)); day += vec3(1.,.66,.36)*(pow(k,7.)*.35+pow(k,60.)*.5); vec3 c = day;
    if (edge > .003) { vec3 o = vec3(0.,1.09,0.); float b = dot(o,d), q = b*b-dot(o,o)+1.; vec3 far = stars(d,1.3); float limb = length(o-d*min(b,0.))-1.; if (b < 0.) far += mix(vec3(.25,.55,1.),dye(.58),.25)*exp(-max(limb,0.)*42.)*(.35+.9*smoothstep(-.6,.8,dot(normalize(vec3(d.x,0.,d.z)),normalize(SUN))))*1.2; if (q > 0. && b < 0.) { vec3 n = normalize(o+d*(-b-sqrt(q))); n.yz *= rot(run*.0025); float w = smoothstep(.45,.72,cloud(n*21.)); vec3 g = mix(mix(vec3(.01,.05,.14),vec3(.09,.1,.05),smoothstep(.5,.56,puff(n*9.))),vec3(.8),w); float sun = max(dot(normalize(o+d*(-b-sqrt(q))),SUN)+.12,0.); far = g*sun*1.7+vec3(.1,.25,.55)*pow(max(1.-sqrt(q)*2.,0.),3.)*.35; } c = mix(c,far,edge); } return c+vec3(1.,.92,.8)*smoothstep(.9982,.9988,k)*4.;
}
// Exhaust: bright near the engines with a row of shock diamonds, then a widening trail.
vec4 plume(vec3 p) {
    float y = -2.5-p.y; if (y < 0. || y > 11.) return vec4(0.); vec4 sum = vec4(0.); float push = .55+.6*knobs.w+.7*full+.25*mood.x;
    for (int i=0;i<2;i++) { vec3 q = i == 0 ? p : loose(p); float z = i == 0 ? y : -2.48-q.y, w = (i == 0 ? .17 : .11)+.03*z+.016*z*z*(1.+1.5*edge)+.1*full; if (z < 0.) continue; float r = length(q.xz)/w; if (r > 1.7) continue; float n = puff(vec3(q.x*3.4,z*1.5-time*8.,q.z*3.4))*.6+puff(vec3(q.x*8.,z*3.-time*13.,q.z*8.))*.4; float d = smoothstep(1.25,.25,r+(n-.5)*1.15*min(z,1.8)); float len = 2.6*push*(i == 0 ? 1. : .7*(1.-split)), hot = exp(-z/len), gem = pow(.5+.5*cos(z*9.5),3.)*exp(-z*.9)*smoothstep(.75,.0,r); sum.rgb += fire(clamp(hot*1.15-.35*r+gem,0.,1.))*d*(hot*2.1+gem*2.2)*push; sum.a += d*smoothstep(1.,5.,z)*(1.-hot)*.55*(1.-.7*edge); }
    return sum;
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.35+q.x*right+q.y*up), base_ = sky(rd), c = base_; float t = 2., g = grain(); bool hit = false; for (int i=0;i<70;i++) { vec3 p = eye+rd*t; float d = rocket(p); if (d < .0008*t) { hit = true; break; } t += d*.9; if (t > 18.) break; } if (!hit) t = 1e3;
    if (hit) {
        vec3 p = eye+rd*t; rocket(p); int id = part; vec2 e = vec2(1.,-1.)*(.0006+.0004*t); vec3 n = normalize(e.xyy*rocket(p+e.xyy)+e.yyx*rocket(p+e.yyx)+e.yxy*rocket(p+e.yxy)+e.xxx*rocket(p+e.xxx)+1e-9), m = reflect(rd,n), v = id == 3 ? loose(p) : p; float a = atan(v.z,v.x), sun = max(dot(n,SUN),0.), wear = cloud(v*3.), rim = pow(1.-max(dot(n,-rd),0.),4.); vec3 base = vec3(.8,.8,.79)*(.82+.3*wear);
        if (id == 0) { if (v.y > .9 && v.y < 1.3) base = vec3(.08); if (v.y > -1. && v.y < .85) base = mix(vec3(.72,.33,.12),dye(.06)*.7,.25)*(.75+.5*wear); if (v.y > 2.45 && v.y < 2.52) base = dye(.05); if (v.y < -1.75) base = mix(vec3(.08),vec3(.8),step(.5,fract(a/TAU*4.))); base *= 1.-.35*step(.47,abs(fract(v.y*2.5)-.5)); } else if (id == 1) base = mix(vec3(.75,.1,.06),dye(.02),.3); else if (id == 2) base = vec3(.2,.2,.21); else { base *= 1.-.4*step(.475,abs(fract(v.y*1.7)-.5)); if (v.y > .42 && v.y < .55) base = mix(vec3(.75,.1,.06),dye(.02),.3); }
        float soot = smoothstep(-1.4,-2.3,v.y); base *= 1.-.5*soot; vec3 amb = mix(sky(vec3(n.x,abs(n.y),n.z)),vec3(.45),.2)*(.75-.35*edge)+vec3(.12,.18,.3)*edge*(1.-n.y); c = base*(vec3(1.,.86,.68)*sun*2.6+amb)+sky(m)*(.04+.5*rim)*(id == 2 ? 1.5 : .5); c += base*fire(.3)*exp((-2.2-p.y)*1.1)*(1.3+.9*mood.x+full)*(.35+.65*max(-n.y,0.));
        // A slender meter of light on the hull, low notes at the engines and high notes at the nose.
        if (id == 0 || id == 3) { float w = id == 0 ? .24 : .15, x = abs(fract(a/TAU*4.+.125)-.5)*TAU/4.*w, seg = clamp((v.y+2.)/4.4,0.,1.), level = tone(.04+.88*seg); c += dye(.35+.6*seg)*smoothstep(.016,.008,x)*step(.25,fract(v.y*8.))*step(abs(v.y-.2),2.2)*(.1+2.4*level+.8*echo(v.y+2.3,5.,.9)); }
        if (id == 2 && p.y < -2.2) c += fire(.6)*smoothstep(-2.25,-2.5,p.y)*1.3;
    }
    // Clouds stream down past the rocket and catch the light of its engines.
    { float clear_ = 1., s = .3+g*.3; vec3 sum = vec3(0.); for (int i=0;i<56;i++) { if (s > min(t,40.) || clear_ < .03) break; vec3 p = eye+rd*s; float near_ = length(p.xz), w = near_ < 2.2 ? .22 : .28+s*.027; vec4 f = near_ < 3.5 ? plume(p) : vec4(0.); float d = edge < .99 ? haze(p)*smoothstep(.6,3.4,s)*smoothstep(1.,3.4,near_) : 0.; vec3 o = p-vec3(0.,-3.6,0.); vec3 warm = fire(.25)*(1.+mood.x+1.3*full)*1.3/(1.+dot(o,o)*.38); float x = d*.75+f.a; if (x > .005) { float lit = clamp(.6+1.4*(d-haze(p+SUN*.7)),0.,1.3), a = 1.-exp(-x*w*1.1); vec3 k = mix(vec3(.3,.34,.46),vec3(1.08,.92,.78),lit)*(1.-.45*edge)+warm; sum += clear_*a*k; clear_ *= 1.-a; } sum += clear_*f.rgb*w*1.35; s += w; } c = c*clear_+sum; }
    { vec3 o = vec3(0.,-3.1,0.)-eye; float z = dot(o,rd), r = length(o-rd*z); c += fire(.35)*(.05+.03*mood.x+.05*full)/(r*r+.25); }
    c = c/(1.+.13*c); c *= 1.-.45*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class Ascent:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.full = self.split = self.edge = 0.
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
        pace = 1.5 + 7. * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.full = kit.approach(self.full, frame.powers[0], step, 0.8)
        self.split = kit.approach(self.split, frame.powers[1], step, 2.6)
        self.edge = kit.approach(self.edge, frame.powers[2], step, 2.6)
        self.s += step * self.pace * (1. + .8 * self.full)
        self.age += step

    def camera(self):
        s = self.age
        turn, far = .5 + .8 * math.sin(s * .047), 7.2 + .8 * math.sin(s * .037)
        eye = np.array([far * math.sin(turn), .3 + 1.3 * math.sin(s * .053), far * math.cos(turn)])
        return kit.view_basis(eye, (.4 * math.sin(s * .041), -.35 + .3 * math.sin(s * .031), 0.), (.12 * math.sin(s * .043), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, full=self.full, split=self.split, edge=self.edge, run=math.fmod(self.s, 1600.), **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return Ascent(ctx, folder)
