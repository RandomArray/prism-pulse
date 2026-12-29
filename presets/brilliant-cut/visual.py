"""A round brilliant diamond. Light is traced through its facets, bouncing until it escapes as color."""

import math

import numpy as np

import kit


def facets():
    """The planes of a round brilliant with a girdle of radius 1: outward normal and distance from the middle."""
    def ring(count, turn, slope, radius, height):
        angle = math.radians(slope)
        for i in range(count):
            a = math.tau * (i + turn) / count
            n = math.sin(abs(angle)) * math.cos(a), math.copysign(math.cos(angle), height), math.sin(abs(angle)) * math.sin(a)
            yield *n, math.sin(abs(angle)) * radius + math.cos(angle) * abs(height)
    top = .02 + .44 * math.tan(math.radians(34.5))
    out = [(0., 1., 0., top)]                                   # table
    out += ring(8, .5, 22., .56 * math.cos(math.pi / 8), top)    # stars
    out += ring(8, 0., 34.5, 1., .02)                           # kites
    out += ring(16, .5, 42., .985, .02)                         # upper halves
    out += ring(16, .5, 90., .99, .02)                          # girdle
    out += ring(8, 0., 40.75, 1., -.02)                         # pavilion mains
    out += ring(16, .5, 42.3, .985, -.02)                       # lower halves
    return np.array(out)


