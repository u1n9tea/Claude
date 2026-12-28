const {chromium}=require('playwright'),fs=require('fs');
const [,,out,scale,fps,dur,...fr]=process.argv;const W=Math.round(1080*scale/2)*2,H=Math.round(1920*scale/2)*2;
const b64=f=>'data:image/png;base64,'+fs.readFileSync(f).toString('base64');
(async()=>{const b=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const p=await b.newPage();p.on('console',m=>console.log(m.text()));
await p.setContent('<canvas id=c></canvas>');const L=JSON.parse(fs.readFileSync('lip.json'));
await p.evaluate(async({W,H,fs_,L,I,dur})=>{const c=document.getElementById('c');c.width=W;c.height=H;const g=c.getContext('webgl',{preserveDrawingBuffer:true});const P=g.createProgram();
for(const[t,s]of[[g.VERTEX_SHADER,'attribute vec2 a;void main(){gl_Position=vec4(a,0,1);}'],[g.FRAGMENT_SHADER,fs_]]){const o=g.createShader(t);g.shaderSource(o,s);g.compileShader(o);if(!g.getShaderParameter(o,g.COMPILE_STATUS))throw Error(g.getShaderInfoLog(o));g.attachShader(P,o)}
g.linkProgram(P);if(!g.getProgramParameter(P,g.LINK_STATUS))throw Error(g.getProgramInfoLog(P));g.useProgram(P);g.bindBuffer(g.ARRAY_BUFFER,g.createBuffer());g.bufferData(g.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),g.STATIC_DRAW);g.enableVertexAttribArray(0);g.bindAttribLocation(P,0,'a');const al=g.getAttribLocation(P,'a');g.enableVertexAttribArray(al);g.vertexAttribPointer(al,2,g.FLOAT,false,0,0);
const u=n=>g.getUniformLocation(P,n);g.pixelStorei(g.UNPACK_PREMULTIPLY_ALPHA_WEBGL,true);
for(const[i,n]of['F','Z','N'].entries()){const m=new Image();m.src=I[i];await m.decode();g.activeTexture(g.TEXTURE0+i);g.bindTexture(g.TEXTURE_2D,g.createTexture());g.texImage2D(g.TEXTURE_2D,0,g.RGBA,g.RGBA,g.UNSIGNED_BYTE,m);for(const k of[g.TEXTURE_WRAP_S,g.TEXTURE_WRAP_T])g.texParameteri(g.TEXTURE_2D,k,g.CLAMP_TO_EDGE);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.LINEAR);g.uniform1i(u(n),i)}
const l=L.lip,u0=l[0][0],u1=l[l.length-1][0],a=[];for(let i=0;i<64;i++){const x=u0+(u1-u0)*i/63;let j=l.findIndex(q=>q[0]>=x);a.push(l[j<0?l.length-1:j][1])}
g.uniform1fv(u('lip'),a);g.uniform1f(u('lu0'),u0);g.uniform1f(u('lu1'),u1);g.uniform2fv(u('fl'),L.falls.flat());g.uniform2fv(u('tall'),L.tall);g.uniform1f(u('base'),L.base);g.uniform2f(u('R'),W,H);g.uniform1f(u('D'),dur);
window.go=t=>{g.uniform1f(u('T'),t);g.drawArrays(g.TRIANGLES,0,3);return c.toDataURL('image/jpeg',.96)}},{W,H,fs_:fs.readFileSync(process.env.FRAG||'frag.glsl','utf8'),L,I:(process.env.LAYERS||'far.png,fard.png,near.png').split(',').map(b64),dur:+dur});
const [a,z,s]=fr.map(Number);const t0=Date.now();let n=0;for(let i=a;i<z;i+=s){const d=await p.evaluate(t=>go(t),i/fps);fs.writeFileSync(`${out}/${String(i).padStart(4,'0')}.jpg`,Buffer.from(d.split(',')[1],'base64'));n++}
console.log(n,'frames',(Date.now()-t0)/n,'ms/frame');await b.close()})().catch(e=>{console.error(e.message);process.exit(1)})
