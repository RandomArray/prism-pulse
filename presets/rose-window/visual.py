"""A cathedral at sunrise. A great rose window pours colored light down the nave."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd, sun;     // sun: the way its light travels
uniform float turn;
out vec4 color;
const float WIDE = 5., SPRING = 7.5, BAY = 4.4;
const vec2 ROSE = vec2(0.,7.6);
const float SIZE = 3.7;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float puff(vec2 p) { vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
    return mix(mix(hash2(i),hash2(i+vec2(1,0)),f.x),mix(hash2(i+vec2(0,1)),hash2(i+1.),f.x),f.y); }
vec3 jewel(float h) {
    vec3 c = h < .34 ? vec3(.05,.14,.95) : h < .56 ? vec3(.95,.05,.07) : h < .7 ? vec3(1.,.6,.08) : h < .83 ? vec3(.05,.62,.25) : h < .93 ? vec3(.5,.08,.8) : vec3(1.,.9,.7);
    float a = (knobs.z-.5)*TAU; vec3 k = vec3(.57735);
    return max(c*cos(a)+cross(k,c)*sin(a)+k*dot(k,c)*(1.-cos(a)),0.);
}
// Colored glass at a point on the west wall; black where there is stone or lead. `soft` blurs the leading.
vec3 glass(vec2 w, float soft) {
    vec2 p = (w-ROSE)/SIZE; float r = length(p), e = .006+soft;
    if (r > 1.02) {
        // Five tall lancets below the rose.
        float k = floor(w.x/1.5+.5); if (abs(k) > 2.5) return vec3(0.);
        vec2 l = vec2(w.x-k*1.5,w.y); float top = 3.1-.22*abs(k), tip = l.y < top ? abs(l.x) : length(vec2(abs(l.x)+.5,l.y-top))-.5;
        float in_ = smoothstep(.52,.52-e*4.,tip)*smoothstep(.9,.9+e*4.,l.y); if (in_ <= 0.) return vec3(0.);
        vec2 g = vec2(l.x/.26+.5*mod(floor(l.y/.3),2.),l.y/.3), i = floor(g), f = abs(fract(g)-.5);
        float h = hash2(i+k*17.), pane = .5+.7*hash2(i*2.3+k)+.3*(puff(l*40.)-.5), lead = smoothstep(.5,.5-.09-soft*3.,max(f.x,f.y));
        float saint = smoothstep(.27+e*3.,.27,length((l-vec2(0.,1.9))/vec2(.8,2.6))+.04*sin(l.y*9.));
        vec3 c = mix(jewel(h*.62),jewel(.36+.55*fract(h*9.+k*.37)),saint);
        return c*pane*in_*mix(1.,lead,.92)*(.45+1.2*tone(.08+.13*(k+2.)+.1*h));
    }
    float ring = r < .17 ? 0. : r < .5 ? 1. : r < .83 ? 2. : 3., many = ring == 0. ? 6. : ring == 1. ? 12. : 24.;
    float a = atan(p.y,p.x)/TAU+turn*(ring == 1. ? .22 : ring == 2. ? -.13 : ring == 3. ? .08 : -.35);
    if (ring == 2.) a += .5/24.;
    float id = floor(a*many), f = fract(a*many)-.5, x = f*TAU*r/many, d;     // d: distance inside the opening
    if (ring == 0.) d = min(.15-r,abs(f)*r*.9+.02);
    else if (ring == 1.) { float y = (r-.34)/.15; d = .082*sqrt(max(1.-y*y*.96,0.))*(.72+.4*y)-abs(x); d = min(d,min(r-.19,.485-r)); }
    else if (ring == 2.) { float y = (r-.665)/.155; d = .083*sqrt(max(1.-y*y*.97,0.))*(.8+.25*y)-abs(x); d = min(d,min(r-.515,.82-r)); }
    else d = .062-length(vec2(x,r-.91));
    // Small stars fill the stone between the petals.
    float star = ring == 1. ? .028-length(vec2((.5-abs(f))*TAU*r/many,r-.463)) : ring == 2. ? .03-length(vec2((.5-abs(f))*TAU*r/many,r-.795)) : -1.;
    float who = mod(id,many)+ring*31.; if (star > d) { d = star; who += 400.; }
    float open_ = smoothstep(0.,e*1.6,d); if (open_ <= 0.) return vec3(0.);
    // Panes within each opening, joined with lead.
    vec2 g = vec2(x*28.,r*(ring == 3. ? 20. : 26.)); g.x += .5*mod(floor(g.y),2.); vec2 i = floor(g), k = abs(fract(g)-.5);
    float h = hash2(i+who*3.7), lead = smoothstep(.5,.4-soft*4.,max(k.x,k.y))*smoothstep(0.,.006+soft,abs(d-.021));
    float family = ring == 0. ? .62 : mod(who,2.) < .5 ? .1 : ring == 2. ? .45 : .5;
    if (d < .021) family = ring == 2. ? .6 : .2;
    if (who > 399.) family = .65;
    vec3 c = jewel(mix(family,h,.22+.12*step(.8,h)));
    float level = tone(.05+.8*(ring == 0. ? .05 : mod(who,many)/many));
    c *= .5+.7*hash2(i*1.7+who)+.25*(puff(p*90.)-.5);
    return c*open_*mix(1.,lead,.9)*(.42+1.35*level+.55*echo(r*3.,2.2,1.3));
}
// The nave: a pointed vault on slim columns.
float map(vec3 p) {
    float x = abs(p.x), z = mod(p.z-1.6,BAY)-BAY*.5, reach = 7.4, off = reach-WIDE-1.;
    float vault = p.y < SPRING ? WIDE+1.-x : reach-length(vec2(x+off,p.y-SPRING));
    float rib = max(length(vec2(vault,z))-.17,-1.);
    // Diagonal ribs cross each bay overhead.
    if (p.y > SPRING) rib = min(rib,length(vec2(vault,(abs(z)-(1.-x/(WIDE+1.))*0.-BAY*.5*(1.-x/(WIDE+1.)))*.75))-.085);
    vec2 c = vec2(x-WIDE+.1,z); float a = atan(c.y,c.x), col = length(c)-.42-.05*cos(a*8.);
    float base_ = max(length(c)-.72,p.y-.55), cap = max(length(c)-.42-.35*smoothstep(-.7,0.,p.y-SPRING),abs(p.y-SPRING+.35)-.35);
    if (p.y > SPRING+.2) col = 9.;
    float seats = 9.;
    return min(min(vault,rib),min(min(col,base_),min(cap,min(p.y,p.z))));
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.);
    vec3 rd = normalize(fwd*1.05+q.x*right+q.y*up), o = eye, c = vec3(0.); float t = 0., d;
    float blaze = (.5+1.5*knobs.y)*(1.+1.5*powers.y);
    for (int i=0;i<84;i++) { d = map(o+rd*t); if (d < .002*(1.+t*.3) || t > 60.) break; t += d*.9; }
    vec3 p = o+rd*t; vec2 e = vec2(.003+.0006*t,0.);
    vec3 n = normalize(vec3(map(p+e.xyy)-map(p-e.xyy),map(p+e.yxy)-map(p-e.yxy),map(p+e.yyx)-map(p-e.yyx))+1e-7);
    vec3 warm = mix(vec3(1.,.68,.38),dye(.06),.2);
    if (p.z < .03) {
        vec3 g = glass(p.xy,0.); float lit = max(g.x,max(g.y,g.z)), r = length(p.xy-ROSE)/SIZE;
        float course = smoothstep(.02,.05,abs(fract(p.y*1.6)-.5)*-1.+.5);
        c = vec3(.16,.13,.11)*(.55+.4*puff(p.xy*5.))*(.7+.3*course)*(.35+.5*exp(-abs(r-1.05)*4.));
        c *= r < 1.02 ? .55 : 1.;
        c = mix(c,g*2.3*blaze,step(.02,lit));
        c += warm*.25*smoothstep(.07,0.,abs(r-1.06))*(.4+.6*blaze*.5);
    } else {
        float ao = clamp(map(p+n*.35)/.35,0.,1.)*.6+.4*clamp(map(p+n*1.2)/1.2,0.,1.);
        vec2 brick = abs(n.x) > .5 ? p.zy : p.xz; vec3 stone = vec3(.42,.36,.3)*(.72+.35*puff(brick*3.)+.12*puff(brick*17.));
        bool ground = p.y < .02;
        if (ground) {
            // Inlaid marble, polished by a thousand years of feet.
            vec2 g = p.xz/1.1, i = floor(g), f = fract(g)-.5; float dia = abs(f.x)+abs(f.y);
            stone = mix(vec3(.3,.26,.23),vec3(.1,.09,.1),step(dia,.38))*(.8+.4*hash2(i))*smoothstep(.5,.47,max(abs(f.x),abs(f.y)));
            stone = mix(stone,vec3(.36,.17,.1),step(abs(dia-.42),.025));
        }
        // Trace back along the sunlight to the glass it came through.
        vec3 w = p-sun*(p.z/sun.z); float face = max(dot(n,-sun),0.);
        vec3 paint = glass(w.xy,.012+p.z*.0009)*face*step(0.,w.y);
        vec3 toRose = vec3(ROSE,0.)-p; float dist = length(toRose);
        vec3 sky = mix(vec3(.42,.42,.62),dye(.6)*.6,.25)*(max(dot(n,toRose/dist),0.)*42./(18.+dist*dist)+.2);
        c = stone*(paint*9.*blaze+sky*blaze*(.6+.5*mood.x)*ao+warm*.16*ao);
        c += stone*warm*powers.z*(.35+.25*ao)*exp(-p.y*.12);
        if (ground) {
            vec3 m = reflect(rd,n); float fres = .06+.55*pow(1.-max(dot(n,-rd),0.),4.);
            vec2 wob = .05*(vec2(puff(p.xz*5.),puff(p.xz*5.+9.))-.5); vec3 h = p+m*(-p.z/min(m.z,-1e-3));
            if (m.z < 0. && abs(h.x) < WIDE) c += glass(h.xy+wob*3.,.02)*fres*3.4*blaze;
        }
        c = mix(c,mix(vec3(.05,.05,.1),dye(.62)*.09,.3)*blaze,1.-exp(-t*.022));
    }
    // Colored shafts hang in the incense.
    vec3 beams = vec3(0.); float far = min(t,34.), grain = fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584))));
    const int N = 30;
    for (int i=0;i<N;i++) {
        float s = far*(float(i)+grain)/float(N); vec3 a = o+rd*s, w = a-sun*(a.z/sun.z);
        if (w.y < .8 || length(w.xy-ROSE) > SIZE*1.02 && w.y > 3.7) continue;
        float smoke = .35+1.1*puff(a.xy*.6+vec2(time*.05,a.z*.4-time*.03));
        beams += glass(w.xy,.045)*smoke*exp(-a.z*.045);
    }
    float along = max(dot(rd,-sun),0.);
    c += beams*far/float(N)*(.05+.32*knobs.w)*blaze*(.7+.9*pow(along,3.));
    c += warm*pow(max(1.-length(o.xy+rd.xy*max(-o.z/min(rd.z,-1e-3),0.)-ROSE)/9.,0.),3.)*.1*blaze*step(rd.z,0.);
    // Candles rise and float through the nave.
    if (powers.z > .001) for (int k=0;k<9;k++) {
        float z = eye.z-1.5-float(k)*1.55; if (z < .5) break;
        float s = (z-eye.z)/rd.z; if (s < 0. || s > t) continue;
        vec2 a = (o+rd*s).xy/vec2(1.25,1.5)+vec2(float(k)*.37,0.); float col = floor(a.x), h = hash2(vec2(col,float(k)+3.)); a.y += h*7.-.12*sin(time*.35+h*40.);
        vec2 i = floor(a); float v = hash2(i+float(k)*5.); if (v > .62) continue;
        vec2 f = (fract(a)-.5+.25*(vec2(v,fract(v*57.))-.3))*vec2(1.25,1.5); float y = (o+rd*s).y; if (y < .4 || y > SPRING+2.) continue;
        float flick = .85+.15*sin(time*(3.+v*4.)+v*50.), wax = step(abs(f.x),.035)*step(abs(f.y+.17),.13);
        vec2 l = f/vec2(1.,1.+.8*step(0.,f.y)); float show = powers.z*smoothstep(0.,.3,powers.z*1.4-v);
        c = mix(c,vec3(.75,.6,.42)*(.25+1.1*smoothstep(-.3,-.04,f.y)),wax*show);
        c += warm*show*flick*(1.8*exp(-dot(l,l)*900.)+.13*exp(-length(f)*9.))*(.6+.8*tone(v*1.2));
    }
    c *= 1.-.5*dot(uv-.5,uv-.5);
    color = vec4(max(c,0.),1.);
}
"""


class RoseWindow:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.turn = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s = frame.seed, frame.seed * 60.
            self.turn = 0.
        step = self.ears.hear(frame)
        pace = .1 + .9 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.s += step * self.pace
        self.turn += step * .35 * frame.powers[0]

    def camera(self):
        """A long, slow arc between the doors and the window, sinking toward the lit floor and rising again."""
        s = self.s
        z = 13. + 4. * math.cos(s * .09)
        eye = np.array([2.4 * math.sin(s * .067), 3.7 + 2. * math.sin(s * .053 + 1.), z])
        target = np.array([.9 * math.sin(s * .041), 4.3 + 1.4 * math.sin(s * .047), 0.])
        return kit.view_basis(eye, target)

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        # The sun climbs and swings a little, so the painted floor crawls over the stones.
        sun = np.array([.24 * math.sin(self.s * .037), -.5 - .1 * math.sin(self.s * .029), 1.])
        heard = self.ears.listen(frame, target, audio)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd),
                      sun=tuple(sun / np.linalg.norm(sun)), turn=self.turn, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return RoseWindow(ctx, folder)
