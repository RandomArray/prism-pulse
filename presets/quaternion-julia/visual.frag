// A 3D slice through a 4D quaternion Julia set. The fourth coordinate is the
// W Slice knob, and the music steers the Julia constant through 4D space.

vec4 juliaC() {
    vec4 drift = vec4(.5, 3.9, 1.4, 1.1) + time * vec4(1.1, 1.7, 1.3, 2.3) * (.06 + .14 * knobs.y);
    return vec4(-.15, .55, .25, .1) + .22 * cos(drift) + vec4(.05 * bands.x, .04 * bands.y, .03 * bands.z, .032 * gesture.y);
}

float julia(vec3 p, vec4 c, out float trap) {
    vec4 z = vec4(p, 1.2 * (knobs.x - .5));
    float derivative = 1., size = dot(z, z);
    trap = 1e9;
    for (int i = 0; i < 10; i++) {
        derivative *= 4. * size;
        z = vec4(z.x * z.x - dot(z.yzw, z.yzw), 2. * z.x * z.yzw) + c;
        trap = min(trap, dot(z.xyz, z.xyz));
        size = dot(z, z);
        if (size > 4.) break;
    }
    return .25 * sqrt(size / max(derivative,1e-14)) * log(max(size,1e-14));
}

vec3 render(vec2 uv) {
    vec2 p = (2. * uv - 1.) * vec2(resolution.x / resolution.y, 1.);
    float orbit = .21 * time+.12*gesture.x;
    vec3 eye = 2.55 * vec3(sin(orbit), .35 * sin(.37 * time), cos(orbit));
    vec3 forward = normalize(-eye), right = normalize(cross(forward, vec3(0, 1, 0)));
    vec3 ray = normalize(forward * 1.7 + p.x * right + p.y * cross(right, forward));
    vec4 c = juliaC();

    vec3 sky = vec3(.01, .012, .03) + palette(seed + .5 + .3 * uv.y) * .05 * (1. + spectrum(uv.x) * 2.);
    float b = dot(eye, ray), hit = b * b - dot(eye, eye) + 2.6;
    if (hit < 0.) return sky;
    float t = max(0., -b - sqrt(hit)), far = -b + sqrt(hit), trap = 0., steps = 0.;
    bool found = false;
    for (int i = 0; i < 90; i++) {
        float d = julia(eye + ray * t, c, trap);
        if (d < .0012 * t) { found = true; break; }
        t += d;
        steps += 1.;
        if (t > far) break;
    }
    float glow = steps / 90.;
    if (!found) return sky + palette(seed + knobs.z + .3) * glow * glow * (.4 + knobs.w);

    vec3 hitPoint = eye + ray * t;
    vec2 e = vec2(.001, -.001);
    float unused;
    vec3 normal = normalize(e.xyy * julia(hitPoint + e.xyy, c, unused) + e.yyx * julia(hitPoint + e.yyx, c, unused)
                          + e.yxy * julia(hitPoint + e.yxy, c, unused) + e.xxx * julia(hitPoint + e.xxx, c, unused));
    float light = max(dot(normal, normalize(vec3(.6, .8, .4))), 0.);
    float rim = pow(1. - max(dot(normal, -ray), 0.), 3.);
    float occlusion = clamp(1.-glow*1.7,.08,1.);
    vec3 reflection = reflect(ray,normal);
    float softbox = exp(-abs(reflection.y+.38*sin(reflection.x*4.+time*.28))*9.);
    float pearl = pow(max(0.,dot(reflection,normalize(vec3(-.6,.2,.4)))),12.);
    vec3 ink = palette(seed + knobs.z + .55 * sqrt(trap) + .05 * time + .18*gesture.z);
    vec3 color = ink * (.15 + .85 * light) * occlusion + palette(seed + knobs.z + .4) * rim * (.5 + drums.z);
    color += vec3(1.) * pow(max(dot(reflect(ray, normal), normalize(vec3(.6, .8, .4))), 0.), 30.) * .5;
    color += (.47+.53*ink)*(pearl+softbox*.62)*occlusion;
    color *= .72+.28*occlusion;
    return color * (1. + .27 * pulse);
}
