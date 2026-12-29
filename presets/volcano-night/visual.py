"""A volcano rises from a dark sea. Rivers of lava light the smoke from below."""

import math

import numpy as np

import kit

SPARKS = 5000

COMMON = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
uniform vec3 eye;
uniform float s, flood, burst;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
vec3 molten(float t) { return vec3(1.7*smoothstep(0.,.5,t),1.15*smoothstep(.3,1.05,t),.85*smoothstep(.85,1.7,t))*mix(vec3(1.),dye(.03)*1.5,.15+1.1*abs(knobs.z-.5)); }
const float TOP = 3.05;
"""
FRAGMENT = COMMON + """
in vec2 uv;
uniform vec3 right, up, fwd;
uniform float zoom;
out vec4 color;
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec2 p) { vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
    return mix(mix(hash2(i),hash2(i+vec2(1,0)),f.x),mix(hash2(i+vec2(0,1)),hash2(i+1.),f.x),f.y); }
float cloud(vec2 p) { return .52*puff(p)+.26*puff(p*2.03+3.)+.14*puff(p*4.1+7.)+.08*puff(p*8.3+1.); }
// Height of the island.
float land(vec2 p, int fine) {
    float r = length(p), a = atan(p.y,p.x); float cone = 3.75*exp(-r*.52)-.42;
    cone += .16*sin(a*5.+r*1.3+1.)*smoothstep(.4,2.4,r)*exp(-r*.2);
    float gully = abs(sin(a*17.+2.5*puff(p*1.7)+r*.7)); cone -= .13*(1.-gully)*smoothstep(.35,1.2,r)*smoothstep(4.6,2.,r);
    cone += .5*(puff(p*.8+4.)-.5)*smoothstep(1.,4.,r); if (fine > 0) cone += .17*(cloud(p*3.1)-.5)+.05*(puff(p*17.)-.5);
    float bowl = smoothstep(.42,.12,r); return mix(cone,TOP-.72,bowl)-smoothstep(5.,8.,r)*1.2;
}
// Rivers of lava wander down from the crater. x: how hot, y: distance along.
vec2 river(vec2 p) {
    float r = length(p), a = atan(p.y,p.x), best = 9.; if (r > 5.2) return vec2(0.);
    for (int i=0;i<6;i++) {
        float f = float(i), c = f*1.047+.35*sin(f*7.)+.24*sin(r*2.1+f*4.)+.1*sin(r*5.3+f*9.)+.04*sin(r*13.+f);
        float d = abs(mod(a-c+3.14159,TAU)-3.14159)*r, reach = 1.6+2.6*hash(f+2.)+2.2*flood+.8*knobs.y; d += smoothstep(reach*.7,reach,r)*.4;
        best = min(best,d-.012*r*(.5+2.*knobs.y+2.5*flood));
    }
    float hot = smoothstep(.055+.02*r,0.,best); return vec2(max(hot,smoothstep(.36,.24,r)),r);
}
vec3 MOON = normalize(vec3(-.55,.42,-.8));
vec3 sky(vec3 d) {
    float y = max(d.y,0.); vec3 c = mix(vec3(.035,.055,.105),vec3(.006,.01,.028),smoothstep(0.,.55,y))+vec3(.1,.035,.02)*exp(-y*7.)*(.6+.6*mood.x);
    vec3 g = d*85., f = fract(g)-.5; float h = hash3(floor(g)); c += step(.972,h)*exp(-dot(f,f)*40.)*vec3(.8,.88,1.)*(.2+pow(fract(h*331.),3.)*1.4)*smoothstep(.02,.2,y);
    float a = acos(clamp(dot(d,MOON),-1.,1.)); c += (vec3(.95,.93,.85)*smoothstep(.036,.034,a)*(.75+.4*puff(d.xy*55.))+vec3(.4,.5,.75)*(.2*exp(-a*9.)+.25*exp(-a*45.)))*(.2+1.3*knobs.w);
    float w = cloud(vec2(atan(d.z,d.x)*3.,d.y*11.)+vec2(time*.01,3.)); c = mix(c,vec3(.03,.04,.065)+vec3(.12,.15,.22)*exp(-a*2.5)*knobs.w,smoothstep(.52,.8,w)*smoothstep(.45,.05,y)*.7);
    return c;
}
float bolt(vec2 p, float id) {
    // A jagged line down the smoke, with forks.
    float x = .22*(puff(vec2(p.y*2.3,id))-.5)+.1*(puff(vec2(p.y*7.,id+3.))-.5)+.035*(puff(vec2(p.y*23.,id+7.))-.5), d = abs(p.x-x*2.2);
    float fork = abs(p.x-x*2.2-(p.y-.9)*(.5-hash(id))*.9-.1*(puff(vec2(p.y*9.,id+11.))-.5)); d = min(d,fork+.006+step(.9,p.y)); return d;
}
// The plume: smoke on a sheet that always faces us. Returns color and cover.
vec4 smoke(vec3 o, vec3 d) {
    vec2 to = normalize(-o.xz); float t = -dot(o.xz,to)/max(dot(d.xz,to),1e-3); if (dot(d.xz,to) <= 0.) return vec4(0.); vec3 p = o+d*t; float x = dot(p.xz,vec2(-to.y,to.x)), h = p.y-TOP+.45; if (h < 0.) return vec4(0.);
    float push = burst, lean = .12*h*h*.35; x -= lean; float wide = .22+.62*pow(h,.85)*(1.+.35*push)+.15*push;
    vec2 w = vec2(x/wide*1.2,h*.9-time*(.13+.2*push)); vec2 bend = vec2(cloud(w*1.4+vec2(0.,time*.03)),cloud(w*1.4+9.))-.5; float n = cloud(w*1.9+bend*1.7), n2 = cloud(w*1.9+bend*1.7+vec2(.12,-.12));
    float body = 1.-abs(x)/wide+(n-.5)*1.5; float cover = smoothstep(.05,.5,body)*smoothstep(0.,.3,h)*smoothstep(7.5,2.5,h)*.96;
    float edge = clamp((n-n2)*3.5+.5,0.,1.), under = exp(-h*(1.15-.55*push));
    vec3 c = vec3(.075,.068,.08)*(.5+edge)+vec3(.2,.25,.36)*(.35+edge)*smoothstep(.5,-1.,x/wide)*.9*knobs.w;
    c += molten(.42+.35*under)*under*(.25+.9*n)*(.45+.75*mood.x+1.3*push+.5*echo(h,1.4,1.4));
    // Lightning in the ash.
    float zap = 0.; for (int i=0;i<3;i++) { float f = float(i), clock = time*(1.1+.3*f)+f*.37, id = floor(clock)+f*31., go = fract(clock), live = (powers.y+.12*mood.y)*step(hash(id),.35+.55*powers.y)*exp(-go*7.)*(.6+.4*sin(go*60.)); if (live < .004) continue;
        vec2 b = vec2(x-(hash(id+5.)-.5)*wide,h-.3); float l = bolt(b/vec2(1.,1.1),id)*step(-.1,b.y); zap += live*(.0035/(l+.0025)*smoothstep(2.6,1.8,b.y)*smoothstep(-.1,.1,b.y)+.55*exp(-l*2.6)*(.3+n)); }
    c += mix(vec3(.62,.7,1.),dye(.65),.3)*zap; return vec4(c,cover);
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*zoom+q.x*right+q.y*up), c = sky(rd); float gleam = .45+.6*mood.x+1.1*burst;
    vec4 ash = smoke(eye,rd); c = mix(c,ash.rgb,ash.a); vec3 behind = c;
    float t = 1.5, last = t, h = 1., sea = rd.y < 0. ? -eye.y/rd.y : 1e3; bool hit = false;
    for (int i=0;i<90;i++) { vec3 p = eye+rd*t; if (t > min(sea,26.) || p.y > 4. && rd.y > 0.) break; h = p.y-land(p.xz,0); if (h < .004*t) { hit = true; break; } last = t; t += max(h*.42,.012*t); }
    if (hit) { for (int i=0;i<5;i++) { float m = .5*(last+t); vec3 p = eye+rd*m; if (p.y < land(p.xz,0)) t = m; else last = m; }
        vec3 p = eye+rd*t; vec2 e = vec2(.004+.0016*t,0.); float at = land(p.xz,1); vec3 n = normalize(vec3(land(p.xz-e.xy,1)-land(p.xz+e.xy,1),2.*e.x,land(p.xz-e.yx,1)-land(p.xz+e.yx,1)));
        vec2 l = river(p.xz); float r = l.y+length(p.xz)*step(l.x,0.); r = length(p.xz);
        vec3 rock = vec3(.055,.05,.052)*(.6+.8*cloud(p.xz*6.)); float green = smoothstep(1.4,.3,p.y)*smoothstep(.55,.85,n.y); rock = mix(rock,vec3(.03,.045,.028),green);
        c = rock*(max(dot(n,MOON),0.)*vec3(.62,.75,1.)*(.5+4.2*knobs.w)+.22);
        c += rock*molten(.6)*5.*gleam*exp(-r*.95)*max(dot(n,normalize(vec3(0.,TOP+1.,0.)-p))+.25,0.);
        // Glow of the rivers on the rock beside them.
        vec2 g = vec2(.16,0.); float near = (river(p.xz+g.xy).x+river(p.xz-g.xy).x+river(p.xz+g.yx).x+river(p.xz-g.yx).x)*.25; c += rock*molten(.55)*near*9.*(.6+.6*mood.x);
        if (l.x > 0.) {
            // Dark crust drifts on the melt and cracks open.
            float a = atan(p.z,p.x); vec2 w = vec2(a*r*9.,r*7.-time*(.25+.5*flood)); float crust = cloud(w*1.1+cloud(w*2.)*1.3), crack = pow(1.-abs(2.*puff(w*2.6+crust*2.)-1.),4.);
            float level = tone(.05+.16*r), heat = (.95-.13*r)*(1.05-.75*smoothstep(.42,.68,crust))+.55*crack+.45*level+.55*echo(r,1.5,1.7)+.4*flood; c = mix(c,molten(heat*l.x)*(.75+.35*heat),smoothstep(.05,.45,l.x));
        }
        c += vec3(.16,.2,.3)*.12*smoothstep(.12,.0,p.y); c = mix(c,behind,1.-exp(-t*.012));
    } else if (sea < 60.) {
        // Black water: moon path, reflected fire, steam where the lava comes ashore.
        vec3 p = eye+rd*sea; float far = exp(-sea*.05); vec2 w = p.xz*2.3; vec2 g = vec2(cloud(w+time*.13)-cloud(w+vec2(.14,0.)+time*.13),cloud(w+time*.13)-cloud(w+vec2(0.,.14)+time*.13))*1.4*far+.02*vec2(sin(p.x*.8+time*.5),sin(p.z*.9-time*.4))*far;
        vec3 n = normalize(vec3(g.x,1.,g.y)), m = reflect(rd,n); m.y = abs(m.y); vec3 back = sky(m); vec4 k = smoke(p,m); back = mix(back,k.rgb,k.a);
        float s2 = .4; for (int i=0;i<26;i++) { vec3 z = p+m*s2; float y = z.y-land(z.xz,0); if (y < .02) { vec2 l = river(z.xz); float r = length(z.xz); back = vec3(.012,.013,.017)+molten(.85-.1*r)*l.x*.9+vec3(.09,.028,.01)*gleam*exp(-r*.8); break; } s2 += max(y*.55,.12); if (s2 > 16.) break; }
        float f = .05+.9*pow(1.-max(dot(n,-rd),0.),4.); c = vec3(.006,.012,.02)+back*f*1.15;
        float shore = land(p.xz,0); c += vec3(.35,.42,.5)*smoothstep(-.14,-.01,shore)*(.12+.12*sin(shore*70.+time*1.4))*(.3+knobs.w); c = mix(c,sky(normalize(vec3(rd.x,.01,rd.z))),1.-exp(-max(sea-9.,0.)*.03));
    }
    // Heat haze and glow above the crater.
    vec3 mouth = vec3(0.,TOP-.1,0.)-eye; float b = length(cross(rd,mouth)); c += molten(.55)*(.05/(b*b+.13)*.35+.016/(b+.2))*gleam;
    c *= 1.-.5*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""
