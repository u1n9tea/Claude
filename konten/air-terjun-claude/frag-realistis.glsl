precision highp float;
uniform vec2 R; uniform float T,D; uniform sampler2D F,Z,N; uniform float lip[64]; uniform vec2 fl[4]; uniform vec2 tall; uniform float base,lu0,lu1;
float h(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+1.),f.x),f.y);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*n(p);p=mat2(1.6,1.2,-1.2,1.6)*p+3.1;a*=.5;}return s;}
float lipAt(float u){float x=clamp((u-lu0)/(lu1-lu0),0.,1.)*63.;float r=0.;for(int i=0;i<64;i++){r+=lip[i]*max(0.,1.-abs(x-float(i)));}return r;}
float water(float u,float q,float w,float seed){ // q 0 lip..1 base ; time-of-fall advection
  float tf=2.7*sqrt(max(q,0.)+.004), ph=T-tf;
  float a=n(vec2(u*150.+seed,ph*1.3)),b=n(vec2(u*420.+seed*2.,ph*2.6)),c=n(vec2(u*900.,ph*5.));
  float th=n(vec2(u*70.+seed*3.,ph*.35+3.));
  float d=.32*a+.36*b+.18*c+.5*th;
  return smoothstep(mix(.44,.26,q),mix(1.02,1.12,q),d+.10)*smoothstep(0.,.03,q);}
