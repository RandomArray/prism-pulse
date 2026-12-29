in vec3 v_world, v_normal, v_local, v_half, v_tint;
flat in float v_glow, v_level, v_style, v_phase;
uniform int portal;
out vec4 color;
void main() {
    if (v_world.y < clip_y) discard;
    vec3 n = normalize(v_normal), view = normalize(eye - v_world);
    if (dot(n, view) < 0.) n = -n;
    vec3 r = reflect(-view,n);
    float key = shadow(v_world,n);
    float diffuse = max(dot(n, sun), 0.) * key;
    vec3 ambient = .06 + mix(sky_horizon * .26, sky_top * .48 + .13, n.y * .5 + .5);
    float facing = clamp(dot(n, view), 0., 1.);
    float rim = pow(1. - facing, 3.);
    float spec = pow(max(dot(r,sun), 0.), 64.) * key;
    vec3 base = v_tint;
    float emit = v_glow * glow_gain * (.5 + 1.45 * v_level) * (1. + .7*powers.y);
    int style = int(v_style + .5);
    vec3 lit = base * (ambient + diffuse * sun_color * .93) + spec * sun_color * .62;
    vec3 d = v_half - abs(v_local);
    vec3 edge3 = 1. - smoothstep(vec3(.018), vec3(.105), d);
    float edges = max(edge3.x * edge3.y, max(edge3.y * edge3.z, edge3.x * edge3.z));
    vec3 c;
    if (style == 1 && portal != 0) {
        // Segmented brushed alloy, two recessed light strips and a rotating beat chase.
        vec3 q = v_local/v_half;
        float a = atan(q.y,q.x)/TAU;
        float u = abs(q.z);
        base = mix(base, shift(accent), .32+.26*sin(TAU*a*3.+3.*gesture.y+4.*gesture.z));
        float cut = abs(fract(a*36.)-.5);
        float chase = pow(.5+.5*cos(TAU*(a*4.-beat_phase+.26*gesture.x)), 6.);
        float spectrum = texture(audio,vec2(abs(fract(a*2.)*2.-1.),.25)).r;
        float gaps = 1.-smoothstep(.425,.49,cut);
        float core = exp(-abs(u-.82)*24.) + .55*exp(-u*16.);
        float panel = smoothstep(.87,.95,u) * gaps;
        c = (.09 + .38*gaps) * (lit*.28 + environment(r)*(.46+rim));
        c += base * (.12 + .55*panel + .45*rim) * emit;
        c += mix(base,vec3(1.),.28) * (core + .36*panel*chase + .25*(1.-gaps)) *
             emit * (1.4 + chase*2. + spectrum + build);
    } else if (style == 1) {
        c = .2*lit + environment(r)*(.08+rim*.43) + base * emit * (.48 + 1.9*edges + rim);
    } else if (style == 2) {
        vec2 uv = d.x < d.z ? v_local.zy : v_local.xy;
        float roof = step(d.y, min(d.x, d.z));
        uv.y += v_half.y;
        vec2 grid = uv / vec2(1.12, 2.6);
        vec2 cell = floor(grid);
        vec2 f = abs(fract(grid)-.5);
        vec2 aa = clamp(fwidth(grid),.005,.25);
        vec2 pane = 1. - smoothstep(vec2(.41,.32)-aa, vec2(.41,.32)+aa, f);
        float window = pane.x * pane.y * (1. - roof);
        float id = hash(cell + floor(v_phase * 123.));
        float floorId = hash(vec2(cell.y,floor(v_phase*91.)));
        float lights = step(.65, id*.65 + floorId*.55);
        vec3 glass = mix(.34+.66*base,vec3(1.,.68,.38), smoothstep(.69,.92,floorId));
        float blind = .5+.5*smoothstep(.02,.32,f.y);
        vec3 reflected = environment(r) + shift(accent)*(.08+.22*levels.y);
        c = .12*lit + reflected * (.04 + .16*window + .26*rim);
        c += window*lights*glass*blind*glow_gain*(.48 + .8*v_level*id + drums.z*step(.84,id));
        float stripe = step(.81,v_phase) * (1.-smoothstep(.08,.16,abs(uv.x)));
        c += base * emit * (1.2*edges + 1.65*stripe + .18*pow(f.y*2.,17.))*(1.-roof);
        c *= .56+.44*smoothstep(0.,5.,uv.y);
    } else if (style == 5) {
        vec2 uv = v_local.xy/v_half.xy*.5+.5;
        vec2 tile = uv*vec2(6.,40.);
        vec2 cell = floor(tile);
        vec2 gap = abs(fract(tile)-.5);
        float fft = texture(audio,vec2(clamp(v_phase+(cell.x-3.)*.006,0.,1.),.25)).r;
        float amp = .09 + fft*.69 + .14*drums.w + .16*build;
        float power = 1.-smoothstep(amp-.02,amp+.02,cell.y/40.);
        float led = (1.-smoothstep(.28,.43,gap.y))*(1.-smoothstep(.33,.45,gap.x));
        vec3 ink = mix(base*base,shift(accent),clamp(uv.y+.32*gesture.z,0.,1.));
        c = lit*.18 + environment(r)*.13;
        c += ink*led*(.05+power*(.28+uv.y+fft)) * emit;
        c += (.35+.65*ink)*led*exp(-abs(cell.y/40.-amp)*94.)*1.72*glow_gain;
    } else if (style == 3) {
        vec2 uv = v_world.xz*.38 + vec2(.31,1.2)*v_world.y;
        float grain = terrainNoise(uv);
        float strata = sin(v_world.y*3.8 + grain*7.);
        c = lit * (.45 + .7*grain + .11*strata) + base * emit;
        c += rim * sky_horizon*.22;
    } else if (style == 4) {
        float fresnel = .14 + .86 * pow(1. - facing, 5.);
        vec3 glass = environment(refract(-view,n,.68)) * (.22 + .56*base);
        c = mix(glass,environment(r),fresnel) + spec*1.6 + base*emit*(.22+edges*2.);
    } else {
        c = lit + environment(r)*(.075+.42*rim) + base*emit;
    }
    c += lightPool(v_world,n) * (.28+.72*base) + quakeLight(v_world)*(.3+base);
    color = vec4(fogged(c, v_world), 1.);
}
