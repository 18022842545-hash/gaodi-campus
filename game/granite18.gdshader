shader_type spatial;
render_mode cull_disabled;
uniform sampler2D base:source_color,filter_linear_mipmap_anisotropic,repeat_enable;
uniform bool boulder=false;
varying vec3 pos;
void vertex(){pos=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;}
float fleck(vec3 p){
 p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);
}
void fragment(){
 vec2 coord=boulder?clamp((UV-.5)*vec2(1.24,1.19)+.5,vec2(.008),vec2(.992)):UV;
 vec3 a=texture(base,coord).rgb;
 float ink=boulder?smoothstep(.13,.29,a.r-a.g*1.75):smoothstep(.018,.19,a.r-a.g);
 vec3 rock=boulder?mix(a*vec3(.432,.434,.427),vec3(.156,.085,.041),.31):a*vec3(.91,.941,1.);
 float grit=(fleck(floor(pos*164.))-.52)*.136+(fleck(floor(pos*57.))-.5)*.106;
 rock+=grit*(1.-smoothstep(.004,.039,length(fwidth(pos))));
 ALBEDO=mix(max(rock,vec3(.008)),vec3(.29,.015,.009),ink);
 SPECULAR=.17;
 ROUGHNESS=.83;
}