PLANES = facets()

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform mat3 turn;
uniform vec4 cut[COUNT];
uniform float burst, ruby, rain, slow;
out vec4 color;
const float FLOOR = -1.12;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float puff(vec2 p) { vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(hash2(i),hash2(i+vec2(1,0)),f.x),mix(hash2(i+vec2(0,1)),hash2(i+1.),f.x),f.y); }
// Small bright lamps in a dark room make a diamond sparkle.
vec3 room(vec3 d) {
    float power = .4+1.5*knobs.w; vec3 c = mix(vec3(.012,.014,.022),vec3(.05,.06,.09),smoothstep(-.3,1.,d.y))*power; c += mix(vec3(.5,.62,.8),dye(.6),.2)*smoothstep(.8,.97,d.y)*.9*power;
    for (int i=0;i<9;i++) { float f = float(i), a = f*2.399+slow*.05, h = .12+.09*f; vec3 l = normalize(vec3(cos(a),h*1.6,sin(a))); float k = dot(d,l), level = tone(.04+.1*f); vec3 tint = mix(vec3(1.,.9,.76),palette(knobs.z+f*.13),.3+.3*level); c += tint*(smoothstep(.975,.988,k)*3.2+pow(max(k,0.),40.)*.5)*power*(.3+1.5*level); }
    float strip = smoothstep(.06,.02,abs(d.y-.35-.2*d.x))*smoothstep(.2,.7,abs(d.z)); return c+vec3(.8,.9,1.)*strip*1.3*power;
}
bool gem(vec3 o, vec3 d, out float near, out float far, out vec3 n, out vec3 m) {
    near = -1e3; far = 1e3; n = m = vec3(0.); for (int i=0;i<COUNT;i++) { float e = dot(d,cut[i].xyz), h = cut[i].w-dot(o,cut[i].xyz); if (abs(e) < 1e-6) { if (h < 0.) return false; continue; } float t = h/e; if (e < 0.) { if (t > near) { near = t; n = cut[i].xyz; } } else if (t < far) { far = t; m = cut[i].xyz; } if (near > far) return false; } return far > 0.;
}
float leave(vec3 o, vec3 d, out vec3 m) { float far = 1e3; m = vec3(0.); for (int i=0;i<COUNT;i++) { float e = dot(d,cut[i].xyz); if (e < 1e-6) continue; float t = (cut[i].w-dot(o,cut[i].xyz))/e; if (t < far) { far = t; m = cut[i].xyz; } } return max(far,0.); }
float mirror(float c, float r) { float s2 = r*r*(1.-c*c); if (s2 > 1.) return 1.; float k = sqrt(1.-s2), a = (r*c-k)/(r*c+k), b = (c-r*k)/(c+r*k); return .5*(a*a+b*b); }
vec3 out_(vec3 d) { return room(d*turn); }     // back to the room's axes
vec3 stone(vec3 o, vec3 d, vec3 n, float near, int bounces) {
    vec3 p = o+d*near, c = vec3(0.), left = vec3(1.); float f = mirror(max(dot(-d,n),0.),1./2.42); c += out_(reflect(d,n))*f; left *= 1.-f; d = refract(d,n,1./2.42); float spread = (.035+.12*knobs.y)*(1.+1.6*burst), gone = 0.; vec3 soak = mix(vec3(.02,.012,.006),vec3(.12,2.3,1.75)*mix(vec3(1.),1.6-dye(.0),.5),ruby);
    for (int i=0;i<bounces;i++) {
        vec3 m; float t = leave(p,d,m); p += d*t; left *= exp(-soak*t); float k = max(dot(d,m),0.); f = mirror(k,2.42); if (f < .999) {
            // Each color leaves at its own angle.
            vec3 a = refract(d,-m,2.42-spread), b = refract(d,-m,2.42), e = refract(d,-m,2.42+spread); vec3 s = vec3(dot(a,a) > .1 ? out_(a).r : 0.,out_(b).g,dot(e,e) > .1 ? out_(e).b : 0.); c += left*(1.-f)*s; }
        left *= f; d = reflect(d,m); if (max(left.r,max(left.g,left.b)) < .03) break; }
    return c+left*vec3(.03,.035,.045);
}
vec3 look(vec3 o, vec3 d, int bounces, out float t) { vec3 a = turn*o, b = turn*d, n, m; float far; float k = dot(a,b); t = 1e3; if (k*k-dot(a,a)+1.02 < 0.) return vec3(0.); if (!gem(a,b,t,far,n,m) || t < 0.) { t = 1e3; return vec3(0.); } return stone(a,b,n,t,bounces); }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*3.1+q.x*right+q.y*up), c; float t; vec3 g = look(eye,rd,7,t);
    if (t < 1e2) c = g; else {
        float f = rd.y < -.001 ? (FLOOR-eye.y)/rd.y : 1e3; vec3 back = mix(vec3(.004,.005,.01),mix(vec3(.06,.07,.12),dye(.62)*.14,.4),exp(-pow(rd.y*2.6-.1,2.)))*(1.+.6*mood.x); vec2 b = rd.xz/(abs(rd.y)+.55); c = back;
        if (f < 60.) {
            // Black glass, scattered with the light the stone throws.
            vec3 p = eye+rd*f; float r = length(p.xz), a = atan(p.z,p.x)+slow*.12, fres = .05+.95*pow(1.-max(-rd.y,0.),5.); vec3 m = reflect(rd,vec3(0,1,0)); float s; vec3 k = look(p,m,4,s); c = mix(back*.6,s < 1e2 ? k : room(m)*.25+back,.1+.55*fres); vec3 light = vec3(0.);
            for (int i=0;i<4;i++) { float n = float(i), arms = 8.+8.*mod(n,2.), wob = a*arms/TAU+n*.37+slow*(.013-.009*n); float id = floor(wob), h = hash(id+n*31.), x = fract(wob)-.5, at = .55+2.1*h+.25*sin(slow*.17+id), long_ = .1+.28*burst+.2*hash(id+5.); float d = (r-at)/long_, w = exp(-x*x*(26.+20.*h)*(.6+r*.4)); vec3 rainbow = palette(-d*.32+.62)*exp(-d*d*1.6); light += mix(vec3(dot(rainbow,vec3(.33))),rainbow,.45+.5*knobs.y)*w*(.12+1.1*tone(.05+.85*h))*(.45+1.7*burst); }
            light = mix(light,light.r*vec3(1.6,.1,.2),ruby*.75); c += light*exp(-r*.42)*1.5*(.4+knobs.w); c += mix(vec3(.6,.75,1.),dye(.6),.4)*echo(r,1.9,2.2)*.09*exp(-r*.3); c = mix(back,c,exp(-max(f-4.,0.)*.09)); c *= 1.-.6*exp(-r*r*3.); }
        // Lamps far behind, out of focus.
        for (int i=0;i<14;i++) { float n = float(i), a = n*2.399, h = .06+.5*hash(n+3.); vec3 l = normalize(vec3(cos(a),h,sin(a))); float k = acos(clamp(dot(rd,l),-1.,1.)), r = .02+.025*hash(n); if (rd.y > -.02) c += mix(vec3(1.,.8,.6),dye(n*.21),.6)*smoothstep(r,r*.86,k)*(.5+.5*smoothstep(r*.6,r,k))*(.06+.4*tone(hash(n+7.)*.9)); }
    }
    // Loose stones falling and flashing.
    if (rain > .003) for (int k=0;k<4;k++) { float f = float(k), z = 1.6+1.1*f; if (z > t+.2) break; vec3 at = eye+rd*z; vec2 w = vec2(dot(at,right),at.y)*(2.6-.35*f)+vec2(f*3.7,time*(.5+.11*f)), i = floor(w); float h = hash2(i+f*13.); if (h > .55*rain) continue; vec2 o = fract(w)-.5-.4*(vec2(fract(h*91.),fract(h*317.))-.5); float spin = time*(1.+2.*fract(h*51.))+h*60.; o *= rot(spin*.4); o.x /= .55+.45*abs(cos(spin)); float r = .08+.04*fract(h*23.), d = max(abs(o.x)+max(-o.y*1.1,o.y*2.2)*.8,o.y*2.)-r; if (d < .01) { vec2 u = floor(vec2(atan(o.y,o.x)*2.6,length(o)/r*2.)); float s = hash2(u+floor(spin*3.)+h*77.); vec3 v = mix(palette(s*2.+knobs.z),vec3(1.),.5)*(.08+2.2*pow(s,5.)); v = mix(v,v*vec3(1.4,.12,.2),ruby); c = mix(c,v*(.5+knobs.w),smoothstep(.01,-.004,d)*rain); } c += vec3(.9,.95,1.)*rain*exp(-length(o)*28.)*pow(max(sin(spin*1.7),0.),20.)*1.5; }
    c = c/(1.+.12*c); c *= 1.-.5*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
