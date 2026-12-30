"""Hooded walkers climb a staircase that always goes up and always comes back to where it began."""

import math

import numpy as np

import kit

RISE, SIDE, WIDE, DEEP = .16, 9., 1.8, 9.

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, trick, night, sea;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
uniform float run_, seam;
uniform vec2 turn_;
float arch_(vec2 p, float w, float h) { return p.y > h-w ? length(p-vec2(0.,h-w))-w : max(abs(p.x)-w,-p.y); }
uniform vec4 slabs[32], monks[44];
const float H = .16, W = 1.8, L = 9., DEEP = 9.;
vec2 way(int k) { k = k&3; return k == 0 ? vec2(1.,0.) : k == 1 ? vec2(0.,1.) : k == 2 ? vec2(-1.,0.) : vec2(0.,-1.); }
vec3 V, D; vec4 len_; vec3 C[4];
// The far end of the loop lies straight behind its beginning, so the eye joins them.
void setup() { V = vec3(cos(turn_.y)*sin(turn_.x),sin(turn_.y),cos(turn_.y)*cos(turn_.x)); D = V*(32.*H/V.y); for (int k=0;k<4;k++) len_[k] = L+.5*dot(way(k),D.xz); vec3 p = vec3(0.), m = vec3(0.); for (int k=0;k<4;k++) { C[k] = p; m += p*.25; p += vec3(way(k).x*len_[k],8.*H,way(k).y*len_[k]); } for (int k=0;k<4;k++) C[k] -= m; }
vec3 corner(int k) { return C[k&3]+D*float(k>>2); }
void block(int i, out vec3 mid, out vec3 half_) { vec4 b = slabs[i&31]; float r = (len_[(i>>3)&3]-W)/7.; mid = b.xyz+(i >= int(seam)*8+32 ? D : vec3(0.)); vec2 d = abs(way(i>>3)); half_ = (i&7) == 0 ? vec3(W*.5,DEEP*.5,W*.5) : vec3(d.x > .5 ? r*.5 : W*.5,DEEP*.5,d.x > .5 ? W*.5 : r*.5); }
float slab(vec3 o, vec3 iv, vec3 mid, vec3 h, out vec3 n) { vec3 a = (mid-o)*iv, b = abs(iv)*h, lo = a-b, hi = a+b; float s = max(lo.x,max(lo.y,lo.z)), e = min(hi.x,min(hi.y,hi.z)); if (s > e || e < 0.) return 1e4; n = -sign(iv)*step(lo.yzx,lo.xyz)*step(lo.zxy,lo.xyz); return s; }
float monk(vec3 p, float ph) { float h = clamp(p.y,0.,.66), sway = .012*sin(ph); vec3 q = p-vec3(.03*h,0.,sway); float r = mix(.185,.085,pow(h/.66,.75)); float fold_ = .008*sin(atan(p.z,p.x)*9.)*(1.-h); float body = (length(vec3(q.x,q.y-h,q.z))-r+fold_)*.8; float hood = length((p-vec3(.035,.78,sway))*vec3(1.,.82,1.05))-.098; float k = .08, m = max(k-abs(body-hood),0.)/k; return min(body,hood)-m*m*k*.25; }
vec3 SUNV() { return normalize(vec3(-.62,.62,.34)); }
void main() {
    setup(); vec2 q_ = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = fwd, o = eye+right*q_.x*7.6+up*q_.y*7.6, iv = 1./(rd+vec3(1e-5)), c, n = vec3(0.,1.,0.), nn; float t = 1e4; int hit = -1, s0 = int(seam)*8;
    for (int i=0;i<33;i++) { vec3 m, h; block(s0+i,m,h); float g = slab(o,iv,m,h,nn); if (g < t) { t = g; hit = s0+i; n = nn; } }
    float span = length(D); vec3 sun = SUNV(); vec3 light = mix(vec3(1.5,1.1,.72),vec3(.1,.14,.28),night)*(.5+.9*knobs.w), amb = mix(vec3(.4,.44,.6),vec3(.07,.09,.18),night);
    // Clouds far below.
    { float g = (-9.-o.y)/rd.y; vec3 p = o+rd*g; vec2 w = p.xz*.085; vec3 a = vec3(w.x+s_*.012,s_*.01,w.y); float k = cloud(a*2.2), k2 = cloud(a*2.2+vec3(-.35,.12,.2)), big = puff(a*.8+4.); float th = smoothstep(.2,.8,k*.75+big*.35); vec3 deep = mix(mix(vec3(.5,.42,.52),dye(.62)*.5,.2),vec3(.012,.018,.05),night), lit = mix(mix(vec3(1.15,.82,.62),dye(.06),.15),vec3(.13,.17,.32),night)*(.6+.6*knobs.w); c = mix(deep,mix(deep*1.6+.12*(1.-night),lit,clamp(.5+(k-k2)*3.,0.,1.)),th); c += mix(vec3(1.,.5,.22),dye(.05),.4)*exp(-dot(q_,q_)*2.2)*(.05+.3*mood.x)*(.3+.7*night); }
    float who = 0.; vec3 seat = vec3(0.); vec2 face_; float wrap = trick < .004 ? 1. : 0.;
    if (hit >= 0) {
        vec3 p = o+rd*t, m, h; block(hit,m,h); m = m; int k = hit>>3, j = hit&7; vec2 d = way(k); vec3 r = p-corner(k); float a = dot(r.xz,d), b = dot(r.xz,way(k+3)), below = m.y+DEEP*.5-p.y, run = j == 0 ? W : (len_[k&3]-W)/7.; bool top = n.y > .5;
        float sh = 1.; vec3 so = p+n*.004, si = 1./(sun+vec3(1e-5)); for (int i=0;i<32;i++) { int id = s0+i; vec3 bm, bh; block(id,bm,bh); bm += D*floor(float(hit-id)/32.+.5)*wrap; if (slab(so,si,bm,bh-.002,nn) < 1e3) { sh = 0.; break; } }
        vec3 g = r+float(k&3)*5.; float gr = puff(g*2.1)*.55+puff(g*7.)*.3+puff(g*21.)*.15; vec3 stone = mix(vec3(.6,.5,.4),vec3(.88,.79,.66),gr); float px = 15.2/resolution.y, ao = 1.;
        if (top) { float into = j == 0 ? a+W*.5 : a-W*.5-float(j-1)*run, left = run-into; ao = mix(.62,1.,smoothstep(0.,.3,left)); if (j == 0) ao = 1.; float nose = smoothstep(.07+px,.07,into)*step(.5,float(j)); stone *= 1.+.3*nose; float rim = W*.5-abs(b); if (j > 0) stone *= 1.-.3*smoothstep(px*1.5,0.,abs(rim-.17)-.008); vec2 sl = vec2(b*1.1,0.); stone *= .92+.12*hash2(vec2(floor(b*1.1+.5*float(j&1)),float(hit&31))); stone *= 1.-.35*smoothstep(px*1.4,0.,abs(fract(b*1.1+.5*float(j&1))-.5)-.49+px); }
        else {
            // Walls: courses of stone, cornices and rows of arched windows that keep step with the side they belong to.
            bool longSide = abs(dot(n.xz,d)) < .5; float along = longSide ? a/len_[k&3]*5. : (dot(r.xz,vec2(-d.y,d.x))/W+.5); vec3 rr = p-corner(k); float y = rr.y; if (below < H+.002 && !longSide) { stone *= .62; ao = .7; }
            float course = y*3.2, row = floor(course), brick = fract(along*3.2+.5*mod(row,2.)); float seam_ = max(smoothstep(.06+px*3.,.0,min(fract(course),1.-fract(course))),smoothstep(.03+px*2.,.0,min(brick,1.-brick))); stone *= (1.-.3*seam_)*(.88+.2*hash2(vec2(floor(along*3.2+.5*mod(row,2.)),row+float(k&3)*31.)));
            float lip = smoothstep(.3,.27,below)*smoothstep(.0,.02,below); stone *= 1.+.12*lip; ao *= 1.-.45*smoothstep(.3,.33,below)*smoothstep(.75,.33,below);
            if (longSide) { float fl = floor((y+.9)/1.75), yy = y+.9-fl*1.75; vec2 wv = vec2((fract(along+.5)-.5)*len_[k&3]/5.,yy-.35); float ar = arch_(wv,.27,.95); if (fl < -.5 && below > 1.2) { float id = hash2(vec2(floor(along+.5)+float(k&3)*7.,fl)); float in_ = smoothstep(px,-px,ar), jamb = smoothstep(px,-px,ar+.09*(1.+n.x*.3))*1.; stone = mix(stone,stone*1.15,smoothstep(.1+px,.1,ar)); vec3 hole = vec3(.05,.045,.05)+mix(vec3(1.,.55,.2),dye(.06),.35)*(.06+.5*tone(id*.9)+.9*night*(.4+tone(id*.9)))*smoothstep(-.3,.6,.9-wv.y); stone = mix(stone,stone*.5,in_); c = c; if (jamb > .5) { stone = vec3(0.); ao = 0.; seat = hole; } } }
        }
        vec3 s = stone*(light*max(dot(n,sun),0.)*sh+amb*ao*(.65+.35*n.y)+vec3(.4,.24,.14)*ao*.3*(1.-n.y)*(1.-night))+seat; float note = tone(fract(float(hit&31)/32.*2.)*.9); if (top) s += stone*mix(vec3(1.,.6,.28),dye(.08),.5)*note*(.16+.3*night); s += stone*mix(vec3(1.,.55,.25),dye(.05),.4)*exp(-abs(below-4.)*.7)*step(n.y,.5)*mood.x*.16;
        float mist = smoothstep(mix(3.,.2,sea),mix(7.6,3.4,sea),below+(cloud(vec3(r.x*.35+s_*.03,r.y*.5,r.z*.35))-.5)*4.); c = mix(s,c,mist);
    }
    // The walkers: one line goes up for ever, the other goes down for ever.
    float best = t; for (int i=0;i<44;i++) { bool upw = i < 22; vec3 f = monks[i].xyz; vec3 w = f+vec3(0.,.42,0.)-o; float g = dot(w,rd); vec3 off = w-rd*g; if (dot(off,off) > .34) continue; float m = float(i%22), u = floor(monks[i].w)*.01, da = fract(monks[i].w)*8.-1.; vec2 d = vec2(cos(da*1.0),sin(da)); float shift = hit < 0 ? 0. : span*floor((float(hit)-u)/32.+.5)*wrap; float z = g-.6; for (int k=0;k<18;k++) { vec3 p = o+rd*z-f; vec3 l = vec3(dot(p.xz,d),p.y,dot(p.xz,vec2(-d.y,d.x))); float v = monk(l,run_*6.+m*2.); if (v < .004) break; z += v; if (z > g+.7) break; } if (z < g+.7 && z-shift < best) { best = z-shift; vec3 p = o+rd*z-f; vec3 l = vec3(dot(p.xz,d),p.y,dot(p.xz,vec2(-d.y,d.x))); vec2 e = vec2(1.,-1.)*.006; float ph = run_*6.+m*2.; vec3 ln = normalize(e.xyy*monk(l+e.xyy,ph)+e.yyx*monk(l+e.yyx,ph)+e.yxy*monk(l+e.yxy,ph)+e.xxx*monk(l+e.xxx,ph)); vec3 wn = vec3(ln.x*d.x-ln.z*d.y,ln.y,ln.x*d.y+ln.z*d.x); vec3 robe = upw ? mix(vec3(.5,.12,.07),dye(.02)*.5,.3) : mix(vec3(.12,.17,.34),dye(.62)*.4,.3); robe *= .75+.5*puff(l*14.+m); float hole = smoothstep(.075,.055,length((l-vec3(.12,.77,0.))*vec3(.6,1.,1.1))); robe *= 1.-.92*hole; float nt = tone(fract(m/22.*2.)*.9); c = robe*(light*max(dot(wn,sun),0.)*1.1+amb*(.7+.3*wn.y)*smoothstep(-.1,.4,l.y)+vec3(1.,.6,.4)*.1*pow(1.-abs(dot(wn,rd)),2.)); vec3 lp = vec3(.2,.42,.13)-l; c += robe*vec3(1.,.55,.2)*night*(1.+1.6*nt)*max(dot(ln,normalize(lp))*.7+.3,0.)*.12/(dot(lp,lp)+.02); }
        // Lanterns
        if (night > .004) { vec3 lp = f+vec3(d.x*.24-d.y*.14,.42,d.y*.24+d.x*.14); vec3 v = lp-o; float gg = dot(v,rd); vec3 r = v-rd*gg; float rr = dot(r,r), nt = tone(fract(m/22.*2.)*.9); if (gg-shift < best+.35) c += night*mix(vec3(1.,.58,.22),dye(.07),.35)*(.6+1.3*nt)*(smoothstep(.006,.002,rr)*2.2+.012/(rr+.016)); } }
    c = c/(1.+.12*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class EndlessAscent:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = self.join = None
        self.s = self.walked = self.age = self.trick = self.night = self.sea = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
            self.fog = kit.noise_volume(self.gl)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.age = frame.seed, frame.seed * 60., frame.seed * 90.
        step = self.ears.hear(frame)
        pace = .03 + .05 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.trick = kit.approach(self.trick, frame.powers[0], step, 3.0)
        self.night = kit.approach(self.night, frame.powers[1], step, 2.0)
        self.sea = kit.approach(self.sea, frame.powers[2], step, 2.6)
        self.s += step * self.pace
        self.walked += step * (.5 + 1. * frame.knobs[1])
        self.age += step

    def camera(self):
        turn, tilt = self._angles()
        turn += .95 * self.trick
        tilt -= .1 * self.trick
        back = np.array([math.cos(tilt) * math.sin(turn), math.sin(tilt), math.cos(tilt) * math.cos(turn)])
        return kit.view_basis(back * 30. + (0., -.2, 0.), (0., -.2, 0.), (0., 1., 0.))

    def _angles(self):
        return self.s, .68 + .06 * math.sin(self.age * .05)

    def _stairs(self):
        """Where every step and every walker is now, with the far end of the loop hidden straight behind its beginning."""
        turn, tilt = self._angles()
        ways = np.array([(1., 0.), (0., 1.), (-1., 0.), (0., -1.)])
        back = np.array([math.cos(tilt) * math.sin(turn), math.sin(tilt), math.cos(tilt) * math.cos(turn)])
        gap = back * (32 * RISE / back[1])
        sides = SIDE + .5 * ways @ gap[[0, 2]]
        corners = np.zeros((4, 3))
        for k in range(3):
            corners[k + 1] = corners[k] + (ways[k][0] * sides[k], 8 * RISE, ways[k][1] * sides[k])
        corners -= corners.mean(axis=0)
        first = int(self._seam()) * 8
        slabs = np.zeros((32, 4), "f4")
        for i in range(first, first + 32):
            k, j = i // 8, i % 8
            along = WIDE / 2 + (j - .5) * (sides[k % 4] - WIDE) / 7 if j else 0.
            top = corners[k % 4] + gap * (k // 4) + (ways[k % 4][0] * along, j * RISE, ways[k % 4][1] * along)
            slabs[i % 32] = (*(top - (0., DEEP / 2, 0.)), 0.)
        monks = np.zeros((44, 4), "f4")
        for i in range(44):
            rising = i < 22
            u = first + (i % 22 / 22 * 32 + (.62 * self.walked if rising else .7 - .62 * self.walked) - first) % 32
            k, lane = int(u // 8), .42 if rising else -.42
            way, out, size = ways[k % 4], ways[(k + 3) % 4], sides[k % 4]
            along = -lane + (size + 2 * lane) * (u / 8 - k)
            rise = RISE * min(max((along - WIDE / 2) / ((size - WIDE) / 7) + .5, 0.), 8.)
            spot = corners[k % 4] + gap * (k // 4) + (way[0] * along + out[0] * lane, rise, way[1] * along + out[1] * lane)
            heading = (k % 4 + (0 if rising else 2)) % 4 * math.pi / 2
            monks[i] = (*spot, math.floor(u * 100) + (heading + 1) / 8)
        return dict(slabs=[tuple(map(float, v)) for v in slabs], monks=[tuple(map(float, v)) for v in monks])

    def _seam(self):
        """The corner to join at: the one whose next flight leads most directly away from the viewer."""
        turn = self._angles()[0]
        away = math.sin(turn), math.cos(turn), -math.sin(turn), -math.cos(turn)
        if self.join is None or self.trick < .01:    # moving the join would show while the trick is revealed
            self.join = float(min(range(4), key=away.__getitem__))
        return self.join

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, trick=self.trick, night=self.night, sea=self.sea, run_=self.walked, turn_=self._angles(), seam=self._seam(), **self._stairs(), **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return EndlessAscent(ctx, folder)
