"""A dragon as long as a river winds through the evening clouds after a burning pearl."""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform sampler3D fog;
uniform float s_, flame, storm, gold_;
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float hash3(vec3 p) { p = fract(p*vec3(.1031,.11369,.13787)); p += dot(p,p.yzx+19.19); return fract((p.x+p.y)*p.z); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
float stick(vec3 p, vec3 a, vec3 b, float r0, float r1) { vec3 u = b-a, w = p-a; float h = clamp(dot(w,u)/dot(u,u),0.,1.); return length(w-u*h)-mix(r0,r1,h); }
float smin(float a, float b, float k) { float h = clamp(.5+.5*(b-a)/k,0.,1.); return mix(b,a,h)-k*h*(1.-h); }
// How close a ray passes to a segment, how far along the ray, and where on the segment.
vec3 pass_(vec3 o, vec3 d, vec3 a, vec3 b) { vec3 u = b-a, w = o-a; float du = dot(d,u), dw = dot(d,w), s = clamp((dot(u,w)-du*dw)/max(dot(u,u)-du*du,1e-5),0.,1.), t = max(dot(a+u*s-o,d),0.); return vec3(length(o+d*t-a-u*s),t,s); }
vec3 stars(vec3 d, float size) {
    vec3 c = vec3(0.); for (int k=0;k<3;k++) { float f = float(k); vec3 g = d*(38.+40.*f), i = floor(g), o = fract(g)-.5; float h = hash3(i+f*9.); if (h < .94) continue; o -= (vec3(fract(h*61.),fract(h*177.),fract(h*317.))-.5)*.6; float r = length(o-d*dot(o,d)), big = pow(fract(h*911.),7.); c += mix(vec3(.65,.8,1.),vec3(1.,.75,.5),fract(h*47.))*exp(-r*r*(1500.-900.*big)/size)*(.3+2.2*big)*(.7+.7*tone(fract(h*7.)*.9)); } return c;
}
float grain() { return fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))); }
uniform float run;
const vec3 SUN = normalize(vec3(.55,.13,-.8));
// The skeleton is worked out in Python: how the neck curves, where the head sits, and each leg's joints.
uniform vec2 neck_;
uniform vec3 face_at, face_u, face_top, face_side, hip[4], knee[4], foot[4], toe[4], pearl;
uniform float lid;
vec2 spine(float x) { float w = max(x-1.1,0.); return vec2(.62*sin(x*.85-s_*.95)+.22*sin(x*1.7-s_*1.3+1.),.75*sin(x*.6-s_*.7+2.))+neck_*w*w*.5; }
vec2 bend(float x) { return vec2(.527*cos(x*.85-s_*.95)+.374*cos(x*1.7-s_*1.3+1.),.45*cos(x*.6-s_*.7+2.))+neck_*max(x-1.1,0.); }
float girth(float x) { return .035+.33*smoothstep(-6.5,-1.,x)*(1.-.52*smoothstep(1.,2.9,x)); }
const float NECK = 3.;
vec3 headSpace(vec3 p) { vec3 v = p-face_at; return vec3(dot(v,face_u),dot(v,face_top),dot(v,face_side)); }
float jaw() { return .06+.05*sin(s_*.6)+.17*flame; }
int part;
float head(vec3 h) {
    float b = length(h-vec3(-.1,.05,0.)); if (b > 1.5) return b-1.3; b = min(stick(h,vec3(.6,0.,0.),vec3(-1.1,0.,0.),.2,.72),1e3); if (b > .12) return b; vec3 q = vec3(h.xy,abs(h.z)); float d = length((h-vec3(.03,.03,0.))*vec3(.72,1.,1.))-.2; d = smin(d,stick(h,vec3(.15,.02,0.),vec3(.62,-.04,0.),.135,.085),.08); d = smin(d,length((q-vec3(.655,.012,.04))*vec3(.7,1.,1.))-.045,.05); d = smin(d,stick(q,vec3(.24,.07,.03),vec3(.6,.03,.02),.05,.035),.04); d = smin(d,length((q-vec3(-.02,-.05,.13))*vec3(.8,1.,1.))-.11,.07); d = max(d,-(length((q-vec3(.69,.045,.066))*vec3(.6,1.3,1.))-.012)); d = smin(d,stick(q,vec3(.0,.17,.13),vec3(.27,.125,.115),.05,.03),.03); d = smin(d,stick(h,vec3(.02,-.12,0.),vec3(.58,-.16-jaw(),0.),.085,.045),.05); part = 2;
    float c = min(stick(q,vec3(-.05,.17,.09),vec3(-.4,.42,.17),.042,.027),stick(q,vec3(-.4,.42,.17),vec3(-.78,.45,.24),.027,.006)); c = min(c,stick(q,vec3(-.28,.33,.14),vec3(-.36,.55,.18),.022,.006)); if (c < d) { d = c; part = 3; }
    for (int i=0;i<3;i++) { float f = float(i); c = stick(q,vec3(-.06-.03*f,.04-.09*f,.17),vec3(-.34-.03*f,.1-.17*f,.33-.03*f),.026,.003); if (c < d) { d = c; part = 3; } } c = stick(h,vec3(.1,-.09-.3*jaw(),0.),vec3(.52,-.105-.62*jaw()+.012*sin(s_*2.3),0.),.035,.014); if (c < d) { d = c; part = 7; }
    c = stick(h,vec3(.3,-.08,0.),vec3(.62,-.08,0.),.2,.2); if (c < .04) for (int i=0;i<4;i++) { float f = float(i); c = min(stick(q,vec3(.34+.09*f,-.07,.075-.008*f),vec3(.35+.09*f,-.14-.03*step(2.5,f),.07-.008*f),.014,.002),stick(q,vec3(.32+.08*f,-.12-jaw()*.75,.06),vec3(.33+.08*f,-.06-jaw()*.7,.06),.012,.002)); if (c < d) { d = c; part = 3; } }
    c = length(q-vec3(.2,.092,.132))-.046; if (c < d) { d = c; part = 4; }
    // Mane and beard: locks swept back by the wind.
    float a = atan(h.z,h.y), back = smoothstep(.02,-.95,h.x), wave_ = sin(h.x*7.+s_*2.6), lock = pow(.5+.5*sin(a*9.+wave_*.6),.7)*.75+.25*pow(.5+.5*sin(a*23.-wave_*.9),.8); c = (length(h.yz+vec2(.0,.05*wave_*back))-.17-.46*back*lock-.05+.5*smoothstep(-.55,-1.15,h.x))*.45; c = max(c,h.x+.02); if (c < d) { d = c; part = 5; }
    float t = clamp((.62-h.x)/1.7,0.,1.); vec2 w = vec2(-.05+.22*sin(t*5.-s_*1.7)*t,.1+.52*sqrt(t)+.07*sin(t*7.-s_*2.)*t); c = length(vec3((h.x-clamp(h.x,-1.08,.62)),q.yz-w))*.6-.012*(1.-.7*t); if (c < d) { d = c; part = 3; } return d;
}
float dragon(vec3 p) {
    vec3 q = vec3(p.x,p.yz-spine(p.x)); vec2 b_ = bend(p.x); float lean = 1./sqrt(1.+dot(b_,b_)); if (length(q.yz) < 1.6) q.yz -= b_*dot(q.yz,b_)*lean*lean*(1.-lean); float r = length(q.yz)*mix(1.,lean,.5), g = girth(p.x); if (r > 1.6 && p.x < 1.5) return (r-1.1)*.6; float d = max(r-g,p.x-NECK), a = atan(q.z,q.y); part = 0;
    // Overlapping rows of scales, a softer belly, and a row of fins along the back.
    vec2 s = vec2(p.x*9.,a*3.8197); s.x += .5*mod(floor(s.y),2.); vec2 f = fract(s)-.5; float near_ = smoothstep(.35,.0,abs(d)); d -= near_*.03*g*3.*(.5-length(vec2(f.x*.8+.25,f.y)))*smoothstep(-.75,-.4,q.y/max(g,.01)); d -= near_*.02*(1.-pow(abs(sin(p.x*12.)),6.))*smoothstep(-.55,-.8,q.y/max(g,.01))*g*2.; d = max(d,p.x-NECK);
    float saw = fract((p.x+.55*max(q.y-g,0.))*3.2), fin = max(abs(q.z)-.02*(1.-saw*.5),q.y-g-.27*smoothstep(-6.5,-3.,p.x)*(1.-saw)*smoothstep(0.,.1,saw)); fin = max(max(fin,-q.y),max(p.x-NECK+.2,-6.4-p.x)); if (fin*.6 < d) { d = fin*.6; part = 1; }
    float tail = max(length(vec2(q.z*3.,q.y))-.42*smoothstep(-8.2,-7.2,p.x)*smoothstep(-6.2,-6.9,p.x)*(.65+.35*sin(p.x*17.)),-(p.x+8.2)); tail = max(tail,p.x+6.2); if (tail*.4 < d) { d = tail*.4; part = 5; }
    // Four legs: thigh, shin, a tuft at the joint, and clawed toes that spread and curl.
    for (int i=0;i<4;i++) {
        vec3 A = hip[i], K = knee[i], F = foot[i], T = toe[i]; float far_ = length(p-(A+F)*.5)-.85; if (far_ > d) continue; if (far_ > .1) { d = far_; continue; } far_ = min(stick(p,A,K,.0,.0),stick(p,K,F,.0,.0))-.36; if (far_ > d) continue; if (far_ > .06) { d = far_; continue; } vec3 calf = mix(K,F,.35); float c = smin(stick(p,A,K,.17,.085),stick(p,mix(A,K,.25),mix(A,K,.6),.15,.11),.05); c = smin(c,smin(stick(p,K,calf,.075,.085),stick(p,calf,F,.085,.045),.04),.05); vec3 S = normalize(cross(T,K-F)), U = cross(S,T);
        float claw = 1e3; far_ = length(p-F)-.33; if (far_ > .05) c = min(c,far_); else for (int j=0;j<4;j++) { vec3 w = j < 3 ? normalize(T+S*(float(j)-1.)*.55) : normalize(-T*.8-U*.5), a = F+w*(j < 3 ? .14 : .08)+U*.025, b2 = a+w*.07-U*.03; c = smin(c,stick(p,F,a,.042,.032),.025); c = smin(c,stick(p,a,b2,.032,.026),.012); claw = min(claw,stick(p,b2,b2+w*.09-U*.065,.022,.002)); }
        float was_ = d; d = smin(d,c,.09); if (c < was_) part = 6; if (claw < d) { d = claw; part = 3; } vec3 back = normalize(K-(A+F)*.5); c = min(stick(p,K+back*.03,K+back*.2+vec3(-.2,.04*sin(s_*2.4+float(i)),0.),.05,.004),stick(p,K+back*.02,K+back*.08+vec3(-.3,.06*sin(s_*2.+float(i)*2.),0.),.045,.004)); if (c < d) { d = c; part = 5; }
    }
    // The body ends where the head begins.
    float body = d; int was = part; float neck = p.x > 1.4 ? head(headSpace(p)) : 1e3; if (p.x > 1.4) { int k = part; bool h = p.x > NECK+.05 || neck < body; d = h ? neck : body; part = h ? k : was; } return d*.72;
}
float haze(vec3 p) { p.x += run; float n = puff(p*vec3(.32,.45,.32))*.62+puff(p*.83+3.)*.26+puff(p*2.1+vec3(0.,s_*.05,0.))*.12; return clamp((n-.6+.2*knobs.y+.17*clamp(-1.6-p.y,-1.2,2.4))*2.7,0.,1.); }
vec3 dusk() { return mix(vec3(1.,.5,.22),dye(.07),.35); }
// Lightning: at most about one strike a second, each fading smoothly.
float strike() { float x = time*.9, i = floor(x); return storm*step(.3,hash(i))*exp(-fract(x)*4.)*smoothstep(0.,.05,fract(x)); }
float fork(vec3 d) { float i = floor(time*.9), a = atan(d.x,-d.z)-(hash(i+3.)-.5)*1.5, y = d.y, w = .16*(puff(vec3(y*13.,i*3.1,1.))-.5)+.05*(puff(vec3(y*47.,i*5.3,2.))-.5), b = a-w, c = a-w-(.32-y)*.5*(hash(i+9.)-.5)-.07*(puff(vec3(y*31.,i*7.7,5.))-.5); return exp(-abs(b)*420.)+.22*exp(-abs(b)*36.)+.6*exp(-abs(c)*520.)*step(y,.32); }
vec3 sky(vec3 d) { float k = max(dot(d,SUN),0.), h = max(d.y,0.); vec3 c = mix(mix(vec3(.75,.33,.2),dye(.08)*.6,.3),mix(vec3(.05,.08,.22),dye(.62)*.15,.3),smoothstep(-.05,.5,h)); c += dusk()*(pow(k,8.)*.35+pow(k,90.)*.6)+vec3(1.,.85,.6)*smoothstep(.9982,.9986,k)*3.; c = mix(c,vec3(.045,.06,.11)+c*.05,storm*.92); c += vec3(.7,.8,1.)*strike()*(fork(d)*2.6+.1); return c+stars(d,1.)*smoothstep(.15,.6,h); }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.65+q.x*right+q.y*up), c = sky(rd); float t = 1., g = grain(), glow = .3+1.5*knobs.w; bool hit = false;
    // Only rays that cross the space around the dragon need to look for it.
    vec3 inv = 1./(rd+vec3(1e-6)), lo = (vec3(-8.4,-2.7,-2.7)-eye)*inv, hi = (vec3(4.4,2.7,2.7)-eye)*inv, near3 = min(lo,hi), far3 = max(lo,hi); float leave = min(far3.x,min(far3.y,far3.z)); t = max(max(near3.x,max(near3.y,near3.z)),.5);
    if (t < leave) for (int i=0;i<80;i++) { vec3 p = eye+rd*t; float d = dragon(p); if (d < .0012*t) { hit = true; break; } t += d; if (t > leave) break; } if (!hit) t = 1e3;
    vec3 mouth = face_at+face_u*.6-face_top*.08;
    float bolt = strike()*1.6; vec3 white = vec3(.7,.8,1.);
    if (hit) {
        vec3 p = eye+rd*t; dragon(p); int id = part; vec2 e = vec2(1.,-1.)*(.001+.0005*t); vec3 n = normalize(e.xyy*dragon(p+e.xyy)+e.yyx*dragon(p+e.yyx)+e.yxy*dragon(p+e.yxy)+e.xxx*dragon(p+e.xxx)+1e-9), m = reflect(rd,n), k = vec3(p.x,p.yz-spine(p.x)); float g2 = girth(p.x), belly = smoothstep(-.35,-.7,k.y/max(g2,.02)), rim = pow(1.-max(dot(n,-rd),0.),3.); vec3 hl = headSpace(p); vec3 jade = mix(vec3(.025,.17,.14),dye(.42+.03*p.x)*.3,.35), gold = vec3(.95,.62,.2);
        // Every scale has its own shade; the back is darker, the belly is plated horn.
        vec2 sc = vec2(p.x*9.,atan(k.z,k.y)*3.8197); sc.x += .5*mod(floor(sc.y),2.); float own = hash2(floor(sc)), worn = puff(p*vec3(2.,5.,5.)+1.); vec3 horn = vec3(.66,.52,.33)*(.55+.45*smoothstep(0.,.35,abs(sin(p.x*12.))))*(.75+.5*worn); float level_ = tone(.04); vec3 base;
        if (id == 0) base = mix(jade*(.75+.8*own+.9*worn)*mix(1.25,.7,smoothstep(.1,.95,k.y/max(g2,.02))),horn,belly);
        else if (id == 1) base = mix(vec3(.62,.13,.05),dye(.02),.25)*(.55+.45*smoothstep(.0,.25,k.y-g2)+.35*sin(p.x*60.+k.y*30.)*.5);
        else if (id == 2) { vec2 hs = vec2(hl.x*26.,atan(hl.z,hl.y)*7.); hs.x += .5*mod(floor(hs.y),2.); vec2 hf = fract(hs)-.5; base = jade*(1.1+.8*hash2(floor(hs)))*(1.1-.75*smoothstep(.3,.6,length(hf))); base = mix(base,vec3(.6,.47,.3),smoothstep(-.03,-.13,hl.y)*.85); base = mix(base,vec3(.28,.09,.06),smoothstep(.045,.0,abs(hl.y+.085+.03*hl.x))*step(.2,hl.x)*.7); }
        else if (id == 3) base = vec3(.74,.66,.5)*(.55+.55*pow(.5+.5*sin(length(hl)*70.),.6))*(.8+.4*worn);
        else if (id == 5) { float strand = puff(vec3(p.x*1.6+s_*.3,atan(hl.z,hl.y)*13.,length(hl.yz)*9.)); base = mix(vec3(.75,.24,.07),dye(.05),.25)*(.25+1.5*strand*strand+.35*smoothstep(-.2,-1.,hl.x)); }
        else if (id == 6) { float d2 = 1e3; for (int i=0;i<4;i++) d2 = min(d2,length(p-foot[i])); vec2 ls = vec2(p.y*17.+p.x*6.,p.x*15.-p.y*5.+p.z*9.); vec2 lf = fract(ls)-.5; base = mix(jade*(.65+.6*hash2(floor(ls)))*(1.1-.6*smoothstep(.3,.6,length(lf))),vec3(.5,.42,.26)*(.7+.5*worn),smoothstep(.5,.1,d2)*.8); }
        else base = id == 7 ? vec3(.6,.12,.1) : vec3(.1);
        if (gold_ > .001 && id != 4) base = mix(base,gold*(id == 5 || id == 1 ? .75 : 1.),gold_*.92);
        float sun = max(dot(n,SUN),0.), dim = 1.-.85*storm; vec3 fill = mix(vec3(.2,.25,.42),vec3(.5,.28,.2),.5-.5*n.y); c = base*(vec3(1.,.72,.45)*sun*2.3*dim+fill*(1.-.5*storm)+white*bolt*max(n.y+.3,0.)); c += (sky(m)*.8+dusk()*.1)*mix(base*1.2,vec3(.5),.25)*(.12+rim)*(1.+2.4*gold_)*(id == 5 || id == 4 ? .15 : id == 1 ? .4 : 1.)+dusk()*rim*.5*dim;
        // The low sun shines through the fins and the edges of the mane.
        if (id == 1 || id == 5) c += base*vec3(1.,.55,.25)*pow(max(dot(rd,SUN),0.),3.)*1.6*dim;
        // Light runs from head to tail between the scales, one pitch for each stretch of the body.
        if (id < 2) { float a = atan(k.z,k.y); vec2 s = vec2(p.x*9.,a*3.8197); s.x += .5*mod(floor(s.y),2.); vec2 f = fract(s)-.5; float edge = smoothstep(.33,.55,length(vec2(f.x*.8+.25,f.y))), pitch = fract((NECK-p.x)*.1), level = tone(.04+.85*pitch); c += dye(.35+.06*p.x)*edge*(1.-belly)*(1.-.75*gold_)*(.01+.42*level*level+.25*echo(NECK-p.x,9.,.7))*glow; }
        if (id == 2) c += dye(.35+.06*NECK)*smoothstep(.3,.6,length(fract(vec2(hl.x*26.+.5*mod(floor(atan(hl.z,hl.y)*7.),2.),atan(hl.z,hl.y)*7.))-.5))*smoothstep(-.03,.03,hl.y)*(.02+.4*level_*level_)*(1.-.75*gold_)*glow;
        if (id == 4) { vec3 w = (vec3(hl.xy,abs(hl.z))-vec3(.2,.092,.132))/.046; float iris = length(w.xy-vec2(.12,0.)), slit = smoothstep(.1,.22,abs(w.x-.12)*(1.+.8*w.y*w.y)); vec3 k2 = mix(vec3(1.,.62,.14),dye(.12),.25)*(1.05+.8*mood.z)*(.55+.6*puff(vec3(atan(w.y,w.x)*4.,iris*2.,1.))); k2 *= slit*smoothstep(1.05,.75,iris); k2 += vec3(1.,.95,.85)*smoothstep(.3,.12,length(w.xy-vec2(.3,.35)))*.9; c = mix(k2,jade*(.5+sun),smoothstep(-.1,.1,w.y-1.2+2.4*lid)); } vec3 l = pearl-p; float r = dot(l,l); c += base*dusk()*max(dot(n,l)/sqrt(r),0.)*2.4/(1.+r)*(.6+mood.x); l = mouth+face_u-p; r = dot(l,l); c += base*vec3(1.,.4,.1)*flame*max(dot(n,l)/sqrt(r)*.7+.3,0.)*7./(.6+r);
    }
    // Clouds, lit from the side by the low sun.
    float clear_ = 1., s = .4+g*.36; vec3 sum = vec3(0.); for (int i=0;i<48;i++) { vec3 p = eye+rd*s; if (s > min(t,34.) || clear_ < .03) break; float w = .32+s*.034; if (p.y < 3.) { float d = haze(p)*smoothstep(.4,2.6,s); if (d > .01) { float lit = clamp(.55+1.5*(d-haze(p+SUN*.6)),0.,1.3), a = 1.-exp(-d*w*.62); vec3 k = mix(mix(mix(vec3(.21,.17,.3),dye(.72)*.3,.25),vec3(1.05,.62,.42),lit*.8),vec3(.09,.12,.2)*(.4+lit),storm*.88); k += dusk()*pow(max(dot(rd,SUN),0.),6.)*.5*(1.-storm)*(1.-d*.6); float i_ = floor(time*.9); vec3 o = vec3(9.*(hash(i_+3.)-.5)*1.5,-1.,-7.); k += white*bolt*(.25+4./(1.+.16*dot(p-o,p-o))); vec3 v = p-pearl; k += dusk()*(.35+mood.x)/(1.+dot(v,v)*2.); k += vec3(1.,.4,.12)*flame*1.4/(1.+dot(p-mouth-face_u*1.4,p-mouth-face_u*1.4)); k += dye(.35+.06*p.x)*tone(clamp(fract((NECK-p.x)*.1),0.,1.)*.85+.04)*.14*glow/(1.+dot(p.yz-spine(p.x),p.yz-spine(p.x))*3.); sum += clear_*a*k; clear_ *= 1.-a; } } s += w; } c = mix(sky(rd),c,hit ? exp(-t*.012) : 1.)*clear_+sum;
    { vec3 v = pearl-eye; float z = dot(v,rd), r = length(v-rd*z); if (z < t) { vec3 k = dusk(); c += (vec3(1.,.95,.85)*smoothstep(.15,.11,r)*1.7+k*exp(-r*7.)*(.9+1.1*mood.x)+k*.02/(r*r+.05)); vec2 o = vec2(dot(rd*z-v,right),dot(rd*z-v,up)); float a = atan(o.y,o.x); c += k*exp(-pow((r-.16-.13*puff(vec3(a*4.,s_*1.5,1.)))*13.,2.))*.8; } }
    if (flame > .003) { vec3 u = face_u, end = mouth+u*4.6; vec3 z = pass_(eye,rd,mouth,end); if (z.y < t+.4) { float near_ = max(z.y-.9,0.); vec3 k = vec3(0.); for (int i=0;i<14;i++) { vec3 p = eye+rd*(near_+(float(i)+g)*.13); vec3 v = p-mouth; float x = dot(v,u), r = length(v-u*x); if (x < 0. || x > 4.6) continue; float n = puff(vec3(x*2.2-time*7.,(v-u*x).yz*4.))*.6+puff(vec3(x*5.-time*11.,(v-u*x).yz*9.))*.4, w = .05+.2*x; float d = smoothstep(w,w*.2,r+w*(n-.4)*1.3)*smoothstep(4.6,2.,x); k += mix(vec3(1.,.25,.04),vec3(1.,.85,.5),d*smoothstep(2.6,.0,x))*d; } c += k*flame*.75; } }
    c = c/(1.+.13*c); c *= 1.-.45*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


