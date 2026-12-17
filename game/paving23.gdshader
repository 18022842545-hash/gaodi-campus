shader_type spatial;
render_mode cull_disabled;
uniform vec4 stone:source_color;
uniform int kind;
varying vec2 p;
float hash(vec2 x){
 vec3 q=fract(vec3(x.xyx)*vec3(.1031,.11369,.13787));
 q+=dot(q,q.yzx+19.19);
 return fract((q.x+q.y)*q.z);
}
void vertex(){ p=(MODEL_MATRIX*vec4(VERTEX,1.)).xz; }
void fragment(){
 vec2 grain=fwidth(p);
 bool plaza=kind==1 && p.x< -282. && p.x> -295. && abs(p.y+119.)<7.49;
 vec2 block=p/(kind==1 && !plaza?vec2(3.7,4.6):vec2(.90,.54));
 vec2 aa=max(fwidth(block),vec2(.0001));
 vec2 edge=abs(fract(block-.5)-.5);
 vec2 joint=(1.-smoothstep(vec2(.0),aa+.005,edge))*min(vec2(1.),vec2(.012)/aa)*(1.-smoothstep(.12,.63,aa));
 float ink=kind==0?0.:max(joint.x,joint.y);
 float scatter=(hash(floor(p*157.))-.5)*(1.-smoothstep(.006,.042,length(grain)));
 float cloud=sin(p.y*.84+sin(p.x*.73))*.023+cos(p.x*.48+cos(p.y*1.324))*.017;
 float sheet=kind==0?0.:(hash(floor(block))-.5)*.091;
 if(p.x> -308.7 && p.x< -280.5 && abs(p.y+119.)<=7.51)plaza=true;
 ALBEDO=(plaza?vec3(.503,.456,.408):stone.rgb)*(.91+sheet+cloud-.41*ink+.24*scatter);
 ROUGHNESS=clamp(.79+.14*scatter+sheet+.1*ink,.5,1.);
 SPECULAR=.17;
}
