"""Wet paint in a real fluid simulation: drops push each other aside and currents comb them into marble."""

import math

import moderngl as gl

import kit

GRID, PAINT, WIDE = (256, 144), (1536, 864), 16 / 9
DROPS = 6
# Each set: two darks, two colours and a light one.
SETS = (((.012, .02, .06), (.02, .13, .2), (.9, .2, .1), (.05, .42, .5), (.92, .82, .62)),
        ((.03, .012, .05), (.16, .03, .2), (.85, .1, .3), (.98, .48, .12), (.9, .86, .84)),
        ((.01, .035, .04), (.02, .2, .2), (.1, .55, .45), (.88, .3, .22), (.93, .88, .72)),
        ((.015, .015, .035), (.05, .08, .34), (.2, .3, .85), (.75, .2, .55), (.86, .9, .95)))

FLUID = kit.FRAME_GLSL + kit.LISTEN_GLSL + """
in vec2 uv;
out vec4 color;
uniform float dt, s_, whirl;
uniform sampler2D flow, press, paint;
const float WIDE = 16./9.;
vec2 cell = 1./vec2(textureSize(flow,0));
vec2 speed(vec2 u) { return texture(flow,u).xy; }
"""
# Carry the current along itself, then stir it.
STIR = FLUID + """
uniform vec4 spoons[5];     // where each spoon is and how it moves
float curl(vec2 u) { return speed(u+vec2(cell.x,0.)).y-speed(u-vec2(cell.x,0.)).y-speed(u+vec2(0.,cell.y)).x+speed(u-vec2(0.,cell.y)).x; }
void main() {
    vec2 p = uv*vec2(WIDE,1.), v = speed(uv-speed(uv)*dt/vec2(WIDE,1.))*exp(-dt*.22);
    float w = curl(uv); vec2 g = vec2(abs(curl(uv+vec2(cell.x,0.)))-abs(curl(uv-vec2(cell.x,0.))),abs(curl(uv+vec2(0.,cell.y)))-abs(curl(uv-vec2(0.,cell.y)))); g /= length(g)+.004; v += dt*(.4+1.4*knobs.y)*vec2(g.y,-g.x)*w; // small eddies stay alive
    for (int i=0;i<5;i++) { vec2 d = p-spoons[i].xy; float k = exp(-dot(d,d)*(70.+30.*float(i%2)))*(.5+1.6*tone(.08+.17*float(i))); v += (spoons[i].zw-v)*min(1.,k*dt*7.); }
    vec2 c = p-vec2(WIDE*.5+.1*sin(s_*.13),.5+.06*cos(s_*.17)); float r = length(c); v += dt*vec2(-c.y,c.x)*(.35*(knobs.y-.5)*exp(-r*r*2.)+whirl*1.5*exp(-r*r*9.)/(.12+r)*.35)-dt*c*whirl*.12;
    vec2 e = smoothstep(vec2(0.),vec2(.03),uv)*smoothstep(vec2(0.),vec2(.03),1.-uv); color = vec4(clamp(v*e.x*e.y,-2.,2.),0.,1.);
}
"""
SPREAD = FLUID + """
void main() { float d = speed(uv+vec2(cell.x,0.)).x-speed(uv-vec2(cell.x,0.)).x+speed(uv+vec2(0.,cell.y)).y-speed(uv-vec2(0.,cell.y)).y; color = vec4(d*.5,0.,0.,1.); }
"""
RELAX = FLUID + """
uniform sampler2D gap;
void main() { color = vec4((texture(press,uv+vec2(cell.x,0.)).r+texture(press,uv-vec2(cell.x,0.)).r+texture(press,uv+vec2(0.,cell.y)).r+texture(press,uv-vec2(0.,cell.y)).r-texture(gap,uv).r)*.25,0.,0.,1.); }
"""
SETTLE = FLUID + """
void main() { vec2 g = vec2(texture(press,uv+vec2(cell.x,0.)).r-texture(press,uv-vec2(cell.x,0.)).r,texture(press,uv+vec2(0.,cell.y)).r-texture(press,uv-vec2(0.,cell.y)).r); color = vec4(speed(uv)-g*.5,0.,1.); }
"""
POUR = FLUID + """
uniform vec4 drops[6];      // centre, radius now and radius a moment ago
uniform vec4 inks[6];       // colour and how much of it is gold
vec4 smooth_(vec2 u) { // Catmull-Rom, so paint keeps its edges as it moves
    vec2 n = vec2(textureSize(paint,0)), x = u*n, b = floor(x-.5)+.5, f = x-b, w0 = f*(-.5+f*(1.-.5*f)), w1 = 1.+f*f*(-2.5+1.5*f), w2 = f*(.5+f*(2.-1.5*f)), w3 = f*f*(-.5+.5*f), w = w1+w2, m = (b+w2/w)/n, l = (b-1.)/n, h = (b+2.)/n;
    vec4 c = texture(paint,m)*w.x*w.y+texture(paint,vec2(l.x,m.y))*w0.x*w.y+texture(paint,vec2(h.x,m.y))*w3.x*w.y+texture(paint,vec2(m.x,l.y))*w.x*w0.y+texture(paint,vec2(m.x,h.y))*w.x*w3.y; c /= w.x*w.y+w0.x*w.y+w3.x*w.y+w.x*w0.y+w.x*w3.y;
    vec2 o = 1./n; vec4 p = texture(paint,u+vec2(o.x,0.)), q = texture(paint,u-vec2(o.x,0.)), r = texture(paint,u+vec2(0.,o.y)), s = texture(paint,u-vec2(0.,o.y)), k = texture(paint,u); vec4 lo = min(min(min(p,q),min(r,s)),k), hi = max(max(max(p,q),max(r,s)),k); return clamp(c+(c-(p+q+r+s)*.25)*.05,lo,hi);
}
void main() {
    vec2 p = uv*vec2(WIDE,1.), b = p-speed(uv)*dt; vec4 ink = vec4(-1.);
    // A growing drop pushes all the paint around it outward, exactly by its own area.
    for (int i=0;i<6;i++) { vec2 d = b-drops[i].xy; float a = drops[i].z*drops[i].z-drops[i].w*drops[i].w, l = dot(d,d); if (a <= 0.) continue; if (l < a) ink = inks[i]; else b = drops[i].xy+d*sqrt(1.-a/l); }
    color = ink.x >= 0. ? ink : smooth_(b/vec2(WIDE,1.));
}
"""
START = FLUID + """
uniform vec3 set_[5];
void main() { vec2 p = uv*vec2(WIDE,1.)*2.4+seed*40.; float a = 1.; for (int i=0;i<6;i++) { p += a*.75*sin(p.yx*1.35/a+vec2(1.7,4.1)*float(i)+seed*9.); p = rot(.9)*p; a *= .72; } float n = 20.+2.6*sin(p.x*.8)+2.3*sin(p.y*.9+1.)+1.4*sin((p.x+p.y)*.6); int i = int(mod(floor(n),5.)); color = vec4(set_[i],0.); }
"""
GLAZE = FLUID + """
uniform sampler3D fog;
uniform float gold;
float puff(vec3 p) { return texture(fog,p/16.).r; }
vec3 turn(vec3 c, float a) { const vec3 k = vec3(.57735); return c*cos(a)+cross(k,c)*sin(a)+k*dot(k,c)*(1.-cos(a)); }
float thick(vec2 u) { vec4 c = texture(paint,u); return dot(c.rgb,vec3(.35,.45,.2))+c.a*.8; }
vec3 studio(vec3 r) { vec3 c = mix(vec3(.05,.06,.08),vec3(.2,.23,.28),r.y*.5+.5); vec2 q = r.xy/max(r.z,.12); vec2 a = abs(rot(.5)*(q-vec2(-.55,.7)))-vec2(.42,.16), b = abs(rot(-.35)*(q-vec2(.9,-.35)))-vec2(.09,.6); c += vec3(1.,.96,.9)*2.6*smoothstep(.07,-.04,max(a.x,a.y)); c += vec3(.6,.78,1.)*1.1*smoothstep(.12,-.05,max(b.x,b.y)); return c; }
void main() {
    float wide = resolution.x/resolution.y; vec2 u = uv; if (wide > WIDE) u.y = .5+(uv.y-.5)*WIDE/wide; else u.x = .5+(uv.x-.5)*wide/WIDE; u = .5+(u-.5)*.95;
    vec4 ink = texture(paint,u); vec2 p = u*vec2(WIDE,1.), e = 1.6/vec2(textureSize(paint,0)), k = 1.5*cell;
    vec2 g = vec2(thick(u+vec2(e.x,0.))-thick(u-vec2(e.x,0.)),thick(u+vec2(0.,e.y))-thick(u-vec2(0.,e.y)))*.42+.5*vec2(thick(u+vec2(4.*e.x,0.))-thick(u-vec2(4.*e.x,0.)),thick(u+vec2(0.,4.*e.y))-thick(u-vec2(0.,4.*e.y)))*.4;
    vec2 v = speed(u), dx = speed(u+vec2(k.x*3.,0.))-speed(u-vec2(k.x*3.,0.)), dy = speed(u+vec2(0.,k.y*3.))-speed(u-vec2(0.,k.y*3.)); vec2 swell = vec2(dx.y,-dy.x)*1.4+v*.35; // currents lift the surface
    swell += .05*vec2(sin(p.x*3.1+p.y*1.7+s_*.21)+sin(p.y*4.3-p.x*1.3-s_*.17),sin(p.y*3.7-p.x*2.1+s_*.19)+sin(p.x*4.1+p.y*.9-s_*.23)); vec3 n = normalize(vec3(-g-swell,1.)), view = normalize(vec3((uv-.5)*vec2(wide,1.)*-.5,1.)), r = reflect(-view,n); float shiny = .35+1.3*knobs.w, f = .04+.96*pow(1.-max(dot(n,view),0.),5.);
    vec3 paint_ = max(turn(ink.rgb,(knobs.z-.5)*TAU),.004); vec3 key = normalize(vec3(-.45,.6,.75)); float level = tone(clamp(.1+dot(paint_,vec3(.4))*.9,0.,1.)); vec3 c = paint_*(.42+.75*max(dot(n,key),0.))*(.85+.5*level+.15*mood.x);
    c += studio(r)*(f*1.3+.07)*shiny; float leaf = max(clamp(ink.a,0.,1.),gold*smoothstep(.42,.62,dot(ink.rgb,vec3(.3,.5,.2)))), flake = puff(vec3(p*60.,2.))*.6+puff(vec3(p*150.,4.))*.4; vec3 au = vec3(1.,.67,.27); vec3 gn = normalize(n+vec3(puff(vec3(p*90.,7.))-.5,puff(vec3(p*90.,9.))-.5,0.)*.35); vec3 metal = au*(studio(reflect(-view,gn))*1.5+.5+.3*level)*(.75+.5*flake); c = mix(c,metal,smoothstep(.25,.6,leaf));
    c = c/(1.+.1*c); c *= 1.-.55*dot(uv-.5,uv-.5); color = vec4(max(c,0.),1.);
}
"""


