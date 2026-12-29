"""Instanced translucent bells and streaming ribbons in a moonlit current."""

import moderngl as gl


COMMON = """#version 330 core
const float tau=6.283185;
uniform float t, aspect, seed;
uniform vec4 knobs, drums;
uniform vec3 gesture;
uniform sampler2D audio;
float hash(float x) { return fract(sin(x*41.31+13.5)*3451.18); }
mat2 turn(float a) { return mat2(cos(a),sin(a),-sin(a),cos(a)); }
"""
FULL = COMMON + """
out vec2 uv;
void main() {
    uv=vec2(gl_VertexID & 2, (gl_VertexID<<1)&2);
    gl_Position=vec4(uv*2.-1.,0.,1.);
}
"""
WATER = COMMON + """
in vec2 uv;
out vec4 color;
void main() {
    vec2 p=(uv-.5)*vec2(aspect,1.);
    vec2 sun=vec2(.27+.14*sin(.12*t),.68);
    vec2 q=p-sun;
    float a=atan(q.x,-q.y);
    float rays=.5+.5*sin(17.*a+sin(43.*a+t*.37)+.35*t);
    rays+=.45*sin(56.*a-.25*t+sin(18.*a+t*.71))+.24*sin(129.*a+t*.42);
    float shaft=exp(-2.6*length(q))*(.8+.34*rays);
    vec3 c=vec3(.003,.009,.056)+vec3(.01,.19,.26)*uv.y*uv.y;
    c+=vec3(.06,.64,.73)*shaft;
    // Layers of suspended plankton at different depths.
    for (int i=0;i<3;i++) {
        float fi=float(i);
        vec2 b=p*(12.+fi*15.)+vec2(t*.48,t*(.29+fi*.12));
        b.x+=.5*sin(p.y*9.+t*.34+fi);
        float id=hash(dot(floor(b),vec2(1.,237.)));
        vec2 f=fract(b)-.17-.66*fract(vec2(34.,78.)*id);
        float rad=dot(f,f);
        float k=exp(-rad*730.)+.17*exp(-rad*48.);
        c+=vec3(.32,.87,1.)*k*id*id*(.36+.26*sin(t+id*60.)+drums.z*.43);
    }
    color=vec4(c,1.);
}
"""
SURFACE = COMMON + """
uniform bool bell;
out vec3 pigment;
out vec2 param;
out float energy;
void main() {
    // One strip per latitude or per tentacle. Perspective and fog give
    // the smaller members of the school slower apparent lateral motion.
    int id=gl_InstanceID/40;
    int row=gl_InstanceID%40;
    float j=float(id), h=hash(j+seed*8.);
    float u=float(gl_VertexID/2)/128., edge=float(gl_VertexID%2);
    float v=(float(row)+edge)/40.;
    float k=t*(1.44+.6*h)+tau*h;
    float breath=sin(k)+.24*sin(2.*k-.5);
    float fold=.088*breath+.044*drums.w;
    float z=7.1+j*1.32+.55*sin(.14*t+j);
    float side=mod(j,2.)*2.-1.;
    float x=side*(.46+.34*sin(2.7*j+seed*5.))+.085*sin(.17*t+j*3.);
    float y=.12+.34*sin(j*7.21+t*.18+h);
    if (id==0) { x=-.09+.15*sin(t*.21+seed*5.); y=.22+.065*sin(.53*t); }
    if (id==1) { x=.57+.08*sin(.24*t); y=.01+.12*sin(.39*t); }
    if (id==2) { x=-.65+.08*cos(.16*t); y=.27+.09*cos(.38*t); }
    vec3 center=vec3(x*z*aspect*.57,y*z-.105*cos(k),z);
    float hue=.52+.15*h+.2*(knobs.z-.5)+.14*gesture.z;
    pigment=.52+.48*cos(tau*(hue+vec3(0.,.67,.33)));
    vec3 pos;
    if (bell) {
        float a=tau*u+.21*t+h;
        float lobe=cos(16.*tau*u);
        float b=v*1.8;
        float rad=sin(b)*(.97+fold+.046*lobe*v*v);
        pos=vec3(rad*cos(a),(.83-fold)*cos(b)+.051*lobe*pow(v,5.),rad*sin(a));
        param=vec2(u,v);
        energy=.67+.65*texture(audio,vec2(.06+.85*abs(sin(4.*tau*u)),.25)).r;
    } else {
        float f=float(row), r=hash(f+11.*h);
        bool ribbon=row<7;
        float a=f*2.4+h+t*.21;
        float len=(ribbon ? 2.28 : 3.05)*(.62+.71*r)*(.69+.62*knobs.y);
        float depth=u*len;
        float lag=k-3.6*depth;
        float rad=ribbon ? .29 : .75+.09*cos(f);
        rad*=1.-.61*smoothstep(0.,2.6,depth);
        rad+=.084*sin(lag+f*.23);
        a+=.6*sin(lag*.5+f)*u;
        pos=vec3(rad*cos(a),-.09-depth,rad*sin(a));
        pos.xz+=u*vec2(.41*sin(t*.77-depth*1.72+h)+.18*sin(lag+f),
                         .41*cos(t*.63-depth*1.35-h)+.15*sin(lag-f));
        float width=ribbon ? .085+.071*sin(depth*12.+k+f) : .012+.008*r;
        pos.x+=(edge*2.-1.)*max(.0018*z,width*(1.-.75*u));
        param=vec2(edge,u);
        energy=(ribbon ? .25 : .69)*(.44+.5*r+.48*drums.z+.15*drums.y);
        pigment=mix(pigment,vec3(1.,.12,.53),r*.76+.15*sin(lag));
    }
    float drag=knobs.x*(.58*sin(t*.56+h*5.)+.19*gesture.x);
    pos.x+=drag*max(0.,-pos.y)*.52;
    pos.xy=turn(.2*sin(t*.54+h*7.)+.14*gesture.x)*pos.xy;
    pos.yz=turn(.26*sin(t*.33+h*6.)+.12)*pos.yz;
    vec3 p=center+pos*(id==0 ? 1.13 : .86+.28*h);
    energy*=exp(-.14*(z-6.))*(.4+1.25*knobs.w);
    gl_Position=vec4(2.*p.x/aspect,2.*p.y,p.z-.4,p.z);
}
"""
LIGHT = COMMON + """
uniform bool bell;
in vec3 pigment;
in vec2 param;
in float energy;
out vec4 color;
void main() {
    float u=param.x, v=param.y;
    vec3 c;
    if (bell) {
        float a=tau*u;
        float ribs=pow(.5+.5*cos(16.*a+sin(v*7.)*.7),14.);
        float lace=pow(.5+.5*cos(64.*a+sin(v*11.)),6.);
        float rim=exp(-abs(v-.978)*73.);
        float core=exp(-v*v*16.);
        float wave=pow(.5+.5*cos(9.*v-3.*t+gesture.y*2.),9.);
        float cells=pow(.5+.5*cos(48.*a)*sin(v*106.+sin(a*16.)*3.),5.);
        c=mix(pigment,vec3(.08,.93,1.),v*.64)*(.105+.21*ribs+.12*lace*v+.18*wave);
        c+=vec3(.4,.91,1.)*(rim*.86+core*.67+cells*.42);
        c+=vec3(1.,.16,.48)*exp(-abs(v-.82)*12.)*(.24+.51*lace+.25*drums.x);
    } else {
        float vein=pow(.5+.5*cos(v*29.-3.6*t),10.);
        c=pigment*(1.-v*v)*(.47+.83*vein)*(.34+.66*sin(u*3.14159));
    }
    color=vec4(energy*c,1.);
}
"""


