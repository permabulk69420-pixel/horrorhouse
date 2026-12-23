shader_type spatial;
// Rain streaks in a box that wraps around the player. Each vertex holds its drop's seed in
// the box (0 to 1), UV is the corner of the streak, COLOR.r the share of rain at which the
// drop shows and COLOR.g a length variation. Drops below the first roof are hidden, using
// the shelter maps written by tools/pack.py. vr/weather.gd sets the uniforms.
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, fog_disabled, shadows_disabled;
#include "res://daylight.gdshaderinc"

uniform float amount = 0.;
uniform vec3 box = vec3(16., 11., 16.);
// Metres fallen and blown so far, kept by the script so the rain never jumps.
uniform float fall = 0.;
uniform vec2 drift = vec2(0.);
uniform vec2 wind = vec2(0.);
uniform float speed = 8.5;
uniform float streak = .4;
uniform sampler2D shelter_room : filter_nearest, repeat_disable;
uniform sampler2D shelter_approach : filter_nearest, repeat_disable;
uniform sampler2D shelter_cutting : filter_nearest, repeat_disable;
uniform sampler2D shelter_station : filter_nearest, repeat_disable;
uniform sampler2D shelter_headland : filter_nearest, repeat_disable;
uniform sampler2D shelter_east : filter_nearest, repeat_disable;
uniform sampler2D shelter_suncrest : filter_nearest, repeat_disable;
// x, z of the map's corner, then its width and depth in metres.
uniform vec4 rect_room = vec4(0.);
uniform vec4 rect_approach = vec4(0.);
uniform vec4 rect_cutting = vec4(0.);
uniform vec4 rect_station = vec4(0.);
uniform vec4 rect_headland = vec4(0.);
uniform vec4 rect_east = vec4(0.);
uniform vec4 rect_suncrest = vec4(0.);
varying float shown;

float roof(sampler2D map, vec4 rect, vec2 xz, float scale, float base) {
    vec2 uv = (xz - rect.xy) / max(rect.zw, vec2(.001));
    if (rect.z <= 0. || uv.x < 0. || uv.y < 0. || uv.x > 1. || uv.y > 1.) {
        return -1000.;
    }
    float code = textureLod(map, uv, 0.).r * 255.;
    return code < .5 ? -1000. : code / scale - base;
}

void vertex() {
    vec3 eye = MAIN_CAM_INV_VIEW_MATRIX[3].xyz;
    vec3 p;
    p.y = eye.y + box.y * .5 - mod(VERTEX.y * box.y + fall, box.y);
    p.xz = eye.xz + mod(VERTEX.xz * box.xz + drift - eye.xz + box.xz * .5, box.xz) - box.xz * .5;
    float top;
    if (eye.z > 196. && eye.x > -110.) {
        // The headland drops to the beach, so its map covers more height in coarser steps.
        top = max(roof(shelter_headland, rect_headland, p.xz, 4., 18.), roof(shelter_approach, rect_approach, p.xz, 8., 4.));
    } else if (eye.x > 39. && eye.z < 130.) {
        top = max(roof(shelter_approach, rect_approach, p.xz, 8., 4.),
            max(roof(shelter_east, rect_east, p.xz, 8., 4.), roof(shelter_suncrest, rect_suncrest, p.xz, 8., 4.)));
    } else {
        top = max(max(roof(shelter_room, rect_room, p.xz, 8., 4.), roof(shelter_approach, rect_approach, p.xz, 8., 4.)),
            max(roof(shelter_cutting, rect_cutting, p.xz, 8., 4.), roof(shelter_station, rect_station, p.xz, 8., 4.)));
    }
    vec3 down = normalize(vec3(wind.x, -speed, wind.y));
    float near = distance(eye, p);
    vec3 at = p - down * streak * (.7 + .6 * COLOR.g) * UV.y;
    vec3 across = normalize(cross(down, eye - p));
    at += across * (UV.x * 2. - 1.) * (.0012 + .0009 * near);
    shown = step(COLOR.r, amount) * step(top, p.y - .05)
        * smoothstep(.35, 1.2, near) * (1. - smoothstep(box.x * .36, box.x * .5, near));
    POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(at, 1.);
    if (shown <= 0.) {
        POSITION = vec4(0., 0., 2., 1.);
    }
}

void fragment() {
    float across = 1. - abs(UV.x * 2. - 1.);
    float along = smoothstep(0., .25, UV.y) * (1. - smoothstep(.6, 1., UV.y));
    ALBEDO = mix(vec3(.035, .045, .06), vec3(.24, .25, .27), day_brightness()) * flash_tint() * exposure;
    ALPHA = shown * across * along;
}
