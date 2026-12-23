shader_type spatial;
render_mode ambient_light_disabled, diffuse_lambert, specular_disabled, fog_disabled;
// The ground and the cliffs at Morrow Head. Turf, paths, bedded rock and shingle, chosen by
// height, slope and the painted map from tools/headland.py. Heights here are world heights.

uniform sampler2D turf : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D gravel : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D rock : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D relief : repeat_enable, filter_linear_mipmap;
uniform sampler2D shingle : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
// Red is path, green trodden earth, blue bare rock showing through the turf.
uniform sampler2D ways : repeat_disable, filter_linear_mipmap;
uniform sampler2D irradiance : repeat_disable, filter_linear;
uniform sampler2D irradiance_day : repeat_disable, filter_linear;
uniform vec4 bounds = vec4(-92., 196., 184., 160.);
uniform float sea = -13.1;
varying vec3 world_pos;
varying vec3 world_normal;
varying vec3 day_color;
#include "res://daylight.gdshaderinc"

void vertex() {
    world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.)).xyz;
    world_normal = NORMAL;
    day_color = COLOR.a > .5 ? COLOR.rgb : unpack_day(UV2);
}

void fragment() {
    vec3 light = blend_light(mix(vec3(1.), texture(irradiance, UV2).rgb * 3.35526, COLOR.a),
        mix(vec3(1.), texture(irradiance_day, UV2).rgb * 3.35526, COLOR.a));
    vec3 base = blend_light(COLOR.rgb, day_color) * 3.;
    vec3 p = world_pos;
    vec3 n = normalize(world_normal);
    float day = day_amount();

    // Rock takes its grain from the side it faces most, so nothing stretches.
    vec3 a = abs(n);
    bool flat_top = a.y > .74;
    bool side = a.x > a.z;
    vec2 uv = flat_top ? p.xz : vec2(side ? p.z : p.x, -p.y + .04 * p.x);
    vec3 along = flat_top || !side ? vec3(1., 0., 0.) : vec3(0., 0., 1.);
    vec3 up = flat_top ? vec3(0., 0., -1.) : vec3(0., 1., 0.);
    vec2 fine = uv * .36;
    float wide = texture(rock, uv * .047 + .37).g;
    float shift = texture(turf, p.xz * .031).g;
    vec3 stone = texture(rock, fine).rgb * (.52 + 1.25 * wide);
    vec3 map = texture(relief, fine).rgb;
    vec2 slope = map.rg * 2. - 1.;

    vec3 paint = texture(ways, (p.xz - bounds.xy) / bounds.zw).rgb;
    vec3 grass = texture(turf, p.xz / 4.2).rgb * vec3(1.09, 1.26, 1.14);
    grass *= .74 + 1.1 * shift;
    vec3 stones = texture(gravel, p.xz * .415).rgb * vec3(1.45, 1.52, 1.55);
    vec3 pebbles = texture(shingle, p.xz * .43).rgb * vec3(1.12, 1.13, 1.12);

    // Turf lies on anything flat enough up top, and hangs on in tufts on the upper ledges.
    float ragged = (stone.g - .3) * .9;
    // Near the top it rolls right over the lip.
    float steep = mix(.72, .50, smoothstep(-.5, 2.2, p.y));
    float turfed = smoothstep(steep, steep + .15, n.y - ragged * .45 - .34 * paint.b) * smoothstep(-6., -1.5, p.y + ragged * 6.);
    float pebbled = smoothstep(.72, .88, n.y + (stone.g - .32) * .4) * (1. - smoothstep(-10.7, -9.7, p.y));
    vec3 tex = stone;
    float rocky = 1.;
    vec3 ground = mix(grass, grass * vec3(.66, .56, .47), paint.g);
    ground = mix(ground, stones, smoothstep(.3, .62, paint.r + .5 * (stones.g - .3)));
    tex = mix(tex, ground, turfed);
    tex = mix(tex, pebbles, pebbled);
    rocky *= (1. - turfed) * (1. - pebbled * .8);

    // Lichen on the high rock. Black weed and green slime where the tide reaches.
    float lichen = smoothstep(.46, .62, texture(rock, uv * .19 + .7).r) * smoothstep(-6., 1., p.y);
    tex = mix(tex, tex * vec3(1.35, 1.3, 1.02), lichen * rocky);
    float tide = p.y - sea + (wide - .3) * 1.8;
    float weed = (1. - smoothstep(.75, 1.75, tide)) * rocky;
    tex = mix(tex, tex * vec3(.46, .54, .36), weed);
    float soaked = max(1. - smoothstep(.5, 2.6, tide), wet * .7 * smoothstep(-.2, .5, n.y));
    tex *= 1. - .42 * soaked;

    vec3 relief_normal = normalize(along * slope.x * 1.1 * rocky + up * slope.y * 1.1 * rocky + n);
    vec3 key = normalize(mix(vec3(.133, .639, -.936), vec3(0., 1., 0.), day));
    float detail = dot(relief_normal - n, key);
    tex *= clamp(1. + detail * .95, .42, 1.5);

    vec3 eye = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.)).xyz);
    vec3 bounce = reflect(-eye, relief_normal);
    float rim = pow(1. - clamp(dot(relief_normal, eye), 0., 1.), 4.);
    vec3 col = light * base * tex;
    // Wet rock shines a little under the sky.
    float shine = max(0., dot(bounce, key));
    col += light * base * soaked * (rim * .22 + pow(shine, 24.) * .55 * (1. - .7 * day)) * (1. - map.b * .6);
    col *= 1. + (.24 + .32 * max(0., n.y)) * (1. - smoothstep(.018, .20, dot(col, vec3(.213, .715, .072))));
    float d = length(VERTEX);
    float low_mist = (1. - smoothstep(-12.6, -11.2, p.y)) * smoothstep(5., 28., d);
    float fog = max(low_mist * .3, smoothstep(27., 64., d));
    NORMAL = normalize((VIEW_MATRIX * vec4(relief_normal, 0.)).xyz);
    EMISSION = mix(col * flash_tint(), mist, fog) * exposure;
    vec3 tint = mix(base / max(.25, max(max(base.r, base.g), base.b)), base, COLOR.a);
    ALBEDO = clamp(tex * tint, vec3(0.), vec3(1.));
}
