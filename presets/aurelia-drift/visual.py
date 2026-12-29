"""Moon jellyfish pulse and drift through sunlit water, trailing arms and fine tentacles."""

import math

import moderngl as gl
import numpy as np

import kit

SCHOOL, SNOW, FAR = 11, 2600, 260
RINGS, ROUND = 40, 96       # strips from crown to rim, and steps around the bell

COMMON = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
uniform vec3 eye;
uniform float s_, night, bloom_, sting;
uniform sampler3D fog;
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
const vec3 SUN = normalize(vec3(.28,1.,-.42));
float day() { return 1.-.93*night; }
vec3 cyan() { return mix(vec3(.2,.75,1.),dye(.55),.35); }
vec3 rose() { return mix(vec3(1.,.42,.68),dye(.9),.4); }
// Open water in a direction: blue-green light above, the deep below.
vec3 water(vec3 d) { float y = d.y*.5+.5, a = max(dot(d,SUN),0.); vec3 c = mix(vec3(.001,.006,.02),vec3(.01,.11,.19),smoothstep(.1,.75,y)); c = mix(c,vec3(.08,.48,.56),smoothstep(.45,1.,y)*.85); c += vec3(.22,.62,.66)*(pow(a,5.)*.3+pow(a,30.)*.45); return c*day()+vec3(.001,.004,.012); }
"""
SEA = COMMON + """
in vec2 uv;
uniform vec3 right, up, fwd;
uniform float zoom;
out vec4 color;
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 d = normalize(fwd*zoom+q.x*right+q.y*up), c = water(d);
    // Shafts of sunlight fan out from where the sun meets the surface.
    vec3 a = normalize(cross(SUN,vec3(0.,0.,1.))), b = cross(a,SUN); vec2 v = vec2(dot(d,a),dot(d,b)); float r = length(v), th = atan(v.y,v.x); vec2 w = vec2(cos(th),sin(th)); float beam = puff(vec3(w*5.,s_*.07))*.55+puff(vec3(w*13.,s_*.11+4.))*.45; beam = smoothstep(.42,.75,beam+.06*mood.x); c += vec3(.3,.78,.8)*beam*exp(-r*2.1)*(.35+.65*smoothstep(-.4,.6,d.y))*1.05*day();
    // The surface from below: a bright, broken window.
    if (d.y > .25) { vec2 p = (eye+d*(7.-eye.y)/d.y).xz; float n = puff(vec3(p*.7,s_*.25))*.6+puff(vec3(p*1.9,s_*.4))*.4, web = pow(1.-abs(2.*n-1.),7.); c += vec3(.5,.95,.95)*web*smoothstep(.3,.8,d.y)*.7*day(); }
    c += cyan()*night*.03*pow(puff(d*5.+vec3(0.,s_*.03,0.)),2.)*4.;
    c *= 1.-.35*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""
