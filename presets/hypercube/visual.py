"""A tesseract of neon tubes and brass joints turns through four dimensions in a dark concrete hall."""

import math

import numpy as np

import kit

SCENE = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
uniform float bound;
uniform sampler3D fog;
uniform sampler2D history;
uniform float s_, run_, volts, film, trail, keep_;
uniform vec4 heads[48], tails[48];  // ends of each part and the radius there, far ones first
uniform float part[48];             // which edge it is, or -1 for a joint
uniform vec3 pane[96];              // four corners for each of the 24 faces
out vec4 color;
const float FLOOR = -1.75, WALL = 7.;
float puff(vec3 p) { return texture(fog,p/16.).r; }
// Edges along one of the four axes share a gas, and every tube sings its own band.
vec3 gas(float i) { float a = floor(i/8.); return mix(palette(seed*.3+knobs.z-.5+vec4(.02,.55,.82,.13)[int(a)]),vec3(1.,.72,.5),.12); }
float level(float i) { return .32+1.25*tone(fract(i*.618)*.85)+1.5*volts; }
"""
LIGHTS = SCENE + """
uniform bool level_;
// Light that the whole sculpture throws on a point.
vec3 lit(vec3 p, vec3 n) { vec3 c = vec3(0.); for (int i=0;i<48;i++) { if (part[i] < 0.) continue; vec3 a = heads[i].xyz, b = tails[i].xyz-a; float h = clamp(dot(p-a,b)/dot(b,b),.12,.88); vec3 l = a+b*h-p; float d = dot(l,l); c += gas(part[i])*level(part[i])*max(dot(n,l),0.)/sqrt(d)*length(b)/(d+.12); } return c*.045; }
void main() {
    if (level_) color = vec4(lit(vec3((uv.x*2.-1.)*WALL,FLOOR,(uv.y*2.-1.)*WALL),vec3(0.,1.,0.)),1.);
    else { float a = (uv.x-.5)*TAU; vec3 w = vec3(cos(a),0.,sin(a)); color = vec4(lit(w*WALL+vec3(0.,FLOOR+uv.y*6.5,0.),-w),1.); }
}
"""
FRAGMENT = SCENE + """
uniform vec3 eye, right, up, fwd;
uniform sampler2D ground, wall_;    // how much light reaches the floor and the wall
vec3 onFloor(vec2 p) { return texture(ground,p/WALL*.5+.5).rgb; }
vec3 onWall(vec3 p) { return texture(wall_,vec2(atan(p.z,p.x)/TAU+.5,(p.y-FLOOR)/6.5)).rgb; }
vec3 concrete(vec3 q, float tall) { float n = puff(q*1.7)*.6+puff(q*6.1)*.4, pore = smoothstep(.74,.84,puff(q*37.)); vec2 g = abs(fract(q.xy*vec2(.42,tall))-.5); float seam = smoothstep(.492,.499,max(g.x,g.y)); vec2 tie = abs(abs(fract(q.xy*vec2(.42,tall))-.5)-vec2(.3,.3))/vec2(.42,tall); float hole = smoothstep(.05,.035,length(tie)); return vec3(.4,.39,.38)*(.45+.9*n)*(1.-.55*seam)*(1.-.3*pore)*(1.-.75*hole); }
vec3 room(vec3 o, vec3 d) { float A = dot(d.xz,d.xz), B = dot(o.xz,d.xz), t = (-B+sqrt(max(B*B-A*(dot(o.xz,o.xz)-WALL*WALL),0.)))/max(A,1e-4); vec3 p = o+d*t, n = -normalize(vec3(p.x,0.,p.z)); float y = p.y; vec3 c = concrete(vec3(atan(p.z,p.x)*WALL,y+.6,2.),.48)*(onWall(p)*20.+vec3(.035,.042,.06)*(.4+.6*smoothstep(-2.,3.6,y))); float slot = smoothstep(.09,.05,abs(y-3.6)); return c+vec3(.5,.66,.9)*(slot*.8+.03*exp(-abs(y-3.6)*1.2)); }
// A cheap room for small reflections.
vec3 glint(vec3 d) { vec3 c = vec3(.035,.04,.05)*(1.+d.y); c += vec3(.55,.72,1.)*smoothstep(.1,.02,abs(d.y-.48))*1.4; c += gas(4.)*smoothstep(.0,-.8,d.y)*.12; c += vec3(1.,.8,.6)*pow(max(dot(d,normalize(vec3(.5,.6,.6))),0.),40.)*2.5; return c; }
vec3 soap(float x, float thick) { vec3 k = vec3(1.,1.22,1.5)*thick*(.55+.45*x)*TAU; return .5-.5*cos(k); }
// Everything the ray meets, laid over what is behind it from far to near.
vec3 sculpture(vec3 o, vec3 d, vec3 c, float soft, bool near) {
    float reach = dot(o,d); if (dot(o,o)-reach*reach > bound*bound) return c;
    if (film > .004) for (int f=0;f<24;f++) { vec3 a = pane[f*4], n = normalize(cross(pane[f*4+1]-a,pane[f*4+3]-a)); float k = dot(n,d), t = dot(a-o,n)/(abs(k) < 1e-4 ? 1e-4 : k); if (t < 0.) continue; vec3 p = o+d*t; float in_ = 1.; for (int e=0;e<4;e++) { vec3 q = pane[f*4+e], r = pane[f*4+(e+1)%4]-q; in_ = min(in_,dot(cross(r,p-q),n)/length(r)); } if (in_ <= 0.) continue; float face = abs(k), w = puff(p*1.6+vec3(0.,s_*.09,float(f)))*1.5+puff(p*4.3+vec3(s_*.05,0.,float(f)))*.45, F = .07+.93*pow(1.-face,3.); vec3 s = mix(vec3(.6),soap(face,.75+w*.75+p.y*.22),.75); vec3 r = reflect(d,k > 0. ? -n : n); c = c*(1.-.12*film)+film*s*F*smoothstep(0.,.02,in_)*(glint(r)*2.2+.16+.3*mood.x); }
    for (int i=0;i<48;i++) {
        vec3 a = heads[i].xyz, b = tails[i].xyz-a, q = o-a; float bb = dot(b,b), bd = dot(b,d), qd = dot(q,d), bq = dot(b,q), id = part[i], h = id < 0. ? 0. : clamp((bq-qd*bd)/max(bb-bd*bd,1e-5),0.,1.), t = h*bd-qd; if (t < .05) continue;
        vec3 e = q+d*t-b*h; float r = mix(heads[i].w,tails[i].w,h), dist = length(e), px = t*1.1/resolution.y+soft*t;
        if (id >= 0. && near) c += gas(id)*level(id)*r*.0032/(dist*dist+.006); // the air glows a little
        if (dist > r+px) continue;
        float x = min(dist/r,1.), z = sqrt(1.-x*x), cover = smoothstep(r+px,r-px,dist)*min(1.,r/px); vec3 axis = id < 0. ? vec3(0.) : b/sqrt(bb), v = normalize(d-axis*dot(d,axis)), n = normalize(e/r-v*z), g = glint(reflect(d,n)); float f = .04+.96*pow(1.-max(dot(n,-d),0.),5.);
        float len = sqrt(bb), end = min(h,1.-h)*len, cap = r*2.6; vec3 brass = vec3(.86,.6,.3)*(g*1.6+.05)+vec3(.86,.6,.3)*onFloor((a+b*h).xz)*(1.2-n.y)*2.*float(near);
        if (id < 0.) { c = mix(c,brass*(.6+.4*smoothstep(.0,.12,abs(n.y))),cover); continue; }
        float metal = smoothstep(cap+px,cap-px,end), ring_ = smoothstep(.2,.1,abs(end/cap-.72)); float core = sqrt(max(1.-pow(x/.66,2.),0.)), go = pow(.5+.5*cos(TAU*(h-run_+id*.37)),14.)*knobs.w; float hum = 1.+volts*.5*sin(h*len*60.-s_*9.+id); vec3 ink = gas(id);
        vec3 light = ink*core*level(id)*(1.5+2.6*go)*hum+vec3(1.,.93,.88)*pow(core,3.)*level(id)*(.5+1.3*go+volts); light *= smoothstep(cap*.8,cap*1.7,end)*.85+.15;
        vec3 glass = c*mix(.82,.3,core)*(1.-.45*smoothstep(.8,1.,x))+light+g*(f+.06)*1.3+ink*level(id)*.16*smoothstep(.7,.98,x); c = mix(c,mix(glass,brass*(1.-.5*ring_),metal),cover);
    }
    return c;
}
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*1.9+q.x*right+q.y*up), c; float t = rd.y < 0. ? (FLOOR-eye.y)/rd.y : 1e3; vec3 p = eye+rd*t;
    if (dot(p.xz,p.xz) < WALL*WALL) { // polished concrete floor
        vec3 body = concrete(vec3(p.x,p.z,5.),.42)*.6; float wet = puff(vec3(p.xz*.9,8.))*.6+puff(vec3(p.xz*3.1,9.))*.4, r = length(p.xz); vec3 n = normalize(vec3((wet-.5)*.018,1.,(puff(vec3(p.zx*1.1,4.))-.5)*.018)), m = reflect(rd,n); float f = .035+.965*pow(1.-max(-rd.y,0.),5.); vec3 mirror = sculpture(p,m,room(p,m),.012+.02*wet,false); c = body*(onFloor(p.xz)*10.+.02)+mirror*(f+.16)*(.75+.5*smoothstep(.65,.35,wet)); c += palette(.55+knobs.z-.5)*echo(r,1.5,2.2)*.02; }
    else c = room(eye,rd);
    c = sculpture(eye,rd,c,0.,true);
    c = c/(1.+.1*c); c *= 1.-.45*dot(uv-.5,uv-.5);
    if (trail > .004) c = max(c,texture(history,uv).rgb*keep_*smoothstep(0.,.35,trail)); // the shutter stays open
    color = vec4(max(c,0.),1.);
}
"""
VERTICES, EDGES = kit.hypercube(4)
EDGES = np.array(sorted(EDGES.tolist(), key=lambda e: (int(e[0] ^ e[1]).bit_length(), e[0])))
FACES = [(i, i | a, i | a | b, i | b) for a in (1, 2, 4, 8) for b in (1, 2, 4, 8) if a < b
         for i in range(16) if not i & (a | b)]


class Hyperwire:
    def __init__(self, ctx, folder):
        self.gl = kit.Resources(ctx)
        self.key = self.pace = None
        self.s = self.age = self.run_ = self.volts = self.film = self.trail = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.view = self.gl.screen(FRAGMENT)
            self.lights = self.gl.screen(LIGHTS)
            self.maps = [self.gl.surface((96, 96)), self.gl.surface((192, 48))]
            self.maps[1].color_attachments[0].repeat_x = True
            self.fog = kit.noise_volume(self.gl)
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.age = frame.seed, frame.seed * 200., frame.seed * 90.
        step = self.ears.hear(frame)
        pace = .1 + .32 * frame.knobs[0]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.volts = kit.approach(self.volts, frame.powers[0], step, .8)
        self.film = kit.approach(self.film, frame.powers[1], step, 1.5)
        self.trail = kit.approach(self.trail, frame.powers[2], step, .7)
        self.s += step * self.pace * (1. + 1.2 * self.trail)
        self.run_ += step * (.16 + .3 * self.volts)
        self.age += step

    def camera(self):
        s = self.age
        a = s * .05
        far = 4.75 + .35 * math.sin(s * .037)
        eye = np.array([far * math.sin(a), .35 + .7 * math.sin(s * .043), far * math.cos(a)])
        return kit.view_basis(eye, (0., -.12, 0.), (.02 * math.sin(s * .041), 1., 0.))

    def shape(self, eye, width):
        """Turn the tesseract in 4D, cast its shadow into 3D and list its parts from far to near."""
        s = self.s
        turned = VERTICES @ kit.rotation_nd(4, {(0, 3): s, (1, 2): s * .61, (1, 3): s * .43 + .37, (0, 2): s * .29}).T
        size = 1. / (3.1 - turned[:, 3])
        points, wide = turned[:, :3] * size[:, None] * 2.05, size * (.055 + .1 * width)
        a, b = EDGES.T
        heads = np.concatenate((np.column_stack((points[a], wide[a])), np.column_stack((points, wide * 1.75))))
        tails = np.concatenate((np.column_stack((points[b], wide[b])), np.column_stack((points, wide * 1.75))))
        part = np.concatenate((np.arange(32.), np.full(16, -1.)))
        far = np.linalg.norm((heads + tails)[:, :3] / 2 - eye, axis=1) - np.where(part < 0, wide.mean() * 2., 0.)
        order = np.argsort(-far)
        panes = np.array([[points[i] for i in face] for face in FACES])
        panes = panes[np.argsort(-np.linalg.norm(panes.mean(axis=1) - eye, axis=1))].reshape(-1, 3)
        return dict(bound=float(np.linalg.norm(points, axis=1).max()) + .22, heads=[tuple(x) for x in heads[order]], tails=[tuple(x) for x in tails[order]],
                    part=list(part[order]), pane=[tuple(x) for x in panes])

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        history.use(3)
        shape = dict(heard, volts=self.volts, **self.shape(eye, frame.knobs[1]))
        for image, floor in zip(self.maps, (True, False)):
            image.use()
            kit.set_frame(self.lights.program, frame, level_=floor, **shape)
            self.lights.render(vertices=3)
        target.use()
        for unit, image in enumerate(self.maps, 4):
            image.color_attachments[0].use(unit)
        kit.set_frame(self.view.program, frame, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), fog=2,
                      history=3, ground=4, wall_=5, s_=self.age, run_=self.run_, film=self.film, trail=self.trail,
                      keep_=0. if frame.gentle else .5 ** (self.ears.elapsed / .55), **shape)
        self.view.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return Hyperwire(ctx, folder)
