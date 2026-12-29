// The classic MilkDrop recipe: warp last frame's image, fade it, then draw
// fresh waveforms over it. `history` holds the previous frame.

vec3 render(vec2 uv) {
    float aspect = resolution.x / resolution.y;
    vec2 p = (uv - .5) * vec2(aspect, 1.);
    float radius = length(p), angle = atan(p.y, p.x);

    vec3 color = vec3(0.);
    if (!gentle) {
        float zoom = 1. - .006 - .035 * knobs.x * (.3 + drums.w);
        float twist = .012 * sin(.27 * time) + .05 * (knobs.y - .5) + .012 * gesture.x;
        vec2 q = rot(twist + .02 * radius) * p * zoom;
        q += .004 * (1. + 2. * drums.z) * vec2(sin(9. * q.y + time), cos(7. * q.x - 1.3 * time));
        vec3 prior = texture(history, q / vec2(aspect, 1.) + .5).rgb;
        color = mix(prior, prior.gbr, .02) * (.925 + .06 * knobs.w);
    }

    float wave = waveform(abs(2. * fract(angle / TAU + .5) - 1.));
    float ring = abs(radius - .22 - .14 * wave - .1 * bands.x);
    vec3 ink = palette(seed + knobs.z + angle / TAU + .08 * time);
    float angleBand = abs(fract(angle/TAU+.25)*2.-1.);
    float fft = spectrum(angleBand);
    float lace = abs(radius-.21-.064*sin(angle*7.-time*.6+2.8*wave+gesture.y+2.*gesture.z)-.11*fft);
    float filament = exp(-lace*205.)+.25*exp(-lace*46.);
    color += (.19+.81*ink)*exp(-ring*170.)*(.67+.52*bands.y);
    color += palette(seed+knobs.z+.38+angle/TAU)*filament*(.27+.61*fft);

    float shock = abs(radius - phase * .85);
    color += palette(seed + knobs.z + .5) * exp(-shock * 120.) * .46 * drums.x * (1. - phase);

    float bar = spectrum(uv.x);
    float floorLine = abs(uv.y - .06 - .22 * bar);
    color += palette(seed + knobs.z + uv.x) * exp(-floorLine * 300.) * .35;
    float water = .07+.032*sin(p.x*15.+time+.84*bar);
    color += ink*exp(-abs(uv.y-water-.13*bar)*175.)*.36;
    return min(color, vec3(1.65));
}
