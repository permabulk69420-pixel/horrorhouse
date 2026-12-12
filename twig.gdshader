shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled, depth_draw_opaque;
uniform sampler2D twigs : source_color, filter_linear_mipmap, repeat_disable;
void vertex(){
    float tip = 1. - fract(UV.y * 2.0);
    VERTEX.x += .024*tip*sin(TIME*1.7+VERTEX.y+VERTEX.z*.48);
}
void fragment(){
    vec4 t=texture(twigs,UV);
    float d=length(VERTEX);
    float haze=1.-exp(-max(0.,d-3.)*(.003+.024*smoothstep(13.,37.,d)));
    ALBEDO=mix(t.rgb*(.147+COLOR.rgb*1.966),vec3(.127,.191,.267),haze);
    ALPHA=t.a;
    ALPHA_SCISSOR_THRESHOLD=.357;
}
