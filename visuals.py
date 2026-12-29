"""Instanced OpenGL rendering and a ping-pong feedback compositor."""

import math
import sys
import traceback
from dataclasses import dataclass, replace
from pathlib import Path
from types import ModuleType
from uuid import uuid4

import moderngl as gl
import numpy as np
import pygame as pg

import kit
import worldgl
from performance import STYLES, Transitions
from powers import HOST_ABILITIES, RackState
from presets import AUDIO_WIDTH, WORLDS_ID, Preset
from world import cube, diamond, tube


GLSL = """#version 330 core
const float TAU = 6.283185;
vec3 palette(float h) {
    return .55 + .45 * cos(TAU * (h + vec3(0,.67,.33)));
}
mat2 rot(float a) {
    return mat2(cos(a),sin(a),-sin(a),cos(a));
}
"""
QUAD = GLSL + """
out vec2 uv;
void main() {
    uv = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
    gl_Position = vec4(uv * 2. - 1., 0., 1.);
}
"""
SPACE = GLSL + """
in vec2 uv;
uniform vec2 hues;
uniform vec3 bands;
uniform float clock, aspect, presence;
uniform int kind;
out vec4 color;
float random(vec2 p) {
    vec3 q = fract(p.xyx*vec3(.1031,.11369,.13787));
    q += dot(q, q.yzx+19.19);
    return fract((q.x+q.y)*q.z);
}
float noiseAt(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f*f*(3.-2.*f);
    return mix(mix(random(i),random(i+vec2(1,0)),f.x),
               mix(random(i+vec2(0,1)),random(i+1.),f.x),f.y);
}
void main() {
    vec2 p = (uv - .5)*vec2(aspect,1.);
    vec2 q = rot(clock*.046)*p;
    float r = length(q), a = atan(q.y,q.x);
    vec2 z = q*4. + .23*sin(q.yx*8.+clock*.16);
    float haze = 0., amp = .55;
    vec3 dust = vec3(0.);
    for(int i=0;i<5;i++) {
        haze += amp*noiseAt(z);
        z = mat2(1.54,-1.27,1.27,1.54)*z + clock*.027;
        amp *= .51;
        vec2 s = q * (42.+float(i)*22.) + vec2(clock*.3,0.);
        float h = random(floor(s));
        vec2 f = fract(s)-.5;
        dust += step(.98,h)*exp(-dot(f,f)*72.)*mix(vec3(.5),palette(h*22.),.6);
    }
    vec3 mist = palette(hues.y+.26*haze);
    vec3 c = vec3(.006,.008,.024)+mist*(.012 + .36*pow(haze,4.));
    c += dust * (.7+bands.z);
    // Distant aperture behind the objects. Its caustics wind with the layout.
    float radius = .14 + float(kind)*.012 + .012*bands.x;
    float vortex = r-radius + .009*sin(a*9.+clock*.4);
    float ribs = pow(.5+.5*cos(a*32.+log(.04+r)*13.-clock*.8),8.);
    float core = exp(-abs(vortex)*72.) + .2*exp(-abs(vortex)*10.);
    c += palette(hues.x+.13*sin(a*3.)) * core * (.7+bands.y+ribs) * presence;
    color = vec4(c,1.);
}
"""
OBJECT = GLSL + """
in vec3 position, normal;
in vec4 model, style, old_model, old_style;
uniform int old_kind;
uniform float progress;
uniform mat4 vp;
uniform vec2 hues;
uniform vec3 bands;
uniform float clock, pulse, scale;
uniform vec3 gesture;
uniform vec4 drums;
uniform sampler2D audio;
uniform int kind;
out vec3 n, local, world;
out float tint, amplitude;
vec3 placement(vec4 origin, vec4 traits, int layoutKind) {
    vec3 center = origin.xyz;
    if (layoutKind == 0) {
        center.xz = rot(clock*.24)*center.xz;
        center.xy = rot(.21*gesture.x*center.z + .15*gesture.z)*center.xy;
        center.y += gesture.y*.56*sin(traits.y*TAU+clock);
    } else if (layoutKind == 2) {
        center.z = mod(center.z + clock*3.3 + 22.,25.) - 22.;
        center.xy = rot(clock*.23 + center.z*(.075 + .022*gesture.y) + .19*gesture.x)*center.xy;
    } else if (layoutKind == 3) {
        center.y += .5*sin(clock*1.2 + length(center.xz)) + gesture.z*traits.x + drums.x*.32*sin(length(center.xz)*2.);
    } else {
        center.x += .24*sin(center.z*.9 + clock) + gesture.x*.28*cos(center.z);
        center.y += .36*gesture.y*sin(center.x*2.+center.z) + .13*drums.y*sign(center.x);
    }
    return center;
}
void main() {
    vec4 traits = mix(old_style,style,progress);
    float t = clock * (.18 + .6*traits.x);
    vec3 p = position;
    n = normal;
    mat2 spin = rot(t + traits.y*TAU + gesture.x*(traits.w-.5));
    mat2 tilt = rot(t*.73 + traits.z*TAU);
    p.xz = spin*p.xz; n.xz = spin*n.xz;
    p.xy = tilt*p.xy; n.xy = tilt*n.xy;
    vec3 center = placement(model, style, kind);
    if (progress < 1.) {
        center = mix(placement(old_model, old_style, old_kind),center,progress);
        center.xy = rot(.31*sin(progress*3.141593)*(traits.y-.5))*center.xy;
    }
    amplitude = texture(audio,vec2(traits.w,.25)).r;
    float radius = mix(old_model.w, model.w, progress) * scale * (1. + amplitude*.24 + bands.y*.08 + drums.w*.12*traits.x);
    world = center + p*radius;
    local = position;
    tint = mix(hues.x,hues.y,traits.y)+.12*gesture.z+.045*drums.z*traits.z;
    gl_Position = vp * vec4(world,1.);
}
"""
SURFACE = GLSL + """
in vec3 n, local, world;
in float tint, amplitude;
uniform vec3 eye;
uniform float presence, pulse, clock;
out vec4 color;
void main() {
    vec3 N = normalize(n), V = normalize(eye-world);
    vec3 R = reflect(-V,N);
    float rim = pow(1.-clamp(abs(dot(N,V)),0.,1.),3.);
    float key = max(dot(N,normalize(vec3(-.4,.9,.5))),0.);
    float distanceFog = exp(-.114*max(0.,distance(eye,world)-4.8));
    vec3 ink = palette(tint+.07*local.y);
    vec3 edge = smoothstep(vec3(.75),vec3(.94),abs(local));
    float seams = max(edge.x*edge.y,max(edge.y*edge.z,edge.x*edge.z));
    float band = R.y+.34*sin(3.*R.x + 2.*R.z + clock*.44);
    float panel = exp(-abs(band-.52)*10.) + .76*exp(-abs(band+.35)*30.);
    float glint = pow(max(dot(R,normalize(vec3(.5,.75,.6))),0.),52.);
    float stripe = exp(-abs(local.y - .48*sin(clock+world.z*.36))*65.);
    vec3 lit = ink * (.048+.29*key+.12*amplitude);
    lit += (.32+.68*ink)*(panel*.94 + 2.2*glint);
    lit += palette(tint+.13+.2*rim) * (rim*.86 + seams*1.1 + stripe*.69) *
           (.62 + amplitude + pulse*.48) * presence;
    color = vec4(mix(vec3(.015,.012,.035),lit,distanceFog),1.);
}
"""
DOWNSAMPLE = GLSL + """
in vec2 uv;
uniform sampler2D source;
uniform bool extract;
out vec4 color;
vec3 sampleLight(vec2 p) {
    vec3 c = clamp(texture(source, p).rgb, 0., 6.);
    float peak = max(c.r, max(c.g, c.b));
    return extract ? c * smoothstep(.38, 1.15, peak) : c;
}
void main() {
    vec2 d = (extract ? .5 : .85) / vec2(textureSize(source, 0));
    vec3 light = sampleLight(uv-d) + sampleLight(uv+d) +
                 sampleLight(uv+vec2(d.x,-d.y)) + sampleLight(uv+vec2(-d.x,d.y));
    color = vec4(light * .25, 1.);
}
"""
UPSAMPLE = GLSL + """
in vec2 uv;
uniform sampler2D source;
out vec4 color;
void main() {
    vec2 d = .7 / vec2(textureSize(source, 0));
    vec3 light = texture(source, uv-d).rgb + texture(source, uv+d).rgb +
                 texture(source, uv+vec2(d.x,-d.y)).rgb + texture(source, uv+vec2(-d.x,d.y)).rgb;
    color = vec4(light * .25, 0.);
}
"""
# Finds hard stair steps by contrast and blends along them. Flat areas return at once.
SMOOTH = """
float edgeLuma(vec3 c) { float l = dot(c,vec3(.3,.59,.11)); return l/(1.+l); }
vec3 smoothEdges(sampler2D image, vec2 p) {
    vec2 px = 1./vec2(textureSize(image,0));
    vec3 c = max(texture(image,p).rgb,0.);
    float m = edgeLuma(c);
    float nw = edgeLuma(max(texture(image,p+vec2(-.5,-.5)*px).rgb,0.)), ne = edgeLuma(max(texture(image,p+vec2(.5,-.5)*px).rgb,0.));
    float sw = edgeLuma(max(texture(image,p+vec2(-.5,.5)*px).rgb,0.)), se = edgeLuma(max(texture(image,p+vec2(.5,.5)*px).rgb,0.));
    float lo = min(m,min(min(nw,ne),min(sw,se))), hi = max(m,max(max(nw,ne),max(sw,se)));
    if (hi-lo < max(.022,hi*.1)) return c;
    vec2 along = vec2(sw+se-nw-ne,nw+sw-ne-se);
    along /= min(abs(along.x),abs(along.y))+max((nw+ne+sw+se)*.03,.004);
    along = clamp(along,-6.,6.)*px;
    vec3 close = .5*(max(texture(image,p-along/6.).rgb,0.)+max(texture(image,p+along/6.).rgb,0.));
    vec3 far = .5*close+.25*(max(texture(image,p-along*.5).rgb,0.)+max(texture(image,p+along*.5).rgb,0.));
    float l = edgeLuma(far);
    return l < lo || l > hi ? close : far;
}
"""
# Enlarges a scene that was drawn small. A sharper filter keeps fine detail, and stays inside the range
# of the pixels around it so that bright edges get no halo.
UPSCALE = GLSL + SMOOTH + """
in vec2 uv;
uniform sampler2D image;
out vec4 color;
vec3 press(vec3 c) { return c/(1.+max(c.r,max(c.g,c.b))); }
void main() {
    vec2 size = vec2(textureSize(image,0)), px = 1./size, at = uv*size, mid = floor(at-.5)+.5, f = at-mid;
    vec3 c = press(smoothEdges(image,uv));
    // Catmull-Rom weights, in five bilinear reads.
    vec2 w0 = f*(-.5+f*(1.-.5*f)), w1 = 1.+f*f*(1.5*f-2.5), w2 = f*(.5+f*(2.-1.5*f)), w3 = f*f*(.5*f-.5), w12 = w1+w2;
    vec2 a = (mid-1.)*px, b = (mid+w2/w12)*px, d = (mid+2.)*px;
    vec3 n = press(max(texture(image,vec2(b.x,a.y)).rgb,0.)), s = press(max(texture(image,vec2(b.x,d.y)).rgb,0.));
    vec3 w = press(max(texture(image,vec2(a.x,b.y)).rgb,0.)), e = press(max(texture(image,vec2(d.x,b.y)).rgb,0.)), m = press(max(texture(image,b).rgb,0.));
    float kn = w12.x*w0.y, ks = w12.x*w3.y, kw = w0.x*w12.y, ke = w3.x*w12.y, km = w12.x*w12.y;
    vec3 sharp = (n*kn+s*ks+w*kw+e*ke+m*km)/(kn+ks+kw+ke+km);
    vec3 lo = min(m,min(min(n,s),min(w,e))), hi = max(m,max(max(n,s),max(w,e)));
    // Hard edges keep the smoothed colour. Gentle texture gets its contrast back.
    float range = dot(hi-lo,vec3(.3,.59,.11));
    vec3 detail = sharp+(sharp-.25*(n+s+w+e))*.9*smoothstep(.004,.02,range);
    c = clamp(mix(detail,c,smoothstep(.03,.09,range)),lo,hi);
    color = vec4(c/max(1.-max(c.r,max(c.g,c.b)),1e-3),1.);
}
"""
FEEDBACK = GLSL + SMOOTH + """
in vec2 uv;
uniform sampler2D scene, history;
uniform float onset, trail, sway;
uniform bool edges;
out vec4 color;
void main() {
    vec2 p = uv - .5;
    vec2 warped = rot(.003 + onset*.001 + .003*sway) * p / 1.005 + .5;
    vec3 prior = texture(history,warped).rgb * trail;
    vec3 fresh = edges ? smoothEdges(scene,uv) : max(texture(scene,uv).rgb, 0.);
    // Preserve display-referred midtones in existing packs and roll off HDR peaks.
    vec3 excess = max(fresh - .65, 0.);
    fresh = min(fresh,.65) + .35 * excess / (.35 + excess);
    float vignette = 1.-.25*smoothstep(.2,.68,length(p));
    // Fixed grain, a fraction of one 8-bit step, hides bands in dark gradients.
    float grain = fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))-.5;
    color = vec4(max(fresh*vignette + grain/255., prior), 1.);
}
"""
COMPOSE = GLSL + (Path(__file__).parent / "shaders" / "transitions.glsl").read_text(encoding="utf-8")
RACK = GLSL + (Path(__file__).parent / "shaders" / "rack.glsl").read_text(encoding="utf-8")
DISPLAY = GLSL + """
in vec2 uv;
uniform sampler2D image, outgoing;
uniform float blend;
out vec4 color;
void main() { color = mix(texture(outgoing,uv), texture(image,uv), blend); }
"""
PRESET_HEADER = GLSL + """
in vec2 uv;
uniform vec2 resolution;
uniform float time, delta, age, pulse, transient, bpm, phase, seed;
uniform float bar_phase, phrase_phase, phrase_confidence;
uniform vec4 drums;
uniform vec3 gesture;
uniform vec3 powers, power_age;
uniform float melody_hz, melody_confidence, beat_confidence;
uniform bool beat, onset, gentle;
uniform vec3 bands;
uniform vec4 knobs;
uniform sampler2D audio, history;
out vec4 color;
float spectrum(float x) { return texture(audio,vec2(clamp(x,0.,1.),.25)).r; }
float waveform(float x) { return texture(audio,vec2(clamp(x,0.,1.),.75)).r; }
"""
PRESET_FOOTER = "\nvoid main() { color = vec4(max(render(uv),vec3(0)),1); }\n"
LABEL = GLSL + """
out vec2 uv;
uniform mat4 transform;
uniform vec3 anchor;
uniform vec2 size;
void main() {
    uv = vec2(gl_VertexID & 1, (gl_VertexID >> 1) & 1);
    gl_Position = transform * vec4(anchor + vec3((uv-.5)*size, 0.),1.);
}
"""
INK = GLSL + """
in vec2 uv;
uniform sampler2D image;
uniform float opacity;
out vec4 color;
void main() {
    vec4 text = texture(image,uv);
    color = vec4(text.rgb,text.a*opacity);
}
"""


