"""Three hundred thousand grains of light gather into one form after another: tree, butterfly, helix, galaxy."""

import math

import moderngl as gl
import numpy as np

import kit

GRAINS, FORMS = 320000, 7

COMMON = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
uniform vec3 eye;
uniform float s_, form_, burst;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
"""
GRAIN = COMMON + """
uniform mat4 vp;
uniform float mirror;
out vec3 tint;
float rnd(uint n) { n = (n<<13U)^n; n = n*(n*n*15731U+789221U)+1376312589U; return float(n&0x7fffffffU)/2147483647.; }
vec3 rnd3(uint n) { return vec3(rnd(n),rnd(n+7919U),rnd(n+104729U)); }
vec3 ball(vec3 h) { float a = h.x*TAU, z = h.y*2.-1.; return vec3(cos(a)*sqrt(1.-z*z),z,sin(a)*sqrt(1.-z*z))*pow(h.z,.333); }
// Flat forms keep turning toward the viewer, with a little sway of their own.
vec3 face(vec3 p) { float a = s_*.06+.55*sin(s_*.11); return vec3(p.x*cos(a)+p.z*sin(a),p.y,p.z*cos(a)-p.x*sin(a)); }
// Every form gives a grain its place and, in w, where it stands in the music.
vec4 shape(int k, vec3 h, vec3 g, uint id) {
    if (k == 0) { // a tree: each grain picks its own way up through the branches
        vec3 p = vec3(0.,-1.5,0.), d = vec3(0.,1.,0.), x = vec3(1.,0.,0.); float L = .92, w = .085; int n = int(floor(1.+8.*pow(h.x,.45))); float sway = .05*sin(s_*.7+p.y); for (int i=0;i<n;i++) { if (i == n-1) { float r = w*sqrt(h.y), a = h.z*TAU, u = g.x; vec3 z = cross(d,x); p += d*L*u+(x*cos(a)+z*sin(a))*r*(1.-.35*u); if (n > 7) p += ball(g)*.17; break; } p += d*L; float r1 = rnd(id/uint(1+(1<<max(0,8-i))*0)*uint(31+i*17)+uint(i)); int pick = int(r1*3.); float a = float(pick)*TAU/3.+float(i)*1.1+.5, b = .5+.13*float((pick+i)%2); vec3 z = cross(d,x), o = x*cos(a)+z*sin(a); vec3 nd = normalize(d*cos(b)+o*sin(b)+vec3(.02*sin(s_*.6+float(i)),.05,0.)); x = normalize(cross(cross(nd,x),nd)+1e-4); d = nd; L *= .735; w *= .66; } return vec4(p,.1+.8*float(n)/9.);
    }
    if (k == 1) { // a butterfly with beating wings
        float a = h.x*TAU, r = (exp(sin(a))-2.*cos(4.*a)+pow(sin((2.*a-3.14159)/24.),5.))*.46, q = pow(h.y,.42); vec2 p = vec2(cos(a),sin(a))*r*q; float vein = step(.55,g.x); if (vein > .5) { a = (floor(h.x*34.)+.5)/34.*TAU; r = (exp(sin(a))-2.*cos(4.*a)+pow(sin((2.*a-3.14159)/24.),5.))*.46; p = vec2(cos(a),sin(a))*r*h.y; } float flap = .3+.5*sin(s_*1.5)*(.9+.1*abs(p.x)), side = sign(p.x); vec3 w = vec3(side*abs(p.x)*cos(flap),p.y,abs(p.x)*sin(flap)); w += (g-.5)*.02; if (g.y > .965) w = vec3((h.x-.5)*.09,(h.z-.5)*1.3,(h.y-.5)*.09); w.yz = rot(-.4)*w.yz; w = face(w); return vec4(w+vec3(0.,.12+.08*sin(s_*1.5+1.6),0.),clamp(length(p)*.6,0.,1.));
    }
    if (k == 2) { // a double helix
        float y = (h.x-.5)*3.7, a = y*2.6+s_*.35; int strand = int(g.x*2.7); vec3 p; if (strand == 2) { y = (floor(h.x*42.)+.5)/42.*3.7-1.85; a = y*2.6+s_*.35; float u = h.y*2.-1.; p = vec3(cos(a)*u*.62,y,sin(a)*u*.62)+(g-.5)*.03; } else { a += float(strand)*2.4; p = vec3(cos(a)*.66,y,sin(a)*.66)+ball(vec3(h.y,h.z,g.y))*.085; } p.xy = rot(.35)*p.xy; return vec4(p,fract(h.x*2.)*.9);
    }
    if (k == 3) { // a spiral galaxy
        float r = .06+2.05*pow(h.x,.75), a = floor(g.x*2.)*3.14159+log(r+.08)*2.6-s_*.12+(g.y-.5)*(3.3-.5*r)*pow(abs(g.y-.5)*2.,1.1); vec3 p = vec3(cos(a)*r,(h.y-.5)*.12*exp(-r*.7)*(1.+g.z),sin(a)*r); if (g.z > .84) p = ball(h)*.34*vec3(1.,.7,1.); p.yz = rot(.5)*p.yz; return vec4(p+vec3(0.,.1,0.),clamp(r*.42,0.,1.));
    }
    if (k == 4) { // a knotted ribbon
        float a = h.x*TAU*2.+s_*.05, q = 1.5*a; vec3 c = vec3((2.+cos(q))*cos(a),sin(q)*1.15,(2.+cos(q))*sin(a))*.52, d = normalize(vec3(-(2.+cos(q))*sin(a)-1.5*sin(q)*cos(a),1.72*cos(q),(2.+cos(q))*cos(a)-1.5*sin(q)*sin(a))), u = normalize(cross(d,vec3(.3,1.,.2))), v = cross(d,u); float t = q*2.+s_*.4, w = (h.y-.5)*.56; vec3 n = u*cos(t)+v*sin(t); return vec4(c+n*w+cross(d,n)*(h.z-.5)*.025,abs(h.y-.5)*1.7);
    }
    if (k == 5) { // a beating heart
        float beat = 1.+.035*pow(.5+.5*sin(s_*2.4),6.)+.02*mood.x, a = h.x*TAU, q = h.y*3.14159, r = pow(h.z,.12); vec3 p = vec3(16.*pow(sin(a),3.),13.*cos(a)-5.*cos(2.*a)-2.*cos(3.*a)-cos(4.*a),0.)/12.5; p *= sin(q); p.z = cos(q)*.62; p = face(p); return vec4(p*r*beat+vec3(0.,.12,0.),fract(h.y+.5*h.x));
    }
    float r = 1.02*pow(h.z,.06); if (g.x < .5) { vec3 p = ball(vec3(h.xy,1.)); float band = sin(p.y*17.+.6*sin(p.x*5.+s_*.2)); return vec4(p*(1.+.012*band)*.98,.15+.35*(band*.5+.5)); } // a ringed planet
    float w = 1.32+.95*h.y; w += .02*sin(w*90.); if (abs(w-1.86) < .035) w += .09; float a = h.x*TAU+s_*.22/w; vec3 p = vec3(cos(a)*w,(h.z-.5)*.012,sin(a)*w); p.xy = rot(-.38)*p.xy; return vec4(p,.4+.5*h.y);
}
void main() {
    uint id = uint(gl_VertexID); vec3 h = rnd3(id*3U+1U), g = rnd3(id*3U+500009U); float f = floor(form_), u = fract(form_), late = g.y*.45; float m = smoothstep(.0,.5,(u-.42)*1.75-late*.95+.0); int a = int(mod(f,7.)), b = int(mod(f+1.,7.)); vec4 p = m < 1. ? shape(a,h,g,id) : vec4(0.), q = m > 0. ? shape(b,h,g,id) : p; if (m >= 1.) p = q; vec4 c = mix(p,q,m); float loose = 4.*m*(1.-m);
    // Between forms the grains let go and ride a slow whirlpool.
    float r = length(c.xz)+.2; c.xz = rot(loose*(.9+1.6*knobs.y)*(.6+.5*h.x))*c.xz; c.xyz += loose*(.35+.7*knobs.y)*vec3(sin(c.y*2.3+s_*.5+h.x*5.),.6*sin(c.x*2.1+c.z*1.7+s_*.4+h.y*3.),cos(c.x*2.6-s_*.45+h.z*5.)); vec3 away = ball(h.zxy)*1.; c.xyz += burst*(normalize(c.xyz+.001)*(.5+2.2*g.z*g.z)+away*.8); c.xyz += .012*vec3(sin(s_*1.3+h.x*40.),sin(s_*1.1+h.y*40.),sin(s_*1.2+h.z*40.));
    float wave = echo(length(c.xyz),1.5,3.), note = tone(c.w*.9); vec3 warm = mix(vec3(1.,.66,.3),dye(.07),.4), cold = mix(vec3(.28,.6,1.),dye(.6),.4), rose = mix(vec3(1.,.3,.55),dye(.93),.4); int k = m < .5 ? a : b; vec3 ink = mix(warm,cold,smoothstep(.1,.8,c.w)); if (k == 0) ink = mix(warm*.8,mix(rose,vec3(1.,.75,.8),h.z*.5),smoothstep(.72,.9,c.w)); if (k == 1) ink = mix(warm,mix(cold,rose,smoothstep(.55,.95,c.w)),smoothstep(.12,.5,c.w)); if (k == 5) ink = mix(rose,warm,.35*h.y); if (k == 2) ink = g.x*2.7 < 1. ? cold : g.x*2.7 < 2. ? rose : warm; ink = mix(ink,cold,loose*.4);
    vec3 at = c.xyz; if (mirror > .5) { at.y = -3.2-at.y; at.x += .03*sin(at.y*14.+s_*1.7)*(1.+.5*h.x); } gl_Position = vp*vec4(at,1.); float big = pow(rnd(id*5U+900001U)*.999,90.), size = .0075*(.7+.8*h.y)+.025*big, px = size*resolution.y*1.45/max(gl_Position.w,.2), blur = abs(gl_Position.w-length(eye))*.0012*resolution.y; float full = px+blur*(mirror > .5 ? 2.5 : 1.); gl_PointSize = clamp(full,1.5,30.); float keep = min(1.,px*px/(gl_PointSize*gl_PointSize)); tint = mix(ink,vec3(1.),.15+.5*big)*keep*(.035+.15*note+.11*wave+.35*big+.05*burst)*(.35+1.3*knobs.w)*(mirror > .5 ? .42*smoothstep(-4.4,-1.6,at.y) : 1.);
}
"""
SPOT = """#version 330 core
in vec3 tint;
out vec4 color;
void main() { vec2 v = gl_PointCoord*2.-1.; color = vec4(tint*max(1.-dot(v,v),0.)*1.6,1.); }
"""
ROOM = COMMON + """
in vec2 uv;
uniform vec3 right, up, fwd;
uniform float zoom, keep_, trails;
uniform sampler2D history;
out vec4 color;
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 d = normalize(fwd*zoom+q.x*right+q.y*up), cold = mix(vec3(.12,.25,.5),dye(.62)*.4,.4), warm = mix(vec3(.5,.28,.14),dye(.07)*.4,.4); vec3 c = mix(vec3(.004,.006,.013),cold*.05,exp(-abs(d.y+.1)*4.)); if (d.y < 0.) { vec3 p = eye+d*(-1.6-eye.y)/d.y; float r = length(p.xz); c += mix(cold,warm,.5)*.13*exp(-r*r*.16)*(.6+mood.x)*(.4+knobs.w); c += cold*echo(r,1.5,2.6)*.1*exp(-r*.3); } c *= 1.-.5*dot(uv-.5,uv-.5); c = max(c,texture(history,uv).rgb*keep_*trails); color = vec4(c,1.);
}
"""


class StardustForms:
    def __init__(self, ctx, folder):
        self.ctx = ctx
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.burst = self.quick = self.trails = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.room = self.gl.screen(ROOM)
            self.grain = self.gl.program(GRAIN, SPOT)
            self.cloud = self.gl.keep(ctx.vertex_array(self.grain, []))
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.age = frame.seed, math.floor(frame.seed * 7 * 13) + .1, frame.seed * 90.
        step = self.ears.hear(frame)
        pace = .035 + .06 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.burst = kit.approach(self.burst, frame.powers[0], step, .7)
        self.quick = kit.approach(self.quick, frame.powers[1], step, .5)
        self.trails = kit.approach(self.trails, frame.powers[2], step, .7)
        self.s += step * (self.pace + .3 * self.quick)
        self.age += step

    def camera(self):
        s = self.age
        a, far = s * .06, 5.5 + .4 * math.sin(s * .037)
        eye = np.array([far * math.sin(a), .35 + .55 * math.sin(s * .043), far * math.cos(a)])
        return kit.view_basis(eye, (0., -.5, 0.), (.02 * math.sin(s * .031), 1., 0.))

    def draw(self, frame, target, history, audio):
        ctx, (width, height) = self.ctx, frame.size
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        history.use(3)
        lens = 44.
        vp = kit.perspective(lens, width / height, .1, 40.) @ kit.look_at(eye, eye + fwd, up)
        shared = dict(heard, eye=tuple(eye), s_=self.age, form_=self.s % FORMS, burst=self.burst)
        kit.set_frame(self.room.program, frame, right=tuple(right), up=tuple(up), fwd=tuple(fwd), history=3, trails=self.trails,
                      keep_=0. if frame.gentle else .5 ** (self.ears.elapsed / .35), zoom=1. / math.tan(math.radians(lens / 2)), **shared)
        self.room.render(vertices=3)
        ctx.enable(gl.BLEND | gl.PROGRAM_POINT_SIZE)
        ctx.blend_func = gl.ONE, gl.ONE
        for mirror, share in ((1., 4), (0., 1)):    # a quarter of the grains is enough for the reflection
            kit.set_frame(self.grain, frame, vp=vp, mirror=mirror, **shared)
            self.cloud.render(gl.POINTS, vertices=GRAINS // share)
        ctx.disable(gl.BLEND | gl.PROGRAM_POINT_SIZE)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return StardustForms(ctx, folder)
