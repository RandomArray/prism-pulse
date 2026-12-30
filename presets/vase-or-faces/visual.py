"""A marble vase, or two faces about to speak. The light decides which one you see."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, faces, talk, cracks;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
uniform float outline_[129];
uniform float run_;
float curve(float y) { float k = clamp((y+1.6)/3.2,0.,.9999)*128., i = floor(k); return mix(outline_[int(i)],outline_[min(int(i)+1,128)],k-i); }
// The two sides can move their mouths apart from each other.
float edge(float y, float side) { float open_ = talk*(side < 0. ? smoothstep(.12,.7,tone(.12)) : smoothstep(.12,.7,tone(.6))), low = smoothstep(-.12,-.2,y); float d = curve(y+open_*.085*low*smoothstep(-1.1,-.6,y)); return d+open_*.10*exp(-pow((y+.16+open_*.035)/(.035+.03*open_),2.)); }
float radius(vec3 p) { float x = p.x/max(length(p.xz),.01), y = p.y; if (talk < .003) return curve(y); return mix(edge(y,-1.),edge(y,1.),smoothstep(-.35,.35,x)); }
float map(vec3 p) { float r = length(p.xz), a = atan(p.z,p.x)+run_*.12, y = p.y, fl = .014*(.3+1.4*knobs.y)*(abs(sin(a*12.))-.6)*smoothstep(-1.45,-1.1,y)*smoothstep(1.35,1.1,y)*abs(p.z)/max(r,.01); float d = (r-radius(p)-fl)*.62; d = max(d,abs(y)-1.55); d = max(d,-(max(r-curve(y)+.07,1.2-y))); return min(d,max(max(r-1.35,y+1.55),-y-1.9)); }
vec3 heads(vec2 w, float lit) {
    // What lies beyond the vase, read as two people face to face.
    float s = sign(w.x), y = w.y, d = abs(w.x)-edge(y,s); vec2 e = vec2(.02,0.); float ax = abs(w.x), far = -min(min((length((vec2(ax,y)-vec2(1.1,.42))/vec2(.8,.83))-1.)*.8,max(ax-1.35,y+.1)),max(ax-1.1,abs(y-.1)-.62));
    #define DEEP(u) (sqrt(max(1.-pow(1.-clamp((abs((u).x)-edge((u).y,s))/.75,0.,1.),2.),0.))*.55+.05*sin(clamp((abs((u).x)-edge((u).y,s))*6.,0.,3.14))*exp(-pow(((u).y-.08)*5.,2.)))
    float h = 0., hx = 0., hy = 0.; for (int i=-2;i<=2;i++) { float o = float(i)*.075; h += DEEP(w+vec2(0.,o))*.2; hx += (DEEP(w+vec2(e.x,o))-DEEP(w+vec2(-e.x,o)))*.2; } hy = (DEEP(w+vec2(0.,.06))-DEEP(w-vec2(0.,.06)))/3.; vec3 n = normalize(vec3(-hx,-hy,.045)); vec3 skin = s < 0. ? mix(vec3(.9,.5,.3),dye(.05),.35) : mix(vec3(.35,.55,.85),dye(.58),.35); skin *= .85+.3*puff(vec3(w*6.,2.));
    vec2 u = vec2(d,y); float hair = smoothstep(.0,.05,(d-.42-.25*sin(y*2.+1.))*.6+(y-.78)*.9+.025*sin(d*17.+y*9.)); skin = mix(skin,skin*.28*(1.+.45*sin(length(vec2(ax-1.0,y-.2))*70.+5.*puff(vec3(w*4.,1.)))),hair);
    vec2 q = (u-vec2(.2,.385))*vec2(1.,1.5); float lid = length(q*vec2(1.,1.25+.8*step(0.,q.y)*0.))-.085; float eye_ = smoothstep(.012,-.008,max(lid,-q.x-.07)); vec3 white = mix(vec3(.95,.93,.9),mix(vec3(.06,.05,.05),skin*.6,smoothstep(.02,.034,length(q-vec2(-.035,0.)))*.0),smoothstep(.042,.034,length(q-vec2(-.038,0.)))); skin = mix(skin,skin*.35,smoothstep(.03,.0,abs(lid))*smoothstep(-.09,-.05,q.x)); vec3 key = normalize(vec3(-s*.75,.45,.6)); vec3 c = skin*(vec3(1.25,1.12,1.)*max(dot(n,key),0.)+.22); c = mix(c,white*.8,eye_); float brow = smoothstep(.03,.012,abs(u.y-.55-.05*sin((u.x-.05)*7.))-.004)*smoothstep(.06,.1,u.x)*smoothstep(.4,.32,u.x); c *= 1.-.65*brow; c *= 1.-.55*smoothstep(.022,.006,abs(y+.155+.03*sin(d*9.)))*smoothstep(.24,.1,d); c *= 1.-.4*smoothstep(.05,.02,length((u-vec2(.075,.075))*vec2(1.,1.6)));
    vec2 v = (vec2(ax,y)-vec2(1.2,.2))*vec2(1.3,.85); float ear = min(abs(length(v)-.14),abs(length(v-vec2(-.01,.01))-.07)+.012); c *= 1.-.45*smoothstep(.035,.0,ear)*step(hair,.6); return c*smoothstep(-.015,.02,far)*smoothstep(-1.7,-1.,y)*lit;
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*4.6+q.x*right+q.y*up), c; float swap = smoothstep(-.35,.35,sin(run_*.16-.9)); swap = max(swap*.92,faces); float day = 1.-swap;
    float g = -dot(eye,fwd)/dot(rd,fwd); vec3 w3 = eye+rd*g; vec2 w = vec2(dot(w3,right),w3.y); vec2 b = w*vec2(.5,.6); vec3 wall = mix(vec3(.03,.035,.06),dye(.65)*.12,.5)*(1.2-.5*length(b)); vec3 glow = mix(mix(vec3(1.,.72,.42),dye(.1),.3),mix(vec3(.45,.65,1.),dye(.6),.3),smoothstep(-.6,.6,w.x))*(.75+.35*mood.x)*(1.15-.35*length(b)); vec3 h = heads(w,1.); float sk = smoothstep(.1,1.,faces); vec3 bg = mix(wall,mix(glow,h,sk*.96),swap)*(.5+.9*knobs.w); c = bg;
    float t = 7.5; bool hit = false; for (int i=0;i<90;i++) { float d = map(eye+rd*t); if (d < .0012) { hit = true; break; } t += d; if (t > 14.5) break; }
    if (hit) { vec3 p = eye+rd*t; vec2 e = vec2(1.,-1.)*.0018; vec3 n = normalize(e.xyy*map(p+e.xyy)+e.yyx*map(p+e.yyx)+e.yxy*map(p+e.yxy)+e.xxx*map(p+e.xxx)); float a = atan(p.z,p.x)+run_*.12; vec3 o = vec3(cos(a)*length(p.xz),p.y,sin(a)*length(p.xz)); float vn = cloud(o*1.7+.6*puff(o*2.)), v2 = cloud(o*3.+9.), vein = smoothstep(.035,.0,abs(vn-.5))*.7+smoothstep(.02,.0,abs(v2-.52))*.35; bool foot = p.y < -1.549; vec3 stone = foot ? mix(vec3(.12,.1,.1),vec3(.3,.26,.24),v2) : mix(vec3(.93,.9,.86),vec3(.45,.47,.52),vein*.75); float ao = clamp(map(p+n*.1)/.062,0.,1.)*.5+.5;
        vec3 key = normalize(-fwd*.7-right*.75+vec3(0.,.65,0.)), rim = normalize(right*.9+fwd*.25+vec3(0.,.25,0.)), m = reflect(rd,n); float lum = .5+.9*knobs.w; vec3 lit = stone*(vec3(1.25,1.12,.96)*max(dot(n,key),0.)+vec3(.45,.6,.95)*max(dot(n,rim),0.)*.55+vec3(.1,.11,.15)*ao)*lum; lit += vec3(1.,.95,.88)*pow(max(dot(m,key),0.),70.)*.6+.05*pow(1.-max(dot(n,-rd),0.),4.); c = lit*(day*.985+.004)*(.85+.3*mood.x)+stone*glow*pow(1.-max(dot(n,-rd),0.),3.)*swap*.12*(1.-sk);
        float crack = smoothstep(.022,.004,abs(puff(o*2.6+1.3*puff(o*1.1))-.5))*(foot ? 0. : 1.); float nt = tone(clamp((p.y+1.5)/3.,0.,1.)*.9); c += crack*mix(vec3(1.,.66,.2),dye(.1),.25)*cracks*(.5+1.9*nt); float band = smoothstep(.02,.008,abs(p.y-1.22))+smoothstep(.02,.008,abs(p.y+1.2)); c += band*mix(vec3(.9,.6,.22),dye(.08),.2)*(foot ? 0. : 1.)*(.15+.85*nt)*(.3+.7*day); }
    c = c/(1.+.12*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


# Radius of the vase from foot to rim, as (height, radius). The same line is a face seen from the side.
OUTLINE = ((-1.6, 1.02), (-1.45, 1.0), (-1.32, .86), (-1.12, .80), (-.92, .78), (-.76, .70), (-.66, .56), (-.56, .455), (-.45, .435), (-.35, .505),
           (-.27, .43), (-.205, .39), (-.15, .49), (-.095, .365), (-.03, .385), (.02, .45), (.055, .37), (.10, .245), (.16, .25), (.33, .43),
           (.47, .565), (.56, .545), (.66, .50), (.82, .515), (1.0, .585), (1.16, .72), (1.3, .92), (1.4, .97), (1.6, 1.0))


def outline(count=129):
    """The profile as a smooth curve through the points, sampled evenly from -1.6 to 1.6."""
    y, r = np.array(OUTLINE).T
    slope = np.gradient(r, y)
    at = np.linspace(y[0], y[-1], count)
    i = np.clip(np.searchsorted(y, at, "right") - 1, 0, len(y) - 2)
    h = y[i + 1] - y[i]
    t = (at - y[i]) / h
    curve = ((1 + 2 * t) * (1 - t) ** 2 * r[i] + t * (1 - t) ** 2 * h * slope[i]
             + t * t * (3 - 2 * t) * r[i + 1] + t * t * (t - 1) * h * slope[i + 1])
    return [float(v) for v in curve]


class VaseOrFaces:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.profile = outline()
        self.s = self.age = self.faces = self.talk = self.cracks = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
            self.fog = kit.noise_volume(self.gl)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.age = frame.seed, frame.seed * 60., frame.seed * 90.
        step = self.ears.hear(frame)
        pace = .7 + .8 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.faces = kit.approach(self.faces, frame.powers[0], step, 2.0)
        self.talk = kit.approach(self.talk, frame.powers[1], step, 1.2)
        self.cracks = kit.approach(self.cracks, frame.powers[2], step, 1.8)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        w = self.age
        a = .5 * math.sin(w * .043)
        eye = np.array([10.5 * math.sin(a), .1 + .35 * math.sin(w * .031), -10.5 * math.cos(a)])
        return kit.view_basis(eye, (0., -.08 + .05 * math.sin(w * .037), 0.), (0., 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, faces=self.faces, talk=self.talk, cracks=self.cracks, run_=self.s, outline_=self.profile, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return VaseOrFaces(ctx, folder)