void main(){
  vec2 uv=vec2(gl_FragCoord.x,R.y-gl_FragCoord.y)/R; float k=T/D; k=k*k*(3.-2.*k)*.5+k*.5;
  vec2 hand=vec2(sin(T*.7)+.5*sin(T*1.3+1.),cos(T*.6)+.5*sin(T*1.1))*.0011;
  vec2 c=vec2(.5,.47), f=(uv-c)/(1.035+.055*k)+c+hand*.5, cn=vec2(.5,.80), g=(uv-cn)/(1.03+.12*k)+cn+hand*2.2;
  float asp=R.x/R.y; vec2 p=vec2(f.x*asp,f.y);
  // sky
  vec3 fog=mix(vec3(.80,.845,.845),vec3(.66,.755,.765),smoothstep(.2,.75,f.y));
  vec3 col=mix(vec3(.70,.735,.745),vec3(.86,.875,.86),smoothstep(0.,.32,f.y));
  col+=(fbm(p*vec2(3.,6.)+vec2(T*.012,0.))-.48)*.10;
  // forest
  vec4 t=texture2D(F,f); vec4 z=texture2D(Z,f); float dep=z.a>.01?z.r/z.a*300.:300.;
  vec3 tc=t.a>0.?t.rgb/t.a:vec3(0.); tc=pow(tc,vec3(.92)); tc=mix(tc,tc*tc*(3.-2.*tc),.35);
  float df=1.-exp(-max(dep-122.,0.)/95.);
  float wisp=fbm(vec2(p.x*4.-T*.045,p.y*9.+T*.01)+fbm(p*5.+T*.03));
  df+=(wisp-.45)*.55*smoothstep(.12,.36,f.y);
  df*=.30; tc=tc*1.12; tc=mix(tc,fog,clamp(df,0.02,.9)); // kabut utama sudah dari volume 3D
  col=mix(col,tc,t.a);
  // falls
  float l=lipAt(f.x); vec3 wc=vec3(.93,.965,.965); float W=0.;
  float wob=(n(vec2(f.x*60.,1.))-.5)*.012;
  float q=(f.y-l-wob)/(base-l);
  if(q>0.&&q<1.6){ for(int i=0;i<4;i++){ vec2 b=fl[i]; float e=.004+.004*q; float jag=(n(vec2(q*9.,float(i)*7.))-.5)*.008;
      float m=smoothstep(b.x-e,b.x+e*1.5,f.x+jag)*smoothstep(b.y+e,b.y-e*1.5,f.x+jag);
      if(m>0.){ float wd=water(f.x,q,b.y-b.x,float(i)*17.); float slim=step(b.y-b.x,.05); W=max(W,m*mix(wd,.35+.65*wd,slim));
        col=mix(col,mix(vec3(.30,.36,.35),fog,.45),m*.35*smoothstep(0.,.1,q)); } } }
  float qt=(f.y-tall.y)/(base+.015-tall.y);
  if(qt>0.&&qt<1.5){ float w=.010+.016*sqrt(qt); float x=(f.x-tall.x+.012*qt+(n(vec2(qt*7.-T*.9,2.))-.5)*.008*qt)/w; float m=smoothstep(1.,.35,abs(x)+(n(vec2(f.x*300.,T-2.9*sqrt(qt)))-.5)*.5);
    W=max(W,m*(.55+.45*water(f.x,qt,w,5.))*smoothstep(0.,.02,qt)); }
  col=mix(col,wc*(.93+.07*n(vec2(f.x*300.,T))),W*mix(.88,.6,smoothstep(.45,1.05,(f.y-.41)/(base-.41))));
  // spray + pool mist
  vec2 w2=vec2(fbm(p*4.+vec2(T*.05,T*.09)),fbm(p*4.+vec2(5.2-T*.04,T*.10)));
  float m1=fbm(p*vec2(5.,6.)+w2*1.6+vec2(-T*.05,T*.16)), m2=fbm(p*vec2(11.,12.)+w2*2.+vec2(T*.04,T*.30));
  float hgt=smoothstep(base-.15,base+.03,f.y+(m1-.48)*.20+(m2-.48)*.06);
  float veil=smoothstep(.36,base,f.y)*.62*smoothstep(.28,.70,m1);
  vec3 mc=mix(vec3(.80,.865,.87),vec3(.60,.71,.73),smoothstep(base-.05,.92,f.y))+(m1-.48)*.20+(m2-.48)*.07;
  col=mix(col,mc,clamp(max(hgt,veil),0.,1.));
  // far rain haze
  // foreground
  float sw=smoothstep(.93,.70,g.y)*smoothstep(.22,.55,abs(g.x-.5)+.12);
  float gust=.6+.7*n(vec2(T*.45,3.));
  vec2 o=vec2(sin(T*1.7+g.y*13.+g.x*5.)+.5*sin(T*3.1+g.x*21.),.55*sin(T*2.1+g.x*17.+g.y*6.))*.0036*sw*gust;
  vec4 a=texture2D(N,g+o); vec3 nc=a.rgb; float lum=dot(nc,vec3(.3,.6,.1));
  nc*=mix(1.12,.62,smoothstep(.03,-.03,nc.g-max(nc.r,nc.b)*1.06)*(1.-smoothstep(.20,.42,lum))); nc=nc+a.a*.018*vec3(.7,1.,1.); 
  float near_f=.16*smoothstep(1.,.68,g.y)*(m1+.3); nc=mix(nc,mc*a.a,near_f);
  col=col*(1.-a.a)+nc;
  // rain
  float rn=0.; for(int i=0;i<3;i++){ float s=float(i); vec2 r=uv*vec2(asp,1.)*(1.4+s*.8); r.x+=r.y*.05; float cx=floor(r.x*210.); float sp=2.1+h(vec2(cx,s))*.8; float y=r.y*2.2-T*sp+h(vec2(cx,s+9.))*20.; float on=step(.86,h(vec2(cx,floor(y)+s*31.))); float fy=fract(y); rn+=on*smoothstep(.0,.10,fy)*smoothstep(.17,.10,fy)*smoothstep(.5,.1,abs(fract(r.x*210.)-.5))*(.17-.035*s); }
  col+=rn*vec3(.8,.9,.92)*.42;
  // grade
  col=mix(vec3(dot(col,vec3(.3,.59,.11))),col,1.06); col=mix(col,col*col*(3.-2.*col),.22); col*=vec3(.965,1.,.995);
  vec2 v=uv-.5; col*=1.-.32*dot(v,v)*1.4; col+=(h(gl_FragCoord.xy+fract(T)*917.)-.5)*.022;
  gl_FragColor=vec4(col,1.);}
