"""The night express crosses a stone viaduct, high above a valley full of fog."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, full, north, snow;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
float box(vec3 p, vec3 b) { p = abs(p)-b; return length(max(p,0.))+min(max(p.x,max(p.y,p.z)),0.); }
float stick(vec3 p, vec3 a, vec3 b, float r0, float r1) { vec3 u = b-a, w = p-a; float h = clamp(dot(w,u)/dot(u,u),0.,1.); return length(w-u*h)-mix(r0,r1,h); }
float smin(float a, float b, float k) { float h = clamp(.5+.5*(b-a)/k,0.,1.); return mix(b,a,h)-k*h*(1.-h); }
// How close a ray passes to a segment, how far along the ray, and where on the segment.
vec3 pass_(vec3 o, vec3 d, vec3 a, vec3 b) { vec3 u = b-a, w = o-a; float du = dot(d,u), dw = dot(d,w), s = clamp((dot(u,w)-du*dw)/max(dot(u,u)-du*du,1e-5),0.,1.), t = max(dot(a+u*s-o,d),0.); return vec3(length(o+d*t-a-u*s),t,s); }
vec3 stars(vec3 d, float size) {
    vec3 c = vec3(0.); for (int k=0;k<3;k++) { float f = float(k); vec3 g = d*(38.+40.*f), i = floor(g), o = fract(g)-.5; float h = hash3(i+f*9.); if (h < .94) continue; o -= (vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.6; float r = length(o-d*dot(o,d)), big = pow(fract(h*911.),7.); c += mix(vec3(.65,.8,1.),vec3(1.,.75,.5),fract(h*47.))*exp(-r*r*(1500.-900.*big)/size)*(.3+2.2*big)*(.7+.7*tone(fract(h*7.)*.9)); } return c;
}
float grain() { return fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))); }
uniform float run;
const vec3 MOON = normalize(vec3(-.5,.42,-.75));
const float SPAN = 2.4;
int part;
float rodX(vec3 p, float a, float b, float r) { return max(length(p.yz)-r,max(a-p.x,p.x-b)); }
float wheel(vec3 p, float r) { float l = length(p.xy), a = atan(p.y,p.x)+run/r; float d = max(abs(l-r+.012)-.014,abs(p.z)-.016); d = min(d,max(l-.028,abs(p.z)-.022)); float s = abs(fract(a/TAU*10.)-.5)*TAU/10.*l; s = abs(s-TAU/20.*l); return min(d,max(max(s-.006,l-r+.01),abs(p.z)-.009)); }
float train(vec3 p) {
    float b = box(p-vec3(-3.7,.36,0.),vec3(5.3,.4,.22)); if (b > .35) return b; float az = abs(p.z), d = 1e3, c; part = 0;
    if (p.x > -1.1) {
        vec3 q = p-vec3(0.,.37,0.); d = min(rodX(q,.05,1.08,.13+.004*step(.46,abs(fract(p.x*4.6)-.5))),rodX(q,1.06,1.33,.145)); d = min(d,max(length(vec3((p.x-1.33)*2.6,q.yz))-.135,1.32-p.x)); q = p-vec3(1.2,0.,0.); d = min(d,max(length(q.xz)-.042-.02*smoothstep(.63,.68,p.y),max(.48-p.y,p.y-.69))); d = min(d,length((p-vec3(.78,.5,0.))*vec3(1.,.8,1.))-.062); d = min(d,length((p-vec3(.45,.5,0.))*vec3(1.,.9,1.))-.045); c = box(p-vec3(-.1,.37,0.),vec3(.17,.2,.175))-.008; c = max(c,-box(p-vec3(-.1,.46,0.),vec3(.09,.055,.3))); d = min(d,c); d = min(d,box(p-vec3(-.12,.59,0.),vec3(.22,.012,.2))-.006); d = min(d,box(p-vec3(-.63,.31,0.),vec3(.29,.15,.165))-.01); d = min(d,length((p-vec3(-.65,.44,0.))*vec3(.55,1.,.9))-.12);
        c = box(p-vec3(.62,.215,0.),vec3(.78,.012,.18)); c = min(c,box(p-vec3(1.18,.13,0.),vec3(.12,.055,.17))-.01); c = min(c,max(max(p.x-1.6+.75*p.y+az*.7,1.38-p.x),max(p.y-.17,.02-p.y))*.7); if (c < d) { d = c; part = 1; }
        for (int i=0;i<3;i++) { c = wheel(vec3(p.x-.27-.29*float(i),p.y-.135,az-.15),.13); if (c < d) { d = c; part = 2; } } c = min(wheel(vec3(p.x-1.13,p.y-.07,az-.15),.066),wheel(vec3(p.x-1.32,p.y-.07,az-.15),.066)); c = min(c,wheel(vec3(abs(p.x+.63)-.17,p.y-.07,az-.15),.066)); if (c < d) { d = c; part = 2; }
        float a = -run/.13+(p.z > 0. ? 0. : 1.57); vec2 k = .065*vec2(cos(a),sin(a)); c = max(abs(p.y-.135-k.y)-.011,max(abs(p.x-.56-k.x)-.31,abs(az-.178)-.007)); c = min(c,stick(vec3(p.xy,az),vec3(.56+k.x,.135+k.y,.19),vec3(1.12,.14,.19),.009,.009)); if (c < d) { d = c; part = 3; } c = length(p-vec3(1.4,.47,0.))-.032; if (c < d) { d = c; part = 4; }
    }
    float k = clamp(floor((-p.x-1.02)/1.62),0.,4.), x = p.x+1.83+1.62*k; c = box(vec3(x,p.y-.36,p.z),vec3(.75,.165,.15))-.025; c = min(c,box(vec3(x,p.y-.565,p.z),vec3(.72,.012,.1))-.015); if (c < d) { d = c; part = 5; } c = box(vec3(x,p.y-.13,p.z),vec3(.7,.035,.1)); if (c < d) { d = c; part = 1; } c = wheel(vec3(abs(abs(x)-.5)-.1,p.y-.065,az-.14),.062); if (c < d) { d = c; part = 2; } return d;
}
float viaduct(vec3 p) { float az = abs(p.z), x = mod(p.x+run,SPAN)-.5*SPAN, d = max(abs(p.y+.14)-.12,az-.4); d = min(d,max(abs(p.y-.03)-.07,abs(az-.38)-.03)); float w = .3+.02*max(-p.y-2.,0.), open_ = p.y > -1.35 ? length(vec2(x,p.y+1.35))-.92 : abs(x)-.92+.03*max(-p.y-1.4,0.); float wall = max(max(az-w,p.y+.2),-open_); d = min(d,wall*.9); float cap = max(max(abs(p.y+1.38)-.05,az-w-.05),max(-abs(x)+.885,abs(x)-1.3)); d = min(d,cap); return min(d,max(abs(az-.15)-.01,abs(p.y)-.012)); }
int what;
float world(vec3 p) { float a = train(p), b = viaduct(p); what = a < b ? 1 : 0; return min(a,b); }
vec3 pale() { return mix(vec3(.68,.8,1.),dye(.6),.18); }
vec3 lamp() { return mix(vec3(1.,.68,.32),dye(.09),.3); }
vec3 aurora(vec3 d) { if (north < .003 || d.y < .02) return vec3(0.); vec3 c = vec3(0.); float g = grain(); for (int i=0;i<18;i++) { float h = 1.+(float(i)+g)*.09; vec2 p = d.xz/(d.y+.12)*h; float n = puff(vec3(p*.55+s_*.015,s_*.03)), curtain = pow(1.-abs(2.*puff(vec3(p*.8+n*1.6,3.+s_*.025))-1.),13.); c += mix(mix(vec3(.15,1.,.5),dye(.4),.4),mix(vec3(.6,.2,.9),dye(.8),.4),float(i)/18.)*curtain*exp(-float(i)*.13)*(.5+.9*tone(.45+.4*sin(p.x*.5))); } return c*north*.5*smoothstep(.02,.25,d.y); }
vec3 sky(vec3 d) { float h = max(d.y,0.), m = dot(d,MOON), power = .4+1.3*knobs.w; vec3 c = mix(mix(vec3(.075,.12,.2),dye(.6)*.18,.3),vec3(.007,.014,.04),smoothstep(0.,.6,h)); c += stars(d,1.2)*smoothstep(.02,.25,h); c = mix(c,pale()*(1.+.4*puff(d*55.))*power,smoothstep(.9983,.9986,m)); c += pale()*(pow(max(m,0.),200.)*.35+pow(max(m,0.),14.)*.13)*power; vec2 w = d.xz/(h+.13); c = mix(c,pale()*(.09+.3*pow(max(m,0.),10.))*power,smoothstep(.55,.8,cloud(vec3(w*.6+s_*.01,2.)))*.6*smoothstep(0.,.1,h)); return c+aurora(d); }
// Snow peaks in four rows. The nearer ones slide past faster.
vec3 land(vec3 d, vec3 c) {
    float a = atan(d.x,-d.z), power = .4+1.3*knobs.w; for (int i=0;i<4;i++) { float f = float(i), x = a*(2.2+1.1*f)+run*.004*(1.+f*f*1.3)+f*11., h = (.2-.05*f)*(.35+1.25*pow(1.-abs(2.*puff(vec3(x,f*3.,1.))-1.),1.4))+.05*(puff(vec3(x*3.7,f*5.,2.))-.5)+.02*(puff(vec3(x*11.,f*7.,3.))-.5)-.03-.045*f; float y = d.y; if (y > h) continue; float s = cloud(vec3(x*4.6+y*9.,y*13.,f*4.))-cloud(vec3(x*4.6+y*9.-.3,y*13.+.2,f*4.)), rock = puff(vec3(x*7.,y*21.,f)); vec3 snow = pale()*(.24+.95*clamp(.35-s*5.,0.,1.))*.72*power, dark = vec3(.03,.045,.07); vec3 k = mix(dark,snow,smoothstep(.0,.12,y-h+.17+.12*rock)*(1.-.22*f)); if (i == 3) k = vec3(.018,.028,.04)*(.7+.6*rock); c = mix(k,vec3(.1,.15,.23)*(.5+power*.5),exp(-f*.75-2.5*(h-y))*.62+smoothstep(0.,-.25,y)*.4); c += aurora(vec3(d.x,.35,d.z))*.05; } return c;
}
float steam(vec3 p) { float u = 1.2-p.x; if (u < -.1) return 0.; float w = .05+.21*pow(max(u,0.),.8)*(1.+.35*full), y = .72+.6*(1.-exp(-u*.9))+.13*u; vec2 v = vec2(p.y-y,p.z-.08*sin(p.x+run*.3)); float r = length(v)/w; if (r > 1.6) return 0.; float n = puff(vec3((p.x+run)*1.7,p.y*1.7-time*.35,p.z*1.7))*.6+puff(vec3((p.x+run)*4.3,p.y*4.3-time*.6,p.z*4.3))*.4; return smoothstep(1.2,.35,r+(n-.5)*1.7)*exp(-u*.16)*(.75+.7*full); }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.45+q.x*right+q.y*up), c = land(rd,sky(rd)); float power = .4+1.3*knobs.w, t = .2, g = grain(); bool hit = false; for (int i=0;i<95;i++) { vec3 p = eye+rd*t; float d = world(p); if (d < .0009*t) { hit = true; break; } t += d; if (t > 40. || p.y < -9.) break; } if (!hit) t = 1e3; vec3 mist = pale()*.12*power+vec3(.015,.025,.045);
    if (hit) {
        vec3 p = eye+rd*t; world(p); int id = what, pc = part; vec2 e = vec2(1.,-1.)*(.0007+.0005*t); vec3 n = normalize(e.xyy*world(p+e.xyy)+e.yyx*world(p+e.yyx)+e.yxy*world(p+e.yxy)+e.xxx*world(p+e.xxx)+1e-9), m = reflect(rd,n); float lit = max(dot(n,MOON),0.), rim = pow(1.-max(dot(n,-rd),0.),4.), shade = 1.; if (lit > 0.) { float s = .02; for (int i=0;i<16;i++) { float h = world(p+n*.01+MOON*s); shade = min(shade,h*14./s); if (h < .001) { shade = 0.; break; } s += clamp(h,.03,.3); if (s > 2.5) break; } } vec3 light = pale()*lit*shade*1.5*power+vec3(.075,.1,.165)*(1.+.5*n.y)+vec3(.09,.11,.15)*max(n.z,0.)*power+aurora(vec3(0.,.8,-.6))*.25*(1.+n.y);
        if (id == 0) { float x = p.x+run; vec2 b = abs(n.z) > .5 ? vec2(x,p.y) : abs(n.y) > .6 ? vec2(x,p.z) : vec2(p.z,p.y); b *= vec2(5.,10.); b.x += .5*mod(floor(b.y),2.); vec2 o = abs(fract(b)-.5); float h = hash2(mod(floor(b),240.)); vec3 base = mix(vec3(.36,.34,.32),vec3(.27,.29,.3),h)*(.6+.6*puff(vec3(x,p.yz)*5.))*(1.-.5*step(.45,max(o.x*.98,o.y*.95))); base = mix(base,vec3(.1,.14,.07),smoothstep(.5,.75,puff(vec3(x*1.3,p.y*.8,p.z)))*.5); if (p.y > -.03 && abs(abs(p.z)-.15) < .02) base = vec3(.6); base = mix(base,vec3(.5,.55,.62),smoothstep(.5,.9,n.y)*.55); c = base*light*1.4; float k = clamp(floor((-p.x-1.02)/1.62),0.,4.), win = smoothstep(.95,.6,abs(p.x+1.83+1.62*k)); c += base*lamp()*win*(.25+1.1*tone(.08+.17*k))*exp(-abs(p.y)*1.6)*max(.2+n.y,0.)*step(p.x,-.9)*1.6; vec3 l = vec3(1.5,.45,0.)-p; c += base*lamp()*smoothstep(.0,1.,p.x-1.5)*2.6*max(dot(n,normalize(l)),0.)/(.6+dot(l,l)*.25); vec3 f = vec3(-.2,.12,0.)-p; c += base*vec3(1.,.35,.1)*(.3+.6*mood.x+full)*max(dot(n,normalize(f)),0.)*.16/(.03+dot(f,f)); }
        else { vec3 paint = mix(vec3(.035,.09,.07),dye(.4)*.12,.35); float gloss = .5; vec3 own = vec3(0.); if (pc == 0) { if (p.x > .06 && p.x < 1.05 && abs(fract(p.x*4.6)-.5) > .45 || length(p-vec3(.78,.5,0.)) < .1) { paint = vec3(.75,.5,.2); gloss = 1.; } if (p.x > 1.05) paint = vec3(.03); if (p.x < .1 && p.x > -.3 && p.y > .39 && p.y < .53 && abs(p.x+.1) < .1) own = mix(vec3(1.,.42,.12),dye(.04),.2)*(.7+.9*mood.x+full); if (p.x < -.3 && p.y > .44) { paint = vec3(.02)*(.5+puff(p*30.)*2.); gloss = .3; } }
            else if (pc == 1) { paint = vec3(.05); if (p.x > 1.2) paint = mix(vec3(.45,.05,.03),dye(.02)*.5,.3); } else if (pc == 2) paint = mix(vec3(.3,.04,.03),dye(.02)*.35,.3); else if (pc == 3) { paint = vec3(.6,.62,.65); gloss = 1.2; } else if (pc == 4) own = lamp()*4.;
            else if (pc == 5) { float k = clamp(floor((-p.x-1.02)/1.62),0.,4.), x = p.x+1.83+1.62*k; paint = p.y > .37 && p.y < .5 ? mix(vec3(.55,.47,.33),dye(.1)*.5,.2) : mix(vec3(.23,.035,.04),dye(.97)*.25,.3); if (p.y > .53) paint = vec3(.16,.17,.19); float w = (x+.75)*5.33, id2 = floor(w), o = abs(fract(w)-.5); if (abs(x) < .74 && abs(n.z) > .7) { float pane = smoothstep(.36,.32,o)*smoothstep(.06,.053,abs(p.y-.435)); float level = tone(.04+fract((id2+k*8.)*.0247)*.9), h = hash(id2+k*9.); vec3 room = mix(lamp(),dye(.1+.5*h),.18)*(.45+2.2*level+.6*echo(1.-p.x,9.,.7)); room *= .75+.35*puff(vec3(w*2.,p.y*12.,h*9.)); room *= 1.-.6*step(.72,h)*smoothstep(.1,.05,length(vec2(o*.17,p.y-.4))); own = room*pane; paint = mix(paint,vec3(.02),pane); if (abs(p.y-.35) < .006) paint = vec3(.8,.6,.25); } }
            c = paint*light*2.2+own; c += (land(m,sky(m))*.75+pale()*pow(max(dot(m,MOON),0.),30.)*shade*1.6*power)*(.06+.75*rim)*gloss*mix(vec3(1.),paint*2.,step(.5,paint.r)); vec3 f = vec3(-.35,.15,0.)-p; c += (paint+.04)*vec3(1.,.35,.1)*(.3+.6*mood.x+full)*.12/(.03+dot(f,f)); }
        c = mix(c,mist,1.-exp(-max(-p.y-1.,0.)*(.12+.3*knobs.y)-t*.012));
    }
    // A sea of fog fills the valley.
    if (rd.y < 0.) { float sum = 0.; vec3 k = vec3(0.); for (int i=0;i<5;i++) { float y = -3.1-.55*float(i), z = (y-eye.y)/rd.y; if (z > t || z > 90.) continue; vec3 p = eye+rd*z; vec2 w = vec2(p.x+run,p.z); float n = cloud(vec3(w*.16,s_*.02+float(i)*.35)), m = puff(vec3((w+MOON.xz*1.6)*.16,s_*.02+float(i)*.35)); float a = smoothstep(.62-.09*float(i)-.25*knobs.y,.8-.09*float(i),n)*.6*(1.-sum); k += a*pale()*(.13+.5*clamp(.5+(n-m)*2.5,0.,1.))*power*.62; sum += a; } c = c*(1.-sum)+k; }
    // Steam, lit by the moon and by the fire underneath.
    { float lo = (1.7*sign(eye.z)-eye.z)/rd.z, hi = (-1.7*sign(eye.z)-eye.z)/rd.z; if (lo > hi) { float x = lo; lo = hi; hi = x; } lo = max(lo,0.); hi = min(hi,min(t,24.)); if (hi > lo) { float part_ = (hi-lo)/28., clear_ = 1.; vec3 sum = vec3(0.); for (int i=0;i<28;i++) { vec3 p = eye+rd*(lo+(float(i)+g)*part_); float d = steam(p); if (d < .005) continue; float b = 1.-exp(-d*part_*5.5), s = clamp(.55+1.1*(d-steam(p+MOON*.22)),0.,1.3); vec3 v = p-vec3(1.2,.7,0.); vec3 k = pale()*(.12+.62*s)*power+vec3(.03,.045,.07)+vec3(1.,.4,.12)*(.4+.6*mood.x+1.3*full)*.09/(.03+dot(v,v))+lamp()*.1*exp(-max(p.y-.6,0.)*2.)*step(p.x,-1.)*mood.y+aurora(vec3(0.,.8,-.6))*.25; sum += clear_*b*k; clear_ *= 1.-b; } c = c*clear_+sum; } }
    { vec3 o = vec3(1.42,.47,0.), z = pass_(eye,rd,o,o+vec3(9.,-.35,0.)); if (z.y < t+.1) c += lamp()*exp(-pow(z.x/(.04+.75*z.z),2.))*exp(-z.z*2.6)*(.3+.2*mood.x); vec3 v = o-eye; float r = length(v-rd*dot(v,rd)); c += lamp()*.0035/(r*r+.003)*step(dot(v,rd),t+.1); }
    if (full > .003) for (int i=0;i<22;i++) { float f = float(i), v = fract(time*(.35+.3*hash(f))+hash(f+4.)); vec3 a = vec3(1.2-v*3.6*(.6+hash(f+8.)),.72+v*(.7+.7*hash(f+2.))+.05*sin(time*5.+f),(hash(f+6.)-.5)*.7*v), z = pass_(eye,rd,a,a+vec3(.05,-.01,0.)); if (z.y < t) c += vec3(1.,.5,.15)*full*(1.-v)*exp(-z.x*z.x*30000.)*2.2; }
    if (snow > .003) for (int k=0;k<4;k++) { float f = float(k), size = 5.+5.*f; vec2 w = q*size+vec2(dot(right,vec3(1.,0.,0.))*time*(1.6-.2*f),time*(1.1-.1*f))+f*7.; w.x += .3*sin(time*.7+w.y*.7+f); vec2 id = floor(w), o = fract(w)-.5; float h = hash2(id+f*31.); o -= (vec2(h,fract(h*37.))-.5)*.6; c += pale()*snow*step(.45,h)*smoothstep(.09,.02,length(o*vec2(.7,1.)))*(.5-.08*f)*power*.6; }
    c = c/(1.+.12*c); c *= 1.-.5*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class NightTrain:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.full = self.north = self.snow = 0.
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
        pace = .5 + 3.2 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.full = kit.approach(self.full, frame.powers[0], step, 1.0)
        self.north = kit.approach(self.north, frame.powers[1], step, 2.0)
        self.snow = kit.approach(self.snow, frame.powers[2], step, 1.5)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        s = self.age
        turn, far = .28 + .72 * math.sin(s * .047), 4.3 + .7 * math.sin(s * .037)
        eye = np.array([far * math.sin(turn) - .4, .75 + .65 * math.sin(s * .053), far * math.cos(turn)])
        return kit.view_basis(eye, (-.35 + .5 * math.sin(s * .041), .3 + .1 * math.sin(s * .031), 0.), (.04 * math.sin(s * .043), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, full=self.full, north=self.north, snow=self.snow, run=math.fmod(self.s, 480.), **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return NightTrain(ctx, folder)
