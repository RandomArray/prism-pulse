"""A flat grid of circles and squares that swells into spheres and rolls like a sea."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform float s_, mono, roll, whirl;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
uniform float run_;
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.), p = q; float px = 2./resolution.y, lift = 0., stretch = 1.; vec3 n = vec3(0.,0.,1.); p = rot(whirl*1.6*exp(-dot(q,q)*.7)*sin(run_*.13+1.2))*p;
    if (roll > .001) { float a = p.x*2.6+run_*.5, b = p.y*3.1-run_*.37+.8*sin(p.x*1.7); p += roll*vec2(.13*sin(b+a*.4),.12*sin(a)); n.xy += roll*vec2(.55*cos(a),.5*cos(b)); }
    // Every sphere is only a bend in the grid; the picture stays flat.
    for (int i=0;i<5;i++) { float f = float(i); vec2 c = vec2(1.25*sin(run_*(.071+.013*f)+f*2.4),.62*sin(run_*(.093-.011*f)+f*1.7+.5)); float R = (i == 0 ? .78 : .34+.1*sin(f*5.))*(.75+.4*knobs.y)*(1.+.05*mood.x); vec2 d = q-c; float r = length(d)/R; if (r < 1.) { float k = asin(min(r,1.))/1.5708, z = sqrt(1.-r*r); k = mix(r,k,.92); p = c+d/max(r,1e-4)*k*(i%2 == 1 ? .62 : .9)+(i%2 == 1 ? vec2(.0) : vec2(0.)); n = vec3(d/R,z); lift = z; stretch = max(1./max(z,.09),1.); stretch *= i%2 == 1 ? .62 : .9; break; } }
    float G = 9.5; vec2 g = p*G+vec2(run_*.05,0.), id = floor(g), o = fract(g)-.5; float w = px*G*stretch*.9, par = mod(id.x+id.y,2.), note = tone(clamp(fract(id.x*.047+.5+id.y*.013),0.,1.)*.9), h = hash2(id);
    float size = .2+.23*note+.06*sin(id.x*.7+id.y*.9+run_*.4), circ = length(o)-size, sq = max(abs(o.x),abs(o.y))-size*.86, shape = mix(circ,sq,step(.5,fract(id.y*.25+floor(id.x*.25)*.5))); if (mod(floor(id.x/3.)+floor(id.y/3.),2.) > .5) { vec2 r = rot(.785)*o; shape = max(abs(r.x),abs(r.y))-size*.8; }
    float field = id.x*.028+id.y*.045+.1*sin(run_*.05); vec3 a = dye(field), b = dye(field+.42+.08*par); a = a*a*1.1; b = mix(b,vec3(1.),.18); a = mix(vec3(dot(a,vec3(.33))),a,.55+.55*knobs.w); a *= par > .5 ? .5 : .95; vec3 bw1 = vec3(par > .5 ? .02 : .97), bw2 = 1.-bw1; a = mix(a,bw1,mono); b = mix(b,bw2,mono); float in_ = smoothstep(w,-w,shape); vec3 c = mix(a,b,in_); float inner = smoothstep(w,-w,shape+size*.55); c = mix(c,mix(a*1.25+.05,bw1,mono),inner*.9); float mean = smoothstep(.55,1.4,w); c = mix(c,mix(a,b,.4),mean);
    vec3 l = normalize(vec3(-.5,.65,.75)); n = normalize(n); float df = max(dot(n,l),0.); if (lift > 0.) { c *= .2+1.05*df; c += vec3(1.)*pow(max(reflect(-l,n).z,0.),50.)*.4; } else { c *= .5+.62*df; for (int i=0;i<5;i++) { float f = float(i); vec2 ct = vec2(1.25*sin(run_*(.071+.013*f)+f*2.4),.62*sin(run_*(.093-.011*f)+f*1.7+.5)); float R = (i == 0 ? .78 : .34+.1*sin(f*5.))*(.75+.4*knobs.y); c *= 1.-.55*smoothstep(1.28,.86,length(q-ct-vec2(.07,-.09)*R)/R); } }
    c = c/(1.+.12*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class OpArt:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.mono = self.roll = self.whirl = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.age = frame.seed, frame.seed * 200., frame.seed * 90.
        step = self.ears.hear(frame)
        pace = .6 + .9 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.mono = kit.approach(self.mono, frame.powers[0], step, 1.5)
        self.roll = kit.approach(self.roll, frame.powers[1], step, 2.2)
        self.whirl = kit.approach(self.whirl, frame.powers[2], step, 2.6)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        return kit.view_basis((0., 0., 3.), (0., 0., 0.), (0., 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd),
                      s_=self.age, mono=self.mono, roll=self.roll, whirl=self.whirl, run_=self.s, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return OpArt(ctx, folder)
