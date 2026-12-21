shader_type sky;
// The sky by night and by day. Days are always overcast. vr/weather.gd sets the storm, the
// cloud drift and any lightning bolt.
#include "res://daylight.gdshaderinc"
uniform sampler2D clouds : repeat_enable, filter_linear_mipmap;
// Four bolts side by side.
uniform sampler2D bolts : source_color, repeat_disable, filter_linear;
uniform float storm = 0.;
uniform vec2 drift = vec2(0.);
// Direction of the bolt across the sky (radians), its tile, and how bright it is now.
uniform vec3 bolt = vec3(0., 0., 0.);

void sky(){
    vec3 dir=EYEDIR;
    vec3 moon=normalize(vec3(.133,.639,-.936));
    float d=distance(dir,moon);
    vec2 uv=dir.xz/(.27+max(0.,dir.y))*.36 + drift;
    float noise=texture(clouds,uv).r*.72+texture(clouds,uv*3.2).r*.28;
    // Storm cloud closes over the moon.
    float cover=mix(smoothstep(.225,.847,noise), 1., storm*.85);
    vec3 base=mix(vec3(.019,.037,.068),vec3(.002,.005,.014),smoothstep(0.,.65,dir.y));
    // The moon only comes out once the light has gone.
    float moonlit = (1.-.7*storm)*(1.-smoothstep(0.,.3,daylight));
    vec3 halo=vec3(.567,.768,.954)*(.008/(d+.018))*moonlit;
    vec3 cloud=vec3(.028,.056,.102)*noise*(1.-.5*storm)+halo*1.52;
    float disc=(1.-smoothstep(.033,.034,d))*(.92+.32*texture(clouds,dir.xy*9.).r)*moonlit;
    vec3 night = mix(base+halo+vec3(.843,.916,1.)*disc,cloud,cover*.88);
    // A flat grey day: brightest overhead, fading into the mist at the horizon. The cloud
    // texture gives the overcast a little shape, more so in a storm.
    float up = smoothstep(-.02,.7,dir.y);
    vec3 overcast = mix(mist, mist*vec3(1.3,1.32,1.36), up);
    overcast *= mix(1., mix(.9+.2*noise, .62+.5*noise, storm), smoothstep(-.04,.03,dir.y));
    // The lit world fades with the square root of the day. Match it.
    vec3 col = mix(night, overcast, sqrt(clamp(daylight,0.,1.)));
    // Lightning lights the cloud base from within.
    col += flash*vec3(.5,.58,.78)*(.3+.9*noise)*smoothstep(-.1,.3,dir.y);
    // The bolt itself, hanging from the cloud base towards the horizon.
    if (bolt.z > 0.) {
        float around = atan(dir.x,-dir.z) - bolt.x;
        around = mod(around + PI, TAU) - PI;
        vec2 at = vec2(around/.16 + .5, 1. - dir.y/.42);
        if (at.x > 0. && at.x < 1. && at.y > 0. && at.y < 1.) {
            vec4 shape = texture(bolts, vec2((bolt.y + at.x)*.25, at.y));
            col += shape.rgb*shape.a*bolt.z*1.6*smoothstep(0.,.07,at.y);
        }
    }
    COLOR = col * exposure;
}
