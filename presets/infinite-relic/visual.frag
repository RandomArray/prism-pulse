// An Apollonian gasket carved out of gold and lapis, detailed at every scale.
// Abilities: ignite (x), metamorph (y), hyperspace (z).
float shape;
vec4 trap;
float map(vec3 p) {
    float scale = 1.;
    trap = vec4(9.);
    for (int i=0;i<8;i++) {
        p = -1.+2.*fract(.5*p+.5);
        float r2 = dot(p,p);
        trap = min(trap,vec4(abs(p),r2));
        float k = shape/r2;
        p *= k;
        scale *= k;
    }
    return .25*abs(p.y)/scale;
}
vec3 render(vec2 uv) {
    vec2 p = (uv-.5)*vec2(resolution.x/resolution.y,1.);
    shape = 1.13+.13*knobs.y+.018*sin(time*.21+seed*9.)+.008*gesture.y+.05*sin(powers.y*3.1416)+.07*powers.y;
    float t0 = time*(.03+.12*knobs.x)+seed*20.;
    // Weave between the largest spheres, which sit on the odd lattice points.
    vec3 ro = vec3(1.+.12*cos(t0*1.7),.92+.12*sin(t0*1.3),t0);
    vec3 f = normalize(vec3(.32*sin(t0*1.1),.2*cos(t0*.9),1.));
    vec3 s = normalize(cross(vec3(sin(t0*.6+.2*gesture.x),cos(t0*.6),0.),f)), u = cross(f,s);
    float lens = 1.2+1.5*powers.z*dot(p,p)+.9*powers.z;
    vec3 d = normalize((p.x*s+p.y*u)*lens+f);
    float t = .01+.01*fract(sin(dot(gl_FragCoord.xy,vec2(12.9,78.2)))*437.), h = 1., steps = 0.;
    float near = 0.;
    for (int i=0;i<110;i++) {
        h = map(ro+d*t);
        if (h < .0006*t+.00005 || t > 9.) break;
        near += exp(-h*150.)*exp(-t*.7);
        t += h;
        steps += 1.;
    }
    vec3 hot = mix(palette(.03+knobs.z-.5),vec3(1.,.42,.1),.5);
    vec3 cool = mix(palette(.6+knobs.z-.5),vec3(.12,.3,.85),.4);
    vec3 fogColor = cool*.075+hot*.06*pow(max(d.z,0.),6.);
    fogColor += hot*(.5+.7*drums.w)*pow(max(dot(d,f),0.),90.)*.5;
    vec3 c = fogColor;
    if (t < 9.) {
        vec3 q = ro+d*t;
        vec4 mark = trap;
        vec2 e = vec2(1.,-1.)*max(.0006*t,.00012);
        vec3 n = normalize(e.xyy*map(q+e.xyy)+e.yyx*map(q+e.yyx)+e.yxy*map(q+e.yxy)+e.xxx*map(q+e.xxx));
        float ao = pow(clamp(1.-steps/110.,0.,1.),1.6)*smoothstep(0.,.35,mark.w+.12);
        vec3 lamp = normalize(ro+f*.8+u*.25-q);
        float dl = max(dot(n,lamp),0.);
        float rim = pow(1.-max(dot(n,-d),0.),4.);
        float metal = smoothstep(.22,.5,mark.w+.25*mark.x);
        vec3 gold = mix(vec3(1.,.68,.3),palette(.08+knobs.z-.5),.25);
        vec3 lapis = mix(vec3(.06,.13,.42),cool,.35);
        vec3 base = mix(lapis,gold,metal);
        vec3 refl = reflect(d,n);
        float env = .5+.5*sin(refl.y*7.+refl.x*3.+time*.2);
        c = base*(.2+1.35*dl)*ao;
        c += base*metal*env*env*.8*ao;
        c += mix(vec3(1.),gold,.5)*pow(max(dot(refl,lamp),0.),42.)*(.5+metal)*ao;
        c += cool*rim*.55*ao;
        // Seams of ember follow the orbit trap and climb with the music.
        float vein = exp(-abs(mark.y-.035-.03*sin(q.z*6.-time*.8))*95.)+.6*exp(-mark.x*60.);
        float band = spectrum(fract(mark.w*1.7+q.z*.21)*.8);
        float fire = (.16+1.5*band+.7*drums.x)*(.25+1.5*knobs.w)+4.5*powers.x;
        float wave = exp(-abs(t-power_age.x*2.6)*3.)*powers.x*2.4;
        c += hot*vein*(fire+wave)*.62*(.3+ao);
        c = mix(fogColor,c,exp(-t*t*.12));
    }
    c += hot*near*(.004+.012*powers.x+.006*drums.w);
    if (powers.z > 0.) {
        float a = atan(p.y,p.x), r = length(p);
        float lane = floor(a*46.);
        float id = fract(sin(lane*91.7)*431.3);
        float go = fract(id*7.+time*(1.2+id));
        float streak = exp(-abs(fract(a*46.)-.5)*9.)*smoothstep(.22,0.,abs(r-go*1.2))*r;
        c += mix(cool,vec3(1.),.5)*streak*step(.62,id)*powers.z*1.5;
    }
    return c;
}
