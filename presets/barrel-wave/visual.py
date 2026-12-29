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
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float puff(vec2 p) { vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
    return mix(mix(hash2(i),hash2(i+vec2(1,0)),f.x),mix(hash2(i+vec2(0,1)),hash2(i+1.),f.x),f.y); }
float cloud(vec2 p) { return .52*puff(p)+.26*puff(p*2.03+3.)+.14*puff(p*4.1+7.)+.08*puff(p*8.3+1.); }
vec3 warm() { return mix(mix(vec3(1.,.63,.3),dye(.04),.25)*(.4+1.3*knobs.w),vec3(.3,.42,.75)*.5,dark); }
vec3 sky(vec3 d) {
    float y = max(d.y,0.), a = max(dot(d,sun),0.); vec3 c = mix(mix(vec3(1.,.6,.36),dye(.98),.2),mix(vec3(.16,.33,.62),dye(.6)*.5,.25),smoothstep(-.02,.55,y)); c = mix(c,mix(vec3(.05,.08,.17),vec3(.008,.014,.05),smoothstep(0.,.5,y)),dark);
    c += warm()*(pow(a,1200.)*9.+pow(a,60.)*.55+pow(a,8.)*.28); vec2 w = d.xz/(y+.13); float k = smoothstep(.48,.8,cloud(w*vec2(.8,.45)+run*.003)); return mix(c,warm()*1.05+vec3(.12,.1,.14)*(1.-.8*dark),k*.6*smoothstep(.02,.18,y));
}
// How far around the tube the water reaches at z, in radians from the bottom. It peels open ahead.
float reach(float z) {
    float open_ = smoothstep(2.5+3.5*tight,10.+7.*tight,z); float a = mix(4.75+.3*tight,1.35,open_); return mix(a,.35,smoothstep(12.,34.,z))+.09*sin(z*.7+run*.33)+.07*(puff(vec2(z*1.4+run,3.))-.5);
}
float radius(float a, float z) { return 1.75-.28*tight+.1*sin(a*1.5+z*.35+run*.14)+.035*sin(a*3.-z*.9-run*.5)-.17*smoothstep(1.2,3.2,a)+.04*z*smoothstep(.0,1.2,a)*smoothstep(2.4,1.,a); }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*.95+q.x*right+q.y*up), c = sky(rd), warm_ = warm(); const float SEA = -1.12;
    // Walk out to the wall of the tube.
    float t = .02, seaT = rd.y < 0. ? (SEA-eye.y)/rd.y : 1e3; bool hit = false; float a = 0.; vec3 p;
    for (int i=0;i<56;i++) { p = eye+rd*t; a = atan(p.x,-p.y); if (a < -.9) a += TAU; float gap = radius(a,p.z)-length(p.xy); if (gap < .004) { hit = a < reach(p.z) && a > -.3; break; } t += max(gap*.62,.003+t*.002); if (t > min(seaT,60.)) break; }
    if (!hit && t < min(seaT,60.)) { t = 1e3; }
    // Far ahead the wave tapers into a rolling shoulder beside open sea.
    vec3 glowC = mix(vec3(.1,.75,1.),dye(.52),.4);
    if (hit && t < seaT) {
        float edge = reach(p.z)-a, z = p.z+run; vec2 w = vec2(a*1.75,z);
        // Water is drawn up the face, stretching into long streaks that slope along the wave.
        vec2 g = vec2(a*1.6-time*.55+z*.12,z*1.9); float warp = cloud(g*vec2(.7,1.1)), streak = cloud(vec2(g.x*.55+warp*.6,g.y*2.1+warp)), fine = cloud(vec2(g.x*1.7,g.y*7.+warp*2.));
        vec2 e = vec2(.05,0.); float h0 = cloud(vec2(g.x*.55+warp*.6,g.y*2.1+warp)), hx = cloud(vec2((g.x+.09)*.55+warp*.6,g.y*2.1+warp)), hz = cloud(vec2(g.x*.55+warp*.6,(g.y+.09)*2.1+warp));
        vec3 in_ = vec3(-normalize(p.xy),0.), around = vec3(in_.y,-in_.x,0.); vec3 n = normalize(in_+around*(hx-h0)*2.1+vec3(0,0,1)*(hz-h0)*2.6+.16*vec3(0,0,sin(a*3.-p.z*.9-run*.5)));
        float thin = smoothstep(.6,3.2,a); vec3 m = reflect(rd,n), back = refract(rd,-n,.92);
        // Sunlight soaks through where the sheet is thin.
        vec3 deep = mix(vec3(.004,.09,.12),dye(.5)*.09,.3), jade = mix(vec3(.04,.5,.56),dye(.5)*.7,.3); float through = pow(max(dot(rd,sun)*.5+.5,0.),2.5)*(.3+.9*thin); float ahead = exp(-abs(p.z-7.)*.16);
        float level = tone(.05+.8*fract(a*.19)); vec3 body = mix(deep,jade,clamp(through*(.55+.75*streak)*(.5+ahead),0.,1.))*(.5+.65*knobs.w)*(1.-.82*dark); body += jade*warm_*through*thin*(.2+.45*streak)*(.7+.5*level);
        float f = .03+.97*pow(1.-max(dot(n,-rd),0.),5.); vec3 mirror = m.z > 0. || m.y > 0. ? sky(normalize(vec3(m.x,abs(m.y)+.02,m.z))) : deep; float open_ = smoothstep(-.2,.7,m.z)*.8+.12; c = body+mirror*f*open_*.95;
        c += warm_*pow(max(dot(m,sun),0.),70.)*2.2+warm_*pow(max(dot(m,sun),0.),9.)*.2;
        // Threads of foam ride the face, thickening at the lip.
        float lace = smoothstep(.56,.8,fine*.55+streak*.55)*(.3+.6*knobs.y+foam_)*.75, lip = smoothstep(.55+.5*foam_,.0,edge+.45*(fine-.5)); lace = max(lace*smoothstep(3.6,.5,a),lip); vec3 white = (vec3(.62,.72,.78)*(1.-.75*dark)+warm_*(.35+.6*ahead))*(.55+.6*fine);
        c = mix(c,white,clamp(lace,0.,.96)); float wave = echo(abs(p.z-1.),4.5,.75);
        c += (jade+warm_*.25)*wave*(.12+.35*streak)*(1.-.5*dark); c += glowC*dark*(lace*1.5+pow(streak,3.)*1.3+.7*wave)*(.35+1.5*level); c = mix(c,sky(vec3(rd.x,.02,rd.z)),1.-exp(-max(t-14.,0.)*.035));
    } else if (seaT < 400.) {
        t = seaT; p = eye+rd*t; vec2 w = vec2(p.x,p.z+run)*1.5; float far = exp(-t*.05); vec2 g = vec2(cloud(w+time*.1)-cloud(w+vec2(.12,0.)+time*.1),cloud(w+time*.1)-cloud(w+vec2(0.,.12)+time*.1))*2.6*far; vec3 n = normalize(vec3(g.x,1.,g.y)), m = reflect(rd,n); m.y = abs(m.y);
        float f = .04+.96*pow(1.-max(dot(n,-rd),0.),5.); vec3 deep = mix(vec3(.004,.1,.13),dye(.5)*.1,.3)*(1.-.8*dark); float inside = smoothstep(-2.4,-.9,p.x)*smoothstep(9.,2.,p.z); c = deep*(.6+knobs.w)+sky(m)*f*mix(1.,.5,inside)+warm_*pow(max(dot(m,sun),0.),120.)*2.5;
        // Where the curtain lands, the sea boils white.
        float land = exp(-pow((p.x+1.35-.02*p.z)*(1.6-.7*foam_),2.))*smoothstep(11.+7.*tight,4.,p.z), froth = cloud(w*3.+vec2(time*.9,0.)); float white = clamp(land*(.45+froth)*1.3+smoothstep(.62,.8,cloud(w*1.7))*.45*far,0.,1.); c = mix(c,(vec3(.6,.7,.76)*(1.-.75*dark)+warm_*.4)*(.5+.7*froth),white*.9);
        c += glowC*dark*(white*1.2+echo(p.z-1.,4.5,.75)*.4)*(.4+tone(.3)); c = mix(c,sky(vec3(rd.x,.01,rd.z)),1.-exp(-max(t-12.,0.)*.02));
    }
    // Drops torn from the lip hang in the sun.
    for (int k=0;k<4;k++) { float f = float(k), z = 1.3+1.25*f; vec3 at = eye+rd*z/max(rd.z,.25); vec2 g = vec2(at.x*(5.5-.7*f)+f*3.7+.5*sin(time*.4+f),at.y*(5.5-.7*f)+time*(1.1+.25*f)); vec2 i = floor(g); float h = hash2(i+f*37.+floor((run)*.0)); if (h > .05+.2*knobs.y+.5*foam_) continue; vec2 o = fract(g)-.5-.6*(vec2(fract(h*91.),fract(h*317.))-.5); float r = .025+.05*fract(h*53.); float d = length(o*vec2(1.,.75)); if (z > t*rd.z+1.) continue;
        c += (warm_*1.2+vec3(.35,.45,.5)*(1.-.7*dark)+glowC*dark)*smoothstep(r,r*.3,d)*(.25+.75*tone(fract(h*7.)*.9))*(.3+.7*smoothstep(-.3,.9,dot(rd,sun))); }
    c += warm_*pow(max(dot(rd,sun),0.),14.)*.14*(.8+.5*mood.x)*(1.+foam_); c *= 1.-.55*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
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
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd),
                      sun=tuple(sun / np.linalg.norm(sun)), run=self.run, tight=self.tight, foam_=self.foam,
                      dark=self.dark, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return BarrelWave(ctx, folder)
