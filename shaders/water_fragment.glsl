in vec3 v_world;
uniform vec3 deep;
out vec4 color;
void main() {
    vec3 view = normalize(eye-v_world);
    vec2 p = v_world.xz;
    vec3 c;
    if (clouds == 1) {
        // Integrate a few wind-sheared layers above the cloud deck, back to front.
        vec2 q = p * .029 + vec2(time*.023, 0.);
        c = deep * vec3(.29,.35,.55);
        for (int i=0;i<5;i++) {
            float h = float(i)*.2;
            vec2 at = q + view.xz * h*.32/max(view.y,.12);
            float v = terrainNoise(at);
            float back = terrainNoise(at+sun.xz*.31);
            float coverage = smoothstep(.22+.4*h,.48+.4*h,v);
            vec3 shade = deep * vec3(.47,.56,.78) + sun_color * (.32*h + .28 + .83*(v-back));
            c = mix(c,shade,coverage);
        }
        c += shift(accent) * exp(-abs(distance(p,lead.xz)-(1.-pulse)*120.)*.08)*pulse*.18;
    } else if (clouds == 2) {
        // Cooling crust drifts over molten rock and splits along moving cracks.
        vec2 q = p*.11 + vec2(time*.05,-time*.03);
        float warp = terrainNoise(q*.6+time*.02);
        float crust = terrainNoise(q+warp*1.6);
        float crack = abs(terrainNoise(q*2.1-warp*2.)-.5);
        float heat = smoothstep(.14,.0,crack)*(.45+.55*crust) + smoothstep(.44,.68,crust)*.62;
        heat *= .62+.8*levels.x+.5*drums.x;
        float r = distance(p,lead.xz);
        heat += .3*exp(-abs(fract(r*.03-time*.3)-.5)*16.)*drums.w;
        vec3 molten = mix(deep*deep,shift(deep)+vec3(.5,.22,.03),clamp(heat,0.,1.));
        c = vec3(.021,.016,.018)*(.6+crust) + molten*heat*heat*2.3*(.4+.6*glow_gain);
        c += sky(reflect(-view,vec3(0.,1.,0.)))*.1*(1.-clamp(heat,0.,1.))*pow(1.-max(0.,view.y),3.);
        c += lightPool(v_world,vec3(0.,1.,0.))*.4;
    } else {
        float r = distance(p,lead.xz);
        vec2 flow = vec2(.65,-.41)*time + vec2(.56*gesture.x,.25*gesture.y);
        vec2 wind = texture(noise_map,(p*.93+flow)/256.).rg-.5;
        vec2 grain = texture(noise_map,(p*4.1-flow*1.7)/256.).ba-.5;
        vec2 slope = wind*.125 + grain*.064 + .033*sin(p*.64+p.yx*.21+time);
        slope += normalize(p-lead.xz+.001)*sin(r*1.35-time*6.)*exp(-r*.035)*.15*(.2+drums.w+drums.x);
        vec3 n = normalize(vec3(slope.x,1.,slope.y));
        float fresnel = .21 + .76*pow(1.-max(0.,dot(n,view)),3.);
        vec2 screen = gl_FragCoord.xy / viewport;
        vec2 offset = slope * vec2(.26,.62) * smoothstep(0.,.085,view.y);
        vec3 reflected = texture(reflection_map,screen+offset).rgb;
        float key = shadow(v_world,n);
        float glitter = max(dot(reflect(-view,n),sun),0.);
        vec3 subsurface = deep + vec3(.012,.046,.069) * (.6+key+wind.x);
        c = mix(subsurface,reflected,fresnel) + key*sun_color*(2.8*pow(glitter,320.)+.35*pow(glitter,52.));
        c += lightPool(v_world,n)*(.52+wind.x);
    }
    color = vec4(fogged(c + quakeLight(v_world)*.6, v_world), 1.);
}
