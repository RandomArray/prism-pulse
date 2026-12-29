"""Hot-air balloons drift over misty valleys as the sun comes up."""

import math

import numpy as np

import kit

BALLOONS = 30

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd, sun;
uniform vec4 fleet[%d];      // place and size, far to near
uniform float who[%d];
uniform float night, drift;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec2 p) { vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
    return mix(mix(hash2(i),hash2(i+vec2(1,0)),f.x),mix(hash2(i+vec2(0,1)),hash2(i+1.),f.x),f.y); }
float cloud(vec2 p) { return .52*puff(p)+.26*puff(p*2.03+3.)+.14*puff(p*4.1+7.)+.08*puff(p*8.3+1.); }
float land(vec2 p, int fine) {
    float a = puff(p*.043), b = 1.-abs(2.*puff(p*.075+7.)-1.), h = a*a*10.+b*b*5.4*a+1.6*puff(p*.19+3.); if (fine > 0) h += .75*(cloud(p*.75)-.5)+.12*(puff(p*4.)-.5); return h-6.4;
}
float light;
vec3 sunColor() { return mix(mix(vec3(1.,.55,.24),dye(.04),.22),vec3(.35,.45,.8),night)*(.35+1.3*knobs.w)*(1.-.75*night); }
vec3 sky(vec3 d) {
    float y = max(d.y,0.), a = max(dot(d,sun),0.); vec3 high = mix(vec3(.13,.25,.52),dye(.6)*.42,.25), low = mix(vec3(1.,.62,.4),dye(.98),.2);
    vec3 c = mix(low*.82,high,smoothstep(-.02,.5,y))+vec3(.55,.25,.35)*.4*exp(-pow((y-.17)*8.,2.)); c = mix(c,mix(vec3(.05,.07,.17),vec3(.008,.014,.045),smoothstep(0.,.45,y)),night);
    c += sunColor()*(pow(a,mix(900.,5000.,night))*7.+pow(a,50.)*.55*(1.-.6*night)+pow(a,7.)*.32*(1.-.6*night));
    vec2 w = d.xz/(y+.14)*1.1+vec2(drift*.02,0.); float k = smoothstep(.5,.82,cloud(w*vec2(.7,1.7))), k2 = cloud(w*vec2(.7,1.7)+sun.xz*.3); c = mix(c,mix(vec3(.62,.5,.62),sunColor()*1.5+.12,clamp(1.1-k2*1.1,0.,1.))*mix(1.,.12,night),k*.62*smoothstep(.02,.2,y));
    vec3 g = d*80., f = fract(g)-.5; float h = hash3(floor(g)); c += step(.975,h)*exp(-dot(f,f)*40.)*(.3+pow(fract(h*331.),3.)*1.5)*night*smoothstep(.0,.2,y); return c;
}
// Mist lies in the valleys. Integrating it along the ray is exact, so it never bands.
vec4 mist(vec3 o, vec3 d, float t) {
    float k = .8, base_ = -2.4, a = exp(-(o.y-base_)*k), b = d.y*k; float sum_ = a*(abs(b) < 1e-3 ? t : (1.-exp(-clamp(b*t,-30.,30.)))/b); float thick = 1.-exp(-sum_*(.02+.3*knobs.y));
    float far = 1.-exp(-t*.0075); float s = pow(max(dot(d,sun),0.),5.); vec3 c = mix(mix(vec3(.78,.62,.68),vec3(.5,.55,.75),.4),sunColor()*1.6+.1,.25+.6*s); c = mix(c,vec3(.05,.075,.15),night); c *= 1.+.12*mood.x; return vec4(c,clamp(1.-(1.-thick)*(1.-far),0.,1.));
}
vec3 cloth(vec3 n, float id, float a) {
    // Each balloon has its own colors and way of sewing them together.
    float h = hash(id*3.7+1.), k = floor(hash(id+5.)*5.), gore = a/TAU*16., v = n.y; float stripe = mod(floor(gore),2.), row = floor((v+1.)*5.);
    float pick = k < 1. ? stripe : k < 2. ? mod(row,2.) : k < 3. ? mod(floor(gore+row),2.) : k < 4. ? step(.5,fract((v+1.)*1.4+abs(fract(gore*.25)-.5)*.9)) : mod(floor(gore*.5+v*2.6),2.);
    vec3 one = mix(palette(h),dye(h),.8), two = h > .5 ? vec3(1.,.93,.78) : mix(palette(h+.42),dye(h+.42),.8); two = mix(two,vec3(1.,.85,.35),step(.7,fract(h*7.))); vec3 c = mix(one,two,pick); c *= c*.6+.5; c = mix(c,one*.35,smoothstep(.93,1.,v)); c *= mix(.72,1.,smoothstep(0.,.12,abs(fract(gore)-.5)*-1.+.5)); return c;
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.35+q.x*right+q.y*up); float t = 1., last = t; bool hit = false; vec3 c = sky(rd), warm = sunColor();
    for (int i=0;i<80;i++) { vec3 p = eye+rd*t; float h = p.y-land(p.xz,0); if (h < .003*t) { hit = true; break; } if (t > 130. || p.y > 11. && rd.y > 0.) break; last = t; t += max(h*.5,.02*t); }
    if (hit) { for (int i=0;i<5;i++) { float m = .5*(last+t); vec3 p = eye+rd*m; if (p.y < land(p.xz,0)) t = m; else last = m; }
        vec3 p = eye+rd*t; vec2 e = vec2(.03+.002*t,0.); vec3 n = normalize(vec3(land(p.xz-e.xy,1)-land(p.xz+e.xy,1),2.*e.x,land(p.xz-e.yx,1)-land(p.xz+e.yx,1)));
        float wood = cloud(p.xz*1.7), steep = smoothstep(.9,.68,n.y); vec3 k = mix(mix(vec3(.12,.17,.06),vec3(.28,.26,.1),smoothstep(.4,.65,cloud(p.xz*.5))),vec3(.05,.085,.04),smoothstep(.48,.56,wood)); k = mix(k,vec3(.27,.2,.17),steep); k = mix(k,vec3(.75,.7,.78),smoothstep(3.2,4.8,p.y+wood)*smoothstep(.65,.85,n.y));
        float sh = 1., s = .5; for (int i=0;i<10;i++) { vec3 z = p+sun*s; sh = min(sh,.5+(z.y-land(z.xz,0))/(s*.14)); s *= 1.55; } sh = clamp(sh,0.,1.);
        c = k*(warm*2.7*max(dot(n,sun),0.)*sh+mix(vec3(.26,.29,.42),vec3(.03,.04,.09),night)*(.6+.4*n.y)); } else t = 170.;
    vec4 m = mist(eye,rd,t); if (hit) c = mix(c,m.rgb,m.a); else c = mix(c,m.rgb,m.a*smoothstep(.16,-.03,rd.y));
    for (int i=0;i<%d;i++) {
        float f = who[i], size = fleet[i].w; if (size < .01) continue; vec3 at = fleet[i].xyz, o = eye-at; float mid = -dot(o,rd); if (mid < 0. || mid > t+size) continue; vec3 near = o+rd*mid; if (dot(near+vec3(0,size*.35,0),near+vec3(0,size*.35,0)) > size*size*3.4) continue;
        // Envelope: a sphere drawn down to a mouth.
        float level = tone(.05+.88*fract(f*.618)), fire = clamp(.12+.55*level*level*2.+powers.x*(.7+.3*sin(time*2.3+f*2.))+night*(.45+.75*level),0.,1.7); float s = mid-size*1.6, d = 1.; vec3 p; float px = mid*.0016;
        for (int j=0;j<22;j++) { p = (o+rd*s)/size; float y = p.y, r = length(p.xz), w = y > -.12 ? 0. : (y+.12); float env = y > -.12 ? length(p)-1. : (r-mix(1.,.2,smoothstep(0.,1.,pow(clamp(-w/1.18,0.,1.),1.15))))*.72; env = max(env,-1.27-y); float basket = max(max(abs(p.x),abs(p.z))-.115,abs(y+1.72)-.09); d = min(env,basket); if (d*size < px*.5) break; s += d*size*.92; if (s > mid+size*1.7) break; }
        p = (o+rd*s)/size; vec3 b; float cover = 0.;
        if (d*size < px*1.5 && s < t) {
            cover = 1.; if (p.y < -1.5) { b = vec3(.3,.18,.09)*(.7+.3*sin(p.y*150.)*sin((p.x+p.z)*90.))*(warm*(.6+.4*sign(dot(p.xz,sun.xz)))+.25*(1.-night)+.04); b += vec3(1.,.55,.2)*fire*.18; }
            else { float a = atan(p.z,p.x)+f+time*.02; vec3 n = normalize(vec3(p.x,p.y > -.12 ? p.y : -.45,p.z)); float gore = cos(a*16.); n = normalize(n+vec3(-sin(a),0.,cos(a))*-sin(a*16.)*.16*sqrt(max(1.-p.y*p.y,0.)));
                vec3 k = cloth(vec3(0.,p.y,0.),f,mod(a,TAU)); float l = dot(n,sun); float through = pow(max(dot(rd,sun),0.),2.)*.55; b = k*(warm*(1.9*max(l,0.)+.42*max(.4-l,0.)*(1.+through*2.))+mix(vec3(.3,.34,.47),vec3(.025,.035,.08),night)*(.65+.35*n.y));
                b += k*mix(vec3(1.,.58,.22),vec3(1.,.75,.42),.4)*fire*(.28+1.25*exp(-pow((p.y+.75)*1.25,2.)))*(.6+1.7*night+.4*powers.x)*(1.+.16*gore); b += vec3(1.,.9,.8)*pow(max(dot(reflect(rd,n),sun),0.),24.)*.35*(1.-night); b *= .93+.07*gore; }
        } else {
            // Ropes, and the burner's flame between basket and mouth.
            vec3 z = near/size; float x = dot(z,right), y = z.y; if (y < -1.25 && y > -1.64) { float rope = min(abs(x-.11-(y+1.64)*.2),abs(x+.11+(y+1.64)*.2)); cover = smoothstep(px*1.6/size,0.,rope)*.75; b = vec3(.12,.09,.08)+warm*.1; }
        }
        vec4 g = mist(eye,rd,mid); c = mix(c,mix(b,g.rgb,g.a*.92),cover*step(mid,t)); vec3 z = near/size-vec3(0.,-1.42,0.); vec2 l = vec2(dot(z,right),z.y); if (mid < t) c += mix(vec3(1.,.5,.14),vec3(.6,.75,1.),smoothstep(.0,-.12,l.y)*.5)*fire*(exp(-dot(l*vec2(9.,4.2),l*vec2(9.,4.2)))*.85*step(p.y,9.)+.06*(night+powers.x)*exp(-length(z)*2.4))*(1.-g.a);
    }
    c *= 1.-.42*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
