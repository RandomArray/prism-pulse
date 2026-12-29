// Suspended ferrofluid in a dark studio. A sequence of magnetic lobes
// separates and reforms as the spectrum moves across the pole pieces.
vec4 lobes[10];
vec3 alloy, cool;
float clockwork;

void magnetize() {
    clockwork=time*.66+seed*TAU;
    float hue=.068+.6*(knobs.z-.5)+.055*gesture.z+.038*sin(TAU*seed);
    alloy=palette(hue);
    alloy=alloy*alloy*vec3(1.25,1.,.91);
    cool=palette(hue+.52)*vec3(.66,.83,1.);
    for (int i=0;i<10;i++) {
        float f=float(i);
        float a=TAU*f*.1+.48*clockwork+.33*gesture.x;
        float wave=sin(3.*a+clockwork+.6*gesture.y)+.4*cos(clockwork*2.-f);
        float reach=1.045+.38*wave+.58*(knobs.x-.5)+.11*drums.w;
        vec3 p=vec3(cos(a)*reach,sin(a)*reach*.85,.52*sin(2.*a+clockwork));
        p.xz=rot(.32*sin(.7*clockwork)+.28*gesture.x)*p.xz;
        float band=spectrum((f+.5)/10.);
        lobes[i]=vec4(p,.18+.103*cos(f*3.+clockwork)+.164*band+.062*drums.y);
    }
}
float merge(float a,float b,float k) {
    float h=max(0.,k-abs(a-b));
    return min(a,b)-h*h/(4.*k);
}
float field(vec3 p) {
    vec3 q=p;
    q.xz=rot(clockwork*.48)*q.xz;
    float twist=.15*sin(q.y*3.1+clockwork*1.6);
    q.xy+=twist*vec2(q.z,q.x);
    float core=length(q*vec3(.99,1.12,1.))-.76;
    float d=core;
    float softness=.15+knobs.y*.46+.1*drums.w;
    for (int i=0;i<10;i++) {
        vec4 s=lobes[i];
        d=merge(d,length(p-s.xyz)-s.w,softness);
    }
    // Small capillary waves catch the long strip lights.
    vec3 ripple=sin(q*vec3(9.,11.,7.)+vec3(clockwork,-clockwork,clockwork*.7));
    return d+(.016+.023*drums.x)*ripple.x*ripple.y*ripple.z;
}
vec3 normalAt(vec3 p) {
    vec2 e=vec2(.002,-.002);
    return normalize(e.xyy*field(p+e.xyy)+e.yyx*field(p+e.yyx)
                    +e.yxy*field(p+e.yxy)+e.xxx*field(p+e.xxx));
}
vec3 studio(vec3 r) {
    // Opposite banks of warm and cold rectangular softboxes, and
    // narrow specular strips reflected around the sides of the fluid.
    vec3 lamp=mix(cool,alloy,smoothstep(-.3,.3,r.x));
    float panel=smoothstep(.5,.82,r.y);
    float strip=abs(r.y+.23*r.x-.21);
    float rim=abs(r.z+.15);
    vec3 c=vec3(.008,.011,.023)+lamp*.1;
    c+=mix(lamp,vec3(1.),.72)*panel*2.7;
    c+=lamp*exp(-strip*8.)*.82;
    c+=(.4+.6*lamp)*exp(-strip*44.)*2.4;
    c+=lamp*(exp(-rim*6.)+1.45*exp(-rim*51.));
    c+=alloy*pow(max(0.,-r.y),7.)*.7;
    c+=vec3(1.,.91,.72)*exp(-abs(r.y+.55)*34.)*1.25;
    return c;
}
vec3 gallery(vec2 p) {
    float r=length(p);
    float angle=atan(p.y,p.x+.00001);
    float h=abs(r-1.74);
    float arc=.5+.5*cos(3.*angle+clockwork*1.1);
    float ticks=fract(angle*144./TAU);
    float notch=smoothstep(.13,.27,ticks)*(1.-smoothstep(.67,.82,ticks));
    float volume=spectrum(abs(angle)/3.14159);
    float bars=notch*smoothstep(1.80,1.813,r)*(1.-smoothstep(1.84,1.85,r-volume*.22));
    vec3 c=vec3(.011,.009,.021);
    c+=alloy*(.18*exp(-h*3.3)+.14*exp(-r*r*.58));
    float ring=1.6*exp(-h*114.)+.36*exp(-h*20.)+.42*exp(-abs(r-1.68)*130.);
    c+=knobs.w*alloy*(ring*(.46+arc)+bars*(.32+.64*drums.z));
    c+=cool*.37*exp(-abs(r-2.08)*180.)*(.2+arc);
    c+=cool*.05*smoothstep(.18,1.6,-p.x);
    // The two magnetic poles trace fine lines behind the outer dial.
    if (r>2.08) {
        float x=abs(p.x)-2.08;
        float falloff=smoothstep(2.08,2.4,r)*knobs.w;
        float stream=0.;
        for (int i=0;i<13;i++) {
            float a=float(i)/12.-.5;
            float f=.5+.5*cos(3.*x+clockwork+a*6.+gesture.y);
            float y=x*(a*1.5+.31*sin(2.*x-1.3*clockwork+a*5.)+.13*gesture.x);
            float d=abs(p.y-y);
            stream+=(.054+.44*f*f*f)*exp(-d*81.);
        }
        c+=mix(cool,alloy,.5+.5*sin(2.*x+clockwork))*falloff*stream;
    }
    return c;
}
vec3 render(vec2 uv) {
    magnetize();
    vec2 screen=(uv-.5)*vec2(resolution.x/resolution.y,1.)*4.54;
    vec3 eye=vec3(0.,.12,-6.8);
    vec3 ray=normalize(vec3(screen.x,screen.y-.12,6.8));
    vec3 c=gallery(screen);
    float b=dot(ray,eye);
    float disc=b*b-dot(eye,eye)+2.6*2.6;
    if (disc<0.) return c;
    float t=-b-sqrt(disc);
    for (int i=0;i<70;i++) {
        vec3 p=eye+ray*t;
        float d=field(p);
        if (d<.0019) {
            vec3 n=normalAt(p);
            float facing=clamp(-dot(n,ray),0.,1.);
            vec3 r=reflect(ray,n);
            float fresnel=pow(1.-facing,3.);
            float ao=clamp(field(p+n*.28)/.28,0.,1.);
            float occlusion=smoothstep(.02,.56,field(p+r*.68));
            vec3 film=palette(seed+.35+.34*facing+.085*sin(p.y*5.+clockwork));
            vec3 metal=mix(.5+.5*film,vec3(1.),.31+fresnel*.69);
            c=studio(r)*metal*(.24+.76*occlusion)*(.42+.58*ao);
            c+=mix(cool,alloy,.5+.5*n.x)*fresnel*1.36;
            c+=alloy*pow(max(0.,dot(r,normalize(vec3(1.,.3,-.5)))),56.)*2.;
            break;
        }
        t+=d*.69;
        if (t>8.95) break;
    }
    return c;
}
