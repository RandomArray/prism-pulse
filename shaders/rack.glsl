// The effects rack: host abilities, one lens, scene fusion and one look, in a
// single pass over the finished picture. It never feeds back into a scene.
in vec2 uv;
uniform sampler2D image, layer, audio;
uniform float aspect, time, amount, lens_mix, look_mix, layer_mix;
uniform int lens, previous_lens, look, previous_look, fusion;
uniform vec3 powers, power_age, gesture;
uniform vec4 drums;
uniform bool gentle;
out vec4 color;

float luma(vec3 c) { return dot(c,vec3(.27,.64,.09)); }
float hash(vec2 p) {
    vec3 q = fract(p.xyx * vec3(.1031,.103,.0973));
    q += dot(q, q.yxz+33.33);
    return fract((q.x+q.y)*q.z);
}
vec2 mirrorUV(vec2 p) { return 1.-abs(mod(p,2.)-1.); }

// Every lens maps centered, aspect-corrected coordinates to new ones.
// `edge` returns extra light for seams and facets.
vec2 bend(int id, vec2 p, out float edge) {
    edge = 0.;
    float r = length(p), a = atan(p.y,p.x);
    if (id == 1) {
        // Two folding planes that slowly turn with the groove.
        float turn = .35*sin(time*.11)+.12*gesture.x;
        p = rot(turn)*p;
        p.x = abs(p.x) - .16*amount;
        if (amount > .5) p.y = mix(p.y, abs(p.y)-.12, (amount-.5)*2.);
        p = rot(-turn)*p;
    } else if (id == 2) {
        float count = 3.+floor(amount*9.);
        float sector = TAU/count;
        a = abs(mod(a+time*.06+.12*gesture.x,sector)-sector*.5);
        p = r*(1.02+.05*drums.x)*vec2(cos(a),sin(a));
        p = rot(time*.045)*p + vec2(.13*sin(time*.09),.1*cos(time*.07));
        edge = .16*exp(-abs(a)*r*150.);
    } else if (id == 3) {
        // Log-polar self-similarity: the picture contains itself, forever.
        float ratio = mix(1.7,4.2,amount);
        float l = log(max(r,1e-4)/.5) - time*.16;
        float twist = log(ratio)/TAU;
        l += a*twist;
        l = mod(l,log(ratio));
        float radius = .5*exp(l-log(ratio)*.5);
        float angle = a - l*.35;
        p = radius*vec2(cos(angle),sin(angle));
        edge = .22*exp(-min(l,log(ratio)-l)*36.);
    } else if (id == 4) {
        // Stereographic projection wraps the horizon into a small planet.
        float size = mix(.22,.42,amount)*(1.+.06*drums.x);
        float height = log(max(r,.002)/size);
        float around = (a+time*.05)/TAU*2.;
        p = vec2((abs(fract(around)*2.-1.)-.5)*aspect, clamp(height*.42-.2,-.49,.49));
        edge = .1*exp(-abs(r-size)*26.);
    } else if (id == 5) {
        vec2 q = p*4.;
        for (int i=1;i<4;i++)
            q += vec2(sin(q.y*1.7+time*.5+float(i)),cos(q.x*1.5-time*.43+float(i)*2.))*.45;
        p += (q-p*4.)*.05*amount*(1.+.8*drums.w);
    } else if (id == 6) {
        // Voronoi facets, each one tilted like a piece of cut glass.
        float cells = mix(3.5,10.,amount);
        vec2 g = p*cells, base = floor(g), best = vec2(0.);
        float near = 9., second = 9.;
        for (int y=-1;y<2;y++) for (int x=-1;x<2;x++) {
            vec2 c = base+vec2(x,y);
            vec2 o = c+.5+.42*sin(time*.35+TAU*vec2(hash(c),hash(c+17.)));
            float d = distance(g,o);
            if (d < near) { second = near; near = d; best = o; }
            else second = min(second,d);
        }
        vec2 tilt = vec2(hash(floor(best*7.)),hash(floor(best*7.)+5.))-.5;
        p = mix(p,best/cells,.35)+tilt*(.16+.1*drums.y);
        edge = .28*exp(-(second-near)*18.);
    } else if (id == 7) {
        float band = floor((p.y+.5)*mix(8.,46.,amount));
        float wave = texture(audio,vec2(fract(band*.0618),.75)).r;
        float jump = hash(vec2(band,floor(time*2.)))-.5;
        p.x += (wave*.3 + jump*.22*drums.y + .035*sin(band*.7+time))*(.35+amount);
    }
    return p;
}

vec3 sampleScene(vec2 p) {
    vec3 base = texture(image,mirrorUV(.5+p/vec2(aspect,1.))).rgb;
    if (layer_mix <= 0.) return base;
    vec2 q = p;
    if (fusion == 2) {
        // The base scene becomes a pane of moving glass in front of the second one.
        vec2 d = vec2(.006,0.);
        vec2 at = .5+p/vec2(aspect,1.);
        float x = luma(texture(image,at+d).rgb-texture(image,at-d).rgb);
        float y = luma(texture(image,at+d.yx).rgb-texture(image,at-d.yx).rgb);
        q += vec2(x,y)*.34;
    }
    vec3 over = texture(layer,mirrorUV(.5+q/vec2(aspect,1.))).rgb;
    vec3 c;
    if (fusion == 0) c = base+over*(1.-min(base,vec3(1.))*.8);
    else if (fusion == 1) c = mix(over,base,smoothstep(.05,.42,luma(base)));
    else if (fusion == 2) c = mix(over,base,.18+.5*smoothstep(.25,.9,luma(base)));
    else if (fusion == 3) {
        float a = atan(p.y,p.x), r = length(p);
        float w = .5+.5*sin(2.*a+9.*r-time*.7+2.*gesture.x);
        w = smoothstep(.36,.64,w);
        c = mix(base,over,w)+.2*palette(time*.05+r)*exp(-abs(w-.5)*9.);
    } else c = abs(base-over)*1.25;
    return mix(base,c,layer_mix);
}

