// The horizon, gas giant and ring system share the same sky in the
// direct view and in the reflections on the moving sea.
float hash(vec2 p) {
    vec3 q = fract(p.xyx * vec3(.1031,.103,.0973));
    q += dot(q,q.yzx+31.32);
    return fract((q.x+q.y)*q.z);
}
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f*f*(3.-2.*f);
    return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),
               mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);
}
float mist(vec2 p) {
    float h=0., a=.53;
    for (int i=0;i<5;i++) {
        h += a*noise(p);
        p=mat2(1.65,1.22,-1.22,1.65)*p+13.;
        a *= .49;
    }
    return h;
}
vec3 sky(vec2 p, float t, bool reflection) {
    float y=max(0.,p.y);
    vec2 sun=p-vec2(-.46+.08*sin(t*.038),.073);
    float d=length(sun);
    vec3 fire=mix(vec3(1.,.23,.08),vec3(1.,.62,.22),knobs.z);
    vec3 air=mix(vec3(.035,.25,.34),vec3(.29,.088,.38),knobs.z+.16*gesture.z);
    vec3 c=vec3(.006,.009,.047)+air*(.17+.92*exp(-y*4.));
    c+=fire*exp(-y*9.)*.64;
    if (!reflection) {
        float cloud=mist(p*vec2(3.,6.)+vec2(t*.015,seed*50.));
        c+=air*pow(cloud,3.)*2.2;
        vec2 stars=p*vec2(100.,100.)+seed*41.;
        float r=hash(floor(stars));
        vec2 v=fract(stars)-.17-.66*vec2(fract(r*226.),fract(r*537.));
        c+=vec3(.67,.89,1.)*exp(-dot(v,v)*124.)*smoothstep(.89,.999,r)
           *smoothstep(.04,.39,y)*(.72+.28*sin(90.*r+t*2.)+.56*drums.z);
    }
    // Near half of the inclined ring passes in front of the planet.
    vec2 q=rot(-.18-.52*knobs.y-.05*sin(t*.11+seed*TAU))*
           (p-vec2(.32+.055*cos(t*.064),.278+.032*sin(t*.09)))/.236;
    float rr=length(q);
    float tilt=.26+.047*sin(t*.19);
    float ring=length(vec2(q.x,q.y/tilt));
    float edge=exp(-abs(rr-1.)*12.);
    c+=vec3(.16,.45,.9)*edge*.63;
    if (rr<1.) {
        vec3 n=vec3(q,sqrt(max(0.,1.-rr*rr)));
        float light=max(0.,dot(n,normalize(vec3(-.91,-.3,-.12))));
        float coord=q.y+.034*noise(vec2(q.x*5.+t*.16,16.*q.y))+.045*n.z;
        float gas=mist(vec2(q.x*2.-t*.044,coord*30.+seed*40.));
        vec3 surface=mix(air*.52,fire*1.44,gas);
        float shadow=smoothstep(.04,.15,abs(q.y+.27*n.z));
        c=vec3(.021,.025,.094)+air*.23+surface*(.1+light*1.65)*(.33+.67*shadow);
        c+=vec3(.25,.65,1.)*pow(1.-n.z,3.)*(.7+light);
    }
    if (ring>1.23 && ring<2.92 && (rr>=1. || q.y<0.)) {
        float grain=reflection ? .5 : noise(vec2(ring*54.,seed*12.));
        float dust=.23+.47*grain+.3*noise(vec2(24.*ring,1.));
        dust*=smoothstep(.012,.041,abs(ring-2.23))*smoothstep(.01,.025,abs(ring-1.56));
        dust*=smoothstep(1.23,1.47,ring)*(1.-smoothstep(2.5,2.92,ring));
        float lit=.88+.38*spectrum((ring-1.23)/1.7)+.23*gesture.z;
        c=mix(c,mix(vec3(.56,.73,1.),vec3(1.,.63,.35),grain)*lit,dust);
    }
    c+=fire*(.013/(d*d+.007)+.52*exp(-abs(sun.y)*22.-abs(sun.x)*3.));
    c+=vec3(3.,2.1,1.3)*(1.-smoothstep(.048,.051,d));
    // Backlit ridges, with a gap below the setting sun.
    float ridge=.006+(.028+.076*smoothstep(.02,.55,abs(sun.x)))*
                mist(vec2(p.x*8.+seed*35.,5.));
    if (reflection) c=mix(air*.29+fire*.21, c, smoothstep(.002,ridge+.024,y));
    else if (y<ridge) c=mix(air*.29+fire*.21, c, smoothstep(ridge-.003,ridge,y));
    return c+fire*.22*exp(-y*80.);
}

vec3 render(vec2 uv) {
    float t=time+seed*17.;
    vec2 p=(uv-.5)*vec2(resolution.x/resolution.y,1.)*1.18;
    p.y+=.105+.008*sin(t*.37);
    p.x+=.048*sin(t*.09);
    if (p.y>=0.) return sky(p,t,false);

    // Analytic slopes of travelling waves. Filter out wavelets smaller
    // than a pixel as the plane recedes into the distance.
    float z=1./max(.001,-p.y);
    vec2 sea=vec2(z*p.x,z+t*.74);
    vec2 slope=vec2(0.);
    float height=0., freq=.84, amplitude=1.;
    vec2 wind=vec2(.63,.78);
    for (int i=0;i<10;i++) {
        float a=dot(wind,sea)*freq+t*sqrt(freq)*.92+height*1.8;
        float filterWeight=1./(1.+1.7*freq*z*z/resolution.y);
        float wave=sin(a);
        height+=wave*amplitude*.34;
        slope+=wind*cos(a)*filterWeight*sqrt(amplitude)*(.75+.25*wave);
        wind=rot(2.31+knobs.w*.86)*wind;
        amplitude*=.72;
        freq*=1.61;
    }
    float strength=.06+.135*knobs.x+.058*drums.w;
    vec3 normal=normalize(vec3(slope.x*strength,1.,slope.y*strength*.65));
    vec3 incident=normalize(vec3(p,1.));
    vec3 ray=reflect(incident,normal);
    vec2 horizon=ray.xy/max(.24,ray.z);
    horizon.y=abs(horizon.y);
    vec3 c=sky(horizon,t,true);
    float fresnel=pow(1.-clamp(-dot(incident,normal),0.,1.),3.);
    c*=vec3(.55,.7,.89)*(.56+.41*fresnel);
    float crest=smoothstep(.18,.63,height)*smoothstep(0.,.19,-p.y);
    c+=vec3(.01,.49,.62)*crest*(.22+.74*drums.w+.35*bands.x);
    c+=vec3(.4,.9,1.)*pow(max(0.,dot(ray,normalize(vec3(-.46,.09,1.)))),360.)
       *(.55+drums.z);
    return c;
}
