import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { Reflector } from 'three/examples/jsm/objects/Reflector.js';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';

const Q = new URLSearchParams(location.search);
const CAPTURE = Q.has('capture');
const SPEED = 40 / 3.6, L = 160, LAMP = 20;
const COLORS = { abu: [0x7f8486, .45], merah: [0x8e0a10, .35], biru: [0x24405f, .55], hitam: [0x08090b, .3], putih: [0xd4d8dc, .05] };

// acak dengan seed tetap: hasilnya selalu sama
let seed = 20270102;
const rnd = () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const rr = (a, b) => a + (b - a) * rnd();

const NOISE = `
float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*vn(p);p=p*2.03+17.1;a*=.5;}return s;}`;
const FOGC = new THREE.Color(0.010, 0.030, 0.040), FOGD = 0.0125;

const canvas = document.getElementById('c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: CAPTURE });
renderer.toneMapping = THREE.NoToneMapping;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;

const scene = new THREE.Scene();
scene.background = FOGC.clone();
scene.fog = new THREE.FogExp2(FOGC, FOGD);
const camera = new THREE.PerspectiveCamera(30, 9 / 16, .1, 400);
const world = new THREE.Group(); scene.add(world);
let berkas;
const time = { value: 0 }, dist = { value: 0 }, moving = { value: 1 }, modif = { value: 0 };

/* langit biru kehijauan dengan bintang */
const sky = new THREE.Mesh(new THREE.SphereGeometry(300, 32, 20), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: { fogC: { value: FOGC } },
  vertexShader: `varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
  fragmentShader: NOISE + `varying vec3 d;uniform vec3 fogC;void main(){vec3 n=normalize(d);float h=max(n.y,0.);vec3 c=mix(fogC*2.6,vec3(.004,.022,.036),smoothstep(0.,.55,h));c+=vec3(.008,.020,.024)*fbm(vec2(atan(n.x,n.z)*3.,h*9.));
    vec2 g=vec2(atan(n.x,n.z)*70.,n.y*90.),i=floor(g);float s=step(.965,h21(i))*smoothstep(.16,.02,length(fract(g)-.5-.5*(vec2(h21(i+3.),h21(i+7.))-.5)));c+=s*.55*smoothstep(.05,.3,h);gl_FragColor=vec4(c,1.);}` }));
sky.frustumCulled = false; scene.add(sky);

/* ---------- environment map kota malam ---------- */
{
  const e = new THREE.Scene(); e.background = new THREE.Color(.006, .011, .018);
  const box = (x, y, z, w, h, d, c, k) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(k) })); m.position.set(x, y, z); e.add(m); };
  for (let i = -3; i <= 3; i++) for (const s of [-1, 1]) box(s * 4.2, 6.5, i * 7, 1.6, .15, .7, 0xffb469, 26);
  for (let i = 0; i < 90; i++) { const s = rnd() < .5 ? -1 : 1; box(s * 11, rr(1, 12), rr(-26, 26), .2, rr(.5, 1.1), rr(.5, 1.6), rnd() < .7 ? 0xffc27a : 0x8fc8ff, rr(.5, 2.6)); }
  for (let i = 0; i < 9; i++) { const s = i % 2 ? -1 : 1; box(s * 10.5, rr(1.8, 3.4), -24 + i * 6, .2, .6, 3.4, [0x2fd6ff, 0xff5a8a, 0xffd28a][i % 3], 4); }
  box(0, -1, 0, 60, .1, 60, 0x0b0f14, 1);
  const p = new THREE.PMREMGenerator(renderer);
  scene.environment = p.fromScene(e, .012).texture; scene.environmentIntensity = .95;
}

/* ---------- 1. procedural instancing: gedung, pohon, lampu ---------- */
const copies = [-1, 0, 1];
function instanced(geo, mat, list, parent = world) {
  const m = new THREE.InstancedMesh(geo, mat, list.length * copies.length), o = new THREE.Object3D(); let i = 0;
  for (const k of copies) for (const q of list) {
    o.position.set(q.x, q.y, q.z + k * L); o.rotation.set(q.rx || 0, q.ry || 0, q.rz || 0); o.scale.set(q.sx, q.sy, q.sz); o.updateMatrix(); m.setMatrixAt(i++, o.matrix);
  }
  m.frustumCulled = false; parent.add(m); return m;
}
{
  const b = [], seeds = [];
  for (const s of [-1, 1]) for (const row of [0, 1]) {
    let z = 0;
    while (z < L - 5) {
      const w = Math.min(rr(8, 15), L - z), d = rr(9, 13), h = row ? rr(34, 70) : rr(9, 30);
      if (rnd() < .22) { z += w; continue; }
      b.push({ x: s * (14 + d / 2 + row * 17), y: h / 2, z: z + w / 2, sx: d, sy: h, sz: w - rr(.2, 1.4) }); seeds.push(rnd()); z += w;
    }
  }
  const geo = new THREE.BoxGeometry(1, 1, 1);
  const all = []; for (const _ of copies) all.push(...seeds);
  geo.setAttribute('aSeed', new THREE.InstancedBufferAttribute(new Float32Array(all), 1));
  const mat = new THREE.ShaderMaterial({
    uniforms: { fogC: { value: FOGC }, fogD: { value: FOGD } },
    vertexShader: `attribute float aSeed;varying float vS;varying vec3 vP,vN,vW,vSc;void main(){vS=aSeed;vSc=vec3(length(instanceMatrix[0].xyz),length(instanceMatrix[1].xyz),length(instanceMatrix[2].xyz));
      vP=(position+.5)*vSc;vN=normal;vec4 w=modelMatrix*instanceMatrix*vec4(position,1.);vW=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}`,
    fragmentShader: NOISE + `uniform vec3 fogC;uniform float fogD;varying float vS;varying vec3 vP,vN,vW,vSc;
      void main(){float u=abs(vN.x)>.5?vP.z:vP.x;float y=vP.y;vec3 wall=mix(vec3(.030,.032,.036),vec3(.055,.045,.036),vS)*(.75+.5*fbm(vec2(u,y)*.6+vS*40.));
        float lampGlow=exp(-abs(y-4.5)*.28);vec3 c=wall*(.35+2.2*lampGlow*vec3(1.,.72,.45));
        if(abs(vN.y)<.5&&y>4.4){vec2 cs=vec2(mix(1.05,1.7,fract(vS*7.)),mix(1.7,2.2,fract(vS*13.)));vec2 g=vec2(u,y-4.4)/cs;vec2 id=floor(g),f=fract(g);vec2 aa=fwidth(g)*.9+.005;
          vec2 lo=vec2(.17,.25),hi=vec2(.83,.82);vec2 ms=smoothstep(lo-aa,lo+aa,f)*(1.-smoothstep(hi-aa,hi+aa,f));float m=ms.x*ms.y;
          float r=h21(id+floor(vS*900.));float on=step(mix(.48,.74,fract(vS*31.)),r);float br=.35+1.5*h21(id*1.7+3.+vS);
          vec3 wc=mix(vec3(1.,.47,.14),vec3(.34,.62,1.),step(.78,h21(id+9.1+vS*3.)));
          float cur=.55+.45*smoothstep(.0,.5,abs(f.x-.5)*2.*h21(id+4.));
          vec3 win=mix(vec3(.012,.018,.026),wc*br*cur*.95,on);c=mix(c,win,m);}
        if(abs(vN.y)<.5&&y<4.2){float n=floor(u/4.2);float r=h21(vec2(n,floor(vS*700.)));float f=fract(u/4.2);float op=step(.42,r);
          float fr=smoothstep(.05,.07,f)*(1.-smoothstep(.93,.95,f));
          vec3 tone=r>.86?vec3(.12,.62,.9):r>.74?vec3(.95,.14,.26):vec3(1.,.50,.18);
          float glass=fr*step(.35,y)*step(y,2.75);float sign=fr*step(3.05,y)*step(y,3.75);
          float stuff=.45+.55*vn(vec2(u*3.,y*2.5)+vS*50.);
          c=mix(c,mix(vec3(.02),tone*.6*stuff*(.5+.5*step(.06,fract(u/1.4))),op),glass);c=mix(c,mix(vec3(.03),tone*(.9+.7*step(.5,vn(vec2(u*5.,y*4.+r*90.)))),op),sign*.9);}
        float d=length(vW-cameraPosition);float k=1.-exp(-d*d*fogD*fogD);c=mix(c,fogC*(1.+1.6*exp(-vW.y*.10)),k);gl_FragColor=vec4(c,1.);}`
  });
  instanced(geo, mat, b);
  const st = new THREE.MeshStandardMaterial({ color: 0x3a3d40, roughness: .8 });
  for (const s of [-1, 1]) { const m = new THREE.Mesh(new THREE.BoxGeometry(9.5, .16, L * 3), st); m.position.set(s * 9.35, .08, 0); scene.add(m); }
  const curb = []; for (const s of [-1, 1]) for (let z = 0; z < L; z += 2) curb.push({ x: s * 4.65, y: .09, z: z + 1, sx: .28, sy: .2, sz: 1.94, k: (z / 2) % 2 });
  const cm = instanced(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshStandardMaterial({ roughness: .7 }), curb);
  const a = new THREE.Color(0x15171a), w = new THREE.Color(0x9a9a94); for (let i = 0; i < cm.count; i++) cm.setColorAt(i, curb[i % curb.length].k ? w : a);
}
{
  const t = [], f = [], clump = [], hedge = [];
  for (const s of [-1, 1]) for (let z = 0; z < L; z += .8) hedge.push({ x: s * rr(9.3, 9.7), y: .5, z, sx: rr(.5, .7), sy: rr(.42, .62), sz: rr(.55, .75), ry: rr(0, 6) });
  for (const s of [-1, 1]) for (let z = 5; z < L; z += LAMP / 2) {
    if (Math.abs((z % LAMP) - 0) < 2) continue;
    const x = s * rr(7.2, 7.9), h = rr(2.6, 3.6), zz = z + rr(-1, 1); t.push({ x, y: h / 2, z: zz, sx: .11, sy: h, sz: .11 });
    for (let i = 0; i < 9; i++) { const a = i * 2.4, q = i ? .85 : 0, k = rr(.62, .95); clump.push({ x: x + Math.cos(a) * q, y: h + .6 + rr(-.3, .6), z: zz + Math.sin(a) * q, sx: k, sy: k * .72, sz: k, ry: rr(0, 6), rx: rr(-.3, .3) }); }
    for (let i = 0; i < 170; i++) { const th = rr(0, 6.283), ph = Math.acos(rr(-1, 1)), R = rr(1.25, 1.6), l = rr(.05, .1); f.push({ x: x + R * Math.sin(ph) * Math.cos(th), y: h + .7 + R * .66 * Math.cos(ph), z: zz + R * Math.sin(ph) * Math.sin(th), sx: l, sy: l * .3, sz: l * 1.5, rx: rr(-1, 1), ry: rr(0, 6), rz: rr(-1, 1) }); }
  }
  instanced(new THREE.CylinderGeometry(.7, 1, 1, 8), new THREE.MeshStandardMaterial({ color: 0x1d1712, roughness: 1 }), t);
  const g = new THREE.OctahedronGeometry(1);
  instanced(g, new THREE.MeshStandardMaterial({ color: 0x3f7a2e, roughness: .7, flatShading: true }), f);
  const ig = new THREE.IcosahedronGeometry(1, 2), ip = ig.attributes.position, v = new THREE.Vector3();
  for (let i = 0; i < ip.count; i++) { v.fromBufferAttribute(ip, i); v.multiplyScalar(1 + .16 * Math.sin(v.x * 9 + v.y * 5) * Math.sin(v.y * 11 + 1.3)); ip.setXYZ(i, v.x, v.y, v.z); }
  const gm = new THREE.MeshStandardMaterial({ color: 0x2f6a24, roughness: .85, flatShading: true }); instanced(ig, gm, clump); instanced(ig, gm, hedge);
}
const lampMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(1, .66, .34).multiplyScalar(9), fog: false });
{
  const pole = [], arm = [], head = [], cone = [];
  for (const s of [-1, 1]) for (let z = 0; z < L; z += LAMP) {
    pole.push({ x: s * 5.3, y: 3.5, z, sx: .07, sy: 7, sz: .07 }); arm.push({ x: s * 4.55, y: 6.95, z, sx: 1.6, sy: .06, sz: .06 });
    head.push({ x: s * 3.9, y: 6.88, z, sx: .62, sy: .05, sz: .2 }); cone.push({ x: s * 3.8, y: 3.44, z, sx: 1, sy: 1, sz: 1 });
  }
  const pm = new THREE.MeshStandardMaterial({ color: 0x24282c, metalness: .7, roughness: .5 });
  instanced(new THREE.CylinderGeometry(.7, 1, 1, 10), pm, pole); instanced(new THREE.BoxGeometry(1, 1, 1), pm, arm); instanced(new THREE.BoxGeometry(1, 1, 1), lampMat, head);
  /* 11. volumetric fog: berkas lampu jalan */
  const cg = new THREE.CylinderGeometry(.16, 2.7, 6.86, 36, 1, true);
  const vm = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, uniforms: { t: time },
    vertexShader: `varying vec3 vN,vV,vW;varying float vH;void main(){vH=position.y/6.86+.5;vec4 w=modelMatrix*instanceMatrix*vec4(position,1.);vW=w.xyz;vN=normalize(mat3(modelMatrix)*normal);vV=normalize(cameraPosition-w.xyz);gl_Position=projectionMatrix*viewMatrix*w;}`,
    fragmentShader: NOISE + `varying vec3 vN,vV,vW;varying float vH;uniform float t;void main(){float e=pow(abs(dot(normalize(vN),normalize(vV))),2.2);float n=.55+.9*fbm(vW.xy*.7+vec2(vW.z*.5+t*.12,-t*.05));
      float d=length(vW-cameraPosition);gl_FragColor=vec4(vec3(1.,.66,.36)*e*n*pow(vH,2.)*.20*exp(-d*.018)*smoothstep(1.5,5.,d),1.);}`
  });
  berkas = instanced(cg, vm, cone); berkas.renderOrder = 5;
}

/* ---------- 3. jalan basah dengan planar reflection ---------- */
const COL = { value: new THREE.Color(.07, .48, 1.15) };
const under = { value: 0 };
const road = new Reflector(new THREE.PlaneGeometry(9.1, L * 2), {
  textureWidth: CAPTURE ? 720 : 768, textureHeight: CAPTURE ? 1280 : 1365, clipBias: .002, multisample: CAPTURE ? 0 : 2,
  shader: {
    name: 'WetRoad', uniforms: { color: { value: null }, tDiffuse: { value: null }, textureMatrix: { value: null } },
    vertexShader: `uniform mat4 textureMatrix;varying vec4 vUvP;varying vec3 vW;void main(){vUvP=textureMatrix*vec4(position,1.);vec4 w=modelMatrix*vec4(position,1.);vW=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}`,
    fragmentShader: NOISE + `uniform sampler2D tDiffuse;uniform float dist,t,under;uniform vec3 fogC,glow;uniform float fogD;varying vec4 vUvP;varying vec3 vW;
      float ht(vec2 p){return vn(p*58.)*.6+vn(p*120.)*.4;}
      void main(){vec2 p=vec2(vW.x,vW.z-dist);vec3 V=cameraPosition-vW;float d=length(V);V/=d;
        float pud=smoothstep(.50,.62,fbm(p*vec2(.55,.28)+3.)+.10*smoothstep(1.1,.2,abs(abs(p.x)-2.3)));
        float fine=exp(-d*.14);float h=ht(p);vec2 g=vec2(ht(p+vec2(.006,0.))-h,ht(p+vec2(0.,.006))-h)*fine*(1.-pud);
        float tex=mix(.5,h,fine);
        vec3 alb=vec3(.030,.032,.036)*(.55+.9*tex)*(.7+.6*fbm(p*1.7));
        float ln=smoothstep(.07,.055,abs(abs(p.x)-4.1));float das=smoothstep(.075,.06,abs(abs(p.x)-1.75))*step(fract(p.y/6.),.5);
        float wear=smoothstep(.25,.6,fbm(p*6.));alb=mix(alb,vec3(.42,.41,.37),max(ln,das)*wear*.8);alb*=mix(1.,.45,pud);
        // cahaya lampu jalan
        vec3 li=vec3(.05,.07,.09);for(int i=-3;i<=3;i++){float z=(floor(p.y/${LAMP}.)+float(i)+.5)*${LAMP}.-${LAMP / 2}.;for(int s=0;s<2;s++){vec3 lp=vec3(s==0?3.9:-3.9,6.8,z);vec3 q=lp-vec3(p.x,0.,p.y);float r2=dot(q,q);li+=vec3(1.,.66,.36)*62.*pow(q.y/sqrt(r2),3.)/r2;}}
        // lampu depan (motor menghadap -z), lampu belakang, lampu kolong
        float hz=-vW.z-.75;li+=vec3(.86,.93,1.)*5.*smoothstep(.0,2.2,hz)*exp(-max(hz,0.)*.20)*exp(-pow(vW.x/(.35+max(hz,0.)*.22),2.));
        float rz=vW.z-.8;li+=vec3(1.,.05,.03)*1.1*exp(-vW.x*vW.x*2.2)*smoothstep(0.,.5,rz)*exp(-max(rz,0.)*1.3);
        vec2 b=vec2(vW.x,max(abs(vW.z)-.45,0.));float ug=exp(-dot(b,b)*5.5);li+=glow*6.5*ug*under;
        // AO kontak ban dan bodi
        float ao=1.-.55*exp(-vW.x*vW.x*16.)*smoothstep(1.05,.5,abs(vW.z));for(int i=0;i<2;i++){vec2 q=vec2(vW.x,vW.z-(i==0?-.667:.673));ao*=1.-.93*exp(-(q.x*q.x*190.+q.y*q.y*42.));}
        vec3 c=alb*li*ao;
        // pantulan: buram dan memanjang ke bawah, jelas di genangan
        vec2 uv=vUvP.xy/vUvP.w+g*.16+ (vec2(vn(p*9.+t*.7),vn(p*9.+40.-t*.6))-.5)*.004*pud;
        float rough=mix(1.,.10,pud);float fl=smoothstep(0.,5.,d);vec3 rf=vec3(0.);float ws=0.;float j=h21(gl_FragCoord.xy+t)-.5;
        for(int i=-7;i<=7;i++){float k=(float(i)+j)/7.;float w=exp(-k*k*2.6);vec2 o=vec2((h21(vec2(float(i),3.)+gl_FragCoord.yx)-.5)*.014*rough,k*.085*rough);rf+=min(texture2D(tDiffuse,uv+o).rgb,vec3(4.))*w;ws+=w;}rf/=ws;
        float F=.045+.955*pow(1.-clamp(V.y,0.,1.),4.2);float am=mix(.55+.35*tex*fine,1.,pud);
        c+=rf*clamp(F*1.35+.06,0.,1.)*am*mix(.72,1.,pud);
        float k=1.-exp(-d*d*fogD*fogD);c=mix(c,fogC*2.,k);gl_FragColor=vec4(c,1.);}`
  }
});
Object.assign(road.material.uniforms, { dist, t: time, under, glow: COL, fogC: { value: FOGC }, fogD: { value: FOGD } });
road.rotation.x = -Math.PI / 2; scene.add(road);

/* ---------- cahaya ---------- */
const key = new THREE.SpotLight(0xffd9b0, 130, 30, .42, .9, 2); key.position.set(3.6, 6.2, -4.2); key.target.position.set(0, .5, 0); key.castShadow = true;
key.shadow.mapSize.set(2048, 2048); key.shadow.camera.near = 3; key.shadow.camera.far = 14; key.shadow.bias = -.0004; key.shadow.normalBias = .012; key.shadow.radius = 5; scene.add(key, key.target);
const rim = new THREE.SpotLight(0x6fb6ff, 70, 30, .5, 1, 2); rim.position.set(-4.5, 3.6, 4.5); rim.target.position.set(0, .6, 0); scene.add(rim, rim.target);
const lampL = []; for (let i = 0; i < 4; i++) { const l = new THREE.PointLight(0xffb066, 42, 17, 2); scene.add(l); lampL.push(l); }
const ug = new THREE.PointLight(0x1f8cff, 1.3, 2.4, 2); ug.position.set(0, .13, 0); ug.visible = false; scene.add(ug);
scene.add(new THREE.HemisphereLight(0x33506b, 0x0a0806, .5));

/* ---------- motor ---------- */
const bike = new THREE.Group(); scene.add(bike); const wheels = []; let paint; const mats = {};
function bumpTex(size, fn, rep) { const c = document.createElement('canvas'); c.width = c.height = size; fn(c.getContext('2d'), size); const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(...rep); t.anisotropy = 8; return t; }
function planarUV(geo, f) { geo = geo.index ? geo.toNonIndexed() : geo; const p = geo.attributes.position, uv = new Float32Array(p.count * 2); for (let i = 0; i < p.count; i += 3) f(p, i, uv); geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); return geo; }
let laju = () => {}; const kmh = { value: 40 }, runduk = { value: 0 }, orang = new THREE.Group(), kepala = [];
/* laju video: 40 km/jam, gas dibuka di detik 2,4, 110 km/jam di detik 5,2; pengendara merunduk sesudahnya */
const halus = x => { x = THREE.MathUtils.clamp(x, 0, 1); return x * x * (3 - 2 * x); };
const vVideo = t => 40 + 70 * halus((t - 2.4) / 2.8), rundukVideo = t => halus((t - 5.9) / 1.3);
const jarak = [0]; for (let i = 0; i < 480 * 13; i++) jarak.push(jarak[i] + vVideo((i + .5) / 480) / 3.6 / 480);
const sVideo = t => { const i = Math.max(t, 0) * 480, k = Math.floor(i); return jarak[k] + (jarak[k + 1] - jarak[k]) * (i - k); };
/* pengendara stik: sendi dihitung tiap frame (inverse kinematics), helm full face dari helm.glb. Koordinat: x kanan, y atas, z belakang */
const stik = new THREE.MeshPhysicalMaterial({ color: 0xe9ecef, roughness: .38, clearcoat: .5, clearcoatRoughness: .2, emissive: 0xffffff, emissiveIntensity: .035 });
const tabung = new THREE.CylinderGeometry(1, 1, 1, 24, 1, true), bola = new THREE.SphereGeometry(1, 28, 18), V3 = (x, y, z) => new THREE.Vector3(x, y, z), helmG = new THREE.Group(); orang.add(helmG);
const bagian = []; function ruas() { const g = new THREE.Group(), c = new THREE.Mesh(tabung, stik), a = new THREE.Mesh(bola, stik), b = new THREE.Mesh(bola, stik); g.add(c, a, b); for (const m of [c, a, b]) m.castShadow = m.receiveShadow = true; orang.add(g); bagian.push(g);
  const Y = V3(0, 1, 0), d = V3(); return (p, q, r) => { d.subVectors(q, p); const L = d.length(); c.position.addVectors(p, q).multiplyScalar(.5); c.scale.set(r, L, r); c.quaternion.setFromUnitVectors(Y, d.divideScalar(L)); a.position.copy(p); b.position.copy(q); a.scale.setScalar(r); b.scale.setScalar(r); }; }
const tulang = Array.from({ length: 11 }, ruas), anggota = [0, 1].map(() => Array.from({ length: 6 }, ruas));
function sendi(a, b, l1, l2, arah) { const d = b.clone().sub(a), D = Math.min(d.length(), l1 + l2 - .004); d.normalize(); const x = (l1 * l1 - l2 * l2 + D * D) / (2 * D), h = Math.sqrt(Math.max(l1 * l1 - x * x, 0)), q = arah.clone().addScaledVector(d, -arah.dot(d)).normalize(); return a.clone().addScaledVector(d, x).addScaledVector(q, h); }
function gerakOrang(k, t) {   // k: 0 tegak, 1 merunduk
  const L = THREE.MathUtils.lerp, j = kmh.value / 110, e = .0022 * j, gy = e * Math.sin(t * 23), pin = V3(0, .785, .275 + .045 * k), leher = V3(0, L(1.375, 1.100, k) + gy, L(.165, -.050, k)), lengkung = V3(0, L(1.08, 1.17, k), L(.275, .250, k));
  const P = s => pin.clone().multiplyScalar((1 - s) ** 2).addScaledVector(lengkung, 2 * s * (1 - s)).addScaledVector(leher, s * s); for (let i = 0; i < 10; i++) tulang[i](P(i / 10), P((i + 1) / 10), .030);
  const bahu = P(.86); [1, -1].forEach((s, i) => { const A = anggota[i], m = v => V3(v.x * s, v.y, v.z), tg = V3(.336, 1.036, -.148), siku = sendi(bahu, tg, .31, .30, V3(.9, L(-.55, -.05, k), .45)), kaki = V3(.236, .315, -.070), lutut = sendi(pin, kaki, .43, .42, V3(.45, .35, -.9));
    A[0](bahu, m(siku), .0235); A[1](m(siku), m(tg), .0235); A[2](m(V3(.305, 1.036, -.134)), m(V3(.368, 1.035, -.163)), .0335); A[3](pin, m(lutut), .0265); A[4](m(lutut), m(kaki), .0265); A[5](m(V3(.236, .272, -.045)), m(V3(.232, .268, -.215)), .0300); });
  helmG.position.set(0, leher.y + L(.185, .160, k), leher.z + L(-.055, -.110, k)); helmG.rotation.set(L(0, -.10, k) + e * 3 * Math.sin(t * 19), .012 * Math.sin(t * 1.3), .010 * Math.sin(t * 1.9));
  tulang[10](leher, helmG.position.clone().add(V3(0, -.045, .025)), .030);
}
const pengendara = new GLTFLoader().loadAsync('./helm.glb').then(g => {
  const nama = document.createElement('canvas'); nama.width = 768; nama.height = 256; const x = nama.getContext('2d'); x.fillStyle = '#0a0a0c'; x.font = '900 italic 220px "Arial Black", "Inter", system-ui, sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('RIZAL', 384, 138, 730);
  const tn = new THREE.CanvasTexture(nama); tn.colorSpace = THREE.SRGBColorSpace; tn.anisotropy = 8; tn.flipY = false; const P = o => new THREE.MeshPhysicalMaterial({ side: THREE.DoubleSide, ...o });
  const R = { R_Helm: P({ vertexColors: true, roughness: .22, clearcoat: 1, clearcoatRoughness: .03 }), R_HelmHitam: P({ vertexColors: true, roughness: .3 }), R_Visor: P({ color: 0x040608, roughness: .05, clearcoat: 1, clearcoatRoughness: .02 }), R_Nama: P({ map: tn, transparent: true, roughness: .4, polygonOffset: true, polygonOffsetFactor: -2 }) };
  g.scene.traverse(o => { if (!o.isMesh) return; const n = o.material.name; o.material = R[n]; o.castShadow = n !== 'R_Nama'; o.receiveShadow = true; }); helmG.add(g.scene); kepala.push(helmG);
});
const ready = new GLTFLoader().loadAsync('./motor-neo.glb', e => { const m = document.getElementById('muat'); if (m) m.textContent = `Memuat motor, ${(e.loaded / 1048576).toFixed(1)} MB`; })
  .catch(async () => { const b = atob((await import('./motor-neo.js')).default); return new GLTFLoader().parseAsync(Uint8Array.from(b, c => c.charCodeAt(0)).buffer, ''); })
  .then(async g => {
  const phys = (o) => new THREE.MeshPhysicalMaterial({ side: THREE.DoubleSide, ...o });
  const layar = (() => { const c = document.createElement('canvas'); c.width = 1024; c.height = 566; const x = c.getContext('2d');
    x.fillStyle = '#0a1fd0'; x.fillRect(0, 0, 1024, 566); x.fillStyle = x.strokeStyle = '#e8f0ff';
    const seg = (X, Y, w, h, t, d) => { const S = { a: [0, 0, 1, 0], b: [1, 0, 1, .5], c: [1, .5, 1, 1], d: [0, 1, 1, 1], e: [0, .5, 0, 1], f: [0, 0, 0, .5], g: [0, .5, 1, .5] }, D = { 0: 'abcdef', 1: 'bc', 2: 'abged', 3: 'abgcd', 4: 'fgbc', 5: 'afgcd', 6: 'afgedc', 7: 'abc', 8: 'abcdefg', 9: 'abcdfg' };
      x.lineWidth = t; x.lineCap = 'butt'; for (const k of D[d]) { const [a, b, e, f] = S[k], dx = Math.sign(e - a) * t * .6, dy = Math.sign(f - b) * t * .12; x.beginPath(); x.moveTo(X + a * w + dx, Y + b * h + dy); x.lineTo(X + e * w - dx, Y + f * h - dy); x.stroke(); } };
    seg(425, 32, 34, 58, 10, 5); x.fillRect(478, 48, 9, 9); x.fillRect(478, 72, 9, 9); seg(505, 32, 34, 58, 10, 3); seg(560, 32, 34, 58, 10, 5);
    seg(700, 430, 40, 62, 12, 0);
    const T = (s, X, Y, z) => { x.font = `600 ${z}px system-ui, sans-serif`; x.fillText(s, X, Y); };
    T('km/h', 735, 345, 42); T('km', 758, 494, 38); T('ODO', 180, 450, 40); T('F', 128, 150, 40); T('E', 128, 430, 40); T('km/L', 620, 545, 34); T('F/ECO', 250, 545, 36);
    x.strokeRect(0, 0, 0, 0); x.lineWidth = 5; x.strokeRect(790, 225, 150, 56); T('F/ECO', 806, 267, 40);
    x.lineWidth = 9; x.beginPath(); x.moveTo(110, 82); x.lineTo(180, 122); x.lineTo(850, 122); x.lineTo(920, 82); x.moveTo(110, 440); x.lineTo(180, 392); x.lineTo(850, 392); x.lineTo(920, 440); x.stroke();
    for (let i = 0; i < 6; i++) { x.globalAlpha = i < 1 ? .35 : 1; x.fillRect(40, 92 + i * 64, 62, 54); } x.globalAlpha = 1; x.beginPath(); x.moveTo(985, 70); x.lineTo(945, 100); x.lineTo(945, 430); x.lineTo(985, 480); x.stroke();
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
    let kini = -1; laju = v => { v = Math.round(v); if (v === kini) return; kini = v; x.fillStyle = '#0a1fd0'; x.fillRect(325, 132, 380, 240); x.fillStyle = x.strokeStyle = '#e8f0ff';
      if (v > 99) seg(220, 155, 120, 190, 32, 1); if (v > 9) seg(390, 155, 120, 190, 32, (v / 10 | 0) % 10); seg(560, 155, 120, 190, 32, v % 10); t.needsUpdate = true; }; laju(40); return t; })();
  const flake = bumpTex(256, (x, n) => { const d = x.createImageData(n, n); for (let i = 0; i < d.data.length; i += 4) { const v = 120 + rnd() * 30; d.data[i] = d.data[i + 1] = d.data[i + 2] = v; d.data[i + 3] = 255; } x.putImageData(d, 0, 0); }, [14, 14]);
  const leather = bumpTex(256, (x, n) => { x.fillStyle = '#888'; x.fillRect(0, 0, n, n); for (let i = 0; i < 1700; i++) { const v = 70 + rnd() * 120 | 0; x.fillStyle = `rgb(${v},${v},${v})`; x.beginPath(); x.arc(rnd() * n, rnd() * n, 1.5 + rnd() * 3, 0, 7); x.fill(); } }, [5, 5]);
  const tread = bumpTex(512, (x, n) => { x.fillStyle = '#fff'; x.fillRect(0, 0, n, n); x.strokeStyle = '#000'; x.lineCap = 'round';
    for (const s of [0, 1]) for (let k = -1; k < 3; k++) { x.lineWidth = 15; x.beginPath(); const X = a => s ? n - a : a, y = k * n / 2 + s * n / 4; x.moveTo(X(n * .30), y); x.quadraticCurveTo(X(n * .40), y + n * .16, X(n * .475), y + n * .36); x.stroke(); x.lineWidth = 10; x.beginPath(); x.moveTo(X(n * .25), y + n * .25); x.lineTo(X(n * .36), y + n * .38); x.stroke(); } }, [1, 1]);
  paint = phys({ color: COLORS.putih[0], metalness: COLORS.putih[1], roughness: .34, clearcoat: 1, clearcoatRoughness: .035, roughnessMap: flake });
  Object.assign(mats, {
    Paint: paint, Panel: phys({ color: 0x24272b, metalness: .5, roughness: .38, clearcoat: .25, clearcoatRoughness: .3 }),
    Seat: phys({ color: 0x0c0c0e, roughness: .62, bumpMap: leather, bumpScale: .25, sheen: .25, sheenRoughness: .6, sheenColor: new THREE.Color(.3, .32, .35) }),
    BlackPlastic: phys({ color: 0x0b0c0e, roughness: .52, bumpMap: leather, bumpScale: .25 }), GlossBlack: phys({ color: 0x040506, roughness: .14, clearcoat: 1, clearcoatRoughness: .04 }),
    Tire: phys({ color: 0x0c0c0d, roughness: .78, bumpMap: tread, bumpScale: 5 }), Wheel: phys({ color: 0x0f1012, metalness: .7, roughness: .33, clearcoat: .5 }),
    Metal: phys({ color: 0x9a9fa6, metalness: 1, roughness: .27 }), DarkMetal: phys({ color: 0x26282c, metalness: .9, roughness: .4 }), Exhaust: phys({ color: 0x1a1b1e, metalness: .8, roughness: .36, clearcoat: .2 }),
    Visor: phys({ color: 0x05070a, roughness: .04, clearcoat: 1, transparent: true, opacity: .58, side: THREE.DoubleSide, depthWrite: false }),
    Emblem: phys({ color: 0xdfe3e8, metalness: 1, roughness: .2 }), Mirror: phys({ color: 0xffffff, metalness: 1, roughness: .03 }),
    SatinBlack: phys({ color: 0x141518, roughness: .40, clearcoat: .2, clearcoatRoughness: .35 }), Lens: phys({ color: 0x050607, roughness: .08, clearcoat: 1, clearcoatRoughness: .02 }), Gold: phys({ color: 0x9a5c30, metalness: .9, roughness: .34 }),
    Silver: phys({ color: 0x6f7276, metalness: .7, roughness: .38, clearcoat: .2 }), Stitch: phys({ color: 0x77787a, roughness: .8 }), EmblemDark: phys({ color: 0x08080a, roughness: .35 }), Headlamp: phys({ color: 0x70757c, metalness: .9, roughness: .2, clearcoat: 1 }),
    Glass: phys({ color: 0xbfd0dc, roughness: .03, clearcoat: 1, transparent: true, opacity: .07, depthWrite: false }), Smoke: phys({ color: 0x080304, roughness: .05, clearcoat: 1, transparent: true, opacity: .3, depthWrite: false }),
    LCD: new THREE.MeshBasicMaterial({ map: layar, color: new THREE.Color(1.1, 1.1, 1.1) }), Arrow: phys({ color: 0x17251c, roughness: .3 }), TellR: phys({ color: 0x200605, roughness: .3 }), TellO: phys({ color: 0x201004, roughness: .3 }), TellB: new THREE.MeshBasicMaterial({ color: new THREE.Color(.1, .35, 1.6) }), TellG: phys({ color: 0x06180b, roughness: .3 }),
    Reflector2: new THREE.MeshBasicMaterial({ color: new THREE.Color(.88, .95, 1).multiplyScalar(2.6) }),
    DRL: new THREE.MeshBasicMaterial({ color: new THREE.Color(.82, .92, 1).multiplyScalar(2) }),
    TailLight: new THREE.MeshBasicMaterial({ color: new THREE.Color(1, 0, .005).multiplyScalar(1.5) }), Dash: new THREE.MeshBasicMaterial({ color: new THREE.Color(.2, .55, 1).multiplyScalar(1.1) }),
    Amber: phys({ color: 0xd06a08, roughness: .12, clearcoat: 1, emissive: 0x401800 }), Reflector: phys({ color: 0x9a0505, roughness: .15, clearcoat: 1 })
  });
  // fresnel rim light tipis di cat
  paint.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', 'float fr=pow(1.-saturate(dot(normal,normalize(vViewPosition))),4.);outgoingLight+=vec3(.10,.17,.24)*fr;\n#include <opaque_fragment>'); };
  // gaya modif: knalpot dengan warna bekas panas (procedural texture) dan grafis biru di panel samping
  const patch = (m, color, extra = '') => { m.customProgramCacheKey = () => color; m.onBeforeCompile = s => { s.uniforms.modif = modif;
    s.vertexShader = 'varying vec3 vL;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvL=position;');
    s.fragmentShader = 'varying vec3 vL;uniform float modif;\n' + NOISE + '\n' + s.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\n' + color).replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n' + extra); }; };
  patch(mats.Exhaust, `float q=vL.z+.035*(fbm(vec2(vL.x*30.,vL.y*30.+vL.z*8.))-.5);vec3 ht=vec3(.50,.51,.52);
    ht=mix(ht,vec3(.62,.44,.20),smoothstep(.50,.58,q));ht=mix(ht,vec3(.34,.15,.42),smoothstep(.60,.67,q));ht=mix(ht,vec3(.03,.16,.58),smoothstep(.69,.76,q));
    ht*=.86+.28*vn(vec2(vL.x*900.+vL.y*500.,vL.z*14.));diffuseColor.rgb=mix(diffuseColor.rgb,ht,modif);`);
  const gfx = `vec2 k=vec2(vL.z,vL.y);float w1=fwidth(k.x+k.y)+1e-5;float fz=smoothstep(-.085,-.10,k.x)*smoothstep(-.40,-.37,k.x)*smoothstep(.335,.345,k.y)*smoothstep(.485,.475,k.y);
    float c1=abs(fract((k.x+abs(k.y-.41)*.9)*19.)-.5)*2.;float c2=abs(fract((k.x-k.y*.55)*9.)-.5)*2.;float gf=max(smoothstep(.52-w1*19.,.52+w1*19.,c1),smoothstep(.86-w1*9.,.86+w1*9.,c2))*fz*modif;`;
  patch(mats.Panel, gfx + 'diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.02,.36,.85),gf);', 'totalEmissiveRadiance+=vec3(.01,.17,.42)*gf;');
  patch(mats.Headlamp, '', 'totalEmissiveRadiance+=vec3(.75,.86,1.)*1.5*step(vL.z,0.);');
  const list = []; g.scene.traverse(o => { if (o.isMesh) list.push(o); });
  for (const o of list) {
    const n = o.material.name.split('.')[0]; if (!mats[n]) console.warn('material?', n); o.material = mats[n] || mats.BlackPlastic; o.castShadow = !['Visor', 'Glass', 'Smoke'].includes(n); o.receiveShadow = true;
    if (n === 'Tire') { const c = new THREE.Box3().setFromBufferAttribute(o.geometry.attributes.position), R = Math.max(c.max.y, -c.min.y), W = c.max.x;
      o.geometry = planarUV(o.geometry, (p, i, uv) => { let a0; for (let k = 0; k < 3; k++) { const x = p.getX(i + k), y = p.getY(i + k), z = p.getZ(i + k); let a = Math.atan2(y, z); if (k === 0) a0 = a; if (a - a0 > 3) a -= Math.PI * 2; if (a - a0 < -3) a += Math.PI * 2; const r = Math.hypot(y, z), rc = R - W; uv[(i + k) * 2] = .5 + Math.atan2(x, r - rc) / Math.PI * .62; uv[(i + k) * 2 + 1] = a / (Math.PI * 2) * 9; } }); }
    if (n === 'LCD') { const c = new THREE.Box3().setFromBufferAttribute(o.geometry.attributes.position), s = c.getSize(new THREE.Vector3()); o.geometry = planarUV(o.geometry, (p, i, uv) => { for (let k = 0; k < 3; k++) { uv[(i + k) * 2] = (p.getX(i + k) - c.min.x) / s.x; uv[(i + k) * 2 + 1] = (p.getY(i + k) - c.min.y) / s.y; } }); }
    if (['Seat', 'BlackPlastic', 'Paint'].includes(n)) o.geometry = planarUV(o.geometry, (p, i, uv) => { for (let k = 0; k < 3; k++) { uv[(i + k) * 2] = p.getZ(i + k) * 1.5; uv[(i + k) * 2 + 1] = (p.getX(i + k) + p.getY(i + k)) * 1.5; } });
  }
  g.scene.traverse(o => { if (/^Wheel_(Front|Rear)$/.test(o.name)) wheels.push(o); });
  bike.add(g.scene, orang); await pengendara;
  // sorot lampu depan di kabut
  const bm = new THREE.Mesh(new THREE.CylinderGeometry(.05, 1.15, 6, 40, 1, true).translate(0, -3, 0).rotateX(Math.PI / 2 - .045), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, uniforms: { t: time, dist },
    vertexShader: `varying vec3 vN,vV,vW;varying float vL;void main(){vL=-position.z/6.;vec4 w=modelMatrix*vec4(position,1.);vW=w.xyz;vN=normalize(mat3(modelMatrix)*normal);vV=normalize(cameraPosition-w.xyz);gl_Position=projectionMatrix*viewMatrix*w;}`,
    fragmentShader: NOISE + `varying vec3 vN,vV,vW;varying float vL;uniform float t,dist;void main(){float e=pow(abs(dot(normalize(vN),normalize(vV))),2.4);float n=.45+1.1*fbm(vec2(vW.x,vW.y)*1.6+vec2((vW.z-dist)*.6,t*.1));
      float nr=smoothstep(.4,2.2,length(vW-cameraPosition));gl_FragColor=vec4(vec3(.8,.9,1.)*e*n*pow(1.-clamp(vL,0.,1.),2.4)*.15*smoothstep(0.,.10,vL)*nr*step(.06,vW.y),1.);}`
  })); bm.position.set(0, .78, -.70); bm.renderOrder = 6; bike.add(bm);
});

/* ---------- 8. particle system: cipratan ban belakang ---------- */
const NP = 420; let spray;
{
  const g = new THREE.BufferGeometry(), a = new Float32Array(NP * 4), p = new Float32Array(NP * 3); for (let i = 0; i < NP * 4; i++) a[i] = rnd();
  g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('r', new THREE.BufferAttribute(a, 4));
  spray = new THREE.Points(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { t: time, on: moving, px: { value: 1 } },
    vertexShader: `attribute vec4 r;uniform float t,on,px;varying float vA;void main(){float life=mix(.22,.5,r.x);float a=mod(t+r.y*life*7.,life);float front=step(.72,r.z);float z0=mix(.66,-.6,front);
      vec3 v=vec3((r.w-.5)*1.5,mix(.7,2.3,r.z*r.x+.2*r.w),mix(2.,5.5,fract(r.z*7.)));v*=mix(1.,.6,front);vec3 q=vec3((r.w-.5)*.10,.015,z0)+v*a;q.y-=4.9*a*a;vA=on*(1.-a/life)*step(0.,q.y);vec4 m=viewMatrix*vec4(q,1.);gl_Position=projectionMatrix*m;float s=mix(.004,.022,pow(fract(r.x*9.),2.));vA*=min(1.,.007/s);gl_PointSize=px*s/-m.z;}`,
    fragmentShader: `varying float vA;void main(){float d=length(gl_PointCoord-.5);gl_FragColor=vec4(vec3(.55,.62,.7)*smoothstep(.5,0.,d)*vA*.6,1.);}` }));
  spray.frustumCulled = false; scene.add(spray);
}

/* ---------- 4 & 6. bloom + color grading ---------- */
const rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 4 });
const comp = new EffectComposer(renderer, rt); comp.addPass(new RenderPass(scene, camera));
const bloom = new UnrealBloomPass(new THREE.Vector2(4, 4), .26, .5, 1.1); comp.addPass(new ShaderPass({ uniforms: { tDiffuse: { value: null } }, vertexShader: `varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}`,   // redam kilat satu piksel supaya bloom tidak berkedip
  fragmentShader: `varying vec2 u;uniform sampler2D tDiffuse;void main(){vec3 c=texture2D(tDiffuse,u).rgb;float m=max(c.r,max(c.g,c.b));gl_FragColor=vec4(c*min(1.,3.5/max(m,1e-4)),1.);}` }));
comp.addPass(bloom);
const grade = new ShaderPass({
  uniforms: { tDiffuse: { value: null }, t: { value: 0 }, on: { value: 1 }, ev: { value: 1.25 }, res: { value: new THREE.Vector2() }, tClay: { value: null }, split: { value: 1.1 } },
  vertexShader: `varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}`,
  fragmentShader: `varying vec2 u;uniform sampler2D tDiffuse;uniform sampler2D tClay;uniform float t,on,ev,split;uniform vec2 res;
    vec3 aces(vec3 v){v=mat3(.59719,.076,.0284,.35458,.90834,.13383,.04823,.01566,.83777)*v;vec3 a=v*(v+.0245786)-.000090537,b=v*(.983729*v+.432951)+.238081;v=a/b;return clamp(mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602)*v,0.,1.);}
    float h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233))+t*37.)*43758.5453);}
    void main(){vec3 c=aces(texture2D(tDiffuse,u).rgb*ev/.6);c=mix(c*12.92,1.055*pow(max(c,1e-5),vec3(1./2.4))-.055,step(.0031308,c));
      if(on>.5){float l=dot(c,vec3(.2126,.7152,.0722));vec3 g=c+mix(vec3(-.012,.008,.016),vec3(.020,.006,-.018),smoothstep(.08,.7,l));g=mix(g,g*g*(3.-2.*g),.28);
        vec2 q=(u-.5)*vec2(.82,1.);g*=1.-.42*smoothstep(.28,.72,length(q));g+=(h(floor(u*res))-.5)*.030*(1.-.5*l);c=g;}
      if(split<1.02){vec3 k=pow(texture2D(tClay,u).rgb,vec3(1./2.2));c=mix(k,c,step(u.x,split));float e=abs(u.x-split);c+=vec3(.9,1.,1.)*(smoothstep(.014,.002,e)+.35*exp(-e*28.))*step(-.01,split);}
      gl_FragColor=vec4(c,1.);}`
}); comp.addPass(grade);

/* ---------- versi mentah abu-abu untuk transisi garis cahaya ---------- */
const clay = new THREE.ShaderMaterial({ side: THREE.DoubleSide,
  vertexShader: `varying vec3 vN;varying float vD;void main(){vec4 p=vec4(position,1.);vec3 n=normal;
    #ifdef USE_INSTANCING
    p=instanceMatrix*p;n=mat3(instanceMatrix)*(n/vec3(dot(instanceMatrix[0],instanceMatrix[0]),dot(instanceMatrix[1],instanceMatrix[1]),dot(instanceMatrix[2],instanceMatrix[2])));
    #endif
    vN=mat3(modelMatrix)*n;vec4 m=viewMatrix*modelMatrix*p;vD=-m.z;gl_Position=projectionMatrix*m;}`,
  fragmentShader: `varying vec3 vN;varying float vD;void main(){vec3 n=normalize(vN);float l=.13+.20*max(dot(n,normalize(vec3(.5,.8,-.45))),0.)+.07*n.y;gl_FragColor=vec4(mix(vec3(l,l*1.02,l*1.08),vec3(.10,.105,.12),1.-exp(-vD*.016)),1.);}` });
const rtClay = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 4 }); grade.uniforms.tClay.value = rtClay.texture;
const glow = []; const split = grade.uniforms.split;
function frame() {
  if (split.value < 1.02) {
    if (!glow.length) scene.traverse(o => { if (o === sky || o.isPoints || (o.material && o.material.blending === THREE.AdditiveBlending)) glow.push(o); });
    const bg = scene.background, refl = road.onBeforeRender; scene.background = new THREE.Color(.10, .105, .12); road.onBeforeRender = () => {}; scene.overrideMaterial = clay; glow.forEach(o => o.visible = false);
    renderer.setRenderTarget(rtClay); renderer.clear(); renderer.render(scene, camera); renderer.setRenderTarget(null);
    scene.background = bg; road.onBeforeRender = refl; scene.overrideMaterial = null; glow.forEach(o => o.visible = true);
  }
  comp.render();
}

/* ---------- kamera, ukuran, putaran waktu ---------- */
const ctl = new OrbitControls(camera, canvas); ctl.enableDamping = true; ctl.enablePan = false; ctl.minDistance = 2.2; ctl.maxDistance = 7.5; ctl.maxPolarAngle = 1.53; ctl.minPolarAngle = .5;
const T0 = new THREE.Vector3(0, .84, .02), C0 = new THREE.Vector3(2.05, .78, -4.9); camera.position.copy(C0); ctl.target.copy(T0); camera.lookAt(T0);
let W = 0, H = 0;
function size(w, h, pr) { W = w; H = h; renderer.setPixelRatio(pr); renderer.setSize(w, h, false); comp.setPixelRatio(pr); comp.setSize(w, h); rtClay.setSize(w * pr, h * pr); grade.uniforms.res.value.set(w * pr, h * pr); camera.aspect = w / h; camera.updateProjectionMatrix(); spray.material.uniforms.px.value = h * pr / (2 * Math.tan(camera.fov * Math.PI / 360)); }
function pose(t, s) {
  time.value = t; dist.value = s; grade.uniforms.t.value = t % 10; world.position.z = s % L;
  for (const w of wheels) w.rotation.x = -s / (w.name === 'Wheel_Front' ? .242 : .256);
  const m = moving.value; laju(kmh.value); gerakOrang(runduk.value, t); bike.position.y = m * .004 * Math.sin(t * 13); bike.rotation.z = m * .006 * Math.sin(t * 1.9); bike.rotation.x = m * .0025 * Math.sin(t * 9.1);
  const b = ((s % LAMP) + LAMP) % LAMP; lampL.forEach((l, i) => l.position.set(i % 2 ? 3.9 : -3.9, 6.7, b - (i < 2 ? 0 : LAMP)));
}
function setColor(n) { const c = COLORS[n]; paint.color.set(c[0]); paint.metalness = c[1]; }
const POTONG = [
  [0, 2, 30, 30, [1.25, .50, -7.0], [1.75, .72, -5.4], [0, .90, 0], [0, .92, 0]],
  [2, 5.25, 80, 42, [0, 1.67, .17], [0, 1.45, 0], [0, 1.16, -.47], [0, 1.085, -.40]],
  [5.25, 8.5, 44, 42, [-3.55, .66, -1.35], [-3.45, .80, .30], [0, .88, -.36], [0, .84, .10]],
  [8.5, 11.5, 34, 34, [.95, .70, 3.7], [1.8, 1.30, 7.0], [0, .86, .1], [0, .95, -.3]]], DEK = POTONG[1], SISI = POTONG[2];
function cineCam(t) {
  const c = POTONG.find(c => (Math.floor(t * 24 + 1e-4) + .5) / 24 < c[1]) || POTONG[3], a = (t - c[0]) / (c[1] - c[0]), e = a + .5 * (a * a * (3 - 2 * a) - a), m = (p, q, i) => p[i] + (q[i] - p[i]) * e, g = .003 + .006 * (vVideo(t) - 40) / 70, fov = c[2] + (c[3] - c[2]) * e;
  berkas.visible = c !== SISI;   // kamera samping berada di dalam berkas lampu jalan
  const dkt = c === DEK ? .2 : .1; if (camera.fov !== fov || camera.near !== dkt) { camera.fov = fov; camera.near = dkt; camera.updateProjectionMatrix(); }
  const dek = c === DEK; key.intensity = dek ? 60 : 130; Object.assign(mats.GlossBlack, { clearcoat: dek ? .001 : 1, specularIntensity: dek ? 0 : 1 });   // tombol tidak silau
  kepala.forEach(o => { o.visible = !dek; });
  camera.position.set(m(c[4], c[5], 0) + g * Math.sin(t * 11.1), m(c[4], c[5], 1) + g * Math.sin(t * 14.7 + 1), m(c[4], c[5], 2)); camera.lookAt(m(c[6], c[7], 0), m(c[6], c[7], 1), m(c[6], c[7], 2));
}

await ready;
document.body.classList.add('siap');
if (CAPTURE) {
  ctl.enabled = false; size(+Q.get('w') || 540, +Q.get('h') || 960, 1);
  window.api = { THREE, camera, setColor, grade, moving, modif, under, scene,
    shot(t, cam) { kmh.value = vVideo(t); runduk.value = rundukVideo(t); pose(t, sVideo(t)); if (cam === 'cine') { cineCam(t); split.value = 1.1; } else if (cam) { camera.position.set(...cam[0]); camera.lookAt(...cam[1]); } frame(); return renderer.info.render.triangles; },
    // 5. motion blur: gabungkan n gambar di tiap frame (shutter 180 derajat)
    blur(f, fps, n, cam) { const w = canvas.width, h = canvas.height; const acc = new Float32Array(w * h * 3); const gl = renderer.getContext(), px = new Uint8Array(w * h * 4); const lin = window.LUT || (window.LUT = Float32Array.from({ length: 256 }, (_, i) => Math.pow(i / 255, 2.2)));
      for (let k = 0; k < n; k++) { this.shot((f + (k + .5) / n * .5) / fps, cam); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px); for (let i = 0, j = 0; i < px.length; i += 4, j += 3) { acc[j] += lin[px[i]]; acc[j + 1] += lin[px[i + 1]]; acc[j + 2] += lin[px[i + 2]]; } }
      const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d'), d = x.createImageData(w, h); for (let y = 0; y < h; y++) for (let q = 0; q < w; q++) { const j = ((h - 1 - y) * w + q) * 3, i = (y * w + q) * 4; for (let e = 0; e < 3; e++) d.data[i + e] = Math.pow(acc[j + e] / n, 1 / 2.2) * 255 + .5; d.data[i + 3] = 255; } x.putImageData(d, 0, 0); return c.toDataURL('image/jpeg', .95); } };
} else {
  const stage = document.getElementById('stage');
  let pr = Math.min(devicePixelRatio, 1.75), run = !matchMedia('(prefers-reduced-motion: reduce)').matches, v = run ? SPEED : 0, s = 0, t = 0, last = performance.now(), slow = 0, wipe = -1;
  const fit = () => size(stage.clientWidth, stage.clientHeight, pr); new ResizeObserver(fit).observe(stage); fit();
  const go = document.getElementById('go'), lab = () => { go.textContent = run ? 'Berhenti' : 'Jalan 40 km/jam'; }; lab();
  go.onclick = () => { run = !run; lab(); };
  document.getElementById('kolong').onchange = e => { under.value = e.target.checked ? 1 : 0; ug.visible = e.target.checked; };
  document.getElementById('modif').onchange = e => { modif.value = e.target.checked ? 1 : 0; };
  document.getElementById('orang').onchange = e => { orang.visible = e.target.checked; };
  document.getElementById('film').onchange = e => { grade.uniforms.on.value = e.target.checked ? 1 : 0; };
  document.querySelectorAll('[name=warna]').forEach(r => r.onchange = () => setColor(r.value));
  document.getElementById('proses').onclick = () => { wipe = 0; };
  document.getElementById('reset').onclick = () => { camera.position.copy(C0); ctl.target.copy(T0); };
  renderer.setAnimationLoop(now => {
    const dt = Math.min((now - last) / 1000, .1); last = now; t += dt; v += ((run ? SPEED : 0) - v) * (1 - Math.exp(-dt * 1.6)); if (!run && v < .02) v = 0; s += v * dt; moving.value = v / SPEED; kmh.value = v * 3.6;
    // turunkan resolusi sendiri kalau perangkatnya berat
    slow = dt > .034 ? slow + 1 : Math.max(0, slow - 1); if (slow > 40 && pr > .7) { pr = Math.max(.7, pr * .8); slow = 0; fit(); }
    pose(t, s); ctl.update(); if (wipe >= 0) { wipe += dt / 1.8; split.value = wipe * 1.14 - .04; if (wipe >= 1) { wipe = -1; split.value = 1.1; } } frame();
  });
}
