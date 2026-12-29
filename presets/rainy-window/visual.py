"""A city at night through a window in the rain. Every drop holds the whole skyline upside down."""

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform float s, water, clear;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
vec3 hash23(vec2 p) { vec3 q = fract(vec3(p.xyx)*vec3(.1031,.103,.0973)); q += dot(q,q.yxz+33.33); return fract((q.xxy+q.yzz)*q.zyx); }
float puff(vec2 p) { vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
    return mix(mix(hash2(i),hash2(i+vec2(1,0)),f.x),mix(hash2(i+vec2(0,1)),hash2(i+1.),f.x),f.y); }
vec3 lamp(float h) {
    vec3 c = h < .4 ? vec3(1.,.62,.25) : h < .6 ? vec3(1.,.86,.66) : h < .72 ? vec3(1.,.16,.12) : h < .84 ? vec3(.2,.75,1.) : h < .93 ? vec3(1.,.25,.65) : vec3(.25,1.,.6);
    return mix(c,c*dye(h)*1.5,.25+abs(knobs.z-.5));
}
// The city beyond the glass. `blur` runs from 0 (sharp) to 1 (fully out of focus).
vec3 city(vec2 p, float blur) {
    float storm = powers.y*(.6+.4*sin(time*31.)*sin(time*17.));
    vec3 c = mix(vec3(.11,.075,.12),vec3(.018,.028,.075),smoothstep(-.3,1.,p.y));
    c += vec3(.42,.2,.11)*exp(-pow(max(p.y+.25,0.)*2.1,1.5))*(.8+.5*mood.x);
    c += vec3(.55,.65,1.)*storm*(.25+.6*puff(p*2.+vec2(s*.02,0.)))*smoothstep(-.4,.8,p.y);
    for (int k=0;k<4;k++) {
        // Towers, far to near, with lit windows.
        float z = float(k), pace = .012+.013*z, wide = .13+.05*z, x = p.x+s*pace+z*3.7, i = floor(x/wide); vec3 h = hash23(vec2(i,z+3.));
        float top = -.12+.75*h.x*h.x*(1.-.13*z)-.09*z+.12*(1.-z/3.), f = fract(x/wide), soft = .004+.05*blur;
        float body = smoothstep(top+soft,top-soft,p.y)*smoothstep(0.,soft/wide,f-.03)*smoothstep(0.,soft/wide,.97-f);
        vec3 wall = mix(vec3(.035,.04,.075),vec3(.012,.014,.026),z/3.)*(1.+7.*storm);
        vec2 g = vec2(f*(5.+floor(h.y*4.)),(p.y-top)*(52.-7.*z)), j = floor(g), a = abs(fract(g)-.5); float lit = hash2(j+i*13.+z*71.), level = tone(fract(lit*7.)*.9);
        float pane = smoothstep(.36+blur*.5,.3-blur*.3,max(a.x,a.y))*(1.-.62*blur);
        wall += lamp(fract(lit*31.)*.62)*step(.62-.18*knobs.w,lit)*pane*(.25+1.1*level)*(.35+1.5*knobs.w)*step(j.y,-1.5);
        c = mix(c,wall,body*(.72+.09*z));
    }
    // Street lights, signs and traffic. Out of focus they swell into discs.
    for (int k=0;k<4;k++) {
        float z = float(k), size = mix(.0045,.043+.02*z,blur)*(1.+.15*z), cell = .15+.055*z, lane = step(1.5,z);
        vec2 q = p+vec2(s*(.026+.017*z)+z*5.3+lane*time*(.03+.02*z)*(z > 2.5 ? -1. : 1.),.5+.045*z); vec2 i0 = floor(q/cell);
        for (int y=-1;y<=1;y++) for (int x=-1;x<=1;x++) {
            vec2 i = i0+vec2(x,y); vec3 h = hash23(i+z*37.); float high = (i.y+.5)*cell;
            if (h.z > (lane > .5 ? .85 : .72)-1.1*max(high-.1,0.) || lane > .5 && abs(i.y) > .5 || high < -.6) continue;
            vec2 o = (i+.2+.6*h.xy)*cell-q; if (lane > .5) o.y = .02*h.y-q.y;
            float d = length(o), level = tone(fract(h.x*9.7+h.y*3.)*.9);
            float disc = smoothstep(size,size*mix(.2,.88,blur),d)*(.72+.5*smoothstep(size*.55,size*.95,d));
            vec3 tint = lane > .5 ? (z > 2.5 ? vec3(1.,.12,.07) : vec3(1.,.9,.7)) : lamp(fract(h.z*17.+h.x));
            float power = mix(3.2,.62+.12*z,blur)*(.3+1.3*knobs.w);
            c += tint*disc*power*(.3+1.15*level+.4*echo(abs(o.x+q.x-s*.03)*.3,.6,3.));
        }
    }
    return c;
}
// Water on the glass: height of the drops (x) and how far a trail has wiped the mist away (y).
vec2 rain(vec2 p, float t, float amount) {
    vec2 out_ = vec2(0.);
    // Beads that gather, sit and dry.
    vec2 g = p*11.5, i = floor(g); vec3 h = hash23(i+7.); float life = fract(t*.05*(.5+h.z)+h.z*9.);
    float r = .08+.36*h.y*h.y*h.y; vec2 f = fract(g)-.5-(h.xy-.5)*(1.-2.2*r)*.8; f.y *= .92;
    float bead = smoothstep(r,0.,length(f)*(1.+.07*sin(atan(f.y,f.x)*3.+h.x*9.)))*smoothstep(0.,.08,life)*smoothstep(1.,.75,life)*step(h.z,.2+.45*amount);
    out_.x = sqrt(bead)*.45;
    // Runners slide down in fits and starts, leaving a clean streak and a string of small beads.
    for (int k=0;k<3;k++) {
        float z = float(k), cols = 4.5+3.3*z; vec2 w = vec2(p.x*cols+z*.37,p.y); float col = floor(w.x); vec3 v = hash23(vec2(col,z*11.+2.));
        if (v.z > .22+.75*amount) continue;
        float tall = 1.9+v.x, run = t*(.1+.13*v.y)+v.x*17.; run += .11*sin(run*TAU*2.3+v.y*6.)*(.5+v.z);   // never flows back up
        float y = p.y/tall+run, row = floor(y); vec3 e = hash23(vec2(col+row*31.,z)); y = (fract(y)-.12)*tall;       // 0 at the drop, up along its trail
        float wander = .5+(e.x-.5)*.45+.13*sin(p.y*(7.+4.*e.y)+e.z*TAU)*(.4+.6*e.y)+.03*sin(p.y*31.+e.x*20.);
        float x = (fract(w.x)-wander)/cols, size = (.024+.02*e.z)*(1.1-.13*z);
        vec2 d = vec2(x,y*(y > 0. ? .52 : .95)); float head = sqrt(smoothstep(size,0.,length(d)));
        float trail = smoothstep(-.005,.03,y)*smoothstep(1.35,.15,y), band = smoothstep(size*.85,size*.25,abs(x));
        vec2 b = vec2(x,(fract(p.y*17.+e.x*7.)-.5)/17.); float drop = sqrt(smoothstep(size*(.2+.38*hash2(vec2(floor(p.y*17.+e.x*7.),col))),0.,length(b)))*trail*.55*smoothstep(.02,.1,y);
        out_.x = max(out_.x,max(head,drop)); out_.y = max(out_.y,max(trail*band,head));
    }
    return out_;
}
void main() {
    vec2 p = (uv-.5)*vec2(resolution.x/resolution.y,1.); float t = water, amount = (.12+.75*knobs.y+.5*powers.x)*(1.-.85*clear);
    vec2 e = vec2(.0016,0.), w = p*1.08; vec2 here = rain(w,t,amount);
    vec2 n = vec2(rain(w+e.xy,t,amount).x-here.x,rain(w+e.yx,t,amount).x-here.x)/e.x;
    float drop = smoothstep(.03,.25,here.x);
    // Mist on the glass: thick toward the corners, wiped by runners.
    float breath = (.6+.4*puff(p*3.+3.)+.25*dot(p,p))*(1.-.85*here.y)*(1.-clear);
    float haze = (.72+.28*clamp(breath,0.,1.))*(1.-clear)+.02;
    vec3 c = drop < .999 ? city(p*.95,haze) : vec3(0.);
    c = mix(c,c*.72+vec3(.075,.08,.1)*(.8+.5*mood.x)+vec3(.35,.4,.55)*powers.y*.2,breath*.6);
    // Each drop is a lens that flips the view.
    vec2 bend = clamp(n*.013,-.6,.6); vec3 lens = drop > .001 ? city(p*.8+bend*vec2(.55,.6)-vec2(0.,.1),.55)*1.9+vec3(.06,.055,.075) : vec3(0.);
    float rim = smoothstep(14.,48.,length(n));
    lens = lens*(1.25-.85*rim)+vec3(.85,.9,1.)*pow(max(dot(normalize(vec3(-n*.06,1.)),normalize(vec3(-.45,.65,.7))),0.),40.)*.5;
    c = mix(c,lens,drop);
    c += vec3(.5,.6,1.)*powers.y*exp(-power_age.y*2.5)*.15;
    c *= 1.-.75*dot(uv-.5,uv-.5);
    color = vec4(max(c,0.),1.);
}
"""


class RainyWindow:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.water = self.clear = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key = frame.seed
            self.s, self.water = 40. + frame.seed * 300., 30. + frame.seed * 90.
        step = self.ears.hear(frame)
        pace = .1 + 1.6 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.s += step * self.pace
        self.water += step * (.45 + .7 * frame.knobs[1] + 1.1 * frame.powers[0])
        self.clear = kit.approach(self.clear, frame.powers[2], step, .8)

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        heard = self.ears.listen(frame, target, audio)
        kit.set_frame(self.view.program, frame, s=self.s, water=self.water, clear=self.clear, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return RainyWindow(ctx, folder)
