"""An endless descent through the library of every possible book.

Hexagonal galleries repeat forever in every direction, as in Borges' story. The
whole building is one distance field, folded into a single wedge of one gallery.
"""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
out vec4 color;
const float A = 1.75, B = 1.02, H = 1.5;     // wall distance, edge of the shaft, height of a floor
const vec2 E0 = vec2(1,0), E1 = vec2(.5,.8660254), E2 = vec2(-.5,.8660254);
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float cloud(vec3 p) {
    vec3 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
    vec2 o = vec2(0,1);
    return mix(mix(mix(hash3(i),hash3(i+o.yxx),f.x),mix(hash3(i+o.xyx),hash3(i+o.yyx),f.x),f.y),
               mix(mix(hash3(i+o.xxy),hash3(i+o.yxy),f.x),mix(hash3(i+o.xyy),hash3(i+1.),f.x),f.y),f.z);
}
// The gallery a point is in, and the point relative to its center.
vec4 gallery(vec2 p) {
    vec2 s = vec2(2.*A,2.*A*1.7320508);
    vec2 a = mod(p,s)-s*.5, b = mod(p-s*.5,s)-s*.5;
    vec2 g = dot(a,a) < dot(b,b) ? a : b;
    return vec4(g,p-g);
}
struct Spot { float out_, side, wall, floor_, y; vec2 cell; };
Spot fold(vec3 p) {
    vec4 g = gallery(p.xz);
    vec3 d = vec3(dot(g.xy,E0),dot(g.xy,E1),dot(g.xy,E2)), m = abs(d);
    Spot s;
    vec2 n = m.x > m.y && m.x > m.z ? E0*sign(d.x) : m.y > m.z ? E1*sign(d.y) : E2*sign(d.z);
    s.wall = m.x > m.y && m.x > m.z ? 0. : (m.y > m.z ? 1. : 2.)+(dot(g.xy,n.yx*vec2(0,1)) > 0. ? 0. : 0.);
    s.out_ = dot(g.xy,n); s.side = dot(g.xy,vec2(-n.y,n.x));
    s.floor_ = floor(p.y/H); s.y = p.y-s.floor_*H;
    s.cell = g.zw+n*.3;
    return s;
}
const float SHELF = .205, BAY = .46;
// One book: its number, how far across its spine, how high, and how far it stands out.
vec4 book(Spot s) {
    float row = floor((s.y-.12)/SHELF);
    float shift = hash3(vec3(row,s.floor_,s.cell.x*3.+s.cell.y*7.));
    float x = s.side*21.+shift*9.;
    float i = floor(x), f = fract(x);
    // Uneven widths: every spine's edges are nudged.
    float lo = .3*hash3(vec3(i,row,s.floor_+3.)), hi = 1.+.3*hash3(vec3(i+1.,row,s.floor_+3.))-.0;
    if (f < lo) { i -= 1.; f += 1.; hi = lo+1.; lo = .3*hash3(vec3(i,row,s.floor_+3.)); }
    float id = hash3(vec3(i,row*3.+s.floor_*17.,s.cell.x+s.cell.y*5.));
    return vec4(id,(f-lo)/(hi-lo),(fract((s.y-.12)/SHELF)*SHELF-.02)/(SHELF-.03),0.);
}
float shelves(Spot s, bool fine) {
    float face = A-.1-.19;
    if (!fine) return face-s.out_;
    float row = fract((s.y-.12)/SHELF)*SHELF, bay = abs(mod(s.side+BAY*.5,BAY)-BAY*.5);
    vec4 b = book(s);
    float tall = .62+.33*fract(b.x*7.);
    float deep = b.z > tall ? .15 : .02+.045*fract(b.x*13.)+.022*pow(abs(b.y*2.-1.),4.);
    if (fract(b.x*31.) > .965) deep = .15;         // a gap where a book is missing
    if (row < .02 || bay < .014 || s.y < .12 || s.y > 1.35) deep = 0.;
    return face+deep-s.out_;
}
int what;   // 0 stone, 1 books, 2 brass, 3 lamp, 4 flying book
float lampAt(Spot s) { return length(vec3(s.out_-(A-.42),s.side,s.y-1.31)); }
float flyers(vec3 p, out vec3 q) {
    vec4 g = gallery(p.xz);
    float y = p.y-time*.22, i = floor(y/.42);
    float a = i*2.4+time*.35*(hash(i)-.3), r = .34+.4*hash(i+.4);
    q = vec3(g.xy-r*vec2(cos(a),sin(a)),0.).xzy;
    q.y = y-(i+.5)*.42;
    q.z -= .06*sin(i*5.);
    q.xz = rot(-a)*q.xz;
    q.xy = rot(.35*sin(time*.7+i))*q.xy;
    float beat = .5+.4*sin(time*3.4+i*2.);
    q.xy = vec2(abs(q.x),q.y);
    q.xy = rot(beat)*q.xy;
    vec3 d = abs(q-vec3(.055,0.,0.))-vec3(.055,.006,.075)*powers.x*.8;
    return (length(max(d,0.))+min(max(d.x,max(d.y,d.z)),0.))*.7;
}
float map(vec3 p, bool fine) {
    Spot s = fold(p);
    float edge = s.out_-B, y = min(s.y,H-s.y);
    // Walls, with an arched doorway on two sides of every gallery.
    float wall = A-.1-s.out_;
    float door = s.wall == 0. ? max(length(vec2(s.side,max(s.y-.85,0.)))-.34,-s.y) : 9.;
    float shelf = shelves(s,fine && s.out_ > A-.42);
    if (s.wall == 0.) {
        float bay = max(shelf,.5-abs(s.side));
        wall = max(wall,-door);
        // A raised molding around the arch.
        wall = min(wall,max(abs(door-.045)-.03,A-.14-s.out_));
        shelf = bay;
    }
    float d = wall; what = 0;
    if (shelf < d) { d = shelf; what = 1; }
    float corner = length(vec2(A-s.out_,A*.57735-abs(s.side)))-.13-.03*smoothstep(1.2,1.4,s.y)-.03*smoothstep(.2,.05,s.y);
    float slab = max(-edge,y-.055);
    slab = max(slab,-(edge+.06)-0.);
    float lip = length(vec2(edge,s.y > H*.5 ? s.y-H : s.y))-.075;
    float stone = min(corner,min(slab,lip));
    if (stone < d) { d = stone; what = 0; }
    // Railing.
    float rail = length(vec2(edge-.05,s.y-.4))-.021;
    float post = abs(mod(s.side+.06,.12)-.06), bulge = .009+.009*pow(sin(clamp((s.y-.06)/.34,0.,1.)*6.283),2.);
    rail = min(rail,max(length(vec2(edge-.05,post))-bulge,s.y-.4));
    float lamp = lampAt(s);
    float brass = min(rail,max(length(vec2(s.side,s.y-1.37))-.012,-(s.out_-(A-.42))));
    if (brass < d) { d = brass; what = 2; }
    if (lamp-.05 < d) { d = lamp-.05; what = 3; }
    if (powers.x > .01) { vec3 q; float f = flyers(p,q); if (f < d) { d = f; what = 4; } }
    return d;
}
// Warm light from the lamps of the wedge a point is in and its neighbors.
vec3 lamps(vec3 p, vec3 n, float power) {
    vec4 g = gallery(p.xz);
    float f = floor(p.y/H);
    vec3 sum = vec3(0.);
    for (int k=0;k<6;k++) {
        float a = float(k)*1.0471976;
        vec3 l = vec3(g.zw+(A-.42)*vec2(cos(a),sin(a)),(f*H+1.31)).xzy-p;
        float d2 = dot(l,l);
        if (d2 > 9.) continue;
        sum += vec3(1.,.62,.27)*(.25+.75*max(dot(n,l)/sqrt(d2),0.))/(.12+d2*1.15);
    }
    return sum*power;
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.);
    vec3 rd = normalize(fwd*1.25+q.x*right+q.y*up);
    float t = .02, d = 0.; bool hit = false;
    vec3 halo = vec3(0.);
    float warm = (.35+1.3*knobs.y)*(.8+.35*mood.x);
    for (int i=0;i<110;i++) {
        vec3 p = eye+rd*t;
        d = map(p,true);
        if (d < .0012*(1.+t)) { hit = true; break; }
        float go = d*(what == 1 ? .62 : .82);
        halo += vec3(1.,.55,.2)*exp(-lampAt(fold(p))*9.)*go*exp(-t*.13);
        t += go;
        if (t > 22.) break;
    }
    vec3 p = eye+rd*t;
    // Deep below, the lamps merge into a distant glow; above, a paler one.
    vec3 deep = mix(dye(.05)*vec3(1.,.8,.6)*.16,dye(.62)*.13,smoothstep(-.5,.6,rd.y))*(.6+.6*knobs.y);
    vec3 c = deep;
    if (hit) {
        int id = what;
        vec2 e = vec2(.0014*(1.+t*.6),0.);
        vec3 n = normalize(vec3(map(p+e.xyy,true)-map(p-e.xyy,true),map(p+e.yxy,true)-map(p-e.yxy,true),map(p+e.yyx,true)-map(p-e.yyx,true))+1e-7);
        Spot s = fold(p);
        float open_ = clamp(.35+1.3*map(p+n*.22,false),.15,1.)*clamp(.5+4.*map(p+n*.06,true),.3,1.);
        vec3 base, glow = vec3(0.); float shine = .15, sharp = 18.;
        if (id == 1) {
            vec4 b = book(s);
            bool wood = s.y < .12 || s.y > 1.35 || fract((s.y-.12)/SHELF)*SHELF < .021 || abs(mod(s.side+BAY*.5,BAY)-BAY*.5) < .015;
            if (wood) {
                float g = cloud(vec3(s.side*4.,s.y*60.,s.floor_)); base = vec3(.2,.095,.045)*(.6+.6*g);
            } else {
                float h = fract(b.x*17.);
                base = h < .3 ? vec3(.33,.05,.045) : h < .52 ? vec3(.055,.15,.1) : h < .72 ? vec3(.05,.085,.24) : h < .88 ? vec3(.32,.2,.09) : vec3(.42,.37,.28);
                base *= .65+.6*fract(b.x*91.);
                float tall = .62+.33*fract(b.x*7.), v = b.z/tall;
                // Gilded bands and a title on every spine.
                float gold = smoothstep(.02,.0,abs(v-.14)-.012)+smoothstep(.02,.0,abs(v-.86)-.012)+.7*smoothstep(.02,0.,abs(v-.8)-.005);
                float title = step(.42,cloud(vec3(floor(b.x*999.),v*46.,b.y*3.)))*step(abs(v-.55),.16)*step(abs(b.y-.5),.24);
                float away = smoothstep(9.,3.,t);
                gold = clamp((gold+title*.8)*(.35+.65*away),0.,1.);
                base = mix(base,vec3(.85,.57,.2),gold*.8); shine = mix(.18,1.1,gold);
                // Each book waits for its own note.
                float level = tone(.03+.85*fract(b.x*53.));
                float call = smoothstep(.86,1.,fract(b.x*71.));
                glow = mix(vec3(1.,.72,.3),dye(b.x*.35),.35)*(gold*.8*level*(.1+call)+call*.3*level*level)*(.3+1.7*knobs.w);
                glow += vec3(1.,.75,.35)*(gold+.06)*echo(distance(p,eye),2.6,1.5)*.5*(.3+1.4*knobs.w);
            }
        } else if (id == 0) {
            float m = cloud(p*vec3(5.,9.,5.)), veins = pow(1.-abs(cloud(p*2.7+m*1.4)*2.-1.),9.);
            base = mix(vec3(.4,.35,.3),vec3(.56,.5,.43),m)*(1.-.35*veins); shine = .25;
            if (n.y > .7 && s.out_ > B+.09) {
                // Inlaid floor.
                vec2 f = vec2(s.out_*6.,s.side*6.); float chess = mod(floor(f.x)+floor(f.y),2.);
                base = mix(vec3(.12,.07,.05),vec3(.5,.4,.29),chess)*(.8+.3*m); shine = .7; sharp = 50.;
            }
        } else if (id == 2) { base = vec3(.75,.48,.18); shine = 2.; sharp = 30.; }
        else if (id == 4) { base = vec3(.85,.78,.62); glow = vec3(1.,.75,.4)*.16*(1.+2.*tone(hash(floor((p.y-time*.22)/.42)))); }
        else { base = vec3(1.); glow = vec3(1.,.72,.38)*2.2*warm; }
        vec3 lit = lamps(p,n,warm*1.15);
        vec3 r = reflect(rd,n);
        c = base*(lit+deep*1.3+vec3(.13,.13,.17)*(.5+.5*max(n.y,0.)))*open_;
        c += lamps(p+r*.12,r,warm*.12)*pow(max(dot(-rd,n)*.0+max(dot(n,normalize(-rd+vec3(0,.5,0))),0.),0.),sharp)*shine*4.*open_;
        c += glow;
        if (powers.y > 0.) {
            // A shaft of moonlight falls straight down the middle.
            vec4 g = gallery(p.xz); float r2 = length(g.xy);
            c += base*vec3(.5,.68,1.)*powers.y*smoothstep(1.5,.7,r2)*(.25+max(n.y,0.)*1.5)*open_*1.4;
        }
        if (powers.z > 0.) {
            // Lines of light write themselves over the stone.
            float round_ = atan(gallery(p.xz).y,gallery(p.xz).x);
            vec2 w = vec2(round_*7.,(id == 0 && n.y > .5 ? s.out_*4. : s.y*4.+s.floor_*6.)-time*.4);
            float i = floor(w.y), run = w.x*1.6+hash(i)*40.;
            float f = fract(w.y)-.5, pen = .22*sin(run*3.)*sin(run*1.3+i)+.1*sin(run*7.1);
            float ink = smoothstep(.07,.02,abs(f-pen))*smoothstep(.25,.4,cloud(vec3(run*.7,i,1.)));
            c += mix(vec3(1.,.7,.25),dye(.55+.1*i),.45)*ink*powers.z*(.7+1.3*tone(.1+.6*hash(i+.3)))*exp(-t*.12);
        }
        c = mix(c,deep,1.-exp(-pow(t*.115,1.7)));
    }
    c += halo*warm*.34;
    if (powers.y > 0.) {
        // Dust in the beam of the shaft we are in, integrated along the ray.
        vec2 o = eye.xz, v = rd.xz; float k = -dot(o,v)/max(dot(v,v),1e-4);
        k = clamp(k,0.,t); float near = length(o+v*k);
        c += vec3(.35,.5,.95)*powers.y*exp(-near*near*3.)*.16*min(1.4,t*.3)*(.7+.6*cloud(vec3((o+v*k)*5.,(eye+rd*k).y*1.5+time*.2)));
    }
    c *= 1.-.5*dot(uv-.5,uv-.5);
    color = vec4(max(c,0.),1.);
}
"""


class Library:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.s, self.age, self.pace, self.key = 0., 0., None, None
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key = frame.seed
            self.s = self.age = 0.
        step = self.ears.hear(frame)
        pace = .05 + .5 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.s += step * self.pace
        self.age += step
        return step

    def camera(self):
        """A slow spiral down the shaft. The gaze circles, tipping from the far side to the depths."""
        turn = self.s * .22 + self.key * math.tau
        eye = np.array([.42 * math.cos(turn), 900. * (1. + self.key) - self.s, .42 * math.sin(turn)])
        gaze, tip = turn + math.pi + .5 * math.sin(self.age * .07), -.62 + .42 * math.sin(self.age * .083 + 1.2)
        ahead = np.array([math.cos(gaze) * math.cos(tip), math.sin(tip), math.sin(gaze) * math.cos(tip)])
        return kit.view_basis(eye, eye + ahead)

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        # Floors repeat, so keep heights small enough for single precision.
        eye = eye - [0., 1.5 * 170 * math.floor(eye[1] / (1.5 * 170)), 0.]
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), **heard)
        self.view.render(vertices=3)

    @property
    def status(self):
        return f"{int(self.s / 1.5)} floors down"

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return Library(ctx, folder)
