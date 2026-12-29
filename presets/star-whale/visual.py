"""A whale made of 90,000 stars swims above an ocean of light with her calf."""

import math

import moderngl as gl
import numpy as np

import kit

COUNT, SEA = 90_000, 220


def anatomy(rng, count=COUNT):
    """Points on a whale: x runs from tail (-1) to snout (+1), then a part number and a 0-1 random value."""
    parts = []

    def body(n):
        x = rng.uniform(-1, 1, n)
        a = rng.uniform(0, math.tau, n)
        # Blunt head, broad chest, long taper to the tail stock.
        ahead = np.clip((x + 1) / 2, 0, 1)
        r = .265 * np.power(ahead, .82) * np.power(np.clip(1 - ahead, 0, 1) + .008, .4) * 1.5
        r = np.maximum(r, .018)
        y, z = np.sin(a) * r, np.cos(a) * r * .9
        belly = y < 0
        y = np.where(belly, y * (.82 + .4 * np.exp(-((x - .45) / .32) ** 2)), y * .84)
        y += .055 * np.exp(-((x + .18) / .06) ** 2) * (np.cos(a - math.pi / 2) > .93)
        # Throat grooves run from the chin to the navel.
        groove = belly & (x > -.05) & (x < .93)
        z = np.where(groove, z * (1 + .05 * np.sign(np.sin(a * 26))), z)
        return np.column_stack((x, y, z, np.where(groove, 1., 0.)))

    def flipper(n, side):
        u, v = rng.random(n) ** .8, rng.uniform(-1, 1, n)
        chord = .085 * (1 - .72 * u ** 1.6) * (1 + .1 * np.sin(u * 26))
        return np.column_stack((.38 - .3 * u - .16 * u * u + v * chord, -.13 - .19 * u + .05 * u * u,
                                side * (.2 + .5 * u - .1 * u * u), np.full(n, 2.)))

    def fluke(n, side):
        u, v = rng.random(n) ** .8, rng.uniform(-1, 1, n)
        chord = .1 * (1 - u) ** .7 + .008
        return np.column_stack((-1.02 - .17 * u ** 1.7 + v * chord + .05 * (1 - u), .012 * v, side * .36 * u, np.full(n, 3.)))

    share = int(count * .1)
    for side in (-1, 1):
        parts += [flipper(share, side), fluke(int(share * .7), side)]
        eye = rng.normal(0, .006, (240, 3)) + [.66, -.035, side * .2]
        parts.append(np.column_stack((eye, np.full(240, 4.))))
    parts.append(body(count - sum(map(len, parts))))
    points = np.vstack(parts)
    rng.shuffle(points)
    return np.column_stack((points, rng.random(count))).astype("f4")


