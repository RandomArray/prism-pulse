vec3 render(vec2 uv) {
    vec2 p = (2. * uv - 1.) * vec2(resolution.x / resolution.y, 1.);
    float angle = atan(p.y, p.x);
    float radius = length(p);
    float folds = 6. + floor(knobs.x * 12.);
    float arc = angle * folds + time * .42 + 1.5*gesture.x;
    float tooth = cos(arc + 3. * radius);
    float fft = spectrum(fract(angle / TAU + .5));
    float shape = .39 + tooth * (.07 + bands.y * .14) + .25 * fft;
    float ripple = sin(angle * 3. + time + gesture.y*2.) * (.025 + .045 * bands.z);
    float dist = abs(radius - shape - ripple);
    float stroke = exp(-dist * (60. + 30. * knobs.y));
    float echoes = pow(.5 + .5 * cos(dist * 68. - time * 2.), 16.) * exp(-dist * 8.);
    float trace = abs(p.y + .58 - waveform(uv.x) * .36);
    float gate = smoothstep(0., .14, uv.x) * (1. - smoothstep(.86, 1., uv.x));
    float scope = exp(-trace * 160.) * gate;
    vec3 ink = palette(angle / TAU + seed + knobs.z + .1 * sin(time * .17));
    vec3 fresh = vec3(.012,.018,.033) + ink * (stroke * .85 + echoes * .17 + fft * .07);
    // A bundle of phase-shifted ribbons weaves behind the outer oscilloscope.
    for (int i=0;i<9;i++) {
        float f = float(i)/8.;
        float a = arc + f*(1.4+gesture.y) - time*.36 + 1.3*gesture.z;
        float radius2 = .19 + .19*f + (.085+.15*fft)*sin(a+f*1.8+radius*2.);
        float delta = abs(radius-radius2);
        float depth = .5+.5*cos(a+f*3.);
        vec3 ribbon = palette(seed+knobs.z+angle/TAU+.25*f+.06*depth);
        fresh += ribbon*(.23+.68*depth)*(.22+bands.y+.26*drums.z)*
                 (exp(-delta*192.)+.19*exp(-delta*38.));
    }
    fresh += (.43+.57*ink)*stroke*(.38+fft);
    fresh += scope * vec3(.42,.70,.92);
    if (!gentle) {
        vec2 trail_uv = .5 + rot(.013) * (uv - .5) * .986;
        fresh = max(fresh, texture(history, trail_uv).rgb * knobs.w * .80);
    }
    return fresh;
}
