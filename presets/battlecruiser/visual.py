"""A flagship kilometers long slides past a ringed world, with a thousand lit windows and a wall of engines."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, guns, shield, jump;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
float box(vec3 p, vec3 b) { p = abs(p)-b; return length(max(p,0.))+min(max(p.x,max(p.y,p.z)),0.); }
// How close a ray passes to a segment, how far along the ray, and where on the segment.
vec3 pass_(vec3 o, vec3 d, vec3 a, vec3 b) { vec3 u = b-a, w = o-a; float du = dot(d,u), dw = dot(d,w), s = clamp((dot(u,w)-du*dw)/max(dot(u,u)-du*du,1e-5),0.,1.), t = max(dot(a+u*s-o,d),0.); return vec3(length(o+d*t-a-u*s),t,s); }
vec3 stars(vec3 d, float size) {
    vec3 c = vec3(0.); for (int k=0;k<3;k++) { float f = float(k); vec3 g = d*(38.+40.*f), i = floor(g), o = fract(g)-.5; float h = hash3(i+f*9.); if (h < .94) continue; o -= (vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.6; float r = length(o-d*dot(o,d)), big = pow(fract(h*911.),7.); c += mix(vec3(.65,.8,1.),vec3(1.,.75,.5),fract(h*47.))*exp(-r*r*(1500.-900.*big)/size)*(.3+2.2*big)*(.7+.7*tone(fract(h*7.)*.9)); } return c;
}
// Raised plates with seams between them, in steps of one size.
float plates(vec2 p, float size) { p /= size; vec2 i = floor(p), f = abs(fract(p)-.5); float h = hash2(i+size*91.); return h-.3*h*step(.46,max(f.x,f.y)); }
float engine(vec3 p) { float d = 1e3; for (int i=0;i<3;i++) { float x = .62*float(i), r = i == 0 ? .3 : .27-.03*float(i); d = min(d,max(abs(length(vec2(p.x-x,p.y))-r)-.035,abs(p.z-6.1)-.36)); } return d; }
float hull(vec3 p, bool fine) {
    p.x = abs(p.x); float s = clamp((p.z+6.)/12.,0.,1.), w = mix(.14,1.75,pow(s,.85)), h = mix(.06,.46,s); float d = max(max((p.x-w)*.97,(abs(p.y)-h*(1.-.6*min(p.x/w,1.)))*.94),abs(p.z)-6.);
    d = max(d,-box(vec3(p.x-w,p.y,p.z),vec3(.13,.04,5.7)));                                   // the long gallery in each flank
    vec3 q = p; q.x += (5.4-p.z)*.13; float b = box(q-vec3(0.,.4,2.5),vec3(.95,.2,2.9)); q.x += (5.4-p.z)*.05; b = min(b,box(q-vec3(0.,.68,3.1),vec3(.62,.17,2.)));
    b = min(b,box(p-vec3(0.,.98,4.1),vec3(.17,.3,.4))); b = min(b,box(p-vec3(0.,1.34,4.02),vec3(.7-.25*(p.z-4.),.09,.25))); b = min(b,length(p-vec3(.5,1.5,4.1))-.1); b = min(b,max(length(p.xz-vec2(0.,4.15))-.02,abs(p.y-1.65)-.35));
    b = min(b,box(p-vec3(0.,-.46,2.2),vec3(.3,.2,2.8))); b = min(b,box(p-vec3(1.25,0.,4.9),vec3(.55,.3,.9)));
    if (fine) { float k = .4+1.2*knobs.y; vec2 g = p.xz; b -= k*(.05*plates(g+9.,.34)+.022*plates(g,.11)); d -= k*(.028*plates(g,.42)+.014*plates(g+3.,.13)); }
    // Twin guns in a row down each side.
    vec3 t = p; float n = clamp(floor((t.z-.2)/1.1+.5),0.,3.); t -= vec3(1.18+.13*n,.27+.035*n,.2+1.1*n); if (n < 3.5) { float g = max(length(t)-.13,-t.y-.02); vec3 a = t-vec3(0.,.07,0.); a.xy *= rot(-.5); a.z = abs(a.z)-.045; g = min(g,max(length(a.yz)-.014,abs(a.x-.2)-.2)); b = min(b,g); }
    return min(min(d,b),engine(p));
}
vec3 nebula(vec3 d) { float a = cloud(d*4.+2.), b = cloud(d*8.+vec3(5.,1.,s_*.01)); vec3 c = mix(mix(vec3(.02,.05,.12),dye(.6)*.12,.4),mix(vec3(.2,.1,.2),dye(.72)*.2,.4),smoothstep(.35,.65,a)); return c*(.12+1.1*pow(a*b*2.2,2.5)); }
const vec3 SUN = vec3(.64,.36,-.68), WORLD = vec3(-34.,-9.,16.);
vec3 space(vec3 d) {
    // In a jump the stars stretch into lines that pour past from the bow.
    float th = acos(clamp(-d.z,-1.,1.)), a = atan(d.y,d.x); vec3 c = (stars(d,1.)+nebula(d))*(1.-jump*.8); if (jump > .003) for (int k=0;k<3;k++) { float f = float(k), g = a*(26.+17.*f), h = hash(floor(g)+f*77.), x = fract(g)-.5, run = fract(h*7.+th*(.25+.2*h)-time*(.5+h)); c += mix(vec3(.45,.7,1.),dye(.6+.2*h),.4)*jump*exp(-x*x*30.)*smoothstep(0.,.8,run)*smoothstep(1.,.93,run)*step(.35,h)*smoothstep(0.,.25,sin(th))*1.3; }
    float k = max(dot(d,SUN),0.); c += vec3(1.,.93,.8)*(pow(k,2400.)*12.+pow(k,90.)*.35+pow(k,9.)*.06)*(1.-.7*jump); return c;
}
vec3 world(vec3 c, vec3 o, vec3 d) {
    // A ringed giant fills the sky behind.
    o -= WORLD; float b = dot(o,d), r = 15., q = b*b-dot(o,o)+r*r; vec3 axis = normalize(vec3(.35,.9,.2)); float t = -b-sqrt(max(q,0.)); vec3 air = mix(vec3(.9,.62,.4),dye(.06),.3); if (q > 0. && t > 0.) { vec3 p = (o+d*t)/r; float y = dot(p,axis), w = cloud(vec3(p.x*3.,y*14.,p.z*3.)+cloud(p*5.)*1.2), day = max(dot(p,SUN)+.05,0.); vec3 k = mix(mix(vec3(.42,.24,.15),dye(.03)*.4,.3),mix(vec3(.85,.7,.52),dye(.12)*.8,.25),smoothstep(.3,.65,w)); c = k*day*1.05; c += air*pow(1.-max(dot(p,-d),0.),3.)*day*.9; } else { float h = length(o-d*b)-r; if (b < 0.) c += air*exp(-h*1.6)*.35*smoothstep(-.3,.6,dot(normalize(o-d*b),SUN)); }
    float e = -dot(o,axis)/dot(d,axis); if (e > 0. && (q < 0. || e < t)) { vec3 p = o+d*e; float x = length(p); if (x > 19. && x < 33.) { float band = puff(vec3(x*1.4,1.,2.))*.6+puff(vec3(x*5.,3.,2.))*.4, shade = smoothstep(14.2,15.4,length(p-SUN*dot(p,SUN))+step(0.,dot(p,SUN))*20.); c = mix(c,mix(vec3(.8,.68,.55),dye(.1),.2)*.7*shade,smoothstep(.36,.6,band)*smoothstep(19.,19.6,x)*smoothstep(33.,31.,x)*.8); } }
    return c;
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.35+q.x*right+q.y*up), c = world(space(rd),eye,rd); float power = .3+1.4*knobs.w; vec3 blue = mix(vec3(.35,.7,1.),dye(.58),.35);
    // Only rays that cross the ship's box are worth marching.
    vec3 inv = 1./(rd+vec3(1e-6)), lo = (vec3(-2.2,-1.,-6.2)-eye)*inv, hi = (vec3(2.2,2.2,6.7)-eye)*inv, near_ = min(lo,hi), far_ = max(lo,hi); float t = max(max(near_.x,near_.y),max(near_.z,0.)), end = min(far_.x,min(far_.y,far_.z)); bool hit = false; if (t < end) for (int i=0;i<88;i++) { float d = hull(eye+rd*t,true); if (d < .0007*t) { hit = true; break; } t += d*.8; if (t > end) break; }
    float depth = hit ? t : 1e3; if (hit) {
        vec3 p = eye+rd*t; vec2 e = vec2(1.,-1.)*(.0012+.0006*t); vec3 n = normalize(e.xyy*hull(p+e.xyy,true)+e.yyx*hull(p+e.yyx,true)+e.yxy*hull(p+e.yxy,true)+e.xxx*hull(p+e.xxx,true)+1e-9); float sun = max(dot(n,SUN),0.), shade = 1.; if (sun > 0.) { float s = .03; for (int i=0;i<22;i++) { float h = hull(p+n*.015+SUN*s,false); shade = min(shade,h*26./s); if (h < .001) { shade = 0.; break; } s += clamp(h,.03,.5); if (s > 5.) break; } }
        float ao = clamp(hull(p+n*.09,false)/.09*.55+hull(p+n*.3,false)/.3*.55,0.12,1.); vec2 g = abs(n.y) > .6 ? p.xz : abs(n.x) > .6 ? p.zy : p.xy; float tint = plates(g,.23), wear = cloud(p*3.); vec3 base = mix(vec3(.42,.44,.47),vec3(.62,.63,.65),tint)*(.65+.6*wear); base = mix(base,dye(.0)*.32,step(.93,hash2(floor(g/.46)+4.))*.7); float f = pow(1.-max(dot(n,-rd),0.),4.);
        c = base*(vec3(1.,.93,.82)*sun*shade*1.9+vec3(.13,.16,.23)*ao+vec3(.5,.33,.2)*max(dot(n,normalize(WORLD)),0.)*.6*ao); vec3 m = reflect(rd,n); c += vec3(1.,.95,.85)*pow(max(dot(m,SUN),0.),24.)*.35*shade+f*nebula(m)*2.;
        // Rows of windows, each lit by its own slice of the music.
        vec2 w = vec2(g.x*17.,g.y*30.), i = floor(w); if (abs(n.y) > .6) { w = g*vec2(9.,9.); i = floor(w); } float h = hash2(i+17.), on = step(abs(n.y) > .6 ? .95 : .68,h)*step(.35,hash2(floor(i/vec2(7.,3.)))); vec2 o = abs(fract(w)-.5); float pane = smoothstep(.34,.22,o.x)*smoothstep(.34,.2,o.y), level = tone(.05+.85*fract(h*13.)); c += mix(vec3(1.,.82,.52),blue,step(.8,fract(h*29.)))*on*pane*(.3+1.7*level)*(.8+.6*mood.x)*exp(-t*.03);
        c += blue*echo(abs(p.z-1.),4.,1.2)*(.05+.35*step(abs(p.y),.05)); if (p.z > 5.8) for (int k=0;k<5;k++) { vec2 a = vec2(float(k-2)*.62,0.); float r = length(p.xy-a); c += blue*exp(-r*r*60.)*power*.9*(1.+.5*mood.x); } c += base*blue*jump*1.2*max(-n.z,0.);
    }
    // Drives: a white core in each nozzle and a long plume behind it.
    for (int k=0;k<5;k++) { vec3 a = vec3(float(k-2)*.62,0.,6.2), z = pass_(eye,rd,a,a+vec3(0.,0.,2.2+1.*knobs.w+3.*jump)); float w = .11+.05*z.z, live = tone(.08+.17*float(k)); if (z.y < depth+.4) c += (blue*exp(-z.x*z.x/(w*w))*(1.-z.z)*(1.-z.z)*1.5+vec3(.9,.97,1.)*exp(-z.x*z.x*260.)*exp(-z.z*7.)*1.6+blue*.006/(z.x*z.x+.03)*(1.-z.z)*.5)*power*(.7+.7*live+.5*mood.x); }
    // Escorts weave around her.
    for (int k=0;k<9;k++) { float f = float(k), v = s_*.16*(1.+.25*hash(f))+f*2.3; vec3 a = vec3((3.+1.6*hash(f+4.))*sin(v),1.1*sin(v*1.7+f)+.5,8.*cos(v*.83+f)), b = vec3((3.+1.6*hash(f+4.))*sin(v-.05),1.1*sin((v-.05)*1.7+f)+.5,8.*cos((v-.05)*.83+f)); vec3 z = pass_(eye,rd,a,b); if (z.y > depth || z.y < .2) continue; c += (vec3(1.,.95,.9)*exp(-z.x*z.x*9000.)*exp(-z.z*9.)*2.+blue*exp(-z.x*z.x*2600.)*(1.-z.z)*.75)*(.5+tone(f*.1)); }
    // Broadsides.
    if (guns > .003) for (int k=0;k<14;k++) { float f = float(k), beat_ = time*(1.1+.5*hash(f))+hash(f+3.), id = floor(beat_), go = fract(beat_), side = mod(f,2.) < 1. ? -1. : 1., n = floor(4.*hash(f+id*3.1)); vec3 a = vec3(side*(1.32+.13*n),.36+.035*n,.2+1.1*n), v = normalize(vec3(side,.18+.25*(hash(id+f*7.)-.5),(hash(id+f*5.)-.5)*.5)); vec3 z = pass_(eye,rd,a+v*go*22.,a+v*(go*22.+1.5)); vec3 k_ = mix(mix(vec3(.25,1.,.45),dye(.35),.35),vec3(1.),.15); if (z.y < depth) c += k_*guns*(exp(-z.x*z.x*2200.)*2.6+exp(-z.x*z.x*90.)*.22); float r = length(cross(a-eye,rd)); c += k_*guns*exp(-r*r*60.)*exp(-go*16.)*1.8*step(dot(a-eye,rd),depth+.4); }
    if (shield > .003) { vec3 size = vec3(3.,2.3,7.6), o = eye/size, d = rd/size; float a = dot(d,d), b = dot(o,d), k = b*b-a*(dot(o,o)-1.); if (k > 0.) for (int j=0;j<2;j++) { float s = (-b+(j == 0 ? -1. : 1.)*sqrt(k))/a; if (s < 0. || s > depth) continue; vec3 p = o+d*s; float rim = pow(1.-abs(dot(normalize(p/size),rd)),2.); vec2 h = vec2(atan(p.y,p.x)*5.,p.z*11.); vec2 r = vec2(1.,1.732), u = mod(h,r)-r*.5, v = mod(h-r*.5,r)-r*.5; vec2 x = abs(dot(u,u) < dot(v,v) ? u : v); float edge = .5-max(dot(x,vec2(.5,.866)),x.x); float line = smoothstep(.07,.01,edge), wave = 0.; for (int i=0;i<3;i++) { float f = float(i), id = floor(time*.6+f*.33), go = fract(time*.6+f*.33); vec3 at = normalize(vec3(hash(id+f)-.5,.7*(hash(id+f*5.)-.3),1.4*(hash(id+f*9.)-.5))); float l = length(p-at); wave += exp(-pow((l-go*1.3)*9.,2.))*(1.-go)+exp(-l*l*30.)*exp(-go*7.)*1.5; } c += mix(blue,vec3(.6,.4,1.),.2)*shield*(rim*.42+line*(.07+.9*wave+.25*tone(.4))+wave*.35); } }
    c = c/(1.+.13*c); c *= 1.-.45*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class Battlecruiser:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.guns = self.shield = self.jump = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
            self.fog = kit.noise_volume(self.gl)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.age = frame.seed, frame.seed * 300., frame.seed * 90.
        step = self.ears.hear(frame)
        pace = .1 + 1. * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.guns = kit.approach(self.guns, frame.powers[0], step, 0.3)
        self.shield = kit.approach(self.shield, frame.powers[1], step, 0.6)
        self.jump = kit.approach(self.jump, frame.powers[2], step, 0.9)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        s = self.s
        turn = s * .052
        # A long ellipse around the ship, wide enough to clear her at every point.
        eye = np.array([(4.1 + .4 * math.sin(s * .031)) * math.sin(turn), .75 + 1.15 * math.sin(s * .043), 9.6 * math.cos(turn)])
        aim = np.array([0., .3, 4.2 * math.cos(turn + .5)])
        return kit.view_basis(eye, aim, (.12 * math.sin(s * .037), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, guns=self.guns, shield=self.shield, jump=self.jump, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return Battlecruiser(ctx, folder)
