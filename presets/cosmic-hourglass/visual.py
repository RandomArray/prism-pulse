"""An hourglass stands on dark water. A whole galaxy drains through its neck, star by star, into a hill of light."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, turn, still, boom;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
vec3 stars(vec3 d, float size) {
    vec3 c = vec3(0.); for (int k=0;k<3;k++) { float f = float(k); vec3 g = d*(38.+40.*f), i = floor(g), o = fract(g)-.5; float h = hash3(i+f*9.); if (h < .94) continue; o -= (vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.6; float r = length(o-d*dot(o,d)), big = pow(fract(h*911.),7.); c += mix(vec3(.65,.8,1.),vec3(1.,.75,.5),fract(h*47.))*exp(-r*r*(1500.-900.*big)/size)*(.3+2.2*big)*(.7+.7*tone(fract(h*7.)*.9)); } return c;
}
uniform float run_, angle, lift, pour;
const float DECK = -1.86;
float girth(float y) { float u = abs(y)/1.55; return .055+.93*smoothstep(.0,.66,u)*(1.-.13*smoothstep(.7,1.02,u)); }
vec3 heaven(vec3 d) { float k = cloud(d*2.6+3.), m = cloud(d*5.5+k*2.); vec3 c = vec3(.004,.006,.014)+mix(vec3(.05,.09,.22),dye(.62)*.16,.5)*smoothstep(.36,.7,k)*3.2+mix(vec3(.3,.1,.16),dye(.95)*.25,.5)*pow(smoothstep(.4,.72,m),2.)*2.; return c*(.7+.6*mood.x)+stars(d,1.7)*3.; }
float frame_(vec3 p) { float r = length(p.xz), y = abs(p.y), d = max(r-1.24,abs(y-1.68)-.1)-.015; d = min(d,length(vec2(r-1.24,y-1.68))-.055); d = max(d,-(length(vec2(r-1.08,y-1.8))-.03)); d = min(d,max(r-.9,abs(y-1.55)-.05)); float a = atan(p.z,p.x), k = TAU/3.; a = mod(a+k*.5,k)-k*.5; vec2 q = vec2(cos(a),sin(a))*r-vec2(1.1,0.); float w = .043+.035*exp(-pow((y-1.05)*7.,2.))+.03*exp(-pow(y*9.,2.))+.012*sin(y*60.)*exp(-pow((y-.5)*5.,2.)); return min(d,max(length(q)-w,y-1.62)*.8); }
float glass_(vec3 p) { return max((length(p.xz)-girth(p.y))*.62,abs(p.y)-1.56); }
float hill(vec3 p) { float r = length(p.xz); return (p.y+1.55-max(.02,.72-r*.78)-.02*sin(r*23.-run_*.8)*smoothstep(.9,.1,r)-.05*(puff(p*5.)-.5))*.7; }
vec3 glint(vec3 d) { vec3 c = heaven(d)*1.5; c += vec3(1.,.93,.82)*smoothstep(.85,.93,dot(d,normalize(vec3(.6,.7,.5))))*1.6; c += mix(vec3(.4,.65,1.),dye(.6),.4)*smoothstep(.16,.02,abs(dot(d,normalize(vec3(-.8,.1,.45)))-.82))*.9; return c; }
vec3 warm() { return mix(vec3(1.,.72,.36),dye(.1),.3); }
vec3 cool() { return mix(vec3(.4,.62,1.),dye(.6),.4); }
// The galaxy in the upper bulb and the whirl of stars that runs down to the neck.
vec4 galaxy(vec3 p) {
    vec3 whole = p; p.y -= 1.; p.yz = rot(.42)*p.yz; p.xy = rot(-.16)*p.xy; p.y += .98; float r = length(p.xz), a = atan(p.z,p.x), y = p.y-.98, disk = exp(-y*y*(170.-90.*smoothstep(.4,.0,r)))*smoothstep(.84,.55,r), arm = .5+.5*cos(2.*a+log(r+.06)*(4.+5.*knobs.y)+run_*.55), n = puff(vec3(p.x,y*2.,p.z)*9.)*.6+puff(p*23.)*.4; arm = pow(arm,2.2); float core = exp(-dot(vec3(p.x,y*1.5,p.z),vec3(p.x,y*1.5,p.z))*70.), rho = disk*(.1+1.5*arm)*smoothstep(.25,.75,n)+core*2.6;
    vec3 c = mix(cool(),warm(),smoothstep(.45,.04,r))*(.5+1.7*tone(clamp(r*1.1,0.,1.)))*rho; c += mix(vec3(1.,.3,.45),dye(.95),.4)*disk*arm*smoothstep(.6,.75,n)*1.4; c += (vec3(1.,.85,.65)*core*9.+cool()*exp(-abs(r-boom*.7)*22.)*disk*2.2)*boom;
    p = whole; r = length(p.xz); a = atan(p.z,p.x); float f = girth(p.y)*.55*smoothstep(0.,.8,p.y)+.012, spin = pow(.5+.5*cos(3.*a+p.y*13.+run_*2.2),3.), funnel = exp(-pow((r-f)/(.022+.09*p.y),2.))*smoothstep(.95,.35,p.y)*(.2+spin)*smoothstep(.3,.7,puff(vec3(p.xz*14.,p.y*9.+run_*1.4))); c += mix(warm(),cool(),p.y)*funnel*(1.1+1.5*tone(p.y*.7))*(.3+.7*pour); return vec4(c,rho*.5+funnel*.3);
}
vec3 inside(vec3 o, vec3 d, vec3 back) {
    vec3 c = back; float t1 = 1e3; { float t = 0.; bool got = false; for (int i=0;i<34;i++) { vec3 p = o+d*t; float g = p.y > -.5 && d.y > 0. ? 1e3 : hill(p); if (g < .002) { got = true; break; } t += max(g,.002); if (t > 2.4 || g > 100.) break; } vec3 p = o+d*t; if (got && length(p.xz) < girth(p.y) && p.y > -1.6) { t1 = t; vec2 e = vec2(.012,0.); vec3 n = normalize(vec3(hill(p+e.xyy)-hill(p-e.xyy),hill(p+e.yxy)-hill(p-e.yxy),hill(p+e.yyx)-hill(p-e.yyx))); float r = length(p.xz), top = exp(-r*r*16.); vec3 g = floor(p*95.); float h = hash3(g), tw = pow(.5+.5*sin(run_*2.+h*80.),6.); vec3 sand = mix(warm(),cool(),smoothstep(.1,.85,r+.2*puff(p*7.)))*(.35+.8*puff(p*31.)); c = sand*(.13+.32*max(dot(n,normalize(vec3(.4,.8,.5))),0.)+1.1*tone(clamp(r*1.1,0.,1.))*(.25+.5*knobs.w)+1.5*top*(.4+pour*.6)); c += mix(warm(),vec3(1.),.5)*step(.93,h)*(.25+1.6*tw)*(.5+tone(fract(h*37.)*.9)); } }
    // The falling thread of stars.
    { float A = max(dot(d.xz,d.xz),1e-4), t = -dot(o.xz,d.xz)/A; vec3 p = o+d*t; float r = length(p.xz); if (t > 0. && t < t1 && p.y < .3 && p.y > -1.1) { float fell = sqrt(max(.32-p.y,0.)), w = .009+.012*smoothstep(-.4,-.85,p.y), g = puff(vec3(1.,fell*26.-run_*5.2,3.)), k = puff(vec3(9.,fell*70.-run_*14.,5.)); float on = exp(-r*r/(w*w))*(.35+1.8*smoothstep(.45,.7,g)+1.2*smoothstep(.6,.75,k)); c += mix(warm(),vec3(1.,.95,.9),.4)*(on*2.4+exp(-r*18.)*.16)*pour*(.7+.6*knobs.w); } }
    { float t0 = 0., te = min(t1,2.4), T = 1.; vec3 s = vec3(0.); float lo = d.y > 1e-3 ? (0.-o.y)/d.y : 0., hi = d.y < -1e-3 ? (0.-o.y)/d.y : te; if (o.y > 0. || d.y > 0.) { t0 = max(t0,o.y > 0. ? 0. : lo); te = min(te,hi); float g = fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))), dt = max(te-t0,0.)/30.; for (int i=0;i<30;i++) { vec3 p = o+d*(t0+dt*(float(i)+g)); if (length(p.xz) > girth(p.y) || p.y > 1.55) continue; vec4 v = galaxy(p); s += T*v.rgb*dt*(5.+7.*knobs.w); T *= exp(-v.a*dt*4.); } c = c*T+s; } }
    return c;
}
// Everything in the hourglass's own frame, laid over what lies behind it.
vec3 relic(vec3 o, vec3 d, vec3 back, bool full) {
    o.y -= lift; o.xy = rot(angle)*o.xy; d.xy = rot(angle)*d.xy; float b = dot(o,d), h = b*b-dot(o,o)+4.7; if (h < 0.) return back; h = sqrt(h); float t0 = max(-b-h,0.), te = -b+h, tf = 1e3, tg = 1e3, t = t0;
    for (int i=0;i<56;i++) { float g = frame_(o+d*t); if (g < .0009*t) { tf = t; break; } t += g; if (t > te) break; } t = t0; for (int i=0;i<40;i++) { float g = glass_(o+d*t); if (g < .0012*t) { tg = t; break; } t += g; if (t > te) break; }
    vec3 c = back; if (tg < tf || tf > 900.) { if (tf > 900.) tf = 1e3; }
    if (tf < 900.) { vec3 p = o+d*tf; vec2 e = vec2(1.,-1.)*.0015; vec3 n = normalize(e.xyy*frame_(p+e.xyy)+e.yyx*frame_(p+e.yyx)+e.yxy*frame_(p+e.yxy)+e.xxx*frame_(p+e.xxx)), r = reflect(d,n); vec3 brass = mix(vec3(.93,.62,.27),vec3(.75,.45,.2),puff(p*6.)); float f = pow(1.-max(dot(n,-d),0.),5.); vec3 l = vec3(0.,.95,0.)-p, m = vec3(0.,-1.,0.)-p; c = glint(r)*mix(brass,vec3(1.),f)*(.75+.3*puff(p*17.))+brass*(cool()*max(dot(n,normalize(l)),0.)*.32/(dot(l,l)+.2)*(1.+mood.x+6.*boom)+warm()*max(dot(n,normalize(m)),0.)*.3/(dot(m,m)+.2)*(1.+mood.x))+brass*.03; }
    if (tg < tf) { vec3 p = o+d*tg; vec2 e = vec2(1.,-1.)*.002; vec3 n = normalize(e.xyy*glass_(p+e.xyy)+e.yyx*glass_(p+e.yyx)+e.yxy*glass_(p+e.yxy)+e.xxx*glass_(p+e.xxx)); float face = max(dot(n,-d),0.), f = .04+.96*pow(1.-face,4.5); vec3 v = normalize(mix(d,refract(d,n,.94),.6)); vec3 in_ = full ? inside(p,v,tf < 900. ? c*.85 : heaven(v)*.8) : (tf < 900. ? c : back)+galaxy(p+v*.8).rgb*.5; c = in_*(1.-f)+glint(reflect(d,n))*f*.9+vec3(.5,.7,1.)*pow(1.-face,3.)*.05; vec3 r2 = reflect(d,-n); c += glint(vec3(-r2.x,r2.y,-r2.z))*.035; }
    return c;
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*2.35+q.x*right+q.y*up), c;
    if (rd.y < 0. && (DECK-eye.y)/rd.y < 60.) { float k = (DECK-eye.y)/rd.y; vec3 p = eye+rd*k; float r = length(p.xz); vec2 g = p.xz/max(r,.1)*echo(r-1.1,.9,3.)*.05+.004*vec2(sin(p.x*7.+p.z*4.+s_),sin(p.z*8.-p.x*3.-s_*1.2)); vec3 n = normalize(vec3(g.x,1.,g.y)), m = reflect(rd,n); m.y = abs(m.y); float f = .16+.84*pow(1.-max(-rd.y,0.),4.); c = relic(p,m,heaven(m),false)*f; c += (warm()*.05+cool()*.03*(1.+5.*boom))*(.6+mood.x)/(r*r*.8+.6)*.6; c = mix(c,heaven(vec3(rd.x,.01,rd.z)),1.-exp(-k*.03)); vec3 o = eye; float b = dot(o,rd); if (b*b-dot(o,o)+6. > 0.) c = relic(eye,rd,c,true); }
    else c = relic(eye,rd,heaven(rd),true);
    c = c/(1.+.12*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class CosmicHourglass:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.turn = self.still = self.boom = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
            self.fog = kit.noise_volume(self.gl)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.age = frame.seed, frame.seed * 100., frame.seed * 90.
        step = self.ears.hear(frame)
        pace = .5 + .8 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.turn = kit.approach(self.turn, frame.powers[0], step, 2.2)
        self.still = kit.approach(self.still, frame.powers[1], step, 0.8)
        self.boom = kit.approach(self.boom, frame.powers[2], step, 1.1)
        self.s += step * self.pace * (1. - self.still) ** 2
        self.age += step

    def camera(self):
        s = self.age
        a = s * .055
        far = 5.6 + .5 * math.sin(s * .037)
        eye = np.array([far * math.sin(a), .95 + .7 * math.sin(s * .041), far * math.cos(a)])
        return kit.view_basis(eye, (0., -.12, 0.), (.02 * math.sin(s * .033), 1., 0.))

    def pose(self):
        """The glass lifts off the water as it turns over, all the way round, and the sand waits meanwhile."""
        x = self.turn * self.turn * (3. - 2. * self.turn)
        angle = math.tau * x
        return dict(run_=self.s, angle=angle, lift=.62 * math.sin(math.pi * min(1., max(0., x))) ** .7,
                    pour=max(0., min(1., (math.cos(angle) - .55) / .4)))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, turn=self.turn, still=self.still, boom=self.boom, **self.pose(), **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return CosmicHourglass(ctx, folder)
