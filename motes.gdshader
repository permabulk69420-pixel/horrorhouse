shader_type spatial;
render_mode unshaded, blend_add, fog_disabled, cull_disabled, depth_draw_never;
varying float fade;
#include "res://daylight.gdshaderinc"
void vertex() {
    float p = dot(VERTEX,vec3(11.4,23.6,43.7));
    vec3 v=VERTEX+vec3(.126*sin(TIME*.54+p),.198*cos(TIME*.426+p),.163*sin(TIME*.37+p));
    vec4 eye = MODELVIEW_MATRIX*vec4(v,1.);
    eye.xy += (UV-.5)*.012;
    fade = smoothstep(.38,1.34,-eye.z)*(1.-smoothstep(2.4,6.,-eye.z))*(.168+.104*sin(TIME*1.62+p));
    fade *= 1. - .6*day_amount();
    POSITION=PROJECTION_MATRIX*eye;
}
void fragment(){
    ALBEDO=vec3(1.,.867,.653);
    ALPHA=fade*(1.-smoothstep(.056,.49,length(UV-.5)));
}
