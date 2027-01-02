import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { mergeVertices } from 'three/examples/jsm/utils/BufferGeometryUtils.js';

// warna: [nama, hex, metalness, roughness]
const WARNA = { putih: ['Putih', 0xe4e6e5, 0, .3], abu: ['Abu keramik', 0x6f777b, .25, .42], merah: ['Merah', 0x8e0a10, .3, .3], biru: ['Biru doff', 0x22384f, .4, .5], hitam: ['Hitam', 0x0b0c0e, .2, .35] };
// posisi kamera: arah dari motor, titik bidik, jarak dasar (glTF: depan = -z, kanan motor = +x)
const SUDUT = { 'Depan': [-.62, .30, -1, 0, .55, 0, 4.3], 'Muka': [0, .16, -1, 0, .80, -.35, 2.5], 'Kiri': [-1, .12, 0, 0, .56, .02, 4.7], 'Kanan': [1, .12, 0, 0, .56, .02, 4.7], 'Belakang': [-.6, .36, 1, 0, .52, .05, 4.3], 'Buntut': [-.12, .16, 1, 0, .74, .45, 1.9], 'Stang': [0, .62, 1, 0, 1.06, -.27, 1.75] };
const LEBAR = { Kiri: 1.02, Kanan: 1.02, Stang: 1.3 };
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;

const canvas = document.getElementById('c'), stage = document.getElementById('stage');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = .82;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
const scene = new THREE.Scene(); scene.background = new THREE.Color(0xc9cdd0); scene.fog = new THREE.Fog(0xc9cdd0, 7, 17);
const camera = new THREE.PerspectiveCamera(26, 1, .1, 60);
const ctl = new OrbitControls(camera, canvas); ctl.enableDamping = true; ctl.enablePan = false; ctl.minDistance = .7; ctl.maxDistance = 9; ctl.maxPolarAngle = 1.54;

