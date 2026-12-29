// One camera-facing strip per beam. Each bank pivots around a real fixture.
out vec2 local;
out vec3 ink;
void main() {
    int bank = gl_InstanceID / 7;
    float beam = float(gl_InstanceID % 7) - 3.;
    float angle = TAU * float(bank)/16.;
    vec3 radial = vec3(cos(angle),0.,sin(angle));
    vec3 tangent = vec3(-sin(angle),0.,cos(angle));
    vec3 origin = radial*35. + vec3(0.,1.8,0.);
    float swing = .32*sin(time*.73+angle*3.) + .18*cos(time*.53) + gesture.x*.28*cos(angle*2.);
    float spread = .12+.048*sin(time+angle*2.)+.062*build + .04*gesture.y;
    float lift = .44 + .24*sin(angle*4.+time*.53) + .18*drums.w + .24*build + gesture.z*.17;
    vec3 dir = normalize(-radial + tangent*(swing+beam*spread) +
                         vec3(0., lift+.04*beam*sin(angle+time), 0.));
    vec3 side = normalize(cross(dir,eye-origin));
    float u = float(gl_VertexID & 1)*2.-1.;
    float v = float(gl_VertexID >> 1);
    local = vec2(u,v);
    float level = texture(audio, vec2((float(bank)+.5)/16.,.25)).r;
    float chase = .5+.5*cos(angle*4.-TAU*beat_phase);
    vec3 tint = mix(accent, palette(.43+.07*sin(angle)), mod(float(bank),2.));
    ink = shift(tint*tint) * (.54 + .87*level + .34*chase + .32*build + .56*drums.z) * glow_gain;
    vec3 pos = origin + 81.*v*dir + side*u*(.24+v*2.9);
    gl_Position = vp * vec4(pos,1.);
}
