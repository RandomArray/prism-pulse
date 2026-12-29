in vec3 v_world, v_normal;
uniform vec3 low, high;
uniform vec2 heights;
uniform float ground_hue;
uniform int ground_style;
out vec4 color;
void main() {
    if (v_world.y < clip_y) discard;
    vec3 n = normalize(v_normal);
    vec3 view = normalize(eye-v_world);
    vec2 p = v_world.xz;
    float t = smoothstep(heights.x, heights.y, v_world.y);
    vec3 base = mix(low, high, t);
    vec3 neon = shift(palette(ground_hue));
    float radius = distance(p, lead.xz);
    float wave = exp(-abs(radius - (1. - pulse) * 90.) * .25) * pulse;
    vec3 c;
    if (ground_style == 1) {
        vec2 uv = vec2(p.x + p.y*.68, v_world.y + .26*p.y - .15*p.x);
        float large = terrainNoise(uv*.24);
        float grain = terrainNoise(uv*2.3);
        float bed = v_world.y * .62 + large * 1.45 + .12*grain;
        float seams = abs(fract(bed)-.5);
        float ao = .56 + .55*large - .3*exp(-seams*19.);
        vec3 bump = texture(noise_map,uv*.011).rgb-.5;
        n = normalize(n + bump*.43);
        float key = shadow(v_world,n);
        float diffuse = max(dot(n, sun), 0.) * key;
        vec3 rock = (.06 + base) * (.8 + .63*grain + .44*large);
        vec3 cap = high * (1.3 + grain);
        rock = mix(rock, cap, smoothstep(.68,.94,n.y+.26*(grain-.5)));
        vec3 ambient = vec3(.16,.19,.29) + sky_horizon * .34 + .17*n.y;
        c = rock * (ambient + 1.35*diffuse*sun_color) * ao;
        c += sun_color * key * .19 * pow(max(0.,dot(reflect(-view,n),sun)),18.);
        float vein = abs(fract(bed*.21)-.5);
        float width = max(.003,fwidth(bed)*.15);
        float fissure = (1.-smoothstep(.004,.004+width,vein)) * min(1.,.014/width);
        c += neon * (fissure + .14*exp(-vein*26.)) * (.25+1.35*levels.y + 2.*wave)
             * smoothstep(.33,.65,large) * glow_gain;
        c += neon * wave * .36 * glow_gain;
    } else if (ground_style == 3) {
        float r = length(p);
        float a = atan(p.y,p.x);
        vec2 grit = texture(noise_map,p*.025).rg-.5;
        vec2 offset = grit*vec2(.002,.012);
        vec3 mirror = texture(reflection_map,gl_FragCoord.xy/viewport+offset).rgb;
        float phase = abs(fract(r*.1)-.5);
        float groove = exp(-phase*90.)+.37*exp(-abs(phase-.04)*135.);
        float sweep = pow(.5+.5*cos(r*1.2-TAU*beat_phase+sin(8.*a+gesture.x*2.)),4.);
        vec3 trim = mix(neon,shift(accent),.5+.5*sin(8.*a+time+2.*gesture.z));
        c = base + mirror*(.41+.47*pow(1.-view.y,3.));
        c += trim*groove*(.24+levels.x+sweep+wave)*glow_gain;
    } else if (ground_style == 2) {
        // Wet asphalt, inset lane guides and broken reflections of the buildings overhead.
        float puddle = terrainNoise(p*.42);
        vec2 grit = texture(noise_map, p*.055).rg-.5;
        vec2 screen = gl_FragCoord.xy / viewport;
        vec2 offset = grit * vec2(.009,.046) * (1.2-puddle);
        vec3 mirror = texture(reflection_map, screen+offset).rgb;
        float gloss = .15 + .37*smoothstep(.25,.68,puddle) + .31*pow(1.-view.y,3.);
        c = base*(.58+puddle+grit.x*.28) + mirror*gloss;
        vec2 tile = abs(fract(p/3.)-.5);
        c *= .72 + .28*smoothstep(.0,.025,.5-max(tile.x,tile.y));
        vec2 lane = abs(mod(p+18.,36.)-18.);
        float road = min(lane.x,lane.y);
        float along = max(lane.x,lane.y);
        float boundary = abs(road-5.6);
        float mark = 1.-smoothstep(.052,.1,boundary);
        float dash = (1.-smoothstep(.04,.09,road))*step(.4,fract(along/4.));
        float runway = pow(.5+.5*cos(.68*along-TAU*beat_phase),5.);
        c += (neon * (mark + .14*exp(-boundary*2.)) * (.54+drums.w+wave+runway+drums.x)
            + shift(accent)*dash*.8)*glow_gain;
    } else {
        vec2 g = abs(fract(p / 6. - .5) - .5) / max(fwidth(p / 6.),vec2(.0001));
        float line = 1. - min(min(g.x, g.y), 1.);
        c = base * (.3 + max(0.,dot(n,sun)) * sun_color * .6 * shadow(v_world,n));
        c += neon * line * (.25 + 1.4 * levels.x + 2. * wave) * glow_gain;
    }
    color = vec4(fogged(c + lightPool(v_world,n) + quakeLight(v_world), v_world), 1.);
}