/* pantulan: langit siang, cakrawala, aspal, dan matahari */
{
  const e = new THREE.Scene();
  e.add(new THREE.Mesh(new THREE.SphereGeometry(40, 48, 32), new THREE.ShaderMaterial({ side: THREE.BackSide,
    vertexShader: 'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: `varying vec3 d;void main(){vec3 n=normalize(d);vec3 s=mix(vec3(1.05,1.08,1.1),vec3(.30,.46,.72),pow(max(n.y,0.),.55));
      vec3 g=mix(vec3(.30,.30,.29),vec3(.17,.17,.17),clamp(-n.y*2.,0.,1.));vec3 c=mix(g,s,smoothstep(-.015,.02,n.y));
      float a=atan(n.x,n.z);float h=.07+.05*sin(a*3.)+.035*sin(a*7.+1.)+.02*sin(a*17.);c=mix(c,vec3(.10,.13,.09),smoothstep(h,h-.02,n.y)*step(0.,n.y));
      float u=dot(n,normalize(vec3(-.62,.95,-.42)));c+=vec3(1.,.93,.82)*(smoothstep(.985,.995,u)*26.+pow(max(u,0.),24.)*.5);gl_FragColor=vec4(c,1.);}` })));
  const p = new THREE.PMREMGenerator(renderer); scene.environment = p.fromScene(e, 0).texture; scene.environmentIntensity = .9;
}
const sun = new THREE.DirectionalLight(0xfff2e0, 3.1); sun.position.set(-3.1, 4.75, -2.1); sun.castShadow = true;
sun.shadow.mapSize.set(4096, 4096); Object.assign(sun.shadow.camera, { left: -1.6, right: 1.6, top: 1.6, bottom: -1.6, near: 1, far: 12 }); sun.shadow.bias = -.0003; sun.shadow.normalBias = .009; sun.shadow.radius = 2; scene.add(sun);

function bump(size, fn, rep) { const c = document.createElement('canvas'); c.width = c.height = size; fn(c.getContext('2d'), size); const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(...rep); t.anisotropy = 8; return t; }
const grain = (lo, hi) => (x, n) => { const d = x.createImageData(n, n); for (let i = 0; i < d.data.length; i += 4) { const v = lo + rnd() * (hi - lo); d.data[i] = d.data[i + 1] = d.data[i + 2] = v; d.data[i + 3] = 255; } x.putImageData(d, 0, 0); };

/* lantai dengan bayangan kontak */
{
  const asp = bump(512, grain(60, 200), [26, 26]);
  const m = new THREE.MeshStandardMaterial({ color: 0x8b8d8e, roughness: .93, bumpMap: asp, bumpScale: .6, envMapIntensity: .6 });
  m.onBeforeCompile = s => { s.vertexShader = 'varying vec3 vP;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvP=(modelMatrix*vec4(position,1.)).xyz;');
    s.fragmentShader = 'varying vec3 vP;\n' + s.fragmentShader.replace('#include <color_fragment>', `#include <color_fragment>
      float ao=1.-.55*exp(-vP.x*vP.x*16.)*smoothstep(1.05,.5,abs(vP.z));for(int i=0;i<2;i++){vec2 q=vec2(vP.x,vP.z-(i==0?-.667:.673));ao*=1.-.9*exp(-(q.x*q.x*210.+q.y*q.y*60.));}diffuseColor.rgb*=ao;`); };
  const f = new THREE.Mesh(new THREE.PlaneGeometry(60, 60).rotateX(-Math.PI / 2), m); f.receiveShadow = true; scene.add(f);
}

/* material */
const P = o => new THREE.MeshPhysicalMaterial({ side: THREE.DoubleSide, ...o });
const kulit = bump(256, (x, n) => { x.fillStyle = '#888'; x.fillRect(0, 0, n, n); for (let i = 0; i < 1700; i++) { const v = 70 + rnd() * 120 | 0; x.fillStyle = `rgb(${v},${v},${v})`; x.beginPath(); x.arc(rnd() * n, rnd() * n, 1.5 + rnd() * 3, 0, 7); x.fill(); } }, [9, 9]);
const plastik = bump(256, grain(90, 165), [9, 9]);
const tapak = bump(512, (x, n) => { x.fillStyle = '#fff'; x.fillRect(0, 0, n, n); x.strokeStyle = '#000'; x.lineCap = 'round';
  for (const s of [0, 1]) for (let k = -1; k < 3; k++) { const X = a => s ? n - a : a, y = k * n / 2 + s * n / 4; x.lineWidth = 13; x.beginPath(); x.moveTo(X(n * .27), y); x.quadraticCurveTo(X(n * .40), y + n * .14, X(n * .475), y + n * .36); x.stroke(); x.lineWidth = 9; x.beginPath(); x.moveTo(X(n * .22), y + n * .25); x.lineTo(X(n * .36), y + n * .38); x.stroke(); } }, [1, 1]);
const cat = P({ color: WARNA.putih[1], roughness: .3, clearcoat: 1, clearcoatRoughness: .04 });
// layar spidometer digambar di canvas
const layar = (() => { const c = document.createElement('canvas'); c.width = 1024; c.height = 566; const x = c.getContext('2d');
  x.fillStyle = '#0a1fd0'; x.fillRect(0, 0, 1024, 566); x.fillStyle = x.strokeStyle = '#e8f0ff';
  const seg = (X, Y, w, h, t, d) => { const S = { a: [0, 0, 1, 0], b: [1, 0, 1, .5], c: [1, .5, 1, 1], d: [0, 1, 1, 1], e: [0, .5, 0, 1], f: [0, 0, 0, .5], g: [0, .5, 1, .5] }, D = { 0: 'abcdef', 1: 'bc', 2: 'abged', 3: 'abgcd', 5: 'afgcd' };
    x.lineWidth = t; x.lineCap = 'butt'; for (const k of D[d]) { const [a, b, e, f] = S[k], dx = Math.sign(e - a) * t * .6, dy = Math.sign(f - b) * t * .6; x.beginPath(); x.moveTo(X + a * w + dx, Y + b * h + dy); x.lineTo(X + e * w - dx, Y + f * h - dy); x.stroke(); } };
  seg(425, 32, 34, 58, 10, 5); x.fillRect(478, 48, 9, 9); x.fillRect(478, 72, 9, 9); seg(505, 32, 34, 58, 10, 3); seg(560, 32, 34, 58, 10, 5);
  seg(560, 155, 120, 190, 32, 0); seg(700, 430, 40, 62, 12, 0);
  const T = (s, X, Y, z) => { x.font = `600 ${z}px system-ui, sans-serif`; x.fillText(s, X, Y); };
  T('km/h', 735, 345, 42); T('km', 758, 494, 38); T('ODO', 180, 450, 40); T('F', 128, 150, 40); T('E', 128, 430, 40); T('km/L', 620, 545, 34); T('F/ECO', 250, 545, 36);
  x.strokeRect(0, 0, 0, 0); x.lineWidth = 5; x.strokeRect(790, 225, 150, 56); T('F/ECO', 806, 267, 40);
  x.lineWidth = 9; x.beginPath(); x.moveTo(110, 82); x.lineTo(180, 122); x.lineTo(850, 122); x.lineTo(920, 82); x.moveTo(110, 440); x.lineTo(180, 392); x.lineTo(850, 392); x.lineTo(920, 440); x.stroke();
  for (let i = 0; i < 6; i++) { x.globalAlpha = i < 1 ? .35 : 1; x.fillRect(40, 92 + i * 64, 62, 54); } x.globalAlpha = 1; x.beginPath(); x.moveTo(985, 70); x.lineTo(945, 100); x.lineTo(945, 430); x.lineTo(985, 480); x.stroke();
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; })();
const M = {
  LCD: P({ color: 0x05070c, roughness: .25, emissive: 0xffffff, emissiveMap: layar, emissiveIntensity: .6 }), Silver: P({ color: 0x7c7e81, metalness: .55, roughness: .42, clearcoat: .2 }), Stitch: P({ color: 0x8b8c8e, roughness: .8 }),
  Arrow: P({ color: 0x3f5a48, roughness: .3, emissive: 0x18ff50 }), TellR: P({ color: 0x4a1210, roughness: .3, emissive: 0xff1808 }), TellO: P({ color: 0x4a2a08, roughness: .3, emissive: 0xff7a00 }), TellB: P({ color: 0x101c48, roughness: .3, emissive: 0x1040ff }), TellG: P({ color: 0x0e3a1a, roughness: .3, emissive: 0x10ff40 }),
  Paint: cat, Panel: P({ color: 0x3a3d40, metalness: .35, roughness: .42, clearcoat: .3, clearcoatRoughness: .3 }),
  Seat: P({ color: 0x202022, roughness: .66, bumpMap: kulit, bumpScale: .35 }), BlackPlastic: P({ color: 0x1e2022, roughness: .58, bumpMap: plastik, bumpScale: .25 }),
  SatinBlack: P({ color: 0x232528, roughness: .42, clearcoat: .15, clearcoatRoughness: .4 }), GlossBlack: P({ color: 0x050506, roughness: .16, clearcoat: 1, clearcoatRoughness: .03 }),
  Lens: P({ color: 0x0b0c0e, roughness: .12, clearcoat: 1, clearcoatRoughness: .02 }), Headlamp: P({ color: 0x7b8086, metalness: .85, roughness: .24, clearcoat: 1 }),
  Reflector2: P({ color: 0xd5dade, metalness: .9, roughness: .18, emissive: 0xdfeaff, emissiveIntensity: .25 }), DRL: P({ color: 0xe8edf0, roughness: .2, clearcoat: 1, emissive: 0xe6f0ff, emissiveIntensity: .55 }),
  TailLight: P({ color: 0x8a0606, roughness: .12, clearcoat: 1, emissive: 0xff0000, emissiveIntensity: .35 }), Reflector: P({ color: 0x8f0508, roughness: .2, clearcoat: 1 }), Amber: P({ color: 0xe06a08, roughness: .14, clearcoat: 1, emissive: 0x3a1400 }),
  Tire: P({ color: 0x1c1c1d, roughness: .86, bumpMap: tapak, bumpScale: 5 }), Wheel: P({ color: 0x0d0e0f, metalness: .4, roughness: .32, clearcoat: .6, clearcoatRoughness: .1 }),
  Metal: P({ color: 0xa9adb2, metalness: 1, roughness: .28 }), DarkMetal: P({ color: 0x3a3c40, metalness: .9, roughness: .45 }), Exhaust: P({ color: 0x141416, metalness: .5, roughness: .45 }), Gold: P({ color: 0xa8683a, metalness: .85, roughness: .36 }),
  Visor: P({ color: 0x0a0c0e, roughness: .05, clearcoat: 1, transparent: true, opacity: .74, side: THREE.DoubleSide, depthWrite: false }), Dash: P({ color: 0x0b1216, roughness: .08, clearcoat: 1 }),
  Glass: P({ color: 0xcfd8de, roughness: .03, clearcoat: 1, transparent: true, opacity: .07, depthWrite: false }), Smoke: P({ color: 0x0a0a0b, roughness: .05, clearcoat: 1, transparent: true, opacity: .38, depthWrite: false }),
  Emblem: P({ color: 0xdfe3e8, metalness: 1, roughness: .18 }), EmblemDark: P({ color: 0x0c0c0d, roughness: .4 }), Mirror: P({ color: 0xffffff, metalness: 1, roughness: .02 })
};
function uvkan(geo, f) { geo = geo.index ? geo.toNonIndexed() : geo; const p = geo.attributes.position, uv = new Float32Array(p.count * 2); for (let i = 0; i < p.count; i += 3) f(p, i, uv); geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); return mergeVertices(geo, 1e-5); }
const muat = document.getElementById('muat');
const siap = new GLTFLoader().loadAsync('./motor-neo.glb', e => { muat.textContent = `Memuat motor, ${(e.loaded / 1048576).toFixed(1)} MB`; })
  .catch(async () => { const b = atob((await import('./motor-neo.js')).default); return new GLTFLoader().parseAsync(Uint8Array.from(b, c => c.charCodeAt(0)).buffer, ''); })
  .then(g => {
    const list = []; g.scene.traverse(o => { if (o.isMesh) list.push(o); });
    for (const o of list) {
      const n = o.material.name.split('.')[0]; if (!M[n]) console.warn('material?', n); o.material = M[n] || M.BlackPlastic; const bening = ['Visor', 'Glass', 'Smoke'].includes(n); o.castShadow = !bening; o.receiveShadow = true; if (bening) o.renderOrder = 3;
      if (n === 'Tire') { const c = new THREE.Box3().setFromBufferAttribute(o.geometry.attributes.position), R = c.max.y, W = c.max.x;
        o.geometry = uvkan(o.geometry, (p, i, uv) => { let a0; for (let k = 0; k < 3; k++) { const x = p.getX(i + k), y = p.getY(i + k), z = p.getZ(i + k); let a = Math.atan2(y, z); if (!k) a0 = a; if (a - a0 > 3) a -= Math.PI * 2; if (a - a0 < -3) a += Math.PI * 2; uv[(i + k) * 2] = .5 + Math.atan2(x, Math.hypot(y, z) - R + W) / Math.PI * .62; uv[(i + k) * 2 + 1] = a / (Math.PI * 2) * 9; } }); }
      if (n === 'LCD') { const c = new THREE.Box3().setFromBufferAttribute(o.geometry.attributes.position), s = c.getSize(new THREE.Vector3()); o.geometry = uvkan(o.geometry, (p, i, uv) => { for (let k = 0; k < 3; k++) { uv[(i + k) * 2] = (p.getX(i + k) - c.min.x) / s.x; uv[(i + k) * 2 + 1] = (p.getY(i + k) - c.min.y) / s.y; } }); }
      if (n === 'Seat' || n === 'BlackPlastic') o.geometry = uvkan(o.geometry, (p, i, uv) => { for (let k = 0; k < 3; k++) { uv[(i + k) * 2] = p.getZ(i + k) * 1.5; uv[(i + k) * 2 + 1] = (p.getX(i + k) + p.getY(i + k)) * 1.5; } });
    }
    scene.add(g.scene);
  });

/* tombol sudut dan warna */
let tuju = null;
function lihat(n, langsung) { const [x, y, z, a, b, c, r] = SUDUT[n], k = Math.max(1, (LEBAR[n] || .74) / camera.aspect); const t = new THREE.Vector3(a, b, c), p = new THREE.Vector3(x, y, z).normalize().multiplyScalar(r * k).add(t);
  for (const q of document.querySelectorAll('#sudut button')) q.setAttribute('aria-pressed', q.textContent === n);
  sun.position.x = n === 'Kanan' ? 3.1 : -3.1;   // sisi yang dilihat selalu kena matahari
  ctl.maxDistance = Math.max(9, r * k + 1); scene.fog.near = 7 * k; scene.fog.far = 17 * k;
  if (langsung || matchMedia('(prefers-reduced-motion:reduce)').matches) { camera.position.copy(p); ctl.target.copy(t); tuju = null; ctl.update(); } else tuju = { p, t }; }
function cat_(n) { const w = WARNA[n]; cat.color.set(w[1]); cat.metalness = w[2]; cat.roughness = w[3]; for (const q of document.querySelectorAll('#warna .w')) q.setAttribute('aria-pressed', q.dataset.w === n); }
for (const n in SUDUT) { const b = document.createElement('button'); b.textContent = n; b.onclick = () => lihat(n); document.getElementById('sudut').append(b); }
for (const n in WARNA) { const b = document.createElement('button'); b.className = 'w'; b.dataset.w = n; b.style.background = '#' + WARNA[n][1].toString(16).padStart(6, '0'); b.title = b.ariaLabel = WARNA[n][0]; b.onclick = () => cat_(n); document.getElementById('warna').append(b); }
// lampu: [material, redup, menyala]
const lampu = document.getElementById('lampu'), DAYA = [['DRL', .35, 2.6], ['Reflector2', .0, 1.5], ['TailLight', .12, 1.5], ['LCD', .55, 1.1], ['Arrow', .0, .9], ['TellR', 0, 1.2], ['TellO', 0, 1.2], ['TellB', 0, 1.6], ['TellG', 0, 1]];
function nyala(on) { for (const [n, a, b] of DAYA) M[n].emissiveIntensity = on ? b : a; lampu.setAttribute('aria-pressed', on); lampu.textContent = on ? 'Lampu nyala' : 'Lampu mati'; }
lampu.onclick = () => nyala(lampu.getAttribute('aria-pressed') !== 'true'); nyala(false);
ctl.addEventListener('start', () => { tuju = null; });
function ukur() { const w = stage.clientWidth, h = stage.clientHeight; renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.setSize(w, h, false); camera.aspect = w / h; if (w < h) camera.setViewOffset(w, h, 0, h * .09, w, h); else camera.clearViewOffset(); camera.updateProjectionMatrix(); }
addEventListener('resize', ukur); ukur(); lihat('Depan', true); cat_('putih');
await siap; document.body.classList.add('siap'); window.lihat = lihat;
renderer.setAnimationLoop(() => {
  if (tuju) { camera.position.lerp(tuju.p, .1); ctl.target.lerp(tuju.t, .1); if (camera.position.distanceTo(tuju.p) < .002) tuju = null; }
  ctl.update(); renderer.render(scene, camera);
});
