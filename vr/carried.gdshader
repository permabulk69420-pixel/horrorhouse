shader_type spatial;
render_mode ambient_light_disabled, diffuse_lambert, specular_disabled, fog_disabled, cull_back;

uniform sampler2D rooms : filter_linear, repeat_disable;
uniform sampler2D paint : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D relief : hint_normal, filter_linear_mipmap, repeat_disable;
uniform sampler2D finish_map : filter_linear_mipmap, repeat_disable;
uniform bool skin;
uniform bool pickup;
uniform bool has_relief;
varying vec3 ambient;
varying vec3 gradient_x;
varying vec3 gradient_y;
varying vec3 gradient_z;

// XZ slices are contiguous in Y. Interpolate the two surrounding slices
// per vertex. Both eyes evaluate the same world-space lighting.
vec3 irradiance(vec2 uv, float fraction, float tile) {
    uv.x += tile * 0.25;
    vec3 a = textureLod(rooms, uv, 0.0).rgb;
    vec3 b = textureLod(rooms, uv + vec2(0.0, 1.0/18.0), 0.0).rgb;
    return mix(a, b, fraction);
}

void vertex() {
    vec3 p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
    vec3 grid = clamp(2.0*p + vec3(102.,2.,120.), vec3(0.),vec3(175.,16.999,185.));
    vec2 uv = (grid.xz + vec2(.5, .5 + 186.*floor(grid.y))) / vec2(704.,3348.);
    float f = fract(grid.y);
    ambient = irradiance(uv, f, 0.) * (255./96.);
    gradient_x = (irradiance(uv, f, 1.) * 255. - 128.) / 128.;
    gradient_y = (irradiance(uv, f, 2.) * 255. - 128.) / 128.;
    gradient_z = (irradiance(uv, f, 3.) * 255. - 128.) / 128.;
}

vec3 directional(vec3 n) {
    return gradient_x*n.x + gradient_y*n.y + gradient_z*n.z;
}

void fragment() {
    vec3 color = texture(paint, UV).rgb;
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
    EMISSION = rgb / (1. + max(rgb-.75,vec3(0.)));
}
