shader_type spatial;
render_mode unshaded, fog_disabled, blend_add, cull_disabled, depth_draw_never;
void vertex(){
    vec4 center = MODELVIEW_MATRIX * vec4(VERTEX,1.);
    center.xy += (UV-.5)*CUSTOM0.x;
    center.z += min(.206,abs(center.z)*.25);
    POSITION = PROJECTION_MATRIX * center;
}
void fragment(){
    float r = 2.*length(UV-.5);
    ALBEDO = COLOR.rgb;
    ALPHA = (.334 + .022*sin(TIME*6.382) + .014*sin(TIME*11.2))*pow(max(0.,1.-r),2.55);
}
