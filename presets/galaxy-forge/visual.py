"""A spiral galaxy: 180,000 stars in a glowing disc of gas, crossed by lanes of dark dust."""

import math

import moderngl as gl
import numpy as np

import kit

STARS = 180_000

VERTEX = kit.FRAME_GLSL + """
uniform mat4 vp;
uniform vec3 eye;
uniform float spin, companion;
out vec3 tint;
uint mixer(uint v) { v = v*747796405u+2891336453u; v = ((v>>((v>>28u)+4u))^v)*277803737u; return (v>>22u)^v; }
float draw(uint id, uint lane) { return float(mixer(id*9u+lane+mixer(uint(seed*65535.))))*2.3283064e-10; }
void main() {
    float id = float(gl_VertexID);
    uint u = uint(id);
    vec4 r = vec4(draw(u,0u),draw(u,1u),draw(u,2u),draw(u,3u));
    float pick = draw(u,4u);
    // The second galaxy uses a third of the stars, and arrives with the collision.
    bool other = mod(id,3.) < .5;
    float radius = .12+2.6*pow(r.x,.62);
    float arms = 2.+floor(knobs.y*3.99)+floor(seed*1.99);
    float bulge = step(.8,pick);
    float arm = floor(r.y*arms)/arms*TAU;
    float scatter = (r.z-.5)*(r.w-.5)*2.1;
    float a = arm+log(radius+.12)*2.5+scatter;
    a -= spin*.22;      // the arms are a wave that turns as one
    float band = spectrum(clamp(radius/2.7,0.,1.)*.85);
    float collapse = powers.z;
    float r2 = mix(radius,.05+radius*.09,collapse*collapse);
    a += collapse*3.5/(r2+.25);
    float thick = .035+.16*exp(-radius*3.);
    vec3 p = vec3(cos(a)*r2,0.,sin(a)*r2);
    float lift = (draw(u,5u)+draw(u,6u)-1.);
    p.y = lift*thick*(1.-.7*collapse)*2.;
    p.y += .07*sin(radius*4.-time*1.6)*(.3+drums.w)*smoothstep(.3,1.5,radius);
    p.y += band*.16*sin(a*3.+id)*(1.-collapse);
    if (bulge > .5) {
        float w = r.x*TAU, v = r.z*2.-1.;
        float ball = .36*pow(r.y,1.7)*(1.-.8*collapse);
        p = ball*vec3(sqrt(1.-v*v)*cos(w-spin*.88),v*.75,sqrt(1.-v*v)*sin(w-spin*.88));
        radius = .1;
    }
    // Jets erupt from the poles while matter falls in.
    if (collapse > .01 && fract(id*.1237) < .16) {
        float go = fract(r.y+time*.55), sgn = r.x < .5 ? -1. : 1.;
        float w = .02+.16*go;
        vec3 jet = vec3(cos(id+go*17.)*w*r.z,sgn*go*2.9,sin(id+go*17.)*w*r.z);
        p = mix(p,jet,smoothstep(.15,.7,collapse));
    }
    float blast = 0.;
    if (powers.x > 0.) {
        float front = power_age.x*1.35;
        float d = length(p);
        blast = exp(-pow((d-front)*3.4,2.))*powers.x;
        p += normalize(p+1e-4)*blast*.32;
        p.y += blast*.24*sign(lift);
    }
    vec3 warm = vec3(1.,.72,.42), blue = mix(palette(.6+knobs.z-.5),vec3(.45,.65,1.),.45);
    vec3 pink = palette(.93+knobs.z-.5);
    tint = mix(warm,blue,smoothstep(.1,1.5,radius+.6*(r.w-.5)));
    tint = mix(tint,pink,step(.86,pick)*(1.-bulge)*.8);
    if (other) {
        // Smaller, tilted and on a fly-by orbit. Tides stretch both discs.
        float s = companion;
        p.xz = rot(1.1)*p.xz*.55; p.y *= .7;
        p.yz = rot(1.05)*p.yz;
        vec3 c = vec3(mix(5.,-.2,s)*cos(.6+s*3.4),mix(1.9,.15,s),mix(5.,-.2,s)*sin(.6+s*3.4));
        p += c+normalize(vec3(.6,.1,.4))*sin(radius*2.)*s*(1.-s);
        tint = mix(tint,palette(.12+knobs.z-.5),.55);
    } else p += normalize(vec3(p.z,.4*p.x,-p.x)+1e-4)*companion*radius*radius*.13*sin(a+time*.3);
    float twinkle = .75+.25*sin(time*(1.+3.*r.y)+id)+drums.z*step(.75,r.w);
    float power = pow(draw(u,7u),12.)*7.+.35;
    gl_Position = vp*vec4(p,1.);
    float dist = max(distance(eye,p),.08);
    float size = resolution.y*.003*(.4+.6*power)/dist;
    // Below one pixel, dim the star instead of letting it flicker.
    tint *= .75*power*twinkle*(.62+1.1*band+blast*5.+.1*bulge)*(1.-.55*bulge)*min(1.,size*size)*(.3+1.4*knobs.w)*(1.-.8*collapse);
    gl_PointSize = clamp(size,1.,resolution.y*.012);
    if (other) tint *= smoothstep(.02,.2,companion);
}
"""
FRAGMENT = """#version 330 core
in vec3 tint;
out vec4 color;
void main() {
    vec2 v = gl_PointCoord*2.-1.;
    float d = dot(v,v);
    if (d > 1.) discard;
    color = vec4(tint*1.4*exp(-d*3.6),1.);
}
"""
GAS = kit.FRAME_GLSL + """
in vec2 uv;
uniform mat3 basis;
uniform vec3 eye;
uniform float spin;
uniform sampler3D fog;
out vec4 color;
float puff(vec3 p) { return texture(fog,p/16.).r; }
float cloud(vec3 p) { return puff(p)*.53+puff(p*2.03+3.1)*.27+puff(p*4.11+7.7)*.13+puff(p*8.3+1.3)*.07; }
// The disc: light gathered through its thickness, with dust that hides what lies behind it.
vec4 disc(vec3 o, vec3 d) {
    float fall = powers.z, still = (1.-fall)*(1.-fall), arms = 2.+floor(knobs.y*3.99)+floor(seed*1.99), y = abs(d.y) < 1e-3 ? 1e-3 : d.y, a = (.27-o.y)/y, b = (-.27-o.y)/y, near = max(min(a,b),.05), far = min(max(a,b),9.), clear_ = 1.; vec3 sum = vec3(0.); if (far <= near || still < .01) return vec4(0.,0.,0.,1.);
    // Skip the empty space around the disc.
    float A = dot(d.xz,d.xz), B = dot(o.xz,d.xz), C = dot(o.xz,o.xz)-9.6, D = B*B-A*C; if (D < 0.) return vec4(0.,0.,0.,1.); near = max(near,(-B-sqrt(D))/A); far = min(far,(-B+sqrt(D))/A); if (far <= near) return vec4(0.,0.,0.,1.);
    float w = (far-near)/22., s = near+w*fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584))));
    vec3 warm = vec3(1.,.74,.46), blue = mix(palette(.6+knobs.z-.5),vec3(.42,.62,1.),.6), pink = mix(palette(.93+knobs.z-.5),vec3(1.,.28,.42),.5);
    for (int i=0;i<22;i++) {
        vec3 p = o+d*s; s += w; float r = length(p.xz); if (r > 3.1) continue; float turn = spin*.22; vec3 q = vec3(rot(turn)*p.xz,p.y).xzy; float th = atan(p.z,p.x)-log(r+.12)*2.5+turn, n = puff(q*2.6)*.65+puff(q*5.7+3.)*.35, m = puff(q*vec3(9.,11.,9.)+3.)*.6+puff(q*vec3(23.,25.,23.))*.4, wave = th*arms+2.6*(n-.5), arm = pow(.5+.5*cos(wave),2.6), lane = pow(.5+.5*cos(wave+1.05),5.);
        float thick = .05+.17*exp(-r*2.6), slab = exp(-abs(p.y)/thick), edge = smoothstep(3.05,1.6,r), band = spectrum(clamp(r/2.7,0.,1.)*.85);
        float core = exp(-dot(p*vec3(1.,1.5,1.),p*vec3(1.,1.5,1.))*9.), old = exp(-r*1.5)*slab, young = arm*edge*slab*smoothstep(.36,.68,n)*(.4+1.5*m*m), nursery = arm*edge*exp(-abs(p.y)/.03)*smoothstep(.61,.72,m)*smoothstep(.35,.7,r);
        vec3 glow = warm*(core*2.2+old*2.6*(.6+.8*n))+blue*young*(7.+8.*band)+mix(blue,warm,.45)*slab*edge*(.25+.8*n*n)+pink*nursery*(9.+10.*band);
        float dust = (lane*1.4+.35)*smoothstep(.2,.55,r)*edge*exp(-abs(p.y)/.035)*smoothstep(.46,.68,m*.6+n*.4+.03); sum += clear_*glow*w*(1.-.6*dust); clear_ *= exp(-vec3(dust*w*17.)).x;
    }
    return vec4(sum*still*(.45+.9*knobs.w),mix(1.,clear_,still));
}
void main() {
    vec2 p = (uv-.5)*vec2(resolution.x/resolution.y,1.);
    color = disc(eye,normalize(basis*vec3(p*1.063,-1.)));
}
"""
SKY = kit.FRAME_GLSL + """
in vec2 uv;
uniform mat3 basis;
uniform vec3 hole;
uniform sampler2D gas;
out vec4 color;
float h2(vec2 p) { vec3 q=fract(p.xyx*vec3(.1031,.103,.0973)); q+=dot(q,q.yzx+31.32); return fract((q.x+q.y)*q.z); }
void main() {
    vec2 p = (uv-.5)*vec2(resolution.x/resolution.y,1.);
    vec3 d = normalize(basis*vec3(p*1.063,-1.));
    vec3 c = vec3(.003,.004,.011)+palette(.68+knobs.z-.5)*.012*(1.+sin(d.x*3.+d.y*5.));
    vec2 s = vec2(atan(d.z,d.x),asin(d.y))*70.;
    float id = h2(floor(s));
    vec2 f = fract(s)-.5;
    c += smoothstep(.96,1.,id)*exp(-dot(f,f)*50.)*vec3(.7,.8,1.)*.6;
    float r = length((uv-hole.xy)*vec2(resolution.x/resolution.y,1.));
    c += vec3(1.,.72,.42)*(.0035/(r*r+.012))*(.6+.8*drums.x)*(.35+1.65*powers.z);
    vec4 g = texture(gas,uv); c = c*g.a+g.rgb;
    if (powers.x > 0.) {
        c += vec3(.8,.9,1.)*powers.x*exp(-power_age.x*2.2)*(gentle ? .1 : .5)/(1.+r*r*26.);
        c += vec3(1.,.5,.75)*exp(-abs(r-power_age.x*hole.z)*24.)*.12*powers.x;
    }
    color = vec4(c,1.);
}
"""


