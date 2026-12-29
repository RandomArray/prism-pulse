// Flight through a canyon of thunderheads. Real volume, marched front to back.
// Abilities: lightning (x), cyclone (y), golden hour (z).
float h31(vec3 p) {
    p = fract(p*vec3(.1031,.11369,.13787));
    p += dot(p,p.yzx+19.19);
    return fract((p.x+p.y)*p.z);
}
float noise(vec3 p) {
    vec3 i = floor(p), f = fract(p);
    f = f*f*(3.-2.*f);
    return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),
               mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+1.),f.x),f.y),f.z);
}
float travel;
vec2 path(float z) { return vec2(1.5*sin(z*.13+seed*9.),.6*sin(z*.17+2.)); }
float density(vec3 p, float fine) {
    vec3 q = p;
    q.xy -= path(p.z);
    float r = length(q.xy*vec2(.82,1.));
    if (powers.y > 0.) q.xy = rot(powers.y*(2.6*exp(-r*.35)+.35*q.z*.3-time*.6))*q.xy;
    float n = noise(q*.62+vec3(0.,time*.05,0.))*.6;
    n += noise(q*1.35+4.)*.28;
    // Finer octaves fade before the march gets too coarse to resolve them.
    if (fine > .02) n += fine*((noise(q*3.1-vec3(time*.09))-.5)*.2+(noise(q*6.7)-.5)*.1*fine);
    n += .06;
    // Cloud walls with a nave left open along the route.
    float open = 1.55+.4*sin(q.z*.5)-.45*powers.y+.35*drums.w;
    float wall = smoothstep(open-1.2,open+2.1,r);
    return clamp((n*(.75+.3*wall)+wall*.42-.74+.2*(knobs.y-.5))*3.,0.,1.);
}
vec3 render(vec2 uv) {
    vec2 p = (uv-.5)*vec2(resolution.x/resolution.y,1.);
    travel = time*(.5+2.*knobs.x);
    vec3 ro = vec3(path(travel),travel);
    vec3 ahead = vec3(path(travel+4.),travel+4.);
    vec3 f = normalize(ahead-ro), s = normalize(cross(vec3(.12*gesture.x,1.,0.),f)), u = cross(f,s);
    vec3 d = normalize(p.x*s*1.25+p.y*u*1.25+f);
    float gold = powers.z;
    vec3 sun = normalize(vec3(.16,.24,1.));
    float glare = max(dot(d,sun),0.);
    vec3 cold = mix(palette(.6+knobs.z-.5),vec3(.4,.5,.75),.55);
    vec3 warm = mix(palette(.96+knobs.z-.5+.12*sin(seed*31.)),vec3(1.,.6,.33),.62+.3*gold);
    vec3 sky = mix(cold*.09,warm*(.5+.2*gold),pow(glare,3.));
    sky += warm*(pow(glare,24.)*(.7+.5*gold)+pow(glare,300.)*2.);
    vec3 light = vec3(0.);
    float through = 1.;
    float t = .3+.12*h31(vec3(gl_FragCoord.xy,3.));
    // Strikes: a few hidden sources that flicker inside the cloud.
    vec3 boltA = vec3(path(travel+5.),travel+5.)+vec3(1.9*sin(floor(power_age.x*5.)*2.4+3.),1.1,0.);
    vec3 boltB = vec3(path(travel+9.),travel+9.)+vec3(-2.6,.7*sin(floor(time*.7)*5.),0.);
    float flicker = gentle ? .3 : .45+.55*step(.35,fract(sin(floor(power_age.x*14.)*7.1)*91.7));
    float strike = powers.x*flicker*3.4;
    float glow = (.2+1.6*drums.x*(.3+knobs.w)+.5*drums.y);
    vec3 volt = mix(palette(.68+knobs.z-.5),vec3(.75,.85,1.),.6);
    for (int i=0;i<34;i++) {
        vec3 q = ro+d*t;
        float m = density(q,smoothstep(6.5,1.5,t));
        if (m > .01) {
            float side = density(q+sun*.55,0.);
            float lit = exp(-side*2.2);
            vec3 c = mix(cold*.10,warm*(.92+.35*gold),lit*(.4+.6*pow(glare,2.)));
            c += cold*.16*(q.y-ro.y+1.5)*.35;
            vec3 a = q-boltA, b = q-boltB;
            c += volt*(strike/(.35+dot(a,a)*.7)+glow/(.8+dot(b,b)*1.3));
            c = mix(c,sky,1.-exp(-t*t*.0065));
            float alpha = 1.-exp(-m*(.2+t*.05)*3.);
            light += through*alpha*c;
            through *= 1.-alpha;
            if (through < .02) break;
        }
        t += .17+t*.082;
    }
    light += sky*through;
    // The visible channel of the bolt, forked and in front of the far cloud.
    if (powers.x > 0.) {
        vec3 local = boltA-ro;
        vec2 at = vec2(dot(local,s),dot(local,u))/(1.25*max(dot(local,f),.1));
        vec2 v = p-at;
        float seedling = floor(power_age.x*5.);
        float jag = 0., a = .16, k = 1.7;
        for (int i=0;i<5;i++) {
            jag += a*(abs(fract(v.y*k+seedling*.37+float(i)*.31)-.5)*2.-.5);
            a *= .55; k *= 2.1;
        }
        float bolt = .0035/(abs(v.x+jag)+.0015);
        float fork = .0018/(abs(v.x+jag*1.6+(v.y+.1)*.6)+.0015)*step(v.y,-.02);
        light += volt*(bolt+fork)*powers.x*flicker*smoothstep(.62,.2,abs(v.y))*.9;
    }
    return light*1.12;
}
