"""An endless procession of stone labyrinths, each solved as you glide through it.

Every maze is carved on the CPU and stored as a texture of wall heights. Rays
step from cell to cell through that grid, so walls, rooftops, shadows and the
wet floor's reflections are all exact and cheap. The camera follows a smoothed
version of the real solution to the light at the center, then the next maze
begins. Music lights the runes and lamps. It never moves the camera.
"""

import math

import moderngl as gl
import numpy as np

import kit

CELLS = 17  # rooms per side
SIZE = 2 * CELLS + 1  # walls and rooms, one texel each
REST = 100.

FRAGMENT = kit.FRAME_GLSL + """
in vec2 uv;
uniform sampler2D maze, tones;   // maze: wall height, distance along the solution, lamp, random
uniform vec3 eye, right, up, fwd, mood;
uniform float progress, goal, fade, sink, sink_age, thread, tall, ascent;
uniform vec4 echoes;
out vec4 color;
const float SIZE = %d.;
vec4 cell(vec2 c) { return texelFetch(maze,ivec2(clamp(c,vec2(0.),vec2(SIZE-1.))),0); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
    return mix(mix(hash2(i),hash2(i+vec2(1,0)),f.x),mix(hash2(i+vec2(0,1)),hash2(i+1.),f.x),f.y);
}
float fbm(vec2 p) { return .5*noise(p)+.27*noise(p*2.1+7.)+.15*noise(p*4.3+3.)+.08*noise(p*9.1); }
bool outside(vec2 c) { return c.x<0. || c.y<0. || c.x>=SIZE || c.y>=SIZE; }
float height(vec2 c) {
    if (outside(c)) return 0.;
    float h = cell(c).r*tall;
    if (sink > 0. && h > 0.) {
        // Ability 1: walls sink in a ring that rolls outward from you.
        float d = distance(c+.5,eye.xz);
        h = mix(h,.07,sink*smoothstep(0.,2.5,sink_age*9.-d));
    }
    return h;
}
struct Hit { float t; vec3 n; vec2 cell; float h; };
Hit trace(vec3 o, vec3 d, float far, int steps) {
    Hit hit; hit.t = far; hit.n = vec3(0.); hit.cell = vec2(-1.); hit.h = 0.;
    vec3 inv = 1./(abs(d)+1e-7);
    vec2 c = floor(o.xz), s = sign(d.xz);
    vec2 next = (s*(c-o.xz)+max(s,0.))*inv.xz;
    next = vec2(s.x>0. ? (c.x+1.-o.x)*inv.x : (o.x-c.x)*inv.x, s.y>0. ? (c.y+1.-o.z)*inv.z : (o.z-c.y)*inv.z);
    float t = 0.; vec3 n = vec3(0.);
    float ground = d.y < 0. ? -o.y/d.y : 1e9;
    for (int i=0;i<steps;i++) {
        float h = height(c), leave = min(next.x,next.y);
        if (h > 0.) {
            if (t > 0. && o.y+d.y*t < h) { hit.t=t; hit.n=n; hit.cell=c; hit.h=h; return hit; }
            float top = (h-o.y)/d.y;
            if (d.y < 0. && top >= t && top <= leave) { hit.t=top; hit.n=vec3(0,1,0); hit.cell=c; hit.h=h; return hit; }
        }
        if (ground <= leave) { if (ground < far) { hit.t=ground; hit.n=vec3(0,1,0); hit.cell=c; } return hit; }
        if (leave > far) return hit;
        t = leave;
        if (next.x < next.y) { n = vec3(-s.x,0,0); c.x += s.x; next.x += inv.x; }
        else { n = vec3(0,0,-s.y); c.y += s.y; next.y += inv.z; }
        if (d.y > 0. && o.y+d.y*t > tall*2.3) return hit;
        if (outside(c) && ground > 1e8) return hit;
    }
    return hit;
}
vec3 warm() { return mix(palette(.04+knobs.z-.5),vec3(1.,.56,.2),.55); }
vec3 cool() { return mix(palette(.58+knobs.z-.5),vec3(.12,.45,1.),.4); }
vec3 heavens(vec3 d) {
    float h = max(d.y,0.);
    vec3 c = mix(cool()*.2+warm()*.05,vec3(.006,.01,.03),pow(h,.42));
    vec2 q = d.xz/(d.y+.16);
    float cloud = fbm(q*1.1+time*.012+seed*9.);
    c += cool()*.2*smoothstep(.42,.85,cloud)*smoothstep(.02,.35,h);
    vec3 m = normalize(vec3(sin(seed*40.),.52,cos(seed*40.)));
    float md = dot(d,m), r = acos(clamp(md,-1.,1.))/.13;
    if (r < 1.) {
        vec3 e = normalize(cross(m,vec3(0,1,0))), k = cross(e,m);
        vec2 s = vec2(dot(d,e),dot(d,k))/.13;
        float lit = clamp(.25+sqrt(max(0.,1.-r*r))*.55+s.x*.7,0.,1.);
        c = mix(c,mix(vec3(1.),cool(),.25)*(.5+.65*fbm(s*3.5+4.))*lit*1.25,smoothstep(1.,.97,r));
    }
    c += mix(cool(),vec3(1.),.4)*(.22*exp(-max(r-1.,0.)*2.4)+.05*exp(-max(r-1.,0.)*.5));
    vec2 sq = d.xz/(1.+d.y)*70.; vec2 id = floor(sq);
    float s = hash2(id);
    float dist = length(fract(sq)-.3-.4*vec2(hash2(id+7.),hash2(id+3.)));
    c += step(.93,s)*exp(-dist*dist*110.)*smoothstep(.05,.3,h)*(1.+.8*mood.y*sin(time*(1.+3.*s)+s*300.))*smoothstep(1.,1.1,r);
    return c;
}
float glyph(vec2 p, float id) {
    // Runes: a few strokes on a 3 by 4 lattice, chosen by hash.
    float d = 9.;
    for (int i=0;i<8;i++) {
        float a = hash(id+float(i)*1.7), b = hash(id+float(i)*3.1+.5);
        vec2 s = vec2(floor(a*3.),floor(fract(a*17.)*4.)), e = s+(b<.4 ? vec2(1,0) : b<.75 ? vec2(0,1) : vec2(1,1));
        s = (s-vec2(1.,1.5))*.3; e = (min(e,vec2(2,3))-vec2(1.,1.5))*.3;
        vec2 v = e-s;
        d = min(d,length(p-s-v*clamp(dot(p-s,v)/(dot(v,v)+1e-4),0.,1.)));
    }
    return d;
}
vec3 lamps(vec3 p, vec3 n) {
    // Floating lamps hang over some crossings; the goal is a pillar of light.
    vec3 sum = vec3(0.);
    vec2 c = floor(p.xz);
    for (int j=-1;j<=1;j++) for (int i=-1;i<=1;i++) {
        vec2 q = c+vec2(i,j);
        vec4 m = cell(q);
        if (m.b < .5 || outside(q)) continue;
        vec3 l = vec3(q.x+.5,.62*tall,q.y+.5)-p;
        float r2 = dot(l,l), edge = smoothstep(1.55,.4,max(abs(l.x),abs(l.z)));
        sum += warm()*(.25+.75*max(dot(n,l)/sqrt(r2+.001),0.))/(.12+r2*2.2)*edge*(.32+.42*mood.x);
    }
    vec3 l = vec3(SIZE*.5,.8,SIZE*.5)-p; float r2 = dot(l,l);
    return sum+mix(warm(),vec3(1.),.4)*max(.2+.8*dot(n,normalize(l)),0.)*4./(1.+r2*.7);
}
vec3 shade(vec3 p, vec3 d, Hit hit, float detail) {
    vec3 n = hit.n, moon = normalize(vec3(sin(seed*40.),.52,cos(seed*40.)));
    vec4 m = cell(hit.cell);
    bool wall = n.y < .5;
    vec2 q = wall ? vec2(n.x != 0. ? p.z : p.x,p.y) : p.xz;
    vec3 stone = mix(vec3(.36,.33,.32),cool()*.35+.14,.3);
    vec3 glow = vec3(0.);
    float rough = fbm(q*3.+m.a*30.);
    // One pixel's width on this surface. Screen derivatives would jump where cells meet.
    float px = min(.2,distance(p,eye)*1.6/resolution.y/max(abs(dot(d,hit.n)),.06));
    if (wall) {
        // Ashlar blocks with worn joints.
        vec2 b = q*vec2(3.,5.); b.x += .5*mod(floor(b.y),2.);
        vec2 f = abs(fract(b)-.5), w = px*vec2(3.,5.);
        float joint = max(smoothstep(.47-w.x,.5,f.x),smoothstep(.44-w.y,.5,f.y))*smoothstep(.7,.2,max(w.x,w.y));
        float tone = hash2(floor(b)+hit.cell*7.);
        stone *= (.55+.4*tone+.75*rough)*(1.-.65*joint);
        vec2 slope = vec2(noise(q*14.+m.a*9.)-.5,noise(q*14.+31.)-.5)*.5*detail;
        n = normalize(n+(hit.n.x != 0. ? vec3(0,slope.y,slope.x) : vec3(slope,0)));
        // A lit cornice, and one tall rune per face carrying one band of the spectrum.
        float face = hit.n.x*.31+hit.n.z*.73;
        float band = hash2(hit.cell+face);
        float level = texture(tones,vec2(band*.85,.5)).r;
        vec2 g = vec2(fract(q.x)-.5,(q.y-hit.h*.55)*1.0);
        float ink = glyph(g*1.15,band*91.+floor(q.x)*3.);
        float carve = (1.-smoothstep(.012,.022+px,ink))*smoothstep(.12,.03,px);
        float pick = step(.35,fract(band*13.7));
        float echo = 0., away = distance(p.xz,eye.xz);
        for (int i=0;i<4;i++) { float gap = away-echoes[i]*7.; echo += exp(-gap*gap*.8)*exp(-echoes[i]*.8)*smoothstep(0.,.2,echoes[i]); }
        vec3 ember = mix(cool(),warm(),step(.62,fract(band*5.3)));
        float power = (.3+1.7*level*level+.7*echo)*(.3+1.4*knobs.w);
        glow += ember*pick*(carve*2.3+.16*exp(-ink*14.))*power;
        float cornice = exp(-pow((q.y-hit.h+.05)/.011,2.))*(1.-smoothstep(.0,.06,px));
        glow += ember*cornice*(.3+.9*level+.5*echo)*(.3+1.4*knobs.w);
        stone *= 1.-.5*carve*pick;
        stone *= .45+.55*smoothstep(0.,.35,q.y);
    } else if (p.y > .02) {
        // Rooftops: slabs with an inlaid border, readable as a map from above.
        vec2 f = abs(fract(p.xz)-.5);
        stone *= .6+.8*rough;
        float edge = 1e3;
        vec2 c = hit.cell, l = fract(p.xz);
        if (height(c+vec2(1,0)) < p.y-.02) edge = min(edge,1.-l.x);
        if (height(c-vec2(1,0)) < p.y-.02) edge = min(edge,l.x);
        if (height(c+vec2(0,1)) < p.y-.02) edge = min(edge,1.-l.y);
        if (height(c-vec2(0,1)) < p.y-.02) edge = min(edge,l.y);
        float level = texture(tones,vec2(hash2(c)*.85,.5)).r;
        glow += mix(cool(),warm(),m.a)*exp(-pow((edge-.1)/.022,2.))*(.3+1.4*level)*(.3+1.4*knobs.w);
        stone *= .6+.4*smoothstep(0.,.05,edge);
    } else {
        vec2 f = abs(fract(p.xz*2.)-.5), w = vec2(px*2.);
        float joint = max(smoothstep(.475-w.x,.5,f.x),smoothstep(.475-w.y,.5,f.y))*smoothstep(.6,.2,max(w.x,w.y));
        stone *= (.35+.6*rough)*(1.-.6*joint);
        // Ability 3: a golden thread runs along the way out.
        if (m.g > 0. && thread > 0.) {
            vec2 l = fract(p.xz)-.5; float d2 = 9.;
            for (int i=0;i<4;i++) {
                vec2 o = i==0 ? vec2(1,0) : i==1 ? vec2(-1,0) : i==2 ? vec2(0,1) : vec2(0,-1);
                if (cell(hit.cell+o).g > 0.) d2 = min(d2,length(l-o*clamp(dot(l,o),0.,.5)));
            }
            float ahead = m.g-progress, run = smoothstep(0.,2.,power_age.z*22.-ahead)*step(-1.5,ahead);
            float bead = .55+.45*cos(TAU*(m.g*.5-time*.9)+dot(l,vec2(2.)));
            glow += vec3(1.,.72,.24)*(exp(-d2*d2*500.)*3.+.35*exp(-d2*9.))*run*thread*bead;
        }
        // Spilled light around the goal.
        float r = length(p.xz-SIZE*.5);
        glow += warm()*exp(-pow((r-.5-.22*sin(time*.4))*7.,2.))*1.2;
    }
    float shade_ = 0.;
    if (dot(n,moon) > 0. && detail > .5) {
        Hit s = trace(p+hit.n*.004,moon,12.,18);
        shade_ = s.n == vec3(0.) ? 1. : 0.;
    }
    float open_ = wall ? .3+.7*smoothstep(0.,1.2,p.y/max(hit.h,.1)) : p.y > .02 ? 1. : .4;
    vec3 c = stone*(cool()*.75+.16)*open_*(.6+.4*n.y)+stone*mix(vec3(1.),cool(),.3)*1.6*max(dot(n,moon),0.)*shade_;
    return c+stone*lamps(p,n)*2.6+glow;
}
vec3 mist(vec3 c, float t, vec3 d) {
    float f = 1.-exp(-pow(t*mix(.105,.02,ascent),1.4));
    vec3 toward = normalize(vec3(SIZE*.5,.6,SIZE*.5)-eye);
    return mix(c,cool()*.13+warm()*.3*pow(max(dot(d,toward),0.),7.)*(.35+.4*mood.x),f);
}
float beam(vec3 o, vec3 d, float far) {
    // The goal's column of light, integrated through the ray.
    vec2 q = o.xz-SIZE*.5, v = d.xz;
    float a = max(dot(v,v),1e-5), t = clamp(-dot(q,v)/a,0.,far);
    float r = length(q+v*t), y = o.y+d.y*t;
    return (exp(-r*r*26.)+.16*exp(-r*2.6))*smoothstep(-.1,.2,y)*exp(-max(y,0.)*.13)*step(t,far-.001);
}
vec3 orbs(vec3 o, vec3 d, float far) {
    vec3 sum = vec3(0.);
    vec2 c = floor(o.xz), s = sign(d.xz); vec3 inv = 1./(abs(d)+1e-7);
    vec2 next = vec2(s.x>0. ? (c.x+1.-o.x)*inv.x : (o.x-c.x)*inv.x, s.y>0. ? (c.y+1.-o.z)*inv.z : (o.z-c.y)*inv.z);
    for (int i=0;i<22;i++) {
        if (!outside(c) && cell(c).b > .5) {
            vec3 l = vec3(c.x+.5,.62*tall+.03*sin(time*.8+c.x*3.+c.y),c.y+.5)-o;
            float t = dot(l,d); 
            if (t > 0. && t < far) { float r = length(l-d*t); sum += warm()*(exp(-r*r*1500.)*5.+.022/(r*r*60.+.09))*exp(-t*mix(.13,.02,ascent)); }
        }
        float leave = min(next.x,next.y); if (leave > far) break;
        if (next.x < next.y) { c.x += s.x; next.x += inv.x; } else { c.y += s.y; next.y += inv.z; }
    }
    return sum*(.7+.8*mood.x);
}
void main() {
    vec2 p = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.);
    vec3 d = normalize(fwd*1.25+p.x*right+p.y*up);
    const float FAR = 60.;
    Hit hit = trace(eye,d,FAR,76);
    vec3 c;
    if (hit.n == vec3(0.)) {
        c = heavens(d);
        if (d.y < .0) c = mist(c,40.,d);
    } else {
        vec3 q = eye+d*hit.t;
        c = shade(q,d,hit,1.);
        if (hit.n.y > .5 && q.y < .02) {
            // Shallow water stands on the paving.
            float wet = smoothstep(.36,.62,fbm(q.xz*.9+seed*30.));
            vec2 ripple = vec2(noise(q.xz*9.+time*.35),noise(q.xz*9.+40.-time*.3))-.5;
            vec3 n = normalize(vec3(ripple.x*.035,1.,ripple.y*.035)), r = reflect(d,n);
            Hit back = trace(q+vec3(0,.002,0),r,24.,30);
            vec3 image = back.n == vec3(0.) ? heavens(r) : mist(shade(q+r*back.t,r,back,0.),back.t,r);
            image += orbs(q,r,back.t)+mix(warm(),vec3(1.),.35)*beam(q,r,back.t)*.9;
            float fresnel = .05+.95*pow(1.-max(-d.y,0.),4.);
            c = mix(c*(1.-.45*wet),image,wet*fresnel*.92+.05*fresnel);
        }
        c = mist(c,hit.t,d);
    }
    c += orbs(eye,d,hit.t);
    c += mix(warm(),vec3(1.),.35)*beam(eye,d,hit.t)*(1.1+.8*mood.x);
    // Arriving: the light at the center takes over the view.
    c += mix(warm(),vec3(1.),.55)*goal*goal*(gentle ? .7 : 1.6);
    c *= 1.-.28*dot(uv-.5,uv-.5)*2.;
    color = vec4(max(c*fade,0.),1.);
}
""" % SIZE

