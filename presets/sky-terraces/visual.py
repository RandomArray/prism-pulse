"""A slow flight over flooded rice terraces at sunrise. Every pool holds its own piece of the sky."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, season, lamps, sea;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
vec3 stars(vec3 d, float size) {
    vec3 c = vec3(0.); for (int k=0;k<3;k++) { float f = float(k); vec3 g = d*(38.+40.*f), i = floor(g), o = fract(g)-.5; float h = hash3(i+f*9.); if (h < .94) continue; o -= (vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.6; float r = length(o-d*dot(o,d)), big = pow(fract(h*911.),7.); c += mix(vec3(.65,.8,1.),vec3(1.,.75,.5),fract(h*47.))*exp(-r*r*(1500.-900.*big)/size)*(.3+2.2*big)*(.7+.7*tone(fract(h*7.)*.9)); } return c;
}
const float STEP = .3; const vec3 SUN = normalize(vec3(.22,.17,1.));
// The hills under the terraces.
float hills(vec2 w) { return 1.9*sin(w.x*.23+.6*sin(w.y*.13))*cos(w.y*.19+.5*sin(w.x*.11))+.75*sin(w.x*.47+w.y*.31+1.)+.34*sin(w.x*.93-w.y*.71)+.12*sin(w.x*2.1+w.y*1.7+sin(w.y*1.1)); }
// x: height, y: place on the step (0 at the outer bank), z: which step.
vec3 ground(vec2 w) { float k = hills(w)/STEP, i = floor(k), f = k-i; return vec3((i+smoothstep(.87,.99,f))*STEP+.045*(smoothstep(.0,.02,f)-smoothstep(.055,.085,f))*step(f,.5),f,i); }
float walk(vec3 o, vec3 d) { float t = d.y < 0. ? max((3.4-o.y)/d.y,0.) : 0., last = t; for (int i=0;i<110;i++) { vec3 p = o+d*t; float g = p.y-ground(p.xz).x; if (g < .001*t) { for (int k=0;k<6;k++) { float m = .5*(last+t); vec3 q = o+d*m; if (q.y-ground(q.xz).x < 0.) t = m; else last = m; } return t; } last = t; t += max(g*.5,.006*t); if (t > 75. || p.y > 3.6 && d.y > 0.) return 1e3; } return 1e3; }
float dark() { return lamps; }
vec3 glowing() { return mix(vec3(1.25,.8,.42),vec3(.16,.22,.4),dark())*(.6+.8*knobs.w); }
vec3 sky(vec3 d) {
    float y = max(d.y,0.), s = max(dot(d,SUN),0.); vec3 rose_ = mix(vec3(1.,.5,.36),dye(.03),.25), c = mix(mix(vec3(1.,.68,.38),rose_,smoothstep(0.,.18,y)),mix(vec3(.46,.44,.68),vec3(.15,.27,.55),smoothstep(.25,.9,y)),smoothstep(.06,.42,y)); c = mix(vec3(.44,.42,.6),c,.45+.55*smoothstep(-.4,1.,dot(normalize(d.xz+1e-5),normalize(SUN.xz)))); c += vec3(1.,.72,.38)*(pow(s,14.)*.55+pow(s,160.)*1.2)+vec3(1.,.9,.7)*smoothstep(.99965,.9998,s)*7.;
    vec2 q = d.xz/(y+.12); float k = cloud(vec3(q*.9,s_*.012)), e = cloud(vec3(q*.9+SUN.xz*.35,s_*.012)); c = mix(c,mix(vec3(.5,.36,.5),vec3(1.25,.72,.46),clamp((k-e)*3.+.55,0.,1.)),smoothstep(.47,.68,k)*.8*smoothstep(.02,.16,y));
    vec3 n = mix(vec3(.05,.06,.13),vec3(.012,.02,.06),smoothstep(0.,.5,y))+stars(d,1.4)*2.; float mo = dot(d,normalize(vec3(-.25,.42,1.))); n += vec3(.9,.92,1.)*smoothstep(.9991,.9994,mo)*2.2+vec3(.3,.4,.7)*pow(max(mo,0.),40.)*.35; return mix(c*(.65+.6*knobs.w),n,dark());
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.4+q.x*right+q.y*up), c;
    float t = walk(eye,rd); vec3 sun = glowing(); if (t > 900.) c = sky(rd); else {
        vec3 p = eye+rd*t, g = ground(p.xz); float f = g.y, id = g.z, px = t*1.5/resolution.y; vec2 e = vec2(.03+px,0.), sl = vec2(hills(p.xz+e.xy)-hills(p.xz-e.xy),hills(p.xz+e.yx)-hills(p.xz-e.yx))/(2.*e.x); float steep = length(sl), wide = 1./max(steep,.05)*STEP; vec2 down = -sl/max(steep,.01);
        float plot = hash(id*7.3+floor(atan(sl.y,sl.x)*3.)*.0), level = tone(fract(id*.0831)*.9); float grass = puff(vec3(p.xz*7.,1.))*.6+puff(vec3(p.xz*19.,3.))*.4; vec3 n = normalize(vec3(-sl.x*.2,1.,-sl.y*.2)); float edge = px/max(wide,.02);
        vec3 amb = mix(vec3(.42,.4,.52),vec3(.05,.07,.14),dark()), green = mix(vec3(.12,.2,.04),vec3(.28,.34,.08),grass); float bank = 1.-smoothstep(.06,.1+edge,f), wall_ = smoothstep(.85-edge,.9,f); vec3 earth = mix(green,vec3(.2,.13,.08),.35*wall_); float face = max(dot(normalize(vec3(down.x,.5,down.y)),SUN),0.); vec3 land = earth*(sun*(.4+1.9*mix(max(dot(n,SUN),0.),face,wall_))+amb*1.05);
        // Flooded fields: a skin of water over mud, with rows of young rice in some.
        vec2 rip = .006*vec2(sin(p.x*13.+p.z*7.+s_*1.1),sin(p.z*15.-p.x*6.-s_*1.3))*exp(-t*.06); vec3 m = reflect(rd,normalize(vec3(rip.x,1.,rip.y))); m.y = max(m.y,.012); float fr = .42+.58*pow(1.-max(-rd.y,0.),2.6); float hide = 0.; { vec3 h = p+m*.9; hide = smoothstep(-.05,.35,hills(h.xz)-h.y); h = p+m*2.6; hide = max(hide,smoothstep(-.05,.5,hills(h.xz)-h.y)); } vec3 water = mix(vec3(.12,.1,.08)*(sun+amb)*.5,mix(sky(m),green*(amb+sun*.25),hide*.85),fr);
        vec2 rows = p.xz*mat2(.8,.6,-.6,.8)*7.; float sprout = 0.; { vec2 ri = floor(rows), ro = fract(rows)-.5; ro -= (vec2(hash2(ri),hash2(ri+31.))-.5)*.35; sprout = exp(-dot(ro,ro)*20.)*(.55+.45*hash2(ri+7.)); } float away_ = 0., away = smoothstep(.9,.25,px*7.); sprout = mix(.32,sprout,away); float grown = clamp(smoothstep(.62,.7,hash(id*3.1+2.))*.75+season*1.1,0.,1.); vec3 rice = mix(vec3(.2,.38,.05),vec3(.42,.56,.1),grass)*(sun*(.5+.5*pow(max(dot(rd,SUN),0.),3.))+amb*.7); water = mix(water,rice,grown*mix(sprout,.92,season)); float ink = max(bank,wall_); c = mix(water,land,ink);
        c += mix(vec3(1.,.62,.28),dye(.08),.4)*level*exp(-pow((f-.045)*24.,2.))*(.05+.3*knobs.w)*(1.-.5*dark()); // the banks catch the music
        if (lamps > .004) { float along = dot(p.xz,vec2(-down.y,down.x))*0.+atan(p.z*.31,p.x*.31)*0.; vec2 cell = floor(p.xz*1.4), o = fract(p.xz*1.4)-.5; float h = hash2(cell); vec2 at = (vec2(fract(h*37.),fract(h*91.))-.5)*.5, lp = (cell+.5+at)/1.4; float r = length(o-at), on = step(.35,h); vec3 lc = mix(vec3(1.,.5,.16),dye(.02+.25*h),.4)*(.5+1.5*tone(fract(h*17.)*.9)); c += lamps*on*lc*(smoothstep(.055+px*1.2,.03,r)*2.6+exp(-r*r*26.)*.32); }
        float haze = 1.-exp(-pow(t*.02,1.5)); c = mix(c,mix(sky(normalize(vec3(rd.x,.03,rd.z))),amb,.25),haze*.9);
    }
    // Mist lies in the valleys; it can rise until only the hilltops are left.
    float top = mix(-.9,.55,sea)+.4*mood.x*.3, T = 1.; if (rd.y < .02) { float a = max((top+.9-eye.y)/min(rd.y,-.004),0.), b = min(t,min((top-1.6-eye.y)/min(rd.y,-.004),70.)); vec3 fogc = mix(mix(vec3(.95,.66,.55),vec3(.8,.72,.8),.4)*(.65+.5*knobs.w),vec3(.12,.15,.26),dark()), s = vec3(0.); if (b > a) { float gr = fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))), dt = (b-a)/12.; for (int i=0;i<12;i++) { vec3 p = eye+rd*(a+dt*(float(i)+gr)); float k = cloud(vec3(p.x*.55+s_*.03,p.y*.8,p.z*.55)), rho = smoothstep(top+.9,top-.8,p.y+(k-.5)*2.2)*smoothstep(.3,.6,k+.25*sea)*(.1+.8*knobs.y+1.8*sea); float da = 1.-exp(-rho*dt*.55); s += T*da*fogc*(.7+.6*smoothstep(top-1.,top+.8,p.y)); T *= 1.-da; } c = c*T+s; } }
    c = c/(1.+.12*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class SkyTerraces:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.season = self.lamps = self.sea = 0.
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
        pace = .5 + .5 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.season = kit.approach(self.season, frame.powers[0], step, 2.2)
        self.lamps = kit.approach(self.lamps, frame.powers[1], step, 2.6)
        self.sea = kit.approach(self.sea, frame.powers[2], step, 2.8)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        s, w = self.s, self.age
        eye = np.array([5. * math.sin(s * .037), 5. + .6 * math.sin(w * .043), s])
        yaw = .12 + .38 * math.sin(w * .037)
        return kit.view_basis(eye, eye + (math.sin(yaw), -.33 + .07 * math.sin(w * .051), math.cos(yaw)), (.05 * math.sin(w * .037 + 1.4), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, season=self.season, lamps=self.lamps, sea=self.sea, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return SkyTerraces(ctx, folder)