SPARK_VERTEX = COMMON + """
uniform mat4 matrix; uniform float focal, clock; out vec3 tint;
void main() {
    float i = float(gl_VertexID), h = hash(i), h2 = hash(i+7000.), h3 = hash(i+15000.), big = step(.93,h3), life = 1.9+1.6*h, turn = clock/life+h2, go = fract(turn), id = floor(turn);
    float a = TAU*hash(i+id*3.1), out_ = (.12+.5*hash(i+id*1.7))*(.55+.75*burst), jump = (1.25+1.35*hash(i+id*5.3))*(.72+.95*burst+.2*mood.x), t = go*life;
    vec3 p = vec3(cos(a)*(.07+out_*t),TOP-.5+jump*t*1.35-.72*t*t,sin(a)*(.07+out_*t)); p.x += .05*t*t;
    float ground = 3.75*exp(-length(p.xz)*.52)-.3; float fade = smoothstep(1.,.65,go)*smoothstep(ground-.15,ground+.05,p.y);
    float on = step(hash(i+id*9.1),.3+.7*burst+.15*mood.x);
    tint = molten(1.25-.85*go)*fade*on*(.35+.8*h+.9*burst*h2)*(1.+1.5*big);
    gl_Position = matrix*vec4(p,1.); gl_PointSize = clamp(focal*(.012+.022*h*h+.03*big)/gl_Position.w,1.2,30.);
}
"""
SPARK_FRAGMENT = """#version 330 core
in vec3 tint; out vec4 color;
void main() { vec2 p = gl_PointCoord*2.-1.; float d = dot(p,p); color = vec4(tint*max(exp(-d*4.)-.018,0.),1.); }
"""