BODY = COMMON + """
uniform mat4 vp;
uniform vec3 place;
uniform mat3 pose;
uniform float size, beat_, id_;
uniform int kind;           // 0 bell, 1 frilled arms, 2 tentacles
out vec3 at, facing;
out vec2 param;
out float fade;
float squeeze(float x) { float k = .5+.5*cos(x); return k*k*(1.5-.5*k); }
// The bell closes from the crown to the rim, then slowly opens again.
vec3 bell(float a, float v) {
    float c = squeeze(beat_-v*1.15), b = v*1.72, lobe = cos(a*16.), rim = v*v*v*v; float r = sin(b)*(1.03-.3*c*v)+.018*lobe*rim*v; float y = .58*cos(b)*(1.+.28*c)+.05*c-.03*lobe*rim*v*v-.05*rim; return vec3(r*cos(a),y,r*sin(a));
}
// Everything soft hangs in the current and lags behind the bell.
vec3 stream(float depth, float who) { float k = 1.7*depth*depth/(1.3+depth); return vec3(.3*sin(s_*.31-depth*.95+who)+.16*sin(s_*.53-depth*1.9+who*2.3),0.,.3*cos(s_*.27-depth*.85+who*1.7)+.14*sin(s_*.47-depth*2.1-who))*k*(.45+1.1*knobs.x); }
vec3 arm(float i, float u, float w) { float a = i*TAU/4.+.4, L = 1.9*(.55+.9*knobs.y)*(.85+.3*hash(i+id_*7.)), depth = u*L; float wide = (.2-.13*u)*smoothstep(0.,.07,u+.02); vec3 c = vec3(.17*cos(a),.12-depth-.05*squeeze(beat_-1.5-depth),.17*sin(a))*vec3(1.+.7*u,1.,1.+.7*u)+stream(depth,id_*3.+i*.6); float ruffle = sin(depth*15.+i*2.+s_*.35)*.6+sin(depth*31.-w*2.+i)*.4; vec3 side = vec3(cos(a+1.2+depth*.9),0.,sin(a+1.2+depth*.9)), out_ = vec3(-side.z,0.,side.x); return c+side*w*wide+out_*ruffle*abs(w)*wide*.75+vec3(0.,.05*ruffle*w*w,0.); }
vec3 thread(float i, float u) { float a = (i+.5+.6*hash(i*4.3))/54.*TAU, L = 2.3*(.45+1.1*knobs.y)*(.55+.75*hash(i*1.7+id_*5.)), depth = u*L; vec3 r = bell(a,1.); r.xz *= 1.-(.3+.3*hash(i*2.9))*smoothstep(0.,2.2,depth); return r+vec3(0.,-depth,0.)+stream(depth,id_*3.+.35*sin(a*2.))+.035*vec3(sin(depth*7.-s_*1.1+i),0.,cos(depth*6.-s_*.9+i*2.))*smoothstep(0.,.5,depth); }
void main() {
    vec3 p, n = vec3(0.); int row = gl_InstanceID; float s = float(gl_VertexID/2), e = float(gl_VertexID%2);
    if (kind == 0) { float a = s/96.*TAU, v = max((float(row)+e)/40.,.004); p = bell(a,v); n = cross(bell(a+.01,v)-p,bell(a,v+.01)-p); n = normalize(n); if (dot(n,p-vec3(0.,-.4,0.)) < 0.) n = -n; param = vec2(a,v); }
    else if (kind == 1) { float i = float(row/8), w = (float(row%8)+e)/4.-1., u = s/96.; p = arm(i,u,w); n = normalize(cross(arm(i,u+.01,w)-p,arm(i,u,w+.05)-p)); param = vec2(w,u); }
    else { float u = s/96.; p = thread(float(row),u); n = thread(float(row),u+.01)-p; param = vec2(float(row),u); }
    p = pose*p*size+place; n = pose*n; float dist = distance(eye,p); fade = 1.; if (kind == 2) { vec3 side = normalize(cross(n,eye-p)); float px = dist*1.1/resolution.y, w = .0045*size*(1.-.6*param.y); fade = min(1.,w/px); p += side*(e*2.-1.)*max(w,px); }
    at = p; facing = n; gl_Position = vp*vec4(p,1.);
}
"""
FLESH = COMMON + """
in vec3 at, facing;
in vec2 param;
in float fade;
uniform float size, beat_, id_, veil;
uniform int kind;
out vec4 color;
void main() {
    vec3 v = normalize(eye-at), n = normalize(facing); float dist = distance(eye,at), face = abs(dot(n,v)), sun = .5+.5*dot(n,SUN), back = pow(max(dot(-v,SUN),0.),3.), thick = clamp(.16/(face+.1),0.,1.4), a, h = fract(id_*.618); vec3 c, tint = mix(cyan(),mix(rose(),vec3(.85,.8,1.),.35),.18+.5*h), glow = vec3(0.);
    vec3 above = vec3(.62,.93,.95)*day(), web = above*pow(1.-abs(2.*(puff(vec3(at.xz*1.5+at.y*.35,s_*.22))*.6+puff(vec3(at.xz*3.7,s_*.35))*.4)-1.),6.);
    if (kind == 0) {
        float th = param.x, r = param.y, level = tone(clamp(r*.85,0.,1.)); vec2 q = r*vec2(cos(th),sin(th)); float mottle = puff(vec3(q*9.,id_*3.))*.6+puff(vec3(q*27.,id_))*.4;
        // Four horseshoes sit under the crown, and fine canals branch from them to the rim.
        float s4 = (fract(th/TAU*4.)-.5)*TAU/4.; vec2 k = r*vec2(cos(s4),sin(s4))-vec2(.27,0.); float hoop = abs(length(k*vec2(1.,.86))-.13), open_ = smoothstep(-.03,.05,.1-k.x*-1.+.02), gonad = exp(-hoop*hoop*900.)*(.25+.65*open_);
        float wob = .5*sin(r*17.+floor(th*2.5))*.12, canal = pow(.5+.5*cos(th*16.+wob),30.)+.6*pow(.5+.5*cos(th*32.+wob*3.+r*4.),26.)*smoothstep(.45,.7,r)+.4*pow(.5+.5*cos(th*64.+wob*5.),12.)*smoothstep(.7,.95,r); canal *= smoothstep(.36,.5,r)*smoothstep(1.,.9,r);
        float rim = exp(-abs(r-.975)*60.), film = pow(1.-face,2.5);
        c = tint*(.1+.24*mottle)*(.35+.9*sun)*above+vec3(.75,.93,1.)*film*(.16+.5*sun)*(day()+.12)+web*.32*max(n.y,0.)*(.4+mottle); c += mix(tint,vec3(1.),.4)*canal*.13*(.3+above); c += mix(rose(),vec3(1.,.82,.9),.35)*gonad*(.42*above+.1); c += tint*back*.5*thick*day(); c += vec3(.8,.95,1.)*rim*.2*(.3+above);
        a = clamp(.1+.3*thick*(.5+mottle)+.3*gonad+.14*canal+.3*rim+.25*film,0.,.93);
        float wave = pow(.5+.5*cos(r*5.-s_*1.1+id_*2.),6.); glow = cyan()*(canal*.7+rim*1.3+.06)*(.25+1.9*level)*(.4+wave)+rose()*gonad*(.7+1.8*tone(.12+.1*h));
    } else if (kind == 1) {
        float w = abs(param.x), u = param.y, lace = puff(vec3(param.x*2.+id_,u*26.,id_*3.))*.6+puff(vec3(param.x*7.,u*70.,id_))*.4, hem = smoothstep(.55,1.,w); a = (.3+.3*thick+.5*hem*lace)*smoothstep(1.,.75,u)*smoothstep(1.02,.8,w+.5*(lace-.35))*.85; c = mix(vec3(.85,.92,1.),mix(tint,rose(),.4),.45)*(.16+.6*lace)*(.35+.65*sun)*(above+.04)+web*.12+tint*back*.35*day(); float run = pow(.5+.5*cos(u*9.-s_*1.3+id_),8.); glow = mix(rose(),cyan(),u)*(hem*lace*1.2+.12)*(.2+1.7*tone(clamp(.75-.6*u,0.,1.)))*(.35+run);
    } else {
        float u = param.y, h2 = hash(param.x*3.1+id_), bead = .35+.3*cos(u*90.); a = fade*.55*(1.-u*u); c = mix(vec3(.8,.93,1.),tint,.4)*(.28+.5*bead)*(above+.04)+tint*back*.4*day(); float run = exp(-pow((fract(u*.8-s_*.16-h2)-.5)*13.,2.)); glow = cyan()*(.12+bead*.5)*(.15+1.5*tone(h2*.9))+cyan()*run*.6; glow += (vec3(.75,.95,1.)+cyan())*sting*(run*5.+exp(-pow((u-fract(s_*.42+h2*.3))*11.,2.))*5.);
    }
    glow *= (.12+.35*knobs.w+1.7*night+.5*sting)*(.6+.6*knobs.w); float deep = exp(-max(dist-2.5,0.)*.13); a *= veil*mix(.55,1.,deep); vec3 look_ = c*(.7+.6*knobs.w)*2.3; color = vec4((mix(water(-v)*a,look_*(a+.12)*veil,deep)+glow*a*1.3*deep*veil),a);
}
"""
DUST_VERTEX = COMMON + """
uniform mat4 vp;
uniform bool swarm;
out vec3 tint;
out float turn_, open_;
void main() {
    float i = float(gl_VertexID), a = hash(i*1.31), b = hash(i*2.77+3.), c = hash(i*.71+8.), e = hash(i*3.9+1.); vec3 p; float size;
    if (swarm) { p = vec3((a-.5)*26.,mod(b*13.+s_*(.05+.05*e),13.)-6.,-5.-15.*c)+.5*vec3(sin(s_*.2+i),0.,cos(s_*.17+i)); size = .5+.5*e; open_ = .72+.28*sin(s_*(1.1+.5*e)+i); turn_ = .5*sin(i+s_*.1); float in_ = smoothstep(0.,.25,bloom_-e*.7)*smoothstep(-6.,-4.5,p.y)*smoothstep(7.,5.5,p.y); tint = (mix(vec3(.45,.8,.88)*day(),cyan()*1.5,night)*.55+rose()*.12)*in_*exp(-distance(eye,p)*.1)*(.6+.9*tone(e*.8)); }
    else { vec3 box = vec3(9.,7.,9.); p = mod(vec3(a,b,c)*box+vec3(.12*s_*knobs.x+.2*sin(s_*.2+i),-.045*s_,.05*s_)-eye,box)-box*.5+eye; size = .012+.02*e*e*e; turn_ = 0.; open_ = 1.; float d = distance(eye,p); tint = (vec3(.5,.85,.88)*day()*.4+cyan()*night*(.25+1.2*tone(e*.9)))*smoothstep(4.4,2.5,d)*smoothstep(.4,1.,d); }
    gl_Position = vp*vec4(p,1.); float px = size*resolution.y*1.35/max(gl_Position.w,.1); gl_PointSize = clamp(px,1.4,resolution.y*.16); tint *= min(1.,px*px/1.96);
}
"""
DUST = """#version 330 core
in vec3 tint;
in float turn_, open_;
uniform bool swarm;
out vec4 color;
void main() {
    vec2 v = gl_PointCoord*2.-1.; if (!swarm) { color = vec4(tint*exp(-dot(v,v)*3.5)*(1.-smoothstep(.7,1.,length(v))),0.); return; }
    // A distant jellyfish: a dome, a bright rim and a wisp of arms.
    v = vec2(cos(turn_)*v.x-sin(turn_)*v.y,sin(turn_)*v.x+cos(turn_)*v.y); vec2 q = vec2(v.x/(.62*open_),-(v.y+.32)/(.46/open_)); float r = length(q), dome = q.y > -.12 ? smoothstep(1.,.93,r)*(.25+.75*r*r*r) : 0., hoop = exp(-pow((length(q-vec2(0.,.3))-.24)*13.,2.))*.35*step(-.1,q.y), y = v.y+.2, arms = y > 0. ? exp(-pow((abs(v.x+.05*sin(y*9.+turn_*7.))-.1)*17.,2.))*smoothstep(1.05,.1,y)*.4+exp(-pow((abs(v.x)-.36*open_*(1.-.3*y))*30.,2.))*smoothstep(.95,.1,y)*.25 : 0.; color = vec4(tint*(dome+hoop+arms)*smoothstep(1.,.8,length(v)),0.);
}
"""