def camera(eye, target, aspect):
    fwd = target - eye
    fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, [0, 1, 0])
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    view = np.eye(4)
    view[:3, :3] = [right, up, -fwd]
    view[:3, 3] = -view[:3, :3] @ eye
    f = 1 / math.tan(math.radians(54) / 2)
    depth = 90 - .1
    projection = np.array([[f/aspect, 0, 0, 0], [0, f, 0, 0],
                           [0, 0, -(90+.1)/depth, -18/depth], [0, 0, -1, 0]])
    return projection @ view


class ShaderPreset:
    def __init__(self, ctx, path):
        code = path.read_text(encoding="utf-8")
        self.program = ctx.program(vertex_shader=QUAD,
                                   fragment_shader=PRESET_HEADER + "\n#line 1\n" + code + PRESET_FOOTER)
        try:
            self.vao = ctx.vertex_array(self.program, [])
        except gl.Error:
            self.program.release()
            raise

    def draw(self, frame, target, history, audio):
        audio.use(0)
        history.use(1)
        kit.set_frame(self.program, frame, history=1)
        self.vao.render(vertices=3)

    def release(self):
        self.vao.release()
        self.program.release()


def unload_module(name):
    for key in tuple(sys.modules):
        if key == name or key.startswith(name + "."):
            sys.modules.pop(key, None)


