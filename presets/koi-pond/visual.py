"""Looking down into a clear pond: koi glide between lotus leaves over a bed of pebbles."""

import math

import numpy as np

import kit

KOI = 13

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec4 fish[%d], trait[%d];    // fish: place, heading, bend. trait: size, stroke, pattern, depth
uniform vec2 pan;
uniform float bloom_, rain;
out vec4 color;
const vec2 SUN = vec2(-.55,.62);
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
vec2 hash22(vec2 p) { vec3 q = fract(vec3(p.xyx)*vec3(.1031,.103,.0973)); q += dot(q,q.yzx+33.33); return fract((q.xx+q.yz)*q.zy); }
float puff(vec2 p) { vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
    return mix(mix(hash2(i),hash2(i+vec2(1,0)),f.x),mix(hash2(i+vec2(0,1)),hash2(i+1.),f.x),f.y); }
float cloud(vec2 p) { return .55*puff(p)+.28*puff(p*2.03+3.)+.17*puff(p*4.1+7.); }
// Nearest and second-nearest stone, and which stone it is.
vec4 stones(vec2 p) {
    vec2 i = floor(p), f = fract(p), id = vec2(0.); float a = 9., b = 9.;
    for (int y=-1;y<=1;y++) for (int x=-1;x<=1;x++) { vec2 g = vec2(x,y), o = g+.15+.7*hash22(i+g)-f; float d = dot(o,o)*(.8+.4*hash2(i+g+7.)); if (d < a) { b = a; a = d; id = i+g; } else if (d < b) b = d; }
    return vec4(sqrt(a),sqrt(b),id);
}
// Slope of the water. Every kick sends a ring from the middle; rain drops its own.
vec2 slope(vec2 p) {
    vec2 g = .05*vec2(cos(p.x*3.1+p.y*1.7+time*.8)+.6*cos(p.x*7.+time*1.3-p.y*3.),sin(p.y*3.7-p.x*1.3+time*.7)+.6*sin(p.y*6.3+time*1.1+p.x*2.));
    vec2 o = p-pan*.6; float d = length(o)+1e-3; vec4 gap = d-echoes*.62, power = exp(-echoes*.75)*smoothstep(0.,.15,echoes);
    g += o/d*dot(cos(gap*34.)*exp(-gap*gap*42.),power)*(.12+.5*knobs.y);
    float drops = .16+.84*rain;
    for (int k=0;k<3;k++) { float f = float(k), size = .42+.17*f, clock = time*(.55+.13*f)+f*.33; vec2 c = floor(p/size+f*.31); float h = hash2(c+f*19.), go = fract(clock+h), id = floor(clock+h);
        vec2 r = hash22(c+id*7.3+f*31.); if (r.x > drops*(.35+.55*knobs.y+.4*rain)) continue; vec2 w = p-(c-f*.31+.3+.4*r)*size; float l = length(w)+1e-3, x = l-go*size*.42;
        g += w/l*cos(x*95.)*exp(-x*x*900.)*(1.-go)*(1.-go)*.4*smoothstep(size*.5,size*.35,l); }
    return g;
}
float seg(vec2 p, vec2 a, vec2 b) { p -= a; b -= a; return length(p-b*clamp(dot(p,b)/dot(b,b),0.,1.)); }
// One koi. Returns its cover; `c` becomes its color.
float koi(vec2 p, vec4 f, vec4 t, out vec3 c, out float shade) {
    c = vec3(0.); shade = 0.; vec2 q = p-f.xy; if (dot(q,q) > t.x*t.x*1.7) return 0.; float a = -f.z; q = vec2(q.x*cos(a)-q.y*sin(a),q.x*sin(a)+q.y*cos(a))/t.x;
    // The body follows a traveling wave, stronger toward the tail.
    float back = clamp(.55-q.x,0.,1.7), sway = back*back*(.085*sin(t.y-back*3.3)+.17*f.w); q.y -= sway; float u = (.62-q.x)/1.2;
    float wide = .172*pow(max(sin(clamp(u,0.,1.)*2.75+.32),0.),.8)*(1.-.55*u); float body = u < 0. || u > 1. ? 9. : abs(q.y)-wide; body = min(body,length((q-vec2(.5,0.))*vec2(.82,1.))-.115);
    // Fins and a veil of a tail.
    vec2 m = vec2(q.x,abs(q.y)); float beat = .1*sin(t.y*.5+t.z*9.); vec2 w = m-vec2(.27,.1); w = vec2(w.x*.55+w.y*.83,w.y*.55-w.x*.83+beat*w.x); float fan = length(w*vec2(1.,1.9)-vec2(.13,.0))-.145; fan = max(fan,-w.x-.02);
    vec2 v = m-vec2(-.12,.07); v = vec2(v.y*.8-v.x*.6,v.x*.8+v.y*.6); fan = min(fan,length(v*vec2(1.,2.1)-vec2(.05,0.))-.075);
    float tx = -q.x-.5, tail = max(abs(q.y)-.035-.46*tx*(1.2-.9*tx),max(-tx,tx-.4+.13*smoothstep(.11,.0,abs(q.y)))); float veil = min(fan,tail);
    float soft = .012+.5*fwidth(q.x); float solid = smoothstep(soft,-soft,body), thin = smoothstep(soft,-soft,veil); shade = max(solid,thin*.5); if (shade < .001) return 0.;
    float k = t.z*17.; vec2 z = vec2(q.x*2.6+k*3.,q.y*4.2+k*7.); float patch_ = cloud(z*1.25), ink = cloud(z*1.9+31.); float kind = fract(k*1.37);
    vec3 pearl = vec3(1.,.95,.88), fire = mix(vec3(1.,.27,.05),dye(.02),.15+.8*abs(knobs.z-.5)), gold = mix(vec3(1.,.68,.17),dye(.1),.15+.8*abs(knobs.z-.5)), night = vec3(.045,.05,.075);
    vec3 b = kind < .4 ? mix(pearl,fire,smoothstep(.47,.53,patch_)) : kind < .62 ? mix(mix(pearl,fire,smoothstep(.45,.51,patch_)),night,smoothstep(.59,.64,ink)) : kind < .8 ? gold*(.85+.3*patch_) : kind < .92 ? mix(fire,night,smoothstep(.5,.56,ink)) : pearl;
    vec2 sc = vec2(q.x*30.,q.y*30.); sc.x += .5*mod(floor(sc.y),2.); vec2 sf = fract(sc)-.5; float scale = smoothstep(.62,.2,length(sf+vec2(.18,0.))); float round_ = sqrt(clamp(-body/max(wide,.02),0.,1.));
    b *= (.5+.62*round_)*(.86+.24*scale*smoothstep(.42,.3,q.x)); b += vec3(1.,.97,.9)*pow(max(1.-abs(q.y+.028)/.05,0.),2.)*.24*solid;
    b *= 1.-.45*smoothstep(.02,.0,abs(q.y))*step(-.35,q.x)*step(q.x,.22);
    float eyeD = length(m-vec2(.565,.082)); b = mix(b,vec3(.02),smoothstep(.022,.015,eyeD)); b *= 1.-.25*smoothstep(.012,0.,abs(length(m-vec2(.62,.0))-.23))*step(q.x,.5);
    vec3 veilC = mix(b,pearl*mix(vec3(1.),fire,.3),.45)*(.62+.38*sin(atan(m.y-.02,-q.x-.35+.9*step(-.45,q.x))*46.));
    c = mix(veilC,b,solid); return max(solid,thin*.62);
}
// A lotus: rings of pointed petals that open as `open_` grows.
vec4 lotus(vec2 q, float size, float seed_, float open_) {
    vec4 c = vec4(0.); float r = length(q)/size; if (r > 1.25) return c; float a = atan(q.y,q.x)+seed_*9.;
    for (int k=0;k<4;k++) {
        float f = float(k), many = 9.-f, reach = (1.-.21*f)*mix(.5,1.06,open_), x = (a+f*.37)/TAU*many, id = floor(x), y = (fract(x)-.5)*TAU/many*r, tip = r/reach; if (tip > 1.) continue;
        float wide = .27*pow(max(sin(pow(tip,.75)*3.05),0.),.75)*(1.-.12*f), d = abs(y)-wide; float in_ = smoothstep(.02,-.015,d); vec3 petal = mix(vec3(1.,.9,.93),mix(vec3(1.,.36,.6),dye(.9),.3),smoothstep(.25,1.,tip)*.85);
        petal *= .62+.12*f+.3*smoothstep(0.,.8,tip)-.22*smoothstep(-.06,0.,d)-.1*pow(abs(y)/max(wide,.01),2.); petal += .05*sin(y*150.)*(1.-tip); petal += vec3(1.,.8,.6)*.16*tone(.1+.2*f+.4*seed_);
        c = mix(c,vec4(petal,1.),in_);
    }
    float heart = smoothstep(.17,.15,r*mix(1.6,1.,open_)); c = mix(c,vec4(vec3(1.,.8,.25)*(.65+.45*puff(q/size*40.))*(1.+.8*bloom_),1.),heart*smoothstep(.2,.6,open_)); return c;
}
void main() {
    float aspect = resolution.x/resolution.y; vec2 q = (uv-.5)*vec2(aspect,1.), p = q*2.*(1.-.12*q.y)+pan; float sunny = .4+1.2*knobs.w;
    vec2 g = slope(p), bed = p+g*.17; vec3 c;
    // Pebbles, silt and weed on the bottom.
    vec4 s = stones(bed*6.5), s2 = stones(bed*15.+9.); float gap = s.y-s.x, big = hash2(s.zw+3.); vec3 stone = mix(vec3(.2,.19,.16),vec3(.42,.37,.29),big)*mix(vec3(1.),dye(big)*1.3,.1); stone *= .55+.5*smoothstep(0.,.3,gap)+.25*(cloud(bed*30.)-.5);
    vec3 small = mix(vec3(.16,.16,.13),vec3(.36,.33,.27),hash2(s2.zw))*(.5+.6*smoothstep(0.,.3,s2.y-s2.x)); c = mix(small,stone,smoothstep(.06,.13,gap)*step(.3,big));
    float deep = cloud(bed*.75+11.); c = mix(c,vec3(.07,.1,.05),smoothstep(.5,.75,cloud(bed*1.7+5.))*.65);
    vec3 water = mix(vec3(.02,.13,.12),dye(.5)*.14,.25); c = mix(c*vec3(.72,.95,.85),water,.35+.5*deep);
    // Sunlight focused by the surface dances over the bottom.
    vec2 w = bed*2.7+g*.8+.35*vec2(sin(bed.y*4.+time*.5),cos(bed.x*4.4-time*.43)); vec4 v1 = stones(w+vec2(time*.11,-time*.07)), v2 = stones(w*1.37+4.+vec2(-time*.09,time*.1)); float web = pow(max(1.-(v1.y-v1.x)*1.5,0.),4.)+pow(max(1.-(v2.y-v2.x)*1.5,0.),4.); web += .6*pow(max(1.-(v1.y-v1.x),0.)*max(1.-(v2.y-v2.x),0.),3.);
    c *= .85*sunny+.15; c += vec3(1.,.95,.72)*web*.1*sunny*(.55+.9*mood.x)*(1.-.5*deep);
    // Shadows first, so fish swim above them.
    float shadow = 0., sh; vec3 dummy; vec2 off = -SUN*.1;
    for (int i=0;i<%d;i++) { vec2 z = bed-off*(.6+trait[i].w); vec2 o = z-fish[i].xy; if (dot(o,o) > trait[i].x*trait[i].x*1.7) continue; koi(z,fish[i],trait[i],dummy,sh); shadow = max(shadow,sh); }
    c *= 1.-.55*shadow;
    for (int i=0;i<%d;i++) {
        vec3 b; vec2 z = p+g*.1*(.4+trait[i].w); float level = tone(.05+.85*float(i)/float(%d)), cover = koi(z,fish[i],trait[i],b,sh); if (cover < .001) continue;
        b = b*(.42+.72*sunny*(1.-.35*trait[i].w)+.55*level)+vec3(1.,.95,.75)*web*.045*sunny; c = mix(c,mix(b,water*1.5,.12+.3*trait[i].w),cover);
    }
    // The surface: sky, glints and rings of light.
    vec3 n = normalize(vec3(-g*.75,1.)); float glint = pow(max(dot(n,normalize(vec3(SUN*.42,1.))),0.),420.); c += vec3(.36,.5,.62)*(.075+.34*pow(1.-n.z,.6))*(.5+.5*sunny)+vec3(1.,.95,.82)*glint*1.6*sunny; c += vec3(.75,.9,1.)*max(dot(g,SUN),0.)*.33*sunny;
    // Leaves and flowers float on top. Rings on the water rock them gently.
    float cell = 1.05; vec2 base = floor(p/cell); float pads = 0.; vec3 leaf = vec3(0.); vec4 flowers = vec4(0.); float dark = 0.;
    for (int y=-1;y<=1;y++) for (int x=-1;x<=1;x++) for (int k=0;k<3;k++) {
        vec2 i = base+vec2(x,y); vec2 h = hash22(i*1.7+float(k)*13.1), h2 = hash22(i+float(k)*5.7+40.); if (cloud(i*.63+2.)+.13*h2.y < .53) continue;
        vec2 at = (i+.5+.75*(h-.5))*cell; at += .014*vec2(sin(time*.5+h.x*9.),cos(time*.43+h.y*9.))+g*.03; float size = (.13+.17*h2.x)*(k == 0 ? 1.15 : .8); vec2 o = p-at, shade = o-off*.75; float r = length(o); if (r > size*1.25+.1) continue;
        dark = max(dark,smoothstep(size*1.05,size*.85,length(shade))*.62);
        float turn = h.x*TAU, a = mod(atan(o.y,o.x)-turn+3.14159,TAU)-3.14159, notch = abs(a)*r-(r*.17+.002), edge = r-size*(1.+.02*sin(a*9.+h.y*7.)); float pad = smoothstep(.006,-.004,max(edge,-notch));
        if (pad > 0. && pads < 1.) { float vein = pow(abs(cos(a*8.5)),30.)*smoothstep(size,.0,r)+smoothstep(.02,0.,r); vec3 green = mix(vec3(.08,.26,.09),vec3(.24,.46,.13),h2.y); green = mix(green,vec3(.45,.24,.12),smoothstep(.75,1.,r/size)*.45*h.y); green *= .72+.32*cloud(o*26.)+.25*dot(o/size,SUN); green += vec3(.25,.4,.14)*vein*.42; green += vec3(.6,.8,.65)*.2*smoothstep(.012,0.,abs(edge+.005));
            float bead = 0.; vec2 dq = fract(o*13.+h)-.5; float dh = hash2(floor(o*13.+h)+h2); bead = smoothstep(.17*dh,.1*dh,length(dq-.25*(vec2(dh,fract(dh*17.))-.5)))*step(.72-.35*rain,dh); green += vec3(.8,1.,.95)*bead*(.12+.8*smoothstep(.09,.0,length(dq-.25*(vec2(dh,fract(dh*17.))-.5)-SUN*.06)));
            leaf = mix(green*(.42+.85*sunny)*(1.+.35*mood.x),leaf,pads); pads = max(pads,pad); }
        if (k == 0 && h.y > .32) { float open_ = clamp(.42+.35*sin(time*.07+h.x*9.)+.25*mood.z+bloom_,.12,1.1); vec2 fo = o-vec2(.02,.03); float fs = size*.72*(1.+.14*bloom_); vec4 l = lotus(fo,fs,h2.x,open_); float under = smoothstep(fs*1.25,fs*.5,length(fo-off*.4)); leaf *= 1.-.45*under*(1.-l.a); l.rgb *= (.5+.72*sunny); flowers = mix(flowers,l,l.a); flowers.rgb += vec3(1.,.6,.7)*bloom_*.16*exp(-dot(fo,fo)/(fs*fs)*1.6); }
    }
    c *= 1.-dark*(1.-pads); c = mix(c,leaf,pads); c = c*(1.-flowers.a)+flowers.rgb;
    // Petals drift across.
    for (int i=0;i<16;i++) { float f = float(i); vec2 at = vec2(hash(f)*4.4,hash(f+20.)*3.)+time*vec2(.02+.012*hash(f+3.),.009); at = pan+mod(at-pan,vec2(4.4,3.))-vec2(2.2,1.5); at += g*.03; vec2 o = (p-at)*rot(f*2.+time*.09*(hash(f+7.)-.5)); float d = length(o*vec2(1.,1.75)+vec2(0.,.35*o.x*o.x*18.))-.028; c *= 1.-.3*smoothstep(.015,-.01,length((p-at-off*.25)*1.2)-.026); c = mix(c,mix(vec3(1.,.72,.8),vec3(1.,.93,.95),smoothstep(-.03,.03,o.x))*(.42+.7*sunny),smoothstep(.004,-.003,d)); }
    c *= 1.-.65*dot(q/vec2(aspect,1.),q/vec2(aspect,1.))*1.2; color = vec4(max(c,0.),1.);
}
""".replace("%d", str(KOI))


class KoiPond:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.dance = self.bloom = self.rain = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
        except BaseException:
            self.release()
            raise

    def pan(self):
        return np.array([1.6 * math.sin(self.s * .043), 1.1 * math.sin(self.s * .031 + 1.)]) + self.home

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key = frame.seed
            rng = np.random.default_rng(int(frame.seed * (1 << 30)))
            self.s, self.home = 0., rng.uniform(-40, 40, 2)
            self.place = self.pan() + rng.uniform([-1.8, -1.], [1.8, 1.], (KOI, 2))
            self.heading, self.bend = rng.uniform(0, 6.283, KOI), np.zeros(KOI)
            self.size, self.pattern = rng.uniform(.2, .36, KOI), rng.random(KOI)
            self.depth = np.sort(rng.random(KOI))[::-1]
            self.speed, self.stroke = rng.uniform(.1, .19, KOI), rng.uniform(0, 6.283, KOI)
            self.whim = rng.uniform(0, 100, KOI)
        step = self.ears.hear(frame)
        pace = .1 + 1.3 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.s += step * self.pace
        self.rain = kit.approach(self.rain, frame.powers[0], step, .6)
        self.dance = kit.approach(self.dance, frame.powers[1], step, .8)
        self.bloom = kit.approach(self.bloom, frame.powers[2], step, 1.)
        self._swim(step)

    def _swim(self, step):
        """Each koi wanders, stays in view and keeps its distance. During a dance they all circle."""
        self.whim += step
        steer = .55 * np.sin(self.whim * .37) + .45 * np.sin(self.whim * .83 + 2.)
        offset = self.pan() - self.place
        far = np.linalg.norm(offset / [1.75, 1.], axis=1)
        turn = lambda angle: np.angle(np.exp(1j * (angle - self.heading)))
        steer += np.clip((far - .7) * 4., 0, 3.) * np.sin(turn(np.arctan2(offset[:, 1], offset[:, 0])))
        apart = self.place[:, None] - self.place[None]
        gap = np.linalg.norm(apart, axis=2) + np.eye(KOI) * 9
        push = (apart * np.clip(.42 - gap, 0, None)[..., None]).sum(axis=1) * 9
        steer += np.sin(turn(np.arctan2(push[:, 1], push[:, 0]))) * np.minimum(1., np.linalg.norm(push, axis=1))
        ring = np.linalg.norm(offset, axis=1)
        around = np.arctan2(-offset[:, 1], -offset[:, 0]) + np.pi / 2 + np.clip((ring - .35 - .45 * self.depth) * 1.7, -1.1, 1.1)
        steer = steer * (1 - self.dance) + 2.6 * np.sin(turn(around)) * self.dance
        self.bend = kit.approach(self.bend, np.clip(steer, -1.7, 1.7), step, .55)
        self.heading += self.bend * step * (.75 + .5 * self.dance)
        speed = self.speed * (.6 + .8 * self.pace) * (1 + 1.1 * self.dance)
        self.place += np.column_stack((np.cos(self.heading), np.sin(self.heading))) * (speed * step)[:, None]
        self.stroke += step * (1.6 + 16 * speed)

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        heard = self.ears.listen(frame, target, audio)
        program = self.view.program
        for name, value in (("fish", np.column_stack((self.place, self.heading, self.bend))),
                            ("trait", np.column_stack((self.size, self.stroke % (4 * math.pi), self.pattern, self.depth)))):
            if name in program:
                program[name].write(value.astype("f4").tobytes())
        kit.set_frame(program, frame, pan=tuple(self.pan()), bloom_=self.bloom, rain=self.rain, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return KoiPond(ctx, folder)
