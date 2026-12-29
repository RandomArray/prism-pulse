// Flight through folded kaleidoscopic (KIFS) architecture. Gaps glow with the
// spectrum, and the fold angle twists toward each phrase change.

float build() { return gentle ? 0. : smoothstep(.6, 1., phrase_phase) * smoothstep(.25, .45, phrase_confidence); }

vec2 path(float z) { return vec2(sin(z * .13) * .5, cos(z * .09) * .35); }

float map(vec3 p, out float trap) {
    vec3 q = p;
    q.xy -= path(p.z);
    q.z = mod(q.z, 6.) - 3.;
    float twist = .35 + seed * 2.5 + .15 * sin(time * .17) + .24 * build() * build() + .057*gesture.y;
    float scale = 1.55 + .35 * knobs.y;
    vec3 offset = vec3(1.1, 1.5, 1.2) * (.6 + .6 * knobs.x);
    float s = 1.;
    trap = 1e9;
    for (int i = 0; i < 6; i++) {
        q = abs(q) - offset;
        q.xy *= rot(twist);
        q.yz *= rot(.6 + seed * 3.1);
        q *= scale;
        s *= scale;
        trap = min(trap, dot(q, q));
    }
    float d = (length(max(abs(q) - vec3(1.8, .5, 1.8), 0.)) - .1) / s;
    return max(d, .9 - length(p.xy - path(p.z)));
}

vec3 render(vec2 uv) {
    vec2 p = (2. * uv - 1.) * vec2(resolution.x / resolution.y, 1.);
    float z = time * 2.2;
    vec3 eye = vec3(path(z), z);
    vec3 fwd = normalize(vec3(path(z + 2.), z + 2.) - eye);
    vec3 right = normalize(cross(vec3(0, 1, 0), fwd));
    vec3 up = cross(fwd, right);
    p = rot(time * .05 + seed * 6.) * p;
    vec3 ray = normalize(fwd * 1.3 + p.x * right + p.y * up);

    float t = 0., glow = 0., trap = 0.;
    bool hit = false;
    for (int i = 0; i < 90; i++) {
        float d = map(eye + ray * t, trap);
        glow += exp(-d * 40.);
        if (d < .0012 * t) { hit = true; break; }
        t += d * .9;
        if (t > 30.) break;
    }
    vec3 tint = palette(seed + knobs.z + .1 * sin(time * .1));
    vec3 color = tint * .015;
    if (hit) {
        vec3 h = eye + ray * t;
        vec2 e = vec2(.0015 * t, -.0015 * t);
        float dummy;
        vec3 n = normalize(e.xyy * map(h + e.xyy, dummy) + e.yyx * map(h + e.yyx, dummy)
                         + e.yxy * map(h + e.yxy, dummy) + e.xxx * map(h + e.xxx, dummy));
        float k = fract(log(trap + 1.) * .25);
        vec3 surface = palette(seed + knobs.z + k * .6+.26*gesture.z);
        float light = max(0., dot(n, -ray)) * .6 + .4 * pow(max(0., dot(reflect(ray, n), up)), 8.);
        float level = spectrum(k);
        vec3 reflected = reflect(ray,n);
        float spec = pow(max(0.,dot(reflected,normalize(fwd+right*.55+up*.35))),28.);
        float rim = pow(1.-clamp(abs(dot(n,ray)),0.,1.),3.);
        float seam = pow(.5+.5*cos(36.*k+time*.46),13.);
        vec3 glass = palette(seed+knobs.z+.48+.15*k);
        color = surface*surface*(.12+light*.71);
        color += glass*(rim*.46+seam*(.24+level+.52*drums.z)) + (.43+.57*glass)*spec*1.9;
        color += surface*pow(level,1.5)*1.38*smoothstep(.2,.8,k);
        color *= exp(-t * .09);
    }
    color += tint * glow * .008 * (.4 + knobs.w * 1.2) * (1. + .7 * drums.y + .6*drums.x);
    color += vec3(1.) * pow(build(), 5.) * .25;
    return color;
}
