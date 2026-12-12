shader_type sky;
uniform sampler2D clouds : repeat_enable, filter_linear_mipmap;
void sky(){
    vec3 dir=EYEDIR;
    vec3 moon=normalize(vec3(.133,.639,-.936));
    float d=distance(dir,moon);
    vec2 uv=dir.xz/(.27+max(0.,dir.y))*.36;
    float noise=texture(clouds,uv).r*.72+texture(clouds,uv*3.2).r*.28;
    float cover=smoothstep(.225,.847,noise);
    vec3 base=mix(vec3(.131,.207,.286),vec3(.016,.034,.079),smoothstep(0.,.65,dir.y));
    vec3 halo=vec3(.567,.768,.954)*(.024/(d+.026));
    vec3 cloud=vec3(.113,.169,.219)*noise+halo*1.87;
    float disc=(1.-smoothstep(.033,.034,d))*(.92+.32*texture(clouds,dir.xy*9.).r);
    COLOR = mix(base+halo+vec3(.843,.916,1.)*disc,cloud,cover*.88);
}
