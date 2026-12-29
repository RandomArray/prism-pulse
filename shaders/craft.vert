in vec3 position, normal;
in vec2 kind;  // material, moving part
uniform mat4 model;
uniform float wingbeat, spin_angle, flap;
out vec3 v_world, v_normal, v_local;
flat out int v_material;
void main() {
    vec3 p = position, n = normal;
    int part = int(kind.y+.5);
    if (part == 1 || part == 2) {
        // flap < 0 is a manta: a slow ripple that grows toward the tips. Otherwise hinged wings.
        float x = abs(p.x), side = sign(p.x);
        if (flap < 0.) {
            p.y += -flap*x*x*sin(wingbeat-x*1.5);
            n = normalize(n+vec3(flap*2.*p.x*sin(wingbeat-x*1.5),0.,0.)*n.y);
        } else {
            float a = side*flap*sin(wingbeat+(part==2 ? 2.4 : 0.)+.35*p.z);
            mat2 r = mat2(cos(a),sin(a),-sin(a),cos(a));
            vec2 hinge = vec2(side*.12,.2);
            p.xy = r*(p.xy-hinge)+hinge;
            n.xy = r*n.xy;
        }
    } else if (part >= 3) {
        float a = part == 3 ? spin_angle : -spin_angle*9.;
        // Turbines turn about their own hub, ring wings about the hull.
        vec2 hub = part == 4 ? vec2(sign(p.x)*.72,0.) : vec2(0.);
        mat2 r = mat2(cos(a),sin(a),-sin(a),cos(a));
        p.xy = r*(p.xy-hub)+hub;
        n.xy = r*n.xy;
    }
    vec4 w = model*vec4(p,1.);
    v_world = w.xyz;
    v_normal = mat3(model)*n;
    v_local = position;
    v_material = int(kind.x+.5);
    gl_Position = vp*w;
}
