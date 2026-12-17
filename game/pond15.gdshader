shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
varying vec3 loc;
instance uniform float green16=1.;
instance uniform float seated16=0.;
void vertex(){
 // The bench has a rigid back and a seat board at 46.5 cm. Keep the shoes
 // below it, pull the soft back and belly in below the elbows, leave the head alone.
 if(seated16>.5){
  float h=VERTEX.y;
  float z=VERTEX.z;

  float squeeze=1.-smoothstep(.75,1.09,h);
  if(COLOR.a<.76 && COLOR.a>.67){
   float fit=z>0. ? .416 : .508;
   VERTEX.z=mix(z,fit*z,squeeze);
  }else if(COLOR.a>.76 && COLOR.a<.79){
   // Round the trousers over the seat edge, keeping the shin inside the cuff.
   float front=1.-smoothstep(-.21,-.08,z);
   VERTEX.z-=.048*front+.46*max(z,0.);
   float on_seat=smoothstep(-.204,-.135,VERTEX.z);
   VERTEX.y=mix(h,max(h,.359+.18*(h-.344)),on_seat);
  }else if(COLOR.a<.67 && h<.46){
   VERTEX.z-=.048;
  }
  float hands=step(.84,COLOR.a)*(1.-smoothstep(.94,1.063,h))*(1.-smoothstep(-.34,-.22,z));
  VERTEX.y+=.102*smoothstep(.11,.34,h)-.122*hands;
 }
 loc=VERTEX;
}
void fragment() {
 vec3 paint=pow(max(COLOR.rgb,vec3(0.001)),vec3(2.2));
 // Rest coordinates are sampled on the actual deforming skin. Taper the
 // one ink stroke per eye to nothing at each end of a round arch.
 float u=(abs(UV.x)-.080)/.043;
 // One ellipse deforms continuously into a bent, tapered line.
 float lid=UV.y-(1.365-.026*u*u-.009*u);
 vec2 disc_xy=vec2(UV2.x-.105*UV2.y,UV2.y);
 vec2 q=mix(vec2(.043*u,lid),disc_xy,green16)/mix(vec2(.043,.0064),vec2(.033,.0315),green16);
 float d=length(q);
 float aa=clamp(fwidth(d)*.62,.008,.29);
 float disc=1.-smoothstep(1.-aa,1.+aa,d);
 float pupil=1.-smoothstep(.525-aa,.525+aa,length(q+vec2(.244,.091)));
 vec3 iris=mix(vec3(.037,.155,.049),vec3(.235,.56,.158),clamp(.45+.38*q.y+.29*(1.-d),0.,1.));
 iris*=1.-.30*smoothstep(.83,1.,d);
 iris=mix(iris,vec3(.003,.004,.003),pupil);
 vec2 glint=q-vec2(-.324,.162);
 iris+=vec3(.40,.438,.395)*exp(-dot(glint,glint)*96.)+vec3(.04)*exp(-dot(glint,glint)*9.);
 iris=mix(vec3(.010,.005,.008),iris,smoothstep(.27,.88,green16));
 paint=mix(paint,iris,disc);
 float tag=COLOR.a;
 float eye=1.-step(.5,tag);
 float shine=1.-step(.19,tag);
 float value=max(max(paint.r,paint.g),paint.b);
 float skin=step(.849,tag)*smoothstep(.12,.59,value)*(1.-disc);
 float yellow=skin*(1.-smoothstep(.13,.45,paint.b));
 float rim=pow(1.-abs(dot(normalize(NORMAL),normalize(VIEW))),3.);
 float textile=step(.675,tag)*(1.-step(.776,tag));
 vec2 weave=vec2(loc.x+.74*loc.z,loc.y+.25*loc.x)*1150.;
 float fiber=sin(weave.x+sin(weave.y))*sin(weave.y);
 float cloth=1.+.081*fiber*textile*(1.-smoothstep(.64,1.62,length(fwidth(weave))));
 ALBEDO=paint*vec3(.83,.78,.82)*mix(vec3(1.),vec3(1.,.729,.53),yellow)*cloth;
 ROUGHNESS=mix(.71+.19*textile-.16*skin,.27,eye);
 SPECULAR=mix(.19+.12*skin,.48,eye);
 float olive=step(.849,tag)*(1.-smoothstep(.12,.34,value))*(1.-disc);
 float bounce=skin*(1.-smoothstep(.054,.135,abs(UV2.x)))*smoothstep(-.275,-.195,UV2.y)*(1.-smoothstep(-.049,.013,UV2.y));
 EMISSION=paint*vec3(.205,.185,.045)*bounce+iris*.17*disc+paint*(vec3(.079,.082,.11)+olive*vec3(.35,.39,.34)+vec3(.14,.024,.019)*yellow)+rim*paint*.053+paint*(1.-step(.016,abs(tag-.58)))*.39+paint*(1.-step(.007,abs(tag-.77)))*.13+shine*vec3(.81,.85,.87);
}
