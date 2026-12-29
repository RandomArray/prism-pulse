"""Soap bubbles the size of worlds drift through a nebula, each with something alive inside.

Every film is colored by real interference: light reflected from its two faces
cancels at wavelengths set by its thickness, which thins toward the top as the
liquid drains and swirls.
"""

import math

import numpy as np

import kit

COUNT = 16

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform vec4 bubbles[COUNT];        // center and radius
uniform float swirl;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5+seed*.7); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) {
    vec3 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); vec2 o = vec2(0,1);
    return mix(mix(mix(hash3(i),hash3(i+o.yxx),f.x),mix(hash3(i+o.xyx),hash3(i+o.yyx),f.x),f.y),
               mix(mix(hash3(i+o.xxy),hash3(i+o.yxy),f.x),mix(hash3(i+o.xyy),hash3(i+1.),f.x),f.y),f.z);
}
float puffs(vec3 p) { float s = 0., a = .5; for (int i=0;i<4;i++) { s += a*puff(p); p = p.yzx*2.03+5.1; a *= .5; } return s; }
vec3 stars(vec3 d) {
    vec3 cell = floor(d*110.), f = fract(d*110.)-.5; float h = hash3(cell);
    return step(.988,h)*exp(-dot(f,f)*22.)*mix(vec3(.7,.82,1.),vec3(1.,.8,.6),fract(h*917.))*(.4+2.*fract(h*331.));
}
vec3 space(vec3 d, bool rich) {
    vec3 c = dye(.64)*.018;
    float a = rich ? puffs(d*2.2+3.) : puff(d*2.2+3.)*.6+.2, b = rich ? puffs(d*3.1+a*1.6+9.) : a;
    c += dye(.58)*pow(a,2.6)*.62+dye(.9)*pow(b,3.4)*.95+dye(.08)*pow(max(a*b*1.9-.28,0.),1.5)*.8;
    c *= .85+.35*mood.x;
    // Two lamps, so bubbles have highlights to show off.
    c += vec3(1.,.95,.88)*pow(max(dot(d,normalize(vec3(.5,.7,-.55))),0.),420.)*7.;
    c += dye(.12)*pow(max(dot(d,normalize(vec3(-.7,-.2,-.5))),0.),50.)*.7;
    return rich ? c+stars(d) : c;
}
// Reflection from a film as thick as `nm`, for red, green and blue light.
vec3 film(float nm, float facing) {
    float inside = sqrt(1.-(1.-facing*facing)/(1.33*1.33));
    vec3 phase = 6.2831853*2.*1.33*nm*inside/vec3(640.,540.,450.);
    return .5-.5*cos(phase);
}
vec2 ball(vec3 o, vec3 d, vec4 s) {
    vec3 v = o-s.xyz; float b = dot(v,d), c = b*b-dot(v,v)+s.w*s.w;
    if (c < 0.) return vec2(-1.);
    c = sqrt(c); return vec2(-b-c,-b+c);
}
// What lives in a bubble, seen along a ray through it. Returns light, and how much it hides.
vec4 inner(int id, vec3 o, vec3 d, vec4 s) {
    vec3 p = (o-s.xyz)/s.w; float kind = float(id%4), who = hash(float(id)*7.1), note = tone(.04+.8*who);
    float glow = (.25+1.5*knobs.w)*(1.+2.*powers.z)*(.55+1.3*note);
    float t = -dot(p,d); vec3 q = p+d*t; float miss = length(q);
    vec3 n = normalize(vec3(sin(who*20.)*.6,1.,cos(who*31.)*.6));
    vec4 r = vec4(0.);
    if (kind < 1.) {
        // A spiral galaxy.
        float k = -dot(p,n)/dot(d,n); vec3 h = p+d*k; float R = length(h);
        if (R < .8) {
            vec3 u = normalize(cross(n,vec3(0,0,1))), v = cross(n,u);
            float a = atan(dot(h,v),dot(h,u)), arm = .5+.5*cos(2.*a+7.*log(R+.05)-time*.35);
            float dust = puff(vec3(dot(h,u),dot(h,v),0.)*13.+who*40.);
            float disk = exp(-R*4.2)*smoothstep(.8,.5,R);
            r.rgb = mix(dye(.56+who),vec3(1.,.8,.55),exp(-R*9.))*disk*(.35+2.4*pow(arm,2.)*(.5+dust))*glow*1.5;
            float speck = hash3(floor(vec3(dot(h,u),dot(h,v),who)*46.)); r.rgb += step(.93,speck)*disk*pow(arm,2.)*1.8*glow;
        }
        r.rgb += vec3(1.,.82,.6)*exp(-miss*miss*70.)*1.2*glow;
    } else if (kind < 2.) {
        // A ringed planet.
        float b = miss*miss, R = .36;
        float k = -dot(p,n)/dot(d,n); vec3 h = p+d*k; float ring = length(h), front = 1e3;
        vec3 sun = normalize(vec3(.5,.7,-.55));
        if (b < R*R) {
            front = t-sqrt(R*R-b); vec3 w = (p+d*front)/R; float lat = dot(w,n);
            float bands = .5+.5*sin(lat*17.+puffs(w*3.+time*.05)*5.);
            vec3 skin = mix(dye(.05+who),dye(.3+who),bands)*.75+.1; float lit = max(dot(w,sun),0.);
            r = vec4(skin*(.05+1.15*lit)+dye(.55)*pow(1.-max(dot(w,-d),0.),3.)*.8*glow,1.);
        }
        if (ring > .46 && ring < .8 && k < front) {
            float lane = .35+.65*puff(vec3(ring*46.,who*9.,0.)); float a = lane*.75*smoothstep(.46,.49,ring)*smoothstep(.8,.77,ring)*step(.03,abs(ring-.66));
            vec3 c = mix(vec3(.9,.78,.6),dye(.1+who),.4)*(.4+.75*note*glow);
            r = vec4(mix(r.rgb,c,a),max(r.a,a));
        }
    } else if (kind < 3.) {
        // A small sun with licking flames.
        float a = atan(dot(q,right),dot(q,up)), fire = puffs(vec3(cos(a)*2.,sin(a)*2.,miss*4.-time*.55)+who*20.);
        float edge = miss-.24;
        vec3 hot = mix(dye(.03+who*.3),vec3(1.,.75,.35),.5);
        r.rgb = hot*(exp(-max(edge,0.)*(16.-12.*fire))*(.5+fire))*glow*.9;
        if (edge < 0.) { vec3 w = p+d*(t-sqrt(.0576-miss*miss)); float cells = puffs(w*17.+time*.15); r = vec4(mix(hot,vec3(1.,.95,.8),cells)*(.6+cells)*(.7+.6*glow),1.); }
    } else {
        // A drifting tangle of light, like a jellyfish of threads.
        for (int i=0;i<9;i++) {
            float k = t+(float(i)-4.)*.16; vec3 w = p+d*k; float R = length(w); if (R > .85) continue;
            w += .16*sin(w.yzx*6.+time*.3+who*20.);
            float thread = abs(sin(w.x*7.+who*9.)*cos(w.y*6.)+sin(w.z*7.+time*.2)*.7);
            r.rgb += dye(.45+who+.35*R)*.017/(.035+thread*thread*2.)*smoothstep(.85,.4,R)*glow;
        }
    }
    return r;
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.);
    vec3 rd = normalize(fwd*1.5+q.x*right+q.y*up);
    vec3 c = vec3(0.); float through = 1.; float from = .02;
    // Walk the bubbles from the nearest outward. Films hide little, so a few layers matter.
    for (int layer=0;layer<6 && through>.05;layer++) {
        float near = 1e3; int id = -1; vec2 hit;
        for (int i=0;i<COUNT;i++) { vec2 h = ball(eye,rd,bubbles[i]); if (h.y > 0. && h.x > from && h.x < near) { near = h.x; id = i; hit = h; } }
        if (id < 0) break;
        from = near+.0001;
        vec4 s = bubbles[id]; float who = hash(float(id)*7.1), clear_ = smoothstep(.25,1.4,near);
        vec3 face[2]; float weigh[2];
        for (int side=0;side<2;side++) {
            vec3 p = eye+rd*(side == 0 ? hit.x : hit.y), n = (p-s.xyz)/s.w;
            // A shiver crosses each film, and a wave from each kick rolls down it.
            vec3 w = n*2.2+vec3(swirl*.05,-swirl*.11,who*30.);
            float flow = puffs(w+1.6*puff(w*1.4+swirl*.07));
            float roll = echo(1.-n.y,1.1,3.), wobble = powers.y*sin(n.y*16.-time*5.+who*9.);
            n = normalize(n+(.02+.05*powers.y)*(vec3(flow,puff(w*2.),puff(w*2.+7.))-.45)+vec3(0.,wobble*.07,0.));
            float facing = abs(dot(n,rd)), fresnel = .02+.98*pow(1.-facing,4.);
            float nm = (110.+520.*knobs.y)*(1.15-.6*n.y)+760.*(flow-.45)+130.*wobble+60.*roll;
            nm += powers.x*(420.+520.*sin(n.y*5.+flow*8.-time*1.3));
            vec3 shine = film(max(nm,8.),facing);
            shine = mix(shine,shine*dye(.55+.4*who)*1.5,.18);
            vec3 r = reflect(rd,side == 0 ? n : -n);
            vec3 seen = space(r,false);
            vec3 light = shine*(seen*2.6+.085+.14*dye(.6))*(.16+1.7*fresnel)*(1.+1.2*powers.x);
            light += shine*fresnel*(.1+.55*tone(.04+.8*who)+.9*roll)*(.4+knobs.w);
            face[side] = light*(side == 0 ? 1. : .6); weigh[side] = fresnel*.5;
        }
        c += through*clear_*face[0]; through *= 1.-clear_*weigh[0]*.6;
        vec4 life = inner(id,eye,rd,s);
        c += through*clear_*life.rgb; through *= 1.-clear_*life.a;
        c += through*clear_*face[1]; through *= 1.-clear_*weigh[1]*.6;
    }
    c += through*space(rd,true);
    // Fine droplets drift between the bubbles.
    for (int k=0;k<3;k++) {
        float z = 1.2+float(k)*1.1; vec2 g = q*z*3.-vec2(0.,time*.03)+float(k)*7.;
        vec2 f = fract(g)-.5; float h = hash(dot(floor(g),vec2(1.,57.))+float(k)*13.); vec2 o = (vec2(h,fract(h*57.))-.5)*.7;
        float far = length(f-o)*30./z; c += step(.68,h)*film(200.+900.*fract(h*91.),.6)*(exp(-far*far)*.9+.12*exp(-pow((far-1.2)*3.,2.)))*(.15+.9*tone(fract(h*7.)*.8));
    }
    c *= 1.-.45*dot(uv-.5,uv-.5);
    color = vec4(max(c,0.),1.);
}
""".replace("COUNT", str(COUNT))


class Bubbles:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.swirl = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
        except BaseException:
            self.release()
            raise

    def _begin(self, seed):
        """Scatter bubbles in a repeating stretch of space, leaving a clear lane for the camera."""
        rng = np.random.default_rng(int(seed * (1 << 30)))
        self.deep, homes = 22., []
        for i in range(COUNT):
            size = 1.7 if i % 5 == 0 else rng.uniform(.45, 1.05)
            best = None
            for _ in range(40):
                a, r = rng.uniform(0, math.tau), 1.2 * size + rng.uniform(1.1, 3.4)
                home = np.array([r * math.cos(a) * 1.35, r * math.sin(a) * .85, rng.uniform(0, self.deep), size])
                gap = min((np.linalg.norm([home[0] - h[0], home[1] - h[1], (home[2] - h[2] + 11.) % 22. - 11.]) - size - h[3] for h in homes),
                          default=9.)
                if best is None or gap > best[0]:
                    best = gap, home
                if gap > .5:
                    break
            homes.append(best[1])
        self.homes, self.rest = np.array(homes), rng.uniform(0, math.tau, (COUNT, 3))

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key = frame.seed
            self._begin(frame.seed)
            self.s = self.age = 0.
        step = self.ears.hear(frame)
        pace = .06 + .62 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.s += step * self.pace
        self.age += step
        self.swirl += step
        return step

    def camera(self):
        s = self.s
        eye = np.array([.35 * math.sin(s * .21), .25 * math.sin(s * .17 + 1.), s])
        ahead = np.array([.42 * math.sin(s * .13 + .6), .2 * math.sin(s * .11), 1.])
        return kit.view_basis(eye, eye + ahead, (.25 * math.sin(s * .07), 1., 0.))

    def _places(self, eye):
        """Bubbles bob gently. One that falls behind returns far ahead, too distant to notice."""
        out = self.homes.copy()
        out[:, :3] += .16 * np.sin(self.age * np.array([.31, .37, .29]) + self.rest)
        out[:, 2] = eye[2] - 2.2 + (out[:, 2] - eye[2] + 2.2) % self.deep
        # Grow from nothing at the far end.
        out[:, 3] *= np.clip((eye[2] + self.deep - 2.2 - out[:, 2]) / 3., .001, 1.)
        return out

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        places = self._places(eye) - [*eye, 0.]
        kit.set_frame(self.view.program, frame, eye=(0., 0., 0.), right=tuple(right), up=tuple(up), fwd=tuple(fwd),
                      bubbles=[tuple(b) for b in places], swirl=self.swirl, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return Bubbles(ctx, folder)
