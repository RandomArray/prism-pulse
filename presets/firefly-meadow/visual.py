"""45,000 blades of grass under an enormous moon. Gusts and beats roll across the field."""

import math

import moderngl as gl
import numpy as np

import kit

BLADES, FLIES, FLOWERS = 45_000, 700, 1500

LAND = kit.FRAME_GLSL + """
uniform mat4 vp;
uniform vec3 eye;
uniform float drift;
float h2(vec2 p) { vec3 q=fract(p.xyx*vec3(.1031,.103,.0973)); q+=dot(q,q.yzx+31.32); return fract((q.x+q.y)*q.z); }
float noise(vec2 p) {
    vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
    return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+1.),f.x),f.y);
}
float hill(vec2 p) { return 1.5*noise(p*.11+seed*30.)+.45*noise(p*.29)-.9+.0022*dot(p.x-eye.x,p.x-eye.x); }
vec2 gust(vec2 p) {
    // Broad gusts with a visible front, plus a wave that leaves the center of the view on kicks.
    float w = noise(p*.16-vec2(time*.85,time*.3));
    w = smoothstep(.3,.85,w)*(.35+1.1*knobs.x)+.13*sin(time*2.3+p.x*1.3+p.y*.9);
    float r = distance(p,eye.xz+vec2(0.,-5.));
    float beat_ = sin(r*1.1-time*5.)*exp(-r*.13)*(.3*drums.x+.25*drums.w);
    float gale = powers.x*(.95+.5*sin(p.x*.8-time*8.+3.*noise(p*.4-time)));
    return vec2(.9,.35)*(w+gale)+vec2(.5,.8)*beat_+vec2(.2*gesture.x,0.);
}
vec3 sheet(int id, float near, float far, out float d, float lane) {
    // Points are fixed in the world. As the camera moves they wrap from behind it to the far edge.
    float n = float(id);
    float a = fract(n*.754877666+hash(n*.013+lane)*.02), b = fract(n*.569840291+hash(n*.017+lane)*.02);
    float span = far-near;
    float z = eye.z-near-span*fract(a+eye.z/span);
    float depth = eye.z-z;
    float x = (b-.5)*(depth*2.5+5.);
    vec2 p = vec2(eye.x+x,z);
    d = depth;
    return vec3(p.x,hill(p),p.y);
}
"""
GRASS = LAND + """
out vec3 tint;
void main() {
    float d;
    // Most blades grow close by, where they are big enough to matter.
    bool close = gl_InstanceID%3 > 0;
    vec3 root = sheet(gl_InstanceID,close ? .7 : 6.,close ? 9. : 38.,d,1.);
    float id = hash(float(gl_InstanceID)*.37);
    float t = float(gl_VertexID/2)/4., side = float(gl_VertexID%2)*2.-1.;
    float tall = (.36+.5*id*id)*(.6+.8*knobs.y)*(.75+.6*noise(root.xz*.5))*(close ? 1. : 1.35);
    vec2 push = gust(root.xz)*(.65+.5*id)+vec2(sin(id*90.),cos(id*70.))*.25;
    push = push/(1.+.55*length(push));
    vec3 p = root;
    p.xz += push*tall*t*t*.95;
    p.y += tall*t*(1.-.3*dot(push,push)*t);
    float width = (.011+.009*id)*(1.-t*t)*(1.+max(d-3.,0.)*.16);
    float face = id*6.28;
    p.x += side*width*(.55+.45*abs(cos(face)));
    p.z += side*width*sin(face)*.5;
    gl_Position = vp*vec4(p,1.);
    vec3 green = mix(palette(.36+knobs.z-.5),vec3(.18,.52,.4),.55);
    float band = spectrum(fract(root.x*.03+root.z*.021+id*.06)*.8);
    float sheen = clamp(length(push)*.9,0.,1.)*t;
    float moon = .25+1.5*knobs.w;
    tint = green*(.035+.27*t*t)*moon;
    tint += vec3(.55,.75,1.)*sheen*sheen*.42*moon;
    tint += palette(.45+knobs.z-.5+.2*id)*pow(t,3.)*band*.4;
    tint += vec3(.55,.75,1.)*pow(t,6.)*.2*moon;
    tint += vec3(1.,.78,.3)*powers.y*.09*t*(.5+.5*sin(time*2.+root.x*1.3));
    tint = mix(tint,vec3(.05,.085,.15)*(.6+.5*moon),1.-exp(-d*d*.0013));
}
"""
FLAT = """#version 330 core
in vec3 tint;
out vec4 color;
void main() { color = vec4(tint,1.); }
"""
SOIL = LAND + """
out vec3 tint;
void main() {
    int i = gl_VertexID/6, k = gl_VertexID%6;
    vec2 g = vec2(i%40,i/40)+vec2(k==1||k==2||k==4,k==2||k==4||k==5);
    float depth = -1.+pow(g.y/40.,1.7)*62.;
    vec2 p = vec2(eye.x+(g.x/40.-.5)*(depth*3.+9.),eye.z-depth);
    gl_Position = vp*vec4(p.x,hill(p)-.02,p.y,1.);
    float moon = .25+1.5*knobs.w;
    tint = mix(palette(.36+knobs.z-.5)*.016,vec3(.05,.085,.15)*(.6+.5*moon),1.-exp(-depth*depth*.0013));
}
"""
LIGHTS = LAND + """
uniform bool flower;
out vec3 tint;
out float petals;
void main() {
    float d, n = float(gl_VertexID), id = hash(n*.41+2.);
    vec3 p = sheet(gl_VertexID+9000,1.3,flower ? 20. : 17.,d,flower ? 5. : 9.);
    float size;
    if (flower) {
        vec2 push = gust(p.xz);
        push /= 1.+.55*length(push);
        float open = smoothstep(id*.6,id*.6+.4,powers.z);
        p.y += (.45+.42*id)*(.6+.8*knobs.y);
        p.xz += push*.3;
        float band = spectrum(fract(id*7.)*.8);
        float awake = step(.74,id)*.55;
        size = .06*(awake+open*1.6)*(1.+.5*band);
        tint = mix(palette(knobs.z+.35+fract(id*13.)*.45),vec3(1.),.12)*(.35+.9*band+.7*open)*(.4+knobs.w);
        petals = 5.+floor(fract(id*31.)*3.);
    } else {
        // Each firefly flashes on its own rhythm. The swarm pulls them in and syncs them to the beat.
        float a = time*(.35+.5*id)+n;
        p += vec3(sin(a*1.3+n)*.7,.55+.5*id+.3*sin(a*1.9),cos(a+n*2.)*.7);
        vec3 heart = vec3(eye.x+.9*sin(time*.5),hill(eye.xz+vec2(0.,-5.))+1.5+.25*sin(time*.9),eye.z-5.);
        float turn = time*(1.2+id)+n, wide = .4+1.7*fract(id*17.);
        vec3 swirl = heart+vec3(cos(turn)*wide,(fract(id*29.)-.4)*1.5+.15*sin(turn*2.),sin(turn)*wide);
        p = mix(p,swirl,powers.y*step(.25,id));
        float own = pow(.5+.5*sin(time*(1.+1.5*id)+n*3.),6.);
        float together = .35+.65*(1.-phase);
        float lit = mix(own+.7*drums.z*step(.6,id),together,powers.y);
        size = .035;
        tint = mix(vec3(1.,.74,.22),palette(.17+knobs.z-.5),.3)*lit*2.4;
        petals = 0.;
        d = max(eye.z-p.z,.3);
    }
    gl_Position = vp*vec4(p,1.);
    float s = resolution.y*size*2.4/max(gl_Position.w,.2);
    gl_PointSize = clamp(s,1.,resolution.y*.09);
    tint *= min(1.,s*s)*exp(-d*.04)*smoothstep(.8,1.8,gl_Position.w);
}
"""
GLOW = """#version 330 core
in vec3 tint;
in float petals;
out vec4 color;
void main() {
    vec2 v = gl_PointCoord*2.-1.;
    float r = length(v), a = atan(v.y,v.x);
    if (r > 1.) discard;
    float k;
    if (petals > 0.) {
        float edge = .52+.4*abs(cos(a*petals*.5));
        k = smoothstep(edge,edge-.22,r)*(.35+.65*r)+exp(-r*r*60.)*1.6;
    } else k = exp(-r*r*34.)*1.7+.3*exp(-r*r*6.)*(1.-r);
    color = vec4(tint*k,1.);
}
"""
SKY = LAND + """
in vec2 uv;
uniform mat3 basis;
out vec4 color;
uniform sampler3D fog;
float puff(vec3 p) { return texture(fog,p/16.).r; }
// Grey highlands, dark lava plains, and craters whose rims catch the low light. Young ones have rays.
vec3 moonFace(vec3 n, float R) {
    const vec3 SUN = normalize(vec3(-.62,.34,.72)); vec3 q = n+vec3(seed*7.,2.,5.); float plain = smoothstep(.5,.62,puff(q*2.3)*.7+puff(q*5.1+3.)*.22+puff(q*13.)*.12+.05*n.y-.04*n.x), rough = puff(q*17.)*.5+puff(q*39.)*.3+puff(q*83.)*.2, relief = 0., bright = 0.; vec2 at = n.xy/(.55+.45*n.z);
    for (int i=0;i<4;i++) { float f = float(i), size = 3.2*pow(2.05,f); vec2 g = at*size+f*7.3+seed*5., id = floor(g); for (int k=0;k<4;k++) { vec2 cell = id+vec2(k%2,k/2)-step(fract(g),vec2(.5)); float h = h2(cell+f*31.); if (h > .62-.35*plain) continue; vec2 v = g-cell-.5-.32*(vec2(h2(cell+3.),h2(cell+11.))-.5); float w = .09+.3*fract(h*17.)*fract(h*17.), a = length(v)/w; if (a > 6.) continue; float side = dot(v/max(length(v),1e-3),SUN.xy); relief += (smoothstep(.55,.92,a)*smoothstep(1.12,.95,a)*-side*1.5+smoothstep(.9,1.05,a)*smoothstep(1.7,1.05,a)*side*.6-.12*smoothstep(1.,.6,a))/(1.+.35*f); if (h < .035) bright += (.5+.5*sin(atan(v.y,v.x)*11.+h*90.))*exp(-a*.55)*smoothstep(.8,1.3,a); } }
    float lit = dot(normalize(n+.22*vec3(puff(q*17.+.2)-puff(q*17.),puff(q*17.+vec3(0.,.2,0.))-puff(q*17.),0.)*4.),SUN), day = smoothstep(-.02,.5,lit); vec3 c = mix(vec3(.98,.95,.88),vec3(.5,.51,.54),plain*.85)*(.78+.42*rough)+bright*.22; return c*max(day*(1.+relief*(1.1-.55*max(lit,0.)))*1.02,0.)+vec3(.012,.018,.03);
}
float ridge(float x, float s) { return noise(vec2(x*2.,s))*.55+noise(vec2(x*5.3,s+3.))*.27+noise(vec2(x*13.,s+7.))*.13; }
void main() {
    vec2 p = (uv-.5)*vec2(resolution.x/resolution.y,1.);
    vec3 d = normalize(basis*vec3(p*1.0,-1.));
    float y = max(d.y,0.), moon = .25+1.5*knobs.w;
    vec3 night = mix(palette(.62+knobs.z-.5),vec3(.2,.4,.85),.5);
    vec3 c = mix(night*.17,night*.022,smoothstep(0.,.55,y))+vec3(.05,.085,.15)*exp(-y*9.)*(.5+.5*moon);
    vec2 s = d.xy/max(-d.z,.2)*82.;
    float id = h2(floor(s));
    vec2 f = fract(s)-.5;
    c += smoothstep(.94,1.,id)*exp(-dot(f,f)*46.)*vec3(.8,.9,1.)*(.55+.4*sin(time*1.8+id*300.)+drums.z*.8)*smoothstep(.02,.2,y);
    vec2 m = d.xy/max(-d.z,.2)-vec2(.2+.03*sin(time*.03),.36);
    float R = .165, r = length(m)/R;
    if (r < 1.) c = mix(c,moonFace(vec3(m/R,sqrt(1.-r*r)),R)*(.3+.6*moon),smoothstep(1.,1.-2.2/(resolution.y*R),r));
    c += vec3(.55,.7,1.)*(exp(-max(r-1.,0.)*2.1)*.2+exp(-max(r-1.,0.)*9.)*.24)*step(1.,r)*moon*(1.+.35*drums.w);
    // Thin clouds pass in front of the moon.
    vec2 w = vec2(d.x*1.6+time*.012,d.y*6.)/(y+.35);
    float cloud = smoothstep(.46,.82,noise(w*1.7)*.6+noise(w*4.1+2.)*.28+noise(w*9.)*.12);
    c = mix(c,night*.05+vec3(.5,.6,.8)*exp(-length(m)*3.6)*.42*moon,cloud*.62*smoothstep(.03,.2,y));
    float x = d.x/max(-d.z,.2);
    for (int i=0;i<3;i++) {
        float k = float(i), top = (.16-.045*k)*ridge(x+k*4.+eye.z*.004*(k+1.),seed*20.+k*5.)+.012;
        // Conifers stand along the nearest hill.
        if (i == 2) for (int j=0;j<2;j++) { float s = x*(70.+47.*float(j))+eye.z*.35, n = floor(s), h = h2(vec2(n,float(j)+3.)), u = abs(fract(s)-.5)*2.; top += (.008+.02*h)*step(.35,h+.5*noise(vec2(n*.13,2.)))*max(1.-u*(1.15+.35*sin(u*26.)),0.)*(j == 0 ? 1. : .6); }
        vec3 far = mix(night*.1+vec3(.03,.055,.1)*moon,night*.02,k*.42);
        c = mix(c,far,smoothstep(top+.0015,top-.0015,d.y));
    }
    color = vec4(c,1.);
}
"""