""".replace("COUNT", str(len(PLANES)))


class BrilliantCut:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.slow = self.spin = self.burst = self.ruby = self.rain = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
            if "cut" in self.view.program:
                self.view.program["cut"].write(PLANES.astype("f4").tobytes())
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.slow, self.spin = frame.seed, frame.seed * 90., frame.seed * 70., frame.seed * 40.
        step = self.ears.hear(frame)
        pace = .05 + .5 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.s += step
        self.slow += step
        self.spin += step * self.pace
        self.burst = kit.approach(self.burst, frame.powers[0], step, .7)
        self.ruby = kit.approach(self.ruby, frame.powers[1], step, 1.)
        self.rain = kit.approach(self.rain, frame.powers[2], step, .7)

    def camera(self):
        s = self.s
        angle, tilt, far = s * .021, .5 + .28 * math.sin(s * .047), 4.3 + .5 * math.sin(s * .033)
        eye = np.array([far * math.cos(tilt) * math.sin(angle), far * math.sin(tilt), far * math.cos(tilt) * math.cos(angle)])
        return kit.view_basis(eye, (0., -.3, 0.), (.05 * math.sin(s * .029), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        a, b = self.spin, .3 * math.sin(self.slow * .13)
        spin = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
        lean = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
        # Columns first, as GLSL stores them.
        turn = (spin @ lean).T
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd),
                      turn=tuple(turn.ravel()), burst=self.burst, ruby=self.ruby, rain=self.rain, slow=self.slow, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return BrilliantCut(ctx, folder)
