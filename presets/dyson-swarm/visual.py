"""A million mirrors circle a star and drink its light, and the gaps between them blaze."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, harvest, part_, storm;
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
const float STAR = 1.;
const vec3 SHELL = vec3(2.05,2.85,3.75);
vec3 heat() { return mix(vec3(1.,.74,.42),dye(.09),.25); }
vec3 volt() { return mix(vec3(.35,.8,1.),dye(.55),.45); }
// Panels ride in bands of latitude, each band at its own speed. Gives distance to the panel's edge,
// a number for the panel, and the band.
vec3 panel(vec3 n, int k) {
    float f = float(k); n.xy *= rot(.5*f+.3); n.yz *= rot(.9*f); float bands = 21.+7.*f, lat = asin(clamp(n.y,-1.,1.))/3.14159*bands, b = floor(lat), mid = (b+.5)*3.14159/bands, count = max(floor(cos(mid)*bands*1.72),3.), a = atan(n.z,n.x)/TAU+s_*(.0035+.006*hash(b+f*31.))*(mod(b+f,2.)*2.-1.), x = a*count, i = floor(x), h = hash2(vec2(mod(i,count),b)+f*17.); vec2 q = abs(vec2(fract(x)-.5,fract(lat)-.5)); float fill = .86-.16*f-.55*part_, size = .44*(1.-.25*part_*h); float d = min(size-q.x,size-q.y); d = min(d,(size*1.62-q.x-q.y)*.75); if (h > fill) d = -.1; return vec3(d,h,b);
}
float shut(vec3 n, int k) { return smoothstep(-.012,.012,panel(n,k).x); }
vec3 surface(vec3 n, float edge) { float a = cloud(n*4.+vec3(0.,s_*.03,0.)), b = puff(n*17.+s_*.1)*.6+puff(n*31.-s_*.12)*.4, spot = smoothstep(.62,.7,cloud(n*2.1+7.)); vec3 c = mix(heat()*.75,vec3(1.,.93,.75),.25+.75*b)*(.75+.6*a)*(.45+.65*edge); c *= 1.-.65*spot; return c*1.75+vec3(1.,.9,.7)*pow(1.-abs(2.*a-1.),12.)*(.2+.5*mood.x+storm); }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.4+q.x*right+q.y*up); float b = dot(eye,rd), miss2 = dot(eye,eye)-b*b, power = .45+1.5*knobs.w, g = grain(); vec3 c = stars(rd,1.1)+mix(vec3(.02,.025,.06),dye(.7)*.06,.4)*pow(cloud(rd*3.),2.); float t = 1e3; if (miss2 < STAR*STAR) { t = -b-sqrt(STAR*STAR-miss2); vec3 n = normalize(eye+rd*t); c = surface(n,max(dot(n,-rd),0.))*power*1.3; }
    // Flames above the star's edge.
    if (miss2 < 5. && t > 900.) { vec3 p = eye-rd*b; float r = sqrt(miss2), a = atan(dot(p,up),dot(p,right)); float n = puff(vec3(cos(a)*3.,sin(a)*3.,r*2.-s_*.3)), loops = pow(1.-abs(2.*puff(vec3(cos(a)*5.+r,sin(a)*5.,r*1.4-s_*.12))-1.),6.); c += heat()*(exp(-(r-1.)*5.5)*(.8+.9*n)+loops*exp(-(r-1.)*(5.-2.8*storm))*(.45+1.5*storm+.6*mood.x))*power; }
    // Shells of panels, far side first: we see their lit faces inside, and their dark backs outside.
    float hits[6]; int ids[6]; int m = 0; for (int k=2;k>=0;k--) { float R = SHELL[k], e = R*R-miss2; hits[m] = e > 0. ? -b+sqrt(e) : -1.; ids[m++] = k; } for (int k=0;k<3;k++) { float R = SHELL[k], e = R*R-miss2; hits[m] = e > 0. ? -b-sqrt(e) : -1.; ids[m++] = k; }
    float solid = t; for (int j=0;j<6;j++) { float z = hits[j]; int k = ids[j]; if (z < .1 || z > t) continue; vec3 p = eye+rd*z, n = normalize(p); vec3 h = panel(n,k); float px = .004*z/SHELL[k]*4., on = smoothstep(-px,px,h.x); if (on < .001) continue; bool outer = dot(n,rd) < 0.; float f = float(k), pitch = fract(h.y*13.7)*.9, level = tone(.04+pitch), gap = 1.; for (int u=0;u<k;u++) gap *= 1.-.8*shut(n,u); vec3 s;
        if (outer) { vec3 v = n; v.xy *= rot(.5*f+.3); float line = smoothstep(.045,.02,abs(h.x-.06))*.7+.4*smoothstep(.02,.005,abs(h.x-.17)); float cell = hash2(floor(vec2(atan(v.z,v.x)*150.,v.y*150.))); s = vec3(.022,.026,.036)*(.6+.9*cell)+volt()*line*(.05+.9*level*level+.5*harvest*(.4+level)+.35*echo(acos(clamp(n.y,-1.,1.)),3.1,.6)); s += mix(vec3(1.,.8,.5),volt(),.4)*step(.985,cell)*(.4+1.2*level); s += heat()*smoothstep(.028,.0,h.x)*gap*power*1.5; s += heat()*.05*pow(1.-abs(dot(n,rd)),3.); }
        else { float r = SHELL[k]; vec3 w = reflect(rd,-n); float bb = dot(p,w), mm = dot(p,p)-bb*bb; float glint = mm < 1. && bb < 0. ? 1. : exp(-max(sqrt(mm)-1.,0.)*3.); vec2 u2 = vec2(h.x*22.,h.y); float grid = .82+.18*step(.12,fract(u2.x)); s = mix(vec3(.5,.42,.36),dye(.12+.12*f)*.6,.3)*heat()*power*gap*2.6/(r*.8)*grid*(.55+.35*h.y)+heat()*glint*.7*power*gap+volt()*(.04+.6*level*level+.7*harvest*level)*smoothstep(.06,.02,abs(h.x-.1)); }
        c = mix(c,s,on); solid = mix(solid,z,step(.5,on)); }
    // Light pours out through every gap.
    { float lo = max(-b-6.2,0.), hi = min(-b+6.2,solid), step_ = (hi-lo)/30.; vec3 sum = vec3(0.); if (step_ > 0.) for (int i=0;i<30;i++) { vec3 p = eye+rd*(lo+(float(i)+g)*step_); float r = length(p); if (r < STAR) continue; vec3 n = p/r; float lit = 1.; for (int k=0;k<3;k++) if (r > SHELL[k]) lit *= 1.-.93*shut(n,k); sum += lit*mix(vec3(1.,.9,.72),heat(),clamp((r-1.)*.35,0.,1.))/(r*r)*(1.+.7*storm*puff(n*3.+r-s_*.5)); } c += sum*step_*power*(.2+.9*knobs.y)*(.8+.6*mood.x); }
    // Collected power leaves in thin beams, and small ships keep the lanes busy.
    if (harvest > .003) for (int i=0;i<7;i++) { float f = float(i), a = f*2.4+s_*.05, y = 1.-2.*(f+.5)/7.; vec3 n = vec3(cos(a)*sqrt(1.-y*y),y,sin(a)*sqrt(1.-y*y)), z = pass_(eye,rd,n*SHELL.z,n*16.); if (z.y < solid) c += harvest*(vec3(1.)*exp(-z.x*z.x*2600.)+volt()*exp(-z.x*z.x*130.)*.55)*(.35+1.4*tone(.06+.12*f))*(.7+.3*sin(z.z*60.-time*9.)); }
    for (int i=0;i<12;i++) { float f = float(i), v = s_*(.045+.03*hash(f))*(mod(f,2.)*2.-1.)+f*1.9, r = 4.15+.5*hash(f+3.); vec3 a = vec3(cos(v),0.,sin(v))*r, d = vec3(cos(v-.03),0.,sin(v-.03))*r; float w = f*.9; a.xy *= rot(w); d.xy *= rot(w); vec3 z = pass_(eye,rd,a,d); if (z.y < solid) c += (vec3(1.)*exp(-z.x*z.x*22000.)+mix(volt(),dye(hash(f)),.5)*exp(-z.x*z.x*1800.)*.6)*(.6+tone(hash(f+5.)*.9)); }
    if (storm > .003) { float r = sqrt(miss2), f = fract(time*.3); c += heat()*storm*exp(-pow((r-1.-f*4.)*5.,2.))*(1.-f)*.5; }
    c = c/(1.+.15*c); c *= 1.-.5*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class DysonSwarm:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.harvest = self.part_ = self.storm = 0.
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
        pace = .15 + 1.3 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.harvest = kit.approach(self.harvest, frame.powers[0], step, 1.1)
        self.part_ = kit.approach(self.part_, frame.powers[1], step, 2.6)
        self.storm = kit.approach(self.storm, frame.powers[2], step, 1.1)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        s = self.s
        turn, lift, far = .3 + s * .023, .32 + .28 * math.sin(s * .031), 6.6 + .8 * math.sin(s * .037)
        eye = far * np.array([math.sin(turn) * math.cos(lift), math.sin(lift), math.cos(turn) * math.cos(lift)])
        return kit.view_basis(eye, (.8 * math.sin(s * .029), .5 * math.sin(s * .023), 0.), (.15 * math.sin(s * .033), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, harvest=self.harvest, part_=self.part_, storm=self.storm, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return DysonSwarm(ctx, folder)
