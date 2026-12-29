"""A battle station the size of a moon, armored all over, with a great dish that focuses its beam."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, beam_, fleet, bare;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
// How close a ray passes to a segment, how far along the ray, and where on the segment.
vec3 pass_(vec3 o, vec3 d, vec3 a, vec3 b) { vec3 u = b-a, w = o-a; float du = dot(d,u), dw = dot(d,w), s = clamp((dot(u,w)-du*dw)/max(dot(u,u)-du*du,1e-5),0.,1.), t = max(dot(a+u*s-o,d),0.); return vec3(length(o+d*t-a-u*s),t,s); }
vec3 stars(vec3 d, float size) {
    vec3 c = vec3(0.); for (int k=0;k<3;k++) { float f = float(k); vec3 g = d*(38.+40.*f), i = floor(g), o = fract(g)-.5; float h = hash3(i+f*9.); if (h < .94) continue; o -= (vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.6; float r = length(o-d*dot(o,d)), big = pow(fract(h*911.),7.); c += mix(vec3(.65,.8,1.),vec3(1.,.75,.5),fract(h*47.))*exp(-r*r*(1500.-900.*big)/size)*(.3+2.2*big)*(.7+.7*tone(fract(h*7.)*.9)); } return c;
}
const vec3 DISH = vec3(.52,.5,.69), HOME = vec3(-30.,-14.,-22.);
const vec3 SUN = vec3(.87,.24,.43);
vec2 ball(vec3 o, vec3 d, vec3 c, float r) { o -= c; float b = dot(o,d), k = b*b-dot(o,o)+r*r; return k < 0. ? vec2(1e4,-1e4) : vec2(-b-sqrt(k),-b+sqrt(k)); }
// Armor plates in rings of latitude. Each ring has a whole number of them.
vec4 plate(vec3 p, float rows) { float lat = asin(clamp(p.y,-1.,1.))/3.14159+.5, y = lat*rows, row = floor(y), count = max(floor(rows*2.*cos((row+.5-rows*.5)/rows*3.14159)/(1.+2.*hash(row+rows))),3.), x = (atan(p.z,p.x)/TAU+.5)*count; return vec4(hash2(vec2(floor(x),row)+rows*3.),min(.5-abs(fract(x)-.5),1.)*TAU/count*cos((lat-.5)*3.14159),(.5-abs(fract(y)-.5))*3.14159/rows,row); }
vec3 lamp() { return mix(vec3(1.,.8,.5),dye(.1),.25); }
vec3 armor(vec3 p, vec3 rd, float t, vec3 n, float sunlit) {
    vec4 a = plate(p,22.), b = plate(p,74.), k = plate(p,230.); float near = smoothstep(5.,1.6,t), seam = smoothstep(.004,.001,min(a.y,a.z))*.4; seam = max(seam,smoothstep(.0018,.0004,min(b.y,b.z))*.35*near);
    // Plates sit at slightly different angles, so sunlight picks them out.
    vec3 tilt = vec3(a.x-.5,b.x-.5,k.x-.5); n = normalize(n+tilt*.06+(vec3(b.x,k.x,a.x)-.5)*.16*near); float tone_ = .62+.1*a.x+.17*b.x+.24*k.x, day = max(dot(n,SUN),0.)*sunlit; vec3 base = mix(vec3(.33,.35,.385),dye(.6)*.34,.08)*tone_*(1.-seam); vec3 c = base*(vec3(1.,.95,.87)*day*1.75*(.4+1.2*knobs.w)+vec3(.012,.018,.03)+vec3(.1,.17,.27)*max(dot(n,normalize(HOME)),0.)*.55);
    // Cities line the seams and glow on the dark side.
    float block = hash2(floor(vec2(a.w,a.x*50.))), level = tone(.05+.85*b.x), night = 1.-.75*smoothstep(.0,.25,day); vec4 w = plate(p,520.); float dot_ = smoothstep(.0028,.0008,length(vec2(w.y,w.z)-vec2(.0022))); float on = step(1.-.42*(.3+knobs.y)*(.3+b.x),w.x); c += lamp()*on*dot_*(.35+1.8*level)*night*near*1.2+lamp()*step(.72,k.x)*step(.4,b.x)*.12*(.3+1.6*level)*night*(1.-.5*near)*(.4+knobs.y); c += lamp()*seam*step(.6,a.x)*(.06+.5*level)*night;
    float belt = abs(p.y); c = mix(c,c*.22+lamp()*.5*step(.55,hash2(vec2(floor(atan(p.z,p.x)*160.),floor(p.y*400.))))*night*(.25+level),smoothstep(.0165,.0145,belt)); c += lamp()*smoothstep(.004,.001,abs(belt-.016))*.2; c += mix(vec3(.3,.65,1.),dye(.58),.4)*echo(acos(clamp(dot(p,normalize(DISH)),-1.,1.))*2.,1.1,3.)*(.05+.4*seam+.25*step(.7,k.x)); return c;
}
vec3 home(vec3 c, vec3 rd) {
    vec2 h = ball(eye,rd,HOME,13.); vec3 blue = mix(vec3(.25,.52,1.),dye(.6),.2); float b = dot(HOME-eye,rd), low = length(eye+rd*b-HOME)-13.; if (h.x > 0. && h.x < 1e3) { vec3 p = (eye+rd*h.x-HOME)/13.; float day = smoothstep(-.08,.6,dot(p,SUN)), land = smoothstep(.49,.53,cloud(p*4.+2.)), sky = smoothstep(.5,.68,cloud(p*vec3(5.,8.,5.)+cloud(p*4.)*2.)); c = mix(mix(vec3(.01,.05,.13),mix(vec3(.1,.16,.05),vec3(.36,.27,.15),cloud(p*9.)),land),vec3(.85),sky*.85)*day*1.2; c += blue*pow(1.-max(dot(p,-rd),0.),3.)*day*.9; c += vec3(1.,.65,.3)*land*step(.62,cloud(p*30.))*(1.-smoothstep(0.,.1,day))*.6; } else if (b > 0.) c += blue*exp(-low*2.2)*.6*smoothstep(-.35,.5,dot(normalize(eye+rd*b-HOME),SUN)); return c;
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.5+q.x*right+q.y*up), axis = normalize(DISH), c = stars(rd,1.); float n0 = cloud(rd*4.); c += mix(vec3(.02,.03,.07),vec3(.09,.04,.07),n0)*n0*n0*.8; c = home(c,rd); float k = max(dot(rd,SUN),0.); c += vec3(1.,.95,.85)*(pow(k,2600.)*14.+pow(k,80.)*.3);
    const float FAR = 1.17, WIDE = .4; float open_ = (1.+FAR*FAR-WIDE*WIDE)/(2.*FAR); vec2 h = ball(eye,rd,vec3(0.),1.); float depth = 1e3; vec3 green = mix(vec3(.25,1.,.4),dye(.35),.3);
    if (h.x > 0. && h.x < 1e3) {
        vec3 p = eye+rd*h.x; float t = h.x, face = dot(p,axis); bool cup = face > open_; if (cup) { t = ball(eye,rd,axis*FAR,WIDE).y; p = eye+rd*t; }
        depth = t; if (cup) {
            vec3 n = normalize(axis*FAR-p); float r = acos(clamp(-dot(n,axis),-1.,1.)); vec3 u = normalize(cross(axis,vec3(0,1,0))), v = cross(axis,u); float a = atan(dot(p,v),dot(p,u)); float ribs = smoothstep(.035,.015,abs(fract(a/TAU*8.)-.5)*r), rings = smoothstep(.05,.02,abs(fract(r*9.)-.5)); vec2 g = floor(vec2(a*12.,r*26.)); float sun = max(dot(n,SUN),0.); vec3 s = p+SUN*0.; float shade = smoothstep(open_-.03,open_+.02,dot(normalize(p+SUN*ball(p,SUN,vec3(0.),1.).y),axis)); c = vec3(.4,.42,.45)*(.6+.5*hash2(g))*(1.-.45*rings)*(1.-.3*ribs)*(vec3(1.,.95,.87)*sun*shade*1.8*(.4+1.2*knobs.w)+vec3(.02,.028,.04)); c += green*(rings*.06+exp(-r*r*60.)*.35)*(.4+1.6*mood.x)+green*ribs*beam_*1.5+green*beam_*exp(-r*r*5.)*1.2; c += lamp()*step(.93,hash2(g+7.))*smoothstep(.2,.1,length(fract(vec2(a*12.,r*26.))-.5))*(.3+1.5*tone(hash2(g+3.)*.9));
        } else {
            vec3 n = p; float gone = 0.; if (bare > .002) { // Plates lift away from one side and show the decks beneath.
                float d = acos(clamp(dot(p,normalize(vec3(.8,-.5,.45))),-1.,1.)); vec4 a = plate(p,30.); gone = step(d+.5*a.x,1.05*bare); if (gone > .5) { float inner = .965-.05*floor(3.*hash(a.w+a.x)); vec2 g = ball(eye,rd,vec3(0.),inner); if (g.x < 1e3) { vec3 w = eye+rd*g.x; w /= inner; vec4 b = plate(w,60.), e = plate(w,190.); float rib = smoothstep(.011,.007,min(b.y,b.z)); c = mix(vec3(.02,.022,.028),vec3(.24,.23,.22),rib)*(.15+max(dot(w,SUN),0.)*1.2); float level = tone(.05+.85*b.x); c += mix(vec3(1.,.5,.2),dye(.05),.3)*(1.-rib)*step(.45,e.x)*(.15+1.5*level); vec3 sp = vec3(1.,.9,.7); c += sp*step(.985,hash2(vec2(floor(time*9.),e.x*99.)))*2.*bare; } else c = vec3(.1,.05,.02); } }
            if (gone < .5) c = armor(p,rd,t,n,1.); }
    }
    // Eight streams meet above the dish, then leave as one.
    if (beam_ > .003) { vec3 focus = axis*1.32, u = normalize(cross(axis,vec3(0,1,0))), v = cross(axis,u); for (int i=0;i<8;i++) { float a = (float(i)+.5)*TAU/8.; vec3 from = axis*(open_-.01)+(u*cos(a)+v*sin(a))*sqrt(1.-open_*open_)*.97, z = pass_(eye,rd,from,focus); if (z.y < depth+.02) c += green*beam_*(exp(-z.x*z.x*24000.)*2.2+exp(-z.x*z.x*900.)*.28)*(.75+.25*sin(z.z*40.-time*30.)); } vec3 z = pass_(eye,rd,focus,focus+axis*40.); float w = 1.+.12*sin(z.z*300.-time*22.); if (z.y < depth) c += beam_*(vec3(.85,1.,.9)*exp(-z.x*z.x*22000.*w)*2.2+green*exp(-z.x*z.x*1500.)*.6+green*.00022/(z.x*z.x+.003)*exp(-z.x*3.5)); float r = length(cross(focus-eye,rd)); if (dot(focus-eye,rd) < depth) c += beam_*(vec3(.9,1.,.93)*exp(-r*r*3500.)*3.+green*.0012/(r*r+.004)*exp(-r*4.)); }
    // Patrols, and the whole fleet when it is called.
    for (int i=0;i<26;i++) { float f = float(i), on = i < 5 ? 1. : fleet; if (on < .003) break; float r = 1.09+.55*hash(f+2.), v = s_*(.09+.07*hash(f))/r+f*1.7; vec3 a = normalize(vec3(hash(f+5.)-.5,.35+hash(f+8.),hash(f+11.)-.5)), u = normalize(cross(a,vec3(0,0,1))), w = cross(a,u); vec3 p0 = (u*cos(v)+w*sin(v))*r, p1 = (u*cos(v-.035)+w*sin(v-.035))*r; vec3 z = pass_(eye,rd,p0,p1); if (z.y > depth) continue; float s = 1./(z.y*z.y+.1); c += on*(vec3(.95,.97,1.)*exp(-z.x*z.x*60000.*s*3.)*(1.-z.z)*1.6+mix(vec3(.4,.7,1.),dye(.55),.4)*exp(-z.x*z.x*9000.*s*3.)*exp(-z.z*4.)*.6)*(.4+1.2*tone(fract(f*.13)*.9)); }
    c = c/(1.+.12*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class BattleMoon:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.beam_ = self.fleet = self.bare = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
            self.fog = kit.noise_volume(self.gl)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.age = frame.seed, frame.seed * 300., frame.seed * 90.
        step = self.ears.hear(frame)
        pace = .1 + 1. * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.beam_ = kit.approach(self.beam_, frame.powers[0], step, 0.7)
        self.fleet = kit.approach(self.fleet, frame.powers[1], step, 0.9)
        self.bare = kit.approach(self.bare, frame.powers[2], step, 1.6)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        s = self.s
        turn, lift = .75 + .8 * math.sin(s * .029), .22 + .3 * math.sin(s * .037)
        far = 2.75 + .85 * math.sin(s * .023)
        eye = far * np.array([math.sin(turn) * math.cos(lift), math.sin(lift), math.cos(turn) * math.cos(lift)])
        aim = np.array([-.25 + .3 * math.sin(s * .019), .1 * math.sin(s * .031), 0.])
        return kit.view_basis(eye, aim, (.16 * math.sin(s * .021), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, beam_=self.beam_, fleet=self.fleet, bare=self.bare, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return BattleMoon(ctx, folder)