class Galaxy:
    def __init__(self, ctx, folder):
        self.ctx = ctx
        self.gl = kit.Resources(ctx)
        self.spin = self.orbit = None
        self.companion = 0.
        self.last = self.cloud = None
        try:
            self.sky = self.gl.screen(SKY)
            self.gas = self.gl.screen(GAS)
            self.program = self.gl.program(VERTEX, FRAGMENT)
            self.fog = kit.noise_volume(self.gl)
            self.points = self.gl.keep(ctx.vertex_array(self.program, []))
        except BaseException:
            self.release()
            raise

    def draw(self, frame, target, history, audio):
        if self.orbit is None:
            self.spin, self.orbit, self.last = frame.seed * 40, frame.seed * math.tau, frame.time
        step = max(0., min(.2, frame.time - self.last))
        self.last = frame.time
        self.spin += step * (.55 + .5 * frame.sub + 5. * frame.powers[2])
        self.orbit += step * (.03 + .16 * frame.knobs[0])
        self.companion += (frame.powers[1] - self.companion) * (1 - math.exp(-step * .9))
        width, height = frame.size
        tilt = .42 + .24 * math.sin(frame.time * .07 + frame.seed * 9)
        reach = 3.35 + .45 * math.sin(frame.time * .053) + .7 * frame.powers[0] - .5 * frame.powers[2]
        eye = reach * np.array([math.cos(self.orbit) * math.cos(tilt), math.sin(tilt), math.sin(self.orbit) * math.cos(tilt)])
        up = (0., 1., .12)
        view = kit.look_at(eye, (0., 0., 0.), up)
        vp = kit.perspective(56, width / height, .05, 60.) @ view
        audio.use(0)
        # The gas is soft, so it is drawn small. The stars stay sharp at full size.
        small = max(1, round(width * .42)), max(1, round(height * .42))
        if self.cloud is None or self.cloud.size != small:
            self._drop_cloud()
            texture = self.ctx.texture(small, 4, dtype="f2")
            texture.repeat_x = texture.repeat_y = False
            self.cloud = self.ctx.framebuffer([texture])
        program = self.gas.program
        self.fog.use(3)
        self.cloud.use()
        kit.set_frame(program, frame, eye=tuple(eye), spin=math.fmod(self.spin, math.tau / .22), fog=3)
        program["basis"].write(view[:3, :3].astype("f4").tobytes())
        self.gas.render(vertices=3)
        target.use()
        self.cloud.color_attachments[0].use(3)
        program = self.sky.program
        kit.set_frame(program, frame, hole=(.5, .5, 1.35 / reach), gas=3)
        program["basis"].write(view[:3, :3].astype("f4").tobytes())
        self.sky.render(vertices=3)
        self.ctx.enable(gl.BLEND | gl.PROGRAM_POINT_SIZE)
        self.ctx.blend_func = gl.ONE, gl.ONE
        kit.set_frame(self.program, frame, vp=vp, eye=tuple(eye), spin=math.fmod(self.spin, math.tau / .22),
                      companion=self.companion)
        self.points.render(gl.POINTS, vertices=STARS)
        self.ctx.disable(gl.BLEND | gl.PROGRAM_POINT_SIZE)

    def _drop_cloud(self):
        if self.cloud is not None:
            self.cloud.color_attachments[0].release()
            self.cloud.release()
            self.cloud = None

    def release(self):
        self._drop_cloud()
        self.gl.release()


def create(ctx, folder):
    return Galaxy(ctx, folder)
