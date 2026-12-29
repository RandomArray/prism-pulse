// Curtains of light above snowbound ranges and a black mirror lake.
// Abilities: solar storm (x), meteor shower (y), first light (z).
float hash1(vec2 p) {
    vec3 q = fract(p.xyx*vec3(.1031,.103,.0973));
    q += dot(q,q.yzx+31.32);
    return fract((q.x+q.y)*q.z);
}
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f*f*(3.-2.*f);
    return mix(mix(hash1(i),hash1(i+vec2(1,0)),f.x),mix(hash1(i+vec2(0,1)),hash1(i+1.),f.x),f.y);
}
float ridged(float x, float s) {
    float h = 0., a = .55;
    for (int i=0;i<6;i++) {
        h += a*(1.-abs(2.*noise(vec2(x,s+float(i)*7.3))-1.));
        x *= 2.07; a *= .48;
    }
    return h;
}
vec3 curtains(vec3 d) {
    // Integrate thin sheets, from the green lower hem to violet rays high up.
    vec3 sum = vec3(0.);
    float t = time*.16+seed*30.;
    float storm = powers.x;
    float jitter = hash1(gl_FragCoord.xy)*.9;
    for (int i=0;i<22;i++) {
        float h = (float(i)+jitter)/22.;
        float reach = (1.05+h*1.35)/(d.y+.16);
        vec2 p = vec2(d.x,d.z)*reach;
        p += .42*vec2(sin(p.y*1.1+t*1.6),cos(p.x*.9-t))+gesture.x*.05;
        float bend = p.y*.62+.75*sin(p.x*.72+t)+.3*sin(p.x*2.1-t*1.7+gesture.y);
        float sheet = abs(fract(bend*.5+.1*knobs.x)-.5)*2.;
        float line = exp(-sheet*(15.-7.*storm-4.*knobs.x));
        float rays = .35+.65*noise(vec2(p.x*9.+t*2.2,bend*2.));
        float band = spectrum(.04+.7*fract(p.x*.17+.5));
        float fall = exp(-h*(3.4-1.7*storm))*smoothstep(0.,.05,h);
        vec3 ink = mix(palette(.38+knobs.z-.5+.05*gesture.z),palette(.77+knobs.z-.5),smoothstep(.05,.62,h));
        ink = mix(ink,vec3(1.,.13,.22),storm*smoothstep(.35,.9,h)*.8);
        sum += ink*line*rays*fall*(.55+1.1*band+.5*drums.w+.1*storm);
    }
    return sum*.46*smoothstep(.0,.16,d.y);
}
vec3 heavens(vec3 d, bool mirror) {
    float dawn = powers.z;
    float y = max(d.y,0.);
    vec3 c = mix(vec3(.012,.03,.075),vec3(.002,.004,.018),smoothstep(0.,.55,y));
    c += vec3(.02,.085,.1)*exp(-y*9.);
    c += dawn*(vec3(1.,.4,.14)*exp(-y*5.5-abs(d.x+.12)*.9)*1.25+vec3(.34,.17,.46)*exp(-y*2.2)*.7);
    vec2 s = vec2(atan(d.x,d.z),d.y)*130.;
    float id = hash1(floor(s));
    vec2 f = fract(s)-.5;
    float star = smoothstep(.955,.999,id)*exp(-dot(f,f)*44.);
    c += star*mix(vec3(.6,.8,1.),vec3(1.,.8,.6),fract(id*91.))*(.55+.4*sin(time*2.+id*300.)+drums.z)*(1.-.7*dawn);
    if (!mirror) {
        float dust = noise(d.xy*4.+9.)*noise(d.xy*11.+3.);
        c += vec3(.12,.1,.24)*dust*exp(-pow((d.y-.35-d.x*.42)*4.,2.))*.6;
    }
    c += curtains(d)*(1.-.45*dawn);
    // A steady oval glows low over the horizon even between displays.
    float arc = d.y-.2-.05*sin(d.x*1.7+time*.05)+.12*d.x*d.x;
    c += palette(.42+knobs.z-.5)*exp(-abs(arc)*(arc > 0. ? 6. : 20.))*(.17+.22*drums.w)*(.75+.25*sin(d.x*31.+time*.6))*(1.-.6*dawn);
    // Meteors radiate from one point, each on its own clock.
    if (powers.y > 0.) for (int i=0;i<9;i++) {
        float k = float(i);
        float life = power_age.y*.85-k*.13;
        float cycle = floor(max(life,0.));
        float q = fract(max(life,0.));
        if (life < 0.) continue;
        vec2 from = vec2(hash1(vec2(k,cycle))*2.2-1.1,.42+.42*hash1(vec2(k+4.,cycle)));
        vec2 way = normalize(vec2(-.8+.35*hash1(vec2(k,3.)),-.44));
        vec2 v = d.xy/max(d.z,.3)-from-way*q*1.5;
        float along = clamp(dot(v,-way),0.,.42*smoothstep(0.,.25,q));
        float gap = length(v+way*along);
        c += vec3(.75,.92,1.)*(.0016/(gap+.0009))*exp(-along*8.)*(1.-q)*powers.y;
    }
    return c;
}
float flank(vec2 q) {
    // Spurs and gullies that run downhill from the crest.
    float h = 0., a = .5;
    for (int i=0;i<5;i++) {
        h += a*(1.-abs(2.*noise(q)-1.));
        q = mat2(1.62,.74,-.74,1.62)*q+4.7;
        a *= .55;
    }
    return h;
}
vec3 land(vec2 p, vec3 c, bool mirror) {
    // Four ranges, back to front. The far summits stand in the gap between the near walls.
    vec3 glow = mix(palette(.4+knobs.z-.5),vec3(.62,.78,.95),.45)*(.55+.8*powers.x+.45*drums.w)+.1;
    for (int i=0;i<4;i++) {
        float k = float(i), near = k/3.;
        float x = p.x*mix(2.1,3.,near)+k*9.+seed*40.+time*.01*near;
        float wall = smoothstep(.05+.24*near,1.05,abs(p.x+.1*sin(k*2.4+seed*9.)));
        float top = mix(.2,.03,sqrt(near))+wall*mix(.05,.3,near);
        top *= (.3+.85*ridged(x,k))*(.55+.9*knobs.y);
        if (p.y > top) continue;
        float down = top-p.y;
        vec2 q = vec2(x*2.6+down*3.*sin(x*1.7),down*9.+k*3.);
        float h = flank(q), side = h-flank(q+vec2(.14,.07));
        float snow = .25+.75*smoothstep(.3,.6,h+.2-down*1.1);
        float light = clamp(.5+side*2.6,0.,1.);
        vec3 face = mix(vec3(.018,.024,.04)*(.5+h),vec3(.5,.6,.72)*(.06+light*light*1.2),snow);
        face *= glow;
        face += powers.z*vec3(1.,.4,.2)*(.08+snow)*smoothstep(.45,1.,light)*.62;
        vec3 haze = vec3(.012,.045,.075)+glow*.075+powers.z*vec3(.34,.14,.13);
        c = mix(face,haze,clamp(.72*(1.-near)*exp(-p.y*3.)+.4*exp(-p.y*40.),0.,1.));
    }
    return c;
}
vec3 view(vec2 p, bool mirror) {
    vec3 d = normalize(vec3(p,1.05));
    return land(p,heavens(d,mirror),mirror);
}
vec3 render(vec2 uv) {
    vec2 p = (uv-.5)*vec2(resolution.x/resolution.y,1.);
    p.y += .2;
    p.x += .03*sin(time*.07);
    if (p.y > 0.) return view(p,false);
    // Lake: mirror the view and perturb it more as the water gets closer.
    float z = .11/max(.004,-p.y);
    float still = .012+.05*(1.-knobs.w);
    vec2 w = vec2(p.x*z*20.,z*11.+time*.35);
    float ripple = noise(w)+.5*noise(w*2.3+time*.4)-.75;
    float ring = length(vec2(p.x*z*8.,z*8.-3.));
    ripple += sin(ring*9.-time*5.)*exp(-ring*.6)*drums.x*.8;
    vec2 q = vec2(p.x+ripple*still*.6,-p.y+ripple*still*(1.+drums.w)*smoothstep(0.,.12,-p.y));
    q.y = max(q.y,.0008);
    vec3 c = view(q,true);
    float fresnel = mix(.92,.45,smoothstep(0.,.42,-p.y));
    c = c*fresnel*vec3(.82,.95,1.)+vec3(.0,.006,.013);
    c += vec3(.35,.8,.75)*exp(-abs(p.y)*170.)*.08;
    // Ice floes catch the light close to the shore.
    float ice = smoothstep(.7,.78,noise(vec2(p.x*z*9.+3.,z*13.)))*smoothstep(.06,.3,-p.y);
    c = mix(c,vec3(.12,.2,.26)+palette(.4+knobs.z-.5)*(.12+.25*powers.x)+vec3(.4,.2,.1)*powers.z,ice*.55);
    return c;
}
