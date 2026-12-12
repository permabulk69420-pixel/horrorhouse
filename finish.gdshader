shader_type spatial;
render_mode unshaded, fog_disabled;
uniform sampler2D surface : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D irradiance : repeat_disable, filter_linear;
uniform vec3 gain;
uniform float polish;
uniform int mode;
varying vec3 world_pos;
varying vec3 glint;
vec3 vertex_glint(vec3 p,vec3 n,vec3 eye) {
    if(polish<.10 || abs(p.x)>13.5 || p.z < -9. || p.z>12.2) return vec3(0.);
    bool rear=p.z<0.;
    bool upper=p.y>3.54;
    vec3 light;
    if(abs(p.x)<4.5) {
        light=upper?vec3(0.,6.421,-7.892):vec3(3.799,1.179,.057);
    } else if(p.x<0.) {
        light=upper?(rear?vec3(-7.52,5.9,-8.4):vec3(-12.646,4.779,7.893)):
            (rear?vec3(-12.427,1.179,-4.968):vec3(-12.4,.356,6.));
    } else {
        light=upper?(rear?vec3(12.37,4.779,-6.78):vec3(12.4,4.78,5.415)):
            (rear?vec3(9.,2.28,-4.41):vec3(9.,2.64,4.46));
    }
    vec3 ray=light-p;
    float gleam=pow(max(0.,dot(n,normalize(eye+normalize(ray)))),24.);
    return vec3(.56,.32,.142)*(gleam/(1.+.29*dot(ray,ray)));
}
void vertex() {
    world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
    glint = vertex_glint(world_pos, MODEL_NORMAL_MATRIX*NORMAL, normalize(CAMERA_POSITION_WORLD-world_pos));
}
void fragment(){
    vec3 lighting = mix(vec3(1.0), texture(irradiance, UV2).rgb * 3.35526, COLOR.a);
    vec3 base = COLOR.rgb * 3.0 * gain;
    vec3 tex = texture(surface, UV).rgb;
    vec3 col = base * lighting * tex;
    if(mode == 1) {
        col = base;
    } else {
        if(mode == 2) {col = base;}
        vec3 n = normalize((INV_VIEW_MATRIX * vec4(NORMAL,0.0)).xyz);
        vec3 eye = normalize((INV_VIEW_MATRIX * vec4(VIEW,0.0)).xyz);
        float rim = pow(1.0 - max(dot(n,eye),0.), 3.);
        vec3 reflection = reflect(-eye,n);
        float sky = smoothstep(-.1,.52, reflection.y);
        float highlight = pow(max(dot(reflection,normalize(vec3(-.52,.62,.78))),0.), 28.);
        col += glint * polish * (.48 + tex.r);
        col += polish * (sky*.055 + rim*.21 + highlight*.42) * (col + vec3(.087,.143,.205));
    }
    // Compress hot reflections on glazed and metallic finishes, preserving hue.
    if (mode == 3) {
        float peak = max(max(col.r, col.g), col.b);
        float excess = max(peak - .68, 0.);
        col *= (min(.68,peak)+excess/(1.+2.95*excess))/max(peak,.0001);
    }
    vec3 hearth = world_pos-vec3(-12.42,.379,6.);
    float fire = max(0.,1.-dot(hearth,hearth)*.34);
    col.rg *= 1.+fire*vec2(.148,.091)*(sin(TIME*5.2)+.52*sin(TIME*11.44)+.35*cos(TIME*17.7));
    float d = length(VERTEX);
    float fog = 1.0-exp(-max(0.,d-3.)*(.003+.024*smoothstep(13.,37.,d)));
    float lawn = max(abs(world_pos.x)-13.5,abs(world_pos.z+.25)-12.4);
    fog+= (1.-fog)*.36*smoothstep(1.,6.,lawn)*smoothstep(6.,23.,d)*(1.-smoothstep(.1,2.34,world_pos.y));
    ALBEDO = mix(col,vec3(.127,.191,.267),fog);
}