class Meadow:
    def __init__(self, ctx, folder):
        self.ctx = ctx
        self.gl = kit.Resources(ctx)
        self.last, self.walk = None, 0.
        try:
            self.sky = self.gl.screen(SKY)
            self.fog = kit.noise_volume(self.gl)
            self.layers = {name: self.gl.keep(ctx.vertex_array(self.gl.program(vertex, fragment), [])) for
                           name, vertex, fragment in (("soil", SOIL, FLAT), ("grass", GRASS, FLAT), ("lights", LIGHTS, GLOW))}
        except BaseException:
            self.release()
            raise

    def draw(self, frame, target, history, audio):
        t = frame.time
        if self.last is None:
            self.last = t
        self.walk += max(0., min(.2, t - self.last)) * (.34 + .2 * frame.sub)
        self.last = t
        ctx = self.ctx
        width, height = frame.size
        eye = np.array([.9 * math.sin(self.walk * .13), 0., -self.walk])
        # The hills never exceed this height near the path, so the lens stays above the grass.
        eye[1] = 1.55 + .1 * math.sin(t * .21) + .5 * frame.powers[2]
        look = eye + [.16 * math.sin(t * .07), .11 - .06 * frame.powers[2], -1.]
        view = kit.look_at(eye, look, (0., 1., 0.))
        vp = kit.perspective(53, width / height, .08, 90.) @ view
        audio.use(0)
        shared = dict(vp=vp, eye=tuple(eye))
        self.sky.program["basis"].write(view[:3, :3].astype("f4").tobytes())
        self.fog.use(3)
        kit.set_frame(self.sky.program, frame, fog=3, **shared)
        self.sky.render(vertices=3)
        ctx.enable(gl.DEPTH_TEST)
        for name in ("soil", "grass"):
            kit.set_frame(self.layers[name].program, frame, **shared)
        self.layers["soil"].render(gl.TRIANGLES, vertices=40 * 40 * 6)
        self.layers["grass"].render(gl.TRIANGLE_STRIP, vertices=10, instances=BLADES)
        ctx.enable(gl.BLEND | gl.PROGRAM_POINT_SIZE)
        ctx.blend_func = gl.ONE, gl.ONE
        target.depth_mask = False
        try:
            for flower, count in ((True, FLOWERS), (False, FLIES)):
                kit.set_frame(self.layers["lights"].program, frame, flower=flower, **shared)
                self.layers["lights"].render(gl.POINTS, vertices=count)
        finally:
            target.depth_mask = True
            ctx.disable(gl.DEPTH_TEST | gl.BLEND | gl.PROGRAM_POINT_SIZE)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return Meadow(ctx, folder)
