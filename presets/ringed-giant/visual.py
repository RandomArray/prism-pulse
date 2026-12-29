"""Skimming the rings of a gas giant: bands of ice above, below and all around the camera."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd, sun, moons[4];
uniform float s;
out vec4 color;
const float IN = 1.32, OUT = 2.75, THICK = .0075, CELL = .017;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) {
    vec3 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); vec2 e = vec2(0,1);
    return mix(mix(mix(hash3(i),hash3(i+e.yxx),f.x),mix(hash3(i+e.xyx),hash3(i+e.yyx),f.x),f.y),
               mix(mix(hash3(i+e.xxy),hash3(i+e.yxy),f.x),mix(hash3(i+e.xyy),hash3(i+1.),f.x),f.y),f.z);
}
float cloud(vec3 p) { return puff(p)*.55+puff(p*2.03+7.)*.28+puff(p*4.1+3.)*.17; }
float band(float x) { return puff(vec3(x,3.5,.5)); }
float ball(vec3 o, vec3 d, vec3 c, float r) { o -= c; float b = dot(o,d), k = b*b-dot(o,o)+r*r; return k < 0. ? -1. : -b-sqrt(k); }
// How much ice there is at a distance from the planet. `blur` hides ringlets too fine to draw.
float ice(float r, float blur) {
    if (r < IN || r > OUT) return 0.;
    float x = (r-IN)/(OUT-IN), broad = .35+.75*band(r*7.), mid = band(r*43.), fine = band(r*190.), grain = band(r*800.);
    float d = broad*(.5+.5*mid)+(.45*(fine-.5)+.3*(grain-.5)*smoothstep(.004,.0005,blur))*smoothstep(.02,.002,blur);
    d *= smoothstep(0.,.1,x)*smoothstep(1.,.985,x)*mix(.35,1.,smoothstep(.12,.24,x));
    d *= 1.-.96*smoothstep(.012,.004,abs(x-.63))-.8*smoothstep(.004,.001,abs(x-.86));     // the gaps moons keep clear
    return clamp(d*1.15,0.,1.);
}
vec3 iceColor(float r) { return mix(mix(vec3(.88,.68,.5),vec3(1.,.9,.8),band(r*19.)),dye(.02+band(r*5.)*.12),.08+.6*abs(knobs.z-.5)); }
float wave(vec3 p, float r) {
    float a = atan(p.z,p.x), music = echo(r-IN,.5,7.)*.9;
    return music+powers.y*(.5+.5*sin(r*85.-a*3.-time*2.2))*(.4+.9*tone((r-IN)/(OUT-IN)*.8));
}
// The planet's shadow, with a soft edge.
float lit(vec3 p) { float b = dot(p,sun); if (b > 0.) return 1.; return smoothstep(.985,1.03,length(p-sun*b)); }
vec3 sky(vec3 d) {
    vec3 c = vec3(.004,.006,.014); float w = cloud(d*2.2+3.), v = cloud(d*5.+vec3(9.));
    c += mix(vec3(.07,.045,.13),dye(.65)*.1,.4)*pow(w,3.)*2.2*v+vec3(.05,.03,.02)*pow(cloud(d*3.+20.),4.)*3.;
    for (int k=0;k<2;k++) { vec3 g = d*(75.+75.*float(k)), f = fract(g)-.5; float h = hash3(floor(g)); c += step(.972,h)*exp(-dot(f,f)*42.)*mix(vec3(.7,.82,1.),vec3(1.,.85,.68),fract(h*91.))*(.25+1.5*pow(fract(h*331.),3.)); }
    float a = max(dot(d,sun),0.); c += vec3(1.,.93,.82)*(pow(a,2500.)*14.+pow(a,90.)*.35+pow(a,9.)*.05)*(.4+1.2*knobs.w);
    return c;
}
vec3 planet(vec3 p, vec3 rd) {
    float lat = p.y, turn = .05*s; vec3 q = vec3(p.x*cos(turn)-p.z*sin(turn),p.y,p.x*sin(turn)+p.z*cos(turn));
    float jet = sin(lat*17.)*.5+sin(lat*31.+1.)*.3; vec3 w = q*vec3(3.4,10.,3.4)+vec3(jet*.4+time*.01,0.,jet*.3);
    float curl_ = cloud(w*1.3+cloud(w*2.)*2.2), fine = cloud(w*5.+curl_*4.); float y = lat*9.5+(curl_-.5)*1.1+(fine-.5)*.35;
    float b = band(y+20.), b2 = band(y*2.7+9.);
    vec3 c = mix(vec3(.7,.43,.26),vec3(.98,.84,.68),b); c = mix(c,vec3(.55,.28,.17),smoothstep(.4,.8,b2)*.85); c = mix(c,mix(vec3(.45,.6,.72),dye(.6),.4),smoothstep(.62,.95,abs(lat)));
    c = mix(c,c*dye(.02+b*.06)*1.6,.1+.8*abs(knobs.z-.5)); c = pow(c,vec3(1.25));
    // One great storm.
    vec3 eyeOf = normalize(vec3(.75,-.36,.55)); vec2 e = vec2(dot(q-eyeOf,normalize(cross(eyeOf,vec3(0,1,0))))*.55,q.y-eyeOf.y)*9.; float r = length(e);
    if (dot(q,eyeOf) > 0. && r < 1.6) { float swirl = .5+.5*sin(atan(e.y,e.x)*2.+r*9.-time*.2+fine*3.); c = mix(c,mix(vec3(.85,.35,.17),vec3(1.,.8,.62),swirl*.7),smoothstep(1.25,.7,r)); }
    float day = dot(p,sun), light = smoothstep(-.12,.55,day);
    // Shadow of the rings on the clouds.
    float t = -p.y/sun.y; if (t > 0.) { float at = length(p+sun*t); light *= 1.-.85*ice(at,.01); }
    vec3 o = c*light*(.35+1.35*knobs.w)+c*vec3(.03,.035,.06);
    // Ring light on the night side, and lightning deep in the clouds.
    o += c*vec3(.075,.06,.045)*(1.-light)*exp(-abs(lat)*2.);
    float cell = hash3(floor(q*7.)), zap = pow(max(sin(time*(1.+cell*2.)+cell*90.),0.),40.); o += vec3(.5,.6,1.)*zap*step(.8,cell)*(1.-smoothstep(-.2,.05,day))*exp(-pow(length(fract(q*7.)-.5)*3.,2.))*(.4+1.5*mood.y);
    float rim = pow(1.-max(dot(p,-rd),0.),3.5); o += mix(vec3(1.,.75,.5),dye(.58),.4)*rim*(.12+.8*smoothstep(-.25,.4,day))*(.5+.6*knobs.w);
    // Aurora around the poles.
    float ring = abs(abs(lat)-.93-.012*sin(atan(q.z,q.x)*5.+time*.4)); float strand = .5+.5*sin(atan(q.z,q.x)*60.+8.*puff(q*14.+time*.3));
    o += mix(vec3(.2,1.,.6),dye(.4),.45)*exp(-ring*(85.-55.*powers.x))*(.12+.5*mood.z+3.*powers.x)*(.35+.9*strand)*(.5+1.2*tone(.1+.6*puff(q*3.)));
    return o;
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.25+q.x*right+q.y*up);
    float power = .35+1.35*knobs.w, hit = ball(eye,rd,vec3(0.),1.), far = hit > 0. ? hit : 1e3; vec3 c;
    if (hit > 0.) c = planet(eye+rd*hit,rd); else {
        c = sky(rd); float b = max(-dot(eye,rd),0.); vec3 n = eye+rd*b; float over = length(n)-1.;
        c += mix(vec3(1.,.7,.45),dye(.58),.4)*exp(-over*55.)*.45*(smoothstep(-.35,.5,dot(normalize(n),sun))+.05)*power;
        c += mix(vec3(.2,1.,.6),dye(.4),.45)*exp(-over*16.)*smoothstep(.8,.97,abs(normalize(n).y))*powers.x*.8*(.5+puff(n*14.+time*.3))*step(0.,b);
    }
    for (int i=0;i<4;i++) {
        float r = .018+.014*float(i%3), t = ball(eye,rd,moons[i],r); if (t < 0. || t > far) continue;
        vec3 n = (eye+rd*t-moons[i])/r; float rough = cloud(n*3.+float(i)*9.), pit = smoothstep(.62,.75,puff(n*6.+float(i))); far = t;
        c = mix(vec3(.62,.58,.54),dye(.3+.2*float(i)),.12)*(.5+.7*rough)*(1.-.4*pit)*(max(dot(n,sun),0.)*lit(moons[i])*power+.03+.06*max(-n.y*sign(moons[i].y),0.));
    }
    // The rings as a sheet.
    float t = -eye.y/rd.y; vec3 p = eye+rd*t; float r = length(p); bool sheet = t > 0. && t < far && r > IN && r < OUT;
    // Close to the sheet it breaks up into tumbling ice.
    float enter = abs(eye.y) < THICK ? 0. : (sign(eye.y)*THICK-eye.y)/rd.y; vec4 chunk = vec4(0.); float reach = CELL*46.;
    if (enter >= 0. && enter < min(far,1.1) && (abs(eye.y) < THICK || sheet || abs(rd.y) < .3)) {
        vec3 o = eye+rd*(enter+1e-4), g = vec3(o.x,0.,o.z)/CELL; vec2 cell = floor(g.xz), dir = sign(rd.xz), inv = 1./max(abs(rd.xz),1e-5)*CELL; vec2 next = (dir*(cell-g.xz)+.5+.5*dir)*inv;
        float go = 0.;
        for (int i=0;i<52;i++) {
            vec3 at = o+rd*go; if (abs(at.y) > THICK*1.4 || enter+go > far) break;
            float h = hash3(vec3(cell,3.)), h2 = fract(h*57.), dens = ice(length((cell+.5)*CELL),.003);
            if (h < dens*(.35+.6*knobs.y)) {
                float size = CELL*(.05+.25*h2*h2*h2*h2); vec3 m = vec3((cell.x+.5+(h2-.5)*.4)*CELL,(fract(h*131.)-.5)*THICK*1.3,(cell.y+.5+(fract(h*311.)-.5)*.4)*CELL);
                float k = ball(o,rd,m,size); if (k > 0.) {
                    vec3 n = normalize(o+rd*k-m), spin = n; spin.xz *= rot(time*(h2-.5)*1.4+h*9.); spin.xy *= rot(h*30.); vec3 facet = floor(spin*2.1+.5+.6*(puff(spin*3.+h*40.)-.5));
                    n = normalize(n+(normalize(facet+1e-3)-spin)*1.1+.35*(puff(spin*5.+h*40.)-.5)); vec3 w = o+rd*k; float level = tone(.05+.85*h2);
                    vec3 body = iceColor(length(w))*(max(dot(n,sun),0.)*1.25+.12)+vec3(.8,.9,1.)*pow(max(dot(reflect(rd,n),sun),0.),18.)*1.6;
                    float through = pow(max(dot(rd,sun),0.),3.)*.8; body += vec3(1.,.9,.75)*through*pow(1.-abs(dot(n,rd)),2.);
                    body = body*lit(w)*power+iceColor(length(w))*(.03+.4*wave(w,length(w)))*(.4+level);
                    float fade = smoothstep(reach,reach*.45,enter+k); chunk = vec4(body,fade); break;
                }
            }
            if (next.x < next.y) { go = next.x; next.x += inv.x; cell.x += dir.x; } else { go = next.y; next.y += inv.y; cell.y += dir.y; }
        }
    }
    if (sheet) {
        float blur = t*.0016/max(abs(rd.y),.02), d = ice(r,blur), slant = 1.-pow(1.-d*.92,1./max(abs(rd.y)*2.2,.18)), near = smoothstep(reach*.35,reach*1.1,t);
        float side = sign(sun.y*eye.y), back = pow(max(dot(rd,sun),0.),6.);
        float grit = .72+.56*puff(vec3(p.xz*210.,1.))*smoothstep(1.6,.2,t);
        vec3 bright = iceColor(r)*lit(p)*power*(side > 0. ? .85 : .3+.65*(1.-d))*grit*(1.+2.5*back);
        float level = tone((r-IN)/(OUT-IN)*.85); bright *= .72+.55*level; bright += iceColor(r)*wave(p,r)*.42+vec3(.05,.045,.05)*d;
        c = mix(c,bright,clamp(slant,0.,1.)*mix(.35,1.,near));
    }
    c = mix(c,chunk.rgb,chunk.a);
    // Comets streak in from the dark.
    if (powers.z > .001) for (int i=0;i<16;i++) {
        float f = float(i), age_ = time*(.16+.1*hash(f))+hash(f+4.), go = fract(age_), id = floor(age_)*17.+f; vec2 a = vec2(hash(id+1.)*4.4-2.2,1.5+.5*hash(id)), v = normalize(vec2(-.75-.3*hash(id+8.),-.6));
        vec2 w = q-(a+v*go*4.2); float along = -dot(w,v), across = abs(w.x*v.y-w.y*v.x), tail = smoothstep(.95,0.,along)*step(0.,along);
        float z = hash(id+3.); if (hit > 0. && z > .5) continue;
        c += (mix(vec3(.6,.85,1.),dye(.6+.3*z),.4)*tail*tail*exp(-across*across/(2e-5+along*along*.0014))*.55+vec3(1.)*exp(-dot(w,w)*7000.)*2.)*powers.z*smoothstep(0.,.1,go)*(.5+z)*(.6+.8*tone(z*.8));
    }
    c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class RingedGiant:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s = frame.seed, frame.seed * 120.
        step = self.ears.hear(frame)
        pace = .1 + 1.1 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.s += step * self.pace

    def camera(self):
        """Orbit among the rings, sinking slowly through the sheet and out of the other side."""
        s = self.s
        angle, far = s * .035, 2.28 + .24 * math.sin(s * .031)
        wave = math.sin(s * .075)
        height = .2 * wave * abs(wave) + .03 * wave
        eye = np.array([far * math.cos(angle), height, far * math.sin(angle)])
        ahead = np.array([-math.sin(angle), 0., math.cos(angle)])
        inward = -np.array([math.cos(angle), 0., math.sin(angle)])
        swing = .75 + .3 * math.sin(s * .043)
        look = ahead * math.cos(swing) + inward * math.sin(swing) - np.array([0., .42 * height + .02, 0.])
        lean = .16 * math.sin(s * .029)
        return kit.view_basis(eye, eye + look, (inward[0] * lean, 1., inward[2] * lean))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        # The sun stays ahead and to the side, so the planet is part day and part night.
        turn = self.s * .035 + .95 + .55 * math.sin(self.s * .019)
        sun = np.array([math.cos(turn), .3, math.sin(turn)])
        a = self.s * np.array([.055, .043, .05, .038]) + [.9, 2.6, 4.1, 5.6]
        far = np.array([1.23, 2.9, 2.22, 3.3])
        moons = np.stack((far * np.cos(a), [.12, .2, -.22, .4] * np.sin(a * 1.3 + 1.), far * np.sin(a)), axis=1)
        if "moons" in self.view.program:
            self.view.program["moons"].write(moons.astype("f4").tobytes())
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd),
                      sun=tuple(sun / np.linalg.norm(sun)), s=self.s, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return RingedGiant(ctx, folder)
