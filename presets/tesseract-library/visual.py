"""One small home library, repeated forever in every direction, with a different moment in each room.

Time is laid out as if it were space. The room's edges and shelves stretch into
endless bars along all three axes, and strings run from each moment to the next.
The camera floats through the gaps between them, weightless.
"""

import math

import numpy as np

import kit

CELL = 4.       # distance from one room to the next
LANE = np.array([.5, 0., .5])   # lanes run between rooms, level with their shelves
BEND = 1.1      # how far from a crossing the camera starts to turn

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd, base;     // base counts the cells left behind, so `eye` stays small
uniform float moment;
out vec4 color;
const float P = 4., EDGE = 1.31, B = 1.23;  // cell, center of the bars, half the size of a room
const float IN = .86;                       // the same half size in a room's own units
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec2 p) { vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
    return mix(mix(hash3(vec3(i,1.)),hash3(vec3(i+vec2(1,0),1.)),f.x),mix(hash3(vec3(i+vec2(0,1),1.)),hash3(vec3(i+1.,1.)),f.x),f.y); }

// ---- What each room holds -------------------------------------------------
struct Moment { float day, lamp, who, tall; vec3 sky; };
// A room's place in time. Neighbors along each axis are a few hours apart.
Moment when(vec3 cell) {
    Moment m; float h = hash3(cell+7.), age = moment+dot(cell,vec3(.083,.139,.061))+h*.35;
    float sun = sin(age*TAU);
    m.day = smoothstep(-.25,.45,sun); m.lamp = 1.-smoothstep(-.1,.5,sun);
    vec3 dusk = mix(vec3(1.,.42,.13),dye(.04),.2), noon = mix(vec3(1.,.86,.62),dye(.03),.2), night = mix(vec3(.08,.14,.32),dye(.62)*.3,.25);
    m.sky = mix(night,mix(dusk,noon,smoothstep(.1,.8,sun)),m.day);
    // People come and go.
    float slot = floor(age*2.), part = fract(age*2.), seat = hash3(cell+slot*3.1);
    m.who = step(.3,seat)*smoothstep(0.,.12,part)*smoothstep(1.,.88,part);
    m.tall = fract(seat*13.) < .5 ? .7 : 1.;
    return m;
}
vec3 glowOf(Moment m, vec3 cell) {
    float note = tone(.04+.8*hash3(cell+2.));
    return (m.sky*m.day*.8+mix(vec3(1.,.6,.24),dye(.03),.2)*m.lamp*(.35+1.3*note))*(.3+1.4*knobs.w);
}
vec2 cube(vec3 o, vec3 d, vec3 c, vec3 h, out vec3 n) {
    vec3 k = 1./d, a = (c-o)*k, b = abs(k)*h, lo = a-b, hi = a+b;
    float near = max(lo.x,max(lo.y,lo.z)), far = min(hi.x,min(hi.y,hi.z));
    n = -sign(d)*step(lo.yzx,lo.xyz)*step(lo.zxy,lo.xyz);
    return near > far || far < 0. ? vec2(1e3) : vec2(near,far);
}
float ovoid(vec3 o, vec3 d, vec3 c, vec3 r) {
    o = (o-c)/r; d /= r; float a = dot(d,d), b = dot(o,d), k = b*b-a*(dot(o,o)-1.);
    return k < 0. ? 1e3 : (-b-sqrt(k))/a;
}
vec3 spine(vec2 p, float where_) {
    vec2 i = floor(p*vec2(17.,5.8)); float h = hash3(vec3(i,where_));
    return (h < .3 ? vec3(.36,.09,.05) : h < .5 ? vec3(.1,.16,.13) : h < .72 ? vec3(.13,.14,.25) : h < .88 ? vec3(.45,.33,.16) : vec3(.55,.5,.4))*(.6+.6*fract(h*37.));
}
// Look into a room along a ray that enters it at q.
vec3 room(vec3 q, vec3 d, vec3 cell, float far) {
    Moment m = when(cell); float power = .3+1.4*knobs.w, note = tone(.04+.8*hash3(cell+2.));
    vec3 away = (sign(d)*IN-q)/d; float t = min(away.x,min(away.y,away.z)); vec3 n = -sign(d)*vec3(t == away.x,t == away.y,t == away.z);
    vec3 p = q+d*t, base_, glow = vec3(0.), k;
    if (n.y > .5) {
        float plank = floor(p.z*9.); base_ = vec3(.34,.19,.09)*(.65+.5*hash3(vec3(plank,floor(p.x*1.6+hash3(vec3(plank))*3.),1.)));
        base_ *= .75+.25*smoothstep(0.,.06,abs(fract(p.z*9.)-.5)*2.-.0);
        float rug = length((p.xz-vec2(-.08,-.1))/vec2(.5,.38)); if (rug < 1.) base_ = mix(vec3(.4,.1,.07),vec3(.55,.42,.24),step(.5,fract(rug*4.)));
    } else if (n.y < -.5) base_ = vec3(.5,.45,.38);
    else if (n.x < -.5) {
        // The window wall.
        base_ = vec3(.46,.4,.31)*(.92+.08*step(.5,fract(p.z*9.)));
        vec2 w = vec2(p.z,p.y-.18); if (abs(w.x) < .4 && abs(w.y) < .4) base_ = vec3(.6,.55,.46);
        if (abs(w.x) < .34 && abs(w.y) < .34 && min(abs(w.x),abs(w.y)) > .014) {
            base_ = vec3(0.); glow = m.sky*(1.5+.6*smoothstep(-.3,.3,w.y))*(.5+.6*power);
            glow *= .75+.5*puff(w*7.+moment*20.);
            glow = mix(glow*.35,glow,smoothstep(-.17,-.13,w.y+.04*sin(w.x*13.)));
        }
        float fold = .5+.5*sin(p.z*70.); if (abs(abs(p.z)-.42) < .11 && p.y > -.5 && p.y < .62) { base_ = vec3(.62,.52,.38)*(.55+.45*fold); glow = m.sky*.22*fold*power*m.day; }
    } else if (n.z < -.5) {
        // A door, and pictures on the wall.
        base_ = vec3(.44,.38,.3); vec2 w = p.xy-vec2(.3,-.2);
        if (abs(w.x) < .26 && abs(w.y) < .66) { base_ = vec3(.42,.28,.16)*(abs(abs(w.x)-.12) < .012 || abs(abs(w.y)-.3) < .015 ? .5 : 1.); }
        w = p.xy-vec2(-.4,.22); if (abs(w.x) < .19 && abs(w.y) < .14) base_ = abs(w.x) < .16 && abs(w.y) < .11 ? spine(w*.4,cell.x+cell.z)*1.3 : vec3(.2,.12,.06);
    } else {
        // Shelves, seen from the front at last.
        vec2 w = n.x > .5 ? p.zy : p.xy; float row = fract(w.y*5.8);
        base_ = spine(w,n.x)*(.4+.6*smoothstep(0.,.25,fract(w.x*17.))); if (row > .82) base_ *= .12; if (row < .09) base_ = vec3(.27,.16,.08);
        base_ += vec3(.5,.34,.12)*step(abs(row-.6),.035)*.5;
    }
    float s; vec3 kn;
    // Bed, desk, lamp, and whoever is there.
    vec2 b = cube(q,d,vec3(.4,-.68,-.5),vec3(.42,.17,.3),k); if (b.x > 0. && b.x < t) { t = b.x; n = k; p = q+d*t; base_ = p.y > -.6 ? mix(vec3(.62,.55,.44),vec3(.25,.33,.42),step(p.x,.55)*(.7+.3*step(.5,fract(p.x*9.)))) : vec3(.27,.16,.09); }
    b = cube(q,d,vec3(.6,-.47,-.5),vec3(.13,.05,.22),k); if (b.x > 0. && b.x < t) { t = b.x; n = k; p = q+d*t; base_ = vec3(.75,.7,.6); }
    b = cube(q,d,vec3(-.52,-.36,.5),vec3(.32,.03,.24),k); if (b.x > 0. && b.x < t) { t = b.x; n = k; p = q+d*t; base_ = vec3(.4,.24,.12); }
    b = cube(q,d,vec3(-.52,-.62,.5),vec3(.28,.24,.2),k); if (b.x > 0. && b.x < t) { t = b.x; n = k; p = q+d*t; base_ = vec3(.22,.13,.07); }
    vec3 bulb = vec3(-.62,-.12,.52);
    s = ovoid(q,d,bulb,vec3(.13,.1,.13)); if (s > 0. && s < t) { t = s; p = q+d*s; n = normalize(p-bulb); base_ = vec3(.6,.5,.36); glow = mix(vec3(1.,.62,.26),dye(.03),.2)*m.lamp*(.7+1.9*note)*power; }
    s = ovoid(q,d,bulb-vec3(0,.14,0),vec3(.035,.09,.035)); if (s > 0. && s < t) { t = s; p = q+d*s; n = normalize(p-bulb+vec3(0,.14,0)); base_ = vec3(.5,.34,.14); glow = vec3(0.); }
    s = ovoid(q,d,vec3(-.3,-.24,.6),vec3(.09)); if (s > 0. && s < t) { t = s; p = q+d*s; n = normalize(p-vec3(-.3,-.24,.6)); glow = vec3(0.); base_ = mix(vec3(.12,.27,.36),vec3(.4,.38,.2),step(.55,puff(n.xy*3.+n.z*2.))); }
    float shade = 1.;
    if (m.who > .01) {
        // Standing at the shelves, or by the window looking out.
        float h = m.tall; vec3 feet = fract(m.who*7.+hash3(cell+1.)*5.) < .5 ? vec3(-.42,-.86,-.25) : vec3(.42,-.86,.12);
        vec3 c = feet+vec3(0,.44*h,0); float hit = ovoid(q,d,c+vec3(0,.12*h,0),vec3(.13,.29,.1)*h);
        hit = min(hit,ovoid(q,d,c+vec3(0,.29*h,0),vec3(.165,.085,.09)*h));
        hit = min(hit,ovoid(q,d,c+vec3(0,-.2*h,0),vec3(.1,.27,.09)*h));
        float head = ovoid(q,d,c+vec3(0,.505*h,0),vec3(.07,.095,.08)*(.4+.6*h)); hit = min(hit,head);
        if (hit > 0. && hit < t && hash3(floor((q+d*hit)*260.)) < m.who) { t = hit; p = q+d*t; n = normalize(p-c-vec3(0,.12,0)); base_ = head == hit ? vec3(.42,.27,.17) : mix(vec3(.3,.2,.12),vec3(.17,.22,.3),step(p.y,c.y-.02)); }
    }
    vec3 sun = normalize(vec3(1.,.62,.12)), pane = vec3(IN,.18,0.)-p, lampTo = bulb-p;
    // A patch of sunlight falls through the window.
    vec3 through = p+sun*(IN-p.x)/sun.x; vec2 w = vec2(through.z,through.y-.18);
    float beam = smoothstep(.35,.32,max(abs(w.x),abs(w.y)))*step(.02,min(abs(w.x),abs(w.y)))*max(dot(n,sun),0.);
    vec3 lit = m.sky*(beam*3.*m.day+max(dot(n,normalize(pane)),0.)*.5/(.35+dot(pane,pane))+.13);
    lit += mix(vec3(1.,.58,.24),dye(.03),.15)*m.lamp*(.35+1.5*note)*(.12+max(dot(n,normalize(lampTo)),0.)/(.1+dot(lampTo,lampTo)*2.4));
    return base_*lit*power*3.2+glow*1.3;
}

