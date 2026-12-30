"""A house without end where all six sides of every room are floors, and someone lives on each."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, tumble, loose, lights;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
uniform float run_;

float limb(vec3 p, vec3 a, vec3 b, float r) { vec3 d = b-a, q = p-a; return length(q-d*clamp(dot(q,d)/dot(d,d),0.,1.))-r; }
float soft(float a, float b, float k) { float h = max(k-abs(a-b),0.)/k; return min(a,b)-h*h*k*.25; }
// A faceless wooden figure, walking toward +x with y as its up. part_ tells its clothes from its skin.
float part_;
float person(vec3 p, float ph) {
    float near = length(p-vec3(0.,.48,0.))-.62; if (near > .25) return near;
    float s = sin(ph), k = cos(ph); vec3 hip = vec3(0.,.47,.045), f1 = vec3(.17*s,.035+.08*max(k,0.),.05), f2 = vec3(-.17*s,.035+.08*max(-k,0.),-.05), k1 = mix(hip,f1,.5)+vec3(.02+.06*max(k,0.),0.,0.), k2 = mix(hip*vec3(1.,1.,-1.),f2,.5)+vec3(.02+.06*max(-k,0.),0.,0.);
    float legs = min(min(limb(p,hip,k1,.047),limb(p,k1,f1,.034)),min(limb(p,hip*vec3(1.,1.,-1.),k2,.047),limb(p,k2,f2,.034))); legs = min(legs,min(limb(p,f1,f1+vec3(.065,-.008,0.),.026),limb(p,f2,f2+vec3(.065,-.008,0.),.026)));
    float body = limb(p*vec3(1.15,1.,.92),vec3(0.,.52,0.),vec3(.012,.69,0.),.078); body = soft(body,legs,.05); vec3 e1 = vec3(-.07*s,.58,.13), e2 = vec3(.07*s,.58,-.13); float arms = min(min(limb(p,vec3(.01,.725,.095),e1,.03),limb(p,e1,vec3(.06-.13*s,.47,.125),.024)),min(limb(p,vec3(.01,.725,-.095),e2,.03),limb(p,e2,vec3(.06+.13*s,.47,-.125),.024))); body = soft(body,arms,.04);
    float head = min((length((p-vec3(.03,.9,0.))*vec3(1.05,.82,1.2))-.07)*.85,limb(p,vec3(.01,.75,0.),vec3(.02,.84,0.),.028)); part_ = head < body ? 1. : legs < body+.012 && p.y < .5 ? 2. : 0.; return min(body,head);
}
float arch(vec2 p, float w, float h) { return p.y > h-w ? length(p-vec2(0.,h-w))-w : max(abs(p.x)-w,-p.y); }
vec3 cloth(float h) { return h < .3 ? vec3(.16,.2,.3) : h < .55 ? vec3(.42,.13,.1) : h < .8 ? vec3(.2,.25,.17) : vec3(.5,.36,.16); }

const float R = 6., IN = 2.86, DOOR = .82;
float mat_, id_, kind_; vec3 loc_;
float box(vec3 p, vec3 b, float r) { vec3 q = abs(p)-b+r; return length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.)-r; }
// Turns any point into the frame of the side it is nearest to: y is the height above that side.
vec3 stand(vec3 q, out float side) { vec3 a = abs(q); vec3 l; if (a.x > a.y && a.x > a.z) { side = q.x > 0. ? 0. : 1.; l = vec3(q.y,IN-a.x,q.z); } else if (a.y > a.z) { side = q.y > 0. ? 2. : 3.; l = vec3(q.z,IN-a.y,q.x); } else { side = q.z > 0. ? 4. : 5.; l = vec3(q.x,IN-a.z,q.y); } return l; }
float item(vec3 p, float k, float h) {
    if (k < 1.) { float d = max(length(p.xz)-.46,abs(p.y-.52)-.025); d = min(d,length(p.xz)-.035+step(.52,p.y)); d = min(d,max(length(p.xz)-.2,abs(p.y-.02)-.02)); d = min(d,max(abs(length(p.xz-vec2(.12,.1))-.05)-.012,abs(p.y-.6)-.055)); return min(d,(length((p-vec3(-.14,.62,-.08))*vec3(1.,.8,1.))-.085)); }
    if (k < 2.) { p.xz = rot(.785+1.57*floor(h*4.))*p.xz; float d = box(p-vec3(0.,.2,0.),vec3(.34,.13,.32),.07); d = min(d,box(p-vec3(-.3,.45,0.),vec3(.1,.36,.34),.08)); return min(d,box(vec3(p.x,p.y-.3,abs(p.z)-.36),vec3(.34,.22,.08),.06)); }
    if (k < 3.) { float d = max(length(p.xz)-.17,abs(p.y-.015)-.015); d = min(d,max(length(p.xz)-.016,abs(p.y-.45)-.45)); float s = p.y-.98; return min(d,max(length(p.xz)-.2+.3*s,abs(s)-.15)*.9); }
    float d = max(length(p.xz)-.15-.12*p.y,abs(p.y-.17)-.17); vec3 q = p-vec3(0.,.68,0.); float lf = length(q)-.33-.12*sin(q.x*17.+h*9.)*sin(q.y*15.)*sin(q.z*16.+h*5.); return min(min(d,lf*.55),max(length(p.xz)-.025,abs(p.y-.4)-.2));
}
float map(vec3 p) {
    vec3 i = floor(p/R+.5), q = p-i*R; float side; vec3 l = stand(q,side); float lat = max(abs(l.x),abs(l.z)), d = max(l.y,DOOR-lat); mat_ = 0.; float fr = max(abs(lat-DOOR-.07)-.08,abs(l.y)-.05); if (fr < d) { d = fr; mat_ = 1.; } { float sk = length(vec2(l.y,IN-lat))-.07; if (sk < d && lat < IN) { d = sk; mat_ = 1.; } }
    float hs = hash3(i*7.+side*1.7+3.); vec2 s = vec2(l.x < 0. ? -1. : 1.,l.z < 0. ? -1. : 1.); float h = fract(hs*17.+s.x*.31+s.y*.57), k = floor(fract(h*13.7)*4.), there = step(h,.35+.65*knobs.y); id_ = h; float up_ = loose*(.35+.5*h+.12*sin(run_*.7+h*30.)); vec3 v = vec3(l.x-s.x*1.72,l.y-up_,l.z-s.y*1.72);
    if (there > .5) { if (loose > .002) { float a = loose*(h*3.+run_*.16*(h-.5)*4.); v.y -= .4; v.xy = rot(a)*v.xy; v.yz = rot(a*.7)*v.yz; v.y += .4; } float g = length(v-vec3(0.,.5,0.)) > 1. ? length(v-vec3(0.,.5,0.))-.8 : item(v,k,h); if (g < d) { d = g; mat_ = 2.+k; loc_ = v; } if (k > 1.5 && k < 2.5) { float rug = max(length(l.xz-s*1.6)-.0-.62,l.y-.012); } }
    // Someone strolls round the doorway in the middle of every floor.
    float way = hs > .5 ? 1. : -1., a = way*run_*(.28+.1*hs)+hs*40.; vec2 w = rot(-a)*l.xz; vec3 m = vec3(w.y*way,l.y-loose*.5,(w.x-1.28)*-way); float g = person(m,run_*3.3+hs*20.); if (g < d) { d = g; mat_ = 9.; id_ = hs; }
    vec3 aq = abs(q); float mx = max(aq.x,max(aq.y,aq.z)), mn = min(aq.x,min(aq.y,aq.z)), mid = aq.x+aq.y+aq.z-mx-mn; return min(d,(mx-mid)*.7+.12);
}
void main() {
    vec2 q_ = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.05+q_.x*right+q_.y*up), c;
    float t = .05, g; vec3 p; for (int i=0;i<104;i++) { p = eye+rd*t; g = map(p); if (g < .001*t) break; t += g*.9; if (t > 44.) break; } vec3 air = mix(mix(vec3(.75,.56,.38),dye(.08),.25)*.55,vec3(.025,.03,.06),lights)*(.4+.8*knobs.w);
    if (t > 44.) c = air; else {
        p = eye+rd*t; map(p); float m = mat_, id = id_, skin = part_; vec3 lo = loc_; vec2 e = vec2(1.,-1.)*(.0009+.0006*t); vec3 n = normalize(e.xyy*map(p+e.xyy)+e.yyx*map(p+e.yyx)+e.yxy*map(p+e.yxy)+e.xxx*map(p+e.xxx)); vec3 i = floor(p/R+.5), q = p-i*R; float side; vec3 l = stand(q,side); float room = hash3(i+11.), hs = hash3(i*7.+side*1.7+3.), px = t*2./resolution.y;
        float ao = clamp(map(p+n*.08)/.08,0.,1.)*.4+clamp(map(p+n*.3)/.3,0.,1.)*.35+clamp(map(p+n*.8)/.8,0.,1.)*.25, gr = puff(p*3.)*.6+puff(p*11.)*.4, fine = puff(p*37.); vec3 paint = mix(vec3(.9,.85,.74),dye(room),.5), alb; float shine = .04;
        if (m < .5) { vec2 f = l.xz; float st = floor(hs*3.); if (l.y < -.01) alb = vec3(.7,.62,.5); else if (st < 1.) { vec2 b = floor(f*2.+.0); float ch = mod(b.x+b.y,2.); vec2 e2 = abs(fract(f*2.)-.5); alb = mix(vec3(.13,.12,.12),vec3(.86,.82,.74),ch)*(.85+.25*gr); alb = mix(alb,vec3(.4),smoothstep(.485-px*2.,.497,max(e2.x,e2.y))*.6); shine = .3; } else if (st < 2.) { float pl = floor(f.x*4.5), o = hash2(vec2(pl,side)), al = f.y*.7+o*5.; float gn = puff(vec3(f.x*14.,f.y*1.6+o*9.,1.))*.6+puff(vec3(f.x*40.,f.y*3.,o*9.))*.4; alb = mix(vec3(.3,.15,.06),vec3(.62,.38,.18),gn*.7+.3*hash2(vec2(floor(al),pl)))*1.1; alb *= 1.-.6*max(smoothstep(.47-px*4.,.495,abs(fract(f.x*4.5)-.5)),smoothstep(.492-px,.498,abs(fract(al)-.5))); shine = .16; } else { float r = length(f), ring_ = .5+.5*sin(r*17.); float ang = atan(f.y,f.x), pt = .5+.5*cos(ang*12.+sin(r*8.)*2.); alb = mix(mix(vec3(.36,.07,.06),dye(room+.5)*.4,.35),mix(vec3(.75,.55,.28),dye(room+.6),.25),smoothstep(.55,.75,ring_*pt)); alb = mix(vec3(.55,.45,.34)*(.8+.4*gr),alb*(.75+.5*fine),step(r,2.35)); alb *= 1.-.5*smoothstep(.05,.0,abs(r-2.35)); } alb = mix(alb,alb*paint*1.7,.4); }
        else if (m < 1.5) { alb = vec3(.9,.86,.78)*(.9+.15*fine); shine = .1; } else if (m < 2.5) { alb = lo.y > .56 ? mix(vec3(.85,.4,.15),vec3(.8,.85,.9),step(0.,lo.x)) : mix(vec3(.26,.12,.05),vec3(.5,.28,.12),puff(vec3(lo.x*20.,lo.y*3.,lo.z*3.)))*1.2; shine = .2; } else if (m < 3.5) { alb = mix(vec3(.12,.3,.28),dye(id*3.),.45)*(.75+.5*fine); } else if (m < 4.5) { alb = lo.y > .8 ? vec3(.95,.8,.55) : vec3(.5,.38,.16); shine = .3; } else if (m < 5.5) { alb = lo.y > .36 ? mix(vec3(.06,.2,.05),vec3(.25,.45,.12),fine) : vec3(.6,.27,.14)*(.8+.3*gr); } else { alb = (skin > 1.5 ? vec3(.09,.09,.12) : skin > .5 ? vec3(.84,.66,.48) : cloth(id))*(.8+.4*fine); }
        // Each room has a soft light at its heart and warm lamps in its corners.
        float note = tone(fract(room*7.)*.9), bright = mix(1.,.02,lights)*(1.1+2.*knobs.w); vec3 v = -q; float d2 = dot(v,v); float s2 = 1., s = .22, far = sqrt(d2); vec3 ld = v/far; for (int k=0;k<12;k++) { float h = map(p+n*.07+ld*s); s2 = min(s2,5.*h/s); s += clamp(h,.06,.5); if (s > far-.6 || s2 < .02) break; } s2 = clamp(s2,0.,1.); vec3 warm = mix(vec3(1.,.8,.55),dye(room*.7+.05),.22); c = alb*warm*bright*(max(dot(n,ld),0.)*s2*7.5/(d2+2.)+.3*ao)*(.75+.5*note);
        float k2 = 0.; { vec2 sg = vec2(l.x < 0. ? -1. : 1.,l.z < 0. ? -1. : 1.); float h = fract(hs*17.+sg.x*.31+sg.y*.57); if (floor(fract(h*13.7)*4.) == 2. && h < .35+.65*knobs.y) { vec3 lp = vec3(sg.x*1.72,.98+loose*.5,sg.y*1.72), w = lp-l; float dd = dot(w,w), nt = tone(fract(h*5.)*.9); vec3 gl = mix(vec3(1.,.6,.24),dye(h+.05),.3)*(.5+1.9*nt)*(.6+.8*knobs.w)*(1.+.8*lights); c += alb*gl*.7/(dd+.25)*ao*smoothstep(0.,.7,min(abs(l.x),abs(l.z))); if (m > 3.5 && m < 4.5 && lo.y > .8) c += gl*1.1; } }
        // Polished floors reflect a little of the room around them.
        float fr = shine+(1.-shine)*pow(1.-max(dot(n,-rd),0.),5.)*min(shine*3.,.7); vec3 rf = reflect(rd,n); c = mix(c,paint*warm*bright*(.16+.2*cloud(rf*1.5))*(.7+.6*note),fr*ao); if (m < 1.5 && m > .5) c += alb*mix(vec3(1.,.6,.3),dye(room),.5)*(.04+.6*tone(fract(hs*3.)*.9))*(.4+.6*lights);
        c = mix(c,air,1.-exp(-pow(t*.036,1.9)));
    }
    c = c/(1.+.12*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class EveryFloor:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.tumble = self.loose = self.lights = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
            self.fog = kit.noise_volume(self.gl)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.age = frame.seed, frame.seed * 600., frame.seed * 90.
        step = self.ears.hear(frame)
        pace = .3 + .4 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.tumble = kit.approach(self.tumble, frame.powers[0], step, 2.6)
        self.loose = kit.approach(self.loose, frame.powers[1], step, 2.4)
        self.lights = kit.approach(self.lights, frame.powers[2], step, 1.8)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        s, w = self.s, self.age
        eye = np.array([.32 * math.sin(s * .21), .3 * math.sin(s * .17 + 1.), s])
        yaw, pitch = .5 * math.sin(w * .059), .34 * math.sin(w * .047 + 1.)
        roll = w * .03 + math.pi / 2 * self.tumble
        aim = np.array([math.sin(yaw) * math.cos(pitch), math.sin(pitch), math.cos(yaw) * math.cos(pitch)])
        return kit.view_basis(eye, eye + aim, (math.sin(roll), math.cos(roll), 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, tumble=self.tumble, loose=self.loose, lights=self.lights, run_=self.age, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return EveryFloor(ctx, folder)
