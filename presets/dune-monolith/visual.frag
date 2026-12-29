// Colossal slabs stand in an endless desert. Their inscriptions are the live spectrum.
// Abilities: levitate (x), sandstorm (y), eclipse (z).
float h21(vec2 p) {
    vec3 q = fract(p.xyx*vec3(.1031,.103,.0973));
    q += dot(q,q.yzx+31.32);
    return fract((q.x+q.y)*q.z);
}
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f*f*(3.-2.*f);
    return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+1.),f.x),f.y);
}
float dunes(vec2 p) {
    // Warped ridges with a soft windward side and a sharp crest.
    vec2 q = p*.085;
    q.x += .8*noise(q*1.3+seed*20.);
    float a = fract(q.y*.55+.55*noise(q*.7+3.));
    float crest = a < .72 ? smoothstep(0.,1.,a/.72) : pow(1.-(a-.72)/.28,1.4);
    float h = crest*(1.6+2.2*noise(q*.9+8.));
    h += .55*noise(p*.21);
    return h*(.45+1.1*knobs.y)-2.4;
}
const float CELL = 26.;
float hold;
float slab(vec3 p, out vec3 local, out float id) {
    vec2 cell = floor(p.xz/CELL);
    id = h21(cell+seed*17.);
    vec2 spot = (cell+.5)*CELL;
    // Leave a road down the middle so the camera never meets one.
    float side = cell.x < 0. ? -1. : 1.;
    vec3 size = vec3(1.7+1.3*id,7.+11.*fract(id*7.3),.62);
    vec3 at = vec3(spot.x+side*1.5,size.y*.72-1.8,spot.y+(id-.5)*9.);
    float rise = hold*(3.5+7.*fract(id*3.7));
    at.y += rise+.25*hold*sin(time*1.3+id*20.);
    local = p-at;
    local.xz = rot((id-.5)*1.1+hold*(time*.35+id*4.))*local.xz;
    local.xy = rot((fract(id*11.)-.5)*(.16+.3*hold))*local.xy;
    vec3 q = abs(local)-size;
    return length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.)-.05;
}
vec3 sunward;
vec3 dusk;
// The atmosphere alone. Fog and fill light use it so no moon shines through a slab.
vec3 air(vec3 d) {
    float eclipse = powers.z;
    vec3 high = mix(palette(.66+knobs.z-.5)*.3,vec3(.07,.1,.27),.5);
    float y = max(d.y,0.);
    vec3 c = mix(high,dusk*.95,exp(-y*4.2));
    c *= 1.-.86*eclipse;
    float a = acos(clamp(dot(d,sunward),-1.,1.));
    return c+dusk*(exp(-a*5.)*.55+exp(-a*15.)*.6)*(1.-.75*eclipse);
}
vec3 sky(vec3 d) {
    float eclipse = powers.z, y = max(d.y,0.);
    vec3 c = air(d);
    float a = acos(clamp(dot(d,sunward),-1.,1.));
    float disc = smoothstep(.128,.123,a);
    vec3 face = mix(vec3(1.7,1.15,.68),vec3(0.),smoothstep(.0,.55,eclipse));
    c = mix(c,face,disc);
    vec3 up = normalize(cross(sunward,vec3(1.,0.,0.)));
    float angle = atan(dot(d,up),d.x-sunward.x);
    float streams = .55+.45*sin(angle*9.+sin(angle*4.+time*.2)*2.)+.9*spectrum(abs(angle)/3.15);
    c += eclipse*(1.-disc)*vec3(1.,.82,.62)*(exp(-(a-.125)*16.)*streams+1.8*exp(-abs(a-.127)*190.));
    vec2 s = d.xy/max(d.z,.2)*95.;
    float id = h21(floor(s));
    vec2 f = fract(s)-.5;
    c += smoothstep(.95,1.,id)*exp(-dot(f,f)*42.)*(smoothstep(.12,.6,y)*.6+eclipse)*(1.-disc)*(.7+drums.z);
    // A second world hangs low on the horizon.
    vec2 m = d.xy/max(d.z,.2)-vec2(-.62,.38);
    float mr = length(m)/.13;
    if (mr < 1.) {
        vec3 n = vec3(m/.13,sqrt(1.-mr*mr));
        float l = max(dot(n,normalize(vec3(.75,-.25,.25))),0.);
        c = mix(c,c*.7+vec3(.85,.72,.68)*l*(.5+.5*noise(n.xy*9.))*(1.-.6*eclipse),smoothstep(1.,.96,mr));
    }
    return c;
}
vec3 render(vec2 uv) {
    vec2 p = (uv-.5)*vec2(resolution.x/resolution.y,1.);
    dusk = mix(palette(.02+knobs.z-.5),vec3(1.,.46,.22),.55);
    hold = smoothstep(0.,1.,powers.x);
    sunward = normalize(vec3(.12,.2,1.));
    float z = time*(1.2+5.*knobs.x);
    vec3 ro = vec3(2.2*sin(time*.09),0.,z);
    float under = max(max(dunes(ro.xz),dunes(ro.xz+vec2(0.,3.))),dunes(ro.xz+vec2(0.,6.)));
    ro.y = 1.9+.55*under+max(0.,under*.45)+.8;
    vec3 f = normalize(vec3(.1*sin(time*.13)+.05*gesture.x,.045+.09*hold,1.));
    vec3 s = normalize(cross(vec3(.05*gesture.x,1.,0.),f)), u = cross(f,s);
    vec3 d = normalize(p.x*s*1.15+p.y*u*1.15+f);
    float t = .3, id = 0., what = 0., gap;
    vec3 local;
    for (int i=0;i<84;i++) {
        vec3 q = ro+d*t;
        float ground = (q.y-dunes(q.xz))*.62;
        gap = slab(q,local,id);
        // Do not step across a cell border without looking at the next slab.
        vec2 edge = (step(vec2(0.),d.xz)-fract(q.xz/CELL))*CELL/(abs(d.xz)*sign(d.xz)+vec2(1e-4)*sign(d.xz+1e-5));
        float border = min(abs(edge.x),abs(edge.y))+.05;
        float move = min(min(ground,gap),border);
        if (min(ground,gap) < .0015*t+.002) { what = gap < ground ? 2. : 1.; break; }
        t += max(move,.012);
        if (t > 150.) break;
    }
    vec3 c = what > 0. ? vec3(0.) : sky(d);
    float shade = 1.-.88*powers.z;
    vec3 warm = mix(vec3(1.,.72,.45),palette(.05+knobs.z-.5),.3)*shade;
    vec3 q = ro+d*t;
    if (what > 0.) {
        vec3 n;
        vec3 base;
        float glow = 0.;
        if (what < 1.5) {
            vec2 e = vec2(.03+.004*t,0.);
            n = normalize(vec3(dunes(q.xz-e.xy)-dunes(q.xz+e.xy),2.*e.x,dunes(q.xz-e.yx)-dunes(q.xz+e.yx)));
            float wind = sin(q.z*7.+3.*noise(q.xz*.6)+q.x*2.)*exp(-t*.045);
            n = normalize(n+vec3(.05*wind,0.,.17*wind));
            base = mix(vec3(.83,.46,.25),palette(.06+knobs.z-.5),.25)*(.86+.14*noise(q.xz*30.));
            float sparkle = step(.9965,h21(floor(q.xz*50.)))*exp(-t*.12);
            glow = sparkle*(.3+2.*drums.z);
        } else {
            vec3 a = abs(local);
            n = vec3(0.);
            // Slabs lean very little, so their dominant local axis is a good normal.
            vec2 e = vec2(.01,-.01);
            vec3 unused; float ignore;
            n = normalize(e.xyy*slab(q+e.xyy,unused,ignore)+e.yyx*slab(q+e.yyx,unused,ignore)
                         +e.yxy*slab(q+e.yxy,unused,ignore)+e.xxx*slab(q+e.xxx,unused,ignore));
            base = vec3(.045,.042,.055);
            // Columns of glyphs light up from the ground with the spectrum.
            vec2 g = vec2(local.x*2.2,local.y*1.5);
            vec2 cell = floor(g), v = fract(g)-.5;
            float kind = h21(cell+id*40.);
            float mark = kind < .33 ? abs(length(v)-.24) : kind < .66 ? min(abs(v.x),abs(v.y)) : abs(abs(v.x)+abs(v.y)-.27);
            mark = smoothstep(.07,.025,mark)*step(max(abs(v.x),abs(v.y)),.36)*step(.3,h21(cell+3.));
            float level = spectrum(fract(id*5.+cell.x*.11)*.8);
            float reach = smoothstep(level*26.+1.+30.*hold,level*20.-2.+26.*hold,local.y+8.);
            glow = mark*reach*(.5+2.2*knobs.w)*(.6+.8*drums.x+1.2*hold)*step(.3,abs(n.z)+.31);
        }
        float key = max(dot(n,sunward),0.);
        // Two short probes toward the sun are enough for long evening shadows.
        float dark = 1.;
        if (key > 0. && what < 1.5) {
            float k = .6;
            vec3 unused; float ignore;
            for (int i=0;i<10;i++) {
                vec3 o = q+n*.05+sunward*k;
                float b = min(slab(o,unused,ignore),(o.y-dunes(o.xz))*1.4);
                dark = min(dark,7.*b/k+.1);
                k += clamp(b,.35,3.2);
                if (dark < .05) break;
            }
            dark = clamp(dark,0.,1.);
        }
        vec3 fill = air(normalize(vec3(n.x,abs(n.y)*.5+.12,-.1)))*(.5+.3*n.y)+.03*shade;
        c = base*(fill+warm*key*dark*3.1);
        c += warm*pow(1.-max(dot(n,-d),0.),4.)*(what > 1.5 ? .55 : .16);
        vec3 ink = palette(.5+knobs.z-.5+id*.25+.1*gesture.z);
        c += (what > 1.5 ? ink*1.7 : vec3(1.,.9,.7))*glow;
        if (what < 1.5) c += ink*hold*.12*exp(-abs(fract(length(q.xz-ro.xz)*.05-time*.5)-.5)*14.);
        float fog = 1.-exp(-pow(t*(.0125+.03*powers.y),1.5));
        c = mix(c,air(normalize(vec3(d.x,max(d.y,.015),d.z))),fog);
    }
    if (powers.y > 0.) {
        float veil = 0.;
        for (int i=0;i<4;i++) {
            float k = float(i)+1.;
            vec2 w = vec2(p.x*(1.4+k*.7)+time*(1.6+k*.8),p.y*(4.+k*3.)+k*7.+sin(p.x*3.+time)*.5);
            veil += noise(w)*noise(w*2.7+k)/k;
        }
        vec3 sand = mix(vec3(.75,.38,.18),palette(.04+knobs.z-.5),.25)*shade;
        c = mix(c,sand*(.4+.9*veil),clamp(veil*1.1*smoothstep(.55,-.4,p.y),0.,.9)*powers.y);
    }
    return c;
}
