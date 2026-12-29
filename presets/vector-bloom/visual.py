"""A great lotus breathes on a black pond at night, its veins lit by the music."""

import math

import moderngl as gl
import numpy as np

import kit

PETALS, ADRIFT, STAMENS = 64, 70, 130
WATER = -.13
LIGHT = np.array([-.5, 1., -.62]) / np.linalg.norm([-.5, 1., -.62])

COMMON = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
uniform vec3 eye;
uniform float s_, wide_, adrift, inner, count_;
uniform sampler3D fog;
uniform sampler2DShadow shade;
uniform mat4 lamp;
const float WATER = -.13;
const vec3 KEY = normalize(vec3(-.5,1.,-.62));
vec3 dye(float h) { return palette(h+knobs.z-.5); }
float puff(vec3 p) { return texture(fog,p/16.).r; }
vec3 rose() { return mix(vec3(.95,.13,.4),dye(.93),.45); }
float shadow(vec3 p, vec3 n) { vec4 q = lamp*vec4(p+n*.012,1.); vec3 u = q.xyz*.5+.5; if (max(abs(q.x),abs(q.y)) > .98) return 1.; float s = 0.; for (int i=0;i<5;i++) { float a = float(i)*2.4; s += texture(shade,vec3(u.xy+vec2(cos(a),sin(a))*sqrt(float(i))*.0016,u.z-.0022)); } return s*.2; }
// Night beyond the pond: soft lanterns out of focus between dark trees.
vec3 night(vec3 d) { vec3 c = mix(vec3(.07,.12,.17),vec3(.1,.17,.3),smoothstep(-.05,.6,d.y)); float a = atan(d.x,d.z); c *= .45+.55*smoothstep(.1,.42,d.y+.22*puff(vec3(a*5.,1.,2.))); for (int k=0;k<2;k++) { float f = float(k), g = 13.+9.*f; vec2 q = vec2(a*g/TAU*2.,d.y*g*.32+f*.4), i = floor(q); if (i.y < 0. || i.y > 1.) continue; float h = hash(i.x+i.y*57.+f*13.); vec2 o = fract(q)-.5-.24*vec2(hash(h*9.)-.5,hash(h*17.)-.5); float r = length(o), w = .08+.12*hash(h*31.); if (h > .52) c += mix(vec3(1.,.55,.2),dye(.1+.5*h),.2)*smoothstep(w,w*.82,r)*4.5*(.6+.4*smoothstep(w*.4,w,r))*(.6+1.8*tone(h*.9))*(1.-.3*f); } return c+vec3(.5,.65,1.)*pow(max(dot(d,KEY),0.),24.)*.5; }
"""
FLOWER = COMMON + """
in vec2 q;                  // across and along a petal
uniform mat4 vp;
uniform int kind;           // 0 petals, 1 loose petals, 2 stamens, 3 seed pod
out vec3 at, facing;
out vec2 leaf;
out float who;
float breadth(float v) { return pow(v+.012,.6)*pow(1.-v,.72)*2.35+.1*(1.-v); }
vec3 petal(float i, float u, float v) {
    float n = (i+.5)/64., h = hash(i*1.7), grow = smoothstep(0.,2.5,count_-i), a = i*2.39996+.25*(h-.5)+s_*.02, open_ = mix(.72,2.05,pow(n,.95))*wide_+.05*sin(s_*.45-n*4.)+.07*tone(n*.85)+.1*(h-.5), k = mix(.5,1.,n); float L = mix(.4,1.22,smoothstep(0.,.8,n))*(.92+.16*h)*grow, w = L*mix(.27,.3,n)*breadth(v), e = open_-k*v; vec2 r = vec2(cos(e)-cos(open_),sin(open_)-sin(e))/k*L; vec2 in_ = vec2(-cos(e),sin(e)); r += in_*(w*.55*u*u-.05*L*pow(v,5.)+.012*L*sin(v*9.+h*20.)*u); r += vec2(.13+.06*n,-.1*n); float x = w*u*(1.-.12*u*u); vec2 o = vec2(cos(a),sin(a)); return vec3(o.x*r.x-o.y*x,r.y,o.y*r.x+o.x*x);
}
vec3 loose(float i, float u, float v) {
    float h = hash(i*3.1), g = hash(i*5.7+1.), k = hash(i*7.9+2.); vec3 c = vec3((h-.5)*7.+.5*sin(s_*.5+i),mod(g*4.4-s_*(.12+.08*k),4.4)+WATER-.2,(k-.5)*7.+.5*cos(s_*.41+i*2.)); float size = .3*(.7+.6*h)*smoothstep(1.3,2.2,distance(c,eye))*smoothstep(0.,.3,adrift-g*.6), w = breadth(v)*.3, b = 1.1*v; vec3 p = vec3(w*u,sin(b)*.75-.35,(1.-cos(b))*.75+w*u*u*.6)*size; float a = s_*(.5+.5*h)+i, e = s_*(.35+.4*g)+i*2.; p.yz = rot(a)*p.yz; p.xz = rot(e)*p.xz; return c+p;
}
vec3 pod(float u, float v) { float a = u*TAU*.5, r = v < .7 ? mix(.05,.15,v/.7) : .15*(1.-v)/.3, y = v < .7 ? v*.36 : .252+.012*sin((v-.7)/.3*1.57); return vec3(cos(a)*r,y,sin(a)*r); }
vec3 where(float i, float u, float v) { return kind == 0 ? petal(i,u,v) : kind == 1 ? loose(i,u,v) : pod(u,v); }
void main() {
    float i = float(gl_InstanceID); vec3 p; who = i; leaf = q;
    if (kind == 2) { float a = i*2.39996, h = hash(i), v = q.y, t = pow(v,1.4)*(.13+.14*h)*(.7+.5*wide_); vec3 o = vec3(cos(a),0.,sin(a)); p = o*(.11+t)+vec3(0.,.04+.34*v*(.8+.3*h)-.06*v*v,0.); vec3 side = normalize(cross(vec3(0.,1.,0.)+o*.4,eye-p)); float w = v > .74 ? .013*sqrt(max(1.-pow((v-.87)/.13,2.),0.))+.002 : .0035; p += side*q.x*w; facing = normalize(eye-p+side*q.x*2.); }
    else { p = where(i,q.x,q.y); float e = .012, v = min(q.y,.985); vec3 a = where(i,q.x+e,v)-where(i,q.x-e,v), b = where(i,q.x,v+e)-where(i,q.x,v-e); facing = normalize(cross(a,b)+1e-7); }
    at = p; gl_Position = vp*vec4(p,1.);
}
"""
PETAL = COMMON + """
in vec3 at, facing;
in vec2 leaf;
in float who;
uniform int kind;
out vec4 color;
void main() {
    if (at.y < WATER) discard;
    vec3 v = normalize(eye-at), n = normalize(facing), c; float u = leaf.x, t = leaf.y, out_ = length(at.xz); vec3 warm = vec3(1.,.62,.28);
    vec3 moon = vec3(.72,.85,1.15)*2.7, fill = normalize(vec3(.75,.5,.8));
    if (kind == 2) { float tip = smoothstep(.72,.76,t); c = mix(vec3(.95,.8,.45),vec3(1.,.66,.12),tip)*(.22+.5*max(dot(n,KEY),0.)*shadow(at,n)+(.3+1.2*tone(.1+.5*hash(who)))*(.35+knobs.w)*mix(.35,1.,tip)*(.5+1.6*inner)); }
    else if (kind == 3) { vec2 s = at.xz*17.; vec2 g = fract(s)-.5; float seed_ = smoothstep(.36,.26,length(g))*step(.7,t); c = mix(vec3(.45,.55,.12),vec3(.85,.7,.2),seed_)*(.2+max(dot(n,KEY),0.)*shadow(at,n)*1.6)+warm*.2*(.4+inner*2.)*(.4+knobs.w); }
    else {
        float side = dot(n,v) < 0. ? -1. : 1.; n *= side; float h = hash(who*2.3), key = dot(n,KEY), sh = shadow(at,n), face = max(dot(n,v),0.);
        // Veins run from the base, spread with the petal and fork toward its edge.
        float x = u*(9.+4.*t), thin = fwidth(x), line_ = smoothstep(.13+thin,.02,abs(fract(x+.5)-.5))*smoothstep(1.1,.25,thin), y = u*21.+3.*sin(t*4.+u*2.), th2 = fwidth(y), fine = smoothstep(.2+th2,.0,abs(fract(y)-.5))*smoothstep(.9,.2,th2); float vein = line_*.8+fine*.35;
        float n1 = puff(vec3(u*3.,t*9.,who*1.3)); vec3 base = mix(vec3(.94,.86,.74),mix(vec3(1.,.62,.72),rose(),.3),smoothstep(.02,.5,t+.12*n1)); base = mix(base,rose()*.85,smoothstep(.55,1.2,t+.1*abs(u)+.1*n1)*.85); base = mix(base,vec3(.7,.8,.4),smoothstep(.16,.0,t)*.6); base *= .86+.22*n1; base = mix(base,base*base*vec3(.95,.8,.85),vein*.5);
        float deep = kind == 1 ? 1. : mix(.18,1.,smoothstep(.0,.75,t)*smoothstep(-.2,.35,at.y+out_*.45+.1));
        vec3 through = base*base*mix(vec3(1.),rose(),.25); c = base*moon*max(key,0.)*sh*.85; c += through*moon*max(-key*.8+.2,0.)*(.25+.75*sh)*.55*deep; c += base*vec3(1.,.66,.42)*max(dot(n,fill)*.6+.4,0.)*.34*deep; c += base*mix(vec3(.05,.07,.1),vec3(.12,.17,.27),n.y*.5+.5)*deep;
        c += vec3(.8,.9,1.)*pow(1.-face,4.)*.16*deep; c += moon*pow(max(dot(n,normalize(KEY+v)),0.),38.)*.13*sh;
        // The heart of the flower lights the petals around it from within.
        float hot = exp(-dot(at-vec3(0.,.3,0.),at-vec3(0.,.3,0.))*4.); if (kind == 0) c += mix(base,through,.5)*warm*hot*(.3+.9*mood.x+3.*inner)*(.35+1.1*knobs.w);
        float wave = tone(clamp(.06+.8*t,0.,1.)); c += mix(warm,mix(vec3(.5,.8,1.),dye(.6),.5),smoothstep(.1,.9,t))*vein*(.05+.7*wave+.9*inner*(.4+wave))*(.2+1.4*knobs.w)*(kind == 1 ? .5 : 1.)*(1.-.6*abs(u));
    }
    color = vec4(max(c,0.),1.);
}
"""
POND = COMMON + """
in vec2 uv;
uniform vec3 right, up, fwd;
uniform float zoom;
uniform sampler2D mirror;
out vec4 color;
float pads(vec2 p, out vec2 local, out float id) { float best = 1e3; for (int i=0;i<15;i++) { float f = float(i), a = f*2.39996+.5, r = 1.55+.31*f+.25*hash(f), s = .3+.34*hash(f*3.3); vec2 c = vec2(cos(a),sin(a))*r+.03*vec2(sin(s_*.2+f),cos(s_*.17+f)); vec2 q = rot(f*1.7+.05*sin(s_*.13+f))*(p-c)/s; float d = length(q)*(1.+.02*sin(atan(q.y,q.x)*5.+f)*.5); float notch = abs(atan(q.y,q.x)); d = max(d,1.06-notch*2.6*smoothstep(0.,.3,d)+.0); if (d < best) { best = d; local = q; id = f; } } return best; }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 d = normalize(fwd*zoom+q.x*right+q.y*up), c;
    if (d.y > -.004) c = night(d); else {
        vec3 p = eye+d*(WATER-eye.y)/d.y; vec2 w = p.xz; float r = length(w), far = distance(p,eye), id; vec2 l; float pad = pads(w,l,id), px = fwidth(pad); if (px > .3) px = .3;
        vec2 g = .0022*vec2(sin(w.x*5.1+w.y*2.3+s_*.7)+sin(w.x*2.9-w.y*6.1-s_*.6),sin(w.y*5.7-w.x*1.9+s_*.65)+sin(w.y*3.1+w.x*6.7-s_*.75))+w/max(r,.1)*(echo(r-.7,.8,4.)*.09+.012*sin(r*24.-s_*2.)*exp(-r*.9)); g *= 1./(1.+far*.12); vec3 n = normalize(vec3(g.x,1.,g.y)), m = reflect(d,n); m.y = abs(m.y); float f = .03+.97*pow(1.-max(dot(n,-d),0.),5.);
        vec4 z = texture(mirror,uv+vec2(dot(g,right.xz),-dot(g,normalize(fwd.xz)))*.55); vec3 sky = night(m); c = vec3(.002,.007,.009)+mix(sky,z.rgb/max(z.a,.01),z.a)*(f*1.1+.24); c += rose()*exp(-r*r*.7)*.012*(1.+mood.x+3.*inner)+vec3(1.,.6,.3)*exp(-r*r*1.6)*.05*inner;
        float leaf_ = smoothstep(1.+px,1.-px,pad); if (leaf_ > 0.) { float a = atan(l.y,l.x), rr = length(l), v = pow(abs(cos(a*9.)),60.)*smoothstep(0.,.15,rr)+.4*pow(abs(cos(a*18.+rr*2.)),40.)*smoothstep(.4,.8,rr), e = puff(vec3(l*3.,id)); vec2 o = l/max(rr,.05)*(smoothstep(.75,1.,rr)*-.5+.12*v)+(e-.5)*.3; vec3 nn = normalize(vec3(o.x,1.,o.y)); float sh = shadow(p+vec3(0.,.01,0.),nn); vec3 green = mix(vec3(.03,.1,.045),vec3(.07,.17,.06),e)*mix(1.,1.5,v); green = mix(green,vec3(.2,.07,.06),smoothstep(.86,1.,pad)*.7); vec3 b = green*(vec3(.72,.85,1.15)*2.*max(dot(nn,KEY),0.)*sh+vec3(.14,.17,.22)); b += night(reflect(d,nn))*.1+vec3(.72,.85,1.15)*pow(max(dot(nn,normalize(KEY-d)),0.),60.)*.35*sh; float bead = hash(floor(l.x*9.)+floor(l.y*9.)*31.+id), dr = length(fract(l*9.)-.5); if (bead > .82) b += (vec3(.6,.8,1.)*smoothstep(.1,.02,length(fract(l*9.)-.5+vec2(.06,.05)))*1.2+.03)*smoothstep(.22,.18,dr)*sh; c = mix(c,b,leaf_); }
        else c *= .35+.65*smoothstep(1.,1.12,pad);
        c = mix(c,vec3(.04,.075,.11),1.-exp(-max(far-5.,0.)*.12));
    }
    color = vec4(max(c,0.),1.);
}
"""
FINISH = """#version 330 core
in vec2 uv;
uniform sampler2D picture;
out vec4 color;
void main() { vec3 c = texture(picture,uv).rgb; c = c/(1.+.12*c); color = vec4(c*(1.-.5*dot(uv-.5,uv-.5)),1.); }
"""


class VectorBloom:
    def __init__(self, ctx, folder):
        self.ctx = ctx
        self.gl = kit.Resources(ctx)
        self.sized, self.size = kit.Resources(ctx), None
        self.key = self.pace = None
        self.s = self.age = self.open_ = self.adrift = self.inner = 0.
        self.count_, self.wide_ = 48., .85
        try:
            self.ears = kit.Listener(self.gl)
            self.fog = kit.noise_volume(self.gl)
            self.pond = self.gl.screen(POND)
            self.finish = self.gl.screen(FINISH)
            self.flower = self.gl.program(FLOWER, PETAL)
            self.caster = self.gl.program(FLOWER, "#version 330 core\nvoid main() {}\n")
            u, v = np.meshgrid(np.linspace(-1., 1., 13), np.linspace(0., 1., 25))
            grid = self.gl.keep(ctx.buffer(np.column_stack((u.ravel(), v.ravel())).astype("f4").tobytes()))
            at = (np.arange(24)[:, None] * 13 + np.arange(12)).ravel()
            index = self.gl.keep(ctx.buffer(np.column_stack((at, at + 1, at + 13, at + 1, at + 14, at + 13)).astype("i4").tobytes()))
            self.mesh, self.cast = (self.gl.keep(ctx.vertex_array(p, [(grid, "2f", "q")], index)) for p in (self.flower, self.caster))
            self.shade = self.gl.keep(ctx.depth_texture((1536, 1536)))
            self.shade.compare_func = "<="
            self.dark = self.gl.keep(ctx.framebuffer(depth_attachment=self.shade))
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.age = frame.seed, frame.seed * 200., frame.seed * 90.
        step = self.ears.hear(frame)
        self.open_ = kit.approach(self.open_, frame.powers[0], step, 2.2)
        self.adrift = kit.approach(self.adrift, frame.powers[1], step, 2.)
        self.inner = kit.approach(self.inner, frame.powers[2], step, 1.6)
        self.count_ = kit.approach(self.count_, 32. + 32. * frame.knobs[0], step, 1.2)
        self.wide_ = kit.approach(self.wide_, .6 + .5 * frame.knobs[1], step, 1.2)
        self.s += step
        self.age += step

    def camera(self):
        s = self.age
        a = s * .045
        far = 3.15 + .25 * math.sin(s * .037)
        eye = np.array([far * math.sin(a), 1.6 + .4 * math.sin(s * .041), far * math.cos(a)])
        return kit.view_basis(eye, (0., .38, 0.), (.02 * math.sin(s * .039), 1., 0.))

    def resize(self, size):
        """Smooth edges need four samples per pixel; the reflection is softer and half as large."""
        self.size = size
        self.sized.release()
        keep, half = self.sized.keep, (max(1, size[0] // 2), max(1, size[1] // 2))
        self.fine = keep(self.ctx.framebuffer([keep(self.ctx.renderbuffer(size, 4, samples=4, dtype="f2"))],
                                              keep(self.ctx.depth_renderbuffer(size, samples=4))))
        self.flat = self.sized.surface(size)
        self.mirror = keep(self.ctx.framebuffer([keep(self.ctx.texture(half, 4, dtype="f2"))],
                                                keep(self.ctx.depth_renderbuffer(half))))

    def bouquet(self, mesh, program, loose=True):
        for kind, count in ((0, PETALS), (3, 1), (2, STAMENS), (1, ADRIFT)):
            if kind == 1 and (not loose or self.adrift < .004):
                continue
            kit.set_uniforms(program, kind=kind)
            mesh.render(gl.TRIANGLES, instances=count)

    def draw(self, frame, target, history, audio):
        ctx, (width, height) = self.ctx, frame.size
        self._travel(frame)
        if self.size != tuple(frame.size):
            self.resize(tuple(frame.size))
        eye, right, up, fwd = self.camera()
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(2)
        lens = 42.
        project = kit.perspective(lens, width / height, .1, 40.)
        view = kit.look_at(eye, eye + fwd, up)
        flip = np.diag([1., -1., 1., 1.])
        flip[1, 3] = 2. * WATER
        box = np.diag([1 / 2.6, 1 / 2.6, -1 / 6., 1.])
        lamp = box @ kit.look_at(LIGHT * 5., (0., 0., 0.))
        lamp[2, 3] = -5. / 6.
        lamp[2, :3] = -kit.look_at(LIGHT * 5., (0., 0., 0.))[2, :3] / 6.
        lamp[2, 3] = 0.
        shared = dict(heard, eye=tuple(eye), fog=2, shade=3, lamp=lamp, s_=self.s, count_=self.count_, adrift=self.adrift,
                      inner=self.inner, wide_=self.wide_ + (1.22 - self.wide_) * self.open_)
        # The moon's view first, for the shadows.
        ctx.enable(gl.DEPTH_TEST)
        self.dark.use()
        self.dark.clear()
        kit.set_frame(self.caster, frame, vp=lamp, **shared)
        self.bouquet(self.cast, self.caster)
        self.shade.use(3)
        kit.set_frame(self.flower, frame, vp=project @ view @ flip, **shared)
        self.mirror.use()
        self.mirror.clear()
        self.bouquet(self.mesh, self.flower)
        ctx.disable(gl.DEPTH_TEST)
        self.fine.use()
        self.fine.clear()
        self.mirror.color_attachments[0].use(4)
        kit.set_frame(self.pond.program, frame, right=tuple(right), up=tuple(up), fwd=tuple(fwd), mirror=4,
                      zoom=1. / math.tan(math.radians(lens / 2)), **shared)
        self.pond.render(vertices=3)
        ctx.enable(gl.DEPTH_TEST)
        self.flower["vp"].write(kit.gl_matrix(project @ view))
        self.bouquet(self.mesh, self.flower)
        ctx.disable(gl.DEPTH_TEST)
        ctx.copy_framebuffer(self.flat, self.fine)
        target.use()
        self.flat.color_attachments[0].use(4)
        kit.set_uniforms(self.finish.program, picture=4)
        self.finish.render(vertices=3)

    def release(self):
        self.sized.release()
        self.gl.release()


def create(ctx, folder):
    return VectorBloom(ctx, folder)