EASE = kit.FRAME_GLSL + """
in vec2 uv;
uniform sampler2D before;
uniform float follow;
out vec4 color;
void main() {
    float level = 0.;
    for (int i=-2;i<=2;i++) level += spectrum(clamp(uv.x+float(i)*.012,0.,1.))/5.;
    color = vec4(mix(texture(before,uv).r,level,follow));
}
"""


def carve(random, cells=CELLS):
    """A perfect maze with long halls. Returns the open grid and the solution from edge to center."""
    size = 2 * cells + 1
    open_ = np.zeros((size, size), bool)
    start = (0, int(random.integers(cells)))
    stack, came = [start], {start: None}
    heading = {start: (1, 0)}
    open_[1, 2 * start[1] + 1] = True
    while stack:
        # Mostly continue the newest hall; now and then branch from an older room.
        index = -1 if random.random() < .9 else int(random.integers(len(stack)))
        x, y = stack[index]
        ways = [(a, b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))
                if 0 <= x + a < cells and 0 <= y + b < cells and (x + a, y + b) not in came]
        if not ways:
            stack.pop(index)
            continue
        ahead = heading[(x, y)]
        a, b = ahead if ahead in ways and random.random() < .5 else ways[int(random.integers(len(ways)))]
        room = (x + a, y + b)
        came[room], heading[room] = (x, y), (a, b)
        open_[2 * x + 1 + a, 2 * y + 1 + b] = open_[2 * room[0] + 1, 2 * room[1] + 1] = True
        stack.append(room)
    path, room = [], (cells // 2, cells // 2)
    while room is not None:
        path.append((2 * room[0] + 1, 2 * room[1] + 1))
        back = came[room]
        if back is not None:
            path.append((room[0] + back[0] + 1, room[1] + back[1] + 1))
        room = back
    return open_, path[::-1]


def smooth(path, sigma):
    """Round the corners of a polyline sampled ten times per cell."""
    points = np.asarray(path, "f8") + .5
    s = np.linspace(0, len(points) - 1, (len(points) - 1) * 10 + 1)
    fine = np.column_stack([np.interp(s, np.arange(len(points)), points[:, k]) for k in (0, 1)])
    reach = int(sigma * 40)
    weights = np.exp(-.5 * (np.arange(-reach, reach + 1) / (sigma * 10)) ** 2)
    weights /= weights.sum()
    padded = np.concatenate((2 * fine[:1] - fine[reach:0:-1] if len(fine) > reach else np.repeat(fine[:1], reach, 0), fine,
                             np.repeat(fine[-1:], reach, 0)))
    return np.column_stack([np.convolve(padded[:, k], weights, "valid") for k in (0, 1)])


class Labyrinth:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.last = self.key = None
        self.mood = [0., 0., 0.]
        self.echoes, self.next_echo, self.kick = [REST] * 4, 0, 0.
        self.level = 0
        try:
            self.view = self.gl.screen(FRAGMENT)
            self.ease = self.gl.screen(EASE)
            self.tones = [self.gl.surface((128, 1), "f2", 1) for _ in range(2)]
            self.maze = self.gl.keep(ctx.texture((SIZE, SIZE), 4, dtype="f4"))
            self.maze.filter = gl.NEAREST, gl.NEAREST
        except BaseException:
            self.release()
            raise

    def _build(self, seed):
        random = np.random.default_rng([int(seed * (1 << 30)), self.level])
        for _ in range(60):  # keep a solution long enough to enjoy
            open_, path = carve(random)
            if 60 <= len(path) <= 190:
                break
        cells = np.zeros((SIZE, SIZE, 4), "f4")
        noise = random.random((SIZE, SIZE))
        cells[..., 0] = np.where(open_, 0., 1. + .22 * noise + .55 * (noise > .93))
        cells[..., 3] = random.random((SIZE, SIZE))
        for i, (x, y) in enumerate(path):
            cells[x, y, 1] = i + 1
        rooms = np.zeros((SIZE, SIZE), bool)
        rooms[1::2, 1::2] = True
        doors = sum(np.roll(open_, shift, axis) for shift, axis in ((1, 0), (-1, 0), (1, 1), (-1, 1)))
        cells[..., 2] = rooms & open_ & ((doors == 1) | (random.random((SIZE, SIZE)) > .72))
        middle = SIZE // 2
        cells[middle, middle, 2] = 0
        # Texture rows are z, columns are x.
        self.maze.write(cells.transpose(1, 0, 2).astype("f4").tobytes())
        self.path = smooth(path, .42)
        self.gaze = smooth(path, 1.5)
        steps = np.linalg.norm(np.diff(self.path, axis=0), axis=1)
        self.length = np.concatenate(([0.], np.cumsum(steps)))
        self.s, self.pace, self.lift, self.fade = 0., None, 0., 0. if self.level else 1.

    def _at(self, line, s):
        return np.array([np.interp(s, self.length, line[:, k]) for k in (0, 1)])

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.level = frame.seed, 0
            self._build(frame.seed)
        step = 0. if self.last is None else max(0., min(.1, frame.time - self.last))
        self.last = frame.time
        heard = (max(frame.sub, .7 * frame.bands[0]), max(frame.hat, frame.bands[2]), frame.melody)
        for i, value in enumerate(heard):
            self.mood[i] += (value - self.mood[i]) * (1. - math.exp(-step * (3. if value > self.mood[i] else 1.1)))
        self.echoes = [min(REST, age + step) for age in self.echoes]
        if frame.kick > .35 and self.kick <= .35 and min(self.echoes) > .42:
            self.echoes[self.next_echo] = 0.
            self.next_echo = (self.next_echo + 1) % 4
        self.kick = frame.kick
        pace = .25 + 1.1 * frame.knobs[0]
        self.pace = pace if self.pace is None else self.pace + (pace - self.pace) * (1. - math.exp(-step / .9))
        self.lift += (frame.powers[1] - self.lift) * (1. - math.exp(-step / .8))
        self.s = min(self.length[-1], self.s + step * self.pace)
        left = self.length[-1] - self.s
        self.arrival = max(0., min(1., 1. - (left - .15) / 1.6))
        self.fade = min(1., self.fade + step / 1.4)
        if left < .1:
            self.level += 1
            self._build(frame.seed)
            self.arrival = 0.
        return step

    def camera(self):
        """Glide along the solved path; look where a calmer, more smoothed path leads."""
        at = self._at(self.path, self.s)
        ahead, behind = (self._at(self.gaze, min(self.length[-1], max(0., self.s + d))) for d in (1.5, -.6))
        way = ahead - behind
        if np.linalg.norm(way) < .3:
            way = self.path[-1] - at + 1e-3 * (self.path[-1] - self.path[-30])
        way = way / max(np.linalg.norm(way), 1e-6)
        rise = self.lift * self.lift * (3 - 2 * self.lift)
        eye = np.array([at[0], .5 + 8.5 * rise, at[1]])
        eye[[0, 2]] -= way * 4. * rise
        fwd = np.array([way[0], .04 - 1.15 * rise, way[1]])
        fwd /= np.linalg.norm(fwd)
        right = np.cross(fwd, (0., 1., 0.))
        right /= np.linalg.norm(right)
        return eye, right, np.cross(right, fwd), fwd

    def draw(self, frame, target, history, audio):
        step = self._travel(frame)
        eye, right, up, fwd = self.camera()
        audio.use(0)
        self.tones.reverse()
        self.tones[0].use()
        self.tones[1].color_attachments[0].use(1)
        kit.set_frame(self.ease.program, frame, before=1, follow=1. - math.exp(-step * 3.5))
        self.ease.render(vertices=3)
        target.use()
        self.tones[0].color_attachments[0].use(1)
        self.maze.use(2)
        kit.set_frame(self.view.program, frame, tones=1, maze=2, eye=tuple(eye), right=tuple(right), up=tuple(up),
                      fwd=tuple(fwd), mood=tuple(self.mood), echoes=tuple(self.echoes), goal=self.arrival, fade=self.fade,
                      progress=self.s * (len(self.path) // 10) / self.length[-1] + 1, sink=frame.powers[0],
                      sink_age=frame.power_age[0], thread=frame.powers[2], tall=.75 + 1.1 * frame.knobs[1], ascent=self.lift)
        self.view.render(vertices=3)

    @property
    def status(self):
        return f"Maze {self.level + 1}, {100 * self.s / self.length[-1]:.0f}% solved" if self.key is not None else None

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return Labyrinth(ctx, folder)
