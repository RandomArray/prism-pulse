"""A mountain valley cut from sheets of paper and lit from behind, like a shadow box."""

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform float s, snow, wind;
out vec4 color;
const int SHEETS = 8;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float puff(vec2 p) { vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
    return mix(mix(hash2(i),hash2(i+vec2(1,0)),f.x),mix(hash2(i+vec2(0,1)),hash2(i+1.),f.x),f.y); }
float seg(vec2 p, vec2 a, vec2 b) { p -= a; b -= a; return length(p-b*clamp(dot(p,b)/dot(b,b),0.,1.)); }
float tri(vec2 p, float w, float h) { p.x = abs(p.x); return max(-p.y,(p.x*h+p.y*w-w*h)/length(vec2(w,h))); }
float hill(float x, float k) {
    float z = k*13.7, broad = puff(vec2(x*.8+z,k)), mid = puff(vec2(x*2.1+z,k+9.)), sharp = abs(fract(x*.55+z)-.5)*2.;
    if (k < 3.) return mix(broad,sharp,.5)*(.4-.05*k)+mid*.07+.035*abs(fract(x*2.7+z)-.5);     // peaks
    return broad*.24+mid*.09;                                                                     // rolling hills
}
float shift(float k) { return s*(.012+.02*k*k*.22+.012*k); }
// One sheet: distance to its cut edge (negative inside the paper) and lit windows in `glow`.
float sheet(vec2 p, float k, out float glow) {
    glow = 0.; float x = p.x+shift(k)+k*7.3, base_ = -.02-.079*k, y = p.y-base_; float h = hill(x,k);
    float slope = (hill(x+.004,k)-hill(x-.004,k))/.008, d = (y-h)/sqrt(1.+slope*slope);
    // Trees, houses and the stag only matter close to the ridge.
    bool fine = d > -.05 && y-h < .33;
    if (fine && k > 2.5 && k < 6.5) {
        // Firs, a few of them bending in the wind.
        float w = .062+.02*k; for (int j=-1;j<=1;j++) {
            float i = floor(x/w)+float(j); vec2 r = vec2(hash2(vec2(i,k)),hash2(vec2(i,k+40.))); if (r.x > .62) continue;
            float at = (i+.5+.5*(r.y-.5))*w, tall = (.085+.07*r.y)*(.6+.17*k), foot = hill(at,k)-.012; vec2 q = vec2(x-at,y-foot);
            q.x -= q.y*q.y*(.8+3.*wind)*sin(time*.8+i*2.)*.8;
            float tree = 9.; for (int m=0;m<4;m++) { float f = float(m); tree = min(tree,tri(q-vec2(0.,tall*(.12+.2*f)),tall*(.32-.062*f),tall*(.4-.03*f))); }
            tree = min(tree,max(abs(q.x)-tall*.035,abs(q.y-tall*.05)-tall*.1)); d = min(d,tree);
        }
    }
    if (fine && (k == 4. || k == 5.)) {
        // Villages, with paper windows.
        float w = .23; float i = floor(x/w); vec2 r = vec2(hash2(vec2(i,k+70.)),hash2(vec2(i,k+90.)));
        if (r.x < .72) {
            float at = (i+.5+.3*(r.y-.5))*w, foot = hill(at,k)-.018, size = .036+.013*r.y; vec2 q = vec2(x-at,y-foot);
            float house = max(abs(q.x)-size,abs(q.y-size*.7)-size*.75), roof = tri(q-vec2(0.,size*1.38),size*1.45,size*(.8+.6*r.x));
            float chimney = max(abs(q.x-size*.55)-size*.13,abs(q.y-size*1.9)-size*.45);
            if (r.y > .72) { house = min(house,max(abs(q.x+size*1.2)-size*.42,abs(q.y-size*1.4)-size*1.5)); roof = min(roof,tri(q-vec2(-size*1.2,size*2.85),size*.62,size*1.6)); }
            d = min(d,min(house,min(roof,chimney)));
            vec2 a = vec2(abs(abs(q.x)-size*.45),abs(q.y-size*.75)); float pane = max(a.x-size*.2,a.y-size*.27);
            glow = smoothstep(.0015,-.0015,pane)*step(.0025,min(a.x,abs(a.y)) + .0)*(.35+1.4*tone(.05+.85*r.x));
            glow = max(glow,smoothstep(.0015,-.0015,pane)*.6);
        }
    }
    if (fine && k == 6.) {
        // A stag watches from the near ridge.
        float w = 1.9, i = floor(x/w), at = (i+.45+.2*hash2(vec2(i,5.)))*w, foot = hill(at,k); vec2 q = (vec2(x-at,y-foot))/.62; q.x *= hash2(vec2(i,8.)) < .5 ? -1. : 1.;
        float deer = seg(q,vec2(-.055,.13),vec2(.045,.135))-.027;
        deer = min(deer,seg(q,vec2(.05,.145),vec2(.085,.215))-.015); deer = min(deer,seg(q,vec2(.085,.222),vec2(.12,.208))-.0115);
        for (int j=0;j<4;j++) { float l = float[4](-.07,-.048,.04,.058)[j]; deer = min(deer,seg(q,vec2(l,.12),vec2(l+.006*float(j%2),-.03))-.0065); }
        vec2 a = q-vec2(.08,.235); deer = min(deer,seg(a,vec2(0.),vec2(-.03,.045))-.0035); deer = min(deer,seg(a,vec2(-.03,.045),vec2(-.012,.095))-.003);
        deer = min(deer,seg(a,vec2(-.028,.04),vec2(-.052,.075))-.003); deer = min(deer,seg(a,vec2(0.),vec2(.024,.042))-.0035); deer = min(deer,seg(a,vec2(.024,.042),vec2(.012,.09))-.003);
        deer = min(deer,seg(a,vec2(.024,.04),vec2(.05,.068))-.003); deer = min(deer,seg(q,vec2(-.075,.14),vec2(-.092,.12))-.007);
        d = min(d,deer*.62);
    }
    if (k > 6.5) {
        // The front sheet is a ragged oval frame of leaves.
        vec2 q = p/vec2(resolution.x/resolution.y*.5,.5); float a = atan(q.y,q.x), r = pow(pow(abs(q.x),3.2)+pow(abs(q.y),3.2),1./3.2);
        float leaf = sqrt(abs(sin(a*17.+1.3*sin(a*5.))))*.06+.03*sin(a*7.+1.)+.02*sin(a*3.); d = (.93-leaf-r)*.45;
    }
    return d;
}
// Birds folded from a square of paper.
float crane(vec2 q, float flap) {
    float body = max(tri((q-vec2(0.,-.012))*vec2(1.,-1.),.03,.026),-1.);
    vec2 w = q; w.x = abs(w.x); float lift = flap*.05; float wing = max(seg(w,vec2(.004,0.),vec2(.062,.012+lift))-.011*(1.-w.x/.075),-1.);
    float neck = seg(q,vec2(.016,-.006),vec2(.042,.026))-.0035, beak = seg(q,vec2(.042,.026),vec2(.054,.018))-.002, tail = seg(q,vec2(-.015,-.006),vec2(-.046,.022))-.003;
    return min(min(body,wing),min(neck,min(beak,tail)));
}
void main() {
    vec2 p = (uv-.5)*vec2(resolution.x/resolution.y,1.); float lampy = .35+1.3*knobs.w;
    vec2 moon = vec2(.24,.235); float m = length(p-moon);
    // The lamp behind the farthest sheet. Rings of cut paper surround the moon.
    vec3 warm = mix(vec3(1.,.72,.36),dye(.06),.3), deep = mix(vec3(.13,.16,.42),dye(.62)*.42,.45), dusk = mix(vec3(1.,.42,.3),dye(.95),.35);
    vec3 c = mix(dusk*.85,deep,smoothstep(-.12,.42,p.y+.12*(m-.3)));
    for (int j=5;j>=0;j--) {
        float f = float(j), r = .135+.075*f+.008*sin(atan(p.y-moon.y,p.x-moon.x)*(7.+2.*f)+time*.1*(mod(f,2.)*2.-1.)), d = m-r, up_ = length(p-moon-vec2(-.006,.009))-r;
        vec3 ring = mix(mix(warm,vec3(1.),.15),deep,(f+1.)/7.5)*(.5+.38*lampy)*(1.+.3*tone(.1+.13*f)+.35*echo(f*.4,1.1,1.6));
        c *= 1.-.42*smoothstep(.03,-.004,up_)*step(0.,d); c = mix(c,ring,smoothstep(.0012,-.0012,d));
    }
    vec3 face = vec3(1.,.93,.78)*(.95+.5*lampy*(.6+.5*mood.x)); float crater = smoothstep(.012,.0,length(p-moon-vec2(-.035,.03))-.02)+smoothstep(.012,0.,length(p-moon-vec2(.03,-.02))-.028)+smoothstep(.01,0.,length(p-moon-vec2(.015,.055))-.011);
    c = mix(c,face*(1.-.13*crater),smoothstep(.0015,-.0015,m-.092));
    // Stars, hung on threads.
    for (int j=0;j<13;j++) {
        float f = float(j), x = (hash(f*3.+1.)-.5)*1.75+.008*sin(time*.5+f), y = .47-.3*hash(f*7.+2.); vec2 q = p-vec2(x,y); if (length(p-moon) < .1) continue;
        c += warm*.1*smoothstep(.0011,.0,abs(q.x))*step(0.,q.y); q *= rot(.35*sin(time*.4+f*2.));
        float a = atan(q.x,q.y), d = length(q)-(.0085+.0055*cos(a*5.)); c *= 1.-.35*smoothstep(.012,0.,d); c = mix(c,mix(warm,vec3(1.),.4)*(.6+1.2*tone(hash(f)*.9)),smoothstep(.001,-.001,d));
    }
    // Start at the nearest sheet that is solid here: it hides everything behind it.
    int first = 0; for (int k=0;k<7;k++) { float f = float(k), x = p.x+shift(f)+f*7.3; if (p.y+.02+.079*f < hill(x,f)-.13) first = k; }
    for (int k=first;k<SHEETS;k++) {
        float f = float(k), glow, dummy, near = f/float(SHEETS-1);
        // Lanterns and birds hang between the sheets.
        if (k > 1 && k < 7) {
            float w = .34-.02*f; vec2 q = p+vec2(shift(f)*.6+f*1.7,-powers.y*.0); float i = floor(q.x/w); vec2 r = vec2(hash2(vec2(i,f+20.)),hash2(vec2(i,f+60.)));
            float life = fract(time*(.018+.012*r.x)+r.y), rise = powers.y*smoothstep(0.,.35,powers.y*1.3-r.x*.4), y = -.35+life*.95;
            vec2 o = vec2((fract(q.x/w)-.5-.4*(r.x-.5))*w-.012*sin(time*.6+i*3.),p.y-y); float size = .019+.0042*f;
            if (rise > .01 && r.y > .12) {
                float d = max(abs(o.x)-size*(.82+.18*cos(o.y/size*1.4)),abs(o.y)-size*1.25), level = tone(.06+.85*r.x);
                float show = rise*smoothstep(0.,.1,life)*smoothstep(1.,.86,life);
                c += mix(vec3(1.,.5,.16),dye(.04),.2)*.32*exp(-length(o)*16.)*show*lampy;
                float rib = .82+.18*smoothstep(.1,.25,abs(fract(o.y/size*2.2)-.5));
                c = mix(c,mix(vec3(1.,.42,.13),vec3(1.,.83,.48),smoothstep(size*1.4,0.,length(o+vec2(0.,size*.5))))*rib*(.75+1.*level)*(.6+.6*lampy),smoothstep(.0012,-.0012,d)*show);
            }
            if (powers.x > .01) for (int j=0;j<3;j++) {
                float g = float(j)+f*3., go = fract(time*(.028+.012*hash(g))+hash(g+3.)+.13*power_age.x*0.); vec2 b = vec2(-1.2+2.4*go,.08+.3*hash(g+5.)+.05*sin(go*9.+g)); float size = .85+.22*f;
                vec2 z = (p-b)*rot(.12*cos(go*9.+g))/size; if (abs(z.x) > .12 || abs(z.y) > .1) continue;
                float flap = sin(time*(3.4+hash(g))+g*2.), d = crane(z,flap)*size, sh = crane(z+vec2(.006,.012)/size*1.4,flap)*size;
                c *= 1.-.35*smoothstep(.012,-.002,sh)*powers.x;
                c = mix(c,mix(vec3(1.,.97,.9),leaf_(g),.35)*(.62+.35*step(0.,z.y-.1*abs(z.x))+.3*tone(hash(g+8.))),smoothstep(.0012,-.0012,d)*powers.x);
            }
        }
        float d = sheet(p,f,glow);
        // The sheet in front casts a soft shadow on everything behind it.
        float lift = .011+.0035*f;
        if (d > -.0011) {
            float sh = sheet(p-vec2(-.55,.85)*lift*1.6,f,dummy);
            c *= 1.-(.34+.1*near)*smoothstep(lift*2.,-lift*.4,min(sh,d+lift*.5));
        }
        if (d < .002) {
            float x = p.x+shift(f), level = tone(.08+.11*f);
            vec3 back = mix(mix(dusk,warm,.35),deep,.2+.6*near), paper = mix(back*1.05,mix(vec3(.035,.045,.13),dye(.64)*.12,.4),pow(near,.75));
            // Lamplight soaks through the thin upper edge of each sheet.
            float edge = exp(min(d,0.)*(13.+6.*near)); paper += mix(warm,dusk,near)*edge*(.09+.42*level+.3*echo(near*2.,1.2,2.))*lampy*(1.-.62*near);
            float fibre = puff(vec2(x,p.y)*vec2(95.,170.)+f*9.)*.5+puff(vec2(x,p.y)*420.+f*5.)*.5; paper *= .87+.24*fibre;
            // Snow settles on every edge.
            float cap = smoothstep(-.016*(.6+.8*puff(vec2(x*30.,f))),-.004,d)*snow; paper = mix(paper,mix(vec3(.8,.88,1.),warm,.12)*(.95-.42*near)*(.8+.25*level),cap*(k < 7 ? 1. : .4));
            paper += vec3(1.,.95,.85)*smoothstep(-.0026,-.0004,d)*(.24-.12*near);
            paper = mix(paper,mix(vec3(1.,.66,.25),dye(.04),.15)*(.9+glow)*lampy,min(glow,1.));
            c = mix(c,paper,smoothstep(.0011,-.0011,d));
        }
        if (snow > .01 && k > 0 && k < 7) {
            // Punched-paper flakes drift down between the sheets.
            float cell = .085+.02*f; vec2 q = p*1.+vec2(shift(f)+.05*sin(time*.3+p.y*4.+f)+wind*time*.02,time*(.028+.007*f)+f*3.1); vec2 i = floor(q/cell); float h = hash2(i+f*17.);
            vec2 o = (fract(q/cell)-.5-.55*(vec2(h,fract(h*77.))-.5))*cell; o *= rot(time*(h-.5)+h*9.); float a = atan(o.y,o.x), r = length(o), size = .0035+.001*f;
            float d2 = r-size*(.62+.5*abs(cos(a*3.))); c = mix(c,vec3(.93,.96,1.)*(.8+.4*tone(h*.9)),smoothstep(.001,-.0008,d2)*step(h,.62)*snow);
        }
    }
    color = vec4(max(c,0.),1.);
}
""".replace("leaf_(g)", "dye(hash(g+4.))")


class PaperLanterns:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.snow = self.wind = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s = frame.seed, 20. + frame.seed * 200.
        step = self.ears.hear(frame)
        pace = .1 + 1.5 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.s += step * self.pace
        self.wind = kit.approach(self.wind, frame.knobs[1], step, .9)
        # Snow lies for a while after it stops falling.
        self.snow = kit.approach(self.snow, frame.powers[2], step, 1. if frame.powers[2] > self.snow else 4.)

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        heard = self.ears.listen(frame, target, audio)
        kit.set_frame(self.view.program, frame, s=self.s, snow=self.snow, wind=self.wind, **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return PaperLanterns(ctx, folder)
