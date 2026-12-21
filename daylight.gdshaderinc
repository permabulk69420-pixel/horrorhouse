// The time of day and the weather, set every frame by vr/weather.gd.
// 0 is night and 1 an overcast day.
global uniform float daylight;
// Storm cloud, 0 to 1. It darkens the day.
global uniform float gloom;
// A lightning flash, 0 to 1. It lights the world much as the day bake does.
global uniform float flash;
// The colour of the ground mist and distance haze.
global uniform vec3 mist;
// How wet the ground is, 0 to 1. Rain raises it and it dries slowly afterwards.
global uniform float wet;
// Eyes adjust: indoors by day everything is shown brighter, the view outside included.
global uniform float exposure;

float day_amount() {
    return clamp(daylight + flash, 0., 1.);
}

// For things lit by a fixed colour rather than a bake: how bright the sky's light is.
float day_brightness() {
    return day_amount() * (1. - .45 * gloom);
}

// Night and day light are stored as square roots. Blend the light itself, so dusk fades
// evenly and lamps keep their brightness.
vec3 blend_light(vec3 night, vec3 day) {
    return sqrt(mix(night * night, day * day * (1. - .55 * gloom), day_amount()));
}

// A lightning flash is a little bluer and brighter than daylight.
vec3 flash_tint() {
    return vec3(1.) + flash * vec3(.3, .42, .62);
}

// Day light for vertex-lit details. tools/pack.py packs three bytes into UV2.x, which only
// lightmapped faces otherwise use. Dividing by powers of two is exact, so this is too.
vec3 unpack_day(vec2 packed) {
    float v = packed.x;
    float b = floor(v / 65536.);
    v -= b * 65536.;
    float g = floor(v / 256.);
    return vec3(v - g * 256., g, b) / 255.;
}
