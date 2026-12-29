// The incoming image is the new preset's own feedback, with its current HDR halo.
// The outgoing image has already been graded. Both sets of UVs converge to
// identity at the endpoints, including when a new take interrupts this one.
in vec2 uv;
uniform sampler2D image, outgoing, halo;
uniform float blend, gain, variant, aspect, energy;
uniform int mode;
out vec4 color;

vec3 incoming(vec2 p) {
    vec3 c = texture(image,p).rgb;
    vec3 light = texture(halo,p).rgb * gain;
    return c + light/(1.+light) * (1.-.65*c);
}
float luma(vec3 c) { return dot(c,vec3(.27,.64,.09)); }
float hash(vec2 p) {
    vec3 q = fract(p.xyx * vec3(.1031,.103,.0973));
    q += dot(q, q.yxz+33.33);
    return fract((q.x+q.y)*q.z);
}
vec2 mirrorUV(vec2 p) { return 1.-abs(mod(p,2.)-1.); }
vec2 flow(sampler2D source) {
    // Use a broad image gradient to pull the contours of each scene into the other.
    vec2 d = vec2(.018/aspect,.018);
    float dx = luma(texture(source,uv+vec2(d.x,0.)).rgb-texture(source,uv-vec2(d.x,0.)).rgb);
    float dy = luma(texture(source,uv+vec2(0.,d.y)).rgb-texture(source,uv-vec2(0.,d.y)).rgb);
    return vec2(dx,dy);
}
void main() {
    float t = blend;
    if (t >= 1.) { color = vec4(incoming(uv),1.); return; }
    if (t <= 0.) { color = texture(outgoing,uv); return; }
    vec2 dims = vec2(aspect,1.);
    vec2 p = (uv-.5)*dims;
    vec2 extent = .5*dims;
    float r = length(p)/length(extent);
    float a = atan(p.y,p.x);
    float dir = variant < .5 ? -1. : 1.;
    float k = variant*TAU;
    float envelope = 4.*t*(1.-t);
    float amount = envelope * (.73+.27*energy);
    float w = t;
    vec2 before = p, after = p;
    float mask = .5, feather = .12;

    if (mode == 1) { // contour morph
        vec2 current = flow(outgoing), next = flow(image);
        vec2 wave = sin(5.*p.yx+vec2(k,-k)+sin(p*7.+vec2(1.3,-1.)*t));
        vec2 drift = wave*.088 + .042*(current-next);
        before -= drift*t*amount;
        after += drift*(1.-t)*amount;
        w += .26*envelope*(luma(texture(image,uv).rgb)-luma(texture(outgoing,uv).rgb));
    } else if (mode == 2) { // opening petal iris
        mask = r*(.84+.14*sin(6.*a+k+dir*3.*t));
        feather = .095;
        before = rot(.19*amount*r*dir)*p;
        after = rot(-.23*amount*r*dir)*p;
    } else if (mode == 3) { // silk ribbons
        mask = .5+dir*(p.y*.65+.18*sin(p.x*5.+k+t*3.)+.075*sin(p.x*13.-k));
        before.y += amount*.073*sin(7.*p.x+3.*p.y+k);
        after.y -= amount*.07*sin(7.*p.x-3.*p.y+k);
    } else if (mode == 4) { // folding prism
        float facets = 5.+floor(variant*5.);
        float sector = TAU/facets;
        float fold = abs(mod(a+k+t*dir+sector*.5,sector)-sector*.5);
        vec2 folded = length(p)*vec2(cos(fold-k),sin(fold-k));
        before = mix(p,folded,amount*t);
        after = mix(p,folded,amount*(1.-t));
        mask = .18 + .64*fold*2./sector;
    } else if (mode == 5) { // vortex
        float twist = dir*amount*2.3*exp(-r*2.6);
        before = rot(twist*t)*p;
        after = rot(-twist*(1.-t))*p;
        mask = .5+.32*cos(3.*a+8.*r+k);
        feather = .29;
    } else if (mode == 6) { // traveling panels
        float line = floor(uv.y*14.);
        mask = .5+dir*(uv.x-.5)*.65+.29*(hash(vec2(line,k))-.5);
        before.x += amount*dir*t*.28*(.5+hash(vec2(line,k)));
        after.x -= amount*dir*(1.-t)*.28;
    } else if (mode == 7) { // light finds light
        mask = clamp(.61-.65*luma(texture(image,uv).rgb)+.25*luma(texture(outgoing,uv).rgb),.06,.94);
        feather = .25;
    } else if (mode == 8) { // refracting wavefront
        vec2 origin = .28*vec2(cos(k),sin(k));
        vec2 v = p-origin;
        mask = length(v)/(length(extent)+.28);
        vec2 wave = v/max(length(v),.001)*sin(34.*mask-16.*t)*.05*amount;
        before += wave;
        after -= wave;
        feather = .21;
    } else if (mode == 9) { // tumbling glass tiles
        vec2 cell = floor((p+.5)*10.);
        float id = hash(cell+variant);
        vec2 center = (cell+.5)*.1-.5;
        vec2 v = p-center;
        mask = .14+.45*id+.4*r;
        before = center+rot(id*amount*dir*2.)*v+v*amount*1.3;
        after = center+rot(-id*amount*dir*2.)*v;
    } else if (mode == 10) { // double helix
        mask = .5+.36*sin(2.*a+11.*r+dir*t*4.+k);
        before = rot(dir*r*amount*.48)*p;
        after = rot(-dir*r*amount*.48)*p;
    } else if (mode == 11) { // woven light
        vec2 weave = sin(p.yx*vec2(22.,16.)+k+dir*t*4.);
        mask = .5+.34*weave.x*weave.y;
        before += .043*amount*weave;
        after -= .043*amount*weave;
        feather = .23;
    }
    if (mode > 1) {
        float edge = mix(-feather,1.+feather,t);
        w = smoothstep(mask-feather,mask+feather,edge);
    }
    vec3 c0 = texture(outgoing,mirrorUV(.5+before/dims)).rgb;
    vec3 c1 = incoming(mirrorUV(.5+after/dims));
    // Interpolate light energy to avoid a dark middle on dissimilar scenes.
    vec3 c = mode == 0 ? mix(c0,c1,w) : sqrt(mix(c0*c0,c1*c1,w));
    color = vec4(c,1.);
}
