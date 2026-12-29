// An endless lattice of tumbling cubes that twists around the flight path.
// Each cube listens to its own slice of the spectrum.

float build() { return gentle ? 0. : smoothstep(.6, 1., phrase_phase) * smoothstep(.25, .45, phrase_confidence); }

const float SPACING = 3.6;

float hash3(vec3 p) { return fract(sin(dot(p, vec3(12.9898, 78.233, 37.719)) + seed * 31.) * 43758.5453); }

float box(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.)) + min(max(q.x, max(q.y, q.z)), 0.);
}

vec3 twist(vec3 p) {
    p.xy *= rot(p.z * (knobs.x - .5) * .09 + sin(p.z * .05 + seed * 6.) * .8 + build() * build() * 1.5);
    return p;
}

float map(vec3 p, out vec3 cell, out vec3 local) {
    p = twist(p);
    cell = floor(p / SPACING + .5);
    vec3 q = p - cell * SPACING;
    float h = hash3(cell);
    q.xy *= rot(time * (h - .5) * 2. + h * 6.);
    q.yz *= rot(time * .6 * h + h * 9. + gesture.x*sign(cell.y)*.78);
    local = q;
    if (abs(cell.x) + abs(cell.y) < .5)
        return .95;
    float size = .28 + .5 * spectrum(h) * (.5 + knobs.y) + .06 * drums.w * step(.6, h);
    return box(q, vec3(min(size, .95))) - .04;
}

vec3 render(vec2 uv) {
    vec2 p = (2. * uv - 1.) * vec2(resolution.x / resolution.y, 1.);
    float z = time * (2. + 7. * knobs.w);
    vec3 eye = vec3(0., 0., z);
    p = rot(time * .07 + seed * 6.) * p;
    vec3 ray = normalize(vec3(p, 1.35 - .35 * build()));

    float t = 0., glow = 0.;
    vec3 cell, local;
    bool hit = false;
    for (int i = 0; i < 72; i++) {
        float d = map(eye + ray * t, cell, local);
        glow += .02 / (1. + d * d * 400.);
        if (d < .0015 * t) { hit = true; break; }
        t += d * .8;
        if (t > 45.) break;
    }
    vec3 fog = palette(seed + knobs.z + .55) * .035;
    vec3 color = fog;
    if (hit) {
        vec3 h = eye + ray * t;
        vec2 e = vec2(.002, -.002);
        vec3 c, l;
        vec3 n = normalize(e.xyy * map(h + e.xyy, c, l) + e.yyx * map(h + e.yyx, c, l)
                         + e.yxy * map(h + e.yxy, c, l) + e.xxx * map(h + e.xxx, c, l));
        float id = hash3(cell);
        vec3 a = abs(local) / max(max(abs(local.x), abs(local.y)), abs(local.z));
        float edge = smoothstep(.9, .98, a.x + a.y + a.z - 1. - min(a.x, min(a.y, a.z)));
        vec3 base = palette(seed + knobs.z + id * .35 + gesture.z*.17);
        float level = spectrum(id);
        float diffuse = .25 + .75 * max(0., dot(n, -ray));
        vec3 r = reflect(ray,n);
        float panel = abs(r.y+.36*sin(r.x*4.+r.z*2.+time*.48));
        float light = exp(-panel*9.) + .7*exp(-abs(panel-.14)*55.);
        float stripe = abs(max(min(a.x,a.y),min(max(a.x,a.y),a.z))-.72);
        float trim = exp(-stripe*69.);
        vec3 opposite = palette(seed+knobs.z+.5+id*.15);
        color = base*base*diffuse*(.12+.42*level) + (.34+base*.66)*light*.8;
        color += (.15+.85*base)*edge*(.43+1.8*level+pulse) + opposite*trim*(.26+level+.6*drums.z);
        color += opposite*pow(1.-abs(dot(n,ray)),3.)*.38;
        color = mix(fog, color, exp(-t * .06));
    }
    color += palette(seed + knobs.z) * glow * (.2 + transient);
    return color;
}
