"""A flight down a canyon of interlocking gears toward a clock as large as the sun.

Every gear really meshes. Neighbors on a square grid turn in opposite directions,
and with an even number of teeth, each tooth lands in its neighbor's gap.
"""

import math

import numpy as np

import kit

FRAGMENT = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform vec3 eye, right, up, fwd;
uniform vec4 spin;      // turn of the big, small and floor gears, and the clock's hands
out vec4 color;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float hash2(vec2 p) { vec3 q = fract(p.xyx*vec3(.1031,.11369,.13787)); q += dot(q,q.yzx+19.19); return fract((q.x+q.y)*q.z); }
float grain(vec2 p) { vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(hash2(i),hash2(i+vec2(1,0)),f.x),mix(hash2(i+vec2(0,1)),hash2(i+1.),f.x),f.y); }
vec4 found;     // which gear: cell, layer, and radius relative to its size
vec2 local;     // position on that gear, turning with it
// One gear of radius R. `odd` gears are half a tooth out of step with their neighbors.
float gear(vec2 p, vec2 cell, float R, float teeth, float turn, float layer) {
    vec2 d = p-cell*2.*R;
    float r = length(d);
    float odd = mod(cell.x+cell.y,2.);
    float a = atan(d.y,d.x)+(odd > .5 ? turn : -turn);
    float h = R*2.7/teeth;
    float wave = cos(teeth*a+odd*3.14159265);
    float side = (r-R-h*clamp(wave*2.1,-1.,1.))*.62;
    float kind = hash2(cell*7.3+layer*31.);
    float spokes = 4.+floor(kind*5.);
    // Openings between hub, spokes and rim. Some gears are solid with a ring of holes.
    float s = 6.2831853/spokes, b = mod(a+s*.5,s)-s*.5;
    float hole;
    if (kind > .78) hole = length(r*vec2(cos(b),sin(b))-vec2(R*.56,0.))-R*.155;
    else hole = max(max(r-R*.76,R*.3-r),R*(.052+.05*r/R)-abs(r*sin(b)));
    float axle = r-R*.075;
    float shape = max(side,-hole);
    found = vec4(cell,layer,r/R); local = r*vec2(cos(a),sin(a));
    return shape;
}
float gears(vec2 p, float R, float teeth, float turn, float layer) {
    vec2 q = p/(2.*R), c = floor(q+.5), f = q-c;
    float d = gear(p,c,R,teeth,turn,layer);
    vec4 id = found; vec2 l = local;
    // A neighbor's teeth reach across the border.
    vec2 n = abs(f.x) > abs(f.y) ? vec2(sign(f.x),0.) : vec2(0.,sign(f.y));
    float e = gear(p,c+n,R,teeth,turn,layer);
    if (e < d) return e;
    found = id; local = l;
    return d;
}
float slab(float d, float h, float thick) {
    vec2 w = vec2(d,abs(h)-thick)+.018;      // beveled edges
    return min(max(w.x,w.y),0.)+length(max(w,0.))-.018;
}
int what;       // 0 gear, 1 axle, 2 back plate, 3 jewel
vec4 id; vec2 on;
const float R1 = 1.3, R2 = .66, R3 = 2.3, WALL = 2.35, FLOOR = 3.1;
float map(vec3 p) {
    // The canyon opens like a bell far ahead, so the clock stands clear.
    float ahead = max(p.z-eye.z-3.,0.), open_ = 1.+.0075*ahead*ahead;
    p.xy /= open_;
    float side = p.x < 0. ? -1. : 1.;
    vec2 q = vec2(p.z+side*.9,p.y*1.);
    float a = abs(p.x);
    float d = 1e3; what = 0;
    float near = a-WALL;
    if (near > -.6) {
        float g = slab(gears(q,R1,28.,spin.x*side,1.+side),near,.13);
        if (g < d) { d = g; id = found; on = local; }
        vec2 hub = mod(q+R1,2.*R1)-R1;
        float axle = max(length(hub)-.12,-near-.27);
        if (axle < d) { d = axle; what = 1; id = vec4(floor(q/(2.*R1)+.5),1.+side,0.); }
        float jewel = length(vec3(hub,near+.27))-.085;
        if (jewel < d) { d = jewel; what = 3; id = vec4(floor(q/(2.*R1)+.5),1.+side,0.); }
        g = slab(gears(q+vec2(R1),R2,18.,spin.y*side,5.+side),near-.42,.11);
        if (g < d) { d = g; what = 0; id = found; on = local; }
        hub = mod(q+R1+R2,2.*R2)-R2;
        axle = max(length(hub)-.07,-near+.22);
        if (axle < d) { d = axle; what = 1; id = vec4(floor(q/(2.*R2)+.5),5.+side,0.); }
        float plate = 1.05-near;
        if (plate < d) { d = plate; what = 2; }
    } else d = -near-.32;
    float b = abs(p.y)-FLOOR;
    if (b > -.6) {
        float s = p.y < 0. ? 1. : -1.;
        vec2 f = vec2(p.x+R3,p.z+s*1.1);
        float g = slab(gears(f,R3,44.,spin.z*s,9.+s),b,.15);
        if (g < d) { d = g; what = 0; id = found; on = local; }
        vec2 hub = mod(f+R3,2.*R3)-R3;
        float axle = max(length(hub)-.22,-b-.34);
        if (axle < d) { d = axle; what = 1; id = vec4(floor(f/(2.*R3)+.5),9.+s,0.); }
        float plate = .8-b;
        if (plate < d) { d = plate; what = 2; }
    } else d = min(d,-b-.36);
    return d*mix(1.,.8,min(ahead*.2,1.));
}
vec3 warmth() { return mix(dye(.05),vec3(1.,.5,.2),.6); }
// The clock at the end of the canyon, drawn on the sky.
vec3 clock(vec2 q, out float glow) {
    float r = length(q), a = atan(q.x,q.y);
    float px = 2.5/resolution.y;
    glow = exp(-r*3.2);
    float ring = smoothstep(px*2.,0.,abs(r-.40)-.006)+smoothstep(px*2.,0.,abs(r-.335)-.003)+.7*smoothstep(px*2.,0.,abs(r-.2)-.002);
    float m = mod(a+.0523599,.1047198)-.0523599, h = mod(a+.2617994,.5235988)-.2617994;
    float marks = smoothstep(px*2.,0.,abs(r*m)-.0018)*smoothstep(.012,.004,abs(r-.375));
    marks += smoothstep(px*2.,0.,abs(r*h)-.007)*smoothstep(.024,.018,abs(r-.366));
    vec2 v = rot(-spin.w)*q.yx; float minute = smoothstep(px*2.,0.,max(abs(v.y)-.006*(1.2-v.x*2.),max(v.x-.32,-.06-v.x)));
    v = rot(-spin.w/12.-1.)*q.yx; float hour = smoothstep(px*2.,0.,max(abs(v.y)-.011*(1.3-v.x*2.),max(v.x-.21,-.05-v.x)));
    float eye_ = smoothstep(px*2.,0.,r-.02);
    float face = smoothstep(.41,.4,r);
    vec3 hot = mix(dye(.06),vec3(1.,.86,.62),.72);
    vec3 c = hot*face*(.55+.35*exp(-r*r*14.)+.25*mood.x);
    c = mix(c,hot*.05,clamp(ring+marks+minute+hour+eye_,0.,1.)*face);
    // Smoke lit from within, thinning into the dark.
    float smoke = grain(q*5.+vec2(time*.05,0.))*.6+grain(q*11.-vec2(0.,time*.07))*.4;
    c += mix(warmth(),hot,.25)*(1.-face)*(.75*exp(-(r-.4)*9.)+.3*smoke*exp(-(r-.4)*3.));
    return c;
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.);
    vec3 rd = normalize(fwd*1.35+q.x*right+q.y*up);
    float t = .05, glow; bool hit = false;
    for (int i=0;i<100;i++) {
        float d = map(eye+rd*t);
        if (d < .0011*(1.+t)) { hit = true; break; }
        t += d*.9;
        if (t > 21.) break;
    }
    vec3 sun = clock(rd.xy/max(rd.z,.05)*1.15,glow);
    if (rd.z < .05) { sun = vec3(0.); glow = 0.; }
    float furnace = .3+1.4*knobs.w;
    vec3 warm = mix(warmth(),vec3(1.,.7,.4),.35);
    vec3 fogColor = warm*(.055+.5*pow(max(rd.z,0.),14.))*(.85+.3*mood.x)+dye(.62)*.02;
    vec3 c = sun;
    if (hit) {
        vec3 p = eye+rd*t;
        int kind = what; vec4 gearId = id; vec2 place = on;
        vec2 e = vec2(.0016*(1.+t*.5),0.);
        vec3 n = normalize(vec3(map(p+e.xyy)-map(p-e.xyy),map(p+e.yxy)-map(p-e.yxy),map(p+e.yyx)-map(p-e.yyx))+1e-7);
        float occl = clamp(.25+map(p+n*.12)*4.,0.,1.)*clamp(.45+map(p+n*.45)*1.3,0.,1.);
        vec3 r = reflect(rd,n);
        float who = hash2(gearId.xy*3.1+gearId.z);
        // Brass, copper, steel and blackened iron.
        vec3 metal = who < .4 ? vec3(.92,.62,.24) : who < .62 ? vec3(.9,.42,.24) : who < .86 ? vec3(.62,.66,.74) : vec3(.27,.26,.3);
        metal = mix(metal,metal*dye(.1+.2*who)*1.5,.28);
        // Fine lathe rings and wear.
        float lathe = .5+.5*sin(gearId.w*(kind == 0 ? 190. : 40.)), worn = grain(place*9.+who*50.);
        float gloss = mix(18.,55.,worn);
        vec3 light = normalize(vec3(-eye.x*.1,.18,1.));
        float key = max(dot(n,light),0.);
        float lamp = exp(-pow(p.z-eye.z-7.,2.)*.01);
        vec3 back = kind == 2 ? vec3(0.) : warm*max(dot(n,normalize(vec3(-sign(p.x)*.6,-.1,-.4))),0.)*.16;
        c = metal*(warm*key*1.1+dye(.6)*(.05+.07*max(n.y,0.))+back)*occl*(.75+.25*lathe);
        // The metal mirrors the clock and the furnace light behind the walls.
        c += metal*warm*pow(max(dot(r,light),0.),gloss)*2.2*occl*(.6+.4*lathe);
        c += metal*(warm*.35*smoothstep(.2,1.,r.z)+dye(.58)*.16*smoothstep(.3,1.,r.y))*occl;
        float along = p.z-eye.z;
        float wave = echo(along,5.,.55);
        float level = tone(.04+.82*who);
        if (kind == 0) {
            // Engraved rings carry the music around each gear.
            float ring = exp(-pow((gearId.w-.86)*70.,2.))+exp(-pow((gearId.w-.2)*60.,2.))*.8;
            float dash = smoothstep(.25,.5,abs(fract(atan(place.y,place.x)*3.8197*2.)-.5)*2.);
            c += mix(dye(.08+.25*who),vec3(1.,.8,.5),.35)*ring*(.3+.7*dash)*(.12+1.5*level+1.3*wave)*furnace*.8;
        }
        if (kind == 3) c = dye(.92+.3*who)*(.35+2.2*level+1.5*wave)*(.35+.65*max(dot(n,-rd),0.))*furnace+pow(max(dot(r,light),0.),40.);
        if (kind == 2) {
            // Furnace light leaks between the gears from the back plate.
            float seam = grain(p.zy*.9+vec2(0.,-time*.15))*grain(p.zy*2.3-vec2(time*.1,0.));
            c = warm*(.05+.75*seam*(.5+mood.x)+.5*wave)*furnace*.8+vec3(.01);
        }
        if (powers.y > 0.) {
            float melt = smoothstep(.25,.75,grain(place*2.2+who*20.+time*.12)*.6+.4*grain(place*6.-time*.2));
            vec3 lava = mix(vec3(1.,.13,.01),vec3(1.,.75,.25),melt*melt);
            c = mix(c,c*.35+lava*(.03+.75*melt*melt)*(1.+.6*mood.x),powers.y*(kind == 2 ? .5 : .85));
        }
        if (powers.z > 0.) {
            float frost = smoothstep(.62-.4*powers.z,.9-.3*powers.z,grain(place*14.+who*9.)*.5+.5*grain(p.zy*3.+p.x));
            vec3 ice = vec3(.55,.8,1.)*(.12+.5*key+.35*pow(1.-max(dot(n,-rd),0.),2.));
            c = mix(c,mix(c.bgr*vec3(.6,.9,1.3),ice,.35+.6*frost),powers.z*.9);
        }
        c = mix(c,fogColor+sun*.25,1.-exp(-pow(t*.075,2.4)));
    }
    c += warm*glow*.1*(1.+mood.x);
    // Sparks and dust drift through the light.
    for (int i=0;i<3;i++) {
        float far = 1.6+float(i)*1.5;
        vec3 w = eye+rd*far; vec2 g = w.xy*2.2+vec2(w.z*.6+float(i)*3.7,-time*.13);
        vec2 f = fract(g)-.5; float h = hash2(floor(g)+float(i)*17.);
        vec2 o = (vec2(h,fract(h*37.))-.5)*.7;
        if (far < t) c += warm*step(.72,h)*exp(-dot(f-o,f-o)*1500./far)*(.25+1.2*tone(h))*.8;
    }
    c *= 1.-.45*dot(uv-.5,uv-.5);
    color = vec4(max(c,0.),1.);
}
"""


class Canyon:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.s, self.pace, self.speed, self.key = 0., None, None, None
        self.turn = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key = frame.seed
            self.s, self.turn = frame.seed * 400., frame.seed * 90.
        step = self.ears.hear(frame)
        pace = .15 + 1.1 * frame.knobs[0]
        speed = (.05 + .3 * frame.knobs[1]) * (1. + 4. * frame.powers[0]) * (1. - .97 * frame.powers[2])
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.speed = speed if self.speed is None else kit.approach(self.speed, speed, step, .5)
        self.s += step * self.pace
        self.turn += step * self.speed
        return step

    def camera(self):
        s = self.s
        eye = np.array([.85 * math.sin(s * .16), .9 * math.sin(s * .115 + 1.), s])
        # The gaze wanders from wall to wall but always keeps the clock in reach.
        ahead = np.array([.62 * math.sin(s * .093 + 2.), .3 * math.sin(s * .071), 1.])
        return kit.view_basis(eye, eye + ahead, (.18 * math.sin(s * .08), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        # Smaller gears turn faster, in proportion to their teeth.
        spin = [math.fmod(self.turn * k, math.tau) for k in (1., 28 / 18, 28 / 44, .35 * 12)]
        spin[3] = math.fmod(self.turn * .35, math.tau * 12)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd),
                      spin=tuple(spin), **heard)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return Canyon(ctx, folder)
