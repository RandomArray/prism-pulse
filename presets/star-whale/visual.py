"""A whale with a galaxy under her skin swims with her calf over a mirror-still sea."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, song, shape;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
vec3 stars(vec3 d, float size) {
    vec3 c = vec3(0.); for (int k=0;k<3;k++) { float f = float(k); vec3 g = d*(38.+40.*f), i = floor(g), o = fract(g)-.5; float h = hash3(i+f*9.); if (h < .94) continue; o -= (vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.6; float r = length(o-d*dot(o,d)), big = pow(fract(h*911.),7.); c += mix(vec3(.65,.8,1.),vec3(1.,.75,.5),fract(h*47.))*exp(-r*r*(1500.-900.*big)/size)*(.3+2.2*big)*(.7+.7*tone(fract(h*7.)*.9)); } return c;
}
uniform vec3 place[2];
uniform vec4 body_[2];      // size, stroke, pitch, and how far the whale has swum
uniform float leap;
const vec3 MOON = normalize(vec3(-.66,.24,-1.));
vec3 blue() { return mix(vec3(.3,.66,1.),dye(.58),.4); }
vec3 rose() { return mix(vec3(1.,.42,.75),dye(.88),.45); }
vec3 toLocal(vec3 p, int k) { p -= place[k]; p.xy = p.xy*rot(body_[k].z); return p/body_[k].x; }
// Unbends the spine, so the rest of the animal can be built straight.
vec3 straight(vec3 p, float swim) { float tail = clamp((.35-p.x)*.8,0.,1.2); p.y -= tail*tail*.17*sin(swim+p.x*2.3)+.012*sin(swim); p.z -= .035*sin(swim*.5+p.x*1.5)*tail; return p; }
float smin_(float a, float b, float k) { float h = max(k-abs(a-b),0.)/k; return min(a,b)-h*h*k*.25; }
float whale(vec3 p, float swim) {
    p = straight(p,swim); float z = abs(p.z), x = clamp(p.x,-1.02,.985), a = (x+1.03)/2.03, r = .4*pow(a,.86)*pow(1.-a+.006,.42); r = max(r,.021); float low = smoothstep(.03,-.05,p.y), chin = exp(-pow((x-.5)/.3,2.)), tall = mix(.8-.12*smoothstep(.45,.95,x),.84+.34*chin,low), wide = .93-.1*smoothstep(.55,1.,x); vec2 q = vec2(p.y/tall,z/wide); float l = length(q), th = atan(q.y,-q.x); float d = l-r; d = length(vec2(max(d,0.),p.x-x))+min(d,0.); d *= .8;
    d += .0032*sin(th*34.)*smoothstep(1.35,1.15,th)*smoothstep(-.12,.05,p.x)*smoothstep(.95,.8,p.x); d += .0035*smoothstep(.006,.0,abs(p.y-(.012-.05*smoothstep(.95,.6,p.x))))*smoothstep(.56,.64,p.x); // throat pleats, and the line of the jaw
    vec2 fin = vec2(p.x+.24-.35*max(p.y-.1,0.),p.y-.1); d = smin_(d,max(max(abs(fin.x)-.07+.75*max(fin.y,0.),abs(p.z)-.012),max(fin.y-.085,-fin.y-.06))*.7,.04);
    { vec3 g = floor(vec3(p.x*17.,p.y*17.,0.)); vec3 o = vec3(fract(p.x*17.)-.5,fract(p.y*17.)-.5,0.); d -= .006*smoothstep(.35,.0,length(o.xy))*step(.45,hash3(g+3.))*smoothstep(.62,.72,p.x)*smoothstep(.0,.03,p.y)*smoothstep(.02,.06,z); }
    float u = clamp((z-.13)/.6,0.,1.), chord = .092*(1.-.7*pow(u,1.7))*(1.+.05*sin(u*34.)*smoothstep(-.02,.03,p.x-(.4-.32*u-.17*u*u))), cy = -.1-.2*u+.05*u*u+u*u*.17*sin(swim*.5-u), cx = .4-.32*u-.17*u*u+u*.05*cos(swim*.5); vec2 f = vec2((p.x-cx)/chord,(p.y-cy)/(chord*.24)); float e = (length(f)-1.)*chord*.24; e = max(e,length(vec2(max(abs(p.x-cx)-chord,0.),max(abs(p.y-cy)-chord*.24,0.)))*.75); e = max(e,z-.72); d = smin_(d,max(e,.1-z)*.8,.05);
    float v = clamp(z/.37,0.,1.), fc = .125*pow(1.-v,.75)+.004, fx = -1.05-.2*pow(v,1.6)+.05*(1.-v), notch = .05*exp(-v*14.); float fy = p.y-.25*sin(swim-3.8)*v*.22; f = vec2((p.x-fx-notch)/fc,fy/(fc*.15+.004)); e = (length(f)-1.)*(fc*.15+.004); e = max(e,length(vec2(max(abs(p.x-fx-notch)-fc,0.),max(abs(fy)-fc*.15-.004,0.)))*.75); e = max(e,z-.37); return smin_(d,e*.8,.03);
}
float swimmer(vec3 o, vec3 d, int k, int n) { float R = 1.42*body_[k].x; vec3 v = o-place[k]; float b = dot(v,d), h = b*b-dot(v,v)+R*R; if (h < 0.) return 1e3; h = sqrt(h); float t = max(-b-h,.02), far = -b+h, g = 0.; if (far < 0.) return 1e3; vec3 a = toLocal(o,k), w = d; w.xy = w.xy*rot(body_[k].z); w /= body_[k].x; for (int i=0;i<n;i++) { g = whale(a+w*t,body_[k].y)*body_[k].x; if (g < .0009*t) return t; t += g*.85; if (t > far) return 1e3; } return g < .006*t ? t : 1e3; }
vec3 heavens(vec3 d) {
    float y = max(d.y,0.), a = acos(clamp(dot(d,MOON),-1.,1.)); vec3 c = mix(vec3(.02,.055,.12)+blue()*.03,vec3(.004,.008,.028),smoothstep(0.,.6,y)); vec3 N = normalize(vec3(.74,.56,-.05)); float lane = dot(d,N), n = cloud(d*4.+1.), m = cloud(d*9.+n*2.), band = exp(-lane*lane*9.), rift = smoothstep(.44,.66,m*.6+n*.45)*exp(-lane*lane*60.); c += (mix(blue(),rose(),smoothstep(.4,.62,n))*.5+vec3(.4,.36,.34))*band*n*n*(1.7+1.8*knobs.y)*(1.-.85*rift); c += rose()*band*pow(smoothstep(.5,.8,m),2.)*.2;
    c += stars(d,1.3)*(2.4+2.4*knobs.y+2.*band)*smoothstep(-.01,.1,y); c += stars(d.zxy*1.7,.8)*band*1.5; vec3 u = normalize(cross(MOON,vec3(0.,1.,0.))); vec2 g = vec2(dot(d,u),dot(d,cross(u,MOON)))/.046; float r = length(g); if (r < 1. && dot(d,MOON) > 0.) { vec3 k = vec3(g,sqrt(1.-r*r)); c = mix(c,vec3(1.,.96,.88)*(.75+.5*puff(k*3.+2.))*1.25*(1.-.3*r*r),smoothstep(1.,.95,r)); } c += vec3(.5,.65,.95)*(exp(-a*7.)*.22+exp(-a*24.)*.35);
    float bank = smoothstep(.09,.0,y+.07*(cloud(vec3(d.x*5./(abs(d.z)+.6)+s_*.004,y*16.,3.))-.55)); return mix(c,vec3(.035,.075,.13)+vec3(.3,.4,.6)*exp(-a*3.)*.35,bank*.7);
}
vec3 skin(vec3 p, vec3 d, float t, int k, vec3 behind) {
    float size = body_[k].x, sw = body_[k].y; vec3 l = toLocal(p,k), w = d; w.xy = w.xy*rot(body_[k].z); vec2 e = vec2(1.,-1.)*(.0014+.0006*t/size); vec3 n = normalize(e.xyy*whale(l+e.xyy,sw)+e.yyx*whale(l+e.yyx,sw)+e.yxy*whale(l+e.yxy,sw)+e.xxx*whale(l+e.xxx,sw)), q = straight(l,sw), M = MOON; M.xy = M.xy*rot(body_[k].z); float z = abs(q.z), wet = puff(q*26.); n = normalize(n+(vec3(wet,puff(q*26.+4.),puff(q*26.+8.))-.5)*.13);
    float limb = smoothstep(.2,.3,z), pale = smoothstep(.02,-.09,q.y+.07*(puff(q*7.)-.5))*(1.-limb)+limb*smoothstep(.1,-.3,n.y)*.8; vec3 base = mix(vec3(.035,.05,.075)*(.6+.9*puff(q*9.)),vec3(.42,.47,.52)*(.75+.4*puff(q*14.)),pale); float scar = pow(1.-abs(2.*puff(q*vec3(5.,12.,12.)+3.)-1.),34.); base += scar*.12*(1.-pale); float barn = smoothstep(.72,.8,puff(q*38.))*smoothstep(.55,.85,q.x+.15*pale); base = mix(base,vec3(.55,.55,.5),barn*.7);
    float look_ = length(vec2(q.x-.63,q.y+.035)*vec2(.85,1.)); base = mix(base,vec3(.006),smoothstep(.017,.012,look_)*step(.08,z)); base = mix(base,base*2.3+.03,smoothstep(.006,.0,abs(look_-.024))*step(.08,z)*.6);
    float moon = max(dot(n,M),0.), fres = pow(1.-max(dot(n,-w),0.),4.); vec3 r = reflect(w,n); vec3 c = base*(vec3(.75,.88,1.1)*moon*2.6+blue()*(.3+.24*n.y)+vec3(.09,.17,.25)*(.5-.5*n.y)); c += vec3(.8,.9,1.)*(pow(max(dot(r,M),0.),40.)*.9+pow(max(dot(r,M),0.),7.)*.12)*(.5+wet)+blue()*fres*.75;
    // Under the skin: three depths of stars, drifting gas, and lights that follow the music along the body.
    vec3 in_ = vec3(0.); float level = tone(clamp(.5-q.x*.5,0.,1.)*.85), gas = cloud(q*5.5+vec3(s_*.02,0.,0.)); in_ += mix(blue(),rose(),smoothstep(.45,.7,puff(q*9.+7.))*.75)*pow(smoothstep(.34,.74,gas),2.2)*(.4+1.3*level)*(.4+1.1*puff(q*23.)); for (int j=0;j<3;j++) { float f = float(j); vec3 a = (q+w*size*(.02+.05*f))*(24.+13.*f), i = floor(a), o = fract(a)-.5; float h = hash3(i+f*11.); if (h < .62-.14*knobs.y) continue; o -= (vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.55; float big = pow(fract(h*911.),5.); in_ += mix(blue(),vec3(1.,.93,.82),fract(h*47.))*exp(-dot(o,o)*(95.-60.*big))*(1.2+4.5*big)*(.75+.25*sin(s_*(.5+h)+h*50.))*(.6+1.3*level); }
    float d2 = distance(q,vec3(.8,0.,0.)), ring = song*exp(-pow((d2-fract(power_age.x*.32)*3.)*11.,2.)); in_ *= (.7+1.9*knobs.w)*(1.-.45*pale)*(1.-.6*fres); in_ += blue()*ring*.85; c += in_*(1.+1.4*shape); return mix(c,behind+in_*2.+blue()*fres*.9,shape*.9);
}
vec3 air_(vec3 c, float t) { return mix(c,vec3(.03,.065,.115),1.-exp(-t*.013)); }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.95+q.x*right+q.y*up), c; float sea = rd.y < -.0004 ? -eye.y/rd.y : 1e3;
    if (sea < 900.) {
        vec3 p = eye+rd*sea; float run = body_[0].w, fade = 1./(1.+sea*.07), r = length(p.xz-place[0].xz); vec2 w = p.xz+vec2(run,0.); vec2 g = vec2(puff(vec3(w*.9,s_*.12))-puff(vec3(w*.9+vec2(.4,0.),s_*.12)),puff(vec3(w*.9,s_*.12))-puff(vec3(w*.9+vec2(0.,.4),s_*.12)))*1.1+vec2(puff(vec3(w*4.2,s_*.3))-.5,puff(vec3(w*4.2+9.,s_*.3))-.5)*.42+vec2(puff(vec3(w*11.,s_*.5))-.5,puff(vec3(w*11.+9.,s_*.5))-.5)*.3; vec2 out_ = (p.xz-place[0].xz)/max(r,.05); g += out_*sin(r*5.-s_*2.6)*exp(-r*.35)*(.05+.25*leap); float ring = echo(r,1.7,1.5)+song*1.6*exp(-pow((r-fract(power_age.x*.32)*7.)*1.8,2.)); g += out_*ring*.12;
        vec3 n = normalize(vec3(g.x*.42*fade,1.,g.y*.42*fade)), m = reflect(rd,n); m.y = abs(m.y)+.004; vec3 s = heavens(m); float t0 = swimmer(p,m,0,40), t1 = swimmer(p,m,1,30); if (min(t0,t1) < 900.) { float k = min(t0,t1); s = skin(p+m*k,m,k+sea,t0 < t1 ? 0 : 1,s); } float f = .05+.95*pow(1.-max(dot(n,-rd),0.),3.); c = s*mix(f,1.,.25)*vec3(.82,.92,1.)+vec3(.001,.009,.016)+blue()*ring*.07; c += blue()*mood.x*.05*exp(-r*.5); c = air_(c,sea);
    } else c = heavens(rd);
    float t0 = swimmer(eye,rd,0,76), t1 = swimmer(eye,rd,1,60), t = min(t0,t1); if (t < sea) { int k = t0 < t1 ? 0 : 1; c = air_(skin(eye+rd*t,rd,t,k,c),t); }
    // Water streams from her as she rises, and falls back as light.
    if (leap > .01) { vec3 N = normalize(vec3(place[0].x-eye.x,0.,place[0].z-eye.z)); float k = dot(place[0]-eye,N)/dot(rd,N); vec3 p = eye+rd*k; vec2 v = vec2(dot(p-place[0],vec3(-N.z,0.,N.x)),p.y); for (int j=0;j<3;j++) { float f = float(j), x = v.x*(15.+9.*f), id = floor(x), h = hash2(vec2(id,f)); float fall = fract(v.y*.55+time*(.7+.5*h)+h*9.), drop = exp(-pow((fract(x)-.5)*6.,2.))*smoothstep(0.,.02,fall)*exp(-fall*13.); c += (blue()*.6+.4)*drop*leap*step(.45,h)*smoothstep(1.7,1.1,abs(v.x))*smoothstep(place[0].y+.1,place[0].y-.3,v.y)*smoothstep(0.,.1,v.y)*1.2*step(k,t+1.); } }
    c *= 1.45; c = c/(1.+.12*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class StarWhale:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.song = self.leap = self.shape = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
            self.fog = kit.noise_volume(self.gl)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.age = frame.seed, frame.seed * 120., frame.seed * 90.
        step = self.ears.hear(frame)
        pace = 1. + 1.7 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.song = kit.approach(self.song, frame.powers[0], step, 1.0)
        self.leap = kit.approach(self.leap, frame.powers[1], step, 2.2)
        self.shape = kit.approach(self.shape, frame.powers[2], step, 1.9)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        s = self.age
        angle = 1.25 + .85 * math.sin(s * .053 + (self.key or 0.) * 7.)
        reach = 3.45 + .4 * math.sin(s * .041) + 1.2 * self.leap
        eye = np.array([math.cos(angle) * reach, 1. + .3 * math.sin(s * .047), math.sin(angle) * reach])
        return kit.view_basis(eye, (-.15 + .15 * math.sin(s * .05), 1.12 + .8 * self.leap, 0.), (.02 * math.sin(s * .043), 1., 0.))

    def pod(self):
        """Where the mother and her calf are, and how each one swims."""
        s, w = self.age, self.s
        rise = 1.25 + .14 * math.sin(s * .31) + 1.2 * self.leap
        tilt = .08 * math.sin(s * .31 + 1.2) + .42 * self.leap
        calf = (-1.5 + .2 * math.sin(s * .2), rise - .38 + .1 * math.sin(s * .27), 1.3)
        return dict(place=[(0., rise, 0.), calf],
                    body_=[(1.75, w, tilt, w * .35), (.66, w * 1.45 + 2., tilt * .6 + .08 * math.sin(s * .23), w * .35)])

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, song=self.song, leap=self.leap, shape=self.shape, **self.pod(), **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return StarWhale(ctx, folder)
