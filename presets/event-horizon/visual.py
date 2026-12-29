"""Free fall into a black hole.

Every pixel follows a light ray through curved space (Schwarzschild radius 1),
so the lensed far side of the disk, the photon ring and the Einstein ring all
come out of the integration. The camera falls the way a dropped observer does,
faster the closer it gets, crosses the horizon and begins another approach.

The music never moves the camera. It lights the gas: each frequency warms its own
orbit, kicks send a soft echo of light out across the disk, and everything is
eased so the picture breathes instead of flickering.
"""

import math

import numpy as np

import kit

START, HORIZON = 14.5, 1.12
ECHOES, ECHO_GAP = 4, .42  # light echoes in flight at once, and the shortest time between them
REST = 100.

EASE = kit.FRAME_GLSL + """
in vec2 uv;
uniform sampler2D before;
uniform float follow;
out vec4 color;
void main() {
    // Blur across neighboring notes, then follow the music slowly.
    float level = 0.;
    for (int i=-3;i<=3;i++) level += spectrum(clamp(uv.x+float(i)*.012,0.,1.))/7.;
    color = vec4(mix(texture(before,uv).r,level,follow));
}
"""

FRAGMENT = kit.FRAME_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform float radius, fade, crossing, flow;
uniform sampler2D tones;       // the spectrum, eased over about half a second
uniform vec4 echoes;           // seconds since each light echo left the inner edge
uniform vec3 mood;             // eased bass, highs and pitch
out vec4 color;

