precision highp float;
uniform vec2 R; uniform float T,D; uniform sampler2D A,F1,F2,RA,RF;
const float HZ=.55,TH=.52,CH=1.1; const vec2 FP=vec2(.45,9.0); const float GZ=.36;
float h(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float h3(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+1.),f.x),f.y);}
float n3(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+1.),f.x),f.y),f.z);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*n(p);p=mat2(1.6,1.2,-1.2,1.6)*p+3.1;a*=.5;}return s;}
vec3 lin(vec3 c){return pow(c,vec3(2.2));}
vec2 proj(vec3 p){return vec2(.5+.5*p.x/p.y/(TH*R.x/R.y),HZ-.5*(p.z-CH)/p.y/TH);}
float flick(){return .80+.24*n(vec2(T*7.,1.))+.13*n(vec2(T*17.,4.))-.12*n(vec2(T*2.3,8.));}
vec3 sky(vec2 q){ // q.y: 0 atas, HZ horizon
  float e=clamp((HZ-q.y)/HZ,0.,1.); vec3 c=mix(vec3(.030,.060,.115),vec3(.0045,.010,.030),pow(e,.55));
  vec2 p=vec2(q.x*R.x/R.y,q.y); float band=exp(-pow((p.x*.55+p.y-.44)/.13,2.)); float mw=fbm(p*9.+4.),mw2=fbm(p*24.);
  c+=band*(vec3(.030,.034,.055)*smoothstep(.32,.78,mw)+vec3(.03,.018,.022)*smoothstep(.5,.8,mw2)*mw)*smoothstep(.05,.45,e);
  for(int i=0;i<3;i++){float s=70.+float(i)*85.;vec2 g=p*s,id=floor(g);float r=h(id+float(i)*17.);if(r>.90){vec2 o=.25+.5*vec2(h(id+3.),h(id+7.));float d=length(fract(g)-o);float tw=.72+.28*sin(T*(1.5+4.*h(id+5.))+r*90.);c+=mix(vec3(.65,.78,1.),vec3(1.,.86,.7),h(id+11.))*smoothstep(.115,.0,d)*pow((r-.90)/.10,4.)*1.5*tw*smoothstep(.0,.3,e);}}
  vec2 m=(q-vec2(.655,.135))*vec2(R.x/R.y,1.); float d=length(m); vec3 mc=vec3(.80,.90,1.);
  c=mix(c,mc*(1.5-.55*smoothstep(.42,.62,fbm(m*70.+2.))),smoothstep(.0225,.0212,d)); c+=mc*(.10*exp(-d*22.)+.045*exp(-d*7.));
  float cl=smoothstep(.50,.82,fbm(p*vec2(3.,8.)+vec2(T*.008,0.)))*smoothstep(1.,.35,e); c=mix(c,vec3(.050,.075,.12)+mc*.11*exp(-d*5.),cl*.55); return c;}
vec3 ember(float t){return vec3(1.,.30,.05)*t;}
// api volumetrik: raymarch pada kerucut nyala. x,z relatif ke pusat api (meter)
vec4 flame(vec2 q){ if(abs(q.x)>.55||q.y<-.05||q.y>1.75) return vec4(0.); vec3 c=vec3(0.);float al=0.; float st=.055;
  for(int i=0;i<20;i++){ vec3 p=vec3(q.x,(float(i)+h(gl_FragCoord.xy))*st-.55,q.y); float z=p.z;
    float up=T*2.1; vec3 w=vec3(p.x*3.2,p.y*3.2,z*1.9-up); float n1=n3(w)-.5,n2=n3(w*2.3+vec3(7.,3.,-T*1.3))-.5,n4=n3(w*5.1+vec3(0.,0.,-T*2.4))-.5;
    vec2 xy=p.xy+vec2(n1,n3(w+19.)-.5)*(.10+.42*z)+vec2(n2,n4)*(.05+.16*z); xy.x+=.06*sin(T*1.1)*z*z;
    float ht=1.18+.30*(n(vec2(T*1.9,2.))-.5); float u=z/ht; float rad=.225*pow(clamp(u*5.+.30,0.,1.),.6)*pow(max(1.-u,0.),.80); 
    float d=(rad-length(xy))/.11+n2*1.1+n4*.9; d=clamp(d,0.,1.)*smoothstep(-.03,.07,z); if(d<=0.) continue;
    float tmp=clamp(d*1.25*(1.12-.62*u),0.,1.35); vec3 e=mix(vec3(.95,.10,.008),vec3(1.,.40,.055),smoothstep(.12,.55,tmp)); e=mix(e,vec3(1.,.74,.30),smoothstep(.55,1.15,tmp));
    e=mix(e,vec3(.10,.22,1.)*.6,smoothstep(.10,.0,z)*.35); float a=d*st*5.2; c+=(1.-al)*e*(.85+2.5*tmp*tmp)*a; al+=(1.-al)*a*.55; }
  return vec4(c,al);}
