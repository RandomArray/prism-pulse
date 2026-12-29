"""Close orbit around a living star: boiling granules, magnetic loops and a pearly corona."""

import math

import numpy as np

import kit

REGIONS = 7

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd, spots[%d], along[%d];
uniform float s, flare;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) {
    vec3 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); vec2 e = vec2(0,1);
    return mix(mix(mix(hash3(i),hash3(i+e.yxx),f.x),mix(hash3(i+e.xyx),hash3(i+e.yyx),f.x),f.y),
               mix(mix(hash3(i+e.xxy),hash3(i+e.yxy),f.x),mix(hash3(i+e.xyy),hash3(i+1.),f.x),f.y),f.z);
}
float cloud(vec3 p) { return puff(p)*.55+puff(p*2.03+7.)*.28+puff(p*4.1+3.)*.17; }
// Distance between the two nearest cell centers: small in the dark lanes between granules.
float granule(vec3 p) {
    vec3 i = floor(p), f = fract(p); float a = 9., b = 9.;
    for (int z=-1;z<=1;z++) for (int y=-1;y<=1;y++) for (int x=-1;x<=1;x++) {
        vec3 g = vec3(x,y,z); float h = hash3(i+g);
        vec3 o = g+.5+.36*sin(vec3(h,fract(h*17.),fract(h*71.))*TAU+time*(.5+h))-f; float d = dot(o,o);
        if (d < a) { b = a; a = d; } else if (d < b) b = d;
    }
    return sqrt(b)-sqrt(a);
}
// Heat to light: deep red, orange, gold, white.
vec3 heat(float t) {
    vec3 c = vec3(1.35*smoothstep(.0,.55,t),1.1*smoothstep(.2,1.05,t),.95*smoothstep(.62,1.45,t));
    return c*mix(vec3(1.),dye(.03)*1.5,.28+.5*abs(knobs.z-.5));
}
float ball(vec3 o, vec3 d, vec3 c, float r) { o -= c; float b = dot(o,d), k = b*b-dot(o,o)+r*r; return k < 0. ? -1. : -b-sqrt(k); }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.);
    vec3 rd = normalize(fwd*1.35+q.x*right+q.y*up), c = vec3(0.);
    float busy = .35+1.3*knobs.y+.8*powers.y, dark = powers.z;
    float hit = ball(eye,rd,vec3(0.),1.), far = hit > 0. ? hit : 1e3;
    // Stars.
    vec3 g = rd*70., cell = floor(g); float h = hash3(cell);
    c += (1.-step(0.,hit))*step(.985,h)*exp(-dot(fract(g)-.5,fract(g)-.5)*50.)*vec3(.8,.9,1.)*(.35+.5*dark);
    // The corona: streamers fanning out from the closest point on the ray.
    float mid = max(-dot(eye,rd),0.); vec3 near = eye+rd*mid; float r = length(near), out_ = max(r-1.,0.); vec3 dir = near/r;
    if (hit < 0.) {
        float ray = cloud(dir*4.5+vec3(0,0,time*.03)), fine = puff(dir*24.+vec3(time*.05)), level = tone(.05+.5*ray);
        float comb = pow(puff(dir*11.+3.),2.); float glow = exp(-out_*(7.-4.*ray-2.*comb*dark))*(.35+.8*ray)*(1.-.5*dark+dark*comb)+.35*exp(-out_*1.7)*smoothstep(.25,.85,ray)*(.6+.6*fine);
        vec3 pearl = mix(mix(vec3(1.,.5,.18),dye(.05),.25),vec3(.62,.8,1.),dark*.8);
        c += pearl*glow*(.2+1.1*knobs.w)*(.55+.6*level+.35*mood.x+.35*dark+.5*echo(out_,.35,7.));
        c += pearl*1.4*exp(-out_*45.);
        // Flames standing on the limb.
        float lick = cloud(dir*9.+vec3(0,time*.04,0)), curl_ = puff(dir*34.+vec3(0,-time*.3,out_*30.));
        float tall = .02+.2*smoothstep(.55,.85,lick)*busy; float fire = smoothstep(tall*(.5+curl_),0.,out_)*(.3+.8*curl_)*smoothstep(.36,.62,lick);
        c += heat(.42+.45*curl_)*fire*(.9+.9*tone(lick*.5))*(1.-dark*.5);
    }
    float bright = 0.;
    if (hit > 0.) {
        vec3 p = eye+rd*hit; float mu = max(dot(p,-rd),0.);
        vec3 flow = vec3(cloud(p*3.+time*.02),cloud(p*3.+9.-time*.017),cloud(p*3.+21.))-.5;
        float warm = cloud(p*5.+flow*2.4+vec3(0,time*.03,0)), grain = granule(p*85.+flow*6.+puff(p*30.)*.8), fibre = pow(1.-abs(2.*puff(p*13.+flow*9.)-1.),4.);
        grain = mix(.35,grain,smoothstep(.05,.4,mu));
        float t = .32+.75*(warm-.5)+.2*smoothstep(0.,.62,grain)*(.6+.8*warm)+.17*fibre*warm, web = 0.;
        for (int i=0;i<%d;i++) {
            vec3 side = cross(spots[i],along[i]); float d = distance(p,spots[i]);
            if (d > .55) continue;
            // Pairs of sunspots, and the bright network around them.
            for (int k=0;k<2;k++) {
                vec3 c2 = normalize(spots[i]+along[i]*(k == 0 ? .12 : -.13)+side*.02*float(k)); float e = distance(p,c2)+.028*(warm-.5)*2.;
                float size = (.026+.026*hash(float(i)*3.+float(k)))*(.7+.4*busy);
                float ang = atan(dot(p-c2,side),dot(p-c2,along[i]));
                float thread = .5+.5*sin(ang*46.+6.*puff(p*40.));
                t = mix(t,.24+.2*thread,smoothstep(size*2.1,size*1.5,e)); t = mix(t,.06,smoothstep(size*1.2,size*.85,e));
            }
            float vein = pow(1.-abs(2.*puff(p*17.+flow*5.)-1.),5.);
            web += vein*exp(-d*d*26.)*busy*(.5+1.3*tone(.08+.11*float(i)));
        }
        t += web*.6;
        t += .3*echo(distance(p,spots[0]),.42,9.);
        t += powers.x*.7*exp(-pow(distance(p,spots[0])-flare*.42,2.)*160.)*exp(-flare*.35);
        t += powers.x*.9*exp(-pow(distance(p,spots[0]),2.)*110.)*(.8+.2*sin(time*3.));
        c = heat(t*(.52+.55*pow(mu,.55)))*(1.05+.2*mood.x);
        c += heat(.5)*pow(1.-mu,5.)*.7;
    }
    // Arcades of magnetic loops. Each arch is a thin sheet, so one crossing per sheet gives its light.
    vec3 arcs = vec3(0.);
    for (int i=0;i<%d;i++) {
        vec3 n = spots[i], a = along[i], b = cross(n,a); float level = tone(.08+.11*float(i)), grow = (.13+.07*hash(float(i)+4.))*(.6+.55*busy);
        grow *= 1.+powers.x*float(i == 0)*1.1;
        if (length(cross(rd,n-eye)) > .75) continue;
        for (int k=0;k<6;k++) {
            float f = float(k)-2.5; vec3 w = normalize(b+n*f*.13+a*.05*sin(f*2.+float(i))), o = n*.985+b*f*.034;
            float den = dot(rd,w), t = dot(o-eye,w)/den; if (t < 0. || t > far) continue;
            vec3 p = eye+rd*t-o; vec2 e = vec2(dot(p,a),dot(p,n)); e.y /= 1.25; float d = length(e), wide = grow*(1.-.05*f*f);
            float fine = clamp(1.8-t*.75,0.,1.), strand = mix(.35,pow(.5+.5*sin(d*210.+4.*puff(vec3(e*14.,float(k)))),3.),fine);
            float band = exp(-pow((d-wide)/(.022+.02*busy),2.));
            float run = fract(atan(e.y,e.x)/3.14159*1.5-time*.12+hash(float(k)+float(i)*7.)), pulse_ = exp(-pow((run-.5)*7.,2.));
            float thin = min(.35/max(abs(den),.12),1.6);
            arcs += heat(.55+.4*strand+.35*level)*band*(.1+strand)*thin*(.13+.55*level+.75*pulse_*(.4+level))*(.65+.5*busy);
        }
    }
    c += arcs*(1.+1.4*powers.y);
    // A flare throws a glowing shell away from the star.
    if (powers.x > .001) {
        vec3 o = spots[0]*(1.+flare*.2); float b = length(cross(rd,o-eye)), size = .06+flare*.17, front = dot(o-eye,rd);
        if (front < far) c += heat(.95)*powers.x*(exp(-pow((b-size)*26./(1.+flare),2.))*(.3+.9*puff((eye+rd*front-o)*16.))+.5*exp(-b*b*90.))*exp(-flare*.45);
    }
    // The moon slides across and leaves only the corona.
    if (dark > .001) {
        vec3 toward = normalize(eye); float slide = 1.-smoothstep(0.,.92,dark); vec3 where_ = toward*.06+right*slide*2.7+up*slide*.5;
        float t = ball(eye,rd,where_,1.002); if (t > 0.) {
            vec3 n = normalize(eye+rd*t-where_); c = vec3(.008,.01,.016)*(.5+cloud(n*9.))*(.4+.6*max(dot(n,toward),0.));
        }
        vec3 bead = normalize(right*-.8+up*.6)*1.005, off = near-bead; float lead = (exp(-dot(off,off)*420.)+.25*exp(-length(off)*8.))*smoothstep(-.02,.01,r-1.);
        c += vec3(1.,.95,.85)*lead*3.*smoothstep(.75,1.,dark);
    }
    c *= 1.-.45*dot(uv-.5,uv-.5);
    color = vec4(max(c,0.),1.);
}
""".replace("%d", str(REGIONS))


class LivingSun:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.away = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key = frame.seed
            rng = np.random.default_rng(int(frame.seed * (1 << 30)))
            self.s = float(rng.uniform(0, 40))
            # Active regions sit in two belts either side of the equator.
            turn = np.arange(REGIONS) * 2 * np.pi / REGIONS + rng.uniform(-.25, .25, REGIONS) + self.s * .1
            lift = np.where(np.arange(REGIONS) % 2, 1, -1) * rng.uniform(.18, .5, REGIONS)
            self.spots = np.stack((np.cos(turn) * np.cos(lift), np.sin(lift), np.sin(turn) * np.cos(lift)), axis=1)
            tilt = rng.uniform(-.6, .6, REGIONS)[:, None]
            east = np.stack((-np.sin(turn), np.zeros(REGIONS), np.cos(turn)), axis=1)
            self.along = east * np.cos(tilt) + np.cross(self.spots, east) * np.sin(tilt)
        step = self.ears.hear(frame)
        pace = .1 + .9 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.s += step * self.pace
        # Back off for the eclipse, so the whole corona fits the picture.
        self.away = kit.approach(self.away, frame.powers[2], step, 1.2)

    def camera(self):
        s = self.s
        angle, far = s * .1, 1.62 + .27 * math.sin(s * .083) + 1.15 * self.away
        lift = .3 * math.sin(s * .061)
        eye = far * np.array([math.cos(angle) * math.cos(lift), math.sin(lift), math.sin(angle) * math.cos(lift)])
        # Look past the limb, so the horizon of the star sweeps across the picture.
        side = np.array([-math.sin(angle), 0., math.cos(angle)])
        target = side * (.68 + .22 * math.sin(s * .047)) + np.array([0., .3 * math.sin(s * .053 + 1.), 0.])
        target = target * (1. - .8 * self.away)
        lean = .35 * math.sin(s * .039)
        return kit.view_basis(eye, target, (side[0] * lean, 1., side[2] * lean))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        # The flare erupts from whichever region faces the camera.
        order = np.argsort(-(self.spots @ (eye + right * .9)))
        order = np.r_[order[:1], np.sort(order[1:])] if frame.powers[0] > .001 else np.arange(REGIONS)
        program = self.view.program
        for name, value in (("spots", self.spots[order]), ("along", self.along[order])):
            if name in program:
                program[name].write(value.astype("f4").tobytes())
        kit.set_frame(program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd),
                      s=self.s, flare=min(20., frame.power_age[0]), **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return LivingSun(ctx, folder)
