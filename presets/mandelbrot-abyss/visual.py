"""A fall into the Mandelbrot set, magnified trillions of times.

Ordinary shaders run out of digits after a few seconds of zooming. Here each
dive aims at a Misiurewicz point, where the set spirals forever, located to
sixty digits. Its orbit is exactly known and repeats, so the GPU only follows
each pixel's tiny difference from it (perturbation with rebasing).
"""

import math
from decimal import Decimal, localcontext

import numpy as np

import kit

DIGITS, ORBIT = 60, 40
BOTTOM = math.log(2e-29)  # single-precision differences run out just below this
BUDGET = 330  # iterations a dive may need at its deepest

FRAGMENT = kit.FRAME_GLSL + """
in vec2 uv;
uniform sampler2D tones;
uniform vec2 orbit[%d];        // the target's own orbit
uniform int count, limit, loop_at;    // it repeats from loop_at
uniform float zoom, turn, drift, fade, relief, dive, depth;
uniform vec3 mood;
uniform vec4 echoes;
out vec4 color;
vec2 mul(vec2 a, vec2 b) { return vec2(a.x*b.x-a.y*b.y,a.x*b.y+a.y*b.x); }
vec3 ink(float t) {
    // Midnight, azure, ivory, amber and wine, turned by the hue macro and the seed.
    t = fract(t)*5.;
    vec3 c[6] = vec3[6](vec3(.012,.02,.1),vec3(.03,.3,.72),vec3(1.,.93,.78),vec3(1.,.47,.05),vec3(.23,.015,.07),vec3(.012,.02,.1));
    int i = int(t); float f = fract(t);
    vec3 k = vec3(.57735), v = mix(c[i],c[i+1],f*f*(3.-2.*f));
    float a = (knobs.z-.5+.22*(hash(seed*7.)-.5))*TAU;
    return max(v*cos(a)+cross(k,v)*sin(a)+k*dot(k,v)*(1.-cos(a)),0.);
}
void main() {
    vec2 p = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.);
    float px = 2./resolution.y;
    p = rot(turn)*p;
    if (powers.x > 0.) p *= 1.+.35*powers.x*dot(p,p);
    vec2 dc = p*zoom, dz = vec2(0.), z = vec2(0.);
    // The derivative is kept in units of one pixel, so it stays in range at any depth.
    vec2 dd = vec2(0.);
    float unit_ = zoom*px;
    int at = 0, n = 0;
    float r2 = 0., stripe = 0., last = 0., trap = 1e9;
    // The two largest solid regions are known exactly, so skip them.
    vec2 whole = orbit[1]+dc;
    float side = whole.x-.25, q = side*side+whole.y*whole.y;
    int begin = zoom > 1e-4 && (q*(q+side) < .25*whole.y*whole.y || dot(whole+vec2(1,0),whole+vec2(1,0)) < .0625) ? limit : 0;
    for (n=begin;n<limit;n++) {
        dd = 2.*mul(z,dd)+vec2(unit_,0.);
        dz = mul(2.*orbit[at]+dz,dz)+dc;
        at++;
        if (at >= count) at = loop_at;
        z = orbit[at]+dz;
        r2 = dot(z,z);
        if (r2 > 1e4) break;
        last = stripe;
        stripe += .5+.5*sin(3.*atan(z.y,z.x));
        trap = min(trap,abs(length(z-vec2(-.4,.0))-.5));
        if (r2 < dot(dz,dz)) { dz = z; at = 0; }
    }
    vec3 c = vec3(0.);
    if (n < limit) {
        float smooth_ = float(n)+1.-log2(max(log2(r2)*.5/6.6439,1e-6));
        float f = clamp(1.-log2(max(log2(r2)*.5/6.6439,1e-6)),0.,1.);
        float weave = mix(last/max(float(n-1),1.),stripe/max(float(n),1.),f);
        // Distance to the set, in pixels.
        float r = sqrt(r2), dist = r*log(r)/max(length(dd),1e-12);
        vec2 slope = normalize(mul(z,vec2(dd.x,-dd.y))+1e-20);
        slope = rot(-turn)*vec2(slope.x,slope.y);
        float height = dot(slope,normalize(vec2(-.6,.8)));
        float lit = clamp((height+1.15)/2.15,0.,1.);
        // Colors stream slowly inward through the bands.
        float t = (smooth_-drift)*(.018+.05*knobs.y)+weave*.35+seed;
        float band = abs(fract(t*.5)*2.-1.);
        float level = texture(tones,vec2(band*.8,.5)).r;
        vec3 a = ink(t+.03*mood.z), b = ink(t+.42);
        c = a*(.5+.55*level+.55*weave)*mix(.3,1.,exp(-dist*3.2/resolution.y));
        c *= mix(1.,.28+1.45*lit*lit,relief);
        c += vec3(1.,.95,.86)*pow(lit,14.)*relief*.32;
        // Filigree along the edge of the set.
        float fine = exp(-dist*.55), halo = exp(-dist*.045);
        c += mix(b,vec3(1.),.25)*(fine*(.35+.6*mood.y)+halo*.14*(.4+mood.x));
        c *= mix(.3,1.,smoothstep(0.,.9,dist));
        float ring = length((uv-.5)*vec2(resolution.x/resolution.y,1.));
        for (int i=0;i<4;i++) {
            float gap = (log(ring+.02)+3.6-echoes[i]*2.1)*2.4;
            c *= 1.+.55*exp(-gap*gap)*exp(-echoes[i]*.7)*smoothstep(0.,.2,echoes[i]);
        }
        if (powers.y > 0.) {
            vec3 gold = mix(vec3(.16,.05,.01),vec3(1.,.68,.24),lit)*(.3+1.1*lit)+vec3(1.,.9,.6)*pow(lit,10.)*1.3;
            float leaf = smoothstep(.0,.35,powers.y*1.4-band*.9)*.92;
            c = mix(c,gold*(.3+.75*weave+.7*fine)*mix(.22,1.,exp(-dist*3.2/resolution.y)),leaf);
        }
        if (powers.z > 0.) {
            float wave = sin(smooth_*.5-power_age.z*5.);
            c += (ink(t+.25)*pow(max(wave,0.),4.)*1.3+b*halo*.8)*powers.z*(.3+weave);
        }
    } else c = vec3(.004,.005,.012)+palette(knobs.z+.1)*exp(-trap*18.)*.25;
    c *= 1.-.5*dot(uv-.5,uv-.5);
    color = vec4(max(c,0.)*fade,1.);
}
""" % ORBIT

