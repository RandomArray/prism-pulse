// Flight through an organic gyroid surface. Veins of light pulse through the
// walls with the beat and the cavern breathes with the bass.

float build() { return gentle ? 0. : smoothstep(.6, 1., phrase_phase) * smoothstep(.25, .45, phrase_confidence); }

vec2 path(float z) { return vec2(sin(z * .15 + seed * 6.) * 2., cos(z * .11) * 1.4); }

float gyroid(vec3 p, float scale) {
    vec3 q = p * scale + vec3(.17*gesture.y, .12*gesture.x, .25*gesture.z);
    return dot(sin(q), cos(q.yzx)) / scale;
}

float map(vec3 p) {
    float scale = .7 + .9 * knobs.x;
    float g = abs(gyroid(p, scale)) - (.06 + .3 * knobs.y) - .056 * drums.w;
    g += .04 * gyroid(p + time * .2, scale * 3.7);
    return max(g, 1.1 - length(p.xy - path(p.z)));
}

vec3 render(vec2 uv) {
    vec2 p = (2. * uv - 1.) * vec2(resolution.x / resolution.y, 1.);
    float z = time * (1.5 + 5. * knobs.w);
    vec3 eye = vec3(path(z), z);
    vec3 fwd = normalize(vec3(path(z + 2.5), z + 2.5) - eye);
    vec3 right = normalize(cross(vec3(0, 1, 0), fwd));
    vec3 up = cross(fwd, right);
    p = rot(sin(time * .13) * .5) * p;
    vec3 ray = normalize(fwd * (1.2) + p.x * right + p.y * up);

    float t = 0.;
    bool hit = false;
    for (int i = 0; i < 90; i++) {
        float d = map(eye + ray * t);
        if (d < .0015 * t) { hit = true; break; }
        t += d * .6;
        if (t > 40.) break;
    }
    vec3 fog = palette(seed + knobs.z + .6) * .03;
    vec3 color = fog;
    if (hit) {
        vec3 h = eye + ray * t;
        vec2 e = vec2(.003, -.003);
        vec3 n = normalize(e.xyy * map(h + e.xyy) + e.yyx * map(h + e.yyx)
                         + e.yxy * map(h + e.yxy) + e.xxx * map(h + e.xxx));
        float ao = clamp(map(h + n * .25) / .25, 0., 1.);
        float iridescence = clamp(dot(n, -ray),0.,1.);
        vec3 base = palette(seed + knobs.z + .35 * iridescence + h.z * .015);
        float drift = time*.54 + .18*gesture.x;
        float wave = sin(dot(h, vec3(.7, .5, .3)) * 3. - drift * TAU);
        float veins = pow(.5 + .5 * wave, 18.) * (.36 + .64*drums.y + .7*drums.x);
        float level = spectrum(fract(h.z * .05 + .5 + .5 * n.y));
        float rim = pow(1. - abs(iridescence), 3.);
        vec3 r = reflect(ray,n);
        vec3 lamp = normalize(vec3(path(z+4.),z+4.)-h);
        float wrap = max(dot(lamp,n),0.);
        float glint = pow(max(0.,dot(r,lamp)),23.);
        float strip = abs(r.y+.4*sin(r.x*5.+r.z*3.+time*.32));
        vec3 film = palette(seed+knobs.z+.72*iridescence+gyroid(h,2.)*.31);
        float ribs = pow(.5+.5*sin(gyroid(h,3.7)*32.+time*.48),9.);
        float detail = .84+.16*ribs;
        color = base*base*(.13+.36*wrap)*ao*detail;
        color += film * (rim*.72 + .39*exp(-strip*7.) + exp(-abs(strip-.14)*48.)*.45);
        color += (.4+.6*film)*glint*1.5;
        color += palette(seed+knobs.z+.5)*veins*(.28+level+build())*(.38+.62*ribs);
        color += (.55+.45*base)*rim*build()*.6;
        color = mix(fog, color, exp(-t * .07));
    }
    return color;
}
