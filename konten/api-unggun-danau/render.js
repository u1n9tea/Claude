// node render.js <folder> <skala> <fps> <durasi> <mulai> <akhir> <langkah>
const {chromium}=require('playwright'),fs=require('fs');
const [,,out,scale,fps,dur,a,z,s]=process.argv;const W=Math.round(1080*scale/2)*2,H=Math.round(1920*scale/2)*2;
const b64=f=>'data:image/png;base64,'+fs.readFileSync(f).toString('base64');
(async()=>{const b=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const p=await b.newPage();await p.setContent('<canvas id=c></canvas>');
await p.evaluate(async({W,H,src,I,dur})=>{const c=document.getElementById('c');c.width=W;c.height=H;const g=c.getContext('webgl',{preserveDrawingBuffer:true}),P=g.createProgram();
for(const[t,q]of[[g.VERTEX_SHADER,'attribute vec2 a;void main(){gl_Position=vec4(a,0,1);}'],[g.FRAGMENT_SHADER,src]]){const o=g.createShader(t);g.shaderSource(o,q);g.compileShader(o);if(!g.getShaderParameter(o,g.COMPILE_STATUS))throw Error(g.getShaderInfoLog(o));g.attachShader(P,o)}
g.linkProgram(P);if(!g.getProgramParameter(P,g.LINK_STATUS))throw Error(g.getProgramInfoLog(P));g.useProgram(P);g.bindBuffer(g.ARRAY_BUFFER,g.createBuffer());g.bufferData(g.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),g.STATIC_DRAW);const l=g.getAttribLocation(P,'a');g.enableVertexAttribArray(l);g.vertexAttribPointer(l,2,g.FLOAT,false,0,0);
const u=n=>g.getUniformLocation(P,n);g.pixelStorei(g.UNPACK_PREMULTIPLY_ALPHA_WEBGL,true);let i=0;
for(const[n,d,flip]of I){const m=new Image();m.src=d;await m.decode();g.pixelStorei(g.UNPACK_FLIP_Y_WEBGL,flip);g.activeTexture(g.TEXTURE0+i);g.bindTexture(g.TEXTURE_2D,g.createTexture());g.texImage2D(g.TEXTURE_2D,0,g.RGBA,g.RGBA,g.UNSIGNED_BYTE,m);for(const k of[g.TEXTURE_WRAP_S,g.TEXTURE_WRAP_T])g.texParameteri(g.TEXTURE_2D,k,g.CLAMP_TO_EDGE);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.LINEAR);g.uniform1i(u(n),i++)}
g.uniform2f(u('R'),W,H);g.uniform1f(u('D'),dur);window.go=t=>{g.uniform1f(u('T'),t);g.drawArrays(g.TRIANGLES,0,3);return c.toDataURL('image/jpeg',.96)}},
{W,H,src:fs.readFileSync('frag.glsl','utf8'),dur:+dur,I:[['A','A.png',false],['F1','F1.png',false],['F2','F2.png',false],['RA','RA.png',true],['RF','RF.png',true]].map(([n,f,x])=>[n,b64(f),x])});
const t0=Date.now();let n=0;for(let i=+a;i<+z;i+=+s){const d=await p.evaluate(t=>go(t),i/fps);fs.writeFileSync(`${out}/${String(i).padStart(4,'0')}.jpg`,Buffer.from(d.split(',')[1],'base64'));n++}
console.log(n,'frames',(Date.now()-t0)/n,'ms/frame');await b.close()})().catch(e=>{console.error(e.message);process.exit(1)})
