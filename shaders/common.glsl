#version 330 core
const float TAU = 6.283185;
uniform mat4 vp, light_vp;
uniform vec3 eye, lead, sun, sun_color, sky_top, sky_horizon, fog_color, accent;
uniform float fog_density, time, pulse, glow_gain, hue, stars, aurora, clip_y, build, beat_phase;
uniform int clouds;
uniform vec4 levels, drums;
uniform vec3 gesture, powers, power_age;
uniform float note;
uniform vec2 viewport;
uniform sampler2D audio, noise_map, reflection_map;
uniform sampler2DShadow shadow_map;
vec3 palette(float h) { return .55 + .45 * cos(TAU * (h + vec3(0, .67, .33))); }
float hash(vec2 p) { return textureLod(noise_map, (p + .5)/256., 0.).x; }
vec3 shift(vec3 c) {
    vec3 k = vec3(.57735);
    float s = sin(hue), co = cos(hue);
    return max(c * co + cross(k, c) * s + k * dot(k, c) * (1. - co), 0.);
}
float level(float react) {
    if (react < -.5) return 0.;
    int i = int(react+.5);
    if (i < 4) return levels[i];
    if (i < 8) return drums[i-4];
    return note;
}
float field(vec2 p) {
    vec2 f = fract(p);
    return texture(noise_map, (floor(p) + f*f*(3.-2.*f) + .5)/256.).r;
}
float terrainNoise(vec2 p) {
    mat2 m = mat2(1.61,1.23,-1.23,1.61);
    float a = .52 * field(p);
    p = m*p;
    a += .26 * field(p);
    p = m*p;
    return a + .14 * field(p) + .08 * field(m*p);
}
vec3 sky(vec3 d) {
    float h = clamp(d.y, 0., 1.);
    vec3 c = mix(sky_top, sky_horizon, exp(-h*4.3));
    float s = max(dot(d, sun), 0.);
    c += sun_color * (pow(s, 1700.) * 4. + pow(s, 75.) * .36 + pow(s, 9.) * .16);
    return c * (.44 + .56*smoothstep(-.28, .01, d.y));
}
vec3 fogged(vec3 c, vec3 p) {
    vec3 v = p - eye;
    float f = 1. - exp(-pow(length(v) * fog_density, 1.55));
    vec3 haze = mix(fog_color, sky(normalize(v)), .6);
    return mix(c, haze, f);
}
float shadow(vec3 p, vec3 n) {
    vec3 q = (light_vp * vec4(p + n*.16, 1.)).xyz * .5 + .5;
    if (max(abs(q.x-.5),abs(q.y-.5)) > .498) return 1.;
    q.z -= .00024;
    vec3 d = vec3(.65 / vec2(textureSize(shadow_map,0)), 0.);
    return .25*(texture(shadow_map,q+d) + texture(shadow_map,q-d) +
                texture(shadow_map,q+vec3(-d.x,d.y,0.)) + texture(shadow_map,q+vec3(d.x,-d.y,0.)));
}
vec3 lightPool(vec3 p, vec3 n) {
    vec3 l = lead - p;
    float r2 = dot(l,l);
    float fade = (.2 + .8*max(dot(normalize(l),n),0.))/(1.+.028*r2);
    return shift(accent) * fade * (.24 + .35*drums.w + .32*drums.x) * glow_gain;
}
// Ability 1: a wave that rolls out from the lead across the land and everything on it.
float quake(vec3 p, float width) {
    if (powers.x <= 0.) return 0.;
    float d = (distance(p.xz,lead.xz) - power_age.x*62.)/width;
    return exp(-d*d)*powers.x;
}
vec3 quakeLight(vec3 p) {
    return shift(accent)*quake(p,3.2)*1.5*glow_gain;
}
vec3 environment(vec3 r) {
    float stripe = abs(r.y - .24 * sin(5.*r.x + 3.*r.z + .28*time));
    return sky(r)*.65 + (.25 + .75*shift(accent))*(.75*exp(-stripe*27.) +
        .45*exp(-abs(stripe-.105)*70.)) + sun_color*pow(max(0.,dot(r,sun)),48.);
}
