"""Inside a breaking wave. Water arches overhead and falls as a curtain, with the sun at the end of the tube."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd, sun;
uniform float run, tight, foam_, dark;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
uniform sampler3D fog;
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
float grain() { return fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))); }
const float SEA = -1.02;
vec3 warm() { return mix(mix(vec3(1.,.74,.46),dye(.05),.15)*(.45+1.2*knobs.w),vec3(.3,.42,.75)*.45,dark); }
vec3 sky(vec3 d) {
    float y = max(d.y,0.), a = max(dot(d,sun),0.); vec3 c = mix(mix(vec3(.98,.72,.5),dye(.03),.12),mix(vec3(.13,.33,.66),dye(.6)*.5,.15),1.-exp(-y*4.2)); c = mix(c,mix(vec3(.05,.08,.17),vec3(.008,.014,.05),smoothstep(0.,.5,y)),dark);
    c += warm()*(pow(a,40.)*.4+pow(a,7.)*.22);
    // High, broken cloud, lit from below by the low sun.
    vec3 w = vec3(d.xz/(y+.16),0.)*1.7+vec3(0.,run*.004,2.); float k = smoothstep(.5,.78,cloud(w)), thin = smoothstep(.42,.75,cloud(w*vec3(.5,2.2,1.)+5.)), l = clamp(.6+3.*(cloud(w)-cloud(w+vec3(sun.xz*.35,0.))),0.,1.3);
    vec3 lit = mix(vec3(.42,.4,.5)*(1.-.85*dark),warm()*1.25+vec3(.12),l); return mix(mix(c,lit,thin*.22*smoothstep(.0,.2,y)),lit,k*.8*smoothstep(.02,.16,y));
}
vec3 far_(vec3 d) {
    vec3 c = sky(d); float a = dot(d,sun); c += warm()*(smoothstep(.99955,.99975,a)*7.+pow(max(a,0.),900.)*2.);
    // A headland and hills stand on the horizon.
    float x = d.x/max(d.z,.05); for (int i=0;i<2;i++) { float f = float(i), top = (.085-.045*f)*smoothstep(.05+.5*f,-1.1+.3*f,x)*(.45+puff(vec3(x*7.+f*5.,f*3.,1.)))+.012*puff(vec3(x*38.,f,2.))*smoothstep(.15,-.2,x)+.05*smoothstep(.25,1.6,x)*puff(vec3(x*5.,4.,1.)); if (d.y < top) c = mix(mix(vec3(.16,.2,.26),vec3(.07,.1,.09),f)*(1.-.8*dark),sky(vec3(d.x,.02,d.z)),.5-.22*f); }
    return c;
}
// How far around the tube the water reaches at z, in radians from the bottom. Far behind the lip has
// landed; ahead it is still falling, and further on the wave has not broken yet.
float reach(float z) {
    float k = z-1.6*tight, a = mix(5.75,3.05,smoothstep(1.2,8.6+2.*tight,k)); a = mix(a,1.55,smoothstep(7.,19.,k)); a = mix(a,.55,smoothstep(17.,46.,k)); return a+.05*sin(z*1.1+run*.4)+.03*sin(z*3.1+run*1.3);
}
float radius(float a, float z) { return (1.68-.24*tight)*(1.+.13*cos(2.*(a-2.45)))+.05*sin(a*1.4+z*.4+run*.14)+.018*sin(a*2.6-z*1.3-run*.5)-.022*z*smoothstep(1.,3.,a); }
float sheet(float a) { return mix(.055,1.5,smoothstep(2.7,.7,a)); }
float swell(vec2 p) { return .045*sin(p.x*.8+p.y*.5)+.03*sin(p.y*1.3-p.x*.6+1.)+.018*sin(p.x*2.1+p.y*1.7+time*.6); }
vec2 around(vec3 p) { float a = atan(p.x,-p.y); if (a < -.55) a += TAU; return vec2(a,length(p.xy)); }
// The air inside is positive. Trough, face and lip are one surface.
float water(vec3 p) {
    vec2 w = around(p); float e = reach(p.z)+.1*(puff(vec3(p.z*3.+run*3.,w.x*2.-time*2.,3.))-.5), R = radius(w.x,p.z), th = sheet(w.x)*.5, s = abs(w.y-R-th)-th; if (w.x > e) s = length(vec2(max(s,0.),w.y*(w.x-e)*.85));
    float sea = p.y-SEA-swell(vec2(p.x,p.z+run)); float k = mix(.12,.95,smoothstep(-.6,.7,p.x)), h = clamp(.5+.5*(sea-s)/k,0.,1.); return mix(sea,s,h)-k*h*(1.-h);
}
// Stretched webs of foam, as they form where bubbles gather between patches of clear water.
float web(vec2 p) { vec2 q = p+(vec2(puff(vec3(p*1.1,4.)),puff(vec3(p*1.1,9.)))-.5)*2.; float a = 1.-abs(2.*puff(vec3(q*1.7,1.))-1.), b = 1.-abs(2.*puff(vec3(q*4.3,2.))-1.), c = 1.-abs(2.*puff(vec3(q*9.7,5.))-1.); return clamp(smoothstep(.84,.99,a)*.9+smoothstep(.83,.99,b)*.6*smoothstep(.55,.95,a)+smoothstep(.8,1.,c)*.3*smoothstep(.7,.95,a),0.,1.); }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.05+q.x*right+q.y*up), warm_ = warm(), c; float t = .05, d = 0.; bool hit = false;
    for (int i=0;i<84;i++) { vec3 p = eye+rd*t; d = water(p); if (d < .0012*t+.0004) { hit = true; break; } t += d*.8; if (t > 90. || p.y > 6.) break; }
    if (!hit && d < .1 && t < 60.) hit = true;
    if (!hit && rd.y < -.002) { t = (SEA-eye.y)/rd.y; hit = true; }
    vec3 glowC = mix(vec3(.1,.75,1.),dye(.52),.4); vec3 day = mix(vec3(1.),vec3(.12,.16,.3),dark);
    if (hit) {
        vec3 p = eye+rd*t; vec2 e = vec2(1.,-1.)*(.004+.0012*t); vec3 n = normalize(e.xyy*water(p+e.xyy)+e.yyx*water(p+e.yyx)+e.yxy*water(p+e.yxy)+e.xxx*water(p+e.xxx)+1e-9);
        vec2 w = around(p); float a = w.x, z = p.z+run, edge = reach(p.z)-a, wall = clamp(1.-n.y,0.,1.), face = smoothstep(.04,.5,wall), thin = smoothstep(1.4,3.1,a)*face, falling = smoothstep(3.6,4.7,a)*face, calm = exp(-t*.055);
        // Coordinates that travel with the water: along the wave, and up the face, over and down.
        vec3 T = normalize(cross(n,vec3(0.,0.,1.))+1e-5), B = cross(T,n); float up_ = a*1.6-time*1.7, along_ = 1.6*(a > 3.5 && face < .5 ? atan(p.x,-p.y) : a); vec2 g = vec2(along_-time*.65+z*.14,z); float px = .0016*t;
        // Long drawn-out lines on the face, small wind chop on the flat, and fine ripples on both.
        const vec2 s1 = vec2(.55,1.8), s2 = vec2(1.5,4.4), s3 = vec2(6.,12.); vec2 o = vec2(.06,0.); vec3 k0 = vec3(g*s1,time*.12), k1 = vec3(g*s2,time*.25+3.), k2 = vec3(g*s3,time*.5+6.); float h0 = puff(k0), h1 = puff(k1), h2 = puff(k2);
        vec2 bump = (vec2(puff(k0+o.xyy),puff(k0+o.yxy))-h0)*s1*.75+(vec2(puff(k1+o.xyy),puff(k1+o.yxy))-h1)*s2*.3*smoothstep(.05,.01,px)+(vec2(puff(k2+o.xyy),puff(k2+o.yxy))-h2)*s3*.1*smoothstep(.02,.004,px); bump *= mix(1.5,.85,face)*(.25+.75*calm); bump.y += face*((puff(vec3(g.x*.5,g.y*6.5+.12,2.))-puff(vec3(g.x*.5,g.y*6.5,2.)))*2.2+(puff(vec3(g.x*1.3,g.y*17.+.12,5.))-puff(vec3(g.x*1.3,g.y*17.,5.)))*2.*smoothstep(.02,.004,px))*calm;
        vec3 smooth_ = n; n = normalize(n-T*bump.x*sign(dot(T,vec3(1.,0.,0.))+.001)-B*bump.y*.8); if (dot(n,rd) > -.02) n = normalize(n-rd*(dot(n,rd)+.02));
        float cosi = max(dot(n,-rd),0.), f = .02+.98*pow(1.-cosi,5.); vec3 m = reflect(rd,n);
        // The mirror image: sky where the ray can leave the tube, green water where it cannot.
        float in_ = smoothstep(11.,3.,p.z)*smoothstep(6.2,2.,p.z+3.*max(-p.x-1.,0.)), out_ = mix(1.,smoothstep(.1,.75,m.z+.25*max(-m.x,0.)),clamp(in_+face*.6*step(0.,2.8-a),0.,1.));
        vec3 sigma = mix(vec3(2.7,.42,.36),vec3(2.7,.42,.36)*(1.4-dye(.5)),.18); // Fine ridges run the whole way round the tube, so the sheet is thick and thin in stripes.
        float ridge = puff(vec3(g.x*.5,g.y*6.5,2.))*.6+puff(vec3(g.x*1.3,g.y*17.,5.))*.4*smoothstep(.02,.004,px)+.2*smoothstep(.004,.02,px); float thick = (sheet(a)*1.35+.03)*(.65+.7*h0)*(1.+.5*(h1-.5))+.75*max(ridge-.38,0.)*face*smoothstep(.3,1.2,a), level = mix(tone(.2),tone(clamp(.06+.17*a,0.,.95)),face); vec3 behind = mix(sky(normalize(vec3(rd.x*.4,.45,.75))),vec3(.85,.95,1.),.35)*day*(.5+.35*knobs.w);
        vec3 deep = mix(vec3(.006,.1,.13),dye(.5)*.07,.2)*day*(.7+.6*knobs.w), glass = behind*exp(-sigma*thick)*(.75+.5*level);
        // Low sun soaks into the upper face and makes it glow from within.
        float soak = pow(max(dot(rd,sun)*.5+.5,0.),2.)*smoothstep(.45,1.9,a)*face; vec3 body = deep+vec3(.012,.13,.125)*day*(.2+.8*soak)*(.6+.8*h0)*(.35+.65*face)+glass*mix(.35,1.,thin)*face+warm_*exp(-sigma*(thick*.8+.35))*soak*(.55+.5*level)*(1.-.6*dark);
        vec3 room = mix(deep*2.2+vec3(.015,.11,.12)*day,glass*.5,.35); c = body*(1.-f)+mix(room,far_(normalize(vec3(m.x,abs(m.y)+.01,m.z))),out_)*f;
        c += warm_*(pow(max(dot(m,sun),0.),420.)*5.+pow(max(dot(m,sun),0.),45.)*.32)*(.25+.75*out_);
        // Foam: webs left on the face and trough, threads in the falling lip, boiling white where it lands.
        float land = smoothstep(-.35,-1.15,p.x)*smoothstep(-.35,-.8,p.y)*smoothstep(9.5,2.5,p.z), trail = smoothstep(-2.2,-.7,p.x)*smoothstep(1.3,-.2,p.x)*(1.-face)*smoothstep(12.,3.,p.z), patch_ = smoothstep(.42,.68,puff(vec3(g*.55,7.)));
        vec2 fg = g*vec2(1.5,2.2); float lace = web(fg)*(.35+1.3*puff(vec3(g*17.,3.)))*(patch_*(.35+.5*knobs.y)+.9*trail*(.4+.8*knobs.y)+.7*foam_)*smoothstep(26.,8.,t);
        float thread = puff(vec3(up_*1.1,z*8.,2.))*.55+puff(vec3(up_*2.6,z*19.,5.))*.45, torn = smoothstep(.6+.6*foam_,.0,edge+1.5*(thread-.5))*step(0.,a-.4)*face, veil = falling*smoothstep(.5,.74,thread+.1*falling)*.8, boil = land*smoothstep(.22,.6,puff(vec3(p.x*3.,z*3.,time*1.1))+.25*puff(vec3(p.x*9.,z*9.,time*2.))+.18*foam_+.3*smoothstep(-1.05,-1.4,p.x))*1.3;
        float white = clamp(max(max(lace,torn),max(veil,boil)),0.,1.), bubbles = puff(vec3(g*13.,1.))*.35+puff(vec3(g*37.,2.))*.35+puff(vec3(g*91.,3.))*.3; bubbles = smoothstep(.3,.72,bubbles); white *= .55+.6*bubbles; white = min(white,1.); vec3 sn = normalize(smooth_-T*(thread-.5)*.5); vec3 shade = (sky(vec3(.2,.6,.6))*.55+vec3(.3,.38,.42)*day+warm_*(.8*max(dot(sn,sun),0.)+.5*thin*pow(max(dot(rd,sun)*.5+.5,0.),3.)))*(.55+.6*bubbles+.5*(thread-.5));
        c = mix(c,shade,white*mix(.92,.8,face)); float wave = echo(abs(p.z-1.),4.5,.75);
        c += (vec3(.03,.3,.3)*day+warm_*.08)*wave*(.15+.5*h0)*(1.-.5*dark); c += glowC*dark*(white*1.1+pow(h1,3.)*1.6+.6*wave)*(.3+1.4*level);
        c = mix(c,sky(vec3(rd.x,.015,rd.z)),1.-exp(-max(t-9.,0.)*.022));
    } else { c = far_(rd); t = 1e3; }
    // Mist hangs where the lip hits the water and is torn from its edge.
    { float s = .3+.35*grain(), sum = 0.; for (int i=0;i<16;i++) { vec3 p = eye+rd*s; if (s > min(t,13.)) break; vec2 l = vec2(p.x+1.42,p.y-SEA-.12); float w = exp(-dot(l*vec2(1.5,2.1),l*vec2(1.5,2.1)))*smoothstep(10.,3.,p.z); vec2 v = around(p); float x = (v.x-reach(p.z))*v.y, y = v.y-radius(v.x,p.z); w += .55*exp(-(x-.12)*(x-.12)*9.-y*y*11.)*smoothstep(1.4,2.4,v.x)*smoothstep(1.,3.,p.z); sum += w*smoothstep(.36,.72,puff(vec3(p.xy*2.6-vec2(0.,time*.5),p.z*2.+run*1.7))*.65+puff(vec3(p.xy*7.,p.z*6.+run*5.))*.35)*(.2+s*.1); s += .3+s*.1; } float m = 1.-exp(-sum*(.28+.4*knobs.y+1.5*foam_)); c = mix(c,sky(vec3(.1,.35,.8))*.5+vec3(.25)*day+warm_*(.25+.9*pow(max(dot(rd,sun),0.),6.))+glowC*dark*.25,m*.85); }
    // Drops thrown from the lip, sharp and few.
    for (int k=0;k<5;k++) { float f = float(k), z = .9+.95*f; if (z > t) break; vec3 at = eye+rd*z/max(rd.z,.25); vec2 g = vec2(at.x*(7.-.7*f)+f*3.7+.3*sin(time*.4+f),at.y*(7.-.7*f)+time*(1.7+.3*f)); vec2 i = floor(g); float h = hash2(i+f*37.); if (h > .04+.14*knobs.y+.5*foam_) continue; vec2 o = fract(g)-.5-.6*(vec2(fract(h*91.),fract(h*317.))-.5); float r = .014+.03*fract(h*53.), l = length(o*vec2(1.,.6)); c += (warm_*.9+sky(vec3(0.,.5,.8))*.5+glowC*dark)*(smoothstep(r,r*.55,l)*.35+smoothstep(r*.45,0.,length(o-vec2(r*.3)))*.9)*(.35+.6*tone(fract(h*7.)*.9)); }
    c += warm_*pow(max(dot(rd,sun),0.),12.)*.1*(.8+.5*mood.x)*(1.+foam_); c = c/(1.+.12*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class BarrelWave:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.run = self.tight = self.foam = self.dark = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
            self.fog = kit.noise_volume(self.gl)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.run = frame.seed, frame.seed * 90., frame.seed * 200.
        step = self.ears.hear(frame)
        pace = .15 + 1.2 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.s += step * (.4 + .6 * self.pace)
        self.run += step * self.pace * 2.4
        self.tight = kit.approach(self.tight, frame.powers[0], step, 1.3)
        self.foam = kit.approach(self.foam, frame.powers[1], step, .6)
        self.dark = kit.approach(self.dark, frame.powers[2], step, 1.1)

    def camera(self):
        s = self.s
        eye = np.array([.02 + .3 * math.sin(s * .13), -.32 + .26 * math.sin(s * .097 + 1.), .55 * math.sin(s * .061)])
        aim = np.array([-.16 + .3 * math.sin(s * .083), .1 + .12 * math.sin(s * .071), 1.])
        return kit.view_basis(eye, eye + aim, (.2 * math.sin(s * .11), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        sun = np.array([-.3 + .1 * math.sin(self.s * .03), .16 + .04 * math.sin(self.s * .041), 1.])
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, fog=2, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd),
                      sun=tuple(sun / np.linalg.norm(sun)), run=self.run, tight=self.tight, foam_=self.foam,
                      dark=self.dark, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return BarrelWave(ctx, folder)