class PythonPreset:
    def __init__(self, ctx, path):
        self.name = "_prism_preset_" + uuid4().hex
        module = ModuleType(self.name)
        module.__file__ = str(path)
        module.__package__ = self.name
        module.__path__ = [str(path.parent)]
        sys.modules[self.name] = module
        try:
            exec(compile(path.read_bytes(), str(path), "exec"), module.__dict__)
            create = getattr(module, "create", None)
            if not callable(create):
                raise TypeError("Python preset must define create(ctx, folder)")
            self.instance = create(ctx, path.parent)
            release = getattr(self.instance, "release", None)
            if not callable(release):
                raise TypeError("create() must return an object with release()")
            if not callable(getattr(self.instance, "draw", None)):
                release()
                raise TypeError("create() must return an object with draw()")
        except BaseException:
            unload_module(self.name)
            raise

    def draw(self, frame, target, history, audio):
        self.instance.draw(frame, target, history, audio)

    @property
    def status(self):
        return getattr(self.instance, "status", None)

    def release(self):
        try:
            self.instance.release()
        finally:
            unload_module(self.name)


@dataclass
class Tail:
    preset: Preset
    effect: object
    frame: object


class Visualizer:
    def __init__(self, render_scale=1., transition_style="auto"):
        self.transitions = Transitions(transition_style)
        self.mix_style = None
        self.mix_energy = 0.
        self.tail = None
        self.previous_frame = None
        self.previous_preset = None
        self.from_scene = None
        self.shape_mix = 1.
        self.geometry_mix = False
        self.prism = Preset(WORLDS_ID, "Prism Worlds", "worlds")
        self.tail_low = None
        self.layer = None
        self.layer_low = None
        self.layer_fresh = False
        self.rack = RackState()
        self.capture = None
        self.quality = 1.
        self.render_scale = render_scale
        self.low = None
        self.upscaled = False
        self.ctx = gl.create_context()
        self.ctx.blend_func = (gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA)
        self.objects = self.ctx.program(vertex_shader=OBJECT, fragment_shader=SURFACE)
        self.label = self.ctx.program(vertex_shader=LABEL, fragment_shader=INK)
        self.label_vao = self.ctx.vertex_array(self.label, [])
        self.space, self.feedback, self.display, self.down, self.up, self.compose, self.rack_vao, self.upscale = [
            self.ctx.vertex_array(self.ctx.program(vertex_shader=QUAD, fragment_shader=fragment), [])
            for fragment in (SPACE, FEEDBACK, DISPLAY, DOWNSAMPLE, UPSAMPLE, COMPOSE, RACK, UPSCALE)
        ]
        self.feedback.program["history"] = 1
        self.display.program["outgoing"] = 1
        self.compose.program["outgoing"] = 1
        self.compose.program["halo"] = 2
        self.rack_vao.program["layer"] = 1
        self.rack_vao.program["audio"] = 2
        self.glow = []
        self.meshes = []
        for mesh in (cube(), diamond(), tube(), tube(knot=True)):
            vertices = self.ctx.buffer(mesh.tobytes())
            instances = self.ctx.buffer(reserve=240 * 64, dynamic=True)
            vao = self.ctx.vertex_array(self.objects, [(vertices, "3f 3f", "position", "normal"),
                                                       (instances, "4f 4f 4f 4f /i", "model", "style", "old_model", "old_style")])
            self.meshes.append((instances, vao))
        self.small_font = pg.font.Font(None, 29)
        self.output_size = None
        self.hud = None
        self.hud_text = None
        self.monitor_tex = None
        self.help_tex = None
        self.gallery_tex = None
        self.preset = None
        self.effect = None
        self.error = None
        self.has_frame = self.transition = False
        self.audio = self.ctx.texture((AUDIO_WIDTH, 2), 1, dtype="f4")
        self.audio.repeat_x = self.audio.repeat_y = False

    @property
    def active(self):
        return self.preset.id if self.preset else WORLDS_ID

    @property
    def status(self):
        """Optional one-line HUD note from the active preset (world presets report the camera)."""
        status = getattr(self.effect, "status", None)
        return status if isinstance(status, str) else None

    @property
    def name(self):
        return self.preset.title if self.preset else self.scene.title

    @property
    def abilities(self):
        return (self.preset or self.prism).abilities or HOST_ABILITIES

    @property
    def host_powered(self):
        """Whether the host performs the abilities because the scene declares none."""
        return (self.preset or self.prism).abilities is None

    def report(self, action, preset, exc):
        self.error = f"{preset.id}: {action} failed"
        print(f"{self.error} ({preset.path}): {exc}", file=sys.stderr)
        if preset.kind == "python":
            traceback.print_exception(exc)

    def _dispose(self, effect, preset):
        if effect is not None:
            try:
                effect.release()
            except Exception as exc:
                self.report("release", preset, exc)

    def _end_transition(self):
        if self.tail:
            self._dispose(self.tail.effect, self.tail.preset)
            self.tail = None
        self.transition = False

    def fuse(self, preset, seed=0.):
        """Run a second scene and blend it over the main one. Pass None to remove it."""
        if preset is None:
            layer, self.layer = self.layer, None
            if layer:
                self._dispose(layer.effect, layer.preset)
            return True
        try:
            effect = self._load(preset, seed)
        except Exception as exc:
            self.report("load", preset, exc)
            return False
        self.fuse(None)
        self.layer = Tail(preset, effect, None)
        self.layer_seed = seed
        self.layer_fresh = True
        return True

    def release_effect(self):
        self._end_transition()
        self.fuse(None)
        self._dispose(self.effect, self.preset)
        self.effect = None

    def _load(self, preset, seed):
        if preset.kind == "shader":
            return ShaderPreset(self.ctx, preset.path)
        if preset.kind == "python":
            return PythonPreset(self.ctx, preset.path)
        if preset.kind == "world":
            return worldgl.from_file(self.ctx, preset.path, seed)
        return None

    def activate(self, preset, seed=0.):
        try:
            effect = self._load(preset, seed)
        except Exception as exc:
            self.report("load", preset, exc)
            return False
        self.error = None
        interrupted = self.transition
        self._end_transition()
        self.from_scene = (self.scene if self.has_frame and not interrupted and
                           self.effect is None and effect is None else None)
        self.previous_preset = self.preset or self.prism
        self.mix_style = None
        # An interrupted mix must begin at the visible composite. Do not retain
        # a chain of effects if the performer hits Take several times in a row.
        if self.has_frame and not interrupted and (self.effect is not None or effect is not None):
            self.tail = Tail(self.previous_preset, self.effect, self.previous_frame)
            self.ctx.copy_framebuffer(self.tail_history, self.history[self.front])
        else:
            self._dispose(self.effect, self.preset)
        self.effect = effect
        self.preset = preset if effect is not None else None
        self.transition = self.has_frame
        if self.transition:
            self.ctx.copy_framebuffer(self.frozen, self.composed)
        if self.output_size is not None:
            self.ctx.scissor = None
            for target in self.history:
                target.clear()
        return True

    def _texture(self, font, text, color):
        pixels = font.render(text, True, color)
        return self.ctx.texture(pixels.get_size(), 4, pg.image.tobytes(pixels, "RGBA", True))

    def set_scene(self, scene):
        self.scene = scene
        self.counts = []
        # Pair like meshes across layouts. Excess instances grow from or
        # shrink to zero instead of popping when a new layout has fewer.
        for (buffer, _), data, old in zip(self.meshes, scene.instances, (self.from_scene or scene).instances):
            count = max(len(data), len(old))
            self.counts.append(count)
            if count:
                paired = np.zeros((count, 16), "f4")
                paired[:len(data), :8] = data
                paired[:len(old), 8:] = old
                paired[len(data):, :3] = old[len(data):, :3]
                paired[len(old):, 8:11] = data[len(old):, :3]
                buffer.write(paired.tobytes())

    def _low_target(self, scale):
        size = max(1, round(self.size[0] * scale)), max(1, round(self.size[1] * scale))
        if self.low is None or self.low.size != size:
            self._release_low()
            texture = self.ctx.texture(size, 4, dtype="f2")
            texture.repeat_x = texture.repeat_y = False
            self.low = self.ctx.framebuffer([texture], self.ctx.depth_renderbuffer(size))
        return self.low

    def _release_low(self):
        if self.low is not None:
            for obj in (*self.low.color_attachments, self.low.depth_attachment, self.low):
                obj.release()
            self.low = None

    def resize(self, width, height):
        if (width, height) == self.output_size:
            return
        self._release_low()
        self.low, self.tail_low = self.tail_low, None
        self._release_low()
        self.low, self.layer_low = self.layer_low, None
        self._release_low()
        if self.output_size is not None:
            for level in self.glow:
                level.color_attachments[0].release()
                level.release()
            self.glow.clear()
            self._end_transition()
            for obj in (self.layer_target, self.layer_tex, self.layer_history, self.layer_past, self.tail_history, self.tail_tex, self.target, *self.history, self.frozen, self.composed, self.scene_tex,
                        *self.history_tex, self.freeze_tex, self.mix_tex, self.depth):
                obj.release()
        self.output_size = (width, height)
        scale = min(1., 1920/width, 1080/height)
        self.size = max(1, round(width*scale)), max(1, round(height*scale))
        self.scene_tex = self.ctx.texture(self.size, 4, dtype="f2")
        for step in range(1, 6):
            dims = tuple(max(1, n >> step) for n in self.size)
            tex = self.ctx.texture(dims, 4, dtype="f2")
            tex.repeat_x = tex.repeat_y = False
            self.glow.append(self.ctx.framebuffer([tex]))
        first, second, self.freeze_tex, self.mix_tex = [
            self.ctx.texture(self.size, 4) for _ in range(4)]
        self.history_tex = (first, second)
        self.tail_tex = self.ctx.texture(self.size, 4)
        self.tail_tex.repeat_x = self.tail_tex.repeat_y = False
        self.tail_history = self.ctx.framebuffer([self.tail_tex])
        self.layer_tex, self.layer_past = self.ctx.texture(self.size, 4), self.ctx.texture(self.size, 4)
        for tex in (self.layer_tex, self.layer_past):
            tex.repeat_x = tex.repeat_y = False
        self.layer_target = self.ctx.framebuffer([self.layer_tex])
        self.layer_history = self.ctx.framebuffer([self.layer_past])
        self.layer_fresh = True
        for tex in (self.scene_tex, *self.history_tex, self.freeze_tex, self.mix_tex):
            tex.repeat_x = tex.repeat_y = False
        self.depth = self.ctx.depth_renderbuffer(self.size)
        self.target = self.ctx.framebuffer([self.scene_tex], self.depth)
        self.history = [self.ctx.framebuffer([tex]) for tex in self.history_tex]
        self.frozen = self.ctx.framebuffer([self.freeze_tex])
        self.composed = self.ctx.framebuffer([self.mix_tex])
        for target in self.history:
            target.clear()
        self.front = 0
        self.has_frame = self.transition = False

    def _bloom(self):
        # Accumulate wide halos back into the narrower ones, outside feedback.
        source = self.scene_tex
        for level in self.glow:
            level.use()
            source.use(0)
            self.down.program["extract"] = source is self.scene_tex
            self.down.render(vertices=3)
            source = level.color_attachments[0]
        self.ctx.enable(gl.BLEND)
        self.ctx.blend_func = gl.ONE, gl.ONE
        for level in reversed(self.glow[:-1]):
            level.use()
            source.use(0)
            self.up.render(vertices=3)
            source = level.color_attachments[0]
        self.ctx.disable(gl.BLEND)
        self.ctx.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA

    def text(self, texture, transform, anchor, size, opacity):
        texture.use(0)
        self.label["transform"].write(transform.T.astype("f4").tobytes())
        self.label["anchor"] = anchor
        self.label["size"] = size
        self.label["opacity"] = opacity
        self.label_vao.render(gl.TRIANGLE_STRIP, vertices=4)

    def draw_world(self, frame):
        ctx = self.ctx
        width, height = frame.size
        aspect = width / height
        clock, bands, pulse = frame.time, frame.bands, frame.pulse
        presence = 2.*frame.knobs[3]
        origin = self.from_scene or self.scene
        hues = tuple(a + self.shape_mix*(b-a) + frame.knobs[2] - .5
                     for a, b in zip(origin.palette, self.scene.palette))
        self.objects["old_kind"] = origin.kind
        self.objects["progress"] = self.shape_mix
        self.objects["gesture"] = (frame.sway*2.*frame.knobs[1], frame.motif, frame.melody)
        self.objects["drums"] = (frame.kick, frame.snare, frame.hat, frame.sub)
        self.audio.use(0)
        self.objects["audio"] = 0
        self.objects["scale"] = .55 + .9*frame.knobs[0]
        for key, value in (("hues", hues), ("bands", bands), ("clock", clock),
                           ("aspect", aspect), ("kind", self.scene.kind), ("presence", presence)):
            self.space.program[key] = value
        self.space.render(vertices=3)

        ctx.enable(gl.DEPTH_TEST | gl.BLEND)
        eye = np.array([.85*math.sin(clock*.29), .45*math.cos(clock*.32), 7.1])
        vp = camera(eye, np.array([0., 0., -2.]), aspect)
        self.objects["vp"].write(vp.T.astype("f4").tobytes())
        for key, value in (("hues", hues), ("bands", bands), ("eye", tuple(eye)),
                           ("pulse", pulse), ("presence", presence), ("clock", clock),
                           ("kind", self.scene.kind)):
            self.objects[key] = value
        for (_, vao), count in zip(self.meshes, self.counts):
            if count:
                vao.render(instances=count)

    def _source(self, frame, preset, effect, prior, outgoing=False):
        ctx = self.ctx
        self.target.use()
        ctx.scissor = None
        ctx.wireframe = False
        ctx.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA
        self.target.clear(depth=1.)
        ctx.enable_only(0)
        scale = max(.2, preset.scale * self.render_scale * self.quality * (.65 if outgoing else 1.))
        self.upscaled = effect is not None and scale < .999
        if effect is None:
            self.draw_world(frame)
        elif self.upscaled:
            low = self._low_target(scale)
            low.use()
            low.clear(depth=1.)
            effect.draw(replace(frame, size=low.size), low, prior, self.audio)
            ctx.enable_only(0)
            self.target.use()
            low.color_attachments[0].use(0)
            self.upscale.render(vertices=3)
        else:
            effect.draw(frame, self.target, prior, self.audio)
        if (error := ctx.error) != "GL_NO_ERROR":
            raise RuntimeError(error)

    def _finish(self, frame, preset, prior, back, destination, mix):
        ctx = self.ctx
        ctx.enable_only(0)
        ctx.wireframe = False
        ctx.scissor = None
        self.history[back].use()
        self.scene_tex.use(0)
        prior.use(1)
        trails = not frame.gentle and preset.trails
        decay = .042 if preset.kind == "worlds" else .09
        self.feedback.program["trail"] = (.5 ** (frame.delta / decay)) if trails else 0.
        self.feedback.program["sway"] = frame.sway if trails else 0.
        self.feedback.program["edges"] = not self.upscaled  # the upscaler has smoothed them already
        self.feedback.program["onset"] = frame.transient if trails else 0.
        self.feedback.render(vertices=3)
        if preset.bloom:
            self._bloom()
        destination.use()
        (self.glow[0].color_attachments[0] if preset.bloom else self.scene_tex).use(2)
        self.history_tex[back].use(0)
        (self.freeze_tex if mix < 1. else self.history_tex[back]).use(1)
        program = self.compose.program
        program["gain"] = (.083 if frame.gentle else .13) if preset.bloom else 0.
        program["blend"] = mix
        program["mode"] = STYLES.index(self.mix_style) if mix < 1. and not frame.gentle else 0
        program["variant"] = frame.seed
        program["aspect"] = self.size[0]/self.size[1]
        program["energy"] = self.mix_energy
        self.compose.render(vertices=3)

    def _advance_tail(self, frame, back):
        old = self.tail
        previous = old.frame
        old.frame = replace(frame, seed=previous.seed, age=previous.age+frame.delta,
                            knobs=previous.knobs, camera=previous.camera)
        self.low, self.tail_low = self.tail_low, self.low
        try:
            self._source(old.frame, old.preset, old.effect, self.tail_tex, outgoing=True)
            self._finish(old.frame, old.preset, self.tail_tex, back, self.frozen, 1.)
            self.ctx.copy_framebuffer(self.tail_history, self.history[back])
        except Exception as exc:
            # Keep the last good frame if an outgoing plugin stops rendering.
            self.report("outgoing draw", old.preset, exc)
            self._dispose(old.effect, old.preset)
            self.tail = None
        finally:
            self.low, self.tail_low = self.tail_low, self.low

    def _advance_layer(self, frame, back):
        """Draw the fused scene with its own history at reduced resolution."""
        layer = self.layer
        if self.layer_fresh:
            self.layer_target.clear()
            self.layer_history.clear()
            self.layer_fresh = False
        frame = replace(frame, seed=self.layer_seed)
        self.low, self.layer_low = self.layer_low, self.low
        try:
            self._source(frame, layer.preset, layer.effect, self.layer_past, outgoing=True)
            self._finish(frame, layer.preset, self.layer_past, back, self.layer_target, 1.)
            self.ctx.copy_framebuffer(self.layer_history, self.history[back])
        except Exception as exc:
            self.report("fused draw", layer.preset, exc)
            self.fuse(None)
        finally:
            self.low, self.layer_low = self.layer_low, self.low

    def _present(self, frame, width, height):
        """Copy the finished picture to the window through the effects rack."""
        self.ctx.enable_only(0)
        rack = self.rack
        powers = frame.powers if self.host_powered else (0., 0., 0.)
        layered = rack.layer_mix > 0.
        self.mix_tex.use(0)
        if not (layered or rack.lens or rack.look or rack.lens_mix < 1. or rack.look_mix < 1. or max(powers[:2]) > 0.):
            self.mix_tex.use(1)
            self.display.program["blend"] = 1.
            self.display.render(vertices=3)
            return
        self.layer_tex.use(1)
        self.audio.use(2)
        kit.set_uniforms(
            self.rack_vao.program, aspect=width/height, time=frame.time, gesture=(frame.sway, frame.motif, frame.melody),
            drums=(frame.kick, frame.snare, frame.hat, frame.sub), gentle=frame.gentle, powers=powers,
            power_age=frame.power_age, lens=rack.lens, previous_lens=rack.previous_lens, lens_mix=rack.lens_mix,
            amount=rack.amount, look=rack.look, previous_look=rack.previous_look, look_mix=rack.look_mix,
            fusion=rack.fusion, layer_mix=rack.layer_mix)
        self.rack_vao.render(vertices=3)

    def picture(self, frame):
        """The finished picture without overlays, as (size, RGB bytes) with the bottom row first."""
        # Render it again off screen: the window's own framebuffer cannot be read portably.
        width, height = self.output_size
        texture = self.ctx.texture((width, height), 3)
        target = self.ctx.framebuffer([texture])
        try:
            target.use()
            self._present(frame, width, height)
            return (width, height), target.read(components=3, alignment=1)
        finally:
            self.ctx.screen.use()
            self.ctx.viewport = (0, 0, width, height)
            target.release()
            texture.release()

    def screenshot(self, path, frame):
        size, pixels = self.picture(frame)
        path.parent.mkdir(parents=True, exist_ok=True)
        pg.image.save(pg.transform.flip(pg.image.frombytes(pixels, size, "RGB"), False, True), str(path))

    def draw_help(self):
        if self.help_tex is None:
            from controls import help_panel
            panel = help_panel()
            self.help_tex = self.ctx.texture(panel.get_size(), 4, pg.image.tobytes(panel, "RGBA", True))
            self.help_tex.build_mipmaps()
        w, h = self.output_size
        scale = min(.95*w/self.help_tex.width, .93*h/self.help_tex.height)
        size = (2*scale*self.help_tex.width/w, 2*scale*self.help_tex.height/h)
        self.ctx.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA
        self.ctx.enable(gl.BLEND)
        self.text(self.help_tex, np.eye(4), (0., 0., 0.), size, 1.)

    def draw_gallery(self, gallery):
        """Show the scene browser, uploading its picture only when something changed."""
        size = self.output_size
        if self.gallery_tex is None or self.gallery_tex.size != size:
            if self.gallery_tex is not None:
                self.gallery_tex.release()
            self.gallery_tex = self.ctx.texture(size, 4)
            gallery.dirty = True
        if gallery.dirty:
            self.gallery_tex.write(pg.image.tobytes(gallery.picture(size), "RGBA", True))
        self.ctx.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA
        self.ctx.enable(gl.BLEND)
        self.text(self.gallery_tex, np.eye(4), (0., 0., 0.), (2., 2.), 1.)

    def draw_monitor(self, signal):
        """Show the detector output before motion controls change it."""
        colors = ("#66ede3", "#ff8674", "#ffc171", "#78d0ff", "#ba94ff", "#ff91d9")
        if self.monitor_tex is None:
            self.monitor_font = pg.font.Font(None, 20)
            self.monitor_plate = pg.Surface((780, 49), pg.SRCALPHA)
            pg.draw.rect(self.monitor_plate, (8, 11, 24, 216), self.monitor_plate.get_rect(), border_radius=10)
            labels = ("TEMPO", "KICK", "SNARE", "HI-HAT", "SUB", "PITCH")
            for i, label in enumerate(labels):
                x = i*130 + 12
                self.monitor_plate.blit(self.monitor_font.render(label, True, colors[i]), (x, 9))
                pg.draw.rect(self.monitor_plate, "#34374a", (x, 30, 106, 6), border_radius=3)
            self.monitor_tex = self.ctx.texture(self.monitor_plate.get_size(), 4)
        plate = self.monitor_plate.copy()
        tempo = f"{signal.bpm:.0f}" if signal.bpm else "--"
        pitch = f"{signal.melody_hz:.0f} Hz" if signal.melody_confidence >= .25 and signal.melody_hz else "--"
        for right, value in ((118, tempo), (768, pitch)):
            text = self.monitor_font.render(value, True, "white")
            plate.blit(text, (right - text.get_width(), 9))
        levels = (signal.confidence if signal.bpm else 0., signal.kick, signal.snare,
                  signal.hat, signal.sub, signal.melody_confidence)
        for i, level in enumerate(levels):
            pg.draw.rect(plate, colors[i], (12+i*130, 30, round(106*min(1., level)), 6), border_radius=3)
        self.monitor_tex.write(pg.image.tobytes(plate, "RGBA", True))
        w, h = self.output_size
        scale = min(1., .96*w/plate.get_width(), .15*h/plate.get_height())
        size = (2*scale*plate.get_width()/w, 2*scale*plate.get_height()/h)
        self.ctx.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA
        self.ctx.enable(gl.BLEND)
        self.text(self.monitor_tex, np.eye(4), (0., .96-size[1]/2, 0.), size, 1.)

    def draw(self, frame, audio_data, hud, mix, blackout):
        ctx = self.ctx
        width, height = self.output_size
        aspect = width / height
        frame = replace(frame, size=self.size)
        if audio_data is not None:
            self.audio.write(audio_data.tobytes())
        back = 1 - self.front
        if not self.transition or mix >= 1.:
            self._end_transition()
            mix = 1.
        elif self.mix_style is None:
            self.geometry_mix = bool(self.from_scene and self.transitions.style in ("auto", "morph")
                                     and not frame.gentle)
            self.mix_style = ("morph" if self.geometry_mix else
                              self.transitions.choose(self.previous_preset, self.preset or self.prism, frame))
            self.mix_energy = min(1., frame.sub + frame.hat*.5 + frame.bands[1]*.6)
        self.shape_mix = 1.
        if self.transition and self.geometry_mix:
            self.shape_mix = mix
            # The vertex stage is the transition. Only bridge the old feedback at the start.
            mix = min(1., mix*9.)
        if self.tail and mix > 0.:
            self._advance_tail(frame, back)
        if self.layer:
            self._advance_layer(frame, back)
        prior = self.history_tex[self.front]
        try:
            self._source(frame, self.preset or self.prism, self.effect, prior)
        except Exception as exc:
            if self.preset is None:
                raise
            self.report("draw", self.preset, exc)
            self.release_effect()
            self.preset = None
            mix = 1.
            self._source(frame, self.prism, None, prior)
        self._finish(frame, self.preset or self.prism, prior, back, self.composed, mix)
        self.front = back
        self.previous_frame = frame
        self.has_frame = True
        ctx.screen.use()
        ctx.viewport = (0, 0, width, height)
        if blackout:
            ctx.screen.clear()
            return
        self._present(frame, width, height)
        if self.capture is not None:
            path, self.capture = self.capture, None
            try:
                self.screenshot(path, frame)
                print(f"Saved {path}", flush=True)
            except (OSError, pg.error) as exc:
                print(f"Could not save {path}: {exc}", file=sys.stderr)
        if hud is not None:
            if self.error:
                hud = f"{self.error} | {hud}"
            if hud != self.hud_text:
                if self.hud is not None:
                    self.hud.release()
                self.hud = self._texture(self.small_font, hud, (198, 218, 239))
                self.hud_text = hud
            ctx.blend_func = (gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA)
            ctx.enable(gl.BLEND)
            text_width = min(1.93, 2*self.hud.width/width)
            text_height = text_width * aspect * self.hud.height / self.hud.width
            self.text(self.hud, np.eye(4), (-.97 + text_width/2, -.93 + text_height/2, 0.),
                      (text_width, text_height), .87)
