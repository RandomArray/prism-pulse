"""Falling through a bridge in space: walls of burning gas, and another galaxy at the far end."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, surge, rain, far_;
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
uniform float run, spin_;
uniform vec3 gate;
vec2 path(float z) { float b = .32+.3*seed; return vec2(sin(z*.11+seed*TAU)*b+sin(z*.037)*.8,cos(z*.087+seed*4.)*b*.8); }
vec3 cool() { return mix(vec3(.25,.5,1.),dye(.6),.45); }
vec3 warm() { return mix(vec3(1.,.48,.2),dye(.05),.45); }
// The sky at the other end: a tilted spiral galaxy among its own stars.
vec3 beyond(vec2 v, vec3 d) {
    vec2 g = rot(.5+s_*.012)*v; g.y *= 2.1; float r = length(g), a = atan(g.y,g.x)+3.2*log(r+.06)-s_*.03, n = cloud(vec3(g*3.4,2.)), arm = pow(.5+.5*cos(a*2.+3.6*(n-.5)),1.7), dust = pow(.5+.5*cos(a*2.+1.2+2.*(n-.5)),4.);
    vec3 c = mix(vec3(1.,.82,.6),vec3(1.),.3)*(exp(-r*r*70.)*2.4+exp(-r*6.)*1.1)+cool()*arm*exp(-r*1.5)*(.12+4.6*n*n*n)*3.1*(.55+.9*puff(vec3(g*13.,3.)))+vec3(1.,.3,.45)*arm*smoothstep(.55,.9,puff(vec3(g*15.,5.)))*exp(-r*1.4)*3.2+vec3(.5,.55,.8)*exp(-r*2.)*.35; c *= 1.-.62*dust*smoothstep(.08,.25,r)*smoothstep(1.4,.5,r); c += stars(normalize(vec3(v*.8,1.)),2.6)*3.4+mix(cool(),warm(),.4)*.3*pow(cloud(vec3(v*2.2,7.)),2.); return c;
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.25+q.x*right+q.y*up); float g = grain(), wall = 1.75, stretch = mix(1.,.42,knobs.w)*(1.-.35*surge), clear_ = 1., t = .25+.12*g; vec3 sum = vec3(0.), c;
    for (int i=0;i<46;i++) {
        vec3 p = eye+rd*t; vec2 v = p.xy-path(p.z); float r = length(v), step_ = clamp((wall-.5-r)*.55,.06+.028*t,1.5+.02*t); if (r > wall+1.5 || t > gate.z || clear_ < .02) break;
        if (r > wall-.62) {
            // Gas streams along the tube in long, twisted threads.
            vec2 w = rot(p.z*(.12+.5*(knobs.y-.5))+spin_)*v; vec3 k = vec3(w*1.15,p.z*.34*stretch); float n = puff(k*2.)*.62+puff(k*4.6+3.)*.38, thread = pow(ridge(puff(vec3(w*2.1,p.z*.21*stretch+5.)+.5*n)),7.), fine = pow(ridge(puff(vec3(w*5.3,p.z*.5*stretch)+.8*n)),9.), deep = smoothstep(wall-.62,wall+.7,r), body = smoothstep(.36,.72,n+.35*(deep-.4))*smoothstep(wall-.62,wall-.1,r);
            float level = tone(clamp(.5+.48*w.x/max(r,.1),0.,1.)), wave = echo(p.z-eye.z,9.,.35); vec3 ink = mix(cool(),warm(),smoothstep(.42,.66,puff(vec3(w*.6,p.z*.07)))); vec3 light = ink*(body*.17+thread*(1.1+1.7*level)*(1.-.6*deep)+fine*.55)+vec3(.85,.93,1.)*thread*fine*2.4; light *= 1.+.45*wave+surge*(1.1+1.4*pow(.5+.5*sin(p.z*.6-s_*5.),6.)); light *= .2+.32*exp(-max(gate.z-t,0.)*.16);
            float thick = body*(.75+1.1*deep)*(1.-.5*thread); sum += clear_*light*step_*1.5; clear_ *= exp(-thick*step_*1.25);
        } t += step_;
    }
    // Space itself bends light at the far mouth: a bright ring, and a whole sky squeezed inside.
    vec2 v = vec2(dot(rd,right),dot(rd,up))/max(dot(rd,fwd),.05)-gate.xy; float size = .25+.6*far_, r = length(v)/size, open_ = smoothstep(1.02,.94,r); vec2 lens = v/size*(1.+.9*pow(min(r,1.),6.)*1.6); vec3 sky_ = beyond(lens*.95,rd)*open_*(1.05+.35*mood.z); float ring = (exp(-abs(r-1.)*(r > 1. ? 5.5 : 16.))+1.3*exp(-abs(r-.985)*70.)); vec3 lip = mix(cool(),vec3(1.),.45)*ring*(.45+.6*mood.x+.6*tone(clamp(.5+.5*v.x/size,0.,1.)))*(.8+.5*puff(vec3(normalize(v+1e-4)*2.4,s_*.2)));
    c = sum*(1.-.93*open_)+sky_*1.25+(lip+cool()*.12*exp(-r*.75))*mix(clear_,1.,.5);
    // Dust and stars rush past.
    for (int k=0;k<3;k++) { float f = float(k); vec2 a = vec2(atan(q.y-gate.y*1.25,q.x-gate.x*1.25)/TAU*(46.+f*22.),0.), id = floor(a); float h = hash2(id+f*17.), z = fract(h*7.-run*(.09+.05*f)), dist = .09/(z+.045), rr = length(q-gate.xy*1.25); if (h < .72-.4*rain || r < 1.) continue; float off = (fract(a.x)-.5-.4*(fract(h*31.)-.5))*TAU/(46.+f*22.)*rr, len = (rr-dist)/max(dist,.05), trail = smoothstep(-(.05+.35*rain+.25*knobs.w),0.,len)*smoothstep(.02,0.,len); c += mix(cool(),vec3(1.),.7)*exp(-off*off*9e4/(1.+6.*dist*dist))*trail*(.35+1.6*rain)*smoothstep(0.,.25,1.-z)*smoothstep(.05,.3,dist); }
    c = c/(1.+.12*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class Wormhole:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.wheel = self.surge = self.rain = self.far_ = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
            self.fog = kit.noise_volume(self.gl)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.age = frame.seed, frame.seed * 300., frame.seed * 90.
        step = self.ears.hear(frame)
        pace = 1.1 + 3.4 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.surge = kit.approach(self.surge, frame.powers[0], step, 1.3)
        self.rain = kit.approach(self.rain, frame.powers[1], step, 1.1)
        self.far_ = kit.approach(self.far_, frame.powers[2], step, 2.6)
        self.s += step * self.pace * (1. + 1.6 * self.surge)
        self.wheel += step * (.04 + .12 * self.surge)
        self.age += step

    def camera(self):
        s, z = self.age, self.s
        here, near = self.path(z), self.path(z + 5.)
        eye = np.array([here[0] + .18 * math.sin(s * .083), here[1] + .15 * math.sin(s * .067), z])
        roll = .5 * math.sin(s * .031)
        return kit.view_basis(eye, (near[0], near[1], z + 5.), (math.sin(roll), math.cos(roll), 0.))

    def path(self, z):
        """The centre of the tube. The shader holds the same curve."""
        seed = self.key or 0.
        bend = .32 + .3 * seed
        return (math.sin(z * .11 + seed * math.tau) * bend + math.sin(z * .037) * .8,
                math.cos(z * .087 + seed * 4.) * bend * .8)

    def gate(self, eye, right, up, fwd):
        """Where the far mouth appears on the view plane, and how far away it is."""
        far = 26.
        way = np.array([*self.path(self.s + far), self.s + far]) - eye
        depth = way @ fwd
        return way @ right / depth, way @ up / depth, far

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, surge=self.surge, rain=self.rain, far_=self.far_, run=self.s, spin_=self.wheel, gate=self.gate(eye, right, up, fwd), **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return Wormhole(ctx, folder)