WHALE = kit.FRAME_GLSL + """
in vec4 at;
in float luck;
uniform mat4 vp;
uniform vec3 eye, place;
uniform float size, swim, heading, pitch, mirror;
out vec3 tint;
void main() {
    vec3 p = at.xyz;
    float part = at.w;
    // The stroke travels down the spine and grows toward the flukes.
    float tail = clamp((.35-p.x)*.8,0.,1.2);
    float wave = sin(swim+p.x*2.3);
    if (part > 2.5 && part < 3.5) p.y += .05*sin(swim-2.7-1.1)*abs(p.z)*5.;
    if (part > 1.5 && part < 2.5) {
        float u = clamp((abs(p.z)-.2)/.42,0.,1.);
        p.y += u*u*(.17*sin(swim*.5-u)+.05*gesture.x);
        p.x += u*.05*cos(swim*.5);
    }
    p.y += tail*tail*.17*wave+.012*sin(swim);
    p.z += .035*sin(swim*.5+p.x*1.5)*tail;
    vec3 rest = p;
    if (powers.z > 0.) {
        // Loosen into a drifting cloud of stars that still remembers its shape.
        vec3 r = vec3(hash(luck*91.),hash(luck*177.+3.),hash(luck*311.+7.))-.5;
        p += (r*.8+.1*sin(time*.6+r*20.))*powers.z*(.1+.9*luck*luck);
    }
    float song = 0.;
    if (powers.x > 0.) {
        float d = distance(rest,vec3(.8,0.,0.));
        song = exp(-pow((d-power_age.x*.95)*6.,2.))*powers.x;
        p += normalize(vec3(0.,p.y,p.z)+1e-4)*song*.045;
    }
    p.xy = rot(pitch)*p.xy;
    p.xz = rot(heading)*p.xz;
    p = p*size+place;
    if (mirror < 0.) {
        p.y = -p.y;
        p.x += .05*sin(p.y*7.+time*2.)*size;
        p.z += .05*cos(p.y*6.-time*1.7)*size;
    }
    float dist = max(distance(eye,p),.1);
    gl_Position = vp*vec4(p,1.);
    float band = spectrum(clamp(.5-rest.x*.5,0.,1.)*.85);
    vec3 blue = mix(palette(.58+knobs.z-.5),vec3(.35,.72,1.),.45);
    vec3 rose = palette(.86+knobs.z-.5+.1*gesture.z);
    tint = mix(blue,rose,smoothstep(.05,-.2,rest.y)*.65);
    if (part > .5 && part < 1.5) tint = mix(tint,vec3(.8,.95,1.),.45);
    if (part > 1.5 && part < 3.5) tint = mix(tint,palette(.45+knobs.z-.5),.4);
    float energy = .3+1.25*band+song*4.+.35*drums.w;
    // Bioluminescent spots along the flank answer the hi-hats.
    float spot = pow(.5+.5*sin(rest.x*38.)*sin(rest.y*52.+1.),10.);
    energy += spot*(.7+1.7*drums.z);
    float bright = pow(luck,14.)*6.;
    energy += bright*(.4+.6*sin(time*2.+luck*400.));
    if (part > 1.5 && part < 3.5) energy *= .5;
    if (part > 3.5) { tint = vec3(1.,.93,.75); energy = 1.7; }
    float scale = resolution.y*.0056*size*(.55+.8*luck+bright*.22)/dist;
    gl_PointSize = clamp(scale,1.,resolution.y*.02);
    tint *= energy*min(1.,scale*scale)*(.17+.42*knobs.w)*(mirror < 0. ? .75 : 1.);
    tint *= exp(-dist*.055)*(1.+1.2*powers.z);
}
"""
POINT = """#version 330 core
in vec3 tint;
out vec4 color;
void main() {
    vec2 v = gl_PointCoord*2.-1.;
    float d = dot(v,v);
    if (d > 1.) discard;
    color = vec4(tint*exp(-d*2.6)*1.3,1.);
}
"""
OCEAN = kit.FRAME_GLSL + """
uniform mat4 vp;
uniform vec3 eye, place;
uniform int side;
out vec3 tint;
void main() {
    ivec2 cell = ivec2(gl_VertexID%side,gl_VertexID/side);
    float step_ = .17;
    vec2 snap = floor(eye.xz/step_);
    vec2 g = vec2(cell)-float(side)*.5+snap;
    vec2 q = (g+.5*vec2(hash(g.x+g.y*57.),hash(g.y-g.x*31.)))*step_;
    float d = distance(q,eye.xz);
    float r = distance(q,place.xz);
    float y = .1*sin(q.x*.9+time*.8)+.08*sin(q.y*1.3-time*.7+q.x*.4)+.05*sin(q.x*2.7+q.y*2.1+time*1.7);
    y *= .7+1.1*drums.w;
    y += .16*sin(r*4.6-time*3.6)*exp(-r*.42)*(.4+drums.x);
    float splash = exp(-pow((r-power_age.y*2.1+1.6)*2.1,2.))*powers.y;
    y += splash*.6;
    float ring = exp(-pow((r-power_age.x*3.)*2.5,2.))*powers.x;
    gl_Position = vp*vec4(q.x,y,q.y,1.);
    float band = spectrum(clamp(d*.075,0.,1.));
    float crest = smoothstep(-.05,.3,y);
    tint = mix(palette(.62+knobs.z-.5)*.35,mix(palette(.5+knobs.z-.5),vec3(.6,1.,1.),.4),crest);
    float glint = pow(hash(g.x*13.7+g.y*3.1),18.)*(1.+drums.z*3.);
    tint *= (.5+1.6*crest+2.2*band+glint*5.+splash*5.+ring*4.)*exp(-d*.1)*2.2;
    float s = resolution.y*.011/max(gl_Position.w,.1);
    gl_PointSize = clamp(s,1.,12.);
    tint *= min(1.,s*s)*smoothstep(.4,1.4,gl_Position.w);
}
"""
SKY = kit.FRAME_GLSL + """
in vec2 uv;
uniform mat3 basis;
out vec4 color;
float h2(vec2 p) { vec3 q=fract(p.xyx*vec3(.1031,.103,.0973)); q+=dot(q,q.yzx+31.32); return fract((q.x+q.y)*q.z); }
float noise(vec2 p) {
    vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
    return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+1.),f.x),f.y);
}
void main() {
    vec2 p = (uv-.5)*vec2(resolution.x/resolution.y,1.);
    vec3 d = normalize(basis*vec3(p*.93,-1.));
    float y = d.y;
    float up = abs(y);
    vec2 s = vec2(atan(d.x,-d.z),asin(up));
    vec3 c = mix(palette(.63+knobs.z-.5)*.075+vec3(0.,.012,.03),vec3(.002,.003,.014),smoothstep(0.,.5,up));
    // The Milky Way arcs over the scene.
    float lane = s.y-.42-.3*sin(s.x*1.1+1.);
    float dust = noise(s*5.)*.6+noise(s*13.+4.)*.4;
    c += mix(palette(.72+knobs.z-.5),vec3(.8,.75,1.),.5)*exp(-lane*lane*26.)*dust*dust*(.3+.2*knobs.y);
    c -= .05*exp(-lane*lane*150.)*noise(s*9.+7.);
    for (int i=0;i<2;i++) {
        vec2 g = s*(58.+66.*float(i));
        float id = h2(floor(g)+float(i)*31.);
        vec2 f = fract(g)-.5;
        c += smoothstep(1.-.09*(.4+knobs.y),1.,id)*exp(-dot(f,f)*46.)*mix(vec3(.6,.8,1.),vec3(1.,.85,.65),fract(id*77.))
            *(.7+.3*sin(time*2.+id*200.)+drums.z*.7);
    }
    c = max(c,0.);
    c += palette(.55+knobs.z-.5)*exp(-up*26.)*(.12+.18*drums.w);
    if (y < 0.) c *= .22+.35*exp(y*9.);
    color = vec4(c,1.);
}
"""