class School:
    def __init__(self, ctx):
        self.ctx = ctx
        self.resources = []
        try:
            self.water = self.mesh(FULL, WATER)
            self.school = self.mesh(SURFACE, LIGHT)
        except BaseException:
            self.release()
            raise

    def mesh(self, vertex, fragment):
        program = self.ctx.program(vertex_shader=vertex, fragment_shader=fragment)
        self.resources.append(program)
        vao = self.ctx.vertex_array(program, [])
        self.resources.append(vao)
        return vao

    def draw(self, frame, target, history, audio):
        audio.use(0)
        for vao in (self.water, self.school):
            program = vao.program
            program["t"] = frame.time
            program["aspect"] = frame.size[0] / frame.size[1]
            program["drums"] = (frame.kick, frame.snare, frame.hat, frame.sub)
        self.water.render(vertices=3)
        self.ctx.enable(gl.BLEND)
        self.ctx.blend_func = gl.ONE, gl.ONE
        program = self.school.program
        program["seed"] = frame.seed
        program["audio"] = 0
        program["knobs"] = frame.knobs
        program["gesture"] = (frame.sway, frame.motif, frame.melody)
        for bell in (True, False):
            program["bell"] = bell
            self.school.render(gl.TRIANGLE_STRIP, vertices=258, instances=40*12)
        self.ctx.disable(gl.BLEND)

    def release(self):
        for resource in reversed(self.resources):
            resource.release()
        self.resources.clear()


def create(ctx, folder):
    return School(ctx)
