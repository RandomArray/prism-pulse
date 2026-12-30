"""A sunlit hall with three gravities. What is a wall to one walker is a floor to another."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, sketch, tumble, lamps;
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

const float B = 5., E = 7.2;
float low(float x) { return mix(-B,-1.5,clamp((x+2.5)/4.,0.,1.)); }
float high(float x) { return mix(.8,3.4,clamp((x+1.6)/3.,0.,1.)); }
float mat_, who_; vec3 at_;
float rails(vec3 q, float z0, float h, float run) { float s = abs(abs(q.z-z0)-.6), d = length(vec2(s,(q.y-h-.56)*.8))-.032, x = (fract(q.x/run)-.5)*run; return min(d,max(length(vec2(x,s))-.02,abs(q.y-h-.28)-.28)); }
float crowd(vec3 q, float z0, float way, float lane) { float S = 3.4, g = q.x*way-run_*(.34+.05*lane)+lane*1.3, id = floor(g/S), x = g-(id+.5)*S, c = (q.x*way-x)*way; float h = lane < 1. ? low(c) : high(c); if (lane < 1. && c < -2.5) h = -B; float d = person(vec3(x,q.y-h-.03,(q.z-z0)*way),(x-g)*0.+run_*3.3*(1.+.1*lane)+id*2.); return min(d,max(S*.5-abs(x),0.)+.25); }
// Everything that obeys the gravity whose "up" is q.y.
float realm(vec3 q, float tag) {
    float d = 1e3, w = 1e3, a = q.z+3.4, b1 = max(abs(a)-1.05,q.y+.1), b2 = max(abs(q.z-1.2)-1.05,max(.4-q.y,q.y-5.)); if (b1 > .3) d = b1; else { float n = (q.x+2.5)/.2857, top = q.x < -2.5 ? -B-1. : q.x > 1.5 ? -1.5 : -B+(floor(n)+1.)*.25; float s = max(max(abs(a)-.66,q.y-top),-2.5-q.x); s = max(s,-(length(vec2(q.x-3.25,max(q.y+3.35,0.)))-1.15)); s = max(s,-(length(vec2(q.x-.65,max(q.y+4.15,0.)))-.62)); d = s*.8; if (q.x > -2.9) d = min(d,max(rails(q,-3.4,low(q.x),.2857),-2.6-q.x)); }
    if (b2 > .3) d = min(d,b2); else { float n = (q.x+1.6)/.3, sl = high(q.x), top = q.x < -1.6 ? .8 : q.x > 1.4 ? 3.4 : .8+(floor(n)+1.)*.26; float s = max(max(abs(q.z-1.2)-.66,q.y-top),sl-.3-q.y); d = min(d,s*.75); d = min(d,rails(q,1.2,sl,.3)); }
    // The two walls this realm walks between, with its doors and garden windows.
    if (q.x+B > .35) d = min(d,q.x+B-.2); else { vec2 l = q.zy; float hole = arch(l-vec2(-3.4,-B),.5,1.45); hole = min(hole,arch(l-vec2(1.2,.8),.46,1.4)); hole = min(hole,arch(l-vec2(3.05,-1.9),.85,3.2)); hole = min(hole,arch(l-vec2(-.5,-1.9),.72,2.7)); hole = min(hole,length(l-vec2(-2.9,3.1))-.75); float f = q.x+B, trim = length(vec2(hole-.1,f))-.075; d = min(d,min(max(f,-hole),trim)); }
    if (E-q.x > .3) d = min(d,E-q.x); else { vec2 m = q.zy; float hole = min(arch(m-vec2(-3.4,-1.5),.5,1.45),arch(m-vec2(1.2,3.4),.46,1.4)); d = min(d,max(E-q.x,-hole)); }
    if (d < mat_) { mat_ = d; who_ = 0.; at_ = q; } if (b1 < .3) w = crowd(q,-3.4,1.,0.); if (b2 < .3) w = min(w,crowd(q,1.2,-1.,1.)); if (w < mat_) { mat_ = w; who_ = 1.+tag; at_ = q; } return min(d,w);
}
float map(vec3 p) { mat_ = 1e3; float d = realm(p,0.); d = min(d,realm(p.yzx,1.)); return min(d,realm(p.zxy,2.)); }
vec3 garden(vec3 o, vec3 d) { float y = d.y; vec3 c = mix(mix(vec3(1.,.86,.68),dye(.1),.12),mix(vec3(.36,.6,.95),dye(.6),.12),smoothstep(-.1,.6,y))*1.25; c = mix(c,vec3(1.25,1.2,1.1),smoothstep(.5,.72,cloud(d*2.5+vec3(s_*.01,0.,0.)))*.6); for (int i=2;i>=0;i--) { float f = float(i), z = 5.+f*7., k = z/max(length(d.xz),.05); vec3 p = o+d*k; float a = p.x*.6+p.z*.6+f*9., h = -2.6+f*.9+1.1*puff(vec3(a*1.1,f*3.,2.))+.5*puff(vec3(a*5.,f,7.)); vec3 g = mix(vec3(.24,.36,.1),vec3(.5,.58,.5),f*.4)*(.55+.8*puff(vec3(p.xz*3.,p.y*3.)))*1.2; c = mix(c,g,smoothstep(.06,-.06,p.y-h)); } if (d.y < -.05) { vec3 p = o+d*(-2.6-o.y)/min(d.y,-.05); vec2 g = vec2(p.x,p.z); float bed = puff(vec3(g*1.3,4.)), path_ = smoothstep(.5,.3,abs(g.y-.6*sin(g.x*.9))), bloom_ = smoothstep(.62,.72,puff(vec3(g*7.,1.)))*smoothstep(.45,.6,bed); vec3 lawn = mix(vec3(.3,.44,.12),vec3(.55,.62,.24),puff(vec3(g*5.,2.))); lawn = mix(lawn,mix(vec3(1.,.5,.55),dye(.9+bed),.4),bloom_); lawn = mix(lawn,vec3(.85,.76,.6)*(.8+.3*puff(vec3(g*9.,5.))),path_); c = mix(c,lawn*1.15,smoothstep(-.05,-.2,d.y)); } return c*mix(vec3(1.),vec3(.035,.05,.12),lamps)*(.55+.9*knobs.w); }
void main() {
    vec2 q_ = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.25+q_.x*right+q_.y*up), c;
    float t = .05, g; bool out_ = false; vec3 p; for (int i=0;i<84;i++) { p = eye+rd*t; g = map(p); if (g < .0014*t) break; t += g*.92; p = eye+rd*t; if (min(p.x,min(p.y,p.z)) < -B-.5 || max(p.x,max(p.y,p.z)) > E+.5) { out_ = true; break; } }
    vec3 key = normalize(vec3(.62,.8,.34)), ink = vec3(1.); float shade = 1., edge = 0.;
    if (out_) { vec3 a = max(-p-B,p-E); int k = a.x > a.y && a.x > a.z ? 0 : a.y > a.z ? 1 : 2; vec3 o = k == 0 ? p : k == 1 ? p.yzx : p.zxy, d = k == 0 ? rd : k == 1 ? rd.yzx : rd.zxy; c = o.x < 0. ? garden(o,d) : vec3(.5,.42,.32)*(1.-.8*lamps); shade = dot(c,vec3(.3,.5,.2)); edge = 0.; }
    else {
        vec2 e = vec2(1.,-1.)*(.0009+.0006*t); vec3 n = normalize(e.xyy*map(p+e.xyy)+e.yyx*map(p+e.yyx)+e.yxy*map(p+e.yxy)+e.xxx*map(p+e.xxx)); map(p); float who = who_, skin = part_; vec3 q = at_;
        float ao = clamp(map(p+n*.1)/.1,0.,1.)*.4+clamp(map(p+n*.35)/.35,0.,1.)*.35+clamp(map(p+n*1.)/1.,0.,1.)*.25, sh = 1., s = .12; if (dot(n,key) <= 0. || lamps > .97) sh = 0.; else for (int k=0;k<11;k++) { vec3 r = p+n*.04+key*s; if (max(r.x,max(r.y,r.z)) > E-.35) break; float h = map(r); sh = min(sh,9.*h/s+.02); s += clamp(h,.07,1.); if (sh < .02) break; } sh = clamp(sh,0.,1.);
        vec3 qn = abs(n), w = p; vec2 f = qn.x > max(qn.y,qn.z) ? w.zy : qn.y > qn.z ? w.xz : w.xy; float gr = puff(p*2.3)*.6+puff(p*9.)*.4, fine = puff(p*33.); vec3 stone = mix(vec3(.82,.77,.69),vec3(.93,.89,.82),gr)*(.86+.22*fine); vec3 wn = qn.x > max(qn.y,qn.z) ? vec3(1.03,.98,.9) : qn.y > qn.z ? vec3(1.) : vec3(.9,.96,1.05); stone *= mix(vec3(1.),wn*(.85+.3*dye(.1+.33*step(.5,qn.y)+.6*step(.5,qn.z))),.3);
        if (min(p.x,min(p.y,p.z)) < -B+.02 || max(p.x,max(p.y,p.z)) > E-.02) { vec2 tl = fract(f*1.25)-.5; float px = t*1.6/resolution.y, seam = smoothstep(.484-px,.494,max(abs(tl.x),abs(tl.y))); stone *= 1.-.16*seam; stone *= .95+.08*hash2(floor(f*1.25)); }
        if (who > .5) { vec3 cl = cloth(hash3(floor(vec3(who*3.7,floor(q.x*.0),step(-1.,q.y)+floor((q.z+3.4)*.3))))+0.); stone = skin > 1.5 ? vec3(.1,.1,.13) : skin > .5 ? vec3(.84,.66,.48) : cl; stone *= .8+.4*fine; }
        // The key light is soft and high; each realm also has its own light from its windows.
        vec3 sun = vec3(1.75,1.42,1.)*(.45+.8*knobs.w)*(1.-.93*lamps), amb = mix(vec3(.3,.37,.52),vec3(.46,.41,.36),.5+.5*n.y)*(.55+.5*knobs.w)*mix(1.,.16,lamps); float dif = max(dot(n,key),0.)*sh; c = stone*(sun*dif+amb*ao); vec3 bounce = vec3(.5,.36,.22)*max(-dot(n,key),0.)*ao*.35*(1.-lamps); c += stone*bounce; shade = (dif*.62+ao*.42)*dot(stone,vec3(.33));
        for (int k=0;k<3;k++) { vec3 r = k == 0 ? p : k == 1 ? p.yzx : p.zxy, m = k == 0 ? n : k == 1 ? n.yzx : n.zxy; vec3 l = vec3(-B+.25,.2,3.05)-r; float d2 = dot(l,l); c += stone*mix(vec3(.75,.9,1.1),vec3(.12,.2,.45),lamps)*max(dot(m,l)/sqrt(d2)*.8+.2,0.)*ao*1.5/(d2+1.2)*(.4+.8*knobs.w);
            // Lamps over the doors, one for each voice in the music.
            for (int j=0;j<2;j++) { vec3 b = j == 0 ? vec3(E-.3,.3,-3.4) : vec3(-B+.3,2.55,1.2); vec3 v = b-r; float dd = dot(v,v), nt = tone(.08+.13*float(k)+.42*float(j)); c += stone*mix(vec3(1.,.58,.24),dye(.07+.1*float(k)),.4)*max(dot(m,v)/sqrt(dd)*.8+.2,0.)*ao*(.22+1.3*nt+11.*lamps*(.5+.8*nt))/(dd+.7); }
            // Music climbs the stairs as light along the front of every step.
            float x = r.x, st = low(x); if (who < .5 && abs(r.z+3.4) < .66 && x > -2.5 && x < 1.5 && m.x < -.6 && r.y < st+.3 && r.y > st-.5) { float nn = tone(clamp((x+2.5)/4.*.9,0.,.95)); c += mix(vec3(1.,.62,.3),dye(.08+.3*float(k)),.5)*nn*(.16+.5*lamps); } st = high(x); if (who < .5 && abs(r.z-1.2) < .66 && x > -1.6 && x < 1.4 && m.x < -.6 && abs(r.y-st) < .3) { float nn = tone(clamp((x+1.6)/3.*.9,0.,.95)); c += mix(vec3(1.,.62,.3),dye(.4+.3*float(k)),.5)*nn*(.16+.5*lamps); } }
        vec3 dn = fwidth(n); edge = smoothstep(.25,.9,dot(dn,vec3(1.)))+smoothstep(.02,.07,fwidth(t)/t-.02*0.)*.6; ink = n;
    }
    // Drawn by hand: hatching follows each surface and thickens with the shade.
    if (sketch > .003) { vec2 v = gl_FragCoord.xy*1080./resolution.y; vec3 a = abs(ink); vec2 dir = a.x > max(a.y,a.z) ? vec2(.55,.83) : a.y > a.z ? vec2(.97,.22) : vec2(-.6,.8); float wob = 2.2*puff(vec3(v*.03,1.)), l = clamp(shade*1.55,0.,1.), h1 = .5+.5*sin(dot(v,dir)*1.05+wob*3.), h2 = .5+.5*sin(dot(v,vec2(-dir.y,dir.x))*1.05+wob*2.), h3 = .5+.5*sin(dot(v,normalize(dir+vec2(-dir.y,dir.x)))*1.2+wob); float tn = 1.; tn -= .5*smoothstep(l-.12,l+.35,h1*.9)*smoothstep(.95,.6,l); tn -= .42*smoothstep(l+.1,l+.5,h2)*smoothstep(.62,.35,l); tn -= .35*smoothstep(l+.25,l+.6,h3)*smoothstep(.4,.15,l); tn *= mix(1.,.55+.45*l,.7); tn *= 1.-.8*min(edge,1.); float grain_ = puff(vec3(v*.25,3.))*.5+puff(vec3(v*.6,5.))*.5; tn = mix(tn,tn*(.72+.56*grain_),.7); vec3 paper = vec3(.93,.89,.8)*(.95+.1*puff(vec3(v*.01,8.))); vec3 pic = mix(vec3(.1,.09,.09),paper,clamp(tn,0.,1.))+(c-dot(c,vec3(.33)))*.1; c = mix(c,pic*.93,sketch); }
    c = c/(1.+.12*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class ThreeGravities:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.walked = self.age = self.sketch = self.tumble = self.lamps = 0.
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
        pace = .035 + .05 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.sketch = kit.approach(self.sketch, frame.powers[0], step, 1.4)
        self.tumble = kit.approach(self.tumble, frame.powers[1], step, 2.4)
        self.lamps = kit.approach(self.lamps, frame.powers[2], step, 2.0)
        self.s += step * self.pace
        self.walked += step * (.5 + 1. * frame.knobs[1])
        self.age += step

    def camera(self):
        s, w = self.s, self.age
        out = np.array([1., 1., 1.]) / math.sqrt(3.)
        a, b = np.array([1., -1., 0.]) / math.sqrt(2.), np.array([1., 1., -2.]) / math.sqrt(6.)
        eye = out * (8.9 + .5 * math.sin(w * .043)) + .5 * (a * math.sin(w * .061) + b * math.sin(w * .047 + 1.))
        aim = -out * 3. + 1.1 * (a * math.sin(w * .037 + 2.) + b * math.sin(w * .053))
        roll = s + self.tumble * math.tau / 3.
        return kit.view_basis(eye, aim, a * math.sin(roll) - b * math.cos(roll))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, sketch=self.sketch, tumble=self.tumble, lamps=self.lamps, run_=self.walked, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return ThreeGravities(ctx, folder)