EASE = kit.FRAME_GLSL + """
in vec2 uv;
uniform sampler2D before;
uniform float follow;
out vec4 color;
void main() {
    float level = 0.;
    for (int i=-3;i<=3;i++) level += spectrum(clamp(uv.x+float(i)*.014,0.,1.))/7.;
    color = vec4(mix(texture(before,uv).r,level,follow));
}
"""


def _mul(a, b):
    return a[0] * b[0] - a[1] * b[1], a[0] * b[1] + a[1] * b[0]


def _refine(c, preperiod, period):
    """Newton's method on z(preperiod + period) = z(preperiod), to DIGITS digits."""
    with localcontext() as context:
        context.prec = DIGITS
        c = Decimal(c.real), Decimal(c.imag)
        for _ in range(8):
            z = dz = (Decimal(0), Decimal(0))
            for n in range(preperiod + period):
                if n == preperiod:
                    early = z, dz
                dz = _mul((2 * z[0], 2 * z[1]), dz)
                dz = dz[0] + 1, dz[1]
                z = _mul(z, z)
                z = z[0] + c[0], z[1] + c[1]
            f = z[0] - early[0][0], z[1] - early[0][1]
            g = dz[0] - early[1][0], dz[1] - early[1][1]
            size = g[0] * g[0] + g[1] * g[1]
            step = _mul(f, (g[0] / size, -g[1] / size))
            c = c[0] - step[0], c[1] - step[1]
            if max(abs(step[0]), abs(step[1])) < Decimal(10) ** (6 - DIGITS):
                break
        orbit, z = [], (Decimal(0), Decimal(0))
        for _ in range(preperiod + period):
            orbit.append(complex(float(z[0]), float(z[1])))
            z = _mul(z, z)
            z = z[0] + c[0], z[1] + c[1]
        return orbit


