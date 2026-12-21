shader_type spatial;
render_mode ambient_light_disabled, diffuse_lambert, specular_disabled, fog_disabled;

uniform sampler2D leather : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D brass : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D timber : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
varying vec3 p;
#include "res://daylight.gdshaderinc"

void vertex(){
    p = VERTEX;
}

void fragment(){
    vec3 worn = texture(leather, UV).rgb * vec3(2.4, 2.15, 2.);
    vec3 gold = vec3(.37,.22,.09) + texture(brass, UV).rgb * vec3(.66,.47,.32);
    vec3 oak = texture(timber, UV).rgb * 1.55;
    vec3 base = worn*COLOR.r + gold*COLOR.g + oak*COLOR.b;
    vec3 n = mat3(INV_VIEW_MATRIX) * NORMAL;
    vec3 eye = mat3(INV_VIEW_MATRIX) * VIEW;
    vec3 key = normalize(vec3(-.58,.55,.74));
    float day = day_brightness();
    vec3 ambient = mix(vec3(.07,.14,.26), vec3(.42,.43,.44), day) * (.6 + .55*n.y);
    // The gate lamp's warm key fades into the daylight.
    vec3 warm = vec3(.32,.216,.109) * max(0.,dot(n,key)) * (1. - .7*day);
    // Specular anti-aliasing, as in finish.gdshader: the brass edges and studs are thin,
    // so fade their glint where the normal turns within a pixel and at a distance.
    vec3 turn = fwidth(n);
    float bend = clamp(dot(turn, turn) * 4., 0., 1.);
    float steady = (1. - bend) * (1. - smoothstep(4., 10., length(VERTEX)));
    float reflection = pow(max(dot(reflect(-eye, n),key),0.),mix(18.,6.,bend)) * steady;
    float edge = pow(1. - clamp(dot(VIEW, NORMAL),0.,1.),3.) * steady;
    vec3 sheen = (.11+COLOR.g)*(.52*reflection + .1*edge)*vec3(1.,.72,.33);
    EMISSION = (base*(ambient+warm)+sheen*(1.-.6*day))*smoothstep(-.12,.35,p.y)*flash_tint()*exposure;
    ALBEDO = base;
}