""".replace("%d", str(BALLOONS))


class BalloonDawn:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.air = self.night = self.fiesta = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key = frame.seed
            rng = np.random.default_rng(int(frame.seed * (1 << 30)))
            self.s, self.home = frame.seed * 60., rng.uniform(-300, 300, 2)
            self.spread, self.wait = rng.random((BALLOONS, 4)), rng.permutation(BALLOONS) / BALLOONS
            self.spread[:, 0] = (np.arange(BALLOONS) * .618 + rng.random()) % 1
        step = self.ears.hear(frame)
        pace = .1 + 1.3 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.s += step * self.pace
        self.air += step
        self.night = kit.approach(self.night, frame.powers[2], step, 1.3)
        self.fiesta = kit.approach(self.fiesta, frame.powers[1], step, 1.4)

    def _spot(self):
        """The camera rides in its own balloon, drifting along one valley."""
        s = self.s
        return np.array([self.home[0] + 2.5 * math.sin(s * .031), 3.9 + .55 * math.sin(s * .043), self.home[1] - s * .42])

    def camera(self):
        s, eye = self.s, self._spot()
        yaw = .3 * math.sin(s * .037)
        return kit.view_basis(eye, eye + [math.sin(yaw), -.045 + .035 * math.sin(s * .029), -math.cos(yaw)])

    def fleet(self):
        """Balloons keep to lanes ahead of the camera. One that falls behind returns far ahead, small in the haze."""
        eye, long = self._spot(), 48.
        lane, start, lift, size = self.spread.T
        ahead = (start * long + lane * 3. - self.s * .3) % long - 4.
        side = (lane - .5) * (4. + 1.15 * np.maximum(ahead, 0.))
        side += np.sign(side) * 2.1 + .8 * np.sin(self.air * .05 + start * 20.)
        height = 1.9 + 4.6 * lift + .35 * np.sin(self.air * .13 + lift * 30.)
        # Fourteen always fly; the rest rise from the valley for the fiesta.
        extra = np.clip(self.fiesta * 1.7 - self.wait * .7, 0, 1) * (self.wait > .46)
        up = np.where(self.wait > .46, extra * extra * (3 - 2 * extra), 1.)
        far = np.clip((long - 4. - ahead) / 9., 0, 1) * np.clip(ahead + 4., 0, 1)
        place = np.stack((eye[0] + side, height - 7. * (1 - up), eye[2] - ahead), axis=1)
        return np.column_stack((place, (.85 + .4 * size) * far * (up > .01)))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        fleet = self.fleet()
        order = np.argsort(-np.linalg.norm(fleet[:, :3] - eye, axis=1))
        sun = np.array([-.5 + .12 * math.sin(self.s * .02), .19 + .05 * math.sin(self.s * .017), -1.])
        for name, value in (("fleet", fleet[order]), ("who", order)):
            if name in self.view.program:
                self.view.program[name].write(value.astype("f4").tobytes())
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd),
                      sun=tuple(sun / np.linalg.norm(sun)), night=self.night, drift=self.air, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return BalloonDawn(ctx, folder)
