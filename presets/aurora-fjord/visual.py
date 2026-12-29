"""A still fjord between snowbound mountains, under curtains of northern light."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, solar, fall_, dawn;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
vec3 stars(vec3 d, float size) {
    vec3 c = vec3(0.); for (int k=0;k<3;k++) { float f = float(k); vec3 g = d*(38.+40.*f), i = floor(g), o = fract(g)-.5; float h = hash3(i+f*9.); if (h < .94) continue; o -= (vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.6; float r = length(o-d*dot(o,d)), big = pow(fract(h*911.),7.); c += mix(vec3(.65,.8,1.),vec3(1.,.75,.5),fract(h*47.))*exp(-r*r*(1500.-900.*big)/size)*(.3+2.2*big)*(.7+.7*tone(fract(h*7.)*.9)); } return c;
}
float grain() { return fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))); }
const vec3 MOON = normalize(vec3(-.62,.42,-.25));
float ridge(float v) { return 1.-abs(2.*v-1.); }
// The mountains: sharp crests with spurs, cut by the valley that the sea has filled.
float land(vec2 p, int fine) {
    float side = abs(p.x-1.6*sin(p.y*.085)-.6*sin(p.y*.21+1.)), wall = smoothstep(1.7,8.,side), far = smoothstep(0.,1.,puff(vec3(p*.085,3.))*1.5-.3); if (side < 1.2) return -.3; vec2 q = p*.23; float h = 0., a = .62, sharp = 1.;
    for (int i=0;i<fine;i++) { float r = ridge(puff(vec3(q,float(i)*2.7+1.))); r *= r; h += a*r*sharp; sharp = mix(1.,clamp(r*1.7,0.,1.),.75); q = mat2(1.62,1.21,-1.21,1.62)*q+3.7; a *= .5; }
    return h*(1.1+3.6*wall+1.8*far*wall)*(.55+.9*knobs.y)*smoothstep(1.2,3.4,side)-.12+.1*wall;
}
vec3 green() { return mix(vec3(.12,1.,.5),dye(.38),.35); }
vec3 violet() { return mix(vec3(.55,.2,.95),dye(.77),.35); }
// Thin folded sheets, summed through their height: a crisp green hem below and long rays above.
vec3 curtains(vec3 d, float jitter) {
    if (d.y < .002) return vec3(0.); vec3 sum = vec3(0.); float t = s_*.11; for (int i=0;i<26;i++) {
        float h = (float(i)+jitter)/26., reach = (1.+h*1.25)/(d.y+.13); vec2 p = d.xz*reach; p += .5*vec2(sin(p.y*.9+t*1.3),cos(p.x*.8-t)); float bend = p.y*.5+.8*sin(p.x*.62+t)+.35*sin(p.x*1.9-t*1.5)+.8*(puff(vec3(p*.7,t*.8))-.5), sheet_ = abs(fract(bend*.5)-.5)*2., line = exp(-sheet_*(17.-8.*solar))+.07*exp(-sheet_*3.);
        float rays = .2+1.15*smoothstep(.3,.75,puff(vec3(p.x*7.+t*2.,bend*1.5,2.))*.6+puff(vec3(p.x*19.-t*3.,bend*2.,5.))*.4), level = tone(clamp(.06+.8*(.5+.5*sin(p.x*.55)),0.,1.)), fall = exp(-h*(3.6-1.9*solar))*smoothstep(0.,.05,h);
        vec3 ink = mix(green(),violet(),smoothstep(.12,.72,h)); ink = mix(ink,vec3(1.,.12,.2),solar*smoothstep(.35,.9,h)*.75); sum += ink*line*rays*fall*(.4+1.3*level+.25*mood.x);
    } sum *= (.55+.35*knobs.x+.2*solar)*smoothstep(.0,.1,d.y); return sum/(1.+.55*max(sum.r,max(sum.g,sum.b)));
}
vec3 heavens(vec3 d, float jitter) {
    float y = max(d.y,0.); vec3 c = mix(vec3(.016,.036,.075),vec3(.003,.006,.02),smoothstep(0.,.55,y)); c += dawn*(vec3(1.,.42,.16)*exp(-y*6.-abs(d.x+.1)*1.1)*1.2+vec3(.32,.2,.48)*exp(-y*2.4)*.6); float band = exp(-pow(dot(d,normalize(vec3(.75,.5,-.42)))*3.4,2.)); c += vec3(.16,.17,.26)*band*pow(cloud(d*5.),2.)*1.9*(1.-.8*dawn);
    c += stars(d,1.4)*(1.8+1.4*band)*(1.-.8*dawn)*smoothstep(.0,.12,y); c += curtains(d,jitter)*(1.-.5*dawn);
    if (fall_ > .003) for (int i=0;i<7;i++) { float f = float(i), v = time*(.3+.12*hash(f))+hash(f+3.), id = floor(v), u = fract(v); vec3 a = normalize(vec3(2.4*hash(id+f*7.)-1.2,.35+.5*hash(id+f*3.),1.)), w = normalize(vec3(-.8+.3*hash(f),-.42,0.)); vec3 b = a+w*u*1.1, e = d/max(d.z,.2)-b/max(b.z,.2); float along = clamp(dot(e.xy,-w.xy),0.,.32*smoothstep(0.,.3,u)), gap = length(e.xy+w.xy*along); c += fall_*vec3(.8,.93,1.)*(exp(-gap*700.)*2.5+exp(-gap*130.)*.35)*exp(-along*9.)*sin(3.1416*u)*step(.2,d.z); }
    return c;
}
float find(vec3 o, vec3 d, float t, float far, int n) { float h = 0.; for (int i=0;i<n;i++) { vec3 p = o+d*t; h = p.y-land(p.xz,4); if (h < .0025*t) return t; t += clamp(h*.42,.02+.004*t,1.6); if (t > far || p.y > 7.5) break; } return 1e3; }
vec3 rock(vec3 p, vec3 rd, float t) {
    float e = .006+.0022*t; int f = t < 14. ? 8 : 7; float h = land(p.xz,f); vec3 n = normalize(vec3(h-land(p.xz+vec2(e,0.),f),e,h-land(p.xz+vec2(0.,e),f))); float grit = puff(vec3(p.xz*9.,p.y*9.)), steep = 1.-n.y, snow = smoothstep(.62,.38,steep+.3*(grit-.5)-.05*p.y+.12)*smoothstep(-.02,.12,p.y+.1*(grit-.5));
    vec3 stone = mix(vec3(.05,.055,.065),vec3(.13,.12,.115),puff(vec3(p.x*2.,p.y*14.+3.*grit,p.z*2.))), base = mix(stone,vec3(.8,.86,.95),snow); float moon = max(dot(n,MOON),0.), shade = 1.; if (moon > 0.) { float s = .06+.02*t; for (int i=0;i<7;i++) { vec3 q = p+MOON*s; shade = min(shade,clamp(.5+(q.y-land(q.xz,4))*5./s,0.,1.)); s *= 1.75; } }
    vec3 sky_ = green()*(.17+.2*mood.x+.35*tone(.2)+.45*solar)*(.35+.65*n.y); vec3 c = base*(vec3(.42,.55,.85)*moon*shade*.95+vec3(.035,.055,.1)*(.6+.4*n.y)+sky_*.75+dawn*(vec3(1.,.5,.28)*max(dot(n,normalize(vec3(.3,.22,1.))),0.)*1.1+vec3(.12,.1,.16))); c += snow*pow(max(dot(n,normalize(MOON-rd)),0.),40.)*vec3(.5,.6,.8)*.25*shade;
    vec3 mist = vec3(.02,.05,.085)+green()*.022+dawn*vec3(.36,.18,.14); return mix(c,mist,1.-exp(-t*.026-t*.05*exp(-p.y*2.2)));
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.25+q.x*right+q.y*up), c; float g = grain(), sea = rd.y < 0. ? -eye.y/rd.y : 1e3, t = find(eye,rd,.6,min(sea,46.),92);
    if (t < 900.) c = rock(eye+rd*t,rd,t);
    else if (sea < 900.) {
        // Black, nearly still water. Ripples lengthen the reflections toward us.
        vec3 p = eye+rd*sea; float calm = (.35+1.3*(1.-knobs.w))*.03, fade = 1./(1.+sea*.06); vec2 w = p.xz; vec2 r = vec2(puff(vec3(w*vec2(1.7,3.1),s_*.16))-puff(vec3(w*vec2(1.7,3.1)+vec2(.15,0.),s_*.16)),puff(vec3(w*vec2(1.7,3.1),s_*.16))-puff(vec3(w*vec2(1.7,3.1)+vec2(0.,.15),s_*.16)))*2.2+vec2(puff(vec3(w*vec2(6.,11.),s_*.4))-.5,puff(vec3(w*vec2(6.,11.)+7.,s_*.4))-.5)*.5; r += normalize(w-eye.xz-vec2(0.,5.)+1e-4)*sin(length(w-eye.xz-vec2(0.,5.))*7.-s_*2.)*echo(length(w-eye.xz-vec2(0.,5.)),2.2,.9)*.35;
        vec3 n = normalize(vec3(r.x*calm*fade,1.,r.y*calm*fade*2.)), m = reflect(rd,n); m.y = abs(m.y)+.002; float k = find(p,m,.15,34.,46); vec3 s = k < 900. ? rock(p+m*k,m,k+sea) : heavens(m,g); float f = .06+.94*pow(1.-max(dot(n,-rd),0.),2.2); c = s*f*vec3(.88,.96,1.)+vec3(.002,.008,.014);
        // Thin plates of ice drift near the shore.
        float ice = smoothstep(.56,.6,puff(vec3(w*1.3,4.))*.7+puff(vec3(w*4.1,6.))*.3)*smoothstep(.9,2.,abs(w.x-1.6*sin(w.y*.085)-.6*sin(w.y*.21+1.))); c = mix(c,(vec3(.1,.15,.22)+green()*(.05+.1*mood.x)+dawn*vec3(.4,.22,.16))*(.6+.7*puff(vec3(w*14.,1.))),ice*.75*exp(-sea*.05)); c = mix(c,vec3(.02,.05,.085)+green()*.022+dawn*vec3(.36,.18,.14),1.-exp(-sea*.02));
    } else c = heavens(rd,g);
    c = c/(1.+.12*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class AuroraFjord:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.solar = self.fall_ = self.dawn = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
            self.fog = kit.noise_volume(self.gl)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.age = frame.seed, frame.seed * 120., frame.seed * 90.
        step = self.ears.hear(frame)
        pace = .1 + .3 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.solar = kit.approach(self.solar, frame.powers[0], step, 1.4)
        self.fall_ = kit.approach(self.fall_, frame.powers[1], step, 0.9)
        self.dawn = kit.approach(self.dawn, frame.powers[2], step, 2.2)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        z, s = self.s, self.age
        x = 1.6 * math.sin(z * .085) + .6 * math.sin(z * .21 + 1.)
        ahead = z + 7.
        eye = np.array([x + .25 * math.sin(s * .05), .5 + .1 * math.sin(s * .037), z])
        aim = np.array([1.6 * math.sin(ahead * .085) + .6 * math.sin(ahead * .21 + 1.) + .5 * math.sin(s * .029),
                        2.1 + .3 * math.sin(s * .041), ahead])
        return kit.view_basis(eye, aim, (.03 * math.sin(s * .043), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, solar=self.solar, fall_=self.fall_, dawn=self.dawn, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return AuroraFjord(ctx, folder)
