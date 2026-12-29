"""Drifting through an undersea forest. Giant kelp sways in sunbeams while shoals of fish turn as one."""

import math

import numpy as np

import kit

STALKS, KNOTS = 105, 30
STRIPS = 6      # pieces along each blade
FISH, MOTES = 900, 700
DEEP, WIDE, HIGH = 26., 17., 9.     # the forest repeats after DEEP; the surface is at HIGH

COMMON = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
uniform vec3 eye, right, up, fwd;
uniform mat4 matrix;
uniform float drift, tide, shoal, shafts, alive;
const float HIGH = 9., DEEP = 26.;
const vec3 SUN = vec3(-.25,.93,-.27);
vec3 dye(float h) { return palette(h+knobs.z-.5); }
vec3 sunny() { return mix(vec3(1.,.97,.72),dye(.12),.15)*(.55+1.7*knobs.w)*(1.-.85*alive); }
vec3 water(vec3 d, float y) {
    float h = d.y*.5+.5; vec3 c = mix(mix(vec3(.004,.035,.07),dye(.58)*.05,.3),mix(vec3(.06,.5,.58),dye(.5)*.5,.3),pow(h,1.7)); c = mix(c,mix(vec3(.55,.95,.8),dye(.4)*.9,.2),pow(max(dot(d,SUN),0.),5.)*.6); return c*(.55+1.1*knobs.w)*(1.+.12*mood.x)*(1.-.88*alive);
}
// Rippling light from the surface.
float web(vec2 p) { float s = 0.; vec2 w = p; for (int i=0;i<3;i++) { w += .6*vec2(sin(w.y*1.4+time*.7+float(i)*2.),cos(w.x*1.3-time*.6+float(i))); s += pow(1.-abs(sin(w.x*.8+cos(w.y))),5.); } return s*.4; }
vec3 sway(vec3 root, float y, float h) { float a = y*y*.011*(.4+1.3*knobs.y); return vec3(a*(sin(tide*.5+root.z*.3+y*.22+h*2.)+.7),0.,a*.8*sin(tide*.37+root.x*.35+y*.27)); }
// Wrap the forest around the camera and hide the far seam in the blue.
vec3 around(vec3 p) { p.z = eye.z-DEEP+3.+mod(p.z-eye.z+DEEP-3.,DEEP); return p; }
vec3 fogged(vec3 c, vec3 p) { vec3 v = p-eye; float t = length(v); return mix(water(v/t,p.y),c,exp(-pow(t*.088,1.35)))+vec3(0.); }
"""
LEAF_VERTEX = COMMON + """
in vec4 root;       // x, z, height, a number of its own
out vec3 at, normal; out vec2 leaf; out float own; flat out int stem;
void main() {
    int knot = gl_VertexID/36, v = gl_VertexID%36; stem = knot >= 30 ? 1 : 0; float n = float(knot%30), h = root.w; vec3 base = around(vec3(root.x,0.,root.y)); own = h;
    if (stem == 1) {
        float k = (n+float(v%2))/30., y = k*root.z, side = float(v%6 < 2 ? 0 : v%6 < 4 ? 1 : 2); int c = v%6; if (v > 5) { gl_Position = vec4(2.,2.,2.,1.); at = vec3(0.); normal = at; leaf = vec2(0.); return; }
        vec2 q = vec2[6](vec2(-1,0),vec2(1,0),vec2(1,1),vec2(-1,0),vec2(1,1),vec2(-1,1))[c]; y = (n+q.y)/30.*root.z; vec3 p = base+vec3(0.,y,0.)+sway(base,y,h); vec3 view = normalize(p-eye), s = normalize(cross(vec3(0,1,0),view)); at = p+s*q.x*.021; normal = -view; leaf = vec2(q.x,0.);
    } else {
        // Blades: long ribbons of six strips that stream with the current.
        float y = (n+.5+.4*(hash(n+h*90.)-.5))/30.*root.z, turn = n*2.4+h*40., span = (.9+1.*hash(n*3.+h*50.))*smoothstep(0.,2.,y+.5); int c = v%6, strip = v/6; vec2 q = vec2[6](vec2(-1,0),vec2(1,0),vec2(1,1),vec2(-1,0),vec2(1,1),vec2(-1,1))[c]; float k = (float(strip)+q.y)/6.;
        vec3 p = base+vec3(0.,y,0.)+sway(base,y,h), out_ = normalize(vec3(cos(turn)+.55,.55,sin(turn))), across = normalize(cross(out_,vec3(sin(turn*1.7),1.,cos(turn*1.3)))); float flow = tide*.9+n*.7+h*9.; vec3 curl_ = vec3(.34*sin(flow-k*4.)+.25*k,-.75*k+.2*sin(flow*1.2-k*5.),.34*cos(flow*.8-k*4.))*k*(.6+.8*knobs.y); vec3 path = (out_*k+curl_)*span; float wide = .058*span*pow(max(sin(3.14159*pow(clamp(k*.97+.015,0.,1.),.6)),0.),.75); vec3 frill = cross(across,out_)*sin(k*17.+n*3.+q.x*1.3)*.022*span*q.x;
        at = p+path+across*q.x*wide+frill; normal = normalize(cross(across,normalize(out_+curl_*1.6))+across*cos(k*17.+n*3.)*.45*q.x+across*.25*q.x); leaf = vec2(q.x,k);
    }
    gl_Position = matrix*vec4(at,1.);
}
"""
LEAF_FRAGMENT = COMMON + """
in vec3 at, normal; in vec2 leaf; in float own; flat in int stem; out vec4 color;
void main() {
    vec3 v = normalize(at-eye), n = normalize(normal); if (dot(n,v) > 0.) n = -n; float front = max(dot(n,SUN),0.), through = max(-dot(n,SUN),0.), depth = clamp(at.y/HIGH,0.,1.), light = .25+.75*depth; float level = tone(.05+.85*own); float ripple = web(at.xz*1.1+at.y*.3)*light;
    vec3 olive = mix(vec3(.2,.13,.03),vec3(.36,.25,.055),own), lime = mix(vec3(.8,.55,.12),dye(.13)*.9,.2); float vein = 1.-.3*smoothstep(.16,.0,abs(leaf.x))-.15*sin(leaf.y*40.+leaf.x*5.)*(1.-abs(leaf.x));
    vec3 c = olive*vein*(front*1.1+.28+ripple*1.2)*sunny()*light*1.2; c += lime*vein*(through*1.1+pow(max(dot(v,SUN),0.),3.)*1.6)*sunny()*light*(.75+.6*ripple); c += olive*water(vec3(0,1,0),0.)*.6; if (stem == 1) c = olive*(.35+.7*light)*sunny()*(1.-.5*leaf.x*leaf.x);
    // At night the blades glow where the water stirs them.
    vec3 glow = mix(vec3(.05,.8,1.),dye(.5+.2*own),.4); float wave = echo(length(at-eye)*.6,2.6,.8); c += glow*(alive*(.1+1.1*level*level+.8*wave)*(.35+.65*abs(leaf.x))+.1*wave*light); color = vec4(fogged(c,at),1.);
}
"""
FISH_VERTEX = COMMON + """
out vec3 at, normal; out vec2 skin; out float own;
vec3 course(float s, float g) { float f = g*2.1; vec3 a = vec3(5.6*sin(s*.31+f),4.3+1.5*sin(s*.23+f*1.7),-9.+4.6*cos(s*.27+f*.6)); vec3 b = vec3(2.7*sin(s*.6+f*.4),4.1+1.*sin(s*.5+f),-6.6+2.7*cos(s*.6+f*.4)); return mix(a,b,shoal); }
void main() {
    float i = float(gl_InstanceID), h = hash(i), g = floor(hash(i+31.)*4.), s = tide*.62-h*1.9*(1.-.4*shoal); own = hash(i+7.); vec3 p = course(s,g), d = normalize(course(s+.05,g)-p); vec3 off = vec3(hash(i+1.),hash(i+2.),hash(i+3.))-.5; float r = length(off)+.01; off *= (1.6+1.5*shoal)*(.55+.45*sin(tide*.5+h*3.)); p += off*vec3(1.2,.9,1.2)+.05*sin(time*2.+i); p.xz += eye.xz*vec2(0.,1.);
    vec3 side = normalize(cross(d,vec3(0,1,0))), top = cross(side,d); int v = gl_VertexID; vec2 q = vec2[12](vec2(1.,0.),vec2(.35,.3),vec2(.35,-.3),vec2(.35,.3),vec2(-.55,.06),vec2(.35,-.3),vec2(.35,-.3),vec2(-.55,.06),vec2(-.55,-.06),vec2(-.5,0.),vec2(-1.,.27),vec2(-1.,-.27))[v]; float size = .085+.055*own, beat = .22*sin(time*(9.+3.*own)+i-q.x*2.2)*(.5-q.x*.5);
    at = p+(d*q.x+top*q.y*.85+side*beat)*size; normal = normalize(side*(1.-.3*abs(q.y))+top*q.y*1.8+d*beat); skin = q; gl_Position = matrix*vec4(at,1.);
}
"""
FISH_FRAGMENT = COMMON + """
in vec3 at, normal; in vec2 skin; in float own; out vec4 color;
void main() {
    vec3 v = normalize(at-eye), n = normalize(normal); if (dot(n,v) > 0.) n = -n; vec3 m = reflect(v,n); float light = .35+.65*at.y/HIGH, level = tone(.05+.85*own); vec3 silver = water(normalize(m+vec3(0.,.35,0.)),0.)*1.7+sunny()*pow(max(dot(m,SUN),0.),6.)*2.6*light; vec3 back = mix(vec3(.04,.12,.17),vec3(.62,.72,.7),smoothstep(.18,-.12,skin.y)); vec3 c = back*(silver+.1*sunny())+sunny()*web(at.xz*1.4)*.22*back; c += mix(vec3(1.,.75,.3),dye(.08),.4)*exp(-pow((skin.y-.03)*22.,2.))*.4*sunny()*step(skin.x,.6); c += mix(vec3(.1,.9,1.),dye(.5+.3*own),.4)*alive*(.15+1.3*level)*exp(-pow(skin.y*9.,2.)); if (length(skin-vec2(.68,.05)) < .055) c = vec3(.01); color = vec4(fogged(c,at),1.);
}
"""
MOTE_VERTEX = COMMON + """
uniform float focal; out vec3 tint;
void main() {
    float i = float(gl_VertexID); vec3 p = vec3((hash(i)-.5)*15.,mod(hash(i+3.)*9.+time*.03*(hash(i+5.)-.3),9.),hash(i+9.)*DEEP)+.3*vec3(sin(tide*.4+i),0.,cos(tide*.3+i*2.)); p = around(p); float t = length(p-eye), big = step(.94,hash(i+13.)); gl_Position = matrix*vec4(p,1.); gl_PointSize = clamp(focal*(.02+.028*big)/gl_Position.w,1.5,22.);
    float level = tone(hash(i+11.)*.9); tint = (sunny()*.3*(.3+web(p.xz))*(.3+.7*p.y/HIGH)+mix(vec3(.1,.8,1.),dye(.45+.35*hash(i+17.)),.45)*alive*(.3+2.4*level)*(1.+2.*big))*exp(-t*.16)*smoothstep(.4,1.4,t);
}
"""
MOTE_FRAGMENT = """#version 330 core
in vec3 tint; out vec4 color; void main() { vec2 p = gl_PointCoord*2.-1.; float d = dot(p,p); color = vec4(tint*max(exp(-d*3.5)-.03,0.),1.); }
"""
SEA = COMMON + """
in vec2 uv; uniform float zoom; uniform int part; out vec4 color;
float hash2(vec2 p) { vec3 q = fract(vec3(p.xyx)*.1031); q += dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float puff(vec2 p) { vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(hash2(i),hash2(i+vec2(1,0)),f.x),mix(hash2(i+vec2(0,1)),hash2(i+1.),f.x),f.y); }
float land(vec2 p) { return .9*puff(p*.33)+.35*puff(p*1.1+4.)+.09*puff(p*4.5)-.75; }
void main() {
    vec2 q = (uv-.5)*2.*vec2(resolution.x/resolution.y,1.); vec3 rd = normalize(fwd*zoom+q.x*right+q.y*up);
    if (part == 1) {
        // Shafts of sunlight, added over everything. They fan out from the sun.
        vec3 s = normalize(SUN), a = normalize(cross(s,vec3(0,0,1))), b = cross(s,a); float sum = 0., grain = fract(52.9829*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))); for (int i=0;i<12;i++) { float t = (float(i)+grain)*1.05+.4; vec3 p = eye+rd*t; if (p.y > HIGH || p.y < -.2) break; vec2 w = vec2(dot(p,a),dot(p,b)); float k = puff(w*1.25+vec2(tide*.07,0.))*puff(w*2.9-vec2(0.,tide*.09)); sum += smoothstep(.27,.62,k)*(.3+.7*p.y/HIGH)*exp(-t*.13); }
        color = vec4(mix(vec3(.6,1.,.85),dye(.35),.2)*sunny()*sum*(.085+.05*mood.x+.17*shafts)*(1.-.9*alive),1.); return;
    }
    vec3 c = water(rd,0.);
    if (rd.y > .01) { float t = (HIGH-eye.y)/rd.y; vec3 p = eye+rd*t; float open_ = smoothstep(.5,.85,rd.y), w = web(p.xz*.55); vec2 g = vec2(puff(p.xz*.9+time*.3),puff(p.xz*.9+7.-time*.25))-.5; float disc = pow(max(dot(normalize(rd+vec3(g.x,0.,g.y)*.35),SUN),0.),26.); c += (mix(vec3(.4,.8,.75),dye(.45)*.7,.2)*w*.4*(.3+open_)+sunny()*vec3(.9,1.,.85)*disc*2.4)*exp(-t*.055)*(.3+knobs.w)*(1.-.8*alive); }
    else if (rd.y < 0.) { float t = eye.y/-rd.y; for (int i=0;i<4;i++) { vec3 p = eye+rd*t; t += (p.y-land(p.xz))/max(-rd.y+.12,.1)*.8; } vec3 p = eye+rd*t; vec2 e = vec2(.06,0.); vec3 n = normalize(vec3(land(p.xz-e.xy)-land(p.xz+e.xy),.12,land(p.xz-e.yx)-land(p.xz+e.yx))); float rough = puff(p.xz*7.), weed = smoothstep(.45,.7,puff(p.xz*1.7+8.)); vec3 k = mix(vec3(.32,.29,.2),mix(vec3(.3,.1,.16),dye(.9)*.25,.3),weed)*(.5+.7*rough); k *= sunny()*(.3*max(dot(n,SUN),0.)+.75*web(p.xz*1.2))*.75+water(vec3(0,1,0),0.)*.5; k += mix(vec3(.1,.8,1.),dye(.6),.5)*alive*pow(rough,5.)*(.5+2.*tone(.3))*1.5; c = fogged(k,p); }
    color = vec4(c,1.);
}
"""


class KelpForest:
    def __init__(self, ctx, folder):
        self.ctx = ctx
        self.gl = kit.Resources(ctx)
        self.key = self.pace = self.flow = None
        self.s = self.tide = self.shoal = self.shafts = self.alive = 0.
        try:
            self.ears = kit.Listener(self.gl)
            self.sea = self.gl.screen(SEA)
            self.leaf = self.gl.program(LEAF_VERTEX, LEAF_FRAGMENT)
            self.roots = self.gl.keep(ctx.buffer(reserve=STALKS * 16))
            self.kelp = self.gl.keep(ctx.vertex_array(self.leaf, [(self.roots, "4f/i", "root")]))
            self.fish = self.gl.program(FISH_VERTEX, FISH_FRAGMENT)
            self.school = self.gl.keep(ctx.vertex_array(self.fish, []))
            self.mote = self.gl.program(MOTE_VERTEX, MOTE_FRAGMENT)
            self.motes = self.gl.keep(ctx.vertex_array(self.mote, []))
        except BaseException:
            self.release()
            raise

    @staticmethod
    def lane(z):
        """The clear path through the kelp. It repeats with the forest."""
        k = z * math.tau / DEEP
        return 1.3 * math.sin(k) + .6 * math.sin(2 * k + 1.)

    def plant(self, seed):
        rng = np.random.default_rng(int(seed * (1 << 30)))
        z = (np.arange(STALKS) * .618034 % 1) * DEEP
        side = rng.choice([-1., 1.], STALKS) * (1.25 + (WIDE / 2 - 1.25) * rng.random(STALKS) ** 1.15)
        x = np.array([self.lane(v) for v in z]) + side
        return np.column_stack((x, z, rng.uniform(6.5, 9.5, STALKS), rng.random(STALKS))).astype("f4")

    def _travel(self, frame):
        if self.key != frame.seed:
            self.key, self.s, self.tide = frame.seed, frame.seed * 60., frame.seed * 40.
            self.roots.write(self.plant(frame.seed).tobytes())
        step = self.ears.hear(frame)
        pace, flow = .06 + .7 * frame.knobs[0], .5 + .9 * frame.knobs[1]
        self.pace = pace if self.pace is None else kit.approach(self.pace, pace, step, .9)
        self.flow = flow if self.flow is None else kit.approach(self.flow, flow, step, .9)
        self.s += step * self.pace
        self.tide += step * self.flow
        self.shoal = kit.approach(self.shoal, frame.powers[0], step, 1.2)
        self.shafts = kit.approach(self.shafts, frame.powers[1], step, .8)
        self.alive = kit.approach(self.alive, frame.powers[2], step, 1.1)

    def camera(self):
        s = self.s
        eye = np.array([self.lane(-s), 3.6 + 1.2 * math.sin(s * .21), -s])
        aim = np.array([self.lane(-s - 3.) * .6 + eye[0] * .4, eye[1] + 1.05 + .75 * math.sin(s * .17), -s - 3.])
        return kit.view_basis(eye, aim, (.1 * math.sin(s * .19), 1., 0.))

    def draw(self, frame, target, history, audio):
        self._travel(frame)
        eye, right, up, fwd = self.camera()
        # The forest repeats, so the camera can stay near the origin forever.
        eye = eye + [0., 0., DEEP * math.floor(-eye[2] / DEEP)]
        heard = self.ears.listen(frame, target, audio)
        ctx, (width, height), zoom = self.ctx, frame.size, 1.35
        matrix = kit.perspective(2 * math.degrees(math.atan(1 / zoom)), width / height, .08, 60.) @ kit.look_at(eye, eye + fwd, up)
        shared = dict(heard, eye=tuple(eye), right=tuple(right), up=tuple(up), fwd=tuple(fwd), matrix=matrix, tide=self.tide,
                      shoal=self.shoal, shafts=self.shafts, alive=self.alive, zoom=zoom, focal=height * zoom / 2)
        ctx.disable(ctx.DEPTH_TEST | ctx.BLEND | ctx.CULL_FACE)
        kit.set_frame(self.sea.program, frame, part=0, **shared)
        self.sea.render(vertices=3)
        ctx.enable(ctx.DEPTH_TEST | ctx.PROGRAM_POINT_SIZE)
        kit.set_frame(self.leaf, frame, **shared)
        self.kelp.render(ctx.TRIANGLES, vertices=KNOTS * 2 * STRIPS * 6, instances=STALKS)
        kit.set_frame(self.fish, frame, **shared)
        self.school.render(ctx.TRIANGLES, vertices=12, instances=FISH)
        ctx.enable(ctx.BLEND)
        ctx.blend_func = ctx.ONE, ctx.ONE
        target.depth_mask = False
        kit.set_frame(self.mote, frame, **shared)
        self.motes.render(ctx.POINTS, vertices=MOTES)
        target.depth_mask = True
        ctx.disable(ctx.DEPTH_TEST | ctx.PROGRAM_POINT_SIZE)
        kit.set_frame(self.sea.program, frame, part=1, **shared)
        self.sea.render(vertices=3)
        ctx.disable(ctx.BLEND)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return KelpForest(ctx, folder)
