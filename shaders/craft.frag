in vec3 v_world, v_normal, v_local;
flat in int v_material;
uniform vec3 paint, livery;
uniform float thrust, blink, design;
out vec4 color;
float line(float x, float width) {
    float f = abs(fract(x)-.5), w = fwidth(x);
    return (1.-smoothstep(width,width+w*.9,.5-f))*(1.-smoothstep(.15,.5,w));
}
void main() {
    if (v_world.y < clip_y) discard;
    vec3 n = normalize(v_normal), view = normalize(eye-v_world);
    if (dot(n,view) < 0.) n = -n;
    vec3 r = reflect(-view,n);
    float facing = clamp(dot(n,view),0.,1.);
    float fresnel = .04+.96*pow(1.-facing,5.);
    float key = max(dot(n,sun),0.)*shadow(v_world,n);
    vec3 ambient = .07+mix(sky_horizon*.34,sky_top*.5+.16,n.y*.5+.5);
    vec3 lit = ambient+key*sun_color*1.05;
    float glint = pow(max(dot(r,sun),0.),180.)*3.+pow(max(dot(r,sun),0.),24.)*.25;
    vec3 around = environment(r);
    vec3 q = v_local, c;
    float alpha = 1.;
    if (v_material == 0) {
        // Two-tone livery, panel seams and a clear coat.
        float x = abs(q.x), sweep = q.z+x*(.7+.6*design);
        float bold = smoothstep(.0,.012,sin(sweep*3.1+design*9.)-.55);
        float pin = smoothstep(.0,.012,.035-abs(fract(sweep*.5+design*3.)-.5)*.6);
        vec3 base = mix(paint,livery,max(bold*.92,pin));
        base *= .93+.07*sin(floor(q.z*5.)*7.+floor(x*6.)*13.);
        float seams = max(line(q.z*2.5+.13,.005),line(x*3.+.2,.005)*step(.3,x));
        base *= 1.-.38*seams;
        c = base*lit*.95+around*(.05+fresnel*.75)+glint*sun_color*key;
    } else if (v_material == 1) {
        vec3 base = vec3(.5,.53,.58)*(.85+.15*sin(q.z*90.));
        c = base*(lit*.4+around*.62)+around*fresnel*.4+glint*sun_color*key;
    } else if (v_material == 2) {
        c = vec3(.012,.016,.024)+around*(.1+fresnel)+livery*pow(1.-facing,2.)*.18+glint*1.6*sun_color;
    } else if (v_material == 3) {
        float core = pow(facing,2.);
        c = shift(mix(livery,vec3(1.),.35+.5*core))*(1.6+3.4*thrust)*(.35+core)*glow_gain;
    } else if (v_material == 4) {
        c = vec3(.02)+around*(.03+.3*fresnel)+shift(livery)*thrust*.06;
    } else if (v_material == 5) {
        c = shift(livery)*(1.1+1.5*levels.y)*glow_gain;
    } else if (v_material == 6) {
        c = (q.x > .05 ? vec3(.1,1.,.35) : q.x < -.05 ? vec3(1.,.08,.05) : vec3(1.))*(.5+4.*blink);
    } else {
        // Insect-wing membrane: thin-film color between a net of veins.
        float x = abs(q.x);
        vec3 film = .5+.5*cos(TAU*(facing*1.1+x*.5+q.z*.6+vec3(0.,.33,.67)));
        float veins = max(line(x*7.+q.z*2.,.045),line(q.z*13.+sin(x*9.)*.35,.05));
        c = shift(mix(film,livery,.35))*(.75+.9*key+.6*fresnel)+veins*around*.7+glint*sun_color*.5;
        alpha = .16+.4*fresnel+.4*veins;
    }
    color = vec4(fogged(c,v_world),alpha);
}
