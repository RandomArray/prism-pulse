"""Gray-Scott reaction-diffusion, grown live on the GPU and lit as an iridescent reef."""

import math

import moderngl as gl
import numpy as np

import kit

SIZE = 512, 288

REACT = kit.FRAME_GLSL + """
in vec2 uv;
uniform sampler2D past;
uniform vec4 drops[4];
uniform bool sow;
out vec4 color;
float grid(vec2 p) { vec3 q=fract(p.xyx*vec3(.1031,.103,.0973)); q+=dot(q,q.yzx+31.32); return fract((q.x+q.y)*q.z); }
void main() {
    vec2 px = 1./vec2(textureSize(past,0));
    vec2 aspect = vec2(px.y/px.x,1.);
    vec2 p = (uv-.5)*aspect;
    if (sow) {
        float spot = 0.;
        vec2 c = floor(p*13.), f = fract(p*13.)-.5;
        spot = step(.68,grid(c+floor(seed*91.)))*smoothstep(.3,.2,length(f));
        color = vec4(1.-.5*spot,.27*spot,0.,1.);
        return;
    }
    // A slow current carries the colony. The tide ability turns it into a vortex.
    vec2 drift = .00022*vec2(sin(p.y*5.+time*.3),cos(p.x*4.-time*.25))+.00012*gesture.x*vec2(-p.y,p.x);
    drift += powers.z*.0042*vec2(-p.y,p.x)*exp(-dot(p,p)*2.5);
    vec2 at = uv-drift/aspect;
    vec2 c = texture(past,at).xy;
    vec2 lap = -c;
    lap += .2*(texture(past,at+vec2(px.x,0.)).xy+texture(past,at-vec2(px.x,0.)).xy
              +texture(past,at+vec2(0.,px.y)).xy+texture(past,at-vec2(0.,px.y)).xy);
    lap += .05*(texture(past,at+px).xy+texture(past,at-px).xy
               +texture(past,at+vec2(px.x,-px.y)).xy+texture(past,at+vec2(-px.x,px.y)).xy);
    // Feed and kill rates wander along the living edge of the parameter map.
    float zone = .5+.5*sin(p.x*2.1+time*.06+seed*9.)*cos(p.y*2.7-time*.05);
    float species = clamp(knobs.y+.3*(zone-.5)+.45*powers.y*sin(power_age.y*2.),0.,1.);
    float feed = mix(.0295,.0545,species), kill = mix(.0567,.0622,species);
    kill -= .0011*drums.w;
    float rate = c.x*c.y*c.y;
    float a = c.x+.98*(lap.x-rate+feed*(1.-c.x));
    float b = c.y+.98*(.5*lap.y+rate-(feed+kill)*c.y);
    for (int i=0;i<4;i++) {
        float d = length(p-drops[i].xy);
        b = max(b,drops[i].w*.32*smoothstep(drops[i].z,drops[i].z*.4,d));
    }
    color = vec4(clamp(a,0.,1.),clamp(b,0.,1.),0.,1.);
}
"""
LIGHT = kit.FRAME_GLSL + """
in vec2 uv;
uniform sampler2D past;
out vec4 color;
float height(vec2 p) { return smoothstep(.02,.36,texture(past,p).y); }
void main() {
    vec2 aspect = vec2(resolution.x/resolution.y,1.);
    vec2 p = (uv-.5)*aspect;
    // Drift slowly over the reef.
    vec2 at = .5+rot(.12*sin(time*.05))*p*(.8+.05*sin(time*.07))/aspect;
    vec2 e = vec2(1.3)/vec2(textureSize(past,0));
    float h = height(at);
    vec2 g = vec2(height(at+vec2(e.x,0.))-height(at-vec2(e.x,0.)),height(at+vec2(0.,e.y))-height(at-vec2(0.,e.y)));
    float wide = height(at+e*5.)+height(at-e*5.)+height(at+e*vec2(5.,-5.))+height(at-e*vec2(5.,-5.));
    vec3 n = normalize(vec3(-g*(.9+2.6*knobs.w),1.));
    vec3 lamp = normalize(vec3(.7*cos(time*.21),.7*sin(time*.21),.75));
    vec3 v = normalize(vec3(-p*.5,1.));
    float dl = max(dot(n,lamp),0.);
    float spec = pow(max(dot(reflect(-lamp,n),v),0.),38.);
    float rim = pow(1.-n.z,1.4);
    float r = length(p);
    float band = spectrum(clamp(r*.85,0.,1.));
    float hue = seed+knobs.z+.32*h+.2*r-.03*time+.1*gesture.z;
    vec3 deep = palette(hue+.42)*.055+vec3(.0,.008,.02);
    vec3 flesh = palette(hue)*(.2+.75*dl);
    vec3 c = mix(deep,flesh,smoothstep(.12,.7,h));
    // Thin-film color slides across the slopes, and tips glow with the spectrum.
    c += palette(hue+.35+rim*1.6)*rim*(.42+.9*band);
    c += spec*vec3(1.,.95,.88)*(.55+.8*drums.z);
    c *= .5+.5*smoothstep(3.6,.8,wide-h);
    float edge = exp(-abs(h-.5)*11.);
    float ring = exp(-abs(r-phase*1.1)*13.)*(1.-phase)*drums.x;
    c += palette(hue+.62)*edge*(.12+1.5*band+1.1*ring+.8*powers.x);
    c += palette(hue+.2)*pow(h,4.)*(.25*drums.w+.9*powers.y);
    color = vec4(c*(1.-.4*r*r),1.);
}
"""


class Coral:
    def __init__(self, ctx, folder):
        self.ctx = ctx
        self.gl = kit.Resources(ctx)
        try:
            self.react, self.light = self.gl.screen(REACT), self.gl.screen(LIGHT)
            self.pair = [self.gl.surface(SIZE, dtype="f4", repeat=True) for _ in range(2)]
        except BaseException:
            self.release()
            raise
        self.sown = False
        self.random = None
        self.quiet = 0.

    def draw(self, frame, target, history, audio):
        audio.use(0)
        aspect = SIZE[0] / SIZE[1]
        if self.random is None:
            self.random = np.random.default_rng(int(frame.seed * (1 << 30)))
        drops = np.zeros((4, 4), "f4")
        rng = self.random
        if frame.beat:
            drops[0] = (*(rng.uniform(-.5, .5, 2) * (aspect, 1)), .02 + .03 * frame.kick, 1)
        if frame.power_age[0] < .5:
            angle = frame.power_age[0] * 9 + np.arange(3) * math.tau / 3
            reach = .1 + frame.power_age[0] * .8
            drops[1:, 0], drops[1:, 1] = np.cos(angle) * reach, np.sin(angle) * reach
            drops[1:, 2:] = (.035, 1)
        program = self.react.program
        steps = 2 if frame.gentle else 5 + round(8 * frame.knobs[0])
        if not self.sown:
            steps = 260  # Start with an established colony instead of a blank dish.
        for step in range(steps):
            kit.set_frame(program, frame, past=1, sow=not self.sown)
            program["drops"].write((drops if step < 2 else drops * 0).astype("f4").tobytes())
            self.sown = True
            self.pair[0].color_attachments[0].use(1)
            self.pair[1].use()
            self.react.render(vertices=3)
            self.pair.reverse()
        target.use()
        self.pair[0].color_attachments[0].use(1)
        kit.set_frame(self.light.program, frame, past=1)
        self.light.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return Coral(ctx, folder)
