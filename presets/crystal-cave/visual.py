"""A cavern crossed by crystal beams the size of tree trunks, lit by a few drifting lamps."""

import math

import numpy as np

import kit

NEAR = 26       # crystals drawn at once
BAY = 3.4       # length of cave that holds one group
GROUP = 5       # crystals in each group

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd, lamps[3];
uniform vec4 place[%d], along[%d];      // center and radius, axis and half length
uniform float tint[%d];
uniform float fire, ring_, flood;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) {
    vec3 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); vec2 e = vec2(0,1);
    return mix(mix(mix(hash3(i),hash3(i+e.yxx),f.x),mix(hash3(i+e.xyx),hash3(i+e.yyx),f.x),f.y),
               mix(mix(hash3(i+e.xxy),hash3(i+e.yxy),f.x),mix(hash3(i+e.xyy),hash3(i+1.),f.x),f.y),f.z);
}
vec2 bend(float z) { return vec2(1.1*sin(z*.13),.5*sin(z*.17+1.)); }
float cave(vec3 p) { vec2 q = p.xy-bend(p.z); q.y *= 1.15; return 3.35+.5*sin(p.z*.6+q.x*.5)-length(q)-1.3*(puff(p*.8)-.35)-.32*puff(p*2.4); }
// A six-sided prism with pointed ends. Exact, so edges stay sharp. Gives entry, exit and the entry's normal.
bool prism(vec3 o, vec3 d, vec4 c, vec4 a, out float near, out float far, out vec3 n, out vec3 back) {
    vec3 v = o-c.xyz, w = a.xyz; float b = dot(v,d), k = b*b-dot(v,v)+a.w*a.w*1.3; if (k < 0.) return false;
    vec3 u = normalize(cross(w,abs(w.y) < .8 ? vec3(0,1,0) : vec3(1,0,0))), s = cross(w,u); near = 0.; far = 1e3; n = -d; back = d;
    for (int i=0;i<6;i++) { vec3 m; float r; if (i < 3) { float x = float(i)*1.0472; m = u*cos(x)+s*sin(x); r = c.w*(1.+.16*sin(float(i)*2.+a.w*7.)); } else { float x = float(i)*2.0944+.5236; m = normalize(w*.72+(u*cos(x)+s*sin(x))*.7); r = a.w*.72; }
        float e = dot(d,m), h = dot(v,m), inv = 1./(abs(e) < 1e-5 ? 1e-5 : e), t0 = (-h-r)*inv, t1 = (-h+r)*inv; vec3 m0 = -m, m1 = m; if (t0 > t1) { float x = t0; t0 = t1; t1 = x; m0 = m; m1 = -m; }
        if (t0 > near) { near = t0; n = m0; } if (t1 < far) { far = t1; back = m1; } if (near > far) return false; }
    return far > 0. && near > .001;
}
vec3 lampColor(int i) { return i == 0 ? mix(vec3(1.,.62,.28),dye(.03),.25) : i == 1 ? mix(vec3(.45,.75,1.),dye(.55),.35) : mix(vec3(1.,.45,.6),dye(.85),.4); }
vec3 lightAt(vec3 p, vec3 n, float wrap) { vec3 s = vec3(0.); for (int i=0;i<3;i++) { vec3 l = lamps[i]-p; float r = dot(l,l); s += lampColor(i)*max((dot(n,l)/sqrt(r)+wrap)/(1.+wrap),0.)/(.5+r*.33); } return s*(1.1+4.2*knobs.w)*(1.+.35*mood.x+.8*flood); }
vec3 rock(vec3 p, vec3 rd) {
    vec2 e = vec2(.03,0.); vec3 n = normalize(vec3(cave(p+e.xyy)-cave(p-e.xyy),cave(p+e.yxy)-cave(p-e.yxy),cave(p+e.yyx)-cave(p-e.yyx))+1e-6); float rough = puff(p*5.)*.6+puff(p*13.)*.4; n = normalize(n+.35*(vec3(puff(p*9.),puff(p*9.+7.),puff(p*9.+13.))-.5));
    vec3 b = mix(vec3(.13,.085,.06),vec3(.3,.23,.18),rough); float vein = smoothstep(.55,.8,puff(p*1.3+3.)*.7+puff(p*6.)*.3); b = mix(b,vec3(.62,.58,.54),vein*.75); vec3 c = b*(lightAt(p,n,.15)+vec3(.018,.022,.035));
    // Druse: a crust of tiny crystals catching the light.
    vec3 g = p*13., i = floor(g); float h = hash3(i), spark = step(.72,h)*pow(max(dot(normalize(vec3(h,fract(h*17.),fract(h*71.))-.5),reflect(rd,n)),0.),12.); c += (lightAt(p,n,1.)*1.5+.03)*spark*(.5+2.*tone(fract(h*7.)*.9)); return c+mix(vec3(.6,.85,1.),dye(.5),.4)*vein*(.015+.3*ring_*(.5+.5*sin(p.z*3.-time*5.))+.13*echo(length(p-eye),3.6,.8));
}
float walk(vec3 o, vec3 d, float limit) { float t = 0.; for (int i=0;i<44;i++) { float h = cave(o+d*t); if (h < .012+t*.002) break; t += h*.72; if (t > limit) break; } return t; }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.05+q.x*right+q.y*up), o = eye, d = rd, c = vec3(0.), veil = vec3(1.); float gone = 0.;
    float wall = walk(o,d,30.); vec3 shaft = vec3(0.);
    for (int i=0;i<3;i++) { vec3 l = lamps[i]-eye; float m = clamp(dot(l,rd),0.,wall), r = length(l-rd*m); if (dot(l,rd) > 0. && length(l) < wall+.2) shaft += lampColor(i)*(exp(-r*24.)*3.+.05/(r*r*2.+.09)*(.5+.5*knobs.w))*(1.+.5*mood.x); }
    for (int layer=0;layer<3;layer++) {
        // The nearest crystal along the ray.
        float best = wall, end = 0.; vec3 n = vec3(0.), back = n; int id = -1;
        for (int i=0;i<%d;i++) { float a, b; vec3 m, k; if (place[i].w > .001 && prism(o,d,place[i],along[i],a,b,m,k) && a < best) { best = a; end = b; n = m; back = k; id = i; } }
        if (id < 0 || layer == 2) { vec3 p = o+d*wall; vec3 r = rock(p,d); float fog = exp(-(gone+wall)*.055); c += veil*mix(vec3(.045,.05,.065)*(1.+3.*flood),r,fog); break; }
        vec3 p = o+d*best, axis = along[id].xyz; float run = dot(p-place[id].xyz,axis), thick = min(end-best,2.5), level = tone(.04+.86*tint[id]);
        // Growth lines step along the faces.
        float lines = puff(vec3(run*9.,tint[id]*50.,1.)), scratch = puff(vec3(run*.8,dot(p,cross(axis,n))*9.,tint[id]*9.)); n = normalize(n+axis*(lines-.5)*.07+cross(axis,n)*(scratch-.5)*.07);
        float facing = max(dot(n,-d),0.), f = .05+.95*pow(1.-facing,5.); vec3 m = reflect(d,n), pale = mix(vec3(.95,.97,1.),dye(.52+.12*tint[id]),.1+.6*abs(knobs.z-.5)), fog = vec3(exp(-(gone+best)*.055));
        // Clouds and fractures inside.
        vec3 mid = p+d*thick*.5; float milk = smoothstep(.35,.8,puff(mid*1.4+tint[id]*30.)*.75+puff(mid*3.1)*.25), crack = smoothstep(.55,.9,puff(vec3(run*.7,dot(mid,cross(axis,n))*7.,tint[id]*9.)))*.3; float haze = (1.-exp(-thick*(.5+1.7*(1.-knobs.y))))*(.35+.65*milk);
        vec3 glow = pale*lightAt(mid,-d,1.6)*(haze*.75+crack*.5); vec3 spec = vec3(0.); for (int i=0;i<3;i++) { vec3 l = lamps[i]-p; float r = length(l); spec += lampColor(i)*pow(max(dot(m,l/r),0.),90.)*5./(.5+r*r*.25); glow += lampColor(i)*pow(max(dot(d,l/r),0.),6.)*.5/(.4+r*r*.3)*haze*(.4+knobs.w); }
        float wave = echo(abs(run+place[id].z-eye.z),4.,.8); vec3 heart = mix(vec3(.75,.9,1.),dye(.42+.3*tint[id]),.25+.4*fire); float core = exp(-pow(length(cross(mid-place[id].xyz,axis))/max(place[id].w,.02),2.)*1.6);
        glow += heart*core*(.02+.4*level*level+.3*wave+fire*(.75+.9*level)); glow += heart*ring_*pow(.5+.5*sin(run*11.-time*7.+tint[id]*20.),6.)*(.5+.6*level)*(.3+core);
        float rim = pow(1.-facing,2.); vec3 sheen = mix(vec3(.03,.035,.05),lightAt(p,m,.9)*.16,.8)*(f*3.+rim*.8);
        c += veil*fog*(glow+spec*(.3+f)+sheen+pale*rim*.03);
        veil *= pale*(1.-f)*(1.-haze*.72)*mix(.92,.8,milk); if (max(veil.r,max(veil.g,veil.b)) < .04) break;
        // Bend on the way through, then look for the next one.
        vec3 inside = refract(d,n,.68); if (dot(inside,inside) < .1) inside = d; vec3 leave = refract(inside,-back,1.47); if (dot(leave,leave) < .1) leave = reflect(inside,-back); d = normalize(mix(d,leave,.62)); o = p+rd*0.+normalize(inside)*thick+d*.01; gone += best+thick; wall = walk(o,d,24.);
    }
    c += shaft; for (int k=0;k<3;k++) { float z = 1.+1.1*float(k); vec3 g = (eye+rd*z)*(2.3-.4*float(k))+vec3(time*.04,-time*.03,0.), f = fract(g)-.5; float h = hash3(floor(g)+float(k)*7.); vec3 w = f-(vec3(h,fract(h*31.),fract(h*77.))-.5)*.6; float r2 = dot(w,w)-pow(dot(w,rd),2.); if (z < wall+gone) c += (lampColor(0)*.4+lampColor(1)*.3)*step(.7,h)*exp(-r2*3000./z)*smoothstep(.5,.3,length(w))*(.15+.8*tone(h*.8)); }
    c *= 1.-.5*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
