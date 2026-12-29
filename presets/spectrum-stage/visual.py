"""A concert stage: your own 3D model inside a ring of 96 spectrum towers, with lights, haze and a crowd.

Replace model.obj with any Wavefront OBJ to put your own logo or model on stage.
"""

import math
from pathlib import Path

import moderngl as gl
import numpy as np

import kit

BARS, LAMPS, SPARKS, PAPER = 96, 12, 5200, 3600

COMMON = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
uniform vec3 eye;
uniform float s_, laser, blaze, paper;
uniform sampler3D fog;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
const float DECK = -1.;
// The twelve moving lights on the truss: where each hangs, where it points, and its colour.
vec3 lampAt(float i) { float a = (i+.5)/12.*TAU; return vec3(3.7*cos(a),2.72,3.7*sin(a)); }
vec3 lampTo(float i) { float a = (i+.5)/12.*TAU, w = .5*sin(s_*.23+i*2.1), k = .42+.4*sin(s_*.17+i*1.3); return normalize(vec3(-cos(a+w)*k,-1.,-sin(a+w)*k)); }
vec3 lampInk(float i) { return mix(dye(.55+.22*sin(i*1.7)),vec3(1.,.9,.78),.22)*(.3+1.25*tone(fract(i*.381)*.85)+.25*mood.x); }
// The picture on the big curved screen: slow waves of colour, and the spectrum as a skyline.
vec3 show(float a, float y) {
    float x = abs(a)/1.9, level = tone(clamp(x,0.,1.)*.9), h = .12+level*1.15, wave = 0.; for (int i=0;i<4;i++) { float f = float(i); wave += exp(-abs(y-.72-.2*sin(a*(1.3+f*.6)+s_*(.21+.07*f)+f*2.)-.07*f)*(15.+5.*f)); }
    vec3 c = dye(.62+.16*a)*(.045+.32*pow(puff(vec3(a*2.4+s_*.05,y*2.4,s_*.06)),2.)); c += dye(.5+.1*y)*wave*(.32+.5*mood.x); c += mix(dye(.58),dye(.92),clamp(y/1.2,0.,1.))*smoothstep(.03,-.03,y-h)*(.18+.6*level)*step(.25,fract(a*22.)); c += dye(.1)*echo(length(vec2(a*.9,y-.7)),.9,5.)*.55; return c;
}
// Everything a polished surface on the stage would see.
vec3 hall(vec3 d) { float a = atan(d.x,-d.z), y = d.y; vec3 c = vec3(.008,.009,.014); c += show(a,(y+.05)*1.6)*smoothstep(-.1,.0,y)*smoothstep(.75,.6,y)*smoothstep(2.1,1.8,abs(a))*1.5; float seg = fract(a/TAU*12.)-.5; c += lampInk(floor(a/TAU*12.))*exp(-pow((y-.62)*9.,2.)-seg*seg*60.)*3.2; c += dye(.5+.35*abs(a)/3.1416)*exp(-pow((y+.28)*4.5,2.))*(.12+1.1*tone(abs(a)/3.1416*.9)); c += vec3(1.,.95,.9)*smoothstep(.93,.97,y)*1.6; return c; }
"""
SOLID_VERTEX = COMMON + """
in vec3 position, normal;
in float slot;
uniform mat4 vp, model;
uniform int kind;           // 0 towers, 1 the model, 2 the truss
uniform bool mirror;
out vec3 at, facing, inner;
out float level, hue;
void main() {
    vec3 p = position, n = normal;
    level = hue = 0.;
    if (kind == 0) {
        float x = slot/96., a = x*TAU, h = 0.;
        hue = abs(2.*x-1.);
        level = tone(hue*.92+.02);
        h = .1+level*(.8+2.2*knobs.x);
        inner = vec3(position.x,(position.y*.5+.5)*h,h);
        p = vec3(position.x*.052,(position.y*.5+.5)*h,position.z*.062);
        mat2 turn = mat2(cos(a),sin(a),-sin(a),cos(a));
        p.xz = turn*(p.xz+vec2(2.4,0.));
        n.xz = turn*n.xz;
        p.y += DECK;
    } else {
        inner = p;
        if (kind == 1) { p = (model*vec4(p,1.)).xyz; n = mat3(model)*n; }
    }
    at = p;
    facing = n;
    if (mirror) p.y = 2.*DECK-p.y;
    gl_Position = vp*vec4(p,1.);
}
"""
SOLID = COMMON + """
in vec3 at, facing, inner;
in float level, hue;
uniform int kind;
out vec4 color;
void main() {
    vec3 n = normalize(facing), v = normalize(eye-at), r = reflect(-v,n), c;
    if (dot(n,v) < 0. && kind == 1) { n = -n; r = reflect(-v,n); }
    float fres = pow(1.-clamp(dot(n,v),0.,1.),5.);
    vec3 light = vec3(0.);
    for (int i=0;i<12;i++) { float f = float(i); vec3 o = lampAt(f), d = at-o; float q = dot(normalize(d),lampTo(f)); light += lampInk(f)*smoothstep(.955,.99,q)*max(dot(n,-normalize(d)),0.); }
    if (kind == 0) {
        // Smoked glass over stacked light cells. The top cell burns brightest.
        float row = inner.y/.075, cell = smoothstep(.06,.16,fract(row))*smoothstep(.94,.84,fract(row))*smoothstep(1.,.8,abs(inner.x)), top = smoothstep(1.6,.4,inner.z/.075-row), near = smoothstep(16.,7.,distance(eye,at));
        vec3 ink = mix(dye(.5+.35*hue),dye(.92),clamp(inner.y/2.6,0.,1.));
        c = hall(r)*(.06+.7*fres)+ink*mix(.55,cell,near)*(.28+1.15*level+top*1.3)+light*.05;
        if (n.y > .5) c = ink*(.4+1.4*level);
    } else if (kind == 1) {
        // Polished metal, with fine scratches that catch the lamps.
        float grit = puff(inner*31.)*.6+puff(inner*67.)*.4; vec3 metal = mix(vec3(1.,.8,.52),mix(vec3(.93,.95,1.),dye(.12),.35),smoothstep(-.4,.5,inner.y));
        vec3 r2 = normalize(r+(vec3(grit,puff(inner*41.+5.),puff(inner*41.+9.))-.5)*.09);
        c = metal*hall(r2)*(1.15+.3*mood.x)+hall(r)*fres*.8+metal*light*.42+metal*.012;
        for (int i=0;i<12;i+=2) { vec3 l = normalize(lampAt(float(i))-at); c += metal*lampInk(float(i))*pow(max(dot(r2,l),0.),120.)*3.; }
        c += metal*vec3(1.,.55,.2)*blaze*.35*max(-n.y+.4,0.);
    } else c = vec3(.09,.095,.105)*(light*.5+.10+.5*show(atan(at.x,-at.z),.6)*max(-n.z,0.))+hall(r)*(.12+.5*fres);
    if (kind == 2 && abs(inner.y-2.72) < .13 && length(at.xz) < 3.99) { float a = atan(at.z,at.x)/TAU*12., i = floor(a); if (n.y < -.5 && abs(fract(a)-.5) < .07) c += lampInk(mod(i+12.,12.))*5.; }
    color = vec4(c,1.);
}
"""
ROOM = COMMON + """
in vec2 uv;
uniform vec3 right, up, fwd;
uniform float zoom;
uniform sampler2D glass;    // the stage seen upside down in its own floor
out vec4 color;
vec3 wall(vec3 o, vec3 d) {
    vec3 c = vec3(.004,.0045,.008); float A = dot(d.xz,d.xz), B = dot(o.xz,d.xz), C = dot(o.xz,o.xz)-72., t = (-B+sqrt(max(B*B-A*C,0.)))/A; vec3 p = o+d*t; float a = atan(p.x,-p.z), y = (p.y+.7)/2.9;
    if (abs(a) < 1.75 && y > 0. && y < 1.45) { vec2 g = vec2(a*8.485,p.y)*15., id = floor(g)+.5, f = fract(g)-.5; float dot_ = smoothstep(.5,.2,length(f)); vec3 s = show(id.x/15./8.485,(id.y/15.+.7)/2.9); vec2 seam = abs(fract(vec2(a*8.485,p.y+.7)/1.45)-.5); c = s*(.35+1.35*dot_)*1.35*(1.-.5*smoothstep(.492,.498,max(seam.x,seam.y))); } else { c += vec3(.02,.021,.026)*puff(vec3(a*9.,p.y*1.3,1.))*smoothstep(4.5,0.,p.y)+show(clamp(a,-1.4,1.4),.6)*.05*exp(-max(abs(a)-1.75,0.)*2.); } return c;
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*zoom+q.x*right+q.y*up), c = wall(eye,rd); float t = rd.y < 0. ? (DECK-eye.y)/rd.y : 1e3; vec3 p = eye+rd*t; float r = length(p.xz);
    if (r < 3.15) {
        // Black lacquer: scuffed, a little wavy, and wet with light.
        float scuff = puff(vec3(p.xz*3.,1.))*.5+puff(vec3(p.xz*11.,4.))*.5; vec2 off = (vec2(puff(vec3(p.xz*5.,7.)),puff(vec3(p.xz*5.,9.)))-.5)*.012; vec3 s = vec3(0.); for (int i=0;i<5;i++) { float f = float(i)-2.; s += texture(glass,uv+off+vec2(.0011*f,-.0035*abs(f))*(1.+2.*scuff)).rgb*.2; } vec4 seen = texture(glass,uv+off); if (seen.a < .5) { vec3 m = vec3(rd.x,-rd.y,rd.z); s += wall(p,m)*(1.-seen.a); }
        float f = .16+.84*pow(1.-max(-rd.y,0.),4.); c = s*f*(.75+.5*scuff)+vec3(.006); for (int i=0;i<12;i++) { float k = float(i); vec3 o = lampAt(k), d = lampTo(k), h = o+d*(DECK-o.y)/d.y; vec2 v = p.xz-h.xz; c += lampInk(k)*(exp(-dot(v,v)*5.5)*.2+smoothstep(.5,.4,length(v))*.05)*(.7+.6*scuff); }
        float rim = min(abs(r-2.78),abs(r-2.02)); c += dye(.52)*(exp(-rim*95.)*1.1+exp(-rim*9.)*.06)*(.35+.9*mood.x); c += dye(.5)*echo(r,1.5,3.)*.12; vec2 tile = abs(fract(p.xz*.8)-.5); c *= 1.-.35*smoothstep(.492,.498,max(tile.x,tile.y));
    } else {
        // The riser's edge, then the dark floor in front.
        float A = dot(rd.xz,rd.xz), B = dot(eye.xz,rd.xz), D = B*B-A*(dot(eye.xz,eye.xz)-9.92), k = D > 0. ? (-B-sqrt(D))/A : -1.; vec3 h = eye+rd*k; if (k > 0. && h.y < DECK && h.y > -1.55) { float a = atan(h.z,h.x)/TAU*96.; c = vec3(.012)+dye(.5+.35*abs(a)/48.)*(exp(-abs(h.y+1.05)*60.)*1.5+.35*smoothstep(.3,.2,abs(fract(a)-.5))*smoothstep(.06,.04,abs(h.y+1.3)))*(.3+1.*tone(abs(a)/48.*.9)); } else if (t < 900.) { t = (-1.55-eye.y)/rd.y; p = eye+rd*t; if (length(p.xz) < 8.4) c = vec3(.006,.006,.009)+dye(.5)*.05*exp(-max(length(p.xz)-3.15,0.)*1.1)+wall(p,vec3(rd.x,-rd.y,rd.z))*.05; }
    }
    color = vec4(c,1.);
}
"""
AIR = COMMON + """
in vec2 uv;
uniform vec3 right, up, fwd;
uniform float zoom, side;
out vec4 color;
// How near a ray passes to a line of light, and how far along the line.
vec3 pass_(vec3 d, vec3 o, vec3 w) { vec3 v = o-eye; float b = dot(d,w), h = (b*dot(d,v)-dot(w,v))/max(.002,1.-b*b), t = dot(d,v)+h*b; return vec3(length(d*t-v-w*h),h,t); }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 d = normalize(fwd*zoom+q.x*right+q.y*up), c = vec3(0.);
    float smoke = .45+1.1*puff(vec3(d.xy*7.+vec2(s_*.05,-s_*.02),s_*.04))*puff(vec3(d.xy*17.-vec2(s_*.07,0.),s_*.05+3.))*2.;
    for (int i=0;i<12;i++) { float f = float(i); vec3 o = lampAt(f), w = lampTo(f), n = pass_(d,o,w); float len = (DECK-o.y)/w.y; if (n.y < 0. || n.y > len || n.z < 0.) continue; float wide = .035+.115*n.y; c += lampInk(f)*pow(smoothstep(1.,.0,n.x/wide),1.4)*(.42/(.32+n.y*.5))*smoke*smoothstep(len,len-.3,n.y); }
    for (int i=0;i<12;i++) { float f = float(i); vec3 v = lampAt(f)-eye; float a = length(cross(d,v)); c += lampInk(f)*(exp(-a*22.)*.55+exp(-a*5.)*.03)*smoothstep(.75,.97,dot(normalize(eye-lampAt(f)),lampTo(f))*.5+.75); }
    if (laser > .003) for (int i=0;i<18;i++) { float f = float(i), g = f < 9. ? -1. : 1., k = mod(f,9.)-4.; vec3 o = vec3(3.9*g,2.4,-3.2), w = normalize(vec3(-g*(.55+.12*k*sin(s_*.31+g)),-.12+.13*k*cos(s_*.23)+.06*sin(s_*.4),1.)); vec3 n = pass_(d,o,w); if (n.y < 0. || n.z < 0.) continue; float px = .0016*n.z; c += mix(vec3(.1,1.,.45),dye(.35+.3*step(0.,g)),.45)*laser*(px/(n.x+px*.45))*smoothstep(.05,.0,n.x)*(.5+1.1*smoke)*(.35+.7*tone(abs(k)/5.)); }
    c += dye(.6)*.011*smoke*(1.+mood.x)*exp(-abs(q.y)*1.2)+vec3(1.,.5,.18)*blaze*.05*exp(-dot(q,q)*.7);
    // The crowd: rows of heads and raised hands against the light.
    float solid = 0.; vec3 rim = vec3(0.); for (int k=0;k<4;k++) {
        float f = float(k), size = .062+.034*f*f*.42+.012*f, x = (q.x+side*(.35+.2*f))/(size*2.7)+f*3.7, id = floor(x), y0 = -.63-.105*f; vec2 v = vec2((fract(x)-.5)*2.7,0.); float h = hash(id*7.3+f*31.), h2 = hash(id*3.1+f*17.); float bob = .1*sin(s_*(1.1+.5*h)+h*20.)*(.3+mood.x); v.x -= (h-.5)*.7; v.y = (q.y-y0)/size-(h2-.5)*1.1-bob; float head = length(v*vec2(1.12,.95))-.5, body = max(length(vec2(v.x,max(v.y+1.7,-9.)))-1.12,v.y+.45); body = min(body,max(abs(v.x)-.24,abs(v.y+.55)-.3)); float s = min(head,body);
        if (h2 > .52) { float g = h > .5 ? 1. : -1.; vec2 a = vec2(g*.85,-.9), b = vec2(g*(.75+.35*sin(s_*.9+h*30.)),-.05+.75*h); vec2 u = v-a, w = b-a; float e = clamp(dot(u,w)/dot(w,w),0.,1.); s = min(s,length(u-w*e)-.17+.05*e); s = min(s,length(v-b)-.17); } if (h < .1 && f > .5) { vec2 u = v-vec2(.7,1.35); s = min(s,max(abs(u.x)-.11,abs(u.y)-.2)); rim += show(.3,.7)*.5*smoothstep(.02,-.02,max(abs(u.x)-.085,abs(u.y)-.17)); }
        float px = 1.6/(resolution.y*size), in_ = smoothstep(px,-px,s); vec3 edge = (dye(.55)*.5+vec3(.5))*(.3+.6*mood.x+.6*blaze)*smoothstep(-.13,.0,s)*smoothstep(-.5,.6,v.y)*(1.-.22*f); c = mix(c,vec3(.002,.002,.004)*(4.-f)+edge*.35,in_); solid = max(solid,in_);
    } c += rim;
    color = vec4(max(c,0.),solid);
}
"""
BITS_VERTEX = COMMON + """
uniform mat4 vp;
uniform bool fire;
out vec3 tint;
out float turn_;
void main() {
    float i = float(gl_VertexID), a = hash(i*1.37), b = hash(i*2.91+4.), c = hash(i*.73+9.), e = hash(i*4.17+2.); vec3 p; float size;
    turn_ = a*TAU+time*(1.+3.*b);
    if (fire) {
        // Ten fountains around the rim throw white-hot sparks that cool as they fall.
        float jet = floor(a*10.), w = (jet+.5)/10.*TAU, life = fract(time*(.62+.2*b)+c), t = life*1.45, speed = (4.3+1.1*e)*(.55+.45*blaze); vec2 o = 2.95*vec2(cos(w),sin(w)), v = (vec2(b,fract(e*7.))-.5)*.95; p = vec3(o.x+v.x*t,DECK+speed*t-4.9*t*t*.72,o.y+v.y*t); if (p.y < DECK) p.y = DECK+.02; tint = mix(vec3(1.,.86,.58),vec3(1.,.32,.06),smoothstep(.15,.9,life))*blaze*(1.-life)*1.5*(.6+.6*e); size = .05;
    } else {
        float t = time*(.2+.12*b)+c*7., y = fract(t); p = vec3((a-.5)*9.+.35*sin(time*(.7+b)+c*20.),3.6-5.2*y,(e-.5)*8.+.35*cos(time*(.6+c)+b*20.)); float flip = abs(sin(turn_*1.3)); tint = mix(dye(floor(c*5.)/5.),vec3(1.,.8,.35),step(.7,b))*(.12+.95*pow(flip,3.))*(.5+.7*mood.x+.5)*smoothstep(0.,.1,paper-b*.6); size = .038;
    }
    gl_Position = vp*vec4(p,1.); gl_PointSize = clamp(size*resolution.y/gl_Position.w,1.,resolution.y*.02); if (gl_Position.w < 1.6) gl_Position = vec4(2.,2.,2.,1.);
}
"""
BITS = """#version 330 core
in vec3 tint;
in float turn_;
uniform bool fire;
out vec4 color;
void main() {
    vec2 v = gl_PointCoord*2.-1.; if (fire) { color = vec4(tint*exp(-dot(v,v)*3.),0.); return; }
    float c = cos(turn_), s = sin(turn_); v = vec2(c*v.x-s*v.y,s*v.x+c*v.y); if (abs(v.x) > .72 || abs(v.y) > .72*abs(sin(turn_*1.3))+.06) discard; color = vec4(tint,1.);
}
"""


def truss():
    """The lighting ring: four chords, the lattice between them, lamp housings, four legs and four cables."""
    parts, box = [], kit.box()

    def strut(a, b, thick):
        a, b = np.asarray(a, "f8"), np.asarray(b, "f8")
        axis = b - a
        length = np.linalg.norm(axis)
        axis /= length
        other = np.cross(axis, (0., 1., 0.) if abs(axis[1]) < .9 else (1., 0., 0.))
        other /= np.linalg.norm(other)
        basis = np.column_stack((other, axis, np.cross(other, axis)))
        points = box[:, :3] * (thick, length / 2, thick) @ basis.T + (a + b) / 2
        parts.append(np.column_stack((points, box[:, 3:] @ basis.T)))

    def at(i, r, y):
        a = i / 48 * math.tau
        return r * math.cos(a), y, r * math.sin(a)

    for i in range(48):
        for r in (3.58, 3.82):
            for y in (2.84, 3.08):
                strut(at(i, r, y), at(i + 1, r, y), .016)
        strut(at(i, 3.58, 2.84), at(i + 1, 3.58, 3.08), .009)
        strut(at(i, 3.82, 3.08), at(i + 1, 3.82, 2.84), .009)
        strut(at(i, 3.58, 2.84), at(i, 3.82, 2.84), .009)
        strut(at(i, 3.58, 3.08), at(i, 3.82, 3.08), .009)
    for i in range(LAMPS):
        x, _, z = at((i + .5) * 4, 3.7, 0.)
        strut((x, 2.62, z), (x, 2.84, z), .075)
    for i in range(4):
        # Only behind the stage. Cables carry the front, so nothing blocks the view.
        angle = math.pi * (1.08 + .28 * i)
        x, z = 4.35 * math.cos(angle), 4.35 * math.sin(angle)
        for dx in (-.09, .09):
            for dz in (-.09, .09):
                strut((x + dx, -1.55, z + dz), (x + dx, 3.3, z + dz), .014)
        for k in range(16):
            y, g = -1.5 + .3 * k, .09 * (-1) ** k
            strut((x - g, y, z - .09), (x + g, y + .3, z - .09), .008)
            strut((x - g, y, z + .09), (x + g, y + .3, z + .09), .008)
        strut((x, 3.0, z), (x * .87, 3.0, z * .87), .02)
        x, _, z = at(4 + i * 5, 3.7, 0.)
        strut((x, 3.08, z), (x, 7., z), .006)
    return np.vstack(parts).astype("f4")


class SpectrumStage:
    def __init__(self, ctx, folder):
        self.ctx = ctx
        self.gl = kit.Resources(ctx)
        self.key = self.glass = self.size = None
        self.age = self.sway_ = self.laser = self.blaze = self.paper = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.fog = kit.noise_volume(self.gl)
            self.room, self.air = self.gl.screen(ROOM), self.gl.screen(AIR)
            self.solid = self.gl.program(SOLID_VERTEX, SOLID)
            self.bits = self.gl.program(BITS_VERTEX, BITS)
            self.loose = self.gl.keep(ctx.vertex_array(self.bits, []))
            slots = self.gl.keep(ctx.buffer(np.arange(BARS, dtype="f4").tobytes()))
            self.bars = self.gl.keep(ctx.vertex_array(
                self.solid, [(self.mesh(kit.box()), "3f 3f", "position", "normal"), (slots, "1f /i", "slot")]))
            # Loaded from beside this file, so a swapped model needs no other change.
            self.model, self.frame_ = (self.gl.keep(ctx.vertex_array(
                self.solid, [(self.mesh(points), "3f 3f", "position", "normal")]))
                for points in (kit.load_obj(Path(__file__).with_name("model.obj")), truss()))
        except BaseException:
            self.release()
            raise

    def mesh(self, points):
        return self.gl.keep(self.ctx.buffer(points.astype("f4").tobytes()))

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.age, self.sway_ = frame.seed, frame.seed * 90., frame.seed * 40.
        step = self.ears.hear(frame)
        self.laser = kit.approach(self.laser, frame.powers[0], step, .7)
        self.blaze = kit.approach(self.blaze, frame.powers[1], step, .8)
        self.paper = kit.approach(self.paper, frame.powers[2], step, 1.6)
        self.sway_ += step * (.03 + .11 * frame.knobs[1])
        self.age += step

    def camera(self):
        """A crane in front of the stage, swinging slowly from side to side over the crowd."""
        a, s = .72 * math.sin(self.sway_), self.age
        reach = 7.3 + .7 * math.sin(self.sway_ * .73 + 1.)
        eye = np.array([reach * math.sin(a), .62 + .5 * math.sin(self.sway_ * .61), reach * math.cos(a)])
        return kit.view_basis(eye, (0., .42 + .08 * math.sin(s * .05), 0.), (.015 * math.sin(s * .043), 1., 0.))

    def _mirror(self, size):
        if self.size != size:
            self._drop()
            self.size = size
            picture = self.ctx.texture(size, 4, dtype="f2")
            picture.repeat_x = picture.repeat_y = False
            self.glass = self.ctx.framebuffer([picture], self.ctx.depth_renderbuffer(size))
        return self.glass

    def _drop(self):
        if self.glass is not None:
            for part in (self.glass.color_attachments[0], self.glass.depth_attachment, self.glass):
                part.release()
            self.glass = self.size = None

    def draw(self, frame, target, history, audio):
        ctx, (width, height) = self.ctx, frame.size
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        lens = 46.
        vp = kit.perspective(lens, width / height) @ kit.look_at(eye, eye + fwd, up)
        shared = dict(heard, eye=tuple(eye), s_=self.age, fog=2, laser=self.laser, blaze=self.blaze, paper=self.paper)
        view = dict(shared, right=tuple(right), up=tuple(up), fwd=tuple(fwd), zoom=1. / math.tan(math.radians(lens / 2)))
        spin = kit.rotation_nd(3, {(0, 2): self.age * .21, (1, 2): .35 * math.sin(self.age * .13)})
        model = np.eye(4)
        model[:3, :3] = spin * (.62 + .75 * frame.knobs[3]) * (1. + .035 * self.ears.mood[0])
        model[1, 3] = .42 + .06 * math.sin(self.age * .4)
        self.fog.use(2)
        self.solid["vp"].write(kit.gl_matrix(vp))
        self.solid["model"].write(kit.gl_matrix(model))
        glass = self._mirror((max(1, width // 2), max(1, height // 2)))
        glass.use()
        glass.clear(0., 0., 0., 0.)
        ctx.enable(gl.DEPTH_TEST)
        self._solids(frame, shared, True)
        ctx.disable(gl.DEPTH_TEST)
        target.use()
        target.clear()
        glass.color_attachments[0].use(3)
        kit.set_frame(self.room.program, frame, glass=3, **view)
        self.room.render(vertices=3)
        ctx.enable(gl.DEPTH_TEST | gl.PROGRAM_POINT_SIZE)
        self._solids(frame, shared, False)
        self.bits["vp"].write(kit.gl_matrix(vp))
        ctx.enable(gl.BLEND)
        ctx.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA
        for fire, amount, count in ((False, self.paper, PAPER), (True, self.blaze, SPARKS)):
            if amount > .004:
                kit.set_frame(self.bits, frame, fire=fire, **shared)
                self.loose.render(gl.POINTS, vertices=count)
        ctx.disable(gl.DEPTH_TEST | gl.PROGRAM_POINT_SIZE)
        kit.set_frame(self.air.program, frame, side=math.sin(math.atan2(eye[0], eye[2])), **view)
        self.air.render(vertices=3)
        ctx.disable(gl.BLEND)

    def _solids(self, frame, shared, mirror):
        for kind, shape, count in ((0, self.bars, BARS), (1, self.model, 1), (2, self.frame_, 1)):
            kit.set_frame(self.solid, frame, kind=kind, mirror=mirror, **shared)
            shape.render(instances=count)

    def release(self):
        self._drop()
        self.gl.release()


def create(ctx, folder):
    return SpectrumStage(ctx, folder)