class VolcanoNight:
    def __init__(self, ctx, folder):
        self.ctx = ctx
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.flood = self.burst = self.clock = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
            self.spark = self.gl.program(SPARK_VERTEX, SPARK_FRAGMENT)
            self.sparks = self.gl.keep(ctx.vertex_array(self.spark, []))
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.clock = frame.seed, frame.seed * 100., 20.
        step = self.ears.hear(frame)
        pace = .1 + .9 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.s += step * self.pace
        self.clock += step
        self.burst = kit.approach(self.burst, frame.powers[0], step, .5)
        self.flood = kit.approach(self.flood, frame.powers[2], step, 1.3)

    def camera(self):
        s = self.s
        far, angle = 7.7 + 1.2 * math.sin(s * .057), s * .055
        eye = np.array([far * math.cos(angle), 1.5 + .95 * math.sin(s * .047), far * math.sin(angle)])
        return kit.view_basis(eye, (0., 2.75 + .3 * math.sin(s * .039), 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        width, height = frame.size
        zoom = 1.55
        fov = 2 * math.degrees(math.atan(1 / zoom))
        matrix = kit.perspective(fov, width / height, .1, 80.) @ kit.look_at(eye, eye + fwd, up)
        shared = dict(heard, eye=tuple(eye), s=self.s, flood=self.flood, burst=self.burst)
        kit.set_frame(self.view.program, frame, right=tuple(right), up=tuple(up), fwd=tuple(fwd), zoom=zoom, **shared)
        self.view.render(vertices=3)
        self.ctx.enable(self.ctx.BLEND | self.ctx.PROGRAM_POINT_SIZE)
        self.ctx.blend_func = self.ctx.ONE, self.ctx.ONE
        kit.set_frame(self.spark, frame, matrix=matrix, focal=height * zoom / 2, clock=self.clock, **shared)
        self.sparks.render(self.ctx.POINTS, vertices=SPARKS)
        self.ctx.disable(self.ctx.BLEND | self.ctx.PROGRAM_POINT_SIZE)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return VolcanoNight(ctx, folder)
