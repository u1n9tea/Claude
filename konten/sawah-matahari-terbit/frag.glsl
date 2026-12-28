precision highp float;
uniform vec2 R; uniform float T,D; uniform sampler2D A,Z;
const float HZ=.36,TH=.52,EYE=3.4;
float h(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float h3(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+1.),f.x),f.y);}
float n3(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+1.),f.x),f.y),f.z);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*n(p);p=mat2(1.6,1.2,-1.2,1.6)*p+3.1;a*=.5;}return s;}
vec3 lin(vec3 c){return pow(c,vec3(2.2));}
vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
const vec2 SUNP=vec2(.640,.2495);
vec3 sky(vec2 q,float asp){ float e=clamp((HZ-q.y)*1.04,0.,1.); vec2 sd=(q-SUNP)*vec2(asp,1.); float d=length(sd);
  vec3 c=mix(vec3(1.10,.52,.22),vec3(.52,.44,.52),smoothstep(0.,.20,e)); c=mix(c,vec3(.13,.24,.48),smoothstep(.12,.40,e));
  c+=vec3(1.,.46,.15)*(1.25*exp(-d*11.)+.42*exp(-d*3.6));
  vec2 p=vec2((q.x-.5)*asp,e)/(e*.9+.16); vec2 w=p*vec2(1.5,4.2)+vec2(T*.018,0.); float f=fbm(w+.7*fbm(w*1.7+T*.012)); float f2=fbm(w+vec2(.10*sign(SUNP.x-q.x),.22)+.7*fbm(w*1.7+T*.012));
  float cl=smoothstep(.47,.74,f)*smoothstep(.015,.10,e); float lit=clamp((f-f2)*4.+.45,0.,1.); vec3 cc=mix(vec3(.30,.25,.33),vec3(1.35,.68,.36),lit)*(.72+1.1*exp(-d*4.5)); c=mix(c,cc,cl*.80);
  c+=vec3(9.,5.6,2.6)*smoothstep(.0215,.0185,d)*(1.-.55*cl); return c;}