def _richness(c):
    """How well filigree surrounds c. High at the hub of a spiral, low on a tip with open space beside it."""
    angle, radius = np.meshgrid(np.linspace(0, math.tau, 40, False), 1e-6 * np.exp(np.arange(8) * .35))
    points = c + radius * np.exp(1j * angle)
    z, dz = np.zeros_like(points), np.zeros_like(points)
    distance = np.zeros(points.shape)
    for _ in range(400):
        dz = 2 * z * dz + 1
        z = z * z + points
        out = (np.abs(z) > 100) & (distance == 0)
        distance[out] = (np.abs(z) * np.log(np.abs(z)) / np.abs(dz))[out]
        z[distance > 0] = 0
        dz[distance > 0] = 0
    near = distance / radius
    return float((near.min(axis=0) < .05).mean() + .5 * (near < .05).mean())


def find_target(random):
    """A random place where the set repeats itself forever. Returns (orbit, preperiod, multiplier)."""
    found = []
    for _ in range(1500):
        preperiod, period = int(random.integers(4, 26)), 1
        angle = random.random() * math.tau
        c = (complex(math.cos(angle), math.sin(angle)) / 2 - complex(math.cos(2 * angle), math.sin(2 * angle)) / 4) * 1.03
        c += complex(*random.normal(0, .04, 2))
        c = complex(c.real, abs(c.imag))
        for _ in range(60):
            z = dz = 0j
            for n in range(preperiod + period):
                if n == preperiod:
                    early = z, dz
                dz = 2 * z * dz + 1
                z = z * z + c
                if abs(z) > 1e6:
                    break
            else:
                slope = dz - early[1]
                if slope == 0:
                    break
                step = (z - early[0]) / slope
                c -= step
                if abs(step) < 1e-14:
                    break
                continue
            c = None
            break
        if c is None or abs(c) > 2.1 or not math.isfinite(abs(c)):
            continue
        z, orbit = 0j, []
        for _ in range(preperiod + period):
            orbit.append(z)
            z = z * z + c
        # Reject true cycles (inside the set), shorter orbits in disguise and slow or glancing spirals.
        if max(map(abs, orbit)) > 2.2 or min(abs(z) for z in orbit[1:]) < 1e-4:
            continue
        if abs(orbit[preperiod - 1] - orbit[-1]) < 1e-6:
            continue
        multiplier = np.prod([2 * z for z in orbit[preperiod:]])
        per_step = math.log(max(abs(multiplier), 1e-9)) / period
        twist = abs(math.remainder(math.atan2(multiplier.imag, multiplier.real), math.tau))
        if not .075 < per_step < .2 or not .35 < twist < 2.9 or abs(c.imag) < .02:
            continue
        # Of the two fixed points, orbits that land on the outer one mark lone tips. The inner one
        # is where arms meet, so its landing points are the hubs of spirals.
        root = np.sqrt(1 - 4 * c + 0j)
        if abs(orbit[-1] - (1 + root) / 2) < 1e-6:
            continue
        found.append((_richness(c), c, preperiod, period, complex(multiplier)))
        if len(found) == 6:
            break
    best = sorted(found, key=lambda item: -item[0])
    best[:3] = [best[i] for i in random.permutation(len(best[:3]))]
    for _, c, preperiod, period, multiplier in best:
        exact = _refine(c, preperiod, period)
        if abs(exact[1] - c) < 1e-9:
            return exact, preperiod, multiplier
    # The tip of the first antenna: c = i.
    return _refine(1j, 2, 2), 2, 4 + 4j


