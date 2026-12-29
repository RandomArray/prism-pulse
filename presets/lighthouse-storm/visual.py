"""A lighthouse holds out against a storm at sea while its beam sweeps the rain."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform float tide, sweep, swell, bolt;
out vec4 color;
const vec3 LAMP = vec3(0.,6.35,0.);
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(p.xyx*vec3(.1031,.11369,.13787)); q += dot(q,q.yzx+19.19); return fract((q.x+q.y)*q.z); }
float puff(vec2 p) { vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(hash2(i),hash2(i+vec2(1,0)),f.x),mix(hash2(i+vec2(0,1)),hash2(i+1.),f.x),f.y); }
float puffs(vec2 p) { float s = 0., a = .5; for (int i=0;i<5;i++) { s += a*puff(p); p = mat2(1.6,1.2,-1.2,1.6)*p+7.3; a *= .5; } return s; }
// Crossing trains of waves with sharp crests. Each one drags the next, as wind seas do.
float waves(vec2 p, int count) {
    float h = 0., a = 1., f = .3, sum = 0., v = .85; vec2 q = p;
    float turn = .4;
    for (int i=0;i<count;i++) {
        vec2 d = vec2(cos(turn),sin(turn));
        float x = dot(q,d)*f+tide*v, w = exp(sin(x)-1.);
        q += d*w*-cos(x)*a*.38;
        h += w*a; sum += a;
        a *= .79; f *= 1.2; v *= 1.08; turn += 2.399;
    }
    return h/sum;
}
float rogue(vec2 p) {
    float x = dot(p,normalize(vec2(.5,-1.)))+16.-power_age.y*6.;
    return powers.y*3.6*exp(-x*x*.035)*exp(-dot(p,p)*.0012);
}
float ocean(vec2 p, int count) {
    float near = length(p);
    return (waves(p,count)-.42)*swell*(.4+.6*smoothstep(1.,8.,near))+rogue(p);
}
float rockHigh;
float rock(vec3 p) {
    vec3 q = p-vec3(.2,-.5,0.);
    float r = length(q*vec3(1.,1.5,1.));
    if (r > 4.2) return r*.6-1.6;
    float crag = puff(p.xz*1.5+p.y*1.1)*.75+puff(p.zx*3.7-p.y*2.6)*.32+puff(p.xy*8.+p.z*5.)*.1;
    return (r-2.35-crag)*.5;
}
int what;
float house(vec3 p) {
    float r = length(p.xz), d;
    if (r > 2.2 || p.y > 9.) return max(r-1.3,p.y-8.);
    float wide = mix(.92,.55,smoothstep(1.,5.6,p.y));
    d = max(r-wide,max(p.y-5.65,.6-p.y));
    d = min(d,max(r-.86,abs(p.y-5.7)-.07));                         // gallery
    float a = atan(p.z,p.x), post = abs(mod(a+.2618,.5236)-.2618)*r;
    d = min(d,max(length(vec2(r-.8,post))-.016,abs(p.y-5.93)-.2));    // railing
    d = min(d,length(vec2(r-.8,p.y-6.12))-.022);
    d = min(d,max(max(r-.5,-(r-.46))+min(post*.0,0.),abs(p.y-6.35)-.42)+smoothstep(.0,.05,post-.02)*.3);
    d = min(d,max(length(vec3(p.x,(p.y-6.75)*.95,p.z))-.58,6.75-p.y));   // dome
    d = min(d,max(r-.02,abs(p.y-7.5)-.25));
    return d;
}
float solid(vec3 p) {
    float a = rock(p), b = house(p)*.85;
    what = b < a ? 1 : 0;
    return min(a,b);
}
// The beam's radius at a distance from the lamp.
float spread(float along) { return .2+along*.011; }
// How much of the turning beam reaches a point: it thins as it widens, and rain takes a share of every meter.
float beam(vec3 p) {
    vec3 v = p-LAMP; vec2 d = vec2(cos(sweep),sin(sweep));
    float side = dot(v.xz,vec2(-d.y,d.x)), along = abs(dot(v.xz,d)), wide = spread(along);
    float miss = (side*side+v.y*v.y)/(wide*wide);
    return (exp(-miss)+.07*exp(-miss*.09))*.2/wide*exp(-along*.043)*2.3;
}
vec3 beamColor() { return mix(vec3(1.,.93,.74),dye(.1),.18); }
vec3 sky(vec3 d, float strike) {
    float h = max(d.y,0.);
    vec2 w = d.xz/(h+.22);
    float deep = puffs(w*.8+vec2(time*.021,time*.013)), fine = puffs(w*2.1-vec2(time*.035,0.)+deep*1.3);
    float cloud = deep*.65+fine*.35;
    vec3 c = mix(vec3(.022,.034,.06),vec3(.24,.3,.38),smoothstep(.32,.75,cloud));
    c = mix(c,mix(vec3(.24,.32,.38),dye(.55)*.35,.3),exp(-h*7.));
    // The moon behind torn clouds.
    vec3 moon = normalize(vec3(-.55,.42,-.8)); float near = max(dot(d,moon),0.), hole = smoothstep(.62,.34,cloud);
    c += vec3(.75,.85,1.)*(pow(near,900.)*3.*hole+pow(near,24.)*.2*(.3+hole)+pow(near,5.)*.05);
    // Lightning wakes a different part of the sky each time.
    float seat = floor(time*.21), a = atan(d.x,-d.z), where_ = atan(fwd.x,-fwd.z)+(hash(seat)-.5)*1.1;
    float lit = max(bolt,powers.x*(.55+.45*sin(time*7.)*sin(time*4.3)));
    if (lit > .001) {
        float turn = mod(a-where_+3.14159,6.28318)-3.14159;
        c += mix(vec3(.55,.62,1.),dye(.7),.3)*lit*exp(-turn*turn*1.7)*smoothstep(.25,.75,cloud)*.9*exp(-h*1.1);
        float fork = turn+.16*(puffs(vec2(d.y*7.+seat*9.,seat))-.5)+.035*(puff(vec2(d.y*47.,seat*3.))-.5);
        c += vec3(.85,.88,1.)*powers.x*strike*(exp(-abs(fork)*230.)*2.6+exp(-abs(fork)*26.)*.22)*smoothstep(.5,.3,d.y);
    }
    return c;
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.);
    vec3 rd = normalize(fwd*1.5+q.x*right+q.y*up);
    // Walk to the water, then see whether the rock or the tower stands in front.
    float top = .62*swell+3.7*powers.y, sea = 1e4, t = 0.;
    if (rd.y < 0. || eye.y < top) {
        t = eye.y > top ? (top-eye.y)/rd.y : 0.;
        float last = t; bool found = false;
        for (int i=0;i<64;i++) {
            vec3 p = eye+rd*t; float d = p.y-ocean(p.xz,9);
            if (d < .002*t) { found = true; break; }
            last = t; t += d*.62+.002*t;
            if (t > 90. || (rd.y > 0. && p.y > top)) break;
        }
        if (found) {
            for (int i=0;i<4;i++) { float m = .5*(last+t); vec3 p = eye+rd*m; if (p.y < ocean(p.xz,9)) t = m; else last = m; }
            sea = t;
        }
    }
    float s = 0.; bool land = false; float b = dot(eye-vec3(0,3,0),rd), c2 = dot(eye-vec3(0,3,0),eye-vec3(0,3,0))-36., disc = b*b-c2;
    if (disc > 0.) {
        s = max(-b-sqrt(disc),0.); float end = min(-b+sqrt(disc),sea);
        for (int i=0;i<72;i++) { float d = solid(eye+rd*s); if (d < .0015*s) { land = true; break; } s += d; if (s > end) break; }
    }
    vec3 air = sky(normalize(vec3(rd.x,.03,rd.z)),0.), c;
    float dist;
    float power = (.25+1.5*knobs.w)*(1.+.3*mood.x);
    if (land) {
        dist = s; vec3 p = eye+rd*s; int id = what; vec2 e = vec2(.004*(1.+s*.1),0.);
        vec3 n = normalize(vec3(solid(p+e.xyy)-solid(p-e.xyy),solid(p+e.yxy)-solid(p-e.yxy),solid(p+e.yyx)-solid(p-e.yyx))+1e-7);
        float moon = max(dot(n,normalize(vec3(-.55,.42,-.8))),0.), wet = 0.;
        vec3 base;
        if (id == 1) {
            float a = atan(p.z,p.x), band = smoothstep(-.06,.06,sin(p.y*2.1+.6));
            base = mix(vec3(.62,.62,.6),mix(vec3(.5,.05,.04),dye(.02)*.45,.25),band)*(.75+.35*puffs(vec2(a*3.,p.y*1.5)));
            if (p.y > 5.6) base = vec3(.07,.08,.09);
            // Small lit windows spiral up the tower.
            float turn = abs(mod(a-p.y*1.1+3.14159,2.0944)-1.0472), rise = abs(mod(p.y,1.1)-.55);
            float pane = p.y < 5.2 && p.y > 1.4 ? step(turn*length(p.xz),.085)*step(rise,.15) : 0.;
            c = base*(vec3(.14,.17,.23)+moon*vec3(.5,.6,.75));
            c += vec3(1.,.6,.22)*pane*(.7+1.6*tone(.1+.12*floor(p.y/1.1)));
            if (length(p.xz) < .62 && p.y > 5.93 && p.y < 6.78) c += beamColor()*2.2*power;
        } else {
            base = mix(vec3(.05,.05,.055),vec3(.13,.125,.12),puffs(p.xz*3.+p.y)); wet = smoothstep(1.8,.3,p.y);
            base = mix(base,vec3(.03,.06,.03),smoothstep(.5,.9,n.y)*.5*(1.-wet));
            c = base*(vec3(.09,.11,.15)+moon*vec3(.5,.6,.75));
            c += sky(reflect(rd,n),0.)*(.12+.5*wet)*pow(1.-max(dot(n,-rd),0.),2.);
            float foam = smoothstep(.55,-.05,p.y-ocean(p.xz,4))*puffs(p.xz*6.+time*.7);
            c += vec3(.5,.56,.6)*foam*.55;
        }
        c += base*vec3(.6,.66,1.)*(bolt+powers.x)*.35*max(n.y*.5+.5,0.);
        c += base*beamColor()*max(dot(n,normalize(LAMP-p)),0.)*exp(-length(LAMP-p)*.5)*.8*power*(1.-float(id));
    } else if (sea < 1e3) {
        dist = sea; vec3 p = eye+rd*sea; float e = .012+sea*.0025;
        float h = ocean(p.xz,sea < 25. ? 20 : 13), hx = ocean(p.xz+vec2(e,0),sea < 25. ? 20 : 13), hz = ocean(p.xz+vec2(0,e),sea < 25. ? 20 : 13);
        vec3 n = normalize(vec3((h-hx)/e,1.,(h-hz)/e)); n = normalize(mix(n,vec3(0,1,0),.65*(1.-exp(-sea*.02))));
        vec3 r = reflect(rd,n); r.y = abs(r.y);
        float f = .03+.97*pow(1.-max(dot(n,-rd),0.),5.), lift = clamp(h/swell+.5,0.,1.3);
        vec3 body = mix(vec3(.008,.03,.045),mix(vec3(.04,.24,.25),dye(.5)*.24,.3),pow(lift,2.)*.8);
        c = mix(body,sky(r,0.),f);
        // Foam streaks on the crests and churns around the rock.
        float shore = exp(-max(length(p.xz)-2.7,0.)*1.1), crest = smoothstep(.55,.95,lift+.35*(puffs(p.xz*1.3)-.5)+.3*powers.y*rogue(p.xz)*.3);
        float lace = puffs(p.xz*vec2(3.1,2.7)+vec2(tide*.3,0.)); float foam = clamp(crest*smoothstep(.36,.66,lace)+shore*smoothstep(.28,.6,lace+.1*sin(tide-length(p.xz)*3.)),0.,1.);
        c = mix(c,vec3(.6,.68,.74)*(.45+.6*n.y),foam*.8);
        // Light from the beam on the water, and the lamp's own long reflection.
        c += beamColor()*beam(vec3(p.x,LAMP.y+.0,p.z))*(.06+.5*foam+.6*f)*1.3*power*exp(-sea*.012);
        c += beamColor()*pow(max(dot(r,normalize(LAMP-p)),0.),90.)*.8*power;
        vec3 glow = mix(vec3(.05,.8,1.),dye(.5),.45);
        float ring = echo(length(p.xz),5.,.5);
        c += glow*(ring*.12*(.2+foam+f)+powers.z*(foam*1.5+.22*pow(lift,3.)+.5*tone(clamp(length(p.xz)*.035,0.,.9))*smoothstep(.45,.75,lace)));
        c += vec3(.6,.66,1.)*(bolt+powers.x)*(.05+.2*f+.25*foam);
    } else { dist = 90.; c = sky(rd,1.); }
    if (dist < 89.) c = mix(c,air,1.-exp(-pow(dist*.0125,1.5)));
    // Rain and spray catch the beam.
    // Add up the light scattered toward us wherever this line of sight runs through the beam. The lens keeps
    // the beam narrow, so perspective draws it to a point while the rain slowly swallows it.
    vec3 axis = vec3(cos(sweep),0.,sin(sweep)), gap = LAMP-eye;
    float lean = dot(axis,rd), slant = max(1.-lean*lean,1e-5), when = (dot(gap,rd)-lean*dot(gap,axis))/slant;
    float half_ = 6.*spread(abs(when*lean-dot(gap,axis)))/sqrt(slant), from = clamp(when-half_,0.,dist), to = clamp(when+half_,0.,min(dist,120.));
    float sum = 0.;
    if (to > from) {
        const int N = 20; float part = (to-from)/float(N);
        for (int i=0;i<N;i++) {
            float x = from+(float(i)+.5)*part; vec3 at = eye+rd*x;
            sum += beam(at)*exp(-x*.026)*(.68+.76*puff(at.xz*.3+vec2(time*.5,at.y*.6)));
        }
        sum *= part*.62;
    }
    c += beamColor()*sum*.75*power;
    float lampGap = length(cross(LAMP-eye,rd)); if (!land || s > length(LAMP-eye)-.7) c += beamColor()*(exp(-lampGap*2.6)*.5+exp(-lampGap*.7)*.09)*power*(.8+.5*pow(abs(dot(normalize(eye.xz),vec2(cos(sweep),sin(sweep)))),24.)*3.);
    for (int k=0;k<3;k++) {
        float z = 1.+float(k)*.8; vec2 g = vec2(q.x*13.*z+q.y*(1.6+.4*float(k)),q.y*1.5*z+time*(5.5+float(k)));
        float drop = hash2(floor(g)+float(k)*31.), x = abs(fract(g.x)-.5);
        c += vec3(.5,.6,.72)*step(.82-.3*knobs.x,drop)*smoothstep(.06,0.,x)*smoothstep(0.,.5,fract(g.y))*smoothstep(1.,.7,fract(g.y))*(.022+.12*(bolt+powers.x)+.05*sum);
    }
    c *= 1.-.45*dot(uv-.5,uv-.5);
    color = vec4(max(c,0.),1.);
}
"""


