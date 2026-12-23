shader_type spatial;
render_mode ambient_light_disabled, diffuse_lambert, specular_disabled, fog_disabled, cull_back;

uniform sampler2D approach : filter_linear, repeat_disable;
uniform sampler2D cutting : filter_linear, repeat_disable;
uniform sampler2D station : filter_linear, repeat_disable;
uniform sampler2D rooms : filter_linear, repeat_disable;
uniform sampler2D headland : filter_linear, repeat_disable;
// These two fields load with the scenery. Night and day occupy successive Y slices.
global uniform sampler2D east_probes : filter_linear, repeat_disable;
global uniform sampler2D suncrest_probes : filter_linear, repeat_disable;
// The same probes for an overcast day.
uniform sampler2D approach_day : filter_linear, repeat_disable;
uniform sampler2D cutting_day : filter_linear, repeat_disable;
uniform sampler2D station_day : filter_linear, repeat_disable;
uniform sampler2D rooms_day : filter_linear, repeat_disable;
uniform sampler2D headland_day : filter_linear, repeat_disable;
uniform sampler2D paint : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D relief : hint_normal, filter_linear_mipmap, repeat_disable;
uniform sampler2D finish_map : filter_linear_mipmap, repeat_disable;
uniform bool skin;
uniform bool pickup;
uniform bool has_relief;
// Multiply the paint by the vertex colours, for models that keep their palette there.
uniform bool tinted;
varying vec3 ambient;
varying vec3 gradient_x;
varying vec3 gradient_y;
varying vec3 gradient_z;
#include "res://daylight.gdshaderinc"

// XZ slices are contiguous in Y. Interpolate the two surrounding slices
// per vertex. Both eyes evaluate the same world-space lighting.
vec3 irradiance(sampler2D atlas, vec2 uv, float fraction, float tile, float step_y) {
    uv.x += tile * 0.25;
    vec3 a = textureLod(atlas, uv, 0.0).rgb;
    vec3 b = textureLod(atlas, uv + vec2(0.0, step_y), 0.0).rgb;
    return mix(a, b, fraction);
}

mat4 field(sampler2D atlas, vec3 p, vec3 cells) {
    vec3 grid = clamp(p,vec3(0.),cells-vec3(1.,1.001,1.));
    vec2 uv = (grid.xz + vec2(.5, .5+cells.z*floor(grid.y))) / vec2(4.*cells.x,cells.y*cells.z);
    float f = fract(grid.y);
    float h = 1./cells.y;
    return mat4(vec4(irradiance(atlas,uv,f,0.,h)*(255./96.),0.),
        vec4((irradiance(atlas,uv,f,1.,h)*255.-128.)/128.,0.),
        vec4((irradiance(atlas,uv,f,2.,h)*255.-128.)/128.,0.),
        vec4((irradiance(atlas,uv,f,3.,h)*255.-128.)/128.,0.));
}

void both_times(sampler2D atlas, vec3 p, vec3 cells, out mat4 night, out mat4 day) {
    p.y = clamp(p.y, 0., cells.y-1.001);
    vec3 total = vec3(cells.x, 2.*cells.y, cells.z);
    night = field(atlas, p, total);
    day = field(atlas, p + vec3(0., cells.y, 0.), total);
}

void vertex() {
    vec3 p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
    mat4 light;
    mat4 day;
    if(p.x >= 336.) {
        both_times(suncrest_probes, .5*(p-vec3(336.,-2.,-30.)), vec3(84.,9.,84.), light, day);
    } else if(p.x >= 48. && p.z < 130.) {
        both_times(east_probes, p-vec3(48.,-1.,24.), vec3(288.,4.,72.), light, day);
    } else if(p.z > 200. && p.x > -110.) {
        light = field(headland, p+vec3(80.,15.,-200.), vec3(142.,28.,150.));
        day = field(headland_day, p+vec3(80.,15.,-200.), vec3(142.,28.,150.));
    } else if(p.x < -355.) {
        light = field(station, 2.*p+vec3(896.,2.,-270.), vec3(192.,18.,160.));
        day = field(station_day, 2.*p+vec3(896.,2.,-270.), vec3(192.,18.,160.));
    } else if(p.x < -72.) {
        light = field(cutting, p+vec3(356.,1.,-50.), vec3(286.,4.,180.));
        day = field(cutting_day, p+vec3(356.,1.,-50.), vec3(286.,4.,180.));
    } else if(p.z > 32.) {
        light = field(approach, p+vec3(74.,1.,-28.), vec3(124.,8.,178.));
        day = field(approach_day, p+vec3(74.,1.,-28.), vec3(124.,8.,178.));
    } else {
        light = field(rooms, 2.*p+vec3(102.,2.,120.), vec3(176.,18.,186.));
        day = field(rooms_day, 2.*p+vec3(102.,2.,120.), vec3(176.,18.,186.));
    }
    float t = day_amount();
    ambient = blend_light(light[0].rgb, day[0].rgb) * flash_tint();
    gradient_x = mix(light[1].rgb, day[1].rgb, t);
    gradient_y = mix(light[2].rgb, day[2].rgb, t);
    gradient_z = mix(light[3].rgb, day[3].rgb, t);
}

vec3 directional(vec3 n) {
    return gradient_x*n.x + gradient_y*n.y + gradient_z*n.z;
}

void fragment() {
    vec3 color = texture(paint, UV).rgb;
    if (tinted) {
        color *= COLOR.rgb;
    }
    vec3 finish = texture(finish_map, UV).rgb;
    float roughness = skin ? finish.r : finish.g;
    float metal = skin ? 0. : finish.b;
    vec3 normal = normalize(NORMAL);
    if (has_relief) {
        vec2 xy = texture(relief, UV).rg * 2.0 - 1.0;
        xy *= skin ? .30 : .88;
        normal = normalize(mat3(TANGENT, BINORMAL, NORMAL) *
            vec3(xy, sqrt(max(0.0, 1.0-dot(xy,xy)))));
    }
    vec3 n = mat3(INV_VIEW_MATRIX) * normal;
    vec3 eye = mat3(INV_VIEW_MATRIX) * VIEW;
    vec3 diffuse = max(ambient*.38, ambient + directional(n));
    // A faint cool edge keeps a loose prop readable against dark paving.
    if (pickup) {
        diffuse = max(diffuse, vec3(.078, .094, .13) * (.78 + .22*n.y));
    }
    vec3 reflected = max(vec3(0.),directional(reflect(-eye, n)));
    float edge = pow(1.0 - clamp(dot(normal, VIEW), 0., 1.), 4.);
    vec3 f0 = mix(vec3(skin ? .10 : .15), color, metal);
    vec3 sheen = (ambient*.14 + reflected*(1.45 - roughness)) *
        (f0 + edge*.30) * (1.0 - .69 * roughness);
    vec3 rgb = color*diffuse*(1.0 - .36*metal) + sheen;
    if (pickup) {
        rgb += vec3(.017, .027, .044)*edge;
    }
    // Match the shadow response of the baked wood and cloth around the player.
    rgb *= 1. + .36*(1.-smoothstep(.018,.20,dot(rgb,vec3(.213,.715,.072))));
    // Only loose and held pickups receive extra light from the handheld torch.
    ALBEDO = pickup ? color : vec3(0.);
    rgb *= exposure;
    EMISSION = rgb / (1. + max(rgb-.75,vec3(0.)));
}
