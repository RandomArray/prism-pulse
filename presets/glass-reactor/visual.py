"""A block of solid glass holds a burning core. Every ray is followed as it bends, splits and bounces inside."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, over, prism, ring_;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
uniform mat3 turn, hoop[3];
const float TABLE = -1.42, SIDE = .8, BEVEL = .085;
// Faces, bevelled edges and cut corners. Opposite planes share one direction.
const vec3 CUT[13] = vec3[13](vec3(1,0,0),vec3(0,1,0),vec3(0,0,1),vec3(.70711,.70711,0),vec3(.70711,-.70711,0),vec3(.70711,0,.70711),vec3(.70711,0,-.70711),vec3(0,.70711,.70711),vec3(0,.70711,-.70711),vec3(.57735,.57735,.57735),vec3(-.57735,.57735,.57735),vec3(.57735,-.57735,.57735),vec3(.57735,.57735,-.57735));
float reach_(int i) { return i < 3 ? SIDE : i < 9 ? (2.*SIDE-BEVEL)*.70711 : (3.*SIDE-1.9*BEVEL)*.57735; }
float ridge(float v) { return 1.-abs(2.*v-1.); }
vec3 fire() { return mix(vec3(.25,.8,1.),dye(.52),.55); }
vec3 gel() { return mix(vec3(1.,.55,.3),dye(.04),.45); }
float blur = 0.;    // how much a surface smears what it mirrors
float pane(vec2 p, vec2 size, float soft) { soft += blur; vec2 q = abs(p)-size; return smoothstep(soft,-soft,max(q.x,q.y)); }
float bearing(float a, float b) { return mod(a-b+TAU*.5,TAU)-TAU*.5; }
// The room: a dark studio with a big lamp overhead, two tall lamps, and coloured light on the far wall.
vec3 lamps(vec3 d) {
    vec3 c = mix(vec3(.05,.056,.07),vec3(.008,.01,.016),smoothstep(-.1,.75,d.y)); float a = atan(d.x,d.z); c += gel()*.42*exp(-pow(bearing(a,2.5)*1.3,2.)-pow((d.y-.12)*2.6,2.))+fire()*.3*exp(-pow(bearing(a,-2.3)*1.2,2.)-pow((d.y-.2)*2.4,2.));
    if (d.y > .05) { vec2 q = d.xz/d.y; float l = pane(q-vec2(.3,-.2),vec2(1.05,.6),.05); c += vec3(1.,.97,.92)*l*1.05*(.8+.2*smoothstep(.0,.08,abs(fract(q.x*2.)-.5))); }
    c += vec3(.8,.9,1.)*pane(vec2(a-1.15,d.y-.32),vec2(.085,.42),.02)*2.8+vec3(1.,.86,.7)*pane(vec2(a+1.35,d.y-.3),vec2(.055,.5),.015)*2.4+vec3(.7,.8,1.)*pane(vec2(abs(a)-2.85,d.y-.42),vec2(.05,.2),.02)*1.6; return c;
}
// Light bent through the block gathers in bright webs on the table, split into colours at the rims.
vec3 web(vec2 p) { vec2 q = p*rot(.12*s_); vec3 c; for (int i=0;i<3;i++) { float f = float(i)-1.; vec2 w = q*(1.+f*(.02+.045*prism)); c[i] = pow(ridge(puff(vec3(w*2.1,s_*.09))),13.)+.55*pow(ridge(puff(vec3(w*4.7+3.,s_*.13))),10.); } return c*exp(-dot(p,p)*.42); }
vec3 table(vec3 o, vec3 d) {
    vec3 p = o+d*(TABLE-o.y)/min(d.y,-1e-3); float r = length(p.xz), level = tone(.1); vec3 m = vec3(d.x,-d.y,d.z); float f = .035+.965*pow(1.-clamp(-d.y,0.,1.),5.), grime = puff(vec3(p.xz*1.7,2.))*.6+puff(vec3(p.xz*7.,3.))*.4;
    vec3 c = vec3(.03,.031,.035)*(.7+.6*grime)*(1.-.75*exp(-r*r*.7))+(vec3(.62,.6,.56)*.42+fire()*(.1+.4*level+.9*over))*web(p.xz)*(.4+.8*knobs.w)*(1.+2.2*prism); c += fire()*(.03+.05*mood.x+.12*over)/(1.+r*r*1.6)+fire()*echo(r,2.6,1.6)*.05; blur = .22; c += min(lamps(m),vec3(.8))*f*(.75+.4*grime)*mix(1.,.5,exp(-r*r)); blur = 0.; return mix(c,lamps(normalize(vec3(d.x,.03,d.z))),1.-exp(-pow(max(r-1.5,0.)*.17,1.6)));
}
vec3 room(vec3 o, vec3 d) { return d.y < 0. ? table(o,d) : lamps(d); }
bool enter(vec3 o, vec3 d, out float t, out vec3 n) { float far = 1e3; t = -1e3; n = vec3(0.,1.,0.); for (int i=0;i<13;i++) { float s = dot(d,CUT[i]), k = dot(o,CUT[i]), h = reach_(i); if (abs(s) < 1e-5) { if (abs(k) > h) return false; continue; } float a = (-sign(s)*h-k)/s, b = (sign(s)*h-k)/s; if (a > t) { t = a; n = -sign(s)*CUT[i]; } far = min(far,b); } return t < far && far > 0.; }
// The burning core: a hot heart, a shell of threads, and arcs that reach for the walls.
vec3 plasma(vec3 o, vec3 d, float far) {
    float R = .36+.34*over, b = dot(o,d), h = b*b-dot(o,o)+R*R; if (h < 0.) return vec3(0.); h = sqrt(h); float lo = max(-b-h,0.), hi = min(-b+h,far); if (hi <= lo) return vec3(0.); vec3 sum = vec3(0.); float w = (hi-lo)/7.; vec3 hot = vec3(1.,.97,.92);
    for (int i=0;i<7;i++) { vec3 p = o+d*(lo+w*(float(i)+.5)); float r = length(p); vec3 u = p/max(r,.01); float thread = pow(ridge(puff(u*3.3+vec3(0.,s_*.35,r*3.-s_*.6))),16.), fine = pow(ridge(puff(u*7.+vec3(s_*.4,0.,r*6.-s_*.9))),12.), shell = exp(-pow((r-.25-.03*mood.x)*17.,2.)); float level = tone(clamp(.5+.45*u.y,0.,1.)); sum += w*(hot*exp(-r*r*95.)*26.+fire()*(exp(-r*r*22.)*2.6+shell*(.35+thread*9.+fine*5.)*(.5+1.6*level)+over*thread*smoothstep(R,.2,r)*16.)); }
    return sum*(.45+1.1*knobs.w);
}
// Three brass hoops turn around the core. Marks on them light up with the notes.
float hoops(vec3 o, vec3 d, float far, out vec3 shade) {
    float best = far; for (int i=0;i<3;i++) { mat3 M = hoop[i]; vec3 a = o*M, b = d*M; float r1 = .66-.085*float(i); if (abs(b.y) < 1e-4) continue; for (int k=0;k<2;k++) { float y = (float(k)-.5)*.028, t = (y-a.y)/b.y; vec3 p = a+b*t; float r = length(p.xz); if (t < 1e-3 || t > best || r > r1 || r < r1-.052) continue; best = t; vec3 n = M*vec3(0.,sign(-b.y),0.); vec3 m = turn*reflect(d,n); float q = atan(p.z,p.x)/TAU+.5, mark = smoothstep(.2,.12,abs(fract(q*72.)-.5))*smoothstep(.019,.014,abs(r-r1+.026)), groove = smoothstep(.002,.004,min(abs(r-r1+.006),abs(r-r1+.046))); vec3 metal = mix(vec3(.95,.68,.32),vec3(.8,.8,.85),float(i)*.35); vec3 l = -normalize(p); float level = tone(fract(q*2.)*.9);
        shade = metal*(lamps(m)*.85+vec3(.09,.09,.1)+fire()*(.18+.3*mood.x+.6*over)*(.3+.7*pow(abs(dot(reflect(b,vec3(0.,1.,0.)),l)),4.)))*(.45+.55*groove)*(.8+.4*puff(vec3(q*90.,r*60.,float(i)))); shade = mix(shade,mix(fire(),dye(.3+.25*float(i)),.5)*(.04+2.*level*level+1.6*ring_*(.3+level)),mark); } } return best;
}
// One colour's journey through the glass.
vec3 inside(vec3 p, vec3 d, float ior, int bounces) {
    vec3 sum = vec3(0.); float w = 1.; for (int b=0;b<bounces;b++) {
        float t = 1e3; vec3 n = vec3(0.); for (int i=0;i<13;i++) { float s = dot(d,CUT[i]); if (abs(s) < 1e-5) continue; float k = (sign(s)*reach_(i)-dot(p,CUT[i]))/s; if (k < t) { t = k; n = -sign(s)*CUT[i]; } } t = max(t,1e-4); vec3 metal; float stop_ = hoops(p,d,t,metal); sum += w*plasma(p,d,stop_); if (stop_ < t) return sum+w*metal; w *= exp(-t*.045); p += d*t; vec3 out_ = refract(d,n,ior); if (dot(out_,out_) > .01) { float c = abs(dot(out_,n)), f0 = (ior-1.)/(ior+1.); f0 *= f0; float f = f0+(1.-f0)*pow(1.-c,5.); vec3 v = turn*out_; sum += w*(1.-f)*room(turn*p,v); w *= f; if (w < .025) return sum; } d = reflect(d,n); p += d*1e-4;
    } return sum+w*vec3(.03,.035,.045);
}
vec3 block(vec3 o, vec3 d, float t, vec3 n, bool full) {
    vec3 p = o+d*t, wn = turn*n; float smudge = puff(vec3(p*5.))*.6+puff(p*17.)*.4, ior = 1.36+.34*knobs.y, c = abs(dot(d,n)), f0 = (ior-1.)/(ior+1.); f0 *= f0; float f = f0+(1.-f0)*pow(1.-c,5.); vec3 m = turn*reflect(d,n), back = room(turn*p,m)*f*(.92+.16*smudge), col; p -= n*1e-4; float spread = .012+.05*prism;
    if (full) { col.r = inside(p,refract(d,n,1./(ior-spread)),ior-spread,5).r; col.g = inside(p,refract(d,n,1./ior),ior,5).g; col.b = inside(p,refract(d,n,1./(ior+spread)),ior+spread,5).b; } else col = inside(p,refract(d,n,1./ior),ior,2);
    return back+col*(1.-f)*vec3(.93,.985,.965);
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*2.65+q.x*right+q.y*up), o = eye*turn, d = rd*turn, n, c; float t;
    if (enter(o,d,t,n)) c = block(o,d,t,n,true);
    else {
        c = room(eye,rd);
        if (rd.y < 0.) { vec3 p = eye+rd*(TABLE-eye.y)/rd.y, m = vec3(rd.x,-rd.y,rd.z); m = normalize(m+.012*(vec3(puff(vec3(p.xz*9.,1.)),.5,puff(vec3(p.xz*9.,5.)))-.5)); if (enter(p*turn,m*turn,t,n)) { float f = .07+.93*pow(1.-m.y,4.); vec3 r = block(p*turn,m*turn,t,n,false); c = mix(c,r,f*.85); } }
        // The core's light hangs in the air around the block.
        float z = -dot(eye,rd), r2 = dot(eye,eye)-z*z; c += fire()*(.012+.014*mood.x+.05*over)*(.4+1.2*knobs.w)/(.35+r2)*smoothstep(1.,1.6,r2+.4);
    }
    c = c/(1.+.14*c); c *= 1.-.42*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


def spin(yaw, pitch, roll=0.):
    """Rotation about y, then x, then z."""
    a, b, c, d, e, f = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll)
    return (np.array([[a, 0., b], [0., 1., 0.], [-b, 0., a]]) @ np.array([[1., 0., 0.], [0., c, -d], [0., d, c]])
            @ np.array([[e, -f, 0.], [f, e, 0.], [0., 0., 1.]]))


class GlassReactor:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.wheel = self.over = self.prism = self.ring_ = 0.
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
            self.wheel = frame.seed * 70.
        step = self.ears.hear(frame)
        pace = .12 + 1. * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.over = kit.approach(self.over, frame.powers[0], step, 0.9)
        self.prism = kit.approach(self.prism, frame.powers[1], step, 1.2)
        self.ring_ = kit.approach(self.ring_, frame.powers[2], step, 1.1)
        self.s += step * self.pace
        self.wheel += step * (.35 + .5 * self.pace + 3.2 * self.ring_)
        self.age += step

    def camera(self):
        s = self.age
        turn, far = .3 + .5 * math.sin(s * .037), 4.7 + .35 * math.sin(s * .043)
        eye = np.array([far * math.sin(turn), .95 + .45 * math.sin(s * .051), far * math.cos(turn)])
        return kit.view_basis(eye, (0., -.12, 0.), (.02 * math.sin(s * .047), 1., 0.))

    def pose(self):
        """How the block and the three hoops inside it are turned."""
        s, w = self.s, self.wheel
        hoops = [spin(w * .9, w * .37 + 1.), spin(1.3 - w * .62, w * .81), spin(w * .53 + 2., 2. - w * 1.07)]
        return spin(s * .31, .62 + .22 * math.sin(s * .23), .16 * math.sin(s * .19)), hoops

    def matrices(self):
        block, hoops = self.pose()
        # OpenGL reads matrices column by column.
        return dict(turn=tuple(block.T.ravel()), hoop=[tuple(h.T.ravel()) for h in hoops])

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, over=self.over, prism=self.prism, ring_=self.ring_, **self.matrices(), **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return GlassReactor(ctx, folder)