class Whale:
    def __init__(self, ctx, folder):
        self.ctx = ctx
        self.gl = kit.Resources(ctx)
        self.swim, self.last, self.leap = 0., None, 0.
        try:
            points = anatomy(np.random.default_rng(11))
            buffer = self.gl.keep(ctx.buffer(points.tobytes()))
            self.sky = self.gl.screen(SKY)
            self.program = self.gl.program(WHALE, POINT)
            self.body = self.gl.keep(ctx.vertex_array(self.program, [(buffer, "4f 1f", "at", "luck")]))
            self.ocean = self.gl.program(OCEAN, POINT)
            self.sea = self.gl.keep(ctx.vertex_array(self.ocean, []))
        except BaseException:
            self.release()
            raise

    def draw(self, frame, target, history, audio):
        if self.last is None:
            self.last = frame.time
        step = max(0., min(.2, frame.time - self.last))
        self.last = frame.time
        self.swim += step * (1. + 1.7 * frame.knobs[0] + .7 * frame.sub)
        self.leap += (frame.powers[1] - self.leap) * (1 - math.exp(-step * 1.6))
        t = frame.time
        width, height = frame.size
        rise = 1.15 + .16 * math.sin(t * .31) + 1.5 * self.leap
        pitch = .1 * math.sin(t * .31 + 1.2) + .75 * self.leap * math.cos(min(3.1, frame.power_age[1] * .9))
        place = np.array([0., rise, 0.])
        angle = 1.25 + .85 * math.sin(t * .083 + frame.seed * 7)
        reach = 3.5 + .7 * math.sin(t * .061) + .9 * self.leap
        eye = np.array([math.cos(angle) * reach, .95 + .35 * math.sin(t * .07), math.sin(angle) * reach])
        look = np.array([.15 * math.sin(t * .05), rise * .62 + .32, 0.])
        view = kit.look_at(eye, look, (.05 * frame.sway, 1., 0.))
        vp = kit.perspective(50, width / height, .05, 80.) @ view
        audio.use(0)
        self.sky.program["basis"].write(view[:3, :3].astype("f4").tobytes())
        kit.set_frame(self.sky.program, frame)
        self.sky.render(vertices=3)
        self.ctx.enable(gl.BLEND | gl.PROGRAM_POINT_SIZE)
        self.ctx.blend_func = gl.ONE, gl.ONE
        kit.set_frame(self.ocean, frame, vp=vp, eye=tuple(eye), place=tuple(place), side=SEA)
        self.sea.render(gl.POINTS, vertices=SEA * SEA)
        # The calf keeps to the shoulder and strokes a little faster.
        herd = [(place, 1.75, self.swim, 0., pitch, COUNT),
                (place + [-1.35 + .2 * math.sin(t * .2), -.42 + .1 * math.sin(t * .5), 1.25], .62, self.swim * 1.45 + 2,
                 .1 * math.sin(t * .23), pitch * .6, COUNT // 3)]
        for where, size, swim, heading, tilt, count in herd:
            for mirror in (1., -1.):
                kit.set_frame(self.program, frame, vp=vp, eye=tuple(eye), place=tuple(where), size=size, swim=swim,
                              heading=heading, pitch=tilt, mirror=mirror)
                self.body.render(gl.POINTS, vertices=count if mirror > 0 else count // 3)
        self.ctx.disable(gl.BLEND | gl.PROGRAM_POINT_SIZE)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return Whale(ctx, folder)
