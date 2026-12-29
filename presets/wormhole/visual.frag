// Flight down a curved, polygonal tunnel. Rings pass the camera on every beat,
// and the walls stretch into warp streaks as the next phrase approaches.

float build() { return gentle ? 0. : smoothstep(.55, 1., phrase_phase) * smoothstep(.25, .45, phrase_confidence); }

vec2 path(float z) {
    float bend = .7 + 1.5 * fract(seed * 7.31);
    return vec2(sin(z * .11 + seed * TAU) * bend + sin(z * .037) * 2.,
                cos(z * .087 + seed * 4.) * bend * .8);
}

float sides() { return 4. + floor(fract(seed * 13.7) * 5.); }

float angleAt(vec3 p) {
    vec2 q = p.xy - path(p.z);
    return atan(q.y, q.x) + p.z * (knobs.y - .5) * .3 + .24*gesture.x + .16*gesture.y*sin(p.z*.38);
}

float tunnel(vec3 p, float radius) {
    vec2 q = p.xy - path(p.z);
    float seg = TAU / sides();
    float polygon = length(q) * cos(mod(angleAt(p) + seg * .5, seg) - seg * .5);
    return radius - mix(length(q), polygon, .75);
}

vec3 render(vec2 uv) {
    vec2 p = (2. * uv - 1.) * vec2(resolution.x / resolution.y, 1.);
    float b = build() * (.4 + 1.2 * knobs.w);
    float speed = 5. + 12. * knobs.x;
    float z = time * speed;
    vec3 eye = vec3(path(z), z);
    vec3 fwd = normalize(vec3(path(z + 4.), z + 4.) - eye);
    vec3 right = normalize(cross(vec3(0, 1, 0), fwd));
    vec3 up = cross(fwd, right);
    p = rot(.25 * sin(time * .21) + .4 * sin(time * .07 + seed * 9.)) * p;
    float focal = 1.15;
    vec3 ray = normalize(fwd * focal + p.x * right + p.y * up);

    float radius = 1.84;
    float t = .05, glow = 0.;
    bool hit = false;
    for (int i = 0; i < 80; i++) {
        float d = tunnel(eye + ray * t, radius);
        glow += .012 / (.05 + d * d);
        if (d < .002 * t) { hit = true; break; }
        t += d * .75;
        if (t > 70.) break;
    }

    vec3 tint = palette(seed + knobs.z);
    vec3 color = tint * .02;
    if (hit) {
        vec3 h = eye + ray * t;
        float a = angleAt(h) / TAU + .5;
        float stretch = 1. - .64 * b;
        vec2 cell = vec2(a * sides() * 2., (h.z-z) * .45 * stretch + z*.45);
        vec2 g = abs(fract(cell) - .5);
        float lines = smoothstep(.43, .5, max(g.x, g.y));
        float level = spectrum(abs(fract(a * 2.) * 2. - 1.));
        float beatLength = bpm > 0. ? 60. / bpm : 0.;
        float rings = 0.;
        if (beatLength > 0. && !gentle) {
            float spacing = speed * beatLength;
            float coordinate = (h.z - z) / spacing + phase;
            rings = exp(-40. * abs(fract(coordinate + .5) - .5)) * (.35 + .9 * drums.x);
        } else {
            rings = exp(-30. * abs(fract(h.z * .25) - .5)) * .3;
        }
        vec3 wall = palette(seed + knobs.z + h.z * .01 + a * .5 + .22*gesture.z);
        vec2 e = vec2(.004,-.004);
        vec3 n = normalize(e.xyy*tunnel(h+e.xyy,radius)+e.yyx*tunnel(h+e.yyx,radius)
                         + e.yxy*tunnel(h+e.yxy,radius)+e.xxx*tunnel(h+e.xxx,radius));
        vec3 r = reflect(ray,n);
        float spec = pow(max(0.,dot(r,normalize(vec3(.3,.6,1.)))),17.);
        float chevron = abs(fract(cell.y-.55*g.x)-.5);
        float trim = exp(-chevron*55.)*smoothstep(.17,.22,g.x);
        float groove = 1.-smoothstep(.012,.026,abs(g.x-.37));
        float grille = pow(.5+.5*sin(cell.y*TAU*8.),5.)*(1.-smoothstep(.14,.2,g.x));
        float travel = pow(.5+.5*sin(h.z*1.7-time*4.+TAU*a*4.),7.);
        color = wall*(.06 + .38*level*level + .21*grille)*(1.-.8*lines);
        color += (.32+.68*wall)*(.65*spec + trim*(.24+travel+level));
        color += wall*groove*(.22+level+.5*travel) + (.27+.73*wall)*lines*(.27+.75*bands.z);
        color += palette(seed+knobs.z+.5)*rings*2.3;
        float streaks = pow(.5 + .5 * sin(a * TAU * 23. + floor(h.z * .5)), 12.) * b * b;
        color += vec3(.7, .85, 1.) * streaks;
        color *= exp(-t * (.035 - .02 * b));
    }
    float core = exp(-6. * length(p)) * (.3 + .6 * bands.y + 2. * b * b);
    color += tint * glow * .004 * (1. + drums.z + drums.y) + vec3(1., .95, .9) * core;
    color += vec3(1.) * pow(b, 6.) * .35;
    return color;
}
