// A black hole bends light from a starfield and a spectrum-colored accretion
// disk. The camera falls closer as the next phrase approaches.

float build() { return gentle ? 0. : smoothstep(.5, 1., phrase_phase) * smoothstep(.25, .45, phrase_confidence); }

float hash(vec3 p) { return fract(sin(dot(p, vec3(127.1, 311.7, 74.7)) + seed * 17.) * 43758.5453); }

float gasNoise(vec3 p) {
    vec3 i = floor(p), f = fract(p);
    f = f*f*(3.-2.*f);
    vec2 h = vec2(0.);
    for (int z=0;z<2;z++) {
        vec3 k = i+vec3(0,0,z);
        h[z] = mix(mix(hash(k),hash(k+vec3(1,0,0)),f.x),
                   mix(hash(k+vec3(0,1,0)),hash(k+vec3(1,1,0)),f.x),f.y);
    }
    return mix(h.x,h.y,f.z);
}

vec3 stars(vec3 d) {
    vec3 color = vec3(0);
    for (int i = 0; i < 2; i++) {
        vec3 q = d * (38. + float(i) * 30.);
        vec3 id = floor(q);
        float h = hash(id);
        vec3 center = .5 + (vec3(hash(id + 1.), hash(id + 2.), hash(id + 3.)) - .5) * .5;
        float s = 1.-smoothstep(.02, .22, length(fract(q) - center));
        color += s * s * step(.9, h) * mix(vec3(1.), palette(h * 3. + seed), .5) * (1. + 2. * drums.z * step(.97, h));
    }
    float cloud = .5 + .5 * sin(d.x * 3. + sin(d.y * 5. + seed * 6.) * 2. + d.z * 2.);
    float gas = .52*gasNoise(d*4.)+.27*gasNoise(d*11.)+.14*gasNoise(d*25.)+.07*gasNoise(d*67.);
    vec3 nebula = palette(seed+knobs.z+.39+gas*.36) * pow(gas,3.) * (.08+.61*cloud*cloud);
    return color + nebula;
}

vec3 render(vec2 uv) {
    vec2 p = (2. * uv - 1.) * vec2(resolution.x / resolution.y, 1.);
    float b = build();
    float azimuth = time * (.04 + .14 * knobs.x) + seed * TAU;
    float elevation = .22 + .14 * sin(time * .09 + seed * 5.) + .054*gesture.y;
    float distance = 14. - 1.5 * b * b;
    vec3 eye = distance * vec3(cos(azimuth) * cos(elevation), sin(elevation), sin(azimuth) * cos(elevation));
    vec3 fwd = normalize(-eye);
    vec3 right = normalize(cross(fwd, vec3(0, 1, 0)));
    vec3 up = cross(right, fwd);
    p = rot(.18 + .05 * sin(time * .3)) * p;
    vec3 dir = normalize(fwd * 1.6 + p.x * right + p.y * up);

    float lensing = .4 + 1.2 * knobs.w;
    float inner = 2.6, outer = 6. + 7. * knobs.y;
    vec3 pos = eye;
    float h2 = dot(cross(pos, dir), cross(pos, dir));
    vec3 color = vec3(0);
    float alpha = 0., ring = 0.;
    bool captured = false;
    for (int i = 0; i < 150; i++) {
        float r = length(pos);
        if (r < 1.) { captured = true; break; }
        if (r > 40. && dot(pos, dir) > 0.) break;
        float dt = clamp(.052 * r, .03, 1.2);
        vec3 previous = pos;
        dir += -1.5 * lensing * h2 * pos / (r * r * r * r * r) * dt;
        pos += dir * dt;
        ring += exp(-12. * (r - 1.5) * (r - 1.5)) * dt;
        if (previous.y * pos.y < 0.) {
            vec3 c = mix(previous, pos, previous.y / (previous.y - pos.y));
            float rr = length(c.xz);
            if (rr > inner && rr < outer) {
                float x = (rr - inner) / (outer - inner);
                float swirl = atan(c.z, c.x) + time * (1.8 / rr) + .24*gesture.x;
                float streak = .55 + .45 * sin(swirl * 7. + rr * 3. + sin(rr * 9. - time) * 2.);
                streak *= .6 + .4 * sin(swirl * 19. - rr * 7.);
                vec3 coord = vec3(cos(swirl),sin(swirl),rr*1.92);
                float gas = gasNoise(coord*3.)*.7 + gasNoise(coord*8.)*.3;
                streak = .38 + .65*streak + gas*gas + .32*sin(rr*23.+gas*4.);
                float level = spectrum(1. - x);
                vec3 orbit = normalize(cross(vec3(0, 1, 0), c));
                float doppler = 1. + .75 * dot(orbit, -normalize(dir));
                float heat = pow(1. - x, 1.6) * smoothstep(0., .05, x) * (1.-smoothstep(.75, 1., x));
                vec3 hot = mix(palette(seed+knobs.z+x*.32+.25*gesture.z),vec3(1.,.35,.065),.54);
                hot = mix(hot,vec3(1.,.92,.74),pow(1.-x,3.));
                vec3 disk = hot * heat * streak * doppler * doppler * (1.14 + 1.95 * level) * (1. + .31 * drums.x);
                float a = clamp(heat * 1.88, 0., 1.) * (1. - alpha);
                color += disk * a;
                alpha += a;
            }
        }
        if (alpha > .97) break;
    }
    if (!captured) color += stars(normalize(dir)) * (1. - alpha);
    color += vec3(1.,.54,.24) * ring * (.12 + .32 * bands.z + .23 * b) * (captured ? .075 : 1.);
    return color;
}
