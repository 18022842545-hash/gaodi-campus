shader_type spatial;
render_mode cull_disabled;
uniform int base_id=-1;
uniform vec3 base_rgb=vec3(1.);
varying vec3 wp;
varying vec3 wn;
varying flat float key;
varying vec3 tint;
void vertex(){
 wp=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
 wn=normalize(MODEL_NORMAL_MATRIX*NORMAL);
 key=base_id<0?round(COLOR.a*255.):float(base_id);
 tint=base_id<0?COLOR.rgb:base_rgb;
}
float rand2(vec2 p){
 vec3 q=fract(p.xyx*vec3(.1031,.103,.0973));
 q+=dot(q,q.yzx+33.33);
 return fract((q.x+q.y)*q.z);
}
float grid(vec2 p,float w){
 vec2 a=max(fwidth(p),vec2(.0001));
 vec2 n=abs(fract(p-.5)-.5);
 vec2 s=(1.-smoothstep(max(vec2(.0),vec2(w)-a*.5),vec2(w)+a*.5,n))*(1.-smoothstep(.32,.85,a));
 return max(s.x,s.y);
}
void fragment(){
 vec3 n=abs(wn);
 vec2 uv=n.y>.68?wp.xz:vec2(n.x>n.z?wp.z:wp.x,wp.y);
 float d=distance(wp,CAMERA_POSITION_WORLD);
 float small=1.-smoothstep(.013,.085,length(fwidth(uv)));
 float dust=rand2(floor(uv*vec2(3.,.78)));
 vec3 rgb=tint;
 float rough=.81;
 float spec=.22;
 if(key==1. || key==2. || key==9.){
  vec2 p=uv/(key==1.?vec2(.223,.068):key==2.?vec2(.24,.09):vec2(.54,.36));
  if(key==1.)p.x+=.5*mod(floor(p.y),2.);
  float gap=grid(p,key==9.?.008:.024);
  float patina=.028*sin(uv.x*1.07+sin(uv.y*1.67))+.013*cos(uv.x*21.3+sin(uv.y*.89))+.017*(dust-.5);
  rgb*=1.+patina+(rand2(floor(p))-.5)*(key==1.?.13:.053)*small;
  rgb=mix(rgb,key==1.?vec3(.465,.366,.313):rgb*.62,gap*.52);
  if(key==1.)rgb=mix(rgb,vec3(.506,.321,.354),.26);
  if(key==2.)rgb*=vec3(.938,.953,1.003);
  rough=.64;
 }else if(key==3.){
  vec2 p=(n.x>n.z?wp.zx:wp.xz)*vec2(6.4,3.25);
  float waves=sin(p.x*6.283185)*(1.-smoothstep(.16,.64,fwidth(p.x)));
  rgb*=vec3(.989,.958,.991);
  rgb*=1.+.169*waves-.235*grid(p,.044)+.026*sin(p.y*1.6)+.039*sin(uv.x*.83+cos(uv.y*.6))+.051*(rand2(floor(p))-.5)*small;
  rough=.54;
 }else if(key==4.){
  float f=smoothstep(.0,22.,wp.y);
  rgb*=.85+.32*f+.08*sin(uv.x*.91)+.06*cos(uv.y*2.);
  rgb+=vec3(.054,.073,.087)*smoothstep(.5,1.,1.-abs(dot(NORMAL,VIEW)));
  float sky=clamp((mat3(INV_VIEW_MATRIX)*reflect(-VIEW,NORMAL)).y*.37+.48,.0,1.);
  float pane=rand2(floor(uv*vec2(.55,.33)));
  rgb=mix(rgb*vec3(.68,.70,.73),vec3(.47,.56,.63),.11+.19*sky+.12*pane);
  rough=.24;spec=.31;
 }else if(key==5. || key==9.){
  rgb*=1.+.34*(rand2(floor(uv*187.))-.5)*small+.066*(dust-.5)+.037*cos(uv.x*.82+sin(uv.y*.83))+.025*sin(uv.y*2.01+uv.x*.43);
  if(n.y>.8 && wp.y>3.){
   float stains=rand2(floor(uv*.62))-.5;
   float weather=.047*sin(uv.x*1.7+sin(uv.y*.59))+.038*cos(uv.y*1.3+sin(uv.x*1.69));
   rgb*=1.+weather+.085*stains-.115*grid(uv/3.73,.007);
  }
 }else if(key==6.){
  float patch=rand2(floor(uv*17.));
  rgb*=.812+.24*wn.y+.67*(patch-.5)*small+.13*(dust-.5)+.26*(rand2(floor(uv*71.))-.5)*small;
 }else if(key==7.){
  vec2 p=vec2(uv.x+uv.y,uv.x-uv.y)*6.;
  if(grid(p,.022)<.24)discard;
 }else if(key==8.){
  EMISSION=rgb*rgb*.57;
 }else if(key==10.){rough=.43;spec=.32;}
 if(wp.y<100.){
  if(key==1.) rgb*=vec3(.985,.98,.943);
  if(key==4.){
   vec3 ray=mat3(INV_VIEW_MATRIX)*reflect(-VIEW,NORMAL);
   float fade=smoothstep(-.22,.26,ray.y+.023*sin(uv.x*2.11));
   float curtain=rand2(vec2(floor(uv.x/3.81),floor(wp.y/3.55)));
   vec3 outside=mix(vec3(.107,.142,.156),vec3(.59,.662,.725),fade);
   float high=smoothstep(2.25,6.4,wp.y);
   rgb=mix(rgb,outside,.42+.18*curtain);
   rgb*=1.-.30*high*(1.-fade);
   if(wp.x< -308.55 && wp.x> -309.23 && abs(wp.z+119.)<3.6 && wp.y<3.15){
    rgb*=vec3(.76,.86,.77);
    float glint=smoothstep(1.37,1.97,wp.y)*.11+.085*(1.-smoothstep(.08,.76,wp.y));
    rgb+=glint;
    if(abs(abs(wp.z+119.)-.14)<.035)rgb+=vec3(.37);
   }
   float horizon=1.-smoothstep(.015,.139,abs(ray.y-.026));
   EMISSION=(.009+.062*horizon+.037*fade)*vec3(.84,.92,1.)*(1.-high*.68);
   rough=.26+.1*curtain;
   spec=.29;
  }
  if(key==6.){
   rgb*=vec3(.784,.867,.815);
   BACKLIGHT=vec3(.32,.32,.21);
   EMISSION=pow(rgb,vec3(2.2))*.22;
  }
  if(wn.y<-.8 && wp.y>2.7)rgb*=vec3(.61,.565,.5);
  if(key==5. && n.y>.9 && wp.y<.062 && wp.x< -280. && wp.z< -92.){
   vec2 id=uv/vec2(.90,.54);
   rgb*=vec3(.85,.886,.927)*(.95+.086*rand2(floor(id))-.13*grid(id,.005));
  }
 }
 ALBEDO=pow(max(rgb,vec3(.001)),vec3(2.2));
 ROUGHNESS=rough; SPECULAR=spec;
}
