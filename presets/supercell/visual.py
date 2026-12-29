"""A rotating thunderstorm hangs over the plains like a ship, lit from below by the last of the sun."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd, spark;
uniform sampler3D fog;
uniform float spin, twister, bolt, gold, strike;
out vec4 color;
const vec3 SUN = vec3(-.88,.13,-.45);
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
vec3 warm() { return mix(mix(vec3(1.,.55,.24),dye(.04),.2),vec3(1.,.42,.12),gold*.6)*(.45+1.1*knobs.w+1.1*gold); }
vec2 rope(float y) { return vec2(.4*sin(y*1.3+time*.31),.25*cos(y*1.7+time*.23))*(1.5-y)*.8; }
// Stacked plates that flare upward into an anvil. Negative inside.
float shape(vec3 p) {
    float r = length(p.xz), y = p.y; float wide = mix(1.3,4.3,smoothstep(1.25,2.3,y)); float step_ = y*1.55+.25*sin(atan(p.z,p.x)*2.+spin*2.); wide += .75*(abs(fract(step_)-.5)*2.-.5)*smoothstep(1.3,1.8,y); wide = mix(wide,3.5,smoothstep(2.9,3.8,y)); wide += 2.5*smoothstep(3.6,5.2,y); float d = (r-wide)*.62; return max(max(d,(1.3-y)*1.4),(y-5.4)*1.3);
}
float mist(vec3 p, bool fine) {
    float d = shape(p); if (d > .55) return 0.; float r = length(p.xz), a = spin*(.55+1.1/(1.+r*.6)); vec3 w = p; w.xz *= rot(a); float angle = atan(w.z,w.x);
    // Wind draws the cloud out along its turn.
    vec3 s = vec3(cos(angle)*2.6,p.y*2.6+r*.3,sin(angle)*2.6); float n = puff(s*1.05+r*.3)*.5+(fine ? cloud(vec3(w.x,w.y*1.7,w.z)*1.25)*.5 : .25); return clamp((-d*2.1+(n-.5)*(3.+knobs.y)+.12)*1.9,0.,1.)*smoothstep(5.3,4.,p.y);
}
float funnel(vec3 p) { p.xz -= rope(p.y); float r = length(p.xz), wide = .09+.7*pow(clamp(p.y/1.5,0.,1.),1.7)*(.6+.4*twister); float a = atan(p.z,p.x)+spin*5.; float n = puff(vec3(cos(a)*2.,p.y*2.5-time*.8,sin(a)*2.)); float d = smoothstep(wide*1.25,wide*.55,r+.07*(n-.5))*smoothstep(1.4-1.45*twister,1.55-1.45*twister,p.y+.08*n); float dust = exp(-pow(r*1.7,2.))*exp(-p.y*5.)*smoothstep(.75,1.,twister)*(.4+n); return (d*.9+dust*1.3)*step(.0,p.y); }
vec3 sky(vec3 d) {
    float h = max(d.y,0.), toward = dot(normalize(d.xz+1e-4),normalize(SUN.xz))*.5+.5; vec3 c = mix(warm()*mix(.4,1.15,toward*toward),mix(vec3(.1,.2,.24),dye(.5)*.2,.25),smoothstep(0.,.3+.12*toward,h)); c += warm()*pow(max(dot(d,SUN),0.),30.)*1.1; vec2 w = d.xz/(h+.09); float n = cloud(vec3(w*.55,spin*.05)), deck = smoothstep(.12,.34,h+.12*(n-.5)); c = mix(c,mix(vec3(.03,.05,.06),vec3(.13,.165,.17),smoothstep(.3,.68,n))*(.75+.5*knobs.w)+warm()*.12*toward*exp(-h*4.),deck*(.75+.25*smoothstep(.3,.6,n)));
    return c+vec3(.5,.6,1.)*bolt*.16*n*deck;
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.15+q.x*right+q.y*up), c = sky(rd); float jitter = fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))); float ground = rd.y < -.0005 ? -eye.y/rd.y : 1e3; vec3 light = mix(vec3(.55,.65,1.),dye(.68),.3);
    if (ground < 1e3) {
        vec3 p = eye+rd*ground; vec2 g = p.xz; vec2 field = floor(g*vec2(.5,.33)); float kind = hash2(field), far = exp(-ground*.05); float rows = sin((kind > .5 ? g.x : g.y)*30.)*.5+.5; vec3 k = mix(mix(vec3(.42,.31,.11),vec3(.3,.26,.09),step(.45,kind)),vec3(.24,.17,.08),step(.8,kind)); float wind = puff(vec3(g*1.4+vec2(time*.35,0.),time*.1)); k *= (.6+.55*wind)*mix(1.,.9+.15*rows,exp(-ground*.3))*(.75+.4*puff(vec3(g*9.,1.)));  k *= mix(1.,.35+.75*puff(vec3(g*34.,2.))+.55*puff(vec3(g*95.,5.)),exp(-ground*.16));
        float shade = smoothstep(1.5,7.,length(g)); c = k*(vec3(.16,.21,.23)+warm()*(.3+.6*shade)*1.1+light*(bolt*exp(-dot(g-spark.xz,g-spark.xz)*.09)*1.2+.12*echo(length(g),2.6,.7))); float road = smoothstep(.09,.07,abs(g.x-1.9)); c = mix(c,vec3(.07,.075,.08)*(1.+warm()*1.4)+vec3(.5,.4,.15)*smoothstep(.007,.003,abs(g.x-1.9))*step(.5,fract(g.y*3.)),road*far); vec2 i = floor(g*.7); float h = hash2(i+50.); vec2 o = fract(g*.7)-.5-.5*(vec2(fract(h*77.),fract(h*191.))-.5); c += vec3(1.,.75,.4)*step(.86,h)*exp(-dot(o,o)*900.)*(.7+2.*tone(fract(h*13.)*.9)); c = mix(sky(normalize(vec3(rd.x,.012,rd.z))),c,exp(-pow(ground*.045,1.4)));
    }
    // March the storm. The funnel only needs the air beneath it when it is out.
    float base = twister > .01 ? .0 : 1.1, a = (base-eye.y)/rd.y, b = (5.45-eye.y)/rd.y; if (a > b) { float x = a; a = b; b = x; } a = max(a,.2); b = min(min(b,ground),24.); float near = -dot(eye.xz,rd.xz)/dot(rd.xz,rd.xz), through = 1.; vec3 sum = vec3(0.); a = max(a,near-13.); b = min(b,near+13.);
    if (b > a) { float step_ = max((b-a)/72.,.07), t = a+step_*jitter; vec3 teal = mix(vec3(.06,.13,.14),dye(.48)*.14,.3);
        for (int i=0;i<72;i++) { if (t > b || through < .02) break; vec3 p = eye+rd*t; float gap = p.y > 1.05 ? shape(p) : 1.; bool low = twister > .01 && p.y < 1.65; if (gap > .6 && !low) { t += step_*max(1.,floor((gap-.5)*.8/step_)); continue; }
            float m = gap < .55 ? mist(p,true) : 0., f = low ? funnel(p)*min(twister*1.5,1.) : 0.; if (m+f > .004) {
                float shade = mist(p+SUN*.28,false)*.8+mist(p+SUN*.8,false)*1.4, lit = exp(-shade*1.7), under = smoothstep(2.8,1.1,p.y); vec3 k = teal*(.45+.8*smoothstep(1.4,4.,p.y))*(.55+.9*puff(vec3(p.xz*.8,p.y*2.6)))+warm()*(lit*1.15*smoothstep(4.4,1.4,p.y)+.03+.12*under*under); k *= .7+.65*tone(.06+.24*(p.y-1.))*.8; float r = dot(p-spark,p-spark); k += light*(bolt*2.6/(1.+r*1.3)+echo(length(p.xz)+p.y*.4,2.4,1.)*.2+.06*mood.x); if (f > m) k = mix(k,vec3(.2,.17,.15)*.8+warm()*(.16+.5*smoothstep(.1,-.2,dot(p.xz-rope(p.y),vec2(.88,.45)))),.75);
                float x = 1.-exp(-(m*4.2+f*13.)*step_); x *= 1.; float haze = exp(-t*.03); sum += through*x*mix(sky(normalize(vec3(rd.x,.05,rd.z))),k,haze); through *= 1.-x; }
            t += step_; } }
    c = c*through+sum;
    // Rain falls behind the updraft, a gray veil slanting to the ground.
    { vec3 to = vec3(4.8,0.,-4.8)-eye; float z = dot(to.xz,to.xz)/max(dot(to.xz,rd.xz),1e-3); vec3 p = eye+rd*z; float x = dot(p.xz-vec2(4.8,-4.8),normalize(vec2(to.z,-to.x))), y = p.y; float veil = exp(-pow(x*.36+.12*(y-.5),4.))*smoothstep(2.1,1.2,y)*step(0.,y)*(.6+.55*puff(vec3((x+y*.12)*1.6,y*.2+time*.3,3.))); if (dot(to.xz,rd.xz) > .01 && z < ground+.5) c = mix(c,vec3(.13,.16,.17)+warm()*.12+light*bolt*.25,clamp(veil*.75,0.,.9)*(.25+.75*through)); }
    // Bolts crawl under the anvil and strike the plain.
    if (strike > .003) for (int i=0;i<3;i++) { float f = float(i), seat = floor(time*.7+f*.37), live = strike*exp(-pow((fract(time*.7+f*.37)-.35)*5.,2.)); vec3 from = vec3((hash(seat+f*7.)-.5)*5.,1.4,(hash(seat+f*13.)-.5)*3.); vec3 o = from-eye; float z = length(o.xz)/max(length(rd.xz),.05); vec3 p = eye+rd*z; float y = p.y; if (y < 0. || y > 1.75) continue; vec3 s = normalize(cross(vec3(0,1,0),o)); float x = dot(p-from,s)+(.34*(puff(vec3(y*2.6,seat*3.,f))-.5)+.1*(puff(vec3(y*11.,seat*3.,f+5.))-.5)+.03*(puff(vec3(y*37.,seat,f))-.5))*2.; float side_ = x-(1.-y)*.28*(hash(seat+3.)-.5)*3.+.1*(puff(vec3(y*14.,seat*5.,f+9.))-.5); float k = exp(-abs(x)*260.)*3.4+exp(-abs(x)*22.)*.22+(y > .35 && y < 1. ? exp(-abs(side_)*330.)*1.3 : 0.); c += light*1.3*k*live*smoothstep(1.7,1.35,y); }
    c *= 1.-.45*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class Supercell:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.spin = self.twister = self.gold = self.strike = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
            self.fog = kit.noise_volume(self.gl)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.spin = frame.seed, frame.seed * 90., frame.seed * 20.
        step = self.ears.hear(frame)
        pace = .03 + .22 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.s += step
        self.spin += step * self.pace
        self.twister = kit.approach(self.twister, frame.powers[0], step, 1.6)
        self.strike = kit.approach(self.strike, frame.powers[1], step, .3)
        self.gold = kit.approach(self.gold, frame.powers[2], step, 1.4)

    def camera(self):
        s = self.s
        angle, far = .25 + .5 * math.sin(s * .023), 7.6 + .8 * math.sin(s * .031)
        eye = np.array([far * math.sin(angle), .42 + .16 * math.sin(s * .037), far * math.cos(angle)])
        return kit.view_basis(eye, (.5 * math.sin(s * .027), 2.25 + .2 * math.sin(s * .041), 0.), (.03 * math.sin(s * .033), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        # Light swells and fades inside the cloud, in a new place each time.
        seat, beat = divmod(frame.time * .23, 1.)
        rng = np.random.default_rng(int(seat) + 7)
        spark = (rng.uniform(-2.4, 2.4), rng.uniform(1.8, 3.6), rng.uniform(-1.5, 1.5))
        bolt = (0. if frame.gentle else .55) * math.exp(-((beat - .5) / .07) ** 2)
        bolt = max(bolt, self.strike * (.5 + .5 * math.sin(frame.time * 4.4) * math.sin(frame.time * 2.7)))
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      spark=spark, spin=self.spin, twister=self.twister, bolt=bolt, gold=self.gold, strike=self.strike, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return Supercell(ctx, folder)
