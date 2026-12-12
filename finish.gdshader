shader_type spatial;
render_mode ambient_light_disabled, diffuse_lambert, specular_disabled, fog_disabled;

uniform sampler2D surface : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D irradiance : repeat_disable, filter_linear;
uniform vec3 gain;
uniform float polish;
uniform int mode;
varying vec3 world_pos;

void vertex() {
    world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment(){
    vec3 lighting = mix(vec3(1.0), texture(irradiance, UV2).rgb * 3.35526, COLOR.a);
    vec3 base = COLOR.rgb * 3.0 * gain;
    vec3 tex = texture(surface, UV).rgb;
    vec3 col = base * lighting * tex;
    vec3 n = normalize((INV_VIEW_MATRIX * vec4(NORMAL,0.0)).xyz);
    vec3 eye = normalize((INV_VIEW_MATRIX * vec4(VIEW,0.0)).xyz);
    float rim = pow(1. - clamp(dot(n,eye),0.,1.),3.);
    vec3 reflection = reflect(-eye,n);
    float sparkle = pow(max(dot(reflection,normalize(vec3(.133,.639,-.936))),0.),40.);
    // Only lit surfaces catch glints. Unlit metal no longer reflects an imaginary sky.
    col *= 1.+polish*(rim*.39+sparkle*1.85);
    // Bring out dark wood and stair treads without adding a constant haze.
    // Scale all channels together so extinguished areas stay black.
    float luminance = dot(col,vec3(.213,.715,.072));
    float low = 1. - smoothstep(.018,.20,luminance);
    col *= 1. + low * (.24 + .32 * max(0.,n.y));
    if(mode==1) {
        col = base;
    } else if(mode==2) {
        col = base*.135;
    }
    if(mode==3){
        float peak = max(max(col.r,col.g),col.b);
        float excess = max(peak-.68,0.);
        col *= (min(.68,peak)+excess/(1.+2.95*excess))/max(peak,.0001);
    }
    vec3 hearth = world_pos-vec3(-12.42,.379,6.);
    float fire = max(0.,1.-dot(hearth,hearth)*.34);
    float flame = smoothstep(.04,.35,col.r-col.b);
    float time = TIME * 4.21;
    col.rg *= 1.+(.067*flame+.196*fire)*vec2(1.,.72)*(sin(time)+.49*sin(time*2.16)+.38*cos(time*3.95));
    float d = length(VERTEX);
    // Low ground mist outside only. No distance haze down interior corridors.
    float mist = (1.-smoothstep(-.59,-.12,world_pos.y))*smoothstep(5.,28.,d);
    float fog = max(mist*.49,smoothstep(27.,64.,d));
    // The existing night bake is independent of scene lights. Only the
    // handheld spot adds diffuse light, with its own cone and shadow map.
    EMISSION = mix(col,vec3(.015,.028,.051),fog);
    // Small details have prelit vertex colours. Preserve their hue and
    // recover enough reflectance for them to show up under the torch.
    vec3 tint = mix(base / max(.25, max(max(base.r,base.g),base.b)), base, COLOR.a);
    ALBEDO = mode == 1 ? vec3(0.) : clamp(tex * tint, vec3(0.), vec3(1.));
}
