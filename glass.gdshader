shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, fog_disabled;
uniform sampler2D dust : repeat_enable, filter_linear_mipmap;
void fragment() {
    vec2 edges = abs(UV*2.-1.);
    float dirt = texture(dust, UV).r;
    float streak = texture(dust, UV*vec2(5.,.38)).r;
    vec3 ray = reflect(-VIEW,NORMAL);
    float sky = smoothstep(-.2,.57, (INV_VIEW_MATRIX * vec4(ray,0.)).y);
    float fresnel = pow(1.0-abs(dot(NORMAL,VIEW)),3.);
    float rim = smoothstep(.65,1., max(edges.x,edges.y));
    ALBEDO = .21 * mix(vec3(.047,.104,.137),vec3(.192,.312,.411),sky) + .009*streak;
    ALPHA = .038 + dirt*streak*.187 + rim*.235*dirt + fresnel*.327;
}
