// Trace an optical path through the block, including total internal reflection.
// The lit environment and suspended plasma core are sampled at each bounce.
vec3 studio(vec3 d) {
    float a = atan(d.y,d.x);
    float arc = abs(d.z + .24*sin(a*3.+time*.48));
    vec3 ink = palette(seed+knobs.z+.17*d.y+.21*d.z);
    float rib = pow(.5+.5*cos(a*24.+time*.62),10.);
    vec3 c = ink*(.055+.27*exp(-arc*7.));
    c += (.32+.68*ink) * (exp(-abs(arc-.21)*66.) + exp(-abs(arc-.27)*140.)*.76) * (1.+rib);
    c += palette(seed+knobs.z+.43) * exp(-abs(arc-.56)*19.)*(.28+rib);
    c += vec3(1.,.87,.74) * pow(max(dot(d,normalize(vec3(1.,1.,-.5))),0.),35.)*3.;
    return c;
}
vec3 safe(vec3 ray) {
    return mix(vec3(1e-5), ray, greaterThan(abs(ray),vec3(1e-5)));
}
vec3 render(vec2 uv) {
    vec2 p = (2.*uv-1.)*vec2(resolution.x/resolution.y,1.);
    vec3 eye = vec3(0.,0.,3.8), ray = normalize(vec3(p,-1.98));
    mat2 yaw = rot(time*(.36+.8*knobs.x)+.7+.33*gesture.x);
    mat2 pitch = rot(time*.33+.35+.44*gesture.y);
    eye.xz = yaw*eye.xz; ray.xz = yaw*ray.xz;
    eye.yz = pitch*eye.yz; ray.yz = pitch*ray.yz;
    float size = .84;
    vec3 first = (-size-eye)/safe(ray), last = (size-eye)/safe(ray);
    vec3 near = min(first,last), far = max(first,last);
    float enter = max(near.x,max(near.y,near.z));
    float exit = min(far.x,min(far.y,far.z));
    float halo = exp(-abs(length(p)-.83)*46.);
    vec3 result = vec3(.009,.012,.029)+studio(ray)*.13;
    result += palette(seed+knobs.z+.23)*halo*(.36+bands.y);
    if (exit > enter && enter > 0.) {
        vec3 pos = eye+ray*enter;
        vec3 normal = normalize(pos-clamp(pos,vec3(-size+.063),vec3(size-.063)));
        float eta = .61 + knobs.y*.22;
        float fresnel = .12 + .88*pow(1.-abs(dot(normal,ray)),4.);
        vec3 dir = refract(ray,normal,eta);
        result = studio(reflect(ray,normal))*(.25+.75*fresnel);
        vec3 weight = vec3(1.-fresnel);
        for (int i=0;i<4;i++) {
            vec3 wall = (sign(dir)*size-pos)/safe(dir);
            float t = max(.0001,min(wall.x,min(wall.y,wall.z)));
            float radius = length(pos+dir*clamp(-dot(pos,dir),0.,t));
            float dist = abs(radius-(.24+.08*drums.w));
            vec3 core = palette(seed+knobs.z+.45+.3*radius+.2*gesture.z);
            result += weight*core*(exp(-dist*42.)*2.6+exp(-dist*7.)*.57)*(1.+pulse);
            pos += dir*t;
            vec3 a = abs(pos);
            vec3 n = -sign(pos)*step(a.yzx,a)*step(a.zxy,a);
            float edge = a.x+a.y+a.z-max(a.x,max(a.y,a.z))-min(a.x,min(a.y,a.z));
            result += weight*(.36+.64*core)*exp(-abs(size-edge)*52.)*(1.2+.96*drums.z);
            weight *= exp(-t*(.12+.24*(1.-core)));
            vec3 outRay = refract(dir,n,1./eta);
            if (dot(outRay,outRay) > .1) {
                vec3 offset = .023*n;
                vec3 dispersion = vec3(studio(normalize(outRay-offset)).r,studio(outRay).g,
                                       studio(normalize(outRay+offset)).b);
                result += weight*dispersion*.86;
                weight *= .14;
            }
            dir = reflect(dir,n);
            pos += dir*.0001;
        }
    }
    if (!gentle) {
        vec2 ghost = .5+rot(.016)*(uv-.5)*1.038;
        result = max(result,texture(history,ghost).rgb*knobs.w*.83);
    }
    return result;
}