""".replace("%d", str(NEAR))


def bend(z):
    """The cave's winding middle. Matches `bend` in the shader."""
    return np.array([1.1 * math.sin(z * .13), .5 * math.sin(z * .17 + 1.), z])


def group(seed, index):
    """The crystals of one stretch of cave: center, radius, axis, half length and a number of its own."""
    rng = np.random.default_rng((int(seed * (1 << 30)), index + (1 << 20)))
    out = []
    while len(out) < GROUP:
        at = bend((index + rng.random()) * BAY)
        turn, tilt = rng.uniform(0, math.tau), rng.normal(0, .3)
        axis = np.array([math.cos(turn), math.sin(turn), tilt])
        axis /= np.linalg.norm(axis)
        side = np.array([-math.sin(turn), math.cos(turn), 0.])
        # Beams cross the cave well to one side of the middle, which stays clear for the camera.
        radius = rng.uniform(.1, .38)
        off = rng.choice([-1., 1.]) * rng.uniform(.75 + radius * 1.3, 2.1)
        out.append((*(at + side * off + axis * rng.uniform(-.7, .7)), radius, *axis, rng.uniform(1.7, 3.6), rng.random()))
    return out


class CrystalCave:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.fire = self.ring = self.flood = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.groups = frame.seed, frame.seed * 200., {}
        step = self.ears.hear(frame)
        pace = .06 + .55 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.s += step * self.pace
        self.age += step
        self.fire = kit.approach(self.fire, frame.powers[0], step, .6)
        self.ring = kit.approach(self.ring, frame.powers[1], step, .5)
        self.flood = kit.approach(self.flood, frame.powers[2], step, 1.)

    def camera(self):
        s = self.s
        eye = bend(s) + [.22 * math.sin(s * .37), .16 * math.sin(s * .29 + 2.), 0.]
        look = bend(s + 3.2) - eye + [.75 * math.sin(s * .23), .4 * math.sin(s * .19), 0.]
        return kit.view_basis(eye, eye + look, (.3 * math.sin(s * .17), 1., 0.))

    def crystals(self):
        first = math.floor(self.s / BAY) - 1
        wanted = range(first, first + 5)
        self.groups = {i: self.groups.get(i) or group(self.key, i) for i in wanted}
        rows = np.array([row for i in wanted for row in self.groups[i]])
        # New ones grow into place far ahead, so none of them pops into view.
        ahead = rows[:, 2] - self.s
        rows[:, 3] *= np.clip((BAY * 3 - .8 - ahead) / 3., 0, 1)
        return rows

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        rows = np.zeros((NEAR, 9))
        found = self.crystals()[:NEAR]
        rows[:len(found)] = found
        lamps = np.array([bend(self.s + ahead) + [wide * math.sin(self.age * rate + i), tall * math.cos(self.age * rate * .8 + i), 0.]
                          for i, (ahead, wide, tall, rate) in enumerate(((2.6, .9, .7, .13), (5.6, 1.3, 1., .1), (8.6, 1.2, 1., .12)))])
        program = self.view.program
        for name, value in (("place", rows[:, :4]), ("along", rows[:, 4:8]), ("tint", rows[:, 8]), ("lamps", lamps)):
            if name in program:
                program[name].write(value.astype("f4").tobytes())
        kit.set_frame(program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd),
                      fire=self.fire, ring_=self.ring, flood=self.flood, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return CrystalCave(ctx, folder)