// ---- The lattice -----------------------------------------------------------
int what;       // 0 bar, 1 rail, 2 room, 3 string
vec3 seen;      // cell-local position of the last sample
float reach;    // distance already traveled, for string thickness
bool quiet = false;  // leave the strings out
float rod(vec2 p, vec2 c, float h) { vec2 d = abs(p-c)-h; return length(max(d,0.))+min(max(d.x,d.y),0.); }
// Strings run between rooms along one axis: `a` along it, `p` across.
float strings(float a, vec2 p, vec2 cell, float from) {
    if (abs(a) < B || reach > 15.) return 9.;
    vec2 i = clamp(floor(p/.4),-3.,2.), home = (i+.5)*.4; float h = hash3(vec3(i+cell*7.,from));
    vec2 off = abs(p-home);
    // The middle rows stay empty where the camera flies.
    bool lane = from != 2. && abs(from == 1. ? home.x : home.y) < .3;
    if (lane || h > .05+.4*knobs.y+.4*powers.x) return max(.1,max(max(off.x,off.y)-.27,.33-max(off.x,off.y)));
    float end = sin((abs(a)-B)/(P*.5-B)*1.5708);
    float play = (.004+.035*powers.x)*(.3+tone(h/.9))*end;
    vec2 c = home+(vec2(h,fract(h*91.))-.5)*.1+play*vec2(sin(a*5.-time*(5.+4.*h)),cos(a*4.+time*(4.+5.*h)));
    return length(p-c)-max(.0022,reach*.0007);
}
float map(vec3 p) {
    vec3 cell = floor(p/P+.5), q = p-cell*P, a = abs(q); seen = q;
    // Bars: the twelve edges of the room, drawn out through time.
    float bar = min(rod(a.yz,vec2(EDGE),.085),min(rod(a.xz,vec2(EDGE),.085),rod(a.xy,vec2(EDGE),.085)));
    // Rails: its shelves, drawn out too.
    vec2 y = vec2(abs(a.y-.47),0.);
    float rail = min(rod(vec2(y.x,a.z),vec2(0.,EDGE),.022),rod(vec2(y.x,a.x),vec2(0.,EDGE),.022));
    rail = min(rail,min(rod(vec2(a.x,q.z),vec2(EDGE,0.),.02),rod(vec2(a.z,q.x),vec2(EDGE,0.),.02)));
    vec3 b = a-B; float box = length(max(b,0.))+min(max(b.x,max(b.y,b.z)),0.);
    vec3 id = cell+base;
    float line = quiet ? 9. : min(strings(q.x,q.yz,id.yz,1.),min(strings(q.y,q.xz,id.xz,2.),strings(q.z,q.xy,id.xy,3.)));
    float d = bar; what = 0;
    if (rail < d) { d = rail; what = 1; }
    if (box < d) { d = box; what = 2; }
    if (line < d) { d = line; what = 3; }
    return d;
}
vec3 haze(vec3 d) { return mix(vec3(.26,.13,.05),dye(.05)*.14,.15)*(.75+.35*mood.x)*(.8+.3*sin(d.x*3.)*sin(d.y*3.+1.)*sin(d.z*3.+2.)); }
// Whether a shelf seen from behind has a gap at (u,v), and what the back of the book looks like.
bool gap(vec2 f, vec3 key, float fine, out vec3 back, out float rim) {
    float row = floor((f.y+IN)/.287), y = fract((f.y+IN)/.287), x = f.x*13.+hash3(vec3(row,key.xy))*7., i = floor(x), h = hash3(vec3(i,row,key.z+key.x*3.+key.y*5.));
    float missing = hash3(vec3(floor(x/3.),row,key.y+key.z*7.+key.x)), top = .6+.3*fract(h*17.);
    rim = 0.; back = mix(vec3(.62,.52,.36),spine(vec2(i,row),h)*1.2,step(.55,fract(h*5.)))*(.55+.6*fract(h*29.));
    back *= .55+.45*smoothstep(0.,.18,fract(x))*smoothstep(1.,.82,fract(x));
    back *= .82+.18*sin(fract(x)*70.+h*40.)*fine;
    if (y < .07) { back = vec3(.24,.14,.07); return false; }
    if (missing > .5-.16*powers.z || y > top || fract(x) > .965) return true;
    rim = smoothstep(.09,.0,top-y)+smoothstep(.86,.96,fract(x));
    return false;
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.);
    vec3 rd = normalize(fwd*1.1+q.x*right+q.y*up), o = eye, c = vec3(0.), halo = vec3(0.);
    float t = 0., past = 0., veil = 1., d = 0.; vec3 count = base; bool open_ = false;
    float power = .3+1.4*knobs.w;
    for (int pass=0;pass<2;pass++) {
        bool hit = false; t = 0.;
        for (int i=0;i<96;i++) {
            reach = past+t; d = map(o+rd*t);
            if (d < .0011*(1.+reach)) { hit = true; break; }
            if (what == 3) halo += mix(vec3(1.,.66,.34),dye(.03),.2)*exp(-d*40.)*min(d,.1)*exp(-reach*.11);
            t += d*.94;
            if (past+t > 36.) break;
        }
        float all = past+t; vec3 p = o+rd*t, cell = floor(p/P+.5), s = p-cell*P, id = cell+count, a = abs(s);
        float fog = exp(-pow(all*.062,1.45));
        vec3 here = haze(rd);
        if (hit) {
            int kind = what; float e = .0012*(1.+all*.4);
            vec3 n = a.x > a.y && a.x > a.z ? vec3(sign(s.x),0,0) : a.y > a.z ? vec3(0,sign(s.y),0) : vec3(0,0,sign(s.z));
            Moment m = when(id); vec3 spill = glowOf(m,id); float wave = echo(all,4.,.7), near = exp(-max(max(a.x,max(a.y,a.z))-B,0.)*1.6);
            if (kind == 2) {
                vec2 f = (abs(n.x) > .5 ? s.zy : s.xy)*IN/B; vec3 back = vec3(.2); float rim = 0.; bool hole;
                if (abs(n.y) > .5) {
                    // The ceiling is open to anyone above. Light leaks between the floorboards below.
                    hole = n.y > 0.; float crack = smoothstep(.93,.98,abs(fract(s.z*6.)-.5)*2.);
                    back = vec3(.34,.2,.1)*(.6+.6*hash3(vec3(floor(s.z*6.),id.xy))); rim = crack*2.;
                } else hole = gap(f,id+n*.37,exp(-all*.5),back,rim);
                if (hole) {
                    if (pass == 0 && powers.y > hash3(id+3.)*.8+.12) {
                        // The room holds the whole lattice, and that lattice holds this room.
                        c += here*(1.-fog)*veil; veil *= fog; o = s*(P*.5/B)*.998; count = id*3.+11.; past = all; open_ = true; continue;
                    }
                    here = room(s*IN/B*.9999,rd,id,all);
                } else {
                    float facing = max(dot(n,-rd),0.);
                    here = back*(.1+.34*facing*mix(vec3(1.,.72,.45),dye(.04),.15)+.2*wave)+spill*rim*.5;
                }
            } else if (kind == 3) {
                float h = hash3(floor(s*3.4)+id); float level = tone(.05+.8*h);
                here = mix(vec3(1.,.82,.62),dye(.05+.5*step(.75,h)),.2)*(.12+.55*level+1.5*wave+1.8*powers.x*(.6+.4*sin(dot(s,vec3(9.))-time*8.)))*(.4+.8*power);
            } else {
                // Moments smear into streaks along the bars: books, light and shadow, stretched.
                quiet = true;
                vec3 g = normalize(vec3(map(p+vec3(e,0,0))-map(p-vec3(e,0,0)),map(p+vec3(0,e,0))-map(p-vec3(0,e,0)),map(p+vec3(0,0,e))-map(p-vec3(0,0,e)))+1e-7);
                vec3 off = abs(a-EDGE); int axis = kind == 0 ? (off.x > .09 ? 0 : off.y > .09 ? 1 : 2) : (min(a.x,a.z) < .03 && abs(a.y-.47) > .024 ? 1 : abs(a.z-EDGE) < .03 ? 0 : 2);
                float run = axis == 0 ? p.x : axis == 1 ? p.y : p.z; vec2 cross_ = axis == 0 ? s.yz : axis == 1 ? s.xz : s.xy;
                float across = cross_.x+cross_.y;
                float lane = floor(across*62.), h = hash3(vec3(lane,float(axis),2.)), mark = puff(vec2(run*(1.1+3.*h)+lane*7.,lane));
                float fine = exp(-all*.12);
                vec3 wood = mix(vec3(.13,.075,.035),spine(vec2(lane,1.),h)*vec3(.42,.48,.5),.5)*(.45+.9*mark);
                float key = .35+.65*max(dot(g,normalize(vec3(.3,.8,.4))),0.);
                here = wood*key*(.5+.25*max(dot(g,-rd),0.));
                // Light from the nearest room falls on the bars and dies away between rooms.
                here += wood*spill*near*4.5;
                float thread = smoothstep(.8,.92,h)*smoothstep(.4,.8,mark), level = tone(.05+.8*fract(h*7.));
                here += mix(vec3(1.,.66,.36),dye(.04+.5*step(.7,fract(h*5.))),.3)*thread*(.08+.6*level+1.3*wave)*power*mix(.4,1.,fine);
                here += vec3(1.,.8,.55)*pow(1.-max(dot(g,-rd),0.),4.)*.12;
            }
        }
        if (open_) here *= mix(vec3(1.),vec3(.85,.95,1.25),.6);
        here = mix(haze(rd),here,hit ? fog : 0.);
        c += here*veil;
        break;
    }
    c += halo*(.16+.5*mood.y+1.3*powers.x)*power;
    // Dust hangs in the light.
    for (int k=0;k<3;k++) {
        float z = 1.1+.9*float(k); vec3 w = eye+base*0.+rd*z; vec3 g = w*(2.6-.4*float(k))+vec3(time*.03,-time*.05,time*.02), f = fract(g)-.5; float h = hash3(floor(g)+float(k)*9.);
        vec3 off = f-(vec3(h,fract(h*31.),fract(h*77.))-.5)*.6; float r2 = dot(off,off)-pow(dot(off,rd),2.);
        c += vec3(1.,.75,.45)*step(.7,h)*exp(-r2*3800./z)*smoothstep(.5,.3,length(off))*(.12+.7*tone(h*.8));
    }
    c *= 1.-.5*dot(uv-.5,uv-.5);
    color = vec4(max(c,0.),1.);
}
"""


class Tesseract:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.moment = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
        except BaseException:
            self.release()
            raise

    def _begin(self, seed):
        self.rng = np.random.default_rng(int(seed * (1 << 30)))
        self.crossing = self.rng.integers(-40, 40, 3)
        self.heading = np.array([0, 0, 1])
        self.points = [(self.crossing + LANE) * CELL]
        self.length = [0.]
        self.s, self.turns = 0., 0
        self.look, self.up = np.array([0., 0., 1.]), np.array([0., 1., 0.])

    def _extend(self):
        """Add the next leg of a walk along the open lanes, rounding the corner into it."""
        ahead = int(self.rng.integers(1, 4))
        after = self.crossing + self.heading * ahead
        sides = [axis * sign for axis in np.eye(3, dtype=int) if not axis @ self.heading for sign in (-1, 1)]
        level = [side for side in sides if not side[1]]
        turn = sides[self.rng.integers(len(sides))] if self.rng.random() < .3 else level[self.rng.integers(len(level))]
        corner = (after + LANE) * CELL
        a, b = corner - self.heading * BEND, corner + turn * BEND
        u = np.linspace(0, 1, 33)[1:, None]
        curve = (1 - u) ** 2 * a + 2 * u * (1 - u) * corner + u * u * b
        for point in (a, *curve):
            self.length.append(self.length[-1] + float(np.linalg.norm(point - self.points[-1])))
            self.points.append(point)
        self.crossing, self.heading = after, turn
        self.turns += 1

    def _at(self, s):
        while self.length[-1] < s:
            self._extend()
        # Forget what lies far behind.
        while len(self.length) > 90 and self.length[60] < self.s - 2.:
            del self.length[:50], self.points[:50]
        points = np.array(self.points)
        return np.array([np.interp(s, self.length, points[:, k]) for k in range(3)])

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key = frame.seed
            self._begin(frame.seed)
            self.moment = frame.seed * 5.
        step = self.ears.hear(frame)
        pace = .08 + .75 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.s += step * self.pace
        self.moment += step * (.012 + .22 * frame.powers[2])
        # Look where the path leads, and carry "up" along so weightless turns never snap.
        want = self._at(self.s + 2.6) - self._at(self.s)
        want /= np.linalg.norm(want)
        # Let the gaze drift from the shelves on one side to those on the other.
        side = np.cross(want, self.up)
        want = want + .8 * math.sin(self.s * .21 + 1.) * side + .22 * math.sin(self.s * .13) * self.up
        self.look = kit.approach(self.look, want / np.linalg.norm(want), step, 1.6)
        self.look /= np.linalg.norm(self.look)
        # Right the view slowly whenever the rooms' own "up" is in reach.
        level = np.array([0., 1., 0.]) * (1. if self.up[1] > -.2 else -1.)
        up = kit.approach(self.up, level, step * (1. - self.look[1] ** 2) ** 2, 4.)
        up = up - (up @ self.look) * self.look
        up /= np.linalg.norm(up)
        self.up = up
        return step

    def camera(self):
        eye = self._at(self.s)
        return kit.view_basis(eye, eye + self.look, self.up)

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        base = np.floor(eye / CELL)
        kit.set_frame(self.view.program, frame, eye=tuple(eye - base * CELL), base=tuple(base), right=tuple(right), up=tuple(up),
                      fwd=tuple(fwd), moment=self.moment, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return Tesseract(ctx, folder)