class AureliaDrift:
    def __init__(self, ctx, folder):
        self.ctx = ctx
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.night = self.bloom_ = self.sting = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.fog = kit.noise_volume(self.gl)
            self.sea = self.gl.screen(SEA)
            self.body = self.gl.program(BODY, FLESH)
            self.dust = self.gl.program(DUST_VERTEX, DUST)
            self.flesh, self.motes = (self.gl.keep(ctx.vertex_array(p, [])) for p in (self.body, self.dust))
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.age = frame.seed, frame.seed * 200., frame.seed * 90.
        step = self.ears.hear(frame)
        pace = .75 + .5 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.night = kit.approach(self.night, frame.powers[0], step, 1.8)
        self.bloom_ = kit.approach(self.bloom_, frame.powers[1], step, 2.)
        self.sting = kit.approach(self.sting, frame.powers[2], step, .6)
        self.s += step * self.pace
        self.age += step

    def camera(self):
        s = self.age
        eye = np.array([.7 * math.sin(s * .043), -.35 + .3 * math.sin(s * .037), 4.6 + .35 * math.sin(s * .029)])
        aim = np.array([.35 * math.sin(s * .031), .15 + .12 * math.sin(s * .047), 0.])
        return kit.view_basis(eye, aim, (.04 * math.sin(s * .041), 1., 0.))

    def school(self):
        """Where each jellyfish drifts, how it leans, how large it is and where its pulse stands."""
        s, out = self.s, []
        for i in range(SCHOOL):
            h, g = math.fmod(i * .618 + (self.key or 0.) * 3., 1.), math.fmod(i * .414 + .2, 1.)
            deep = -1.35 * i + .5 * math.sin(s * .07 + i)
            wide = 1.1 + .42 * i
            x = (1 if i % 2 else -1) * wide * (.35 + .75 * h) + .45 * math.sin(s * .083 + i * 2.1)
            beat = s * (1.15 + .35 * g) + i * 2.2
            y = (g - .42) * (1.5 + .5 * i) + .3 * math.sin(s * .11 + i * 1.3) + .07 * math.sin(beat - 1.4)
            if i == 0:
                x, y, deep = .25 * math.sin(s * .083), .5 + .16 * math.sin(s * .11), .35 + .3 * math.sin(s * .07)
            lean, way = .3 * math.sin(s * .13 + i * 1.9), .26 * math.sin(s * .11 + i * 2.7) + .16
            a, b, c, d = math.cos(lean), math.sin(lean), math.cos(way), math.sin(way)
            turn = s * .05 + i
            e, f = math.cos(turn), math.sin(turn)
            pose = (np.array([[a, -b, 0.], [b, a, 0.], [0., 0., 1.]]) @ np.array([[1., 0., 0.], [0., c, -d], [0., d, c]])
                    @ np.array([[e, 0., f], [0., 1., 0.], [-f, 0., e]]))
            out.append((np.array([x, y, deep]), pose, .78 if i == 0 else .5 + .34 * h, beat, float(i)))
        return out

    def draw(self, frame, target, history, audio):
        ctx, (width, height) = self.ctx, frame.size
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        lens = 46.
        vp = kit.gl_matrix(kit.perspective(lens, width / height, .05, 60.) @ kit.look_at(eye, eye + fwd, up))
        shared = dict(heard, eye=tuple(eye), fog=2, s_=self.s, night=self.night, bloom_=self.bloom_, sting=self.sting)
        kit.set_frame(self.sea.program, frame, right=tuple(right), up=tuple(up), fwd=tuple(fwd),
                      zoom=1. / math.tan(math.radians(lens / 2)), **shared)
        self.sea.render(vertices=3)
        self.body["vp"].write(vp)
        self.dust["vp"].write(vp)
        ctx.enable(gl.BLEND | gl.PROGRAM_POINT_SIZE)
        ctx.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA
        if self.bloom_ > .004:
            kit.set_frame(self.dust, frame, swarm=True, **shared)
            self.motes.render(gl.POINTS, vertices=FAR)
        kit.set_frame(self.body, frame, **shared)
        # Far ones first, so near ones veil them.
        for place, pose, size, beat, who in sorted(self.school(), key=lambda j: -np.linalg.norm(j[0] - eye)):
            self.body["pose"].write(kit.gl_matrix(pose))
            near = np.linalg.norm(place - eye)
            kit.set_uniforms(self.body, place=tuple(place), size=size, beat_=math.fmod(beat, math.tau), id_=who,
                             veil=max(0., min(1., (near - 1.3) / .8)))
            for kind, strips in ((2, 54), (1, 32), (0, RINGS)):
                kit.set_uniforms(self.body, kind=kind)
                self.flesh.render(gl.TRIANGLE_STRIP, vertices=2 * (ROUND + 1), instances=strips)
        kit.set_frame(self.dust, frame, swarm=False, **shared)
        self.motes.render(gl.POINTS, vertices=SNOW)
        ctx.disable(gl.BLEND | gl.PROGRAM_POINT_SIZE)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return AureliaDrift(ctx, folder)
