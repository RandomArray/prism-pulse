"""Low flight over a rolling sea toward a sunset, with a ringed giant filling the sky."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, swell, tide, night;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
vec3 stars(vec3 d, float size) {
    vec3 c = vec3(0.); for (int k=0;k<3;k++) { float f = float(k); vec3 g = d*(38.+40.*f), i = floor(g), o = fract(g)-.5; float h = hash3(i+f*9.); if (h < .94) continue; o -= (vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.6; float r = length(o-d*dot(o,d)), big = pow(fract(h*911.),7.); c += mix(vec3(.65,.8,1.),vec3(1.,.75,.5),fract(h*47.))*exp(-r*r*(1500.-900.*big)/size)*(.3+2.2*big)*(.7+.7*tone(fract(h*7.)*.9)); } return c;
}
float grain() { return fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))); }
float ridge(float v) { return 1.-abs(2.*v-1.); }
const vec3 PLACE = vec3(3.9,3.75,10.), LAMP = normalize(vec3(-.8,.16,-.42));
const float R = 2.35;
vec3 sun() { return normalize(vec3(-.4,.085-.2*night,1.)); }
vec3 fire() { return mix(vec3(1.,.36,.13),vec3(1.,.62,.3),knobs.z); }
vec3 axis() { float a = -.42+.75*(knobs.y-.5); return normalize(vec3(sin(a),cos(a),-.3-.05*sin(s_*.03))); }
float day() { return 1.-.93*night; }
// Bands of ice and dust, with the dark gaps that small moons sweep clean.
float ice(float r) { if (r < 1.28 || r > 2.55) return 0.; float d = .3+.75*puff(vec3(r*26.,3.,1.))+.45*(puff(vec3(r*90.,9.,4.))-.5); d *= smoothstep(1.28,1.5,r)*smoothstep(2.55,2.47,r)*mix(1.,.07,smoothstep(.045,.03,abs(r-2.08)))*mix(1.,.3,smoothstep(.012,.006,abs(r-2.36))); return clamp(d*mix(.55,1.25,smoothstep(1.45,1.75,r)),0.,1.); }
vec3 haze(vec3 d) { float y = max(d.y,0.), a = acos(clamp(dot(d,sun()),-1.,1.)); vec3 low = mix(mix(vec3(.75,.4,.42),vec3(.95,.62,.45),knobs.z),fire()*1.1,exp(-a*1.7)), high = mix(vec3(.1,.17,.36),vec3(.2,.16,.38),knobs.z); vec3 c = mix(high,low*.62,exp(-y*4.4))*day()+vec3(.004,.007,.018)*(1.+2.*night); return c+fire()*(exp(-a*4.)*.35+exp(-a*13.)*.6)*day(); }
vec3 heavens(vec3 d, bool full) {
    float y = max(d.y,0.); vec3 S = sun(), c = haze(d); float a = acos(clamp(dot(d,S),-1.,1.)), clear_ = 1.; vec3 far = vec3(0.);
    // The giant. By day its dark side is lost in the blue, like our own moon's.
    vec3 N = axis(); float b = dot(d,PLACE), h = b*b-dot(PLACE,PLACE)+R*R, near = 1e3, air_ = 1.-.62*exp(-y*4.5); if (h > 0.) { near = b-sqrt(h); vec3 p = d*near-PLACE, n = p/R; float lat = dot(n,N), swirl = puff(vec3(n.xz*3.+s_*.01,lat*9.)), band = lat*7.+.5*(swirl-.5)+.16*(puff(vec3(n.xz*9.,lat*22.))-.5); float k = puff(vec3(band*1.7,2.,7.))*.65+puff(vec3(band*5.1,5.,3.))*.35; vec3 gas = mix(vec3(.62,.38,.24),vec3(1.,.86,.66),smoothstep(.34,.66,k)); gas = mix(gas,vec3(.75,.36,.2),smoothstep(.56,.7,puff(vec3(band*2.3,8.,1.)))*.6); gas *= .86+.28*puff(vec3(n*13.+vec3(swirl*3.,0.,0.)));
        float lit = smoothstep(-.06,.85,dot(n,LAMP)), g = -dot(p,N)/dot(LAMP,N); if (g > 0.) lit *= 1.-.8*ice(length(p+LAMP*g)/R); float rim = 1.-max(dot(n,-d),0.), edge = smoothstep(0.,.05,1.-rim); far += gas*lit*1.05*(1.-.45*rim)*edge+vec3(.45,.6,1.)*pow(rim,4.)*(.12+.7*lit)*edge; clear_ *= 1.-edge; }
    float t = dot(PLACE,N)/dot(d,N); if (t > 0.) { vec3 p = d*t-PLACE; float r = length(p)/R, k = ice(r); if (k > 0. && (t < near || h <= 0.)) { float q = dot(p,LAMP), dark = dot(p,p)-q*q; float lit = q < 0. ? smoothstep(R*R*.94,R*R*1.05,dark) : 1.; vec3 dust = mix(vec3(.82,.66,.5),vec3(1.,.93,.83),puff(vec3(r*17.,1.,6.)))*(.12+.9*lit)*(.62+.75*tone((r-1.28)/1.27*.9)); far = mix(far,dust,k); clear_ *= 1.-k*.9; } }
    // Two small moons.
    for (int i=0;i<2;i++) { vec3 M = i == 0 ? normalize(vec3(-.18,.52,1.)) : normalize(vec3(-.98,.4,1.)); float size = i == 0 ? .026 : .014; vec3 u = normalize(cross(M,vec3(0.,1.,0.))); vec2 m = vec2(dot(d,u),dot(d,cross(u,M)))/size; float r = length(m); if (r < 1.) { vec3 n = vec3(-m.x,m.y,-sqrt(1.-r*r)); far = mix(far,vec3(.95,.9,.84)*smoothstep(-.05,.7,dot(n,LAMP))*(.65+.6*puff(n*4.+float(i)*5.)),smoothstep(1.,.93,r)); clear_ *= smoothstep(.93,1.,r); } }
    c += far*air_*(.78+.35*night); if (full) c += stars(d,1.3)*clear_*(smoothstep(.2,.7,y)*.5*day()+1.7*night)*smoothstep(.02,.2,y);
    c += fire()*smoothstep(.0245,.0215,a)*7.*day();
    if (full) {
        // Lit from below, thin high cloud and a bank along the horizon.
        vec2 w = d.xz/(y+.1); vec3 q = vec3(w.x*.42+s_*.006,w.y*1.05,3.+s_*.004); float k = cloud(q), k2 = cloud(q+vec3(-.1,.16,0.)), thin = smoothstep(.49,.74,k)*smoothstep(.04,.2,y)*.75; vec3 lit = mix(vec3(.3,.22,.36),fire()*1.5+.15,clamp(.35+4.5*(k-k2)+.7*exp(-a*2.2),0.,1.))*day()*day()+vec3(.01,.012,.02); c = mix(c,lit,thin);
        float az = atan(d.x,d.z), pile = cloud(vec3(az*3.2+s_*.004,y*13.,8.)), top = .035+.085*puff(vec3(az*2.1,4.,2.)), bank = smoothstep(.0,.05,top-y+.09*(pile-.5)); vec3 body = mix(vec3(.23,.17,.27),fire()*1.25,clamp(.12+3.*(pile-cloud(vec3(az*3.2+s_*.004-.12*sign(az+.4),y*13.+.35,8.)))+.6*exp(-a*3.),0.,1.))*day()+vec3(.007,.009,.016); c = mix(c,body,bank*.8*(1.-smoothstep(.03,.022,a)*.6));
        for (int i=0;i<2;i++) { float f = float(i), h2 = (.004+.05*max(puff(vec3(az*(2.3+f*1.5),1.,f*4.+1.))-.44,0.)*(3.2-f)+.012*max(puff(vec3(az*(11.+f*7.),2.,f))-.35,0.))*smoothstep(.02,.3,abs(az+.36)); vec3 rock = mix(haze(vec3(d.x,.03,d.z))*.62,vec3(.045,.035,.06)*day()+.004,.35+.4*f); c = mix(c,rock,smoothstep(.0012,-.0012,y-h2)*step(.0045,h2)); } }
    return c;
}
// Many sharp-crested waves, each dragged along by the ones before it.
float waves(vec2 p, int n, out vec2 g) { float turn_ = 0., f = .42, w = 1., sum = 0., all = 0., v = .95, chop = .77+.06*knobs.w; g = vec2(0.); for (int i=0;i<n;i++) { vec2 d = normalize(vec2(sin(turn_)*.9,cos(turn_)-.45)); float x = dot(d,p)*f+s_*v+float(i)*1.7, e = exp(sin(x)-1.), k = e*cos(x); p -= d*k*w*.32/f*.42; sum += e*w; g += d*k*f*w; all += w; w *= chop; f *= 1.21; v *= 1.085; turn_ += 2.4; } g /= all; return sum/all; }
float tall() { return .75+1.5*knobs.x+2.3*swell+.25*mood.x; }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.55+q.x*right+q.y*up), c; float A = tall();
    if (rd.y > -.0006) c = heavens(rd,true); else {
        float t = max((A*.62-eye.y)/rd.y,.05), far = -(eye.y+A*.15)/rd.y, low = t; vec2 g; for (int i=0;i<26;i++) { vec3 p = eye+rd*t; float h = (waves(p.xz,8,g)-.38)*A, d = p.y-h; if (d < .0012*t+.002) break; low = t; t += clamp(d*.75,.01,2.+.06*t); if (t > 260.) { t = far; break; } }
        vec3 p = eye+rd*t; float h = (waves(p.xz,t < 25. ? 26 : 17,g)-.38)*A, fade = 1./(1.+t*.022); vec3 n = normalize(vec3(-g.x*A*fade,1.,-g.y*A*fade)); vec2 fine = vec2(puff(vec3(p.xz*5.,s_*.7))-puff(vec3(p.xz*5.+vec2(.3,0.),s_*.7)),puff(vec3(p.xz*5.,s_*.7))-puff(vec3(p.xz*5.+vec2(0.,.3),s_*.7))); n = normalize(n+vec3(fine.x,0.,fine.y)*(.25+.5*knobs.w)/(1.+t*.08)); if (dot(n,rd) > -.01) n = normalize(n-rd*(dot(n,rd)+.02));
        vec3 m = reflect(rd,n); m.y = abs(m.y)+.012+.05*(1.-fade); m = normalize(m); float f = .02+.98*pow(1.-max(dot(n,-rd),0.),5.); f = mix(f,.62,smoothstep(20.,260.,t)*.6); vec3 S = sun(), deep = mix(vec3(.004,.028,.045),vec3(.012,.05,.07),.5)*(.3+day()); float lift = clamp(h/A+.35,0.,1.); deep += vec3(.02,.2,.19)*pow(lift,2.)*(.25+.75*pow(max(dot(rd,S),0.),3.))*day()*.8;
        c = mix(deep,heavens(m,false),f); vec3 hv = normalize(S-rd); float spec = pow(max(dot(n,hv),0.),mix(900.,120.,smoothstep(0.,70.,t))); c += fire()*spec*mix(9.,2.2,smoothstep(0.,70.,t))*day();
        // Foam torn from the crests, and lace left behind on the slopes.
        float lace = ridge(puff(vec3(p.xz*.9+g*.6,s_*.05)))*.6+ridge(puff(vec3(p.xz*2.7,s_*.09)))*.4, cap = smoothstep(.5,.72,h/A+.22*lace+.12*knobs.w-.02)*smoothstep(.55,.9,lace+.3*puff(vec3(p.xz*9.,1.))); c = mix(c,haze(vec3(0.,.35,.9))*1.5*(.75+.5*puff(vec3(p.xz*13.,3.))),cap*.75/(1.+t*.02)); 
        vec3 glow = mix(vec3(.05,.75,1.),palette(.55),.25); c += glow*tide*(pow(lift,3.)*(.12+1.1*lace*lace)*(.35+1.3*tone(clamp(.1+.02*t+.3*puff(vec3(p.xz*.2,2.)),0.,1.)))*1.7+cap*1.3+.5*pow(ridge(puff(vec3(p.xz*1.6+g*1.2,s_*.07))),7.)*(.3+lift)+.25*smoothstep(.7,.82,puff(vec3(p.xz*21.,s_*.3)))*lift)/(1.+t*.012);
        c = mix(c,haze(normalize(vec3(rd.x,.012,rd.z))),1.-exp(-pow(t*.0052,1.3)));
    }
    c = c/(1.+.12*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class TidalOrbit:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.height = 2.
        self.s = self.age = self.swell = self.tide = self.night = 0.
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
        pace = .55 + 1.1 * frame.knobs[3]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.swell = kit.approach(self.swell, frame.powers[0], step, 2.4)
        self.tide = kit.approach(self.tide, frame.powers[1], step, 1.5)
        self.night = kit.approach(self.night, frame.powers[2], step, 2.6)
        self.s += step * self.pace
        self.height = kit.approach(self.height, 1.55 + .85 * frame.knobs[0] + 1.3 * self.swell, step, 2.)
        self.age += step

    def camera(self):
        s = self.age
        eye = np.array([1.5 * math.sin(s * .031), self.height + .2 * math.sin(s * .11), math.fmod(self.s, 4000.)])
        return kit.view_basis(eye, eye + np.array([.05 + .06 * math.sin(s * .027), .13 + .015 * math.sin(s * .041), 1.]),
                              (.02 * math.sin(s * .07), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, swell=self.swell, tide=self.tide, night=self.night, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return TidalOrbit(ctx, folder)