float hash3(vec3 p) {
    p = fract(p*vec3(.1031,.11369,.13787));
    p += dot(p,p.yzx+19.19);
    return fract((p.x+p.y)*p.z);
}
float noise(vec3 p) {
    vec3 i = floor(p), f = fract(p);
    f = f*f*(3.-2.*f);
    return mix(mix(mix(hash3(i),hash3(i+vec3(1,0,0)),f.x),mix(hash3(i+vec3(0,1,0)),hash3(i+vec3(1,1,0)),f.x),f.y),
               mix(mix(hash3(i+vec3(0,0,1)),hash3(i+vec3(1,0,1)),f.x),mix(hash3(i+vec3(0,1,1)),hash3(i+1.),f.x),f.y),f.z);
}
vec3 tone(vec3 c) {
    // The hue macro turns the whole spectrum. At its center the colors are physical.
    vec3 k = vec3(.57735);
    float a = (knobs.z-.5)*TAU;
    return max(c*cos(a)+cross(k,c)*sin(a)+k*dot(k,c)*(1.-cos(a)),0.);
}
vec3 blackbody(float t) {
    // t = 1 is roughly 5000 K. Cool gas glows red, hot gas turns blue-white.
    vec3 c = vec3(1.,.085,.008)*smoothstep(.0,.55,t);
    c = mix(c,vec3(1.,.42,.1),smoothstep(.3,.8,t));
    c = mix(c,vec3(1.,.83,.6),smoothstep(.7,1.25,t));
    return mix(c,vec3(.74,.86,1.),smoothstep(1.2,2.1,t));
}
vec3 heavens(vec3 d) {
    vec3 c = vec3(0.);
    for (int i=0;i<2;i++) {
        vec3 q = d*(30.+float(i)*34.);
        vec3 id = floor(q);
        float h = hash3(id+seed*57.);
        vec3 at = .3+.4*vec3(hash3(id+3.),hash3(id+7.),hash3(id+11.));
        float s = length(fract(q)-at);
        float mag = smoothstep(.86,1.,h);
        c += mag*mag*(exp(-s*s*150.)*3.4+.07*exp(-s*s*22.))*mix(vec3(1.,.74,.5),vec3(.66,.8,1.),fract(h*61.))
             *(1.+.9*mood.y*sin(time*(.6+1.7*fract(h*37.))+h*400.));
    }
    vec3 pole = normalize(vec3(.35,.8,.48));
    float lat = dot(d,pole);
    float cloud = noise(d*3.1+seed*9.)*.55+noise(d*7.7)*.3+noise(d*19.)*.15;
    float band = exp(-lat*lat*15.);
    c += band*cloud*cloud*mix(vec3(.4,.34,.5),vec3(.85,.62,.44),cloud)*.62;
    c *= 1.-.75*exp(-pow((lat+.05*cloud)*13.,2.))*smoothstep(.35,.7,noise(d*6.+4.));
    c += vec3(.16,.05,.2)*pow(noise(d*2.2+20.),4.)*.5;
    return tone(c);
}
float turbulence(float a, float r, float shift) {
    // Seamless in angle, stretched along the orbit into filaments.
    vec3 q = vec3(cos(a)*r*.55,sin(a)*r*.55,r*3.1+shift);
    float n = noise(q*vec3(1.,1.,1.))*.5;
    n += noise(vec3(cos(a),sin(a),0.)*r*1.5+vec3(0.,0.,r*7.3+shift*2.))*.31;
    n += noise(vec3(cos(a),sin(a),0.)*r*3.4+vec3(0.,0.,r*16.+shift))*.19;
    return n;
}
void main() {
    vec2 p = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.);
    vec3 look = normalize(fwd*1.45+p.x*right+p.y*up);
    // A falling observer sees light swept forward (relativistic aberration).
    vec3 inward = -normalize(eye);
    float v = min(.72,.8*inversesqrt(radius));
    float mu = dot(look,inward);
    float still = (mu-v)/(1.-v*mu);
    vec3 side = look-inward*mu;
    vec3 dir = normalize(inward*still+side/max(length(side),1e-5)*sqrt(max(0.,1.-still*still)));
    float boost = sqrt(1.-v*v)/(1.-v*mu);

    float inner = 2.45, outer = 6.2+5.6*knobs.y;
    float bend = -1.5*(.4+1.2*knobs.w);
    vec3 pos = eye;
    vec3 moment = cross(pos,dir);
    float h2 = dot(moment,moment);
    vec3 light = vec3(0.);
    float through = 1.;
    bool captured = false;
    for (int i=0;i<130;i++) {
        float r = length(pos);
        if (r < 1.) { captured = true; break; }
        if (r > 21. && dot(pos,dir) > 0.) break;
        float dt = clamp(.075*r*smoothstep(.2,2.2,r)+.012,.02,1.1);
        vec3 before = pos;
        dir += bend*h2*pos/(r*r*r*r*r)*dt;
        pos += dir*dt;
        float flat_ = length(pos.xz);
        // Hot corona hugging the disk.
        if (abs(pos.y) < .9 && flat_ > inner*.8 && flat_ < outer) {
            float heat = pow(inner/flat_,2.2);
            light += through*tone(vec3(1.,.42,.14))*heat*exp(-abs(pos.y)*9.)*dt*(.10+.14*mood.x);
        }
        if (powers.x > 0.) {
            float up_ = abs(pos.y), w = .16+.085*up_;
            float core = exp(-dot(pos.xz,pos.xz)/(w*w))*smoothstep(.45,1.2,up_)*smoothstep(15.,5.,up_);
            float knots = .45+.75*pow(.5+.5*sin(up_*2.6-flow*7.),3.)+.5*noise(vec3(pos.xz*3.,up_*1.6-flow*5.));
            light += through*tone(vec3(.42,.66,1.))*core*knots*dt*powers.x*(1.7+.9*mood.x);
        }
        if (before.y*pos.y < 0.) {
            vec3 c = mix(before,pos,before.y/(before.y-pos.y));
            float rr = length(c.xz);
            if (rr > inner && rr < outer) {
                float x = (rr-inner)/(outer-inner);
                float a = atan(c.z,c.x);
                // Keplerian shear: inner gas laps the outer gas. Two overlapping
                // phases restart the flow before it winds up into noise.
                float rate = 5.4/pow(rr,1.5);
                float cycle = flow*.16;
                float gas = 0.;
                for (int j=0;j<2;j++) {
                    float k = fract(cycle+.5*float(j));
                    float n = turbulence(a+rate*(k-.5)*6.25,rr,floor(cycle+.5*float(j))*13.7+float(j)*5.);
                    gas += n*(1.-abs(2.*k-1.));
                }
                float lanes = .5+.5*sin(rr*7.+gas*5.+3.*noise(vec3(rr*2.5,1.,seed*9.)));
                float density = smoothstep(.22,.78,gas+.16*(lanes-.5));
                float edge = smoothstep(0.,.07,x)*(1.-smoothstep(.55,1.,x+.3*(gas-.5)));
                float heat = pow(inner/rr,.75)*pow(max(1.-.86*sqrt(inner/rr),0.),.25)*1.62;
                float level = texture(tones,vec2(1.-x,.5)).r;
                // Kicks light the inner edge and the glow travels outward, bent like all other light.
                float echo = 0.;
                for (int j=0;j<4;j++) {
                    float gap = rr-inner-echoes[j]*3.1;
                    echo += exp(-gap*gap*1.5)*exp(-echoes[j]*.75)*smoothstep(0.,.25,echoes[j]);
                }
                heat *= .86+.3*density+.26*level+.1*echo+.07*mood.z;
                // Knots of plasma orbit with the flow and flare on kicks.
                for (int j=0;j<3;j++) {
                    float rj = inner+.75+float(j)*1.25;
                    float aj = float(j)*2.3+seed*6.-flow*5.4/pow(rj,1.5);
                    vec2 o = c.xz-rj*vec2(cos(aj),sin(aj));
                    float spot = exp(-dot(o,o)*5.);
                    density += spot*(.5+.6*mood.x);
                    heat += spot*.14*mood.x;
                }
                if (powers.y > 0.) {
                    // The shredded star winds inward as a white-hot spiral stream.
                    float arm = abs(fract((a+3.4*log(rr)+flow*2.2)/TAU)-.5)*2.;
                    float reach = smoothstep(outer,inner,rr+4.*(1.-min(1.,power_age.y*.8)));
                    float stream = exp(-arm*arm*34.)*powers.y;
                    density += stream*2.2*reach; heat += stream*.75*reach;
                }
                // Orbital Doppler shift and gravitational redshift.
                vec3 orbit = normalize(vec3(c.z,0.,-c.x));
                float speed = min(.72,sqrt(.5/(rr-1.)));
                float shift = sqrt(max(.05,1.-1./rr))*sqrt(1.-speed*speed)/(1.+speed*dot(orbit,normalize(dir)));
                vec3 glow = tone(blackbody(heat*shift*1.12))*pow(shift,2.6)*(.16+1.75*density)*edge;
                glow *= (1.05+1.1*level+.55*echo)*pow(inner/rr,.7)*1.7;
                float cover = clamp(edge*(.3+.85*density),0.,.97);
                light += through*glow;
                through *= 1.-cover;
            }
        }
        if (through < .02) break;
    }
    if (!captured) {
        vec3 d = normalize(dir);
        light += through*heavens(d)*mix(1.,min(boost*boost,3.),.6);
    }
    light *= mix(1.,min(boost,1.7),.35);
    // Expose for the glare as the disk fills the sky.
    light *= mix(.42,1.,smoothstep(2.,13.,radius));
    float peak = max(light.r,max(light.g,light.b));
    light *= 1.25/(1.+.3*peak);
    // At the horizon the last light of the outside universe closes to a point.
    if (crossing > 0.) {
        float q = length(p), ring = mix(1.7,.02,crossing);
        light *= smoothstep(ring+.12,ring-.25,q)*(1.-crossing*crossing);
        light += tone(vec3(.75,.87,1.))*exp(-abs(q-ring)*mix(9.,34.,crossing))*crossing*(1.-crossing)*(gentle ? .8 : 7.);
    }
    color = vec4(max(light,0.)*fade,1.);
}
"""


class Infall:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.radius, self.last, self.angle = START, None, 0.
        self.flow = self.crossing = 0.
        self.dawn = 1.  # only later approaches fade in; the mixer handles the first
        self.trip = 0
        self.pace = None
        self.mood = [0., 0., 0.]
        self.echoes, self.next_echo, self.kick = [REST] * ECHOES, 0, 0.
        try:
            self.view = self.gl.screen(FRAGMENT)
            self.ease = self.gl.screen(EASE)
            self.tones = [self.gl.surface((128, 1), "f2", 1) for _ in range(2)]
            for surface in self.tones:
                surface.clear()
        except BaseException:
            self.release()
            raise

    def _listen(self, frame, step):
        """Ease the music into slow swells, and turn kicks into light echoes."""
        heard = (max(frame.sub, .7 * frame.bands[0]), max(frame.hat, frame.bands[2]), frame.melody)
        for i, (value, rise, settle) in enumerate(zip(heard, (3., 2.5, .7), (1.1, .9, .7))):
            speed = rise if value > self.mood[i] else settle
            self.mood[i] += (value - self.mood[i]) * (1. - math.exp(-step * speed))
        self.echoes = [min(REST, age + step) for age in self.echoes]
        if frame.kick > .35 and self.kick <= .35 and min(self.echoes) > ECHO_GAP:
            self.echoes[self.next_echo] = 0.
            self.next_echo = (self.next_echo + 1) % ECHOES
        self.kick = frame.kick

    def _travel(self, frame):
        if self.last is None:
            self.last, self.angle, self.flow = frame.time, frame.seed * math.tau, frame.seed * 90
        step = max(0., min(.1, frame.time - self.last))
        self.last = frame.time
        self._listen(frame, step)
        self.flow += step * (.62 + .22 * self.mood[0] + 1.2 * frame.powers[1])
        self.dawn = min(1., self.dawn + step / 1.6)
        # Free fall from rest: speed grows with the inverse square root of the radius.
        # Changes of pace (the macro, Plunge) ease in and out over a couple of seconds.
        pace = (.35 + 1.9 * frame.knobs[0]) * (1. + 3.2 * frame.powers[2])
        self.pace = pace if self.pace is None else self.pace + (pace - self.pace) * (1. - math.exp(-step / .9))
        if self.crossing > 0.:
            self.crossing += step / 1.3
            if self.crossing >= 1.:
                self.radius, self.crossing, self.dawn = START, 0., 0.
                self.trip += 1
                self.angle += 2.1
        else:
            self.radius = max(HORIZON, self.radius - self.pace / math.sqrt(self.radius) * step)
            if self.radius <= HORIZON:
                self.crossing = 1e-3
        self.angle += step * (.03 + .42 / self.radius ** 1.5)
        return step

    def camera(self):
        """One continuous inward spiral. It depends only on the fall, so it never turns back or sways."""
        away = min(1., max(0., (self.radius - 1.) / (START - 1.)))
        away = away * away * (3. - 2. * away)
        side = -1 if self.trip % 2 else 1
        tilt = side * (.1 + .17 * away)
        eye = self.radius * np.array([math.cos(self.angle) * math.cos(tilt), math.sin(tilt),
                                      math.sin(self.angle) * math.cos(tilt)])
        # The hole starts a little off center and settles into the middle of the frame.
        fwd = -eye / self.radius + np.array([-math.sin(self.angle), 0., math.cos(self.angle)]) * .07 * away
        fwd /= np.linalg.norm(fwd)
        right = np.cross(fwd, (0., 1., 0.))
        right /= np.linalg.norm(right)
        up = np.cross(right, fwd)
        roll = .12 + .1 * away
        c, s = math.cos(roll), math.sin(roll)
        return eye, c * right + s * up, c * up - s * right, fwd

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
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd),
                      radius=self.radius, fade=self.dawn, crossing=min(1., self.crossing), flow=self.flow,
                      tones=1, echoes=tuple(self.echoes), mood=tuple(self.mood))
        self.view.render(vertices=3)

    @property
    def status(self):
        return "Crossing the horizon" if self.crossing else f"{self.radius:.1f} radii from the center"

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return Infall(ctx, folder)