float birds(vec2 q,float asp){float a=0.;for(int i=0;i<9;i++){float k=float(i);float r=h(vec2(k,2.));vec2 c=vec2(.08+.052*T*(1.+.05*r)+.036*abs(k-3.)*-1.+.02*r,.150+.0085*(k-3.)*(k<3.?-1.:.8)+.004*sin(T*.9+k)-.0035*T);vec2 d=(q-c)*vec2(asp,1.)/(.0052+.0016*r);float fl=sin(T*(8.5+r*2.)+k*2.1);float x=abs(d.x);float y=-(.55*fl)*x+.38*x*x*fl-.10*(1.-x);a=max(a,smoothstep(.17,.07,abs(d.y-y)-.05*(1.-x))*step(x,1.));}return a;}
void main(){
  vec2 uv=vec2(gl_FragCoord.x,R.y-gl_FragCoord.y)/R; float asp=R.x/R.y; float k=T/D; k=k*k*(3.-2.*k)*.4+k*.6;
  vec2 hand=vec2(sin(T*.5)+.5*sin(T*1.1+1.),cos(T*.43)+.5*sin(T*.97))*.0009; vec2 ct=vec2(.56,.40); vec2 s=(uv-ct)/(1.015+.095*k)+ct+hand;
  vec4 z=texture2D(Z,s); float y=z.a>.05?pow(4000.,z.r/z.a):6000.; float px=(s.x-.5)*2.*TH*asp*y;
  // padi dan daun: gelombang angin berjalan di atas lahan
  // masker dihaluskan supaya gerakan tidak pecah di tepi
  vec4 zm=z*2.; for(int i=0;i<12;i++){ float g=float(i)*2.4; zm+=texture2D(Z,s+vec2(cos(g),sin(g)*asp)*(.0012+.00055*float(i))); } zm/=14.; float yf=y; if(zm.a>.6) y=pow(4000.,zm.r/zm.a); px=(s.x-.5)*2.*TH*asp*y;
  vec2 o=vec2(0.); float pl=smoothstep(.10,.65,zm.b), wt=smoothstep(.45,.95,zm.g), ws=z.a>.05?z.g/z.a:0.; float wv=0.;
  if(y<240.){ wv=n(vec2(px*.22-T*.95,y*.13+T*.35))*.7+n(vec2(px*.6-T*1.9,y*.35))*.3; float am=(.018+.085*wv)*sin(T*2.6+px*1.7+y*.8+wv*4.)+.05*(wv-.4); o.x=am/(y*2.*TH*asp); o.y=.25*abs(am)/(y*2.*TH); }
  vec2 sp=s+o*pl; 
  // air: riak menggoyang pantulan
  float spk=0.; if(wt>.01){ vec2 w=vec2(px,y); float e=.05; vec2 q=w*vec2(1.8,1.1); float a0=n(q+vec2(T*.5,-T*.35))*.6+n(q*3.1+vec2(-T*.7,T*.6))*.3; float a1=n(q+vec2(e,0.)+vec2(T*.5,-T*.35))*.6+n((q+vec2(e,0.))*3.1+vec2(-T*.7,T*.6))*.3; float a2=n(q+vec2(0.,e)+vec2(T*.5,-T*.35))*.6+n((q+vec2(0.,e))*3.1+vec2(-T*.7,T*.6))*.3;
    vec2 g=vec2(a1-a0,a2-a0)/e; vec2 r=s+g*vec2(.0022,.0062)*mix(1.,.45,smoothstep(8.,45.,y)); sp=mix(sp,r,wt); spk=smoothstep(.55,1.25,g.y+.4*n(w*21.+T*3.)); }
  vec4 c=texture2D(A,sp); float al=c.a; vec3 col=sky(s,asp); float bd=birds(s,asp);
  if(al>.003){ vec3 f=lin(c.rgb/al)*2.; f*=1.+pl*(wv-.45)*.42*smoothstep(260.,60.,y); float lum=dot(f,vec3(.3,.6,.1)); f+=vec3(1.4,.85,.42)*ws*spk*smoothstep(.10,.9,lum)*.9; 
    f=mix(f,f*vec3(1.05,1.0,.93),.6); col=mix(col,f*1.18,al); }
  y=yf;
  // ---- kabut volumetrik lembah, disinari matahari dari belakang
  vec2 sd=(s-SUNP)*vec2(asp,1.); float mu=exp(-length(sd)*3.0); vec3 rd=vec3((s.x-.5)*2.*TH*asp,1.,(HZ-s.y)*2.*TH); float tr=1.; vec3 ad=vec3(0.); float jt=h(gl_FragCoord.xy+fract(T*7.)*61.), py=9.;
  for(int i=0;i<26;i++){ if(py>=y||py>2900.) break; float y1=min(y,py*1.25); float dy=y1-py; float yy=py+dy*(.35+.3*jt); py=y1; vec3 p=vec3(0.,0.,EYE)+rd*yy; float zb=-.165*min(yy,62.)+15.*smoothstep(72.,190.,yy)*step(yy,250.)+2.; if(yy>250.) zb=6.;
    float sc=yy<250.?2.6:26.; float nn=n3(vec3(p.x*.055+T*.10,p.y*.03,p.z*.20-T*.03)*(yy<250.?1.:.12))*.65+n3(vec3(p.x*.17+T*.2,p.y*.09,p.z*.55)*(yy<250.?1.:.12))*.35;
    float dn=exp(-max(p.z-zb,0.)/sc)*smoothstep(.30,.72,nn)*(yy<250.?.020*smoothstep(16.,70.,yy):.0016)+.00011; float aa=1.-exp(-dn*dy); vec3 lt=mix(vec3(.27,.29,.40),vec3(1.20,.62,.30),clamp(mu*1.45+.05,0.,1.)); ad+=tr*aa*lt; tr*=1.-aa; }
  col=col*tr+ad;
  col=mix(col,vec3(.13,.085,.085),bd*.9*(1.-al));
  // ---- berkas cahaya matahari
  float an=atan(sd.y,sd.x); float ry=n(vec2(an*9.+T*.05,T*.06))*.6+n(vec2(an*23.-T*.07,3.))*.4; col+=vec3(1.,.62,.30)*smoothstep(.42,.85,ry)*exp(-length(sd)*2.6)*smoothstep(.015,.12,length(sd))*.15*(al>.5?smoothstep(12.,70.,y):1.);
  // ---- bloom + silau halus
  float d=length(sd); col+=vec3(1.,.55,.22)*(.50*exp(-d*17.)+.12*exp(-d*3.2));
  vec2 v=uv-.5; col*=1.-.55*dot(v,v); col=aces(col*.58); col=pow(col,vec3(1./2.2)); col=mix(col,col*col*(3.-2.*col),.30); col=mix(vec3(dot(col,vec3(.3,.59,.11))),col,1.10); col+=(h(gl_FragCoord.xy+fract(T)*917.)-.5)*.020; gl_FragColor=vec4(col,1.);}
