shader_type spatial;
render_mode unshaded, fog_disabled, cull_back;
// The sea round Morrow Head. A handful of long waves move the mesh, two sheets of ripples
// cross over them, and a map of the shore says where it is shallow and where it breaks.
#include "res://daylight.gdshaderinc"

uniform sampler2D ripple : repeat_enable, filter_linear_mipmap;
// Red: metres to the nearest rock or beach, over 14. Green: depth over 6. Blue: open sky.
uniform sampler2D shore : repeat_disable, filter_linear;
uniform vec4 bounds = vec4(-92., 196., 184., 160.);
// The lamp in the lighthouse and which way it points. vr/beacon.gd turns it.
global uniform vec4 beacon;
varying vec3 world_pos;
varying vec3 swell_normal;
varying float height;

vec3 shore_at(vec2 xz) {
    vec2 uv = (xz - bounds.xy) / bounds.zw;
    vec3 s = textureLod(shore, uv, 0.).rgb;
    vec2 out_ = max(vec2(0.), abs(uv - .5) - .5) * bounds.zw;
    float beyond = max(out_.x, out_.y);
    return vec3(s.r * 14. + beyond, s.g * 6. + beyond, s.b);
}

void wave(vec2 at, vec2 dir, float len, float amp, float speed, inout vec3 move, inout vec3 n) {
    float k = TAU / len;
    float f = dot(dir, at) * k - TIME * speed * sqrt(9.8 * k);
    float s = sin(f);
    float c = cos(f);
    move += vec3(-dir.x * s * amp * .7, c * amp, -dir.y * s * amp * .7);
    n += vec3(dir.x * k * amp * s, 0., dir.y * k * amp * s);
}

void vertex() {
    vec3 p = (MODEL_MATRIX * vec4(VERTEX, 1.)).xyz;
    vec3 s = shore_at(p.xz);
    float size = mix(.55, 1.55, gloom) * mix(.12, 1., smoothstep(0., 13., s.x)) * mix(.45, 1., s.z);
    vec3 move = vec3(0.);
    vec3 n = vec3(0., 1., 0.);
    // The swell comes in from the open sea and bends round the point.
    wave(p.xz, normalize(vec2(.18, -1.)), 23., .20 * size, .92, move, n);
    wave(p.xz, normalize(vec2(-.35, -1.)), 13.5, .12 * size, 1., move, n);
    wave(p.xz, normalize(vec2(.62, -.8)), 7.7, .06 * size, 1., move, n);
    wave(p.xz, normalize(vec2(-.9, -.5)), 4.3, .028 * size, 1.05, move, n);
    p += move;
    height = move.y / max(size * .3, .02);
    world_pos = p;
    swell_normal = n;
    VERTEX = (inverse(MODEL_MATRIX) * vec4(p, 1.)).xyz;
}

vec3 sky_at(vec3 r, float day) {
    float up = clamp(r.y, 0., 1.);
    vec3 night = mix(vec3(.017, .033, .060), vec3(.003, .007, .018), smoothstep(0., .6, up));
    vec3 over = mist * mix(1., 1.3, up) * mix(.95, .8, gloom);
    return mix(night, over, sqrt(clamp(daylight, 0., 1.)));
}

void fragment() {
    vec3 cam = INV_VIEW_MATRIX[3].xyz;
    vec3 eye = normalize(cam - world_pos);
    float d = length(VERTEX);
    float day = day_brightness();
    vec3 s = shore_at(world_pos.xz);
    float rough = mix(.62, 1.15, gloom);
    vec3 r1 = texture(ripple, world_pos.xz * .115 + TIME * vec2(.013, -.021)).rgb;
    vec3 r2 = texture(ripple, world_pos.xz * .037 + TIME * vec2(-.009, -.010) + .4).rgb;
    vec3 r3 = texture(ripple, world_pos.zx * .31 + TIME * vec2(.028, .019)).rgb;
    float near = 1. - smoothstep(6., 34., d);
    vec2 tilt = (r1.rg + r2.rg - 1.) * .52 + (r3.rg - .5) * .55 * near;
    vec3 n = normalize(swell_normal + vec3(tilt.x, 0., tilt.y) * rough * mix(.55, 1., s.z));
    float facing = clamp(dot(n, eye), 0., 1.);
    float fresnel = .02 + .98 * pow(1. - facing, 5.);
    vec3 r = reflect(-eye, n);
    r.y = abs(r.y);
    vec3 col = sky_at(r, day) * fresnel * mix(.25, 1., s.z);
    // Looking down into it: green over the shallows, slate further out.
    float deep = 1. - exp(-s.y * .75 / max(facing, .25));
    vec3 body = mix(vec3(.30, .335, .265), vec3(.082, .128, .132), deep);
    vec3 sun = mix(vec3(.010, .019, .034), vec3(1.) * (1. - .35 * gloom), day) * mix(.10, 1., s.z);
    float crest = clamp(height * .5 + .5, 0., 1.);
    col += body * sun * (1. - fresnel) * (.75 + .5 * crest);
    // The moon stands over the land behind you, so only a little of it comes off the water.
    vec3 moon = normalize(vec3(.133, .639, -.936));
    col += vec3(.30, .40, .52) * pow(max(dot(r, moon), 0.), 90.) * (1. - day_amount()) * (1. - .8 * gloom) * s.z;
    // The lamp overhead, brightest as it swings past you.
    vec3 lantern = vec3(13., beacon.w, 322.);
    vec3 to_lamp = lantern - world_pos;
    float reach = length(to_lamp);
    vec3 l = to_lamp / reach;
    float streak = pow(max(dot(normalize(vec3(r.x, r.y * .55, r.z)), normalize(vec3(l.x, l.y * .55, l.z))), 0.), 46.);
    vec2 from = normalize(cam.xz - lantern.xz + vec2(.001));
    float toward = pow(abs(dot(from, beacon.xy)), 36.);
    col += vec3(1., .83, .56) * streak * beacon.z * (.10 + 1.7 * toward) * s.z * (1. - .8 * day_amount());

    // Foam: a lace edge that runs up and drains back, torn patches behind it, and whitecaps in a storm.
    float lace = r3.b * .55 + r1.b * .45;
    float pulse = sin(TIME * .72 + world_pos.x * .11 + world_pos.z * .07 + r2.b * 2.5);
    float edge = s.x + .45 * pulse;
    float foam = (1. - smoothstep(.25, .95, edge)) * smoothstep(.28, .52, lace + .18);
    float band = abs(s.x - 2.1 - 1.2 * pulse) / .8;
    foam += (1. - smoothstep(.2, 1., band)) * smoothstep(.47, .62, lace) * .75;
    foam += (1. - smoothstep(1.5, 8., s.x)) * smoothstep(.60, .74, lace) * (.4 + .5 * gloom);
    foam += smoothstep(.68, .93, crest * .55 + r2.b * .5) * smoothstep(.45, .66, lace) * (.12 + .95 * gloom) * smoothstep(5., 12., s.x);
    foam = clamp(foam, 0., 1.) * mix(.35, 1., s.z);
    vec3 white = mix(vec3(.030, .050, .080), vec3(.66, .69, .70) * (1. - .2 * gloom), day);
    col = mix(col, white * mix(.45, 1., s.z), foam);
    col *= flash_tint();
    float fog = max(smoothstep(8., 40., d) * .22, smoothstep(27., 64., d));
    ALBEDO = mix(col, mist, fog) * exposure;
}
