in vec2 local;
in vec3 ink;
out vec4 color;
void main() {
    float x = abs(local.x);
    float haze = field(vec2(local.y*15.-time*.48,local.x*.35+time*.2));
    float flux = exp(-x*16.)*1.85 + .29*exp(-x*4.)*(.39+haze);
    float fade = (1.-smoothstep(.42,1.,local.y))/(1.+local.y*3.);
    color = vec4(ink*flux*fade,1.);
}
