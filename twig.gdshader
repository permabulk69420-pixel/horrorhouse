shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled, depth_draw_opaque;
uniform sampler2D twigs : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
varying float edge;
#include "res://daylight.gdshaderinc"
void vertex(){
    // At grazing angles a cutout can collapse into a solid, isolated dash.
    // Use the centre of the headset for both eyes as the mask thins out.
    vec3 view = normalize(MAIN_CAM_INV_VIEW_MATRIX[3].xyz - (MODEL_MATRIX*vec4(VERTEX,1.)).xyz);
    edge = 1. - smoothstep(.18,.46,abs(dot(view, MODEL_NORMAL_MATRIX * NORMAL)));
    float tip = 1. - fract(UV.y * 2.0);
    float gust = sin(TIME*1.3 + VERTEX.z*.47 + VERTEX.y*.22);
    VERTEX.xz += vec2(.038,.014) * tip * gust;
}
void fragment(){
    vec4 t=texture(twigs,UV);
    float d=length(VERTEX);
    float haze=1.-exp(-max(0.,d-3.)*(.003+.024*smoothstep(13.,37.,d)));
    // Copper leaf tips catch a little sky. Keep the denser twigs in silhouette.
    float leaf = smoothstep(.32,.68,t.r);
    vec3 shade = mix(vec3(.032,.054,.077),vec3(.116,.124,.135),leaf);
    // Under an overcast sky the canopy is lit evenly from above, leaf tips a little more.
    shade = mix(shade, mix(vec3(.3,.32,.32),vec3(.46,.45,.42),leaf), day_brightness()) * flash_tint();
    ALBEDO=mix(t.rgb*shade,mist,haze)*exposure;
    ALPHA=t.a;
    ALPHA_SCISSOR_THRESHOLD = .39 + .68*edge;
}
