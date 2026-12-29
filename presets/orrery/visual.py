"""Brass planets turn around a lamp in an old observatory, and their shadows cross the walls."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, line_, open_, tail;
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
uniform vec2 arm[7];
const vec4 WORLD[7] = vec4[7](vec4(.62,.07,1.32,0.),vec4(.92,.115,1.4,1.),vec4(1.32,.13,1.46,2.),vec4(1.7,.1,1.38,3.),vec4(2.25,.31,1.5,4.),vec4(2.92,.24,1.46,5.),vec4(3.5,.17,1.36,6.));
const vec3 LAMP = vec3(0.,1.5,0.);
const float ROOM = 7.2, WALL = 3.1;
vec3 seat(int i) { return vec3(arm[i].x*WORLD[i].x,WORLD[i].z,arm[i].y*WORLD[i].x); }
float cog(vec2 p, float r, float n, float turn) { float a = atan(p.y,p.x)+turn, l = length(p); float d = l-r-.022*smoothstep(-.35,.35,cos(a*n)); float s = abs(fract(a/TAU*6.)-.5)*TAU/6.*l; return max(d,-max(max(l-r+.07,r*.38-l),.035-abs(s-TAU/12.*l*0.-TAU/12.*l))); }
int part, which;
float machine(vec3 p) {
    float r = length(p.xz), d = 1e3, c; if (r > 4.1 || p.y > 2.4) return max(r-3.9,p.y-2.2); part = 0; d = max(r-.055-.02*step(.44,abs(fract(p.y*4.)-.5)),abs(p.y-.72)-.7); d = min(d,max(r-.42+.24*smoothstep(0.,.3,p.y),abs(p.y-.12)-.14)); d = min(d,max(r-.62,abs(p.y-.025)-.03));
    for (int i=0;i<7;i++) {
        float f = float(i), R = WORLD[i].x, h = .42+.1*f; vec2 u = arm[i]; vec3 o = vec3(u.x*R,WORLD[i].z,u.y*R), q = vec3(dot(p.xz,u),p.y,dot(p.xz,vec2(-u.y,u.x))); float big = i == 5 ? .54 : i == 2 ? .24 : WORLD[i].y, top = WORLD[i].z+(i == 5 ? .3 : WORLD[i].y);
        // Nothing of this arm lies outside its box, so most arms need no closer look.
        vec3 lo = vec3(-.5,h-.07,-max(big,.4)), hi = vec3(R+big,top,max(big,.4)), v0 = max(max(lo-q,q-hi),0.); if (dot(v0,v0) > d*d && d > 0.) continue; c = max(cog(q.xz,.36-.03*f,30.-2.*f,0.),abs(p.y-h)-.018); d = min(d,c); c = length(vec2(q.y-h,q.z))-.017; c = max(c,abs(q.x-R*.5)-R*.5); c = min(c,length(vec3(q.x+.42,(q.y-h),q.z))-.055); c = min(c,max(length(vec2(q.y-h,q.z))-.013,abs(q.x+.2)-.22)); c = min(c,max(length(vec2(q.x-R,q.z))-.013,max(h-q.y,q.y-o.y))); c = min(c,max(length(vec2(q.x-R,q.z))-.034,abs(q.y-h)-.03)); d = min(d,c); c = length(p-o)-WORLD[i].y; if (c < d) { d = c; part = 1; which = i; }
        if (i == 5) { vec3 v = p-o; v.yz *= rot(.42); c = max(max(length(v.xz)-.52,.31-length(v.xz)),abs(v.y)-.005)*.8; if (c < d) { d = c; part = 2; } } if (i == 2) { float a = s_*.9; vec3 v = o+vec3(cos(a)*.19,.05,sin(a)*.19); c = length(p-v)-.028; if (c < d) { d = c; part = 1; which = 7; } c = max(abs(length(p.xz-o.xz)-.19)-.004,abs(p.y-o.y-.0)-.004); if (c < d) { d = c; part = 0; } }
    }
    // Great graduated rings stand around everything.
    vec3 v = p-LAMP; v.xy *= rot(.41); c = max(abs(length(v.xz)-3.88)-.03,abs(v.y)-.016); c = min(c,length(vec2(abs(length(v.xz)-3.88)-.03,v.y))-.012); if (p.y < .1) c = max(c,.1-p.y); if (c < d) { d = c; part = 0; } c = length(p-LAMP)-.2; if (c < d) { d = c; part = 3; } return d;
}
float room(vec3 p) { float r = length(p.xz), d = p.y; if (r < 6.2 && p.y < 2.7) return min(d,ROOM-.6-r); float a = atan(p.z,p.x); float wall = ROOM-r, s = abs(mod(a,TAU/12.)-TAU/24.)*r; wall = min(wall,max(length(vec2(s,r-ROOM+.1))-.17,p.y-WALL)); wall = max(min(wall,ROOM-r),-(1.)); d = min(d,wall); d = min(d,max(ROOM-.42-r,abs(p.y-WALL)-.13)); d = min(d,max(ROOM-.3-r,abs(p.y-.12)-.12)); vec3 v = p-vec3(0.,WALL,0.); float R = length(v), e = asin(clamp(v.y/max(R,.01),-1.,1.)); float dome = ROOM-R; float rib = min(abs(mod(a,TAU/12.)-TAU/24.)*r-.07,abs(mod(e+.14,.314)-.157)*R-.05); dome = min(dome,max(rib,ROOM-R-.16)); dome = p.y > WALL ? dome : 9.; return min(d,dome); }
float world(vec3 p) { float a = machine(p), b = room(p); if (b < a) { part = 4; return b; } return a; }
vec3 lamp() { return mix(vec3(1.,.72,.4),dye(.09),.22); }
vec3 brass() { return mix(vec3(.95,.62,.25),dye(.1),.15); }
vec3 night(vec3 d) { float a = cloud(d*3.+2.), k = exp(-pow(dot(d,normalize(vec3(.6,.25,.7)))*3.2+.5*(a-.5),2.)); return vec3(.006,.01,.03)+stars(d,1.3)*1.4+mix(vec3(.18,.2,.36),dye(.65)*.5,.4)*k*pow(cloud(d*7.),2.)*1.8; }
vec3 globe(int i, vec3 n) { if (i == 0) return vec3(.45,.4,.36)*(.6+.8*puff(n*9.)); if (i == 1) return mix(vec3(.85,.66,.35),vec3(.95,.85,.6),cloud(n*vec3(1.5,5.,1.5)+s_*.02)); if (i == 2) { float l = smoothstep(.5,.54,cloud(n*3.3+4.)); return mix(mix(vec3(.03,.14,.4),mix(vec3(.12,.32,.1),vec3(.5,.42,.25),puff(n*7.)),l),vec3(.95),smoothstep(.55,.72,cloud(n*4.+s_*.03))+step(.88,abs(n.y))); } if (i == 3) return mix(vec3(.65,.24,.1),vec3(.4,.15,.08),cloud(n*4.)); if (i == 4) { float y = n.y*9.+1.2*puff(n*5.+vec3(s_*.05,0.,0.)); vec3 c = mix(vec3(.72,.5,.32),vec3(.93,.84,.7),.5+.5*sin(y*2.3)); return mix(c,vec3(.7,.22,.1),smoothstep(.2,.12,length((n-normalize(vec3(.8,-.35,.5)))*vec3(1.,1.7,1.)))); } if (i == 5) return mix(vec3(.85,.7,.45),vec3(.95,.85,.62),.5+.5*sin(n.y*17.)); if (i == 6) return mix(vec3(.12,.35,.75),vec3(.3,.65,.9),cloud(n*vec3(2.,7.,2.))); return vec3(.55); }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.85+q.x*right+q.y*up), c = vec3(0.); float t = .1, power = (.35+1.3*knobs.w)*(.8+.45*mood.x), g = grain(); vec3 ro = eye, tint = vec3(1.); float left = 1.;
    for (int bounce=0;bounce<2;bounce++) {
        t = .03; bool hit = false; for (int i=0;i<(bounce == 0 ? 80 : 34);i++) { vec3 p = ro+rd*t; float d = world(p); if (d < .0009*t+.0003) { hit = true; break; } t += d*.9; if (t > 17.) break; } vec3 p = ro+rd*t; world(p); int id = part, wh = which; vec2 e = vec2(1.,-1.)*(.0008+.0006*t); vec3 n = normalize(e.xyy*world(p+e.xyy)+e.yyx*world(p+e.yyx)+e.yxy*world(p+e.yxy)+e.xxx*world(p+e.xxx)+1e-9); vec3 m = reflect(rd,n), l = LAMP-p, k = vec3(0.); float r = length(l); l /= r; float shade = 1.; if (id != 3 && bounce == 0) { float s = .03, far = r-.24; for (int i=0;i<18;i++) { float h = machine(p+n*.01+l*s); shade = min(shade,.25+h*26./s); if (h < .0015) { shade = 0.; break; } s += clamp(h,.02,.5); if (s > far) break; } shade = clamp(shade,0.,1.); } vec3 light = lamp()*max(dot(n,l),0.)*shade*power*5.5/(.8+r*r*.42)+vec3(.05,.055,.09)*(1.+.6*n.y)+lamp()*.05*power+vec3(.12,.16,.28)*open_*.4;
        bool shiny = false; float keep = 0.;
        if (id == 3) { float gr = puff(n*4.+s_*.15); k = lamp()*(1.6+1.5*mood.x+.8*gr); }
        else if (id == 0 || id == 2) { vec3 base = id == 2 ? mix(vec3(.75,.6,.36),vec3(.4,.32,.2),step(.5,fract(length(p-seat(5))*31.))) : brass()*(.55+.5*puff(p*7.)); float mark = 0.; if (id == 0 && length(p.xz) > 3.6) mark = smoothstep(.2,.1,abs(fract(atan(p.z,p.x)*22.92)-.5)); base *= 1.-.55*mark; vec3 h = normalize(l-rd); k = base*(light*.8+lamp()*pow(max(dot(n,h),0.),45.)*shade*power*2.2/(1.+r*.3))+base*(night(m)*.25*open_+lamp()*(.1+.25*pow(.5+.5*m.y,2.))*power*.35); float ring_ = length(p.xz); if (id == 0 && abs(p.y-.72) < .36 && ring_ < .42) { float f = clamp(floor((p.y-.37)*10.),0.,6.); k += mix(lamp(),dye(.35+.08*f),.6)*tone(.05+.13*f)*.4; } }
        else if (id == 1) { vec3 v = wh < 7 ? normalize(p-seat(wh)) : n; v.xz *= rot(-s_*.4); vec3 base = globe(wh,v); float f = float(wh); k = base*light*1.25; k += dye(.3+.09*f)*pow(1.-max(dot(n,-rd),0.),3.)*(.12+1.5*tone(.06+.12*f)); }
        else {
            float R = length(p.xz), a = atan(p.z,p.x);
            if (n.y > .7 && p.y < .3) { // A marble floor, inlaid with a star map.
                float ring_ = min(min(abs(R-1.05),abs(R-4.3)),min(abs(R-4.95),abs(R-6.2))), spoke = abs(fract(a/TAU*12.)-.5)*TAU/12.*R; float inlay = smoothstep(.028,.012,ring_)+smoothstep(.02,.008,abs(spoke-TAU/24.*R))*step(4.3,R)*step(R,4.95); float star_ = abs(fract(a/TAU*16.+.5)-.5)*2.; inlay += step(R,4.15*(1.-.62*star_))*step(1.1,R)*(.35+.35*step(fract(a/TAU*16.+.5),.5)); vec3 base = mix(vec3(.1,.13,.17),vec3(.5,.47,.42),step(.5,fract(floor(R*1.2)*.5+floor(a/TAU*24.)*.5)))*(.6+.6*cloud(p*2.2)); base = mix(base,brass()*.8,clamp(inlay,0.,1.)*.75); k = base*light*1.2; k += mix(lamp(),dye(.5),.4)*smoothstep(.028,.0,ring_)*(.05+.9*echo(R,6.5,.6)); shiny = true; keep = max(.62*pow(1.-max(dot(n,-rd),0.),4.)-.045,0.); k += lamp()*pow(max(dot(m,l),0.),90.)*power*.5; }
            else if (p.y < WALL-.15) { // Shelves of old books between the pillars.
                float x = mod(a,TAU/12.)*R, bay = floor(a/TAU*12.), y = p.y*2.3, row = floor(y), fy = fract(y), bx = x*11.+3.*hash(row+bay*7.), id2 = floor(bx), h = hash2(vec2(id2+bay*50.,row)); bool pillar = R < ROOM-.06; vec3 base = pillar ? vec3(.36,.3,.25)*(.7+.5*puff(p*4.)) : fy > .9 || fy < .04 ? vec3(.2,.11,.055) : fy > .6+.27*h ? vec3(.02) : mix(mix(vec3(.3,.08,.05),vec3(.07,.16,.12),h),dye(h)*.35,.3)*(.45+.6*smoothstep(0.,.25,.5-abs(fract(bx)-.5))); if (!pillar && fy < .7 && abs(fy-.28) < .035) base = mix(base,brass()*.7,.7); k = base*light*1.7; if (!pillar) k += mix(lamp(),dye(.1+h*.7),.5)*step(.94,h)*tone(fract(h*37.)*.9)*.35*step(fy,.7); }
            else { // The dome: painted midnight blue, with gilded ribs and stars. It can open to the sky.
                vec3 v = normalize(p-vec3(0.,WALL,0.)); bool rib = length(p-vec3(0.,WALL,0.)) < ROOM-.04; vec3 base = rib ? brass()*.55 : mix(vec3(.05,.075,.2),dye(.62)*.12,.3)*(.7+.5*puff(p*2.)); k = base*light*(rib ? 1.7 : 2.4); if (!rib) { vec2 e2 = vec2(a*7.,asin(v.y)*9.), i2 = floor(e2), o = fract(e2)-.5; float h = hash2(i2); o -= (vec2(h,fract(h*31.))-.5)*.6; float s2 = smoothstep(.09,.03,length(o)+.05*sin(atan(o.y,o.x)*5.)); k += brass()*s2*step(.35,h)*(light*1.5+.05+1.4*tone(fract(h*19.)*.9)); k = mix(k,night(v)*1.15,smoothstep(0.,1.,open_*1.6-.6*fract(floor(a/TAU*12.)*.37))); } }
        }
        c += tint*k*left; if (!shiny || bounce == 1) { if (bounce == 0) break; } if (shiny && keep > .002) { left *= keep; ro = p+n*.01; rd = m; } else break; if (bounce == 0) t = length(p-eye); else t = 1e3;
    }
    rd = normalize(fwd*1.85+q.x*right+q.y*up); if (t > 900.) t = eye.y/max(-rd.y,1e-3);
    // Dust in the lamplight, cut by the shadows of the planets.
    { float end = min(t,10.), part_ = end/12.; vec3 sum = vec3(0.); for (int i=0;i<12;i++) { vec3 p = eye+rd*(float(i)+g)*part_, l = LAMP-p; float r = length(l), lit = 1.; l /= r; for (int k=3;k<7;k++) { vec3 o = seat(k)-p; float z = dot(o,l); if (z > 0. && z < r) lit *= smoothstep(WORLD[k].y*.8,WORLD[k].y*1.25,length(o-l*z)); } sum += lamp()*lit*(.4+1.1*puff(p*1.7+vec3(s_*.05,s_*.03,0.)))/(.35+r*r); } c += sum*part_*power*(.02+.16*knobs.y); vec3 o = LAMP-eye; float z = dot(o,rd), r = length(o-rd*z); if (z < t+.3) c += lamp()*(.012/(r*r+.03)+.1*exp(-r*2.5))*power; }
    if (tail > .003) { float a = s_*.45; vec3 o = vec3(3.1*cos(a),1.9+.45*sin(a*1.3),3.1*sin(a)*.72), w = normalize(o-LAMP), z = pass_(eye,rd,o,o+w*1.8+vec3(sin(a),.1,-cos(a)*.72)*.7); if (z.y < t) c += tail*mix(vec3(.6,.9,1.),dye(.52),.35)*(exp(-pow(z.x/(.03+.22*z.z),2.))*(1.-z.z)*(.7+.8*mood.x)+vec3(1.)*exp(-z.x*z.x*2500.)*exp(-z.z*18.)*2.); }
    c = c/(1.+.13*c); c *= 1.-.55*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


SPEEDS = (.92, .58, .43, .31, .17, .115, .08)


class Orrery:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = self.phase = None
        self.s = self.age = self.line_ = self.open_ = self.tail = 0.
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
            self.phase = None
        step = self.ears.hear(frame)
        pace = .15 + 1.3 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.line_ = kit.approach(self.line_, frame.powers[0], step, 2.4)
        self.open_ = kit.approach(self.open_, frame.powers[1], step, 2.6)
        self.tail = kit.approach(self.tail, frame.powers[2], step, 1.2)
        self.s += step * self.pace
        if self.phase is None:
            self.phase = [self.s * speed + 1.7 * i for i, speed in enumerate(SPEEDS)]
        # Each world keeps its own pace, or swings gently round until all of them stand in one line.
        lead = self.age * .07
        self.phase = [a + step * ((1. - self.line_) * speed * self.pace + self.line_ * 1.4 * math.sin(lead - a))
                      for a, speed in zip(self.phase, SPEEDS)]
        self.age += step

    def camera(self):
        s = self.age
        turn, far = .4 + s * .017, 5.3 + .5 * math.sin(s * .037)
        eye = np.array([far * math.sin(turn), 2.5 + .5 * math.sin(s * .043), far * math.cos(turn)])
        return kit.view_basis(eye, (.2 * math.sin(s * .041), 1.3 + .1 * math.sin(s * .031), 0.), (.02 * math.sin(s * .047), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, line_=self.line_, open_=self.open_, tail=self.tail, arm=[(math.cos(a), math.sin(a)) for a in self.phase], **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return Orrery(ctx, folder)
