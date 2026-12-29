"""Pillars of cold dust, light-years tall, with newborn stars burning away their edges."""

import math

import numpy as np

import kit

SIZE = 64       # the noise volume, which repeats seamlessly

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float drift, wind, nova, birth;
out vec4 color;
const vec3 HOT = vec3(1.2,5.2,-1.6);     // the cluster that lights everything
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
float pillar(vec3 p, vec2 at, float top, float wide, float lean) {
    p.xz -= at+vec2(lean*(p.y+3.)*.16+.3*sin(p.y*.8+at.x*3.)+.12*sin(p.y*2.3+at.x),.22*sin(p.y*.67+at.x)); float up_ = (top-p.y)/3.; float r = wide*(.42+.62*smoothstep(0.,1.5,up_)+.2*sin(p.y*1.7+at.x*5.)); float d = length(p.xz)-r; d = max(d,p.y-top+.4*length(p.xz)); return d;
}
float shape(vec3 p) { float a = pillar(p,vec2(-1.5,.1),2.9,1.25,.5), b = pillar(p,vec2(.55,-.6),1.7,1.,.35), c = pillar(p,vec2(2.2,.35),.5,.85,.3); float m = min(a,min(b,c)), foot = p.y+4.9-.5*sin(p.x*.8); float h = clamp(.5+.5*(foot-m)/1.4,0.,1.); return mix(foot,m,h)-1.4*h*(1.-h)*.5; }
float dust(vec3 p, bool fine) {
    float d = shape(p); if (d > .75) return 0.; vec3 w = p*vec3(1.45,.95,1.45)+vec3(0.,-drift*.03,0.); w += 1.5*(puff(w*.5+5.)-.5); w.y += wind*.6*sin(p.x*2.+time*.4); float n = fine ? cloud(w) : puff(w)*.66+.17; return clamp((-d*1.7+(n-.5)*4.4-.05)*1.5,0.,1.);
}
vec3 space(vec3 d) {
    vec3 c = vec3(0.); float a = cloud(d*5.+vec3(0.,drift*.008,2.)), b = cloud(d*9.+vec3(4.)), up_ = smoothstep(-.6,.7,d.y); vec3 teal = mix(vec3(.05,.3,.36),dye(.5)*.34,.35), rose = mix(vec3(.48,.17,.13),dye(.02)*.46,.35); c = mix(rose,teal,clamp(up_+(a-.5)*1.5,0.,1.))*(.3+3.6*a*a)*(.55+.9*b)*(.7+.35*mood.x); c *= .75+.5*tone(.1+.5*a);
    for (int k=0;k<3;k++) { float f = float(k); vec3 g = d*(34.+38.*f), i = floor(g), o = fract(g)-.5; float h = hash3(i+f*9.); if (h < .955+.008*f) continue; o -= (vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.6; float r = length(o-d*dot(o,d)), big = pow(fract(h*911.),6.); vec3 t = mix(vec3(.65,.8,1.),vec3(1.,.72,.45),fract(h*47.)); vec2 s = vec2(dot(o,right),dot(o,up)); float cross_ = big*(exp(-abs(s.x)*90.-abs(s.y)*7.)+exp(-abs(s.y)*90.-abs(s.x)*7.)); c += t*(exp(-r*r*(1300.-800.*big))*(.5+2.5*big)+cross_*.8*smoothstep(.5,.2,r))*(.75+.6*tone(fract(h*7.)*.9)); }
    return c;
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.5+q.x*right+q.y*up), c = vec3(0.); float power = .35+1.4*knobs.w, through = 1.;
    // The dust fills a slab around the origin.
    float mid = -dot(eye,rd), t = max(mid-4.4,.3), end = mid+4.4; float jitter = fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))), step_ = (end-t)/120.; t += step_*jitter;
    vec3 teal = mix(vec3(.3,.8,.95),dye(.5),.4), gold = mix(vec3(1.,.63,.27),dye(.05),.3), brown = mix(vec3(.3,.13,.065),dye(.98)*.2,.3); float blast = nova*7.;
    for (int i=0;i<120;i++) {
        vec3 p = eye+rd*t; float gap = shape(p); if (gap > .9) { t += step_*max(1.,floor((gap-.75)*.7/step_)); if (t > end) break; continue; }
        float m = dust(p,true)*(.6+.8*knobs.y)*smoothstep(4.3,3.1,length(p)); vec3 l = HOT-p; float far = length(l); l /= far;
        // Starlight boils a glowing skin off the surface that faces it.
        float skin = smoothstep(.75,.0,gap)*smoothstep(-.5,.3,gap)*smoothstep(4.3,3.1,length(p));
        if (m > .004) {
            float shade = dust(p+l*.2,false)*.8+dust(p+l*.6,false)*1.3; float lit = exp(-shade*2.1), edge = clamp(1.-m*1.1,0.,1.); vec3 e = brown*(.1+1.3*lit)+gold*lit*(.16+1.25*edge*edge)*power*1.15+teal*edge*edge*lit*.7*power; e += gold*edge*lit*echo(far-1.8,1.7,1.5)*1.1; e *= .75+.5*tone(.08+.13*(p.y+3.)); e += teal*exp(-pow((far-blast)*1.4,2.))*nova*(1.-nova)*7.;
            float a = 1.-exp(-m*step_*6.); c += e*a*through; through *= 1.-a; if (through < .015) break;
        }
        float wisp = puff(p*2.+vec3(0.,-drift*.25-wind*time*.2,0.)); c += teal*through*step_*skin*(.1+.26*wisp+.75*wind*pow(wisp,2.))*power; t += step_;
    }
    c += space(rd)*through;
    // Newborn stars, some still wrapped in dust.
    for (int i=0;i<11;i++) { float f = float(i); vec3 at = f < 4. ? HOT+vec3(hash(f)-.5,hash(f+3.)-.5,hash(f+6.)-.5)*1.7 : vec3(-1.35+.5*floor(hash(f)*3.)*2.1+.5*(hash(f+1.)-.5),-2.+3.8*hash(f+2.),.9*(hash(f+4.)-.5)+.35); vec3 v = at-eye; float z = dot(v,rd); if (z < 0.) continue; vec3 o = v-rd*z; float r = length(o)/z; vec2 s = vec2(dot(o,right),dot(o,up))/z; float level = tone(.06+.08*f), size = f < 4. ? 1.35 : (.25+.5*step(hash(f+9.),.5)+1.7*birth*(.6+.4*sin(time*1.7+f*2.))); vec3 tint = f < 4. ? vec3(.72,.86,1.) : mix(vec3(1.,.55,.35),vec3(1.,.9,.7),birth);
        float spikes = (exp(-abs(s.x)*620.)*exp(-abs(s.y)*22./size)+exp(-abs(s.y)*620.)*exp(-abs(s.x)*22./size)); float veil = f < 4. ? 1. : mix(through,1.,.25+.6*birth); c += tint*size*veil*power*(exp(-r*r*90000./(size*size))*3.+.0011/(r*r*22.+.0032)*(.45+.8*level)+spikes*(.3+.6*level)*.8); }
    // The supernova: a flash, then an expanding shell of torn gas.
    if (nova > .001) {
        vec3 v = vec3(2.6,2.3,-3.)-eye; float z = dot(v,rd), age_ = power_age.z, size = .3+2.2*(1.-exp(-age_*.33)); vec3 o = rd*z-v; float b = length(o)/size; vec3 g = vec3(0.);
        // The line of sight cuts the bubble twice, near and far, and grazes it at the rim.
        if (b < 1.25) for (int k=0;k<2;k++) {
            float side = k == 0 ? -1. : 1.; vec3 n = o/size+rd*side*sqrt(max(1.-b*b,0.)); float tear = cloud(n*2.1+float(k)*5.+age_*.03), thread = pow(1.-abs(2.*cloud(n*3.3+9.)-1.),7.), rim = .35+.9*smoothstep(.55,1.,b); float soft = smoothstep(1.25,.93,b+.35*(tear-.5));
            g += mix(teal,mix(vec3(1.,.32,.4),dye(.9),.4),smoothstep(.38,.62,tear))*(thread*1.1+.35*tear*tear)*rim*soft;
        }
        float r = length(o); c += (g*.9+vec3(1.,.95,.9)*(exp(-r*r*60.)*2.4*exp(-age_*.35)+.022/(r*r*3.+.05)))*nova*(.25+.75*through);
    }
    c = c/(1.+.18*c); c *= 1.-.45*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


