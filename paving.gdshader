shader_type spatial;
render_mode ambient_light_disabled, diffuse_lambert, specular_disabled, fog_disabled;

uniform sampler2D surface : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D irradiance : repeat_disable, filter_linear;
uniform sampler2D irradiance_day : repeat_disable, filter_linear;
uniform sampler2D relief : repeat_enable, filter_linear_mipmap;
uniform vec3 gain;
uniform bool forecourt;
uniform bool plaza;
varying vec3 world_pos;
varying vec3 day_color;
#include "res://daylight.gdshaderinc"
void vertex() {
    world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.)).xyz;
    day_color = COLOR.a > .5 ? COLOR.rgb : unpack_day(UV2);
}

// Approximate the wide specular streak of a fixed emitter. The reflected ray
// uses the current eye in world space, without a second camera or screen copy.
float streak(vec3 point, vec3 ray, float width) {
    float along = dot(point.xz,ray.xz) / max(.05,dot(ray.xz,ray.xz));
    vec3 d = point - ray * max(0.,along);
    d.y *= .31;
    float lobe = width / (width + dot(d,d));
    return lobe*lobe * (1. - smoothstep(7.,41.,length(point)));
}

void fragment() {
    vec3 tex = texture(surface,UV).rgb;
    vec3 map = texture(relief,UV).rgb;
    vec2 slope = (map.rg-.5)*1.35;
    NORMAL = normalize(mat3(TANGENT,BINORMAL,NORMAL)*vec3(slope,sqrt(max(.01,1.-dot(slope,slope)))));
    vec3 n = mat3(INV_VIEW_MATRIX)*NORMAL;
    vec3 eye = mat3(INV_VIEW_MATRIX)*VIEW;
    vec3 direct = blend_light(COLOR.rgb, day_color)*3.*gain*blend_light(
        mix(vec3(1.),texture(irradiance,UV2).rgb*3.35526,COLOR.a),
        mix(vec3(1.),texture(irradiance_day,UV2).rgb*3.35526,COLOR.a));
    float day = day_amount();
    vec2 uv = world_pos.xz;
    float patch = texture(surface,uv*.072+vec2(.37,.1)).r + .44*texture(surface,uv*.175).b;
    // Puddles spread while it rains.
    float water = (1.-smoothstep(.408-.16*wet,.628,patch+.142*map.b)) * smoothstep(.63,.98,n.y);
    vec3 base = direct*tex*(1.36-.41*water);
    vec3 ray = reflect(-eye,normalize(mix(n,vec3(0.,1.,0.),.56+.36*water)));
    float rim = 1.-clamp(dot(eye,n),0.,1.);
    vec3 gloss = vec3(.022,.036,.072)*rim*rim + vec3(.13,.18,.28)*pow(max(0.,dot(ray,normalize(vec3(.133,.639,-.936)))),39.);
    // By day wet stone mirrors a flat grey sky instead of the moon.
    gloss = mix(gloss, mist*(.25+.75*rim*rim)*smoothstep(-.1,.5,ray.y), day);
    if(forecourt){
        vec3 p = world_pos - vec3(-400.,-.6,175.);
        float cover = smoothstep(-4.,-.75,p.z);
        gloss += vec3(.863,.107,.052)*streak(vec3(-6.,6.367,-4.)-p,ray,2.89);
        gloss += vec3(.97,.122,.087)*streak(vec3(16.83,7.85,16.47)-p,ray,1.92);
        gloss += vec3(.04,.53,.638)*streak(vec3(16.83,3.664,16.47)-p,ray,.994);
        gloss += vec3(.14,.65,.723)*(streak(vec3(-9.66,4.98,11.74)-p,ray,.89)
            + streak(vec3(6.67,4.98,11.74)-p,ray,.89)
            + streak(vec3(-3.51,4.98,11.74)-p,ray,1.25));
        gloss *= cover;
    } else if(plaza && world_pos.x < 420.) {
        // Suncrest faces west. The two canopy tubes and the tall fins above
        // them make broken streaks across the wet crossing and approach.
        vec3 p = world_pos - vec3(420.,-.6,54.);
        vec3 lamps = vec3(.19,.71,.96) * (streak(vec3(-6.,6.2,4.)-p,ray,1.38)
            + streak(vec3(-6.,6.2,-4.)-p,ray,1.38));
        lamps += vec3(1.,.44,.13) * (streak(vec3(-9.,7.,0.)-p,ray,2.)
            + streak(vec3(-4.4,10.2,10.)-p,ray,2.8) + streak(vec3(-4.4,10.2,-10.)-p,ray,2.8));
        gloss += lamps * (.65 + .55*wet);
    }
    float d = length(VERTEX);
    float low_mist = (1.-smoothstep(-.59,-.12,world_pos.y))*smoothstep(5.,28.,d);
    vec3 shine = base + gloss*(.114+.25*wet+1.12*water)*(.46+.54*rim);
    EMISSION = mix(shine*flash_tint(),mist,max(low_mist*.49,plaza ? smoothstep(35.,87.,d) : smoothstep(27.,64.,d))) * exposure;
    ALBEDO = tex*gain;
}