class LiquidFeedback:
    def __init__(self, ctx, folder):
        self.ctx = ctx
        self.gl = kit.Resources(ctx)
        self.key = None
        self.s = self.wait = self.rings = self.whirl = self.gold = 0.
        self.next, self.poured = 0, 0
        self.drops = [[0., 0., 0., 0., 9., 0., (0., 0., 0., 0.)] for _ in range(DROPS)]
        try:
            self.ears = kit.Listener(self.gl)
            self.fog = kit.noise_volume(self.gl)
            self.stir, self.spread, self.relax, self.settle, self.pour, self.start, self.glaze = (
                self.gl.screen(x) for x in (STIR, SPREAD, RELAX, SETTLE, POUR, START, GLAZE))
            self.flow = [self.gl.surface(GRID, "f2", 2) for _ in range(2)]
            self.press = [self.gl.surface(GRID, "f2", 1) for _ in range(2)]
            self.gap = self.gl.surface(GRID, "f2", 1)
            self.paint = [self.gl.surface(PAINT, "f2", 4) for _ in range(2)]
        except BaseException:
            self.release()
            raise

    def _travel(self, frame):
        step = self.ears.hear(frame)
        self.rings = kit.approach(self.rings, frame.powers[0], step, .5)
        self.whirl = kit.approach(self.whirl, frame.powers[1], step, 1.4)
        self.gold = kit.approach(self.gold, frame.powers[2], step, .6)
        return step

    def ink(self, number):
        """The next colour: darks and lights take turns so that neighbours always stand apart."""
        r, g, b = SETS[int((self.key or 0.) * 97) % len(SETS)][(0, 4, 2, 1, 3, 4, 0, 3, 2)[number % 9]]
        return (.9, .6, .22, 1.) if self.gold > .3 and number % 2 else (r, g, b, 0.)

    def flowing(self, step, kick):
        """Move the spoons and let drops swell. A drum brings the next drop sooner; it still swells slowly."""
        self.s += step
        self.wait -= step * (1. + 1.6 * self.rings + (1.5 if kick else 0.))
        if self.wait < 0.:
            n, self.poured = self.poured, self.poured + 1
            a, r = n * 2.39996 + (self.key or 0.) * 9., math.sqrt((n * .618) % 1.)
            self.drops[self.next] = [WIDE / 2 + .78 * r * math.cos(a), .5 + .4 * r * math.sin(a), 0., 0., 0.,
                                     .1 + .09 * ((n * .414) % 1.) + .13 * self.rings, self.ink(n)]
            self.next, self.wait = (self.next + 1) % DROPS, 1.
        for i, drop in enumerate(self.drops):
            drop[4] += step
            life = 2.6 + 2.4 * self.rings
            x = min(1., drop[4] / life)
            drop[3], drop[2] = drop[2], max(drop[2], drop[5] * (x * x * (3. - 2. * x)))
            if self.rings > .25 and x < 1.:         # rings of fresh colour, one inside the other
                drop[6] = self.ink(i + int(drop[4] / .3))
        spoons, s = [], self.s
        for i in range(5):
            a, b, c = .17 + .043 * i, .23 + .037 * i, i * 1.9 + (self.key or 0.) * 20.
            fast = .07 + .2 * self.pace
            spoons.append((WIDE * (.5 + .4 * math.sin(s * a + c)), .5 + .38 * math.sin(s * b + c * 1.7),
                           fast * 1.7 * math.cos(s * a + c + 1.2 * math.sin(s * .31 + i)), fast * math.cos(s * b + c * 1.7)))
        return spoons

    def step(self, frame, dt, heard, kick):
        shared = dict(heard, dt=dt, s_=self.s, whirl=self.whirl, flow=2, press=3, gap=4, paint=5)

        def run(stage, images, **extra):
            images[1].use()
            kit.set_frame(stage.program, frame, **shared, **extra)
            stage.render(vertices=3)
            images.reverse()

        spoons = self.flowing(dt, kick)
        self.flow[0].color_attachments[0].use(2)
        run(self.stir, self.flow, spoons=spoons)
        self.flow[0].color_attachments[0].use(2)
        run(self.spread, [None, self.gap])
        self.gap.color_attachments[0].use(4)
        kit.set_frame(self.relax.program, frame, **shared)
        for _ in range(18):
            self.press[0].color_attachments[0].use(3)
            self.press[1].use()
            self.relax.render(vertices=3)
            self.press.reverse()
        self.press[0].color_attachments[0].use(3)
        run(self.settle, self.flow)
        self.flow[0].color_attachments[0].use(2)
        self.paint[0].color_attachments[0].use(5)
        run(self.pour, self.paint, drops=[tuple(d[:4]) for d in self.drops], inks=[d[6] for d in self.drops])

    def draw(self, frame, target, history, audio):
        step = self._travel(frame)
        self.pace = frame.knobs[0]
        heard = self.ears.listen(frame, target, audio)
        self.fog.use(6)
        self.ctx.disable(gl.BLEND)      # alpha holds gold here, not opacity
        if self.key != frame.seed:
            self.key, self.s, self.poured = frame.seed, frame.seed * 200., int(frame.seed * 50)
            for image in (*self.flow, *self.press):
                image.clear()
            self.paint[0].use()
            colors = SETS[int(frame.seed * 97) % len(SETS)]
            kit.set_frame(self.start.program, frame, set_=list(colors))
            self.start.render(vertices=3)
            for _ in range(24):
                self.step(frame, .05, heard, False)
        if step > 0.:
            self.step(frame, step * (.55 + .9 * self.pace), heard, frame.kick > .5)
        target.use()
        self.flow[0].color_attachments[0].use(2)
        self.paint[0].color_attachments[0].use(5)
        kit.set_frame(self.glaze.program, frame, fog=6, flow=2, paint=5, s_=self.s, gold=self.gold, **heard)
        self.glaze.render(vertices=3)

    def release(self):
        self.gl.release()


def create(ctx, folder):
    return LiquidFeedback(ctx, folder)
