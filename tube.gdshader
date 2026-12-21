shader_type spatial;
render_mode unshaded, fog_disabled;

uniform sampler2D surface : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform bool failing = false;
#include "res://daylight.gdshaderinc"

void fragment() {
    vec3 c = texture(surface,UV).rgb * COLOR.rgb * 3.;
    // A single tired transformer feeds the small OPEN and 24 signs.
    float cycle = mod(TIME, 11.7);
    float dip = smoothstep(8.1, 8.18, cycle) * (1.-smoothstep(8.25,8.34,cycle));
    dip += smoothstep(8.48,8.54,cycle) * (1.-smoothstep(8.59,8.66,cycle));
    float gain = failing ? 1.0 - .73*dip : 1.0;
    float fog = smoothstep(43.,89.,length(VERTEX));
    ALBEDO = mix(c*gain,mist,fog) * exposure;
}
