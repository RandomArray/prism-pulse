"""Rings of colored tiles that seem to turn by themselves. Look straight at one and it stops."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform float s_, turn, fresh, tunnel;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
uniform float run_;
// Black, dark, white, bright: this order of steps makes the eye see a slow drift that is not there.
vec3 tile(float ph, float px, float h, float note) { vec3 dark_ = mix(vec3(.02,.1,.62),dye(h+.62)*.55,.45), bright = mix(vec3(1.25,1.02,.05),dye(h+.13),.15), black = vec3(.012), white = vec3(1.55); dark_ = mix(dark_,mix(vec3(.45,.02,.3),dye(h+.9)*.5,.5),fresh); bright = mix(bright,mix(vec3(.35,.95,.45),dye(h+.35),.4),fresh); float k = .55+.45*knobs.w; dark_ = mix(vec3(.3),dark_*(1.1+.9*note),.4+.6*k); bright = mix(vec3(.7),bright*(1.1+.5*note),.4+.6*k); ph = fract(ph); vec3 c = black; c = mix(c,dark_,smoothstep(.17-px,.17+px,ph)); c = mix(c,white,smoothstep(.5-px,.5+px,ph)); c = mix(c,bright,smoothstep(.67-px,.67+px,ph)); return mix(c,black,smoothstep(1.-px,1.,ph)*.5+smoothstep(px,0.,ph)*.5*0.); }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); float px = 2./resolution.y, spin = turn*run_; vec3 c;
    vec2 flatq = q*1.62+vec2(.31*sin(run_*.021),.27*sin(run_*.017+1.)); vec2 g = vec2(1.,.8660254); float row = floor(flatq.y/g.y+.5); vec2 best = vec2(0.); float bd = 1e3; for (int j=-1;j<=1;j++) { float r = row+float(j), x = mod(r,2.)*.5; vec2 ct = vec2(floor(flatq.x-x+.5)+x,r*g.y); float d = length(flatq-ct); if (d < bd) { bd = d; best = ct; } }
    vec2 v = flatq-best; float pxs = px*1.62, way = mod(floor(best.x+.25)+floor(best.y/g.y+.5)*1.,2.) < 1. ? 1. : -1., h = hash2(best+3.), r = length(v), rim = .492; if (tunnel > .001) { vec2 vt = q; float rt = length(vt); float mixr = smoothstep(tunnel*2.3-.12,tunnel*2.3-.2,rt); if (mixr > .5) { v = vt; r = rt*.22; pxs = px*.22; way = 1.; h = .3; best = vec2(0.); rim = 9.; } }
    float a = atan(v.y,v.x)/TAU, ratio = .80, k = log(r/.492)/log(ratio), ring = floor(k), f = fract(k), n = floor(14.+12.*knobs.y), dir = way*(rim > 1. ? (mod(ring,2.) < 1. ? 1. : -1.) : 1.), rr = .492*pow(ratio,ring+.5), note = tone(fract(h*3.+ring*.11)*.9); float ph = a*n*dir+ring*.5+spin*dir*.8, pp = pxs*n/(TAU*max(r,.004))*.9; vec3 t = tile(ph,min(pp,.16),h*.25+ring*.012,note); t = mix(t,vec3(.42,.4,.36),smoothstep(.16,.5,pp)); float seam = pxs/(rr*.223); t *= 1.-.85*smoothstep(1.-.05-seam,1.-.02,f)*smoothstep(.5,.2,pp); 
    vec3 ground = vec3(.62,.6,.57)*(.9+.12*hash2(floor(flatq*60.))); float shade = 1.-.5*smoothstep(.56,.47,length(flatq-best+vec2(-.018,.026))); c = ground*shade; float dome = sqrt(max(1.-r*r/(.5*.5),0.)); vec2 nn = v/.5; float li = rim > 1. ? .72+.4*smoothstep(0.,.35,r) : .8+.24*dot(nn,normalize(vec2(-.5,.8)))+.1*dome; float on = smoothstep(rim+pxs,rim-pxs,r); c = mix(c,t*li,on); if (rim < 1.) { float sp = length(nn-vec2(-.42,.55)); c += on*vec3(1.)*exp(-sp*sp*26.)*.12; c = mix(c,vec3(.02),smoothstep(.034,.034-pxs*2.,r)); } else c *= smoothstep(.0,.05,r);
    c = c/(1.+.12*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class NothingMoves:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.turn = self.fresh = self.tunnel = 0.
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
        pace = .5 + .8 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.turn = kit.approach(self.turn, frame.powers[0], step, 1.5)
        self.fresh = kit.approach(self.fresh, frame.powers[1], step, 1.6)
        self.tunnel = kit.approach(self.tunnel, frame.powers[2], step, 2.4)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        return kit.view_basis((0., 0., 3.), (0., 0., 0.), (0., 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd),
                      s_=self.age, turn=self.turn, fresh=self.fresh, tunnel=self.tunnel, run_=self.s, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return NothingMoves(ctx, folder)
