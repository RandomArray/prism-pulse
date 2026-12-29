"""The view down a real kaleidoscope: three long mirrors, and cut gems tumbling against the light."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, whirl, fire_, hall;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
uniform mat3 turn[15];
uniform vec4 place[15];     // position in the chamber, and size
const float SIDE = 1.;      // distance from the axis to each mirror
vec3 glass(int i) { float h = hash(float(i)*3.7+floor(seed*50.)); vec3 c = i%5 == 0 ? vec3(.95,.07,.12) : i%5 == 1 ? vec3(.06,.25,.95) : i%5 == 2 ? vec3(1.,.55,.06) : i%5 == 3 ? vec3(.04,.7,.36) : vec3(.6,.13,.9); return clamp(mix(c,dye(h),.35),.13,1.); }
// Folds the view back into the prism, once for every mirror the light has met.
int fold(inout vec2 p, inout vec2 d) { int n = 0; for (int k=0;k<9;k++) { bool out_ = false; for (int i=0;i<3;i++) { float a = float(i)*TAU/3.+TAU*.25; vec2 m = vec2(cos(a),sin(a)); float s = dot(p,m)-SIDE; if (s > 0.) { p -= 2.*s*m; d -= 2.*dot(d,m)*m; n++; out_ = true; } } if (!out_) break; } return n; }
vec3 lamp(vec2 p, vec2 v) { float r = length(p); float n = puff(vec3(p*1.3+v*.6,s_*.05)); vec3 c = mix(vec3(1.,.9,.74),mix(vec3(.72,.86,1.),dye(.6),.25),smoothstep(.3,.7,n))*(.55+.5*n); c = mix(c,mix(vec3(1.,.5,.2),mix(dye(.85),vec3(.35,.2,.9),.5),smoothstep(.35,.65,puff(vec3(p*.9,4.+s_*.03)))),.72)*.8; vec2 g = p*4.6+vec2(.4*sin(s_*.11),.4*cos(s_*.09)), id = floor(g); g = fract(g)-.5; float h = hash2(id), bead = length(g+.16*(vec2(h,fract(h*17.))-.5))/(.27+.16*fract(h*5.)); if (h > .62 && bead < 1.) { vec3 ink = glass(int(h*97.)); float up_ = sqrt(1.-bead*bead); c = c*mix(vec3(1.),ink*1.5,.8)*(.35+.85*up_)+ink*pow(bead,6.)*.35+vec3(1.)*smoothstep(.3,.12,length(g-vec2(-.09,.1)))*.6+ink*tone(fract(h*9.)*.9)*.5; } c *= .75+.5*tone(clamp(r*.6,0.,1.))+.25*echo(r,1.4,2.); return c; }
// A cut stone: pairs of flat faces. Returns where the ray enters and leaves it.
bool cut(vec3 o, vec3 d, float size, int kind, out float a, out float b, out vec3 n, out vec3 m) {
    a = -1e3; b = 1e3; n = m = vec3(0.,0.,1.); int faces = kind == 0 ? 7 : kind == 1 ? 5 : 6; for (int i=0;i<faces;i++) { vec3 f; float h; if (kind == 0) { f = i < 3 ? vec3(float(i == 0),float(i == 1),float(i == 2)) : .57735*vec3(i == 4 ? -1. : 1.,i == 5 ? -1. : 1.,i == 6 ? -1. : 1.); h = i < 3 ? .82 : .86; } else if (kind == 1) { float w = float(i)*TAU/8.; f = i < 4 ? vec3(cos(w),sin(w),0.) : vec3(0.,0.,1.); h = i < 4 ? .92 : .3; } else { float w = float(i%3)*TAU/6.; f = i < 3 ? normalize(vec3(cos(w),sin(w),.0)) : normalize(vec3(cos(w+.52),sin(w+.52),.75)); h = i < 3 ? .5 : .82; }
        h *= size; float s = dot(d,f), k = dot(o,f); if (abs(s) < 1e-5) { if (abs(k) > h) return false; continue; } float x = (-sign(s)*h-k)/s, y = (sign(s)*h-k)/s; if (x > a) { a = x; n = -sign(s)*f; } if (y < b) { b = y; m = sign(s)*f; } if (a > b) return false; } return true;
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); float open_ = mix(1.05,.45,clamp(.55*knobs.y+.75*hall,0.,1.)); vec3 rd = normalize(fwd*open_+q.x*right+q.y*up), through = vec3(1.), shine = vec3(0.); vec2 bend = vec2(0.); float LONG = 3.1, dim = 1., wall = 0.; rd /= rd.z;
    for (int layer=0;layer<3;layer++) {
        float z = LONG+.5*float(layer); vec2 p = eye.xy+rd.xy*z+bend*.5, d = rd.xy; int n = fold(p,d); if (layer == 0) { dim = pow(.94,float(n)); vec3 e; for (int i=0;i<3;i++) { float a = float(i)*TAU/3.+TAU*.25; e[i] = SIDE-dot(p,vec2(cos(a),sin(a))); } float near = min(e.x,min(e.y,e.z)); wall = 1.-.2*exp(-near*near*26000.); }
        vec3 o = vec3(p,0.), dir = normalize(vec3(d,1.));
        for (int i=layer*5;i<layer*5+5;i++) {
            vec3 v = o-vec3(place[i].xy,0.); float size = place[i].w; vec3 far = v-dir*dot(v,dir); if (dot(far,far) > size*size*1.7) continue; mat3 M = turn[i]; vec3 a = v*M, b = dir*M, n1, n2; float t0, t1; int kind = i%3; if (!cut(a,b,size,kind,t0,t1,n1,n2)) continue; vec3 ink = glass(i), N = M*n1, E = M*n2; float long_ = (t1-t0)/size, face = max(dot(-dir,N),0.), fres = .04+.96*pow(1.-face,5.);
            vec3 r = refract(dir,N,.62); vec2 kick = r.xy-dir.xy+.35*E.xy*long_; float facet = .55+.9*pow(.5+.5*dot(E,normalize(vec3(.4,.5,.75))),3.); vec3 tint = exp(-(1.-ink)*(.35+.85*long_)*(1.2-.35*fire_)); through *= tint*mix(1.,facet,.7)*(1.-fres); bend += kick*.28; float level = tone(fract(float(i)*.137+.05)*.9);
            vec3 m = reflect(dir,N); float glint = pow(max(dot(m,normalize(vec3(-.35,.6,-.72))),0.),60.); shine += dim*(vec3(.9,.95,1.)*(glint*.3+fres*.22)+ink*(.1+.9*level*level+.7*fire_*(.3+level))*(.25+.75*pow(.5+.5*dot(E,normalize(vec3(-.5,.3,.8))),4.))*(.3+1.2*knobs.w));
        } }
    vec2 p = eye.xy+rd.xy*(LONG+1.4)+bend, d = rd.xy; int n = fold(p,d); vec3 back; for (int i=0;i<3;i++) { float s = 1.+(float(i)-1.)*(.02+.11*fire_); back[i] = lamp(p+bend*s*.6,d+bend*s*1.6)[i]; } back *= .5+.75*knobs.w; float away = length(rd.xy); vec3 silver = mix(vec3(1.),vec3(.86,.95,.93),1.-dim);
    vec3 c = (back*through*2.1*dim+shine)*silver*wall; c *= mix(1.,exp(-max(away-1.4,0.)*.2),.8);
    c = c/(1.+.12*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class KaleidoCathedral:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.whirl = self.fire_ = self.hall = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
            self.fog = kit.noise_volume(self.gl)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.age = frame.seed, frame.seed * 150., frame.seed * 90.
        step = self.ears.hear(frame)
        pace = .5 + .9 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.whirl = kit.approach(self.whirl, frame.powers[0], step, 1.5)
        self.fire_ = kit.approach(self.fire_, frame.powers[1], step, 1.1)
        self.hall = kit.approach(self.hall, frame.powers[2], step, 2.2)
        self.s += step * self.pace * (1. + 3.5 * self.whirl)
        self.age += step

    def camera(self):
        s = self.age
        roll = s * .021
        # The mirrors meet at a corner. Looking along it turns their reflections into a six-fold rose.
        eye = np.array([.1 * math.sin(s * .047), -1.72 + .08 * math.sin(s * .039), 0.])
        return kit.view_basis(eye, eye + np.array([.05 * math.sin(s * .031), -.08 + .04 * math.sin(s * .043), 1.]),
                              (math.sin(roll), math.cos(roll), 0.))

    def gems(self):
        """Fifteen stones sink through oil as the chamber turns: smooth orbits, and a slow tumble."""
        w, turn, place = self.s, [], []
        for i in range(15):
            a, b = math.fmod(i * .618 + (self.key or 0.) * 5., 1.) * math.tau, math.fmod(i * .414, 1.)
            reach = .16 + 1.02 * math.sqrt(math.fmod(i * .755 + .2, 1.))
            way = a + w * (.07 + .05 * b) * (1 if i % 2 else -1)
            x = reach * math.cos(way) + .2 * math.sin(w * .13 + i)
            y = reach * math.sin(way) + .2 * math.cos(w * .11 + i * 2.)
            place.append((x, y, 0., .3 + .24 * b))
            u, v = w * (.14 + .1 * b) + i, w * (.11 + .09 * math.sin(i)) + i * 2.
            cu, su, cv, sv = math.cos(u), math.sin(u), math.cos(v), math.sin(v)
            turn.append((cu, 0., -su, su * sv, cv, cu * sv, su * cv, -sv, cu * cv))
        return dict(turn=turn, place=place)

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, whirl=self.whirl, fire_=self.fire_, hall=self.hall, **self.gems(), **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return KaleidoCathedral(ctx, folder)