def volume(rng):
    """Smooth noise that wraps in every direction, so a texture lookup replaces dozens of hashes."""
    wave = np.fft.fftfreq(SIZE) * SIZE
    x, y, z = np.meshgrid(wave, wave, wave, indexing="ij")
    far = np.sqrt(x * x + y * y + z * z)
    # Soft lumps of many sizes. A narrow band of sizes would look like fingerprints.
    keep = np.exp(-(far / 9.) ** 2) * (far > 1.5)
    noise = np.fft.ifftn(np.fft.fftn(rng.normal(size=(SIZE,) * 3)) * keep).real
    noise = noise / noise.std()
    return (np.clip(.5 + .2 * noise, 0, 1) * 255).astype("u1")


class StarPillars:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.drift = self.wind = self.nova = self.birth = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
            self.fog = self.gl.keep(ctx.texture3d((SIZE,) * 3, 1, volume(np.random.default_rng(3)).tobytes()))
            self.fog.repeat_x = self.fog.repeat_y = self.fog.repeat_z = True
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.drift = frame.seed, frame.seed * 90., frame.seed * 50.
        step = self.ears.hear(frame)
        pace = .1 + .9 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.s += step * self.pace
        self.drift += step
        self.birth = kit.approach(self.birth, frame.powers[0], step, .7)
        self.wind = kit.approach(self.wind, frame.powers[1], step, .8)
        self.nova = kit.approach(self.nova, frame.powers[2], step, .5)

    def camera(self):
        s = self.s
        angle, far = .85 * math.sin(s * .037), 6.3 + .9 * math.sin(s * .053)
        eye = np.array([far * math.sin(angle), -.5 + .9 * math.sin(s * .041), far * math.cos(angle)])
        return kit.view_basis(eye, (.2 + .3 * math.sin(s * .029), .3 + .35 * math.sin(s * .047), 0.), (.12 * math.sin(s * .031), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      drift=self.drift, wind=self.wind, nova=self.nova, birth=self.birth, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return StarPillars(ctx, folder)