class Abyss:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.last = self.key = None
        self.mood = [0., 0., 0.]
        self.echoes, self.next_echo, self.kick = [100.] * 4, 0, 0.
        self.level, self.pace = 0, None
        try:
            self.view = self.gl.screen(FRAGMENT)
            self.ease = self.gl.screen(EASE)
            self.tones = [self.gl.surface((128, 1), "f2", 1) for _ in range(2)]
        except BaseException:
            self.release()
            raise

    def _aim(self, seed):
        self.orbit, self.preperiod, self.multiplier = find_target(np.random.default_rng([int(seed * (1 << 30)), self.level]))
        self.count = len(self.orbit)
        period = self.count - self.preperiod
        # Iterations gained per e-fold of zoom; the colors drift with them so the flow stays steady.
        self.rate = period / math.log(abs(self.multiplier))
        self.log_zoom = math.log(.9 if self.level == 0 else 1.6)
        # Tightly wound spirals cost more iterations per e-fold, so those dives turn around sooner.
        self.bottom = max(BOTTOM, -(BUDGET - self.preperiod) / self.rate)
        self.turn = 0.
        self.fade = 1. if self.level == 0 else 0.

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.level = frame.seed, 0
            self._aim(frame.seed)
        step = 0. if self.last is None else max(0., min(.1, frame.time - self.last))
        self.last = frame.time
        heard = (max(frame.sub, .7 * frame.bands[0]), max(frame.hat, frame.bands[2]), frame.melody)
        for i, value in enumerate(heard):
            self.mood[i] += (value - self.mood[i]) * (1. - math.exp(-step * (3. if value > self.mood[i] else 1.1)))
        self.echoes = [min(100., age + step) for age in self.echoes]
        if frame.kick > .35 and self.kick <= .35 and min(self.echoes) > .42:
            self.echoes[self.next_echo] = 0.
            self.next_echo = (self.next_echo + 1) % 4
        self.kick = frame.kick
        pace = (.12 + .72 * frame.knobs[0]) * (1. + 2.6 * frame.powers[0])
        self.pace = pace if self.pace is None else self.pace + (pace - self.pace) * (1. - math.exp(-step / .8))
        self.log_zoom -= step * self.pace
        self.turn += step * .035
        if self.log_zoom < self.bottom:
            self.fade -= step / 1.2
            if self.fade <= 0.:
                self.level += 1
                self._aim(frame.seed)
        else:
            self.fade = min(1., self.fade + step / 1.6)
        return step

    def draw(self, frame, target, history, audio):
        step = self._travel(frame)
        audio.use(0)
        self.tones.reverse()
        self.tones[0].use()
        self.tones[1].color_attachments[0].use(1)
        kit.set_frame(self.ease.program, frame, before=1, follow=1. - math.exp(-step * 3.))
        self.ease.render(vertices=3)
        target.use()
        self.tones[0].color_attachments[0].use(1)
        orbit = self.orbit + [0j] * (ORBIT - self.count)
        kit.set_frame(self.view.program, frame, tones=1, orbit=[(z.real, z.imag) for z in orbit], count=self.count,
                      limit=int(min(900, 130 + self.preperiod - 1.7 * self.log_zoom * self.rate)),
                      loop_at=self.preperiod, zoom=math.exp(self.log_zoom), turn=self.turn,
                      drift=(-self.log_zoom * self.rate) % 4096. * .8 + frame.time * .8, fade=max(0., self.fade),
                      relief=min(1., 1.5 * frame.knobs[3]), mood=tuple(self.mood), echoes=tuple(self.echoes))
        self.view.render(vertices=3)

    @property
    def status(self):
        return f"Magnified 10^{-self.log_zoom / math.log(10):.1f}" if self.key is not None else None

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return Abyss(ctx, folder)
