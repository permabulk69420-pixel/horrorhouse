shader_type spatial;
render_mode ambient_light_disabled, diffuse_lambert, specular_disabled, fog_disabled;

uniform sampler2D surface : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D irradiance : repeat_disable, filter_linear;
uniform sampler2D irradiance_day : repeat_disable, filter_linear;
uniform sampler2D relief : repeat_enable, filter_linear_mipmap;
uniform sampler2D gravel : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D track : repeat_disable, filter_linear_mipmap;
uniform bool lawn = false;
uniform vec3 gain;
uniform float polish;
varying vec3 world_pos;
varying vec3 day_color;
#include "res://daylight.gdshaderinc"

void vertex() {
    world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
    day_color = COLOR.a > .5 ? COLOR.rgb : unpack_day(UV2);
}

void fragment() {
    vec3 light = blend_light(mix(vec3(1.), texture(irradiance, UV2).rgb * 3.35526, COLOR.a),
        mix(vec3(1.), texture(irradiance_day, UV2).rgb * 3.35526, COLOR.a));
    vec3 base = blend_light(COLOR.rgb, day_color) * 3. * gain;
    float day = day_amount();
    vec3 tex = texture(surface, UV).rgb;
    float sheen = 0.;
    if (lawn) {
        vec3 mask = texture(track, (world_pos.xz + vec2(62.4,66.6)) / 108.).rgb;
        vec3 stones = texture(gravel, world_pos.xz * .415).rgb;
        float width = smoothstep(.09,.86,mask.r + .4*(stones.g-.23));
        tex *= mix(vec3(.66,.71,.77),vec3(1.31,1.18,1.05),mask.b);
        stones *= vec3(1.96,2.185,2.32) * (1. - .541 * mask.g);
        tex = mix(tex,stones,width);
    } else {
        // The baked diffuse term carries occlusion. Give the torch the full
        // tangent normal and use roughness for the broad, cool moon highlight.
        vec3 map = texture(relief, UV).rgb;
        vec2 slope = (map.rg * 2. - 1.) * .86;
        vec3 local = vec3(slope, sqrt(max(0., 1.-dot(slope,slope))));
        vec3 relief_normal = normalize(mat3(TANGENT, BINORMAL, NORMAL) * local);
        // The moon rakes the stone at night. By day the light comes from the whole sky.
        vec3 moon = mat3(VIEW_MATRIX) * normalize(mix(vec3(.133,.639,-.936), vec3(0.,1.,0.), day));
        float detail = dot(relief_normal-NORMAL,moon);
        tex *= clamp(1. + detail * .79, .49, 1.41);
        NORMAL = relief_normal;
        float shine = max(0., dot(reflect(-VIEW,NORMAL), moon));
        sheen = polish * (1.-map.b) * (.34 + 3.8*pow(shine,17.)) * (1. - .75*day);
    }
    vec3 col = light * base * tex * (1.+sheen);
    vec3 n = mat3(INV_VIEW_MATRIX) * NORMAL;
    col *= 1. + (.24+.32*max(0.,n.y)) * (1.-smoothstep(.018,.20,dot(col,vec3(.213,.715,.072))));
    float d = length(VERTEX);
    float low_mist = (1.-smoothstep(-.59,-.12,world_pos.y))*smoothstep(5.,28.,d);
    float fog = max(low_mist*.49,smoothstep(27.,64.,d));
    EMISSION = mix(col*flash_tint(),mist,fog) * exposure;
    vec3 tint = mix(base / max(.25, max(max(base.r,base.g),base.b)), base, COLOR.a);
    ALBEDO = clamp(tex*tint, vec3(0.), vec3(1.));
}
