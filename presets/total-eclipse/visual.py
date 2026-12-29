"""The moon covers the sun above a ring of standing stones, and its crown fills the sky."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, bead, flares, runes;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
float box(vec3 p, vec3 b) { p = abs(p)-b; return length(max(p,0.))+min(max(p.x,max(p.y,p.z)),0.); }
vec3 stars(vec3 d, float size) {
    vec3 c = vec3(0.); for (int k=0;k<3;k++) { float f = float(k); vec3 g = d*(38.+40.*f), i = floor(g), o = fract(g)-.5; float h = hash3(i+f*9.); if (h < .94) continue; o -= (vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.6; float r = length(o-d*dot(o,d)), big = pow(fract(h*911.),7.); c += mix(vec3(.65,.8,1.),vec3(1.,.75,.5),fract(h*47.))*exp(-r*r*(1500.-900.*big)/size)*(.3+2.2*big)*(.7+.7*tone(fract(h*7.)*.9)); } return c;
}
float grain() { return fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))); }
const vec3 SUN = normalize(vec3(0.,.4,-1.));
const float DISC = .115;
float knoll(vec2 p) { return .22*puff(vec3(p*.35,1.))+.05*puff(vec3(p*1.6,2.))-.12; }
float block(vec3 p, vec3 b, float k) { float d = box(p,b); if (d > .35) return d-.1; return box(p,b-.05)-.05-.075*(puff(p*2.6+k*5.)-.45)-.02*puff(p*11.+k); }
float ring(vec3 p) {
    if (length(p.xz) > 5.2) return length(p.xz)-4.7; if (p.y > 2.9) return p.y-2.6; float n = 15., a = atan(p.x,p.z)/TAU*n, k = mod(floor(a+.5),n); float d = 1e3; { float w = (floor(a+.5))*TAU/n; vec3 q = p; q.xz = vec2(p.x*cos(w)-p.z*sin(w),p.x*sin(w)+p.z*cos(w)); q.z -= 4.; float h = .92+.09*hash(k); q.x += q.y*.05*(hash(k+4.)-.5); if (hash(k*3.+1.) > .16) d = block(q-vec3(0.,h-.1,0.),vec3(.4,h,.2),k); } { float m = floor(a), w = (m+.5)*TAU/n; vec3 q = p; q.xz = vec2(p.x*cos(w)-p.z*sin(w),p.x*sin(w)+p.z*cos(w)); q.z -= 3.92; m = mod(m,n); if (hash(m*3.+1.) > .16 && hash(mod(m+1.,n)*3.+1.) > .16 && hash(m+20.) > .3) d = min(d,block(q-vec3(0.,1.94,0.),vec3(.8,.15,.22),m+30.)); }
    // Two great gates stand inside, either side of the view to the sun.
    vec3 q = vec3(abs(p.x)-1.75,p.y,p.z+.7); float side = step(0.,p.x); q.xz *= rot(.62); d = min(d,block(vec3(abs(q.x)-.48,q.y-1.1,q.z),vec3(.27,1.25,.21),side+50.)); d = min(d,block(q-vec3(0.,2.46,0.),vec3(.86,.18,.27),side+60.)); q = p-vec3(.25,.12,.7); q.xz *= rot(.2); return min(d,block(q,vec3(.75,.16,.3),70.));
}
int what;
float world(vec3 p) { float g = (p.y-knoll(p.xz))*.85, d = ring(p)*.8; what = d < g ? 1 : 0; return min(d,g); }
vec3 crown() { return mix(vec3(.93,.95,1.),dye(.58),.16); }
vec3 dusk() { return mix(vec3(1.,.45,.17),dye(.05),.3); }
// The corona: long streamers along the sun's equator, short plumes at its poles.
vec3 corona(vec3 d) {
    float z = dot(d,SUN); if (z < .3) return vec3(0.); vec3 rx = normalize(cross(vec3(0.,1.,0.),SUN)), ry = cross(SUN,rx); vec2 g = vec2(dot(d,rx),dot(d,ry))/z/DISC; g *= rot(.35); float r = length(g); vec2 a = g/max(r,.001); vec3 c = vec3(0.);
    float broad = puff(vec3(a*2.6+3.,s_*.03+r*.16)), fine = puff(vec3(a*8.+r*.05*a.yx,r*.22-s_*.045)), thread = puff(vec3(a*27.,r*.3-s_*.06)), wide = .55+.75*a.x*a.x; float ray_ = .25+2.3*pow(broad,2.2)*(.35+1.3*fine)*(.6+.8*thread); float x = max(r,1.); float level = tone(.08+.8*fract(atan(a.y,a.x)/TAU*2.+.5)); float glow = (1.15*pow(x,-5.5)+.62*pow(x,-2.1/wide)*ray_*smoothstep(9.,2.,x))*(.5+1.1*knobs.y); c += crown()*glow*(.85+.35*mood.x+.55*level*smoothstep(1.,2.4,x)); c += dye(.62+.1*broad)*pow(x,-2.)*level*level*.45*ray_*smoothstep(1.,1.6,x);
    // Red loops at the rim.
    float loops = 0.; for (int i=0;i<6;i++) { float f = float(i), w = f*1.13+.6+.1*sin(s_*.07+f); vec2 o = vec2(cos(w),sin(w)); vec2 v = vec2(dot(g,vec2(-o.y,o.x)),dot(g,o)-1.); if (dot(g,o) < 0.) continue; float size = (.035+.05*hash(f))*(1.+3.2*flares*(.6+.5*sin(s_*.4+f*2.))); float n = puff(vec3(v*9.,s_*.3+f)); loops += exp(-pow((length(v*vec2(1.,.8))-size)/(size*.32)+(n-.5)*2.,2.))*(.45+1.1*tone(.1+.13*f)+flares); } c += vec3(1.,.22,.3)*(loops*.9+exp(-pow((r-1.004)*60.,2.))*.7*(.4+fine)); if (r < 1.) c = crown()*.012*(.6+puff(vec3(g*3.,1.)))*smoothstep(1.,.9,r)+c*smoothstep(.985,1.,r);
    // The diamond: the first bead of sunlight past the edge of the moon.
    vec2 b = g-vec2(.71,.71)*1.005; float q = length(b), spin = atan(b.y,b.x); c += vec3(1.,.97,.9)*bead*(exp(-q*q*70.)*9.+.16/(q*q+.05)+.35*exp(-q*.55)+pow(max(cos(spin*3.+.6),0.),60.)*exp(-q*.7)*1.1); return c;
}
vec3 sky(vec3 d) { float h = max(d.y,0.), dim = .4+1.3*knobs.w; vec3 c = mix(mix(vec3(.05,.085,.17),dye(.6)*.16,.3),vec3(.008,.014,.045),smoothstep(0.,.75,h))*dim; c += dusk()*(exp(-h*13.)*.62+exp(-h*4.5)*.1)*dim; vec2 w = d.xz/(h+.1); float n = cloud(vec3(w*.75+s_*.012,3.)); c = mix(c,dusk()*.3*dim*exp(-h*3.),smoothstep(.55,.75,n)*smoothstep(.02,.1,h)*smoothstep(.45,.15,h)*.65); c += stars(d,1.2)*smoothstep(.05,.3,h)*(1.-.8*bead)*smoothstep(1.2,3.,length(cross(d,SUN))/DISC); return c+vec3(.25,.35,.55)*bead*.18; }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.35+q.x*right+q.y*up), c = sky(rd)+corona(rd); float t = .1; bool hit = false; for (int i=0;i<80;i++) { vec3 p = eye+rd*t; float d = world(p); if (d < .001*t) { hit = true; break; } t += d; if (t > 60. || p.y > 3.2 && rd.y > 0.) break; }
    // Hills on the horizon.
    if (!hit) { float a = atan(rd.x,-rd.z), h = .035+.055*puff(vec3(a*5.,1.,2.))+.018*puff(vec3(a*19.,4.,2.)); c = mix(c,mix(vec3(.02,.025,.045),dusk()*.12,.5),smoothstep(.002,-.002,rd.y-h)); h = .012+.04*puff(vec3(a*8.+5.,7.,2.)); c = mix(c,vec3(.012,.015,.026),smoothstep(.002,-.002,rd.y-h)); }
    else {
        vec3 p = eye+rd*t; world(p); int id = what; vec2 e = vec2(1.,-1.)*(.001+.0006*t); vec3 n = normalize(e.xyy*world(p+e.xyy)+e.yyx*world(p+e.yyx)+e.yxy*world(p+e.yxy)+e.xxx*world(p+e.xxx)+1e-9); float lit = max(dot(n,SUN),0.), shade = 1.; if (lit > 0.) { float s = .05; for (int i=0;i<22;i++) { float h = ring(p+n*.02+SUN*s); shade = min(shade,h*9./s); if (h < .002) { shade = 0.; break; } s += clamp(h,.05,.6); if (p.y+SUN.y*s > 2.9) break; } } vec3 light = crown()*(1.7+.8*mood.x+4.*bead)*lit*shade*(.5+.7*knobs.y); vec3 amb = vec3(.12,.16,.27)*(.7+.6*n.y)+dusk()*(1.-abs(n.y))*.2; amb *= .5+1.1*knobs.w; float ao = clamp(world(p+n*.3)/.22,.2,1.), rim = pow(1.-max(dot(n,-rd),0.),4.);
        if (id == 1) { vec3 base = vec3(.42,.4,.37)*(.5+.75*cloud(p*2.3)); base = mix(base,vec3(.3,.31,.12),smoothstep(.55,.72,puff(p*3.7))*.5); c = base*(light*1.6+amb*ao*1.5)+crown()*rim*lit*.4;
            // Carved spirals and strokes that take light from the music.
            float a = atan(p.x,p.z), side = floor(a/TAU*15.+.5), y = p.y; vec2 u = vec2((a/TAU*15.-side)*1.6,y); vec2 cell = floor(u*vec2(3.2,3.2)), v = fract(u*3.2)-.5; float h = hash2(cell+side*7.), w = length(v), s = h < .34 ? abs(fract(w*5.-atan(v.y,v.x)/TAU)-.5)*.2+step(.42,w) : h < .67 ? min(abs(v.x)+step(.36,abs(v.y)),abs(abs(v.x)-(v.y+.1))+step(.3,abs(v.y))) : min(abs(w-.3),abs(w-.12)); float carve = smoothstep(.07,.025,s)*step(.35,fract(h*9.))*step(.2,y)*step(y,1.8); float level = tone(.05+.055*mod(side,15.)); vec3 k = dye(.45+.025*side); c *= 1.-.45*carve; c += k*carve*(.015+.3*level*level+runes*(.35+2.4*level+1.3*echo(y,1.8,1.2))); }
        else { float blade = puff(vec3(p.x*30.,2.,p.z*30.)), tuft = puff(vec3(p.xz*3.,5.)); vec3 base = mix(vec3(.05,.085,.035),vec3(.13,.13,.06),tuft)*(.35+1.3*blade); c = base*(light*1.6+amb*ao*2.2); c += crown()*.035*pow(blade,3.)*shade*pow(max(dot(rd,normalize(vec3(SUN.x,-.12,SUN.z))),0.),6.)*(1.+3.*bead); float r = length(p.xz); c += dye(.5)*runes*(exp(-pow((r-4.)*2.2,2.))*.07*(1.+3.*mood.x)+.05*echo(r,5.,.9)); }
        c = mix(c,sky(normalize(vec3(rd.x,.025,rd.z)))*.55,1.-exp(-max(t-5.,0.)*.024));
    }
    // Ground mist, brighter toward the sun.
    { float a = max((.55-eye.y)/rd.y,0.), end = min(hit ? t : 40.,40.), lo = rd.y < 0. ? a : 0., hi = rd.y < 0. ? end : min(end,a); if (hi > lo) { float part = min(hi-lo,22.)/10., g = grain(); float sum = 0.; for (int i=0;i<10;i++) { vec3 p = eye+rd*(lo+(float(i)+g)*part); sum += puff(vec3(p.x*.7+s_*.07,p.y*2.,p.z*.7))*smoothstep(.6,.0,p.y)*.055; } sum = 1.-exp(-sum*part); c = mix(c,(crown()*(.13+.5*bead+.09*mood.x)*pow(max(dot(rd,SUN),0.),3.)+dusk()*.07+dye(.5)*runes*.05)*(.5+knobs.w),sum*.75); } }
    c = c/(1.+.12*c); c *= 1.-.5*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class TotalEclipse:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.bead = self.flares = self.runes = 0.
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
        pace = .15 + 1. * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.bead = kit.approach(self.bead, frame.powers[0], step, 1.5)
        self.flares = kit.approach(self.flares, frame.powers[1], step, 1.2)
        self.runes = kit.approach(self.runes, frame.powers[2], step, 1.3)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        s = self.s
        turn, far = .24 * math.sin(s * .047), 8.4 + .8 * math.sin(s * .037)
        eye = np.array([far * math.sin(turn), .95 + .22 * math.sin(s * .053), far * math.cos(turn)])
        return kit.view_basis(eye, (.3 * math.sin(s * .041), 2.6 + .15 * math.sin(s * .031), 0.), (.03 * math.sin(s * .043), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, bead=self.bead, flares=self.flares, runes=self.runes, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return TotalEclipse(ctx, folder)
