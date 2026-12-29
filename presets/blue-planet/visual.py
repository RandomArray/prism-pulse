"""One orbit after another around a living planet, through day, sunset, city lights and aurora."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd, sun;
uniform sampler3D fog;
uniform float weather, crown, meteors, cities;
out vec4 color;
const vec3 POLE = vec3(.17,.97,.17);      // the magnetic pole, a little off the axis
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloudy(vec3 p) { return puff(p)*.5+puff(p*2.03+3.1)*.26+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07+puff(p*17.1+5.)*.04; }
vec2 ball(vec3 o, vec3 d, float r) { float b = dot(o,d), k = b*b-dot(o,o)+r*r; return k < 0. ? vec2(1e4,-1e4) : vec2(-b-sqrt(k),-b+sqrt(k)); }
float sky_(vec3 p) {
    // Weather: big swirls drag fine wisps around with them, in bands that follow the latitude.
    vec3 q = p*2.6+vec3(weather*.02,0.,weather*.013); vec3 w = vec3(puff(q*.9+3.),puff(q*.9+8.),puff(q*.9+13.))-.5; q += w*1.7; q.y *= 1.5; float c = puff(q)*.34+puff(q*2.3+w)*.25+puff(q*5.1+w)*.17+puff(q*11.)*.11+puff(q*23.)*.075+puff(q*49.)*.055; return smoothstep(.56-.16*knobs.y,.78-.12*knobs.y,c+.05*cos(p.y*9.));
}
vec3 heaven(vec3 d) {
    float band = exp(-pow(dot(d,normalize(vec3(.5,.3,-.8)))*3.2,2.)), dust = cloudy(d*4.); vec3 c = vec3(.002,.003,.007)+mix(vec3(.05,.06,.1),vec3(.12,.08,.07),dust)*band*smoothstep(.3,.7,dust)*2.;
    for (int k=0;k<3;k++) { float f = float(k); vec3 g = d*(46.+44.*f), i = floor(g), o = fract(g)-.5; float h = hash3(i+f*9.); if (h < .9-.14*band) continue; o -= (vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.6; float r = length(o-d*dot(o,d)), big = pow(fract(h*911.),7.); c += mix(vec3(.65,.8,1.),vec3(1.,.75,.5),fract(h*47.))*exp(-r*r*(1500.-900.*big))*(.35+2.4*big)*(.7+.7*tone(fract(h*7.)*.9)); } return c;
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.25+q.x*right+q.y*up); vec2 hit = ball(eye,rd,1.); vec3 c; float power = .55+.9*knobs.w; float grain = fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584))));
    vec3 blue = mix(vec3(.24,.5,1.),dye(.6),.18), amber = mix(vec3(1.,.42,.14),dye(.03),.2); float near = -dot(eye,rd), low = length(eye+rd*near)-1.; vec3 edge = normalize(eye+rd*max(near,0.)); bool land_ = hit.x > 0. && hit.x < 1e3;
    if (land_) {
        vec3 p = eye+rd*hit.x, v = -rd; float day = dot(p,sun), lit = smoothstep(-.06,.2,day), dusk = exp(-pow((day-.02)*9.,2.)), view = max(dot(p,v),0.);
        vec3 w = p*1.35+1.7; w += .7*(vec3(puff(w*1.3),puff(w*1.3+5.),puff(w*1.3+9.))-.5); float h = cloudy(w*1.5)+.05*(puff(w*30.)-.5); float land = smoothstep(.505,.515,h), high = smoothstep(.52,.72,h), cold = smoothstep(.74,.86,abs(p.y)+.16*(h-.5)+.1*(puff(p*9.)-.5));
        float wet = puff(p*3.+20.)*.6+puff(p*9.)*.4-.32*exp(-pow((abs(p.y)-.42)*5.,2.)); vec3 ground = mix(vec3(.55,.36,.17),vec3(.05,.15,.035),smoothstep(.27,.5,wet)); ground = mix(ground,vec3(.27,.22,.18),high*.8)*(.35+.6*puff(p*42.)+.6*puff(p*125.))*(1.+4.*(puff(p*31.)-puff(p*31.+sun*.25))+2.4*(puff(p*78.)-puff(p*78.+sun*.3))); ground = mix(ground,vec3(.85,.9,.95),max(cold,smoothstep(.72,.8,h)));
        vec3 sea = mix(vec3(.006,.03,.09),vec3(.02,.2,.25),smoothstep(.44,.51,h)); sea = mix(sea,dye(.55)*.1,.15); vec3 half_ = normalize(sun+v); float glint = pow(max(dot(p,half_),0.),420.)*.75*(.6+.8*puff(p*60.))+pow(max(dot(p,half_),0.),40.)*.2;
        float cover = sky_(p), shade = sky_(normalize(p+sun*.012)); vec3 light = mix(amber*.62,vec3(1.,.97,.92),smoothstep(.0,.35,day))*lit*power*1.5; c = mix(sea+glint*(1.-cover),ground,land)*light*(1.-.6*shade); c = mix(c,vec3(.95)*light*(.75+.35*(cover-shade)*2.),cover*.93);
        // Night: towns gather along coasts and rivers, and roads link them.
        float night = smoothstep(.06,-.1,day); if (night > 0.) {
            float folk = smoothstep(.38,.62,puff(p*7.+4.))*smoothstep(.0,.05,h-.505)*(1.-smoothstep(.56,.68,h))*(1.-cold); vec3 town = vec3(0.); float level = tone(.05+.85*puff(p*5.+2.));
            for (int k=0;k<3;k++) { float f = float(k); vec3 g = p*(95.+105.*f), i = floor(g), o = fract(g)-.5; float r = hash3(i+f*5.); float d = length(o-(vec3(fract(r*61.),fract(r*177.),fract(r*317.))-.5)*.5); town += mix(vec3(1.,.6,.24),vec3(1.,.85,.62),fract(r*91.))*step(1.-.75*folk,r)*exp(-d*d*28.)*(1.2-.25*f); }
            float road = pow(1.-abs(2.*puff(p*23.)-1.),26.)*folk; float wave = echo(length(p-normalize(eye))*4.,1.5,1.6); town += vec3(1.,.62,.28)*(road*.35+folk*folk*.16); town = mix(town,town.r*dye(.1+level*.5)*1.6,cities*.65); c += town*night*(1.-.82*cover)*(1.3+1.*level+.7*wave+cities*(1.3*level+1.6*wave));
            // Storms flicker softly inside the cloud tops.
            vec3 i = floor(p*11.); float r = hash3(i+floor(time*.4+hash3(i)*7.)), beat_ = fract(time*.4+hash3(i)*7.); if (!gentle && r > .93) { vec3 o = fract(p*11.)-.5; c += vec3(.6,.7,1.)*cover*night*exp(-dot(o,o)*14.)*exp(-pow((beat_-.5)*6.,2.))*(.6+1.*mood.x); }
            c += vec3(.014,.022,.045)*night*(cover+.25); }
        float air = pow(1.-view,3.2); c = mix(c,mix(amber*.6,blue,smoothstep(-.02,.3,day))*lit*power*(.7+.5*lit),clamp(air*.85+.05*lit,0.,1.)*max(lit,.0)); c += amber*dusk*.05*power;
    } else c = heaven(rd);
    // The thin shell of air, seen edge on, with the green line of airglow above it.
    float rim = land_ ? 0. : max(low,0.), day = dot(edge,sun); if (near > 0.) {
        float forward = pow(max(dot(rd,sun),0.),6.), lit = smoothstep(-.28-.1*forward,.12,day), fade = land_ ? exp(-pow(-low*14.,1.)*1.) : 1.; vec3 tint = mix(mix(amber*1.6,vec3(.7,.55,.6),smoothstep(.0,.014,rim)),blue*1.25,smoothstep(-.1,.2,day+rim*7.)); c += tint*lit*(exp(-rim*85.)*.95+exp(-rim*300.)*.8*(.3+forward*2.))*fade*power*.85; c += mix(vec3(.12,.5,.2),dye(.4)*.5,.3)*exp(-pow((rim-.021)*230.,2.))*(land_ ? 0. : 1.)*(.13+.1*mood.z)*(1.-lit*.9); c += amber*forward*exp(-rim*40.)*fade*lit*.6;
    }
    // Aurora stands on the ring around the magnetic pole, where curtains fold and drift.
    vec2 shell = ball(eye,rd,1.062); float a = max(shell.x,0.), b = land_ ? min(hit.x,shell.y) : shell.y; if (b > a && b < 1e3) { b = min(b,a+2.2); float part = (b-a)/30.; vec3 glow = vec3(0.); vec3 pole = normalize(POLE), px = normalize(cross(pole,vec3(1,0,0))), py = cross(pole,px);
        for (int i=0;i<30;i++) { vec3 p = eye+rd*(a+(float(i)+grain)*part); float r = length(p), high = (r-1.014)/.048; if (high < 0. || high > 1.) continue; p /= r; float s = dot(p,pole); if (abs(s) < .72) continue; float angle = atan(dot(p,px),dot(p,py)), lat = acos(abs(s)); vec2 ring = vec2(cos(angle),sin(angle));
            float fold = puff(vec3(ring*2.2,time*.02))*.5+puff(vec3(ring*6.,time*.035+4.))*.25, off = (lat-.4-.13*(fold-.37)*2.+.05*crown)*(24.-12.*crown), curtain = exp(-off*off*5.)+.5*exp(-pow(off+1.6,2.)*7.); float ray = .35+1.1*pow(puff(vec3(ring*30.,time*.09)),2.)*2., level = tone(.05+.85*fract(angle*.8+.1)); vec3 k = mix(mix(vec3(.1,1.,.45),dye(.4),.3),mix(vec3(.75,.15,.6),dye(.85),.4),smoothstep(.12,.75,high)); glow += k*curtain*ray*exp(-high*2.7)*smoothstep(0.,.09,high)*(.35+1.1*level+2.*crown); }
        c += glow*part*19.*smoothstep(.3,-.12,dot(edge,sun)); }
    // Shooting stars burn up below us.
    if (meteors > .003) for (int i=0;i<16;i++) { float f = float(i), life = 1.3+1.4*hash(f), go = time/life+hash(f+9.), id = floor(go); go = fract(go); vec3 at = normalize(normalize(eye)+fwd*(.12+.5*hash(f+id*3.1))+right*(hash(f+id*7.7)-.5)*.9)*(1.075-.055*go); vec3 dir = normalize(right*(hash(f+id*1.3)-.5)*.8-fwd*.5-normalize(eye)*.25); at += dir*go*.16; vec3 o = at-eye; float z = dot(o,rd); if (z < 0.) continue; vec3 w = o-rd*z, u = normalize(dir-rd*dot(dir,rd)); float al = dot(w,u), ac = length(w-u*al)/z; float tail = smoothstep(-.002,.004,al)*exp(-max(al,0.)*(24.+20.*go))*smoothstep(0.,.1,go)*smoothstep(1.,.6,go); c += mix(vec3(1.,.85,.6),vec3(.4,1.,.7),smoothstep(0.,.06,al))*meteors*tail*exp(-ac*ac*2.5e5)*2.8; }
    if (!land_) { float s = max(dot(rd,sun),0.), clear = smoothstep(-.002,.012,rim+step(near,0.)); c += vec3(1.,.96,.88)*(smoothstep(.99965,.9998,s)*14.*clear+pow(s,900.)*1.6*clear+pow(s,50.)*.16)*power; vec2 k = vec2(dot(rd-sun,right),dot(rd-sun,up)); if (s > .5) c += vec3(1.,.9,.75)*exp(-abs(k.y)*60.)*exp(-abs(k.x)*4.)*.22*clear*power; }
    c = c/(1.+.16*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class BluePlanet:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.weather = self.crown = self.meteors = self.cities = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
            self.fog = kit.noise_volume(self.gl)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.weather = frame.seed, frame.seed * 300., frame.seed * 500.
        step = self.ears.hear(frame)
        pace = .15 + 1.7 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.s += step * self.pace
        self.weather += step
        self.crown = kit.approach(self.crown, frame.powers[0], step, .8)
        self.meteors = kit.approach(self.meteors, frame.powers[1], step, .5)
        self.cities = kit.approach(self.cities, frame.powers[2], step, .7)

    def camera(self):
        s = self.s
        orbit, node = s * .035, s * .0041
        # A steep orbit, whose plane turns slowly so that each lap crosses new ground.
        a = np.array([math.cos(node), 0., math.sin(node)])
        b = np.array([-math.sin(node) * .42, .9075, math.cos(node) * .42])
        out, ahead = a * math.cos(orbit) + b * math.sin(orbit), b * math.cos(orbit) - a * math.sin(orbit)
        side = np.cross(ahead, out)
        eye = out * (1.15 + .035 * math.sin(s * .043))
        look = ahead - out * (.6 + .07 * math.sin(s * .057)) + side * .3 * math.sin(s * .031)
        return kit.view_basis(eye, eye + look, out + side * .16 * math.sin(s * .039))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        sun = np.array([.93, .12, .35])
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      sun=tuple(sun / np.linalg.norm(sun)), weather=self.weather, crown=self.crown, meteors=self.meteors,
                      cities=self.cities, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return BluePlanet(ctx, folder)