vec3 sampleLens(int id, vec2 p) {
    float edge;
    vec2 q = bend(id,p,edge);
    vec3 c;
    if (id == 8) {
        // Spectral dispersion along the radius, one tap per band.
        vec2 d = p*(.02+.11*amount)*(.6+.9*drums.x+.25*gesture.x);
        c = vec3(0.);
        vec3 total = vec3(0.);
        for (int i=0;i<7;i++) {
            float t = float(i)/6.;
            vec3 w = max(vec3(0.),1.-abs(t-vec3(.12,.5,.88))*2.6);
            c += sampleScene(p-d*(t-.5))*w;
            total += w;
        }
        c /= total;
    } else c = sampleScene(q);
    return c+edge*palette(time*.04+length(p))*(.25+luma(c));
}

vec3 graded(int id, vec3 c, vec2 p) {
    float y = luma(c);
    if (id == 1) {
        vec3 hot = mix(vec3(.015,.005,.03),vec3(.75,.06,.03),smoothstep(.02,.35,y));
        hot = mix(hot,vec3(1.,.55,.09),smoothstep(.25,.7,y));
        return mix(c,mix(hot,vec3(1.,.96,.8),smoothstep(.65,1.,y)),.86);
    }
    if (id == 2) {
        vec3 deep = mix(vec3(.004,.012,.045),vec3(.0,.28,.44),smoothstep(.02,.4,y));
        deep = mix(deep,vec3(.25,.92,.84),smoothstep(.32,.8,y));
        return mix(c,mix(deep,vec3(.94,1.,.95),smoothstep(.72,1.,y)),.84);
    }
    if (id == 3) {
        float grain = gentle ? 0. : hash(uv*vec2(1217.,911.)+fract(time)*31.)-.5;
        float m = smoothstep(.015,.86,y)*(1.-.45*dot(p,p))+grain*.06;
        return m*vec3(1.02,1.,.95);
    }
    if (id == 4) {
        float h = y*1.2+time*.05+.3*length(p);
        return mix(c.gbr,palette(h),.55)*(.12+1.25*smoothstep(0.,.75,y));
    }
    if (id == 5) {
        float line = .72+.28*sin(uv.y*760.);
        float sweep = exp(-abs(fract(uv.y*.5-time*.13)-.5)*28.);
        vec3 tint = mix(vec3(.05,.65,1.),vec3(.75,.3,1.),uv.y+.2*gesture.y);
        return (tint*(y*1.25+sweep*.1)+.22*c)*line;
    }
    if (id == 7) {
        vec3 soft = vec3(0.);
        for (int i=0;i<8;i++) {
            float a = float(i)*2.399;
            soft += sampleScene(p+.022*sqrt(float(i)+.5)*vec2(cos(a),sin(a)));
        }
        soft /= 8.;
        c = 1.-(1.-min(c,1.)*.78)*(1.-min(soft,1.)*.62);
        return mix(vec3(luma(c)),c,1.12)*vec3(1.03,.97,1.05);
    }
    return c;
}

vec3 etched(vec2 p, vec3 c) {
    vec2 d = vec2(.0016,0.);
    float x = luma(sampleScene(p+d)-sampleScene(p-d));
    float y = luma(sampleScene(p+d.yx)-sampleScene(p-d.yx));
    float g = length(vec2(x,y));
    return palette(atan(y,x)/TAU+time*.03)*smoothstep(.015,.3,g)*1.25+c*.1;
}

vec3 looked(int id, vec3 c, vec2 p, vec2 bent) {
    return id == 6 ? etched(bent,c) : graded(id,c,p);
}

void main() {
    vec2 p = (uv-.5)*vec2(aspect,1.);
    // Host ability 1: a refracting ring that expands from the center.
    float ring = 0.;
    if (powers.x > 0.) {
        float r = length(p), front = power_age.x*.85;
        ring = exp(-pow((r-front)*13.,2.))*powers.x;
        p -= p/max(r,.001)*ring*.075;
        p *= 1.-.045*powers.x*exp(-power_age.x*3.);
    }
    vec3 c = sampleLens(lens,p);
    if (lens_mix < 1.) c = mix(sampleLens(previous_lens,p),c,smoothstep(0.,1.,lens_mix));
    c += ring*(.07+.35*c);
    // Host ability 2: light streams outward from the brightest parts of the scene.
    if (powers.y > 0.) {
        vec3 rays = vec3(0.);
        vec2 q = p;
        float weight = 1.;
        for (int i=0;i<14;i++) {
            q *= .935;
            vec3 s = texture(image,mirrorUV(.5+q/vec2(aspect,1.))).rgb;
            rays += s*s*weight;
            weight *= .91;
        }
        c += rays*powers.y*(gentle ? .05 : .17);
    }
    if (look != 0 || (look_mix < 1. && previous_look != 0)) {
        float edge;
        vec2 bent = lens == 8 ? p : bend(lens,p,edge);
        vec3 next = looked(look,c,p,bent);
        c = look_mix < 1. ? mix(looked(previous_look,c,p,bent),next,smoothstep(0.,1.,look_mix)) : next;
    }
    color = vec4(c,1.);
}
