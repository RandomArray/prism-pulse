"""An endless gallery wound into a spiral that contains itself, after Escher's Print Gallery.

Square galleries nest inside each other, each a fixed ratio smaller. In
logarithmic coordinates that is a repeating strip, and slanting the strip joins
every gallery to the next one in. Zooming never reaches an end.
"""

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform float zoom, from_arms, to_arms, arms_mix;
out vec4 color;
const float PI = 3.14159265, LOGK = 1.0986123;     // each gallery is three times smaller than the last
vec3 dye(float h) { return palette(h+knobs.z-.5+seed*.5); }
float hash2(vec2 p) { vec3 q = fract(p.xyx*vec3(.1031,.11369,.13787)); q += dot(q,q.yzx+19.19); return fract((q.x+q.y)*q.z); }
float puff(vec2 p) { vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(hash2(i),hash2(i+vec2(1,0)),f.x),mix(hash2(i+vec2(0,1)),hash2(i+1.),f.x),f.y); }
float bump(float x, float a, float b, float s) { return smoothstep(a-s,a+s,x)*smoothstep(b+s,b-s,x); }
struct Place { float deep, along, side; vec2 square; };
// Where a point lies: depth through its ring (0 outside to 1 inside), and along the wall.
Place find(vec2 w) {
    vec2 z = exp(w.x)*vec2(cos(w.y),sin(w.y));
    vec2 a = abs(z); float m = max(a.x,a.y);
    Place p; float l = -log(m)/LOGK;
    p.deep = fract(l);
    p.side = a.x > a.y ? (z.x > 0. ? 0. : 2.) : (z.y > 0. ? 1. : 3.);
    p.along = (a.x > a.y ? z.y : z.x)/m;
    p.square = z/m;
    return p;
}
const float BAYS = 5.;
// The carved surface: moldings, an arcade, then an inner frame.
float relief(Place p) {
    float x = p.deep, h = 0.;
    h += .55*bump(x,.0,.045,.008)+.32*bump(x,.055,.09,.006)+.2*bump(x,.1,.115,.004);
    h += .5*bump(x,.83,.875,.008)+.75*bump(x,.89,.94,.01)+.4*bump(x,.955,.985,.006);
    // Beads along both moldings.
    float bead = abs(fract(p.along*24.)-.5);
    h += .22*bump(x,.055,.09,.012)*smoothstep(.42,.15,bead);
    h += .25*bump(x,.89,.94,.014)*smoothstep(.42,.2,abs(fract(p.along*18.)-.5));
    if (x > .115 && x < .83) {
        float bay = p.along*BAYS*.5+.5*BAYS, i = floor(bay), f = abs(fract(bay)-.5);
        float y = (x-.13)/.68;      // 0 at the crown of the wall, 1 at its foot
        // Arches spring from paired columns.
        float r = length(vec2(f,max(.42-y,0.)*1.05)), arch = r-.36;
        float opening = y < .42 ? arch : f-.36;
        h += .42*smoothstep(-.015,.02,opening);
        h += .3*bump(opening,.0,.05,.012);
        float column = f-.43;
        if (y > .4) h += .4*sqrt(max(1.-pow(column/.055,2.),0.))+.12*bump(y,.4,.46,.01)*step(f,.5)*smoothstep(.34,.37,f)+.15*bump(y,.93,1.,.01)*smoothstep(.34,.37,f);
        // A flower in each spandrel.
        vec2 s = vec2(.5-f,y-.09); float a = atan(s.y,s.x);
        h += .2*smoothstep(.075+.02*cos(a*6.),.04,length(s));
    }
    return h;
}
vec3 gallery(vec2 w, vec2 screen, float size, float flow) {
    Place p = find(w);
    float e = clamp(size*1.2,.0025,.05);
    float h = relief(p), hx = relief(find(w+vec2(e,0))), hy = relief(find(w+vec2(0,e)));
    float deep = .3+.9*knobs.y;
    vec2 g = vec2(hx-h,hy-h)/e*.085*deep;
    // Turn the slope from log coordinates back to the screen.
    float turn = w.y; vec2 s = rot(turn)*g; s = vec2(g.x*cos(turn)-g.y*sin(turn),g.x*sin(turn)+g.y*cos(turn));
    vec3 n = normalize(vec3(-s,1.));
    float x = p.deep;
    // Walking once around leads one gallery deeper, so galleries cannot be numbered.
    // Colors follow the distance from the center instead, which has no seam.
    float kind = .5+.5*sin(flow*1.7+seed*9.), note = tone(.4+.35*sin(flow*2.3));
    vec3 v = normalize(vec3(-screen*.5,1.4)), lamp = normalize(vec3(.35*cos(time*.11),.55,.75));
    float bay = p.along*BAYS*.5+.5*BAYS, i = floor(bay), f = fract(bay)-.5;
    float y = (x-.13)/.68;
    float r = length(vec2(f,max(.42-y,0.)*1.05)), opening = y < .42 ? r-.36 : abs(f)-.36;
    bool window_ = x > .13 && x < .82 && opening < -.005;
    float vein = pow(1.-abs(puff(p.square*7.+puff(p.square*19.))*2.-1.),12.);
    vec3 stone = mix(vec3(.44,.4,.37),dye(.6+.1*kind)*.45,.35)*(.8+.25*puff(p.square*31.))+vein*.06;
    vec3 gold = mix(vec3(1.,.67,.25),dye(.1),.25);
    float gilt = max(bump(x,.055,.09,.006),bump(x,.89,.94,.006));
    gilt = max(gilt,bump(opening,.0,.05,.01)*step(.13,x)*step(x,.82));
    gilt = max(gilt,powers.z);
    vec3 base = mix(stone,gold*.75,gilt);
    float key = max(dot(n,lamp),0.), spec = pow(max(dot(reflect(-lamp,n),v),0.),mix(14.,34.,gilt));
    float near = .75+.25*cos(w.y-1.2);
    vec3 c = base*(.1+.85*key*near)+mix(vec3(.25),gold*1.5,gilt)*spec*(.3+.9*gilt)*near;
    c += base*dye(.55)*max(dot(n,normalize(vec3(-.6,-.5,.5))),0.)*.35;
    float power = .3+1.4*knobs.w;
    if (window_) {
        // Beyond each arch lies its own evening: sky, stars, hills and a lit horizon.
        vec2 q = vec2(f*1.4,1.-y); float who = hash2(vec2(i+p.side*7.,3.));
        float mode = floor(who*4.);
        vec3 low = dye(.06+.3*kind+.1*who), high_ = dye(.62+.2*kind);
        c = mix(low*.6,high_*.12,smoothstep(.1,.95,q.y));
        vec2 cell = floor(vec2(f,y)*34.); float star = hash2(cell+i*13.);
        c += step(.955,star)*smoothstep(.45,.1,length(fract(vec2(f,y)*34.)-.5))*smoothstep(.35,.8,q.y)*(.5+.5*sin(time*1.3+star*90.));
        vec2 moon = vec2((who-.5)*.4,.72); c += mix(low,vec3(1.),.6)*(smoothstep(.075,.065,length(q-moon))*.9+.12*exp(-length(q-moon)*6.));
        for (int k=0;k<3;k++) {
            float l = .34-.1*float(k)+.09*puff(vec2(f*(5.+3.*float(k))+who*30.+float(k)*8.,1.));
            if (mode > 2.) l += .07*step(.5,hash(floor((f+who)*(18.+6.*float(k)))))*hash(floor((f+who)*(18.+6.*float(k)))+3.);
            c = mix(c,mix(low*.32,vec3(.012,.012,.02),float(k)*.42),smoothstep(l+.012,l-.012,q.y));
        }
        // A lantern hangs in the arch. Its bay lights up with one band of the music.
        float band = tone(.05+.8*fract(who*7.));
        vec2 l = vec2(f,y-.2); float dl = length(l*vec2(1.,.8));
        c += gold*(smoothstep(.04,.03,dl)*(.4+1.1*band)+exp(-dl*9.)*(.06+.5*band))*power;
        c *= smoothstep(-.005,-.05,opening)*.75+.25;
    } else {
        // Lantern light spills onto the stone around the arches.
        float who = hash2(vec2(i+p.side*7.,3.)), band = tone(.05+.8*fract(who*7.));
        if (x > .13 && x < .82) c += base*gold*exp(-length(vec2(f,y-.2))*4.5)*(.25+1.7*band)*power;
        c *= 1.-.45*smoothstep(.06,0.,abs(opening-.05))*step(.13,x)*step(x,.82);
        // The thin inlay between moldings glows with its gallery's note.
        float line = bump(x,.095,.1,.002)+bump(x,.945,.95,.002);
        c += mix(dye(.1+.45*kind),vec3(1.),.25)*line*(.25+2.*note)*power;
    }
    // Miters, where walls meet.
    c *= 1.-.5*smoothstep(.018,.0,1.-abs(p.along));
    return c;
}
// One slant of the strip. With no arms the galleries are plain nested squares.
vec3 wound(vec2 p, float arms, out float depth) {
    float k = arms*LOGK/(2.*PI);
    vec2 l = vec2(log(max(length(p),1e-4)),atan(p.y,p.x));
    // Multiply by a complex number that turns one lap around into `arms` steps inward.
    vec2 w = vec2(l.x-k*l.y,l.y+k*l.x);
    float size = 2.6/(resolution.y*max(length(p),1e-3))*length(vec2(1.,k));
    vec3 c = gallery(w-vec2(zoom,0.),p,size,l.x-zoom);
    // The center dissolves into light before detail gets smaller than a pixel.
    depth = smoothstep(.018,.11,length(p));
    return c;
}
void main() {
    vec2 p = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.);
    p -= .12*vec2(sin(time*.05),cos(time*.041));
    float d; vec3 c = arms_mix < 1. ? wound(p,from_arms,d) : vec3(0.);
    if (arms_mix > 0.) c = mix(c,wound(p,to_arms,d),arms_mix);
    float r = length(p);
    c *= 1.+.75*echo(-log(max(r,.01)),1.3,1.3);
    vec3 heart = mix(vec3(1.,.8,.5),dye(.1),.35);
    c = mix(heart*(.8+.5*mood.x),c,d)+heart*exp(-r*7.)*(.35+.4*mood.x);
    c *= 1.-.13*r*r;
    color = vec4(max(c,0.),1.);
}
"""


class Gallery:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.zoom = 0.
        self.pace = self.key = None
        self.start = self.goal = 3.
        self.blend = 1.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key = frame.seed
            self.zoom = frame.seed * 20.
        step = self.ears.hear(frame)
        pace = .05 + .32 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.zoom += step * self.pace
        # Only whole numbers of arms join up, so change between them by dissolving.
        goal = 6. if frame.powers[1] > .15 else 0. if frame.powers[0] > .15 else 3.
        self.blend = min(1., self.blend + step / .9)
        if goal != self.goal and self.blend >= 1.:
            self.start, self.goal, self.blend = self.goal, goal, 0.
        return step

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        heard = self.ears.listen(frame, target, audio)
        kit.set_frame(self.view.program, frame, zoom=self.zoom, from_arms=self.start, to_arms=self.goal,
                      arms_mix=self.blend * self.blend * (3 - 2 * self.blend), **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return Gallery(ctx, folder)