NECK = 3.      # where the body ends and the head begins
# Where it looks next: to the side (toward us is positive) and up. It comes back to the pearl between glances.
GLANCES = ((0., .05), (.95, -.05), (.25, .4), (-.7, .1), (0., 0.), (.45, -.5), (1.05, .25), (-.35, -.3))


def smooth(x):
    x = min(max(x, 0.), 1.)
    return x * x * x * (x * (6. * x - 15.) + 10.)


def glance(age, quick, every=3.9):
    """The direction of the gaze. The head turns in `quick` seconds and then rests until the next glance."""
    turn = int(age // every)
    part = smooth((age - turn * every) / quick)
    old, new = np.array(GLANCES[(turn - 1) % len(GLANCES)]), np.array(GLANCES[turn % len(GLANCES)])
    return old + (new - old) * part + (.06 * math.sin(age * .9), .05 * math.sin(age * 1.13))


def spine(x, s, neck):
    """Height and depth of the body at x, and its slope. The shader has the same curve."""
    w = max(x - 1.1, 0.)
    at = np.array([.62 * math.sin(x * .85 - s * .95) + .22 * math.sin(x * 1.7 - s * 1.3 + 1.),
                   .75 * math.sin(x * .6 - s * .7 + 2.)]) + neck * w * w * .5
    slope = np.array([.527 * math.cos(x * .85 - s * .95) + .374 * math.cos(x * 1.7 - s * 1.3 + 1.),
                      .45 * math.cos(x * .6 - s * .7 + 2.)]) + neck * w
    return at, slope


def unit(v):
    return v / max(np.linalg.norm(v), 1e-6)


def frame_of(u):
    side = unit(np.cross(u, (0., 1., 0.)))
    return np.cross(side, u), side


def leg(at, slope, front, side, phase):
    """Joints of one leg as it paddles: a strong pull back with open toes, then folded up and forward again."""
    u = unit(np.array([1., *slope]))
    top, out = frame_of(u)
    out = out * side
    hip = np.array([0., *at]) + out * .17 - top * .1
    swing, lift = math.cos(phase), max(math.sin(phase), 0.) ** 1.5
    reach = u * ((.12 if front else -.1) + .4 * swing) - top * (.68 - .34 * lift) + out * (.24 + .1 * lift)
    thigh, shin = .46, .52
    far = min(np.linalg.norm(reach), .97 * (thigh + shin))
    way = unit(reach)
    # Elbows point back, knees point forward.
    pole = u * (-1. if front else 1.) + out * .35
    pole = unit(pole - way * np.dot(pole, way))
    along = (thigh ** 2 - shin ** 2 + far ** 2) / (2. * far)
    knee = hip + way * along + pole * math.sqrt(max(thigh ** 2 - along ** 2, 0.))
    curl = .75 + .75 * math.sin(phase - .5)
    toe = unit(u * math.cos(curl) - top * math.sin(curl))
    return hip, knee, hip + way * far, toe


class CloudDragon:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.stride = self.flame = self.storm = self.gold_ = 0.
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
            self.stride = frame.seed * 40.
        step = self.ears.hear(frame)
        pace = .5 + 3. * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.flame = kit.approach(self.flame, frame.powers[0], step, 0.8)
        self.storm = kit.approach(self.storm, frame.powers[1], step, 1.6)
        self.gold_ = kit.approach(self.gold_, frame.powers[2], step, 1.5)
        self.s += step * self.pace
        self.age += step
        self.stride += step * (.9 + .45 * self.pace)

    def camera(self):
        s = self.age
        near = .5 + .5 * math.sin(s * .041)
        turn, far = .12 + .5 * math.sin(s * .057), 6.7 - 1.9 * near
        eye = np.array([far * math.sin(turn) + .6 + .8 * near, .75 + .6 * math.sin(s * .049), far * math.cos(turn)])
        return kit.view_basis(eye, (.7 + 1.3 * near + .3 * math.sin(s * .037), .05 + .12 * math.sin(s * .053), 0.),
                              (.06 * math.sin(s * .043), 1., 0.))

    def pose(self):
        """Joints of the neck, head and legs. The head leads each glance and the neck follows it."""
        s, calm = self.age, 1. - .8 * self.flame
        quick, slow = glance(s, 1.1) * calm, glance(s, 2.3) * calm
        neck = np.array([slow[1] * .3, slow[0] * .34])
        at, slope = spine(NECK, s, neck)
        u = unit(np.array([1., *(slope * .5)]))
        top, side = frame_of(u)
        u = unit(u + side * math.tan(.6 * quick[0]) + top * math.tan(.55 * quick[1]))
        top, side = frame_of(u)
        roll = .22 * quick[0] + .06 * math.sin(s * .7)
        top, side = top * math.cos(roll) + side * math.sin(roll), side * math.cos(roll) - top * math.sin(roll)
        legs = []
        for x, front, lag in ((1.2, True, 0.), (-2.1, False, .9)):
            where, tilt = spine(x, s, neck)
            for hand in (1., -1.):
                joints = leg(where, tilt, front, hand, self.stride + lag + (math.pi if (hand > 0.) == front else 0.))
                legs.append([joint + (x, 0., 0.) for joint in joints[:3]] + [joints[3]])
        ahead, _ = spine(4.6, s, np.zeros(2))
        blink = (s + .8 * math.sin(s * .31)) % 4.3
        return dict(neck_=tuple(neck), face_at=(NECK, *at), face_u=tuple(u), face_top=tuple(top), face_side=tuple(side),
                    pearl=(4.9 + .2 * math.sin(s * .4), ahead[0] * .6 + .1 * math.sin(s * .9), ahead[1] * .6),
                    lid=math.exp(-((blink - .3) * 11.) ** 2),
                    **{name: [tuple(l[i]) for l in legs] for i, name in enumerate(("hip", "knee", "foot", "toe"))})

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      s_=self.age, flame=self.flame, storm=self.storm, gold_=self.gold_, run=math.fmod(self.s, 800.), **self.pose(), **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return CloudDragon(ctx, folder)
