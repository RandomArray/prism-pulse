in vec2 ndc;
uniform mat4 inverse_vp;
out vec4 color;
uniform vec3 planet;

// Analytic sphere and inclined annulus, distant enough to have no camera parallax.
vec3 planetLight(vec3 d, vec3 background) {
    float b = dot(d,planet);
    if (b < .76) return background;
    float radius = .255;
    float disc = b*b - 1. + radius*radius;
    vec3 east = normalize(cross(vec3(.0001,1.,0.),planet));
    vec3 axis = normalize(.34*east + cross(planet,east) + .23*planet);
    float t = b - sqrt(max(disc,0.));
    vec3 n = (d*t-planet)/radius;
    float lat = dot(n,axis);
    float bands = terrainNoise(vec2(dot(n,east)*2.+time*.018, lat*16.));
    float light = max(dot(n,sun),0.);
    float limb = 1.-clamp(dot(n,-d),0.,1.);
    vec3 albedo = mix(.21*sky_top+.07, sun_color*.74+.26*shift(accent), bands);
    vec3 surface = albedo*(.13+light*1.4) + sky_horizon*.18;
    surface += (.58*sky_horizon + .54*sun_color)*pow(limb,3.);
    vec3 c = mix(background,surface,smoothstep(-.0008,.0008,disc));
    c += sun_color * .29 * exp(-abs(disc)*190.);
    float plane = dot(axis,planet) / max(.001,dot(axis,d));
    float r = length(plane*d-planet)/radius;
    if (r > 1.23 && r < 2.28 && (disc < 0. || plane < t)) {
        float dust = .22+.43*field(vec2(r*96.,2.))+.21*sin(r*63.);
        dust *= smoothstep(1.23,1.37,r)*(1.-smoothstep(2.,2.28,r))*smoothstep(.01,.05,abs(r-1.82));
        c = mix(c, .78*sun_color + .33*shift(accent), dust);
    }
    return mix(background,c,smoothstep(.015,.29,d.y));
}
void main() {
    vec4 far = inverse_vp * vec4(ndc, 1., 1.);
    vec3 d = normalize(far.xyz / far.w - eye);
    vec3 c = sky(d);
    float angle = atan(d.z, d.x);
    vec2 p = vec2(angle, asin(clamp(d.y, -1., 1.)));
    vec2 uv = p * 105.;
    vec2 cell = floor(uv);
    float h = hash(cell);
    float size = .19 + .13 * sin(time * 1.1 + h*950.);
    float star = (1.-smoothstep(.0, size+.09, length(fract(uv)-.5))) * step(.963,h);
    c += star * max(stars,powers.y) * smoothstep(.03,.35,d.y) * (.85 + powers.y + levels.z + build + 1.4*drums.z);
    c = planetLight(d,c);
    if (d.y > .005) {
        vec2 q = (d.xz * 3.5 / (d.y + .09) + eye.xz * .012) + vec2(time*.048,0.);
        float density = terrainNoise(q);
        float back = terrainNoise(q + sun.xz*.23);
        float wisps = smoothstep(.43,.72,density);
        vec3 cloud = mix(sky_top * .84 + .045, sky_horizon * .77 + sun_color*.29,
                         clamp(.46 + 3.4*(density-back),0.,1.));
        cloud += sun_color * pow(max(dot(sun,d),0.),11.) * (.35+.7*(1.-wisps));
        c = mix(c,cloud,wisps*smoothstep(.02,.2,d.y)*(clouds == 1 ? .96 : .6));
    }
    // Ribbons in the sky keyed to the live spectrum.
    float x = abs(fract(angle / TAU * 3.) * 2. - 1.);
    float wave = texture(audio, vec2(.05 + .6 * x, .25)).r;
    float bend = sin(5.*angle + .35*time + sin(8.*angle - .3*time));
    float y = d.y - .32 - .1*gesture.z - .13*bend - .065*sin(13.*angle + time*.26);
    float veil = exp(-abs(y) * (y > 0. ? 6. : 32.)) * smoothstep(.02,.18,d.y);
    c += shift(palette(.39 + .33*x + y*.5 + .15*gesture.y)) * veil * (.09 + wave*.62 + .3*powers.y) * (aurora + 1.5*powers.y) *
         (.42 + field(vec2(angle*140.,time*.3))) * (1.+build*.6) * glow_gain;
    // Ability 2 also calls down meteors.
    if (powers.y > 0.) for (int i=0;i<7;i++) {
        float k = float(i), life = power_age.y*.9-k*.17;
        if (life < 0.) continue;
        float q = fract(life), id = hash(vec2(k*7.,floor(life)));
        vec2 from = vec2(id*TAU-3.1416,.55+.5*hash(vec2(k,floor(life)+9.)));
        vec2 way = normalize(vec2(id-.5,-.6));
        vec2 v = p-from-way*q*.9;
        v.x = mod(v.x+3.1416,TAU)-3.1416;
        float along = clamp(dot(v,-way),0.,.3*smoothstep(0.,.3,q));
        c += (sun_color+.4)*(.0014/(length(v+way*along)+.001))*exp(-along*9.)*(1.-q)*powers.y;
    }
    color = vec4(c, 1.);
}
