// Sacred-geometry clockwork drawn as light. Rings are born at the center and
// grow past the viewer, so the figure has no beginning and no end.
// Abilities: unfold (x), flower of life (y), zoom rush (z).
float px;
float ink(float d, float w) { return smoothstep(w+px,w-px*.3,abs(d))+.22*exp(-abs(d)*(26.+50.*knobs.y)); }
float hash1(float x) { return fract(sin(x*41.31+13.5)*3451.18); }
vec2 fold(vec2 p, float n, out float sector) {
    float a = atan(p.y,p.x)/TAU*n;
    sector = floor(a+.5);
    a = (a-sector)*TAU/n;
    return length(p)*vec2(cos(a),sin(a));
}
float petal(vec2 p, float at, float len, float wide) {
    // Vesica: the overlap of two circles.
    p.x -= at;
    float R = (len*len+wide*wide)/(2.*wide);
    return max(length(p-vec2(0.,R-wide)),length(p+vec2(0.,R-wide)))-R;
}
float star(vec2 p, float n, float r) {
    float s;
    vec2 q = fold(p,n,s);
    return dot(q,vec2(cos(.42),sin(.42)*sign(q.y)))-r;
}
vec3 render(vec2 uv) {
    vec2 p = (uv-.5)*vec2(resolution.x/resolution.y,1.)*2.;
    p = rot(.05*gesture.x)*p;
    float r = length(p);
    vec3 c = palette(seed+knobs.z+.4+.05*time)*.055*exp(-r*1.3);
    c += vec3(.004,.004,.012);
    float unfold = powers.x;
    float flow = time*(.075+.1*knobs.w);
    // Two whole turns, so the rings line up again when the rush is over.
    float rush = 2.*(1.-exp(-power_age.z*1.1));
    float count = 5.;
    for (int i=0;i<5;i++) {
        float k = fract(float(i)/count+flow+rush);
        float birth = mod(floor(float(i)/count+flow+rush),2.)*count+float(i)*7.;
        float size = exp2(k*5.2-3.6);
        float fade = smoothstep(0.,.16,k)*smoothstep(1.,.8,k);
        if (fade <= 0.) continue;
        float id = hash1(birth+floor(seed*97.));
        float way = id < .5 ? -1. : 1.;
        vec2 q = rot(way*(time*.12+id*6.+.3*gesture.x)+unfold*way*1.2*sin(k*9.))*p/size;
        px = 1.6/(resolution.y*size)*1.4;
        float w = .0045+.004*knobs.y;
        float n = 6.+floor(id*4.+knobs.x*6.)*2.;
        float s;
        vec2 f = fold(q,n,s);
        float hit = spectrum(abs(s)/n*1.6+.04);
        float open = min(.1+.04*sin(time*.7+id*9.)+.1*hit+.16*unfold,.5*tan(3.14159/n));
        float line = ink(petal(f,.56,.3+.05*drums.w,open),w);
        line += .8*ink(petal(f,.56,.2,open*.55),w);
        vec2 g = fold(rot(TAU*.5/n)*q,n,s);
        line += .8*ink(length(g-vec2(.72+.08*unfold,0.))-min(.075+.06*hit,.62*tan(3.14159/n)),w);
        line += .7*ink(length(q)-.9,w)+.6*ink(length(q)-.95,w*.7)+.5*ink(length(q)-.24,w);
        line += .55*ink(star(rot(-time*.17*way)*q,n*.5,.33+.03*gesture.y),w);
        // Beads carry the beat around the outer rail.
        vec2 b = fold(rot(-TAU*bar_phase/n*way)*q,n*2.,s);
        float bead = length(b-vec2(.925,0.));
        float chase = pow(.5+.5*cos(TAU*(s/(n*2.)-bar_phase)),8.);
        line += smoothstep(.02+px,.02-px,bead)*(.5+1.8*chase*(1.-phase*.6))+.02*drums.z/(bead+.03);
        // Interference of two radial combs gives the plates their engraved shimmer.
        float comb = sin(f.x*140.)*sin(atan(q.y,q.x)*n*6.);
        float plate = smoothstep(.03,-.02,petal(f,.56,.3,open));
        line += plate*(.05+.14*smoothstep(.2,1.,comb))*(1.+2.*hit);
        vec3 tone = palette(seed+knobs.z+id*.55+.3*k+.16*length(q)+.1*gesture.z);
        tone = mix(tone,vec3(1.,.86,.6),.3);
        c += tone*line*fade*(.5+.4*hit+.25*drums.x);
    }
    if (powers.y > 0.) {
        // Hexagonal circle lattice, drawn outward from the center.
        px = 1.5/resolution.y;
        float R = .3+.02*drums.x;
        vec2 q = rot(time*.06)*p;
        float front = power_age.y*1.7;
        float lattice = 0.;
        vec2 basis = vec2(R,R*.8660254);
        float row = floor(q.y/basis.y+.5);
        for (int y=-1;y<=1;y++) for (int x=-1;x<=1;x++) {
            float at = row+float(y);
            float shiftX = mod(at,2.)*.5;
            vec2 o = vec2((floor(q.x/R-shiftX+.5)+float(x)+shiftX)*R,at*basis.y);
            float reach = smoothstep(front,front-.5,length(o));
            lattice += ink(length(q-o)-R,.0035)*reach;
        }
        c += mix(vec3(1.,.83,.5),palette(seed+knobs.z+r*.4-time*.1),.4)*lattice*powers.y*.42*exp(-r*.35);
    }
    // Center: a small sun shaped by the waveform.
    float a = atan(p.y,p.x);
    float core = .045+.02*drums.w+.03*waveform(abs(a)/3.1416)+.02*pulse;
    c += vec3(1.,.9,.72)*(.006/(abs(r-core)+.004)+.5*exp(-r*22.));
    return min(c,vec3(3.));
}
