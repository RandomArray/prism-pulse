"""Colossal slabs stand in a desert at dusk. The signs carved into them burn with the music."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, lift, sand, dark;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
vec3 stars(vec3 d, float size) {
    vec3 c = vec3(0.); for (int k=0;k<3;k++) { float f = float(k); vec3 g = d*(38.+40.*f), i = floor(g), o = fract(g)-.5; float h = hash3(i+f*9.); if (h < .94) continue; o -= (vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.6; float r = length(o-d*dot(o,d)), big = pow(fract(h*911.),7.); c += mix(vec3(.65,.8,1.),vec3(1.,.75,.5),fract(h*47.))*exp(-r*r*(1500.-900.*big)/size)*(.3+2.2*big)*(.7+.7*tone(fract(h*7.)*.9)); } return c;
}
float grain() { return fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))); }
uniform float run;
const vec3 SUN = normalize(vec3(.4,.155,1.)), UP = vec3(0.,1.,0.);
const float CELL = 26., DISC = .072;
float dune(vec2 p, bool fine) {
    // Warped ridges with a long windward side and a steep lee. A valley follows the road.
    vec2 q = p*.085; q.x += 1.5*puff(vec3(q*.9,1.)); float a = fract(q.y*.55+q.x*.13+1.1*puff(vec3(q*.55,4.))), crest = a < .74 ? smoothstep(0.,1.,a/.74) : pow(1.-(a-.74)/.26,1.35), h = crest*(1.1+3.*puff(vec3(q*.7,8.)))+.9*puff(vec3(p*.17,2.)); if (fine) h += .05*puff(vec3(p*1.3,6.)); return h*(.45+1.1*knobs.y)*mix(.34,1.15,smoothstep(2.,17.,abs(p.x)))-2.4;
}
struct Slab { float d, id, edge; vec3 at; float broad; };
Slab slab(vec3 p) {
    vec2 cell = floor(p.xz/CELL); float id = hash2(cell+floor(seed*170.)), side = cell.x < 0. ? -1. : 1.; vec3 size = vec3(1.7+1.3*id,7.+11.*fract(id*7.3),.7+.4*fract(id*5.1)), at = vec3((cell.x+.5)*CELL+side*1.5,size.y*.72-1.8,(cell.y+.5)*CELL+(id-.5)*9.); at.y += lift*(3.5+7.*fract(id*3.7))+.25*lift*sin(s_*.8+id*20.); vec3 l = p-at; l.xz = rot((id-.5)*1.1+lift*(s_*.12+id*4.))*l.xz; l.xy = rot((fract(id*11.)-.5)*(.16+.3*lift))*l.xy; vec3 q = abs(l)-size; float d = length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.)-.05;
    // Wind and time have worn the corners and taken bites out of the edges.
    float two = q.x+q.y+q.z-min(q.x,min(q.y,q.z))-max(q.x,max(q.y,q.z)); if (d < .5) { float n = puff(l*vec3(.9,.55,.9)+id*20.), m = puff(l*3.1+id*9.); d += smoothstep(-.9,.0,two)*max(n-.5,0.)*1.5+.035*m+.05*smoothstep(-.35,0.,two)*m; } return Slab(d,id,two,l,step(q.x,q.z)*step(q.y,q.z));
}
vec3 dusk() { return mix(vec3(1.,.5,.24),dye(.02),.3); }
vec3 air(vec3 d) { float y = max(d.y,0.), a = acos(clamp(dot(d,SUN),-1.,1.)); vec3 c = mix(mix(vec3(.1,.15,.36),dye(.66)*.25,.35),mix(dusk(),vec3(.8,.42,.42),smoothstep(.0,1.8,a))*.72,exp(-y*4.6)); c *= 1.-.88*dark; return c+dusk()*(exp(-a*3.4)*.45+exp(-a*12.)*.55)*(1.-.8*dark); }
vec3 sky(vec3 d) {
    float y = max(d.y,0.), a = acos(clamp(dot(d,SUN),-1.,1.)); vec3 c = air(d); vec2 w = d.xz/(y+.13); float k = cloud(vec3(w.x*.55+w.y*.2,w.y*1.5,run*.004+3.)), k2 = cloud(vec3(w.x*.55+w.y*.2+.12,w.y*1.5+.25,run*.004+3.)), veil = smoothstep(.48,.72,k)*smoothstep(.03,.22,y); vec3 lit = mix(vec3(.36,.24,.34),dusk()*1.25,clamp(.45+4.*(k-k2)+.5*exp(-a*2.),0.,1.))*(1.-.9*dark);
    c += stars(d,1.2)*(smoothstep(.1,.55,y)*.8+1.6*dark);
    // A dead world hangs low over the horizon.
    vec3 M = normalize(vec3(-.52,.36,1.)); vec3 r_ = normalize(cross(M,UP)), u_ = cross(r_,M); vec2 m = vec2(dot(d,r_),dot(d,u_))/.115; float mr = length(m); if (mr < 1. && dot(d,M) > 0.) { vec3 n = vec3(m,sqrt(1.-mr*mr)); float day = smoothstep(-.05,.6,dot(n,normalize(vec3(-.85,-.3,.35)))), rock = puff(n*4.)*.5+puff(n*9.)*.3+puff(n*23.)*.2; c = mix(c,c*.78+vec3(.95,.82,.74)*day*(.25+1.1*rock)*.75*(1.-.7*dark),smoothstep(1.,.985,mr)); }
    float disc = smoothstep(DISC+.0025,DISC-.0025,a); c = mix(c,lit,veil*.65*(1.-disc)); c = mix(c,mix(vec3(3.4,2.3,1.35),vec3(0.),smoothstep(0.,.6,dark)),disc*(1.-.45*veil*(1.-dark)));
    vec3 e = d-SUN; float turn_ = atan(dot(e,UP),dot(e,normalize(cross(SUN,UP)))), rays = .35+1.1*puff(vec3(cos(turn_)*3.2,sin(turn_)*3.2,s_*.03))+.9*pow(puff(vec3(cos(turn_)*9.,sin(turn_)*9.,s_*.05+3.)),2.)+.6*tone(abs(turn_)/3.15*.9); c += dark*(1.-disc)*vec3(1.,.86,.7)*(exp(-(a-DISC)*17.)*rays+2.2*exp(-abs(a-DISC)*260.)+.7*exp(-(a-DISC)*60.)); return c;
}
// Signs built from a few strokes on a small grid, so no two look alike.
float sign_(vec2 v, float h) {
    float d = 1e3; vec2 m = vec2(abs(v.x),v.y); if (h < .3) d = abs(length(v)-.21); else if (h < .55) d = abs(abs(v.x)+abs(v.y)-.25); else d = max(abs(m.x-.19),abs(v.y)-.26); if (fract(h*13.) > .4) d = min(d,max(abs(v.x),abs(v.y)-.3)); if (fract(h*29.) > .5) d = min(d,max(abs(v.y-.1*sign(fract(h*41.)-.5)),abs(v.x)-.24)); if (fract(h*53.) > .7) d = min(d,length(v-vec2(0.,.08))-.03); return d;
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.72+q.x*right+q.y*up), c; float t = .4, what = 0.; Slab s; float ground = 0.;
    for (int i=0;i<92;i++) {
        vec3 p = eye+rd*t; ground = (p.y-dune(p.xz,false))*.66; s = slab(p); vec2 edge = (step(vec2(0.),rd.xz)-fract(p.xz/CELL))*CELL/(rd.xz+vec2(1e-5)); float border = min(abs(edge.x),abs(edge.y))+.06, near = min(ground,s.d*.85);
        if (near < .0011*t+.001) { what = s.d*.85 < ground ? 2. : 1.; break; } t += max(min(near,border),.012); if (t > 170. || (p.y > 30. && rd.y > 0.)) break;
    }
    // A ray that skims an edge runs out of steps just short of it: count that as a hit.
    if (what < .5 && t < 170. && !(eye.y+rd.y*t > 30.) && min(ground,s.d) < .02*t) what = s.d*.85 < ground ? 2. : 1.;
    float shine = 1.-.9*dark; vec3 warm = mix(vec3(1.,.64,.36),dye(.05),.2)*shine; if (what < .5) c = sky(rd); else {
        vec3 p = eye+rd*t, n, base; float glow = 0., px = .0011*t, hollow = 1.; vec3 ink = mix(vec3(.45,.65,1.),dye(.5+s.id*.25),.7);
        if (what < 1.5) {
            vec2 e = vec2(.02+.003*t,0.); n = normalize(vec3(dune(p.xz-e.xy,true)-dune(p.xz+e.xy,true),2.*e.x,dune(p.xz-e.yx,true)-dune(p.xz+e.yx,true)));
            // Ripples run across the wind: gentle toward it, steep behind. They fade on the lee slopes.
            float bend = 2.6*puff(vec3(p.xz*.33,3.))+.9*puff(vec3(p.xz*1.1,5.)), f = fract(p.z*2.3+p.x*.55+bend*1.6), slope = f < .68 ? -.42 : .9, soft_ = smoothstep(.0,.12,f)*smoothstep(1.,.9,f)*smoothstep(.0,.07,abs(f-.68)), fade = smoothstep(.09,.012,px)*smoothstep(.72,.93,n.y)*(.35+.9*puff(vec3(p.xz*.2,7.))); n = normalize(n-vec3(.24,0.,1.)*slope*soft_*fade*.15);
            float grains = hash2(floor(p.xz*140.)), speck = mix(.5,grains,smoothstep(.012,.003,px)), tone_ = puff(vec3(p.xz*.6,1.)); base = mix(vec3(.74,.4,.2),vec3(.86,.55,.31),tone_)*mix(1.,.72+.56*speck,.7); base = mix(base,dye(.06)*.6,.08); n = normalize(n+(vec3(grains,.5,fract(grains*57.))-.5)*.16*smoothstep(.012,.003,px)); glow = step(.9955,hash2(floor(p.xz*70.)))*smoothstep(.02,.006,px)*(.25+2.*mood.y);
        } else {
            vec2 e = vec2(1.,-1.)*(.006+.0006*t); n = normalize(e.xyy*slab(p+e.xyy).d+e.yyx*slab(p+e.yyx).d+e.yxy*slab(p+e.yxy).d+e.xxx*slab(p+e.xxx).d); vec3 l = s.at; float grit = puff(l*7.)*.5+puff(l*19.)*.5, layer = puff(vec3(l.x*.6,l.y*3.7,l.z*.6)+s.id*7.), crack = pow(1.-abs(2.*puff(l*vec3(1.1,.7,1.1)+s.id*3.)-1.),40.); vec3 bump = vec3(puff(l*7.+vec3(.3,0.,0.))-puff(l*7.),puff(l*7.+vec3(0.,.3,0.))-puff(l*7.),puff(l*7.+vec3(0.,0.,.3))-puff(l*7.)); n = normalize(n-bump*.55*smoothstep(.12,.02,px));
            base = mix(vec3(.12,.105,.11),vec3(.24,.19,.165),layer)*(.55+.9*grit); base *= 1.-.75*crack; float dust = smoothstep(2.6,-.6,p.y-dune(p.xz,false)+1.5*(grit-.5))*(1.-lift)+smoothstep(.4,.9,n.y); base = mix(base,vec3(.7,.4,.22),clamp(dust,0.,1.)*.7);
            // Signs are cut into the two broad faces. Light rises through them from the ground.
            vec2 g = vec2(l.x*1.25+.5*step(.5,s.id),l.y*.95), cell = floor(g), v = (fract(g)-.5)*vec2(1.,1.12); float h = hash2(cell+s.id*40.), there = step(.42,hash2(cell+3.+s.id*9.))*smoothstep(.36,.5,puff(vec3(cell*.9,s.id*30.))+.08)*smoothstep(-.35,-.6,s.edge)*s.broad, stroke = sign_(v,h), cut = smoothstep(.034+px*1.3,.014,stroke)*there, rim = smoothstep(.085,.034,stroke)*there-cut; hollow = 1.-.65*cut; base *= 1.+.35*rim; float level = tone(clamp(fract(s.id*5.+cell.x*.09)*.85+.03,0.,1.)), high = level*24.+1.5+30.*lift, live = smoothstep(high+2.,high-4.,l.y+8.); glow = cut*live*(.35+2.*knobs.w)*(.55+.5*mood.x+1.3*level+1.1*lift)+smoothstep(.22,.03,stroke)*there*live*.09*(1.+2.*lift);
        }
        float key = max(dot(n,SUN),0.), shade = 1.; if (key > 0. || what > 1.5) { float k = .5; for (int i=0;i<11;i++) { vec3 o = p+n*.06+SUN*k; float b = min(slab(o).d,(o.y-dune(o.xz,false))*1.5); shade = min(shade,9.*b/k+.12); if (shade < .03) break; k += clamp(b,.4,3.4); } shade = clamp(shade,0.,1.); }
        float open_ = what > 1.5 ? .55+.45*clamp((p.y+2.)*.4,0.,1.) : clamp(.35+.35*slab(p+vec3(0.,.4,0.)).d,.35,1.); vec3 fill = (air(normalize(vec3(n.x,abs(n.y)*.6+.2,n.z*.4-.2)))*(.55+.35*n.y)+vec3(.05,.06,.11)*shine)*open_; if (what > 1.5) fill += vec3(.7,.33,.15)*max(.35-n.y*.4,0.)*.32*shine;
        c = base*(fill+warm*key*shade*3.3)*hollow; c += warm*pow(1.-max(dot(n,-rd),0.),4.)*shade*(what > 1.5 ? .4 : .1)*max(dot(rd,SUN),0.); c += (what > 1.5 ? ink*2.1 : vec3(1.,.85,.65)*shade)*glow; if (what < 1.5) { c += ink*(lift*.35*exp(-max(slab(p+vec3(0.,2.,0.)).d,0.)*.6)+.035*echo(length(p.xz-eye.xz),9.,.35)); }
        c = mix(c,air(normalize(vec3(rd.x,max(rd.y,.02),rd.z))),1.-exp(-pow(t*(.0105+.022*sand),1.45))); }
    // Dust streams low over the ground and catches the sun; a storm lifts it over everything.
    { float w = min(t,60.)/12., k = w*(.3+.4*grain()), clear_ = 1.; vec3 sum = vec3(0.), lit = dusk()*(.32+1.1*pow(max(dot(rd,SUN),0.),5.))*shine+vec3(.04,.03,.035); for (int i=0;i<12;i++) { vec3 p = eye+rd*k; k += w; float low = exp(-max(p.y+1.6,0.)*mix(1.5,.12,sand)), n = puff(vec3(p.x*.22-time*(.35+1.2*sand),p.y*.9,p.z*.16+time*.12))*.62+puff(vec3(p.x*.7-time*(.9+2.6*sand),p.y*2.3,p.z*.45))*.38, d = low*smoothstep(.44,.78,n)*(.035+.3*sand), a = 1.-exp(-d*w); sum += clear_*a*lit*mix(1.,.75+.6*n,sand); clear_ *= 1.-a; } c = c*clear_+sum; }
    c = c/(1.+.12*c); c *= 1.-.4*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class DuneMonolith:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.lift = self.sand = self.dark = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
            self.fog = kit.noise_volume(self.gl)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.age = frame.seed, frame.seed * 200., frame.seed * 90.
        step = self.ears.hear(frame)
        pace = .9 + 3.6 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.lift = kit.approach(self.lift, frame.powers[0], step, 1.7)
        self.sand = kit.approach(self.sand, frame.powers[1], step, 1.4)
        self.dark = kit.approach(self.dark, frame.powers[2], step, 2.2)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        s = self.age
        eye = np.array([1.5 * math.sin(s * .061), 1.05 + .3 * math.sin(s * .043), math.fmod(self.s, 5200.)])
        aim = np.array([.16 + .16 * math.sin(s * .037), .1 + .07 * self.lift + .025 * math.sin(s * .051), 1.])
        return kit.view_basis(eye, eye + aim, (.03 * math.sin(s * .047), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, lift=self.lift, sand=self.sand, dark=self.dark, run=math.fmod(self.s, 5200.), **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return DuneMonolith(ctx, folder)
