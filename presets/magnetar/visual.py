"""A dead star the size of a city, wrapped in the strongest magnetic field there is."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, jets, quake, storm;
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
float grain() { return fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))); }
uniform vec3 pole;
const float STAR = .62;
vec3 hot() { return mix(vec3(.62,.8,1.),dye(.58),.25); }
vec3 remnant(vec3 d) { float a = cloud(d*3.1+s_*.004), b = cloud(d*6.7+4.+a), fil = pow(1.-abs(2.*a-1.),9.)*smoothstep(.3,.7,b)+.5*pow(1.-abs(2.*b-1.),14.); vec3 c = mix(vec3(.4,.1,.16),dye(.95),.45)*fil*.6+mix(vec3(.04,.13,.28),dye(.6)*.4,.4)*pow(b,2.)*.42; return c*(.5+.5*smoothstep(.25,.7,cloud(d*1.7+9.)))+vec3(.004,.006,.015); }
// Magnetic coordinates: which loop of the field a point lies on, how far along it, and the angle around.
vec3 loop_(vec3 p, vec3 a, vec3 b) { float r = length(p), y = dot(p,pole)/r, s = max(1.-y*y,1e-3); return vec3(r/s,acos(clamp(y,-1.,1.)),atan(dot(p,b),dot(p,a))); }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.4+q.x*right+q.y*up); vec3 a = normalize(cross(pole,vec3(.3,.1,1.))), b = cross(pole,a); float power = .35+1.4*knobs.w, g = grain(), along = -dot(eye,rd), miss = length(eye+rd*along); vec3 bent = normalize(rd-(eye+rd*along)*.05/max(miss*miss*miss,.25)); vec3 c = remnant(bent)*(.75+.5*mood.x)+stars(bent,1.1); float t = 1e3; float b0 = dot(eye,rd), disc = b0*b0-dot(eye,eye)+STAR*STAR;
    if (disc > 0.) {
        t = -b0-sqrt(disc); vec3 p = eye+rd*t, n = p/STAR, k = vec3(dot(n,a),dot(n,pole),dot(n,b)); float cap = pow(abs(k.y),14.), gran = puff(k*9.+s_*.05)*.6+puff(k*23.-s_*.08)*.4, crack = 1.-abs(2.*cloud(k*4.6)-1.), edge = max(dot(n,-rd),0.); vec3 m = loop_(p,a,b); c = hot()*(.55+.9*gran)*(.35+.75*edge)+vec3(1.)*cap*(1.3+1.5*mood.x+2.*jets)+hot()*pow(1.-edge,3.)*1.1; c += dye(.3+.4*k.y)*pow(crack,24.)*(.25+2.*tone(.1+.4*(k.y+1.))); float wave = 0.; for (int i=0;i<3;i++) { vec3 o = normalize(vec3(sin(float(i)*2.4+1.),cos(float(i)*1.7),sin(float(i)*4.1))); float f = fract(time*.33+float(i)*.33); wave += exp(-pow((acos(clamp(dot(k,o),-1.,1.))-f*2.6)*15.,2.))*(1.-f); } c += quake*(vec3(1.,.75,.5)*pow(crack,9.)*(1.+2.*mood.x)+hot()*wave*2.2); c += hot()*echo(acos(clamp(k.y,-1.,1.)),3.,.8)*.35;
    }
    // Glowing plasma held on the loops of the field.
    { float R = 5.2, e = b0*b0-dot(eye,eye)+R*R; if (e > 0.) { float lo = max(-b0-sqrt(e),0.), hi = min(-b0+sqrt(e),t), part = (hi-lo)/64.; vec3 sum = vec3(0.); if (part > 0.) for (int i=0;i<64;i++) { vec3 p = eye+rd*(lo+(float(i)+g)*part); float r = length(p); if (r < STAR) continue; vec3 m = loop_(p,a,b); float n = puff(vec3(cos(m.z)*2.+m.x*.4,sin(m.z)*2.,m.y*1.6-s_*.12)); for (int k=0;k<4;k++) { float f = float(k), L = (1.15+.55*f+.23*f*f)*(1.+.025*sin(s_*.4+f)), w = .045*L+.012, x = (m.x-L)/w; if (abs(x) > 2.6) continue; float count = 16.+6.*f, line = pow(.5+.5*cos(m.z*count+f*2.+storm*1.2*sin(m.y*5.-time*1.1+f)),7.-2.*knobs.y), level = tone(.05+.24*f), flow = pow(.5+.5*sin(m.y*7.-time*(1.6-.25*f)+floor(m.z*count/TAU+.5)*2.4),5.); sum += dye(.42+.13*f)*exp(-x*x)*(line+.05)*(.45+.9*n)*(.12+1.05*level*level+.75*flow*(.3+level)+1.3*storm*(.3+level)+.4*echo(r,5.,.6))*(1.2-.18*f)*(.45+.9*knobs.y); } float sheath = exp(-(r-STAR)*2.7); sum += hot()*sheath*.16*(.7+.8*mood.x+quake); } c += sum*part*power*1.7; } }
    // Winds from the star's equator: rings of bright wisps in the plane it spins in.
    { float z = -eye.y/rd.y; if (z > 0.) { vec3 p = eye+rd*z; float r = length(p.xz), w = atan(p.z,p.x), hide = z > t ? 0. : 1.; if (r > 1.2 && r < 16.) { float n = cloud(vec3(p.xz*.5,s_*.03)), ripple = pow(.5+.5*sin(r*3.3-s_*.5+n*7.),4.), level = tone(clamp((r-1.2)*.09,0.,.95)); c += hide*mix(hot(),dye(.7+.02*r),.6)*ripple*n*(.05+.5*level*level+.4*echo(r,12.,.6))*smoothstep(1.2,3.,r)*exp(-r*.17)*power*1.4; } } }
    // Two beams sweep round like a lighthouse.
    for (int i=0;i<2;i++) { vec3 u = i == 0 ? pole : -pole, z = pass_(eye,rd,u*STAR,u*26.); if (z.y > t) continue; float r = STAR+z.z*(26.-STAR), w = .045+.055*r, x = z.x/w, n = .65+.7*puff(vec3(r*1.4-time*2.2,x,float(i)*5.)); float view = 1./(.35+length(cross(u,rd))); c += (hot()*exp(-x*x)+vec3(1.)*exp(-x*x*9.)*.8)*n*(.2+.35*mood.x+1.5*jets)*exp(-r*.11)*power*view*.75; }
    { float r = max(miss-STAR,0.); if (along > 0.) c += hot()*(.035/(r*r+.05)+.3*exp(-r*3.))*(.6+.6*mood.x+.7*quake)*power*(t < 1e3 ? .5 : 1.); }
    c = c/(1.+.14*c); c *= 1.-.5*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class Magnetar:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.jets = self.quake = self.storm = 0.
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
        pace = .1 + 1. * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.jets = kit.approach(self.jets, frame.powers[0], step, 1.0)
        self.quake = kit.approach(self.quake, frame.powers[1], step, 0.7)
        self.storm = kit.approach(self.storm, frame.powers[2], step, 1.3)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        s = self.age
        turn, lift, far = s * .021, .38 + .3 * math.sin(s * .037), 7.4 + 1.1 * math.sin(s * .043)
        eye = far * np.array([math.sin(turn) * math.cos(lift), math.sin(lift), math.cos(turn) * math.cos(lift)])
        return kit.view_basis(eye, (.3 * math.sin(s * .031), .2 * math.sin(s * .029), 0.), (.18 * math.sin(s * .033), 1., 0.))

    def pole(self):
        """The magnetic axis. It leans away from the spin axis and sweeps round it."""
        lean, turn = .62, self.s * .32
        return math.sin(lean) * math.cos(turn), math.cos(lean), math.sin(lean) * math.sin(turn)

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, jets=self.jets, quake=self.quake, storm=self.storm, pole=self.pole(), **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return Magnetar(ctx, folder)
