"""A walk through a narrow sandstone canyon, where sunbeams fall between walls carved like silk."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, noon, flood, stars_;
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
uniform float run_;
const float SAND = -1.45;
float path(float z) { return 1.7*sin(z*.17)+.8*sin(z*.31+1.3); }
float sway(float y, float z) { return .62*sin(y*.62+z*.36)+.34*sin(y*1.13-z*.52+1.7); }
float wide(float y, float z) { return 1.2+.26*sin(y*.85+z*.47)+.16*sin(y*1.9-z*.8)+.3*smoothstep(.3,-1.5,y)-.05*max(y,0.); }
// Thin layers of stone; wind and water have worn each a little differently.
float layer(vec3 p) { return p.y+.5*sin(p.z*.23)+.22*sin(p.z*.71+p.y*.4)+.12*sin(p.x*1.3+p.z*.4); }
float sand(vec2 w) { return SAND+.07*sin(w.x*1.7+w.y*.5)+.018*sin(w.y*9.+1.6*sin(w.x*2.1)+w.x*3.); }
float map(vec3 p) { float y = p.y, k = layer(p), x = p.x-path(p.z)-sway(y,p.z), d = wide(y,p.z)-abs(x); d += .028*sin(k*9.)+.012*sin(k*27.+sin(k*5.)*2.)+.05*sin(p.z*2.3+y*1.9+x); return min(d*.62,(y-sand(p.xz))*.8); }
float walk(vec3 o, vec3 d) { float t = .02; for (int i=0;i<96;i++) { float g = map(o+d*t); if (g < .0009*t+.0004) return t; t += g; if (t > 30. || (o+d*t).y > 9.) return 1e3; } return t; }
vec3 sun() { return mix(vec3(1.35,1.02,.66),vec3(.24,.36,.66),stars_)*(.55+.9*knobs.w); }
vec3 sky(vec3 d) { return mix(mix(vec3(.5,.72,1.),dye(.6),.15)*1.9,vec3(.01,.02,.05)+stars(d,1.6)*3.+vec3(.12,.16,.3)*pow(cloud(d*6.),2.)*1.5,stars_); }
// Beams slip through the slot at intervals and lean across the canyon.
void beam(float k, out vec3 a, out vec3 b) { float z = k*4.5+1.5*hash(k*3.7), l = .9*(hash(k*5.1)-.5); a = vec3(path(z)+sway(SAND,z)*.3+l*2.+.4,8.5,z+.8); b = vec3(path(z-.9)+sway(SAND,z-.9)*.6-l*.5,SAND,z-.9); }
float power(float k) { return (.45+.55*step(.35,hash(k*9.3)))*(.75+.5*tone(fract(k*.37)*.8))*(1.+1.4*noon); }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.25+q.x*right+q.y*up), c;
    float t = walk(eye,rd); vec3 lit = sun(); vec3 warm = mix(vec3(1.,.36,.1),dye(.04),.3), plum = mix(vec3(.34,.08,.16),dye(.9)*.35,.3); float first = floor(eye.z/4.5);
    if (t > 900.) c = sky(rd); else {
        vec3 p = eye+rd*t; vec2 e = vec2(1.,-1.)*(.002+.0012*t); vec3 n = normalize(e.xyy*map(p+e.xyy)+e.yyx*map(p+e.yyx)+e.yxy*map(p+e.yxy)+e.xxx*map(p+e.xxx)); float y = p.y, k = layer(p), ground = smoothstep(.05,.02,y-sand(p.xz)), grain = puff(p*13.)*.6+puff(p*31.)*.4, ao = clamp(map(p+n*.25)/.16,0.,1.)*.6+.4;
        float bands = .5+.5*sin(k*13.+2.*sin(k*3.1)), fine = .5+.5*sin(k*57.+3.*sin(k*11.)); vec3 stone = mix(vec3(.72,.3,.13),vec3(.95,.56,.3),bands)*(.8+.2*fine)*(.72+.5*grain); stone = mix(stone,vec3(dot(stone,vec3(.4,.4,.2))),.34); { float near = smoothstep(3.5,.6,t); stone *= 1.+near*(.55*(puff(p*70.)-.5)+.5*(puff(p*vec3(38.,150.,38.))-.5)); stone *= 1.-.35*near*smoothstep(.93,.99,sin(k*41.+2.*sin(k*7.)+puff(p*9.)*1.5)); } stone = mix(stone,vec3(.93,.6,.36)*(.75+.45*grain),ground);
        // Daylight enters from above and bounces from wall to wall, growing redder as it sinks.
        float high = smoothstep(-2.,7.,y), top = exp((y-7.)*.42); vec3 bounce = mix(plum*1.1+vec3(.05,.05,.12),mix(mix(warm,vec3(1.,.62,.36),.55),vec3(1.,.84,.6),high),smoothstep(.05,.6,high))*(.62+1.9*high*high); bounce = mix(bounce,vec3(dot(bounce,vec3(.33)))*vec3(.75,.9,1.2),.8*stars_); c = stone*(bounce*ao*(1.+.5*noon)+vec3(.55,.68,.9)*top*.35*max(n.y*.6+.5,0.))*lit*1.25; c += stone*warm*lit*.13*ao*(.6-.4*n.y);
        for (int i=0;i<5;i++) { vec3 a, b; float f = first+float(i); beam(f,a,b); vec3 h = pass_(p,vec3(0.,0.,0.),a,b), u = normalize(a-b), w = p-b; float r = length(w-u*dot(w,u)), pw = power(f); c += stone*lit*pw*(max(dot(n,u),0.)*smoothstep(.42,.24,r+.1*(puff(p*3.)-.5))*2.6); vec3 l = b+vec3(0.,.25,0.)-p; float q2 = dot(l,l); c += stone*mix(warm,vec3(1.,.7,.4),.4)*lit*pw*max(dot(n,l)/sqrt(q2)*.8+.2,0.)*.7/(q2+.35)*ao; }
        float note = tone(fract(k*.11)*.9); c += stone*warm*(.02+.3*note)*bands*ao*(.35+.8*knobs.w)*(1.-ground)*(1.-.6*stars_); c += mix(vec3(.1,.7,.9),dye(.5),.4)*pow(fine*bands,3.)*(.06+.8*note)*stars_*(1.-ground)*ao;
        float level = SAND-.25+.8*flood, wet = rd.y < 0. ? (level-eye.y)/rd.y : 1e3; if (flood > .01 && wet < t && wet > 0.) { vec3 s = eye+rd*wet; vec2 g = vec2(sin(s.z*5.+run_*5.+sin(s.x*4.)*1.5)+.6*sin(s.x*9.-run_*3.+s.z*3.),sin(s.z*7.+run_*6.+s.x*2.)+.5*sin(s.x*5.+s.z*8.+run_*4.))*.035; vec3 sn = normalize(vec3(g.x,1.,g.y)), m = reflect(rd,sn); float f = .04+.96*pow(1.-max(dot(sn,-rd),0.),5.), z = 0.; for (int i=0;i<30;i++) { float g2 = map(s+m*z); if (g2 < .01 || z > 9.) break; z += g2*1.2; } vec3 w = s+m*z; float h2 = smoothstep(-2.,7.,w.y); vec3 re = z > 9. || w.y > 7. ? sky(m) : vec3(.85,.45,.2)*(mix(plum*.5,mix(warm,vec3(1.,.72,.42),h2),smoothstep(-.12,.62,h2))*(.12+1.15*h2*h2)*(.6+.4*sin(layer(w)*13.)))*lit*1.4; vec3 mud = mix(vec3(.42,.27,.16),mix(vec3(.1,.5,.5),dye(.48)*.2,.3),.55)*lit; float foam = smoothstep(.62,.8,puff(vec3(s.x*2.,0.,s.z*1.3+run_*2.2))*.6+puff(vec3(s.x*7.,3.,s.z*4.+run_*5.))*.4); c = mix(mix(c*.35,mud*.6,1.-exp(-(t-wet)*2.5)),re,f*.9+.08)+foam*vec3(.8,.75,.68)*lit*.3; }
        c = mix(c,mix(warm*.5,vec3(1.,.7,.42),.3)*lit*.34,(1.-exp(-t*.035))*.7*(1.-.6*stars_));
    }
    // Dust drifting through the beams makes them visible.
    for (int i=0;i<5;i++) { vec3 a, b; float f = first+float(i); beam(f,a,b); vec3 h = pass_(eye,rd,a,b); if (h.y <= 0.) continue; vec3 p = eye+rd*min(h.y,t), u = normalize(a-b), w = p-b; float r = length(w-u*dot(w,u)), ds = puff(p*1.6+vec3(0.,-s_*.05,s_*.03))*.65+puff(p*5.+vec3(s_*.06,-s_*.04,0.))*.35, core = smoothstep(.46,.1,r)*smoothstep(-.6,.5,t-h.y+.3), thin = 1./max(length(cross(rd,u)),.35); c += lit*vec3(1.,.86,.66)*core*thin*power(f)*(.05+.75*smoothstep(.32,.75,ds))*(.3+1.5*knobs.y)*smoothstep(.3,1.6,h.y); }
    c = c/(1.+.12*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class SlotCanyon:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.noon = self.flood = self.stars_ = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
            self.fog = kit.noise_volume(self.gl)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.age = frame.seed, frame.seed * 900., frame.seed * 90.
        step = self.ears.hear(frame)
        pace = .28 + .3 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.noon = kit.approach(self.noon, frame.powers[0], step, 1.6)
        self.flood = kit.approach(self.flood, frame.powers[1], step, 2.8)
        self.stars_ = kit.approach(self.stars_, frame.powers[2], step, 2.6)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        z, w = self.s, self.age
        def middle(y, z):
            path = 1.7 * math.sin(z * .17) + .8 * math.sin(z * .31 + 1.3)
            return path + .62 * math.sin(y * .62 + z * .36) + .34 * math.sin(y * 1.13 - z * .52 + 1.7)
        y = -.15 + .12 * math.sin(w * .13)
        eye = np.array([middle(y, z), y, z])
        rise = .75 + .5 * math.sin(w * .047)
        aim = np.array([.5 * (middle(y, z + 2.2) + middle(y + rise, z + 3.4)), y + rise, z + 3.2])
        return kit.view_basis(eye, aim, (.06 * math.sin(w * .061), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, noon=self.noon, flood=self.flood, stars_=self.stars_, run_=self.age, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return SlotCanyon(ctx, folder)