vec3 sparks(vec2 q){vec3 c=vec3(0.);for(int i=0;i<26;i++){float k=float(i),s=h(vec2(k,3.)),L=1.6+2.2*s,ph=T/L+h(vec2(k,9.)),id=floor(ph),f=fract(ph);vec2 r=vec2(h(vec2(k,id)),h(vec2(id,k+40.)));
    float z=.35+f*(1.5+2.4*r.y);vec2 p=vec2((r.x-.5)*.35+(.16+.35*f)*sin(f*7.*(1.+r.y)+r.x*6.3)*f+.22*f*f,z);vec2 d=q-p;d.y*=.55;c+=vec3(1.,.36,.07)*exp(-dot(d,d)/(.000075))*(1.-f)*smoothstep(0.,.08,f)*5.*(.55+.45*sin(T*24.+k*5.));}return c;}
float caus(vec2 p,float t){vec2 i=p;float c=1.;for(int k=0;k<4;k++){float s=t*(1.-3.5/float(k+1));i=p+vec2(cos(s-i.x)+sin(s+i.y),sin(s-i.y)+cos(s+i.x));c+=1./length(vec2(p.x/(sin(i.x+s)/.0055),p.y/(cos(i.y+s)/.0055)));}c/=4.;c=1.17-pow(c,1.4);return clamp(pow(abs(c),8.),0.,2.5);}
vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
vec2 toF(vec2 s){return vec2((s.x-.5)*2.*TH*R.x/R.y*FP.y-FP.x,(HZ-s.y)*2.*TH*FP.y+CH-GZ);}
void main(){
  vec2 uv=vec2(gl_FragCoord.x,R.y-gl_FragCoord.y)/R; float k=T/D; k=k*k*(3.-2.*k)*.4+k*.6; float asp=R.x/R.y;
  vec2 hand=vec2(sin(T*.6)+.5*sin(T*1.23+1.),cos(T*.5)+.5*sin(T*1.07))*.0010; vec2 ct=vec2(.53,.60); vec2 s=(uv-ct)/(1.02+.085*k)+ct+hand;
  float fl=flick(), a1=.5+.42*(n(vec2(T*4.3,20.))-.5)*2.; vec3 fireC=vec3(1.,.92,.85)*fl; float KA=.50*.95,KF=1.55;
  vec4 da=texture2D(A,s); float al=da.a; vec3 col;
  vec2 fuv=proj(vec3(FP,GZ+.45)); 
  // ---- langit / air
  if(s.y<HZ){ col=sky(s); }
  else { float yy=CH/((s.y-HZ)*2.*TH); float xx=(s.x-.5)*2.*TH*asp*yy; vec2 w=vec2(xx,yy);
    float q=1./(1.+yy*.10); vec2 e=vec2(.03,0.);
    #define WV(p) (n((p)*vec2(2.2,3.4)+vec2(T*.35,-T*.5))*.60+n((p)*vec2(5.5,8.)+vec2(-T*.6,-T*.9))*.27+n((p)*vec2(13.,19.)+vec2(T*.9,-T*1.3))*.11)
    float w0=WV(w); vec2 nn=vec2(WV(w+e.xy)-w0,WV(w+e.yx)-w0)/.03; float calm=.35+.65*smoothstep(.35,.65,n(w*vec2(.35,.22)+T*.05));
    vec2 of=nn*vec2(.0055,.017)*calm*mix(.35,1.,q); vec3 rf=vec3(0.); 
    for(int i=0;i<5;i++){ vec2 r=s+of*(.5+.32*float(i))+vec2(0.,(float(i)-2.)*.0045*q); r.y=max(r.y,HZ+.001); vec4 ra=texture2D(RA,r),rb=texture2D(RF,r); vec3 c=ra.a<.98?sky(vec2(r.x,2.*HZ-r.y)):vec3(0.);
      c=mix(c,vec3(0.),ra.a)+(ra.a>0.?lin(ra.rgb/max(ra.a,.02))*ra.a*KA+lin(rb.rgb/max(rb.a,.02))*rb.a*KF*fireC:vec3(0.)); rf+=c/5.; }
    // pantulan nyala api
    for(int i=0;i<2;i++){ vec2 r=s+of*(.7+.7*float(i)); vec2 fq=vec2((r.x-.5)*2.*TH*asp*FP.y-FP.x,(r.y-HZ)*2.*TH*FP.y-CH-GZ); vec4 f=flame(fq); rf=rf*(1.-f.a*.5)+f.rgb*.36; }
    vec2 rq=(s-vec2(fuv.x,HZ+(CH+GZ+.5)/FP.y/TH*.5))*vec2(asp,1.); rf+=vec3(1.,.34,.07)*fl*(.20*exp(-abs(rq.x+of.x*1.5)*17.)*exp(-abs(rq.y)*6.5))*(.45+.9*smoothstep(-1.,3.,nn.y));
    float cs=CH/sqrt(CH*CH+yy*yy+xx*xx); float F=.02+.98*pow(1.-cs,5.); F=mix(F,1.,.33);
    // dasar danau dangkal + caustic
    vec2 b=w*1.06+nn*.035; float peb=n(b*9.)*.5+n(b*23.)*.3+n(b*60.)*.2; float depth=smoothstep(5.8,2.0,yy); vec3 bed=vec3(.050,.062,.056)*(.35+1.1*peb); float cz=caus(b*4.2,T*.75+20.)+.45*caus(b*7.3+3.,T*.9+40.);
    float fd=length(vec2(xx-FP.x,yy-FP.y)); vec3 li=vec3(.24,.36,.52)*(.16+cz*1.15)+vec3(1.,.40,.10)*fl*(7./(fd*fd+4.))*(.10+cz*.85); vec3 und=bed*li*mix(1.,.35,depth)+vec3(.0015,.006,.008);
    col=und*(1.-F)+rf*F*1.05; col+=vec3(.75,.88,1.)*pow(max(0.,1.-abs(xx/yy-(.655-.5)*2.*TH*asp+nn.x*.06)*9.),3.)*smoothstep(1.6,3.4,nn.y+n(w*30.)*1.2)*.16; }
  // ---- lapisan 3D: cahaya bulan + dua posisi cahaya api (bayangan ikut bergerak)
  if(al>.004){ vec3 a=lin(da.rgb/al)*KA; vec4 f1=texture2D(F1,s),f2=texture2D(F2,s); vec3 f=(lin(f1.rgb/max(f1.a,.02))*a1+lin(f2.rgb/max(f2.a,.02))*(1.-a1))*KF*fireC*step(.02,f1.a);
    float bank=smoothstep(HZ+.075,HZ+.115,s.y); float cr=caus(vec2(s.x*asp*46.,s.y*88.),T*1.1+9.); f*=1.+bank*cr*.55; a*=1.+bank*cr*.30;
    col=mix(col,a+f,al); }
  // ---- kabut volumetrik tipis di atas danau, diterangi api dan bulan
  { float far=al>.5&&s.y>HZ-.33?12.:60.; if(s.y>HZ) far=min(far,CH/((s.y-HZ)*2.*TH)); vec3 rd=vec3((s.x-.5)*2.*TH*asp,1.,(HZ-s.y)*2.*TH); float tr=1.; vec3 ad=vec3(0.); float jt=h(gl_FragCoord.xy+fract(T*7.)*61.);
    for(int i=0;i<12;i++){ float u=(float(i)+jt)/12.; float y=3.+u*u*57.; if(y>far) break; vec3 p=vec3(0.,0.,CH)+rd*y; float dy=(2.*u*57./12.)+.3; float dn=smoothstep(.40,.78,n3(vec3(p.x*.42+T*.10,p.y*.26,p.z*1.5-T*.05))*.65+n3(vec3(p.x*1.2-T*.16,p.y*.6,p.z*3.2))*.35)*exp(-max(p.z-.1,0.)*1.15)*.075;
      vec3 dl=p-vec3(FP,GZ+.6); vec3 lt=vec3(.040,.066,.105)+vec3(1.,.36,.08)*fl*.55/(dot(dl,dl)+.7); float aa=1.-exp(-dn*dy); ad+=tr*aa*lt; tr*=1.-aa; }
    col=col*tr+ad; }
  // ---- api, bara, asap, percik
  vec2 fq=toF(s); vec4 f=flame(fq); col=col*(1.-f.a)+f.rgb; col+=sparks(fq)*(1.-.3*f.a);
  col+=vec3(1.,.20,.03)*fl*.9*exp(-dot(fq*vec2(3.6,9.),fq*vec2(3.6,9.)))*smoothstep(.45,.75,n(fq*22.+T*.5));
  float sm=smoothstep(.45,.85,fbm(vec2(fq.x*1.5-.3*fq.y,fq.y*.9-T*.55)))*exp(-pow((fq.x-.12*fq.y)/(.16+.20*fq.y),2.))*smoothstep(.9,1.7,fq.y)*smoothstep(5.2,2.,fq.y); col=mix(col,vec3(.075,.062,.062)+vec3(.25,.09,.02)*exp(-fq.y*.9),sm*.42);
  // ---- bloom sumber cahaya (sebelum tone mapping)
  float bd=length((s-fuv)*vec2(asp,1.)); col+=vec3(1.,.36,.085)*fl*(.34*exp(-bd*26.)+.085*exp(-bd*8.5)); 
  float td=length((s-proj(vec3(-1.2,11.5,.95)))*vec2(asp,1.)); col+=vec3(1.,.42,.12)*.045*exp(-td*13.);
  // ---- ACES + vinyet + grain
  vec2 v=uv-.5; col*=1.-.75*dot(v,v); col=aces(col*1.28); col=pow(col,vec3(1./2.2)); col+=(h(gl_FragCoord.xy+fract(T)*917.)-.5)*.024; gl_FragColor=vec4(col,1.);}