class Storm:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.wind = self.swell = None
        self.age = self.tide = self.sweep = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key = frame.seed
            self.age, self.tide, self.sweep = 0., frame.seed * 300., frame.seed * math.tau
        step = self.ears.hear(frame)
        wind, swell = .7 + .9 * frame.knobs[0], 1.1 + 3.4 * frame.knobs[1]
        self.wind = wind if self.wind is None else kit.approach(self.wind, wind, step, .9)
        self.swell = swell if self.swell is None else kit.approach(self.swell, swell, step, .9)
        self.age += step
        self.tide += step * self.wind
        self.sweep += step * .55
        return step

    def camera(self):
        turn = self.key * math.tau + .032 * self.age
        far = 13.5 + 2.5 * math.sin(self.age * .041)
        eye = np.array([far * math.sin(turn), 3.1 + .7 * math.sin(self.age * .057), far * math.cos(turn)])
        return kit.view_basis(eye, [1.6 * math.sin(self.age * .03), 3.5, 0.], (.05 * math.sin(self.age * .23), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        # Distant lightning now and then, swelling and fading instead of flashing.
        beat = math.fmod(frame.time * .21, 1.)
        bolt = 0. if frame.gentle else .5 * math.exp(-((beat - .5) / .06) ** 2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd),
                      tide=self.tide, sweep=self.sweep, swell=self.swell, bolt=bolt, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return Storm(ctx, folder)
