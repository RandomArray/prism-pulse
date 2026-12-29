"""A night walk through a tunnel of vermilion shrine gates, over wet stone and past lanterns."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform float drift, petals, fox, dawn;
out vec4 color;
const float GAP = 1.5;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float puff(vec2 p) { vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(hash2(i),hash2(i+vec2(1,0)),f.x),mix(hash2(i+vec2(0,1)),hash2(i+1.),f.x),f.y); }
float cloud(vec2 p) { return .52*puff(p)+.27*puff(p*2.03+3.)+.14*puff(p*4.1+7.)+.07*puff(p*8.3+1.); }
// The path winds and climbs. Everything is built in its straightened space.
vec2 path(float z) { return vec2(1.5*sin(z*.09)+.7*sin(z*.17+1.),.55*sin(z*.05)); }
vec3 straight(vec3 p) { p.xy -= path(p.z); return p; }
float box(vec3 p, vec3 b) { p = abs(p)-b; return length(max(p,0.))+min(max(p.x,max(p.y,p.z)),0.); }
float gate(vec3 p) {
    vec3 q = p; q.x = abs(q.x); float lean = (q.y-1.2)*.035, d = length(vec2(q.x-1.12+lean,q.z))-.105; d = max(d,q.y-2.45);
    float curve = .045*q.x*q.x; d = min(d,box(vec3(q.x,q.y-2.53-curve,q.z),vec3(1.62,.085,.125))-.01); d = min(d,box(vec3(q.x,q.y-2.67-curve*1.25,q.z),vec3(1.74,.05,.17))-.01); d = min(d,box(q-vec3(0.,2.08,0.),vec3(1.36,.075,.055))); d = min(d,box(q-vec3(0.,2.3,0.),vec3(.1,.16,.05))); return d;
}
float stones(vec2 p) { vec2 g = p*vec2(1.6,1.25); g.x += .5*mod(floor(g.y),2.); vec2 f = abs(fract(g)-.5); return min((.5-f.x)/1.6,(.5-f.y)/1.25); }
float floor_(vec3 p) { float seam = stones(p.xz), side = max(abs(p.x)-1.45,0.); float h = -.035*smoothstep(.035,.0,seam)*step(side,0.); h += side > 0. ? min(side,1.5)*.16+.12*puff(p.xz*2.3)*min(side*2.,1.) : 0.; return p.y-h; }
vec3 lampAt(float cell) { float side = mod(cell,2.) < 1. ? -1. : 1.; return vec3(side*1.5,.82,(cell+.5)*GAP); }
int what;
float world(vec3 p) {
    vec3 q = straight(p); float cell = floor(q.z/GAP+.5); vec3 g = q; g.z -= cell*GAP; float d = gate(g)*.93; what = 1; float f = floor_(q)*.9; if (f < d) { d = f; what = 0; }
    // Stone lanterns between the gates.
    float k = floor(q.z/GAP); vec3 l = q-lampAt(k); float r = length(l.xz); float s = max(r-.075,abs(l.y+.5)-.42); s = min(s,box(l,vec3(.135,.13,.135))-.01); s = min(s,max(r*.8+l.y*.9-.33,.13-l.y)); s = min(s,max(r-.2,abs(l.y+.19)-.045)); s = min(s,length(l-vec3(0.,.38,0.))-.05); if (s < d) { d = s; what = 2; }
    // Cedars.
    vec2 c = vec2(abs(q.x)-3.6,q.z); float row = floor(c.x/2.3); if (c.x > -1.2) { row = max(row,0.); vec2 i = vec2(row+(q.x > 0. ? 40. : 0.),floor(q.z/2.1)); vec2 o = vec2(c.x-row*2.3-1.15,mod(q.z,2.1)-1.05); o += (vec2(hash2(i),hash2(i+9.))-.5)*vec2(1.1,.9); float t = (length(o)-.2-.13*hash2(i+3.)-.05*exp(-q.y*2.))*.7; if (t < d) { d = t; what = 3; } } return d;
}
vec3 flame() { return mix(vec3(1.,.55,.2),dye(.05),.25); }
// Light from the lanterns nearby, and from daybreak.
vec3 lights(vec3 p, vec3 n) {
    vec3 q = straight(p); float k = floor(q.z/GAP); vec3 s = vec3(0.); for (int i=-1;i<=1;i++) { vec3 l = lampAt(k+float(i)); vec3 at = l-q; float r = dot(at,at), level = tone(.06+.8*fract((k+float(i))*.173)); s += flame()*(.25+.75*max(dot(n,at)/sqrt(r),0.))/(.12+r)*(.35+1.1*level); }
    s *= .5+2.3*knobs.w; float wave = echo(abs(q.z-eye.z),5.,.8); s += flame()*wave*.55; s += mix(vec3(.35,.8,1.),dye(.55),.4)*fox*(.55+.45*sin(q.z*2.-time*2.))*(.5+.5*n.y)*.8;
    s += vec3(.21,.29,.48)*(.35+.65*max(dot(n,normalize(vec3(-.4,.8,.3))),0.)); s += vec3(1.,.62,.36)*dawn*(.18+1.9*max(dot(n,normalize(vec3(.25,.35,.9))),0.)); return s;
}
vec3 backdrop(vec3 d) { float h = max(d.y,0.); vec3 c = mix(vec3(.035,.055,.1),vec3(.006,.01,.03),smoothstep(0.,.6,h)); c += vec3(.75,.85,1.)*pow(max(dot(d,normalize(vec3(-.35,.5,.8))),0.),700.)*1.5; c = mix(c,mix(vec3(1.,.55,.28),vec3(.4,.48,.75),smoothstep(0.,.55,h))*1.1,dawn); return c; }
vec3 misty() { return mix(mix(vec3(.07,.09,.14),flame()*.2,.45)*(1.+.5*mood.x),vec3(1.,.62,.4)*.75,dawn*.8)+mix(vec3(.1,.4,.6),dye(.55)*.5,.4)*fox*.22; }
float walk(vec3 o, vec3 d, float limit, int count) { float t = .02; for (int i=0;i<count;i++) { float h = world(o+d*t); if (h < .0012*(1.+t*2.)) return t; t += h; if (t > limit) break; } return 1e3; }
vec3 paint(vec3 p, vec3 rd, out float wet, out vec3 n) {
    world(p); int id = what; vec2 e = vec2(1.,-1.)*.003; n = normalize(e.xyy*world(p+e.xyy)+e.yyx*world(p+e.yyx)+e.yxy*world(p+e.yxy)+e.xxx*world(p+e.xxx)+1e-9); vec3 q = straight(p), base; wet = 0.; vec3 own = vec3(0.);
    if (id == 1) { float cell = floor(q.z/GAP+.5), level = tone(.05+.8*fract(cell*.137)); float grain = puff(vec2(q.x*7.+q.z*9.,q.y*1.3))*.5+puff(q.xy*23.)*.5; base = mix(vec3(.72,.1,.025),dye(.0)*.6,.18)*(.6+.5*grain); if (q.y < .3 || q.y > 2.6) base = vec3(.02,.018,.02); if (abs(q.x) < .1 && q.y > 2.14 && q.y < 2.46) base = vec3(.7,.52,.2);
        // Inked characters run down the backs of the posts.
        if (abs(q.x) > .9 && q.y > .5 && q.y < 1.95) { vec2 g = vec2((abs(q.x)-1.09)*19.,q.y*8.); float sign_ = floor(g.y)+cell*13.+sign(q.x)*5., v = fract(g.y), ink = 0.;
            for (int i=0;i<3;i++) { float f = float(i); ink = max(ink,step(.3,hash(sign_+f*1.7))*smoothstep(.07,.035,abs(v-.22-.27*f))*step(abs(g.x),.5+.4*hash(sign_+f))); ink = max(ink,step(.45,hash(sign_+f*2.3+9.))*smoothstep(.17,.09,abs(g.x-(f-1.)*.55))*step(abs(v-.5),.22+.18*hash(sign_+f+4.))); } base = mix(base,vec3(.02),ink*.8*step(.5,n.z)); } own = base*(.05+.65*echo(abs(cell*GAP-eye.z),5.,.8)+.45*level*level); wet = .12; }
    else if (id == 0) { float seam = stones(q.xz), side = step(1.45,abs(q.x)); vec2 i = floor(vec2(q.x*1.6+.5*mod(floor(q.z*1.25),2.),q.z*1.25)); base = mix(vec3(.13,.13,.14)*(.6+.5*hash2(i))*(.7+.5*cloud(q.xz*7.)),vec3(.03,.075,.022)*(.5+cloud(q.xz*9.)),max(side,smoothstep(.03,.0,seam)*.8)); float bump = (1.-side); n = normalize(n+vec3(puff(q.xz*15.)-.5,0.,puff(q.xz*15.+7.)-.5)*.09*bump); wet = bump*(.35+.65*smoothstep(.35,.6,cloud(q.xz*1.1+3.))); vec2 pink = q.xz*9.; float h = hash2(floor(pink)); base = mix(base,vec3(.8,.42,.5),step(.93-.2*petals,h)*smoothstep(.28,.2,length((fract(pink)-.5)*vec2(1.,1.6)))); }
    else if (id == 2) { base = vec3(.17,.17,.16)*(.6+.7*cloud(q.xy*9.+q.z*5.)); base = mix(base,vec3(.05,.1,.03),smoothstep(.4,.9,n.y)*.6); float k = floor(q.z/GAP); vec3 l = q-lampAt(k); if (abs(l.y) < .1 && max(abs(l.x),abs(l.z)) > .12 && min(abs(l.x),abs(l.z)) < .1) own = flame()*(1.2+2.6*tone(.06+.8*fract(k*.173)))*(.35+.9*knobs.w)*smoothstep(.16,.03,abs(l.y)); }
    else base = vec3(.075,.05,.036)*(.5+cloud(vec2(atan(n.x,n.z)*5.,q.y*.8)))*.9; return base*lights(p,n)+own;
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.05+q.x*right+q.y*up); float t = walk(eye,rd,26.,72), thick = .022+.085*knobs.y; vec3 c = backdrop(rd);
    if (t < 1e2) { vec3 p = eye+rd*t, n; float wet; vec3 k = paint(p,rd,wet,n); if (wet > .15) { vec3 m = reflect(rd,n), n2; float f = .04+.96*pow(1.-max(dot(n,-rd),0.),5.), w2; m.y = abs(m.y); float s = walk(p+n*.01,m,9.,26); vec3 r = s < 1e2 ? paint(p+n*.01+m*s,m,w2,n2) : backdrop(m); r = mix(r,misty(),1.-exp(-s*thick)); k = mix(k*(1.-.35*wet),r,wet*(.1+.9*f)); } c = mix(misty(),k,exp(-t*thick)); } else c = mix(misty(),c,.35);
    // Halos in the mist, found where the ray passes each lamp.
    float first = floor(eye.z/GAP); for (int i=0;i<13;i++) { float cell = first+float(i); vec3 l = lampAt(cell); l.xy += path(l.z); vec3 o = l-eye; float z = dot(o,rd); if (z < .1 || z > t+.3) continue; float r2 = dot(o,o)-z*z; c += flame()*(.006/(r2+.012)+.5*exp(-r2*160.))*(.25+1.1*tone(.06+.8*fract(cell*.173)))*(.3+.9*knobs.w)*exp(-z*thick*1.3)*(1.-.6*dawn); }
    if (fox > .003) for (int i=0;i<12;i++) { float f = float(i), z0 = (first+1.+f*.75)*GAP; vec3 l = vec3(.8*sin(f*2.4+drift*.6),1.05+.45*sin(f*1.7+drift*.8),z0+.4*sin(drift*.5+f)); l.xy += path(l.z); vec3 o = l-eye; float z = dot(o,rd); if (z < .2 || z > t) continue; vec3 w = o-rd*z; float up_ = -dot(w,up), across = dot(w,right)+.03*sin(up_*30.-time*7.+f)*smoothstep(-.02,.15,up_); float r = .004+.06*smoothstep(.24,-.05,up_); float body = smoothstep(r,r*.2,length(vec2(across,min(up_,0.))))*smoothstep(.24,.12,up_); vec3 k = mix(vec3(.35,.8,1.),dye(.55),.35); c += k*fox*(body*1.6+.008/(dot(w,w)+.02))*(.5+tone(f*.08))*exp(-z*thick); }
    // Sun or moon shafts between the gates.
    if (dawn > .003) { float sum = 0.; for (int i=0;i<10;i++) { float z = (float(i)+fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))))*1.1; if (z > t) break; vec3 p = straight(eye+rd*z); float w = mod(p.z-p.y*.7,GAP)/GAP; sum += smoothstep(.12,.3,w)*smoothstep(1.,.8,w)*exp(-z*.12); } c += vec3(1.,.66,.36)*sum*.055*dawn; }
    for (int k=0;k<4;k++) { float f = float(k), z = .9+.9*f; if (z > t) break; vec3 at = eye+rd*z; vec2 g = vec2(dot(at,right),at.y)*(3.2-.35*f)+vec2(drift*.35+.5*sin(drift*.7+f*2.),drift*(.33+.07*f))+f*5.3, i = floor(g); float h = hash2(i+f*17.); if (h > .06+.5*petals) continue; vec2 o = fract(g)-.5-.5*(vec2(fract(h*91.),fract(h*317.))-.5); o *= rot(time*(.5+h*2.)+h*40.); o.y /= .35+.65*abs(sin(time*1.3+h*60.)); float d = length(o*vec2(1.,1.7))+.02*step(0.,o.x)*abs(o.y); c = mix(c,vec3(.95,.55,.65)*(lights(at,-rd)*.6+.05+.5*dawn),smoothstep(.075,.05,d)*.9); }
    c *= 1.-.55*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class ThousandGates:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.drift = self.petals = self.fox = self.dawn = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.drift = frame.seed, frame.seed * 400., frame.seed * 60.
        step = self.ears.hear(frame)
        pace = .15 + 1.1 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.s += step * self.pace
        self.drift += step
        self.petals = kit.approach(self.petals, frame.powers[0], step, .8)
        self.fox = kit.approach(self.fox, frame.powers[1], step, .8)
        self.dawn = kit.approach(self.dawn, frame.powers[2], step, 1.4)

    @staticmethod
    def path(z):
        """The middle of the path. Matches `path` in the shader."""
        return np.array([1.5 * math.sin(z * .09) + .7 * math.sin(z * .17 + 1.), .55 * math.sin(z * .05), z])

    def camera(self):
        s = self.s
        eye = self.path(s) + [.35 * math.sin(s * .13), 1.05 + .22 * math.sin(s * .083), 0.]
        aim = self.path(s + 4.5) + [.2 * math.sin(s * .11), 1.2 + .15 * math.sin(s * .071), 0.]
        return kit.view_basis(eye, aim, (.06 * math.sin(s * .09), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd),
                      drift=self.drift, petals=self.petals, fox=self.fox, dawn=self.dawn, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return ThousandGates(ctx, folder)
