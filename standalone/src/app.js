import * as T from 'three';
import {Reflector} from 'three/addons/objects/Reflector.js';
addEventListener('unhandledrejection',e=>{console.error(e.reason);const m=document.getElementById('msg');if(m)m.textContent='Le chargement a échoué. Vérifiez la connexion puis rechargez la page.'});
const $=i=>document.getElementById(i),tactile=matchMedia('(pointer:coarse)').matches,PLAGE=4;
const ETAGES=[['G','Garage','Rez-de-chaussée'],['A','1er','1er étage, logement 1'],['B','2e','2e étage, logement 2'],['C','Combles','Combles, logement 2']];

// ---------- retouches des shaders : lumière précalculée ----------
const SC=T.ShaderChunk;
SC.tonemapping_pars_fragment=SC.tonemapping_pars_fragment.replace('// Apply AgX look','color=pow(max(color,0.),vec3(1.22));{float l=dot(color,vec3(.2126,.7152,.0722));color=l+(color-l)*1.18;}\n// Apply AgX look');
const U={boxMin:{value:new T.Vector3(-1,-1,-1)},boxMax:{value:new T.Vector3(1,1,1)},boxPos:{value:new T.Vector3()}};
function patch(m,vtx){
  m.onBeforeCompile=s=>{
    Object.assign(s.uniforms,U);
    s.vertexShader=s.vertexShader.replace('#include <common>',`#include <common>\nvarying vec3 vWP;${vtx?'attribute vec3 vl;varying vec3 vL;':''}`)
      .replace('#include <project_vertex>',`#include <project_vertex>\nvWP=(modelMatrix*vec4(transformed,1.)).xyz;${vtx?'vL=vl;':''}`);
    s.fragmentShader=s.fragmentShader.replace('#include <common>',`#include <common>\nvarying vec3 vWP;uniform vec3 boxMin,boxMax,boxPos;${vtx?'varying vec3 vL;':''}`)
      .replace('#include <envmap_physical_pars_fragment>',SC.envmap_physical_pars_fragment.replace('reflectVec = inverseTransformDirection( reflectVec, viewMatrix );',`reflectVec = inverseTransformDirection( reflectVec, viewMatrix );
        {vec3 a=(boxMax-vWP)/reflectVec,b=(boxMin-vWP)/reflectVec,c=max(a,b);float d=min(min(c.x,c.y),c.z);if(d>0.)reflectVec=normalize(vWP+reflectVec*d-boxPos);}`))
      .replace('#include <lights_fragment_maps>',SC.lights_fragment_maps.replace('iblIrradiance += getIBLIrradiance( geometryNormal );','')
        .replace('radiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness );',`{float oc=metalnessFactor>.5?.8:clamp(dot(irradiance,vec3(.3,.6,.1))*1.1,.12,1.);radiance += oc*getIBLRadiance( geometryViewDir, geometryNormal, material.roughness );}`)
        +`\n${vtx?'':''}`)
      .replace('#include <lights_fragment_begin>',`#include <lights_fragment_begin>\n${vtx?`irradiance+=vL*vL*${PLAGE}.*PI;`:''}`)
      .replace('#include <lights_fragment_end>',`{vec3 dl=normalize((viewMatrix*vec4(.25,.75,.6,0.)).xyz);irradiance*=clamp(1.+dot(normal-nonPerturbedNormal,dl)*.95,.45,1.6);}\n#include <lights_fragment_end>`);
  };
  m.customProgramCacheKey=()=>'p'+vtx;
}

// ---------- chargement avec progression réelle ----------
let recu=0,total=1;
async function octets(u,n){const r=await fetch(u);if(!r.ok)throw Error(u);if(!r.body)return r.arrayBuffer();
  const rd=r.body.getReader(),p=[];let l=0;for(;;){const{done,value}=await rd.read();if(done)break;p.push(value);l+=value.length;recu+=value.length;$('bar').style.width=Math.min(100,recu/total*100)+'%'}
  const a=new Uint8Array(l);let o=0;for(const c of p){a.set(c,o);o+=c.length}return a.buffer}
const J=await(await fetch('maison.json')).json();
total=J.poids||3e7;
const canvas=$('vue'),R=new T.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance'});
let ratio=Math.min(devicePixelRatio||1,tactile?2:1.75);R.setPixelRatio(ratio);
R.toneMapping=T.AgXToneMapping;R.toneMappingExposure=4.6;R.outputColorSpace=T.SRGBColorSpace;
const S=new T.Scene(),cam=new T.PerspectiveCamera(72,1,.04,400);cam.rotation.order='YXZ';
const aniso=Math.min(8,R.capabilities.getMaxAnisotropy());
const texs={}; // noms de fichiers dans maison.json (images)
function tex(n,ext='webp',srgb=true){return texs[n]??=(async()=>{const b=new Blob([await octets(J.images[n])],{type:ext=='jpg'?'image/jpeg':'image/webp'});
  let im,flip=false;try{im=await createImageBitmap(b,{imageOrientation:'flipY',premultiplyAlpha:'none',colorSpaceConversion:'none'})}catch{im=new Image;im.src=URL.createObjectURL(b);await im.decode();flip=true}
  if(tactile&&im.width==1024&&n[0]!='L'){const c=document.createElement('canvas');c.width=c.height=512;const x=c.getContext('2d');x.imageSmoothingQuality='high';x.drawImage(im,0,0,512,512);im.close?.();im=c} // mémoire des téléphones
  const t=new T.Texture(im);t.flipY=flip;t.wrapS=t.wrapT=T.RepeatWrapping;t.colorSpace=srgb?T.SRGBColorSpace:T.NoColorSpace;t.anisotropy=aniso;t.needsUpdate=true;return t})()}
const noms=new Set;for(const m of Object.values(J.mats)){m.map&&noms.add(m.map);m.nmap&&noms.add(m.nmap)}
const [bin,ciel]=await Promise.all([octets('maison.bin'),tex('ciel','jpg')]);
const L={};
const file=[...noms].map(n=>()=>tex(n,'webp',!n.endsWith('_n'))).concat([...'GABCX'].map(z=>async()=>{const t=await tex('L'+z);t.channel=1;t.wrapS=t.wrapT=T.ClampToEdgeWrapping;t.anisotropy=1;t.generateMipmaps=true;L[z]=t}));
await Promise.all(Array.from({length:8},async()=>{while(file.length)await file.shift()()}));
const TX={};for(const n of noms)TX[n]=await texs[n];
$('msg').textContent='Installation des meubles…';await new Promise(r=>setTimeout(r,30));

// ---------- matières et maillages ----------
const MATS={},feu=[],tous=[];
function matiere(n,z,vtx){const k=n+(vtx?'|v':'|'+z);if(MATS[k])return MATS[k];const d=J.mats[n];let m;
  if(n=='cap')m=new T.MeshBasicMaterial({color:0x3a3632,toneMapped:false});
  else if(d.emit){m=new T.MeshBasicMaterial({color:new T.Color(...d.col).multiplyScalar(d.emit*.32)});if(n=='feu'){m.side=T.DoubleSide;feu.push(m)}}
  else{m=new T.MeshStandardMaterial({color:new T.Color(...d.col),roughness:d.rough,metalness:d.metal,map:d.map?TX[d.map]:null,normalMap:d.nmap?TX[d.nmap]:null});
    if(d.nmap){const s=(d.ns??1);m.normalScale.set(s,s)}
    if(d.kind=='voile')m.side=T.DoubleSide;
    if(!vtx){m.lightMap=L[z];m.lightMapIntensity=PLAGE*Math.PI}
    patch(m,vtx?1:0);tous.push(m)}
  return MATS[k]=m}
const Z={};for(const z of 'GABCX'){Z[z]=new T.Group;S.add(Z[z]);Z[z].userData={}}
const DY={};
for(const[k,d]of Object.entries(J.dyns)){const g=new T.Group;g.position.set(...d.p);Z[d.z].add(g);DY[k]={...d,g,cible:d.o?1:0,t:d.o?1:0};g.rotation.y=d.o?T.MathUtils.degToRad(d.a):0;g.userData.porte=k}
const groupes={};
for(const p of J.parts){
  const g=new T.BufferGeometry,A=(C,o,n)=>new C(bin,o,n);
  g.setAttribute('position',new T.BufferAttribute(A(Float32Array,p.p,p.n*3),3));
  const n4=new T.InterleavedBuffer(A(Int8Array,p.k,p.n*4),4);g.setAttribute('normal',new T.InterleavedBufferAttribute(n4,3,0,true));
  g.setAttribute('uv',new T.BufferAttribute(A(Float32Array,p.u,p.n*2),2));
  if(p.v!=null)g.setAttribute('uv1',new T.BufferAttribute(A(Uint16Array,p.v,p.n*2),2,true));
  if(p.l!=null)g.setAttribute('vl',new T.InterleavedBufferAttribute(new T.InterleavedBuffer(A(Uint8Array,p.l,p.n*4),4),3,0,true));
  g.setIndex(new T.BufferAttribute(A(p.w==2?Uint16Array:Uint32Array,p.i,p.c),1));
  const nom=p.z.slice(1),zone=p.z[0]=='A'?nom:(DY[nom]?DY[nom].z:nom[0]),me=new T.Mesh(g,matiere(p.m,zone,p.l!=null));
  me.matrixAutoUpdate=!!DY[nom];
  const grp=p.z[0]=='D'&&nom.length==2&&nom[1]=='T'?(nom[0]=='C'?'toitint':'plaf'):p.g;
  (groupes[grp]??=[]).push(me);me.userData.grp=grp;(DY[nom]?DY[nom].g:Z[zone]).add(me)}
// vitres et miroirs
const vitre=new T.MeshStandardMaterial({color:0xffffff,roughness:.02,metalness:0,transparent:true,opacity:.09,depthWrite:false,side:T.DoubleSide}),
 depoli=new T.MeshBasicMaterial({color:0xe9eef0,transparent:true,opacity:.86,toneMapped:false,side:T.DoubleSide}),miroirs=[];
for(const s of J.special){const P=s.P.map(p=>new T.Vector3(...p));
  if(s.k=='mirror'){const w=P[0].distanceTo(P[1]),h=P[1].distanceTo(P[2]);const dpr=tactile?1:1.5;const r=new Reflector(new T.PlaneGeometry(w,h),{textureWidth:512*dpr,textureHeight:512*dpr,color:0xe8ecea,clipBias:.002,multisample:4});
    r.position.copy(P[0]).add(P[2]).multiplyScalar(.5);const n=new T.Vector3().crossVectors(P[1].clone().sub(P[0]),P[3].clone().sub(P[0])).normalize();r.lookAt(r.position.clone().add(n));Z[s.z].add(r);miroirs.push(r);r.userData.c=r.position.clone();continue}
  const o=s.d?DY[s.d]:null,g=new T.BufferGeometry;const q=P.map(p=>o?p.clone().sub(o.g.position):p);
  g.setAttribute('position',new T.Float32BufferAttribute(q.flatMap(p=>[p.x,p.y,p.z]),3));g.setIndex([0,1,2,0,2,3]);g.computeVertexNormals();
  const me=new T.Mesh(g,s.f?depoli:vitre);me.renderOrder=5;me.userData.vitre=1;(o?o.g:Z[s.z]).add(me)}
// ciel
ciel.wrapT=T.ClampToEdgeWrapping;ciel.mapping=T.EquirectangularReflectionMapping;ciel.minFilter=T.LinearFilter;ciel.generateMipmaps=false;ciel.needsUpdate=true;
const dome=new T.Mesh(new T.SphereGeometry(150,64,40),new T.ShaderMaterial({side:T.BackSide,depthWrite:false,uniforms:{t:{value:ciel},g:{value:1.6}},
 vertexShader:'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
 fragmentShader:'uniform sampler2D t;uniform float g;varying vec3 d;void main(){vec3 n=normalize(d);vec2 u=vec2(atan(n.z,n.x)/6.2831853+.5,asin(clamp(n.y,-1.,1.))/3.14159265+.5);vec3 c=textureGrad(t,u,vec2(0.),vec2(0.)).rgb*g;gl_FragColor=vec4(pow(min(c,1.),vec3(1./2.2)),1.);}'}));
dome.frustumCulled=false;dome.renderOrder=-9;S.add(dome);
const cielEnv=dome.clone();cielEnv.material=dome.material.clone();cielEnv.material.uniforms={t:{value:ciel},g:{value:.9}};cielEnv.material.fragmentShader=dome.material.fragmentShader.replace('pow(min(c,1.),vec3(1./2.2))','c');cielEnv.visible=false;S.add(cielEnv);

// ---------- marche, collisions ----------
const E={x:4.2,y:3.55,z:2.9,lacet:0,tangage:0,oeil:1.62},r0=.2; // y vers le nord, z altitude des pieds
const sol=J.solids.filter(s=>!s.door),portes=J.solids.filter(s=>s.door);
{const f=J.floors.find(f=>f[6]=='x-');for(let x=f[2]-.6;x>f[0]+.1;x-=.15)sol.push([x-.15,f[1],x,f[3],f[4],f[4]+(f[2]-x)/(f[2]-f[0])*(f[5]-f[4])-.12])} // sous l'escalier
const PONT=Object.fromEntries(Object.keys(DY).filter(k=>/^f.0$/.test(k)).map(k=>[k,k.slice(0,2)+'1']));
const ouverte=k=>DY[k].cible>.5;
function bascule(k,v){const n=v??!ouverte(k);DY[k].cible=n?1:0;const q=PONT[k]||Object.keys(PONT).find(a=>PONT[a]==k);if(q)DY[q].cible=n?1:0}
function hauteur(x,y,z){let h=-9;for(const f of J.floors){if(x<f[0]||x>f[2]||y<f[1]||y>f[3])continue;const q=f.length>5?f[4]+(f[5]-f[4])*Math.min(1,Math.max(0,(f[2]-x)/(f[2]-f[0]))):f[4];if(q<=z+.45&&q>h)h=q}return h}
function touche(x,y,z){const t=s=>x+r0>s[0]&&x-r0<s[2]&&y+r0>s[1]&&y-r0<s[3]&&s[4]<z+1.5&&s[5]>z+.36;
  for(const s of sol)if(t(s))return true;
  for(const p of portes)if(t(p.r)){if(ouverte(p.door)){if(DY[p.door].t<.35)return true;continue}bascule(p.door,true);return true}
  return hauteur(x,y,z)<z-.9}
function avance(dx,dy){const n=Math.max(1,Math.ceil(Math.hypot(dx,dy)/.05));let b=false;for(let i=0;i<n;i++){const a=dx/n,c=dy/n;
  if(!touche(E.x+a,E.y,E.z))E.x+=a;else b=true;if(!touche(E.x,E.y+c,E.z))E.y+=c;else b=true;const h=hauteur(E.x,E.y,E.z);if(h>-5)E.z=h}return b}
const zoneDe=()=>E.z<1.4?'G':E.z<4.4?'A':E.z<7.4?'B':'C';
const plafond=()=>zoneDe()=='C'?11.55-Math.abs(E.x-5)*.41-.13:99;

// ---------- reflets par pièce ----------
const pm=new T.PMREMGenerator(R),sondes={};
let piece=null,mode='marche',maqEt='A';
const salles=J.rooms.map(r=>({z:r[0],n:r[1],b:r.slice(2,6),ext:r[1]=='Terrasse'}));
function salleDe(){const z=zoneDe();let m=null,a=1e9;for(const s of salles){if(s.z!=z)continue;const[x0,y0,x1,y1]=s.b;if(E.x>=x0-.06&&E.x<=x1+.06&&E.y>=y0-.06&&E.y<=y1+.06){const q=(x1-x0)*(y1-y0);if(q<a){a=q;m=s}}}
  if(E.y<.1&&E.x<10&&z=='A')return{z,n:'Balcon',b:[0,-1.1,10,.3],ext:1};return m}
const nomDe=s=>{let i=salles.indexOf(s);while(i>0&&!salles[i].n)i--;return i<0?s.n:salles[i].n}; // une zone sans nom prolonge la pièce précédente
function sonde(s){const k=s.z+s.n+s.b[0]+s.b[1];if(sondes[k])return sondes[k];
  const h=J.zh[s.z],top={G:2.65,A:5.55,B:8.47,C:11.4}[s.z],p=new T.Vector3((s.b[0]+s.b[2])/2,h+1.25,-(s.b[1]+s.b[3])/2);
  if(s.ext){s.n=='Balcon'?p.set(5,h+1.4,.6):p.set(12.6,h+1.3,-2.8)}
  const rt=new T.WebGLCubeRenderTarget(tactile?128:256,{type:T.HalfFloatType,generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter}),cc=new T.CubeCamera(.05,200,rt);cc.position.copy(p);S.add(cc);cc.updateMatrixWorld(true);
  const tm=R.toneMapping,vis={};for(const z in Z)vis[z]=Z[z].visible;R.toneMapping=T.NoToneMapping;montre(s.z);const dv=dome.visible;for(const m of miroirs)m.visible=false;dome.visible=false;cielEnv.visible=true;
  cc.update(R,S);const o=pm.fromCubemap(rt.texture).texture;
  R.toneMapping=tm;for(const z in Z)Z[z].visible=vis[z];for(const m of miroirs)m.visible=true;dome.visible=dv;cielEnv.visible=false;S.remove(cc);rt.dispose();
  return sondes[k]={t:o,p,a:new T.Vector3(s.b[0],h,-s.b[3]),b:new T.Vector3(s.b[2],top,-s.b[1]),ext:s.ext}}
function applique(s){const q=sonde(s);for(const m of [...tous,vitre]){const avant=m.envMap;m.envMap=q.t;m.envMapIntensity=1;if(!avant)m.needsUpdate=true}
  U.boxPos.value.copy(q.p);if(q.ext){U.boxMin.value.set(-99,-99,-99);U.boxMax.value.set(99,99,99)}else{U.boxMin.value.copy(q.a);U.boxMax.value.copy(q.b)}}
function montre(z,tout){if(tout){for(const k in Z)Z[k].visible=true;return}Z.G.visible=z=='G';Z.A.visible=z=='A';Z.B.visible=Z.C.visible=z=='B'||z=='C';Z.X.visible=true}

// ---------- modes ----------
let expo=4.6,expoC=4.6;
const orb={az:-.5,el:.95,d:15,c:new T.Vector3(5,3,-3.5),cc:new T.Vector3(5,3,-3.5)};
const papier=new T.Color('#dfe5df');
function etatGroupes(){const maq=mode=='maquette',tout=maqEt=='X';
  const v=(g,b)=>(groupes[g]||[]).forEach(m=>m.visible=b);
  v('plaf',!maq);v('toit',!maq||tout);v('toitint',!maq||tout);v('ext',!maq||tout);v('bal',!maq||tout);v('ter',!maq||tout);v('abri',!maq||tout);v('terrain',maq&&tout);v('cap',maq&&!tout);
  for(const m of Z.X.children)if(m.userData.grp==='')m.visible=!maq||tout;
  if(maq){const o='GABC',n=tout?9:o.indexOf(maqEt);for(const z of o)Z[z].visible=tout||o.indexOf(z)==n;Z.X.visible=tout}else montre(zoneDe(),salleDe()?.ext);
  dome.visible=!maq;S.background=maq?papier:null;for(const m of miroirs)m.visible=true}
function entreMaquette(z){mode='maquette';maqEt=z;const h={G:1,A:3.6,B:6.4,C:9.2,X:4.6}[z];orb.c.set(z=='X'?6.5:5,z=='X'?h:h-1.1,-3.5);orb.el=z=='X'?.3:1.12;orb.az=z=='X'?-.5:innerWidth<innerHeight?-1.4:-.28;orb.d=cadre(z);etatGroupes();maj();const s=salles.find(s=>s.z==(z=='X'?'A':z));applique(s);U.boxMin.value.set(-99,-99,-99);U.boxMax.value.set(99,99,99)}
const cadre=z=>innerWidth<innerHeight?(z=='X'?12.5:6.7)*Math.max(1,innerHeight/innerWidth):z=='X'?18:11.8;
function vers(z,p,q){mode='marche';E.x=p[0];E.y=p[1];E.z=J.zh[z]+p[2];cibleM=null;const h=hauteur(E.x,E.y,E.z+.1);if(h>-5)E.z=h;E.oeil=Math.min(1.62,plafond()-E.z);
  const dx=q[0]-p[0],dy=q[1]-p[1],dz=J.zh[z]+q[2]-E.z-E.oeil;E.lacet=Math.atan2(-dx,dy);E.tangage=Math.atan2(dz,Math.hypot(dx,dy));piece=null;etatGroupes();maj();canvas.focus({preventScroll:true})}
function maj(){document.body.classList.toggle('marche',mode=='marche');$('bmaq').textContent=mode=='marche'?'Maquette':'Visiter';
  const l=mode=='marche'?ETAGES:[...ETAGES,['X','Tout','']],c=mode=='marche'?zoneDe():maqEt;$('bas').replaceChildren(...l.map(([z,n])=>{const b=document.createElement('button');b.textContent=n;b.setAttribute('aria-pressed',z==c);b.onclick=()=>mode=='marche'?vers(z,...J.views[z][0].slice(1)):entreMaquette(z);return b}));
  etiquettes();if(mode!='marche'){$('piece').textContent=maqEt=='X'?'La maison':'Maquette ouverte';$('etage').textContent=maqEt=='X'?'Façade sud et terrasse':ETAGES.find(e=>e[0]==maqEt)[2]}}
const ETQ=[];
function etiquettes(){$('ets').replaceChildren();ETQ.length=0;if(mode=='marche'||maqEt=='X')return;
  for(const s of salles)if(s.z==maqEt&&s.n&&!s.ext){const e=document.createElement('div');e.className='et';e.textContent=s.n;let a=(s.b[2]-s.b[0])*(s.b[3]-s.b[1]);for(let q=salles.indexOf(s)+1;salles[q]&&salles[q].z==s.z&&!salles[q].n;q++){const b=salles[q].b;a+=(b[2]-b[0])*(b[3]-b[1])}const m=document.createElement('small');m.textContent=(s.z=='C'?'env. ':'')+Math.round(a)+' m²'+(s.z=='C'?' au sol':'');e.append(m);$('ets').append(e);ETQ.push([e,new T.Vector3((s.b[0]+s.b[2])/2,J.zh[s.z]+.9,-(s.b[1]+s.b[3])/2)])}}
for(const[z,,t]of ETAGES){const h=document.createElement('h2');h.textContent=t;$('pieces').append(h);for(const v of J.views[z]){const b=document.createElement('button');b.textContent=v[0];b.onclick=()=>{vers(z,v[1],v[2]);ferme()};$('pieces').append(b)}}
const ferme=()=>{for(const[p,b]of[['pieces','bpie'],['infos','binf']]){$(p).hidden=true;$(b).setAttribute('aria-expanded',false)}};
for(const[p,b]of[['pieces','bpie'],['infos','binf']])$(b).onclick=()=>{const o=$(p).hidden;ferme();$(p).hidden=!o;$(b).setAttribute('aria-expanded',o)};
$('bmaq').onclick=()=>{ferme();if(mode=='marche')entreMaquette(zoneDe());else{const z=maqEt=='X'?'A':maqEt;vers(z,...J.views[z][0].slice(1))}};

// ---------- commandes ----------
const T_={},CODES={KeyW:'av',ArrowUp:'av',KeyS:'re',ArrowDown:'re',KeyA:'ga',ArrowLeft:'tg',KeyD:'dr',ArrowRight:'td',ShiftLeft:'vite',ShiftRight:'vite'};
addEventListener('keydown',e=>{if(e.target.closest?.('button')&&(e.code=='Space'||e.code=='Enter'))return;if(CODES[e.code]){T_[CODES[e.code]]=1;cibleM=null;e.preventDefault()}if(e.code=='Escape')ferme();
  if(e.code=='KeyE'&&mode=='marche'){let k=null,d=1.6;for(const p of portes){const q=Math.hypot((p.r[0]+p.r[2])/2-E.x,(p.r[1]+p.r[3])/2-E.y);if(q<d&&Math.abs(p.r[4]-E.z)<.6){d=q;k=p.door}}k&&bascule(k)}});
addEventListener('keyup',e=>{if(CODES[e.code])T_[CODES[e.code]]=0});addEventListener('blur',()=>{for(const k in T_)T_[k]=0});
let cibleM=null;const pts=new Map;let depart=null,pince=0;
canvas.addEventListener('pointerdown',e=>{canvas.setPointerCapture(e.pointerId);pts.set(e.pointerId,[e.clientX,e.clientY]);depart=pts.size==1?[e.clientX,e.clientY,performance.now()]:null;ferme();fini()});
canvas.addEventListener('pointermove',e=>{const p=pts.get(e.pointerId);if(!p)return;const dx=e.clientX-p[0],dy=e.clientY-p[1];
  if(mode=='marche'){const k=(tactile?.0052:.0036);E.lacet+=dx*k;E.tangage=Math.max(-1.35,Math.min(1.35,E.tangage+dy*k))}
  else if(pts.size==1){orb.az-=dx*.006;orb.el=Math.max(.12,Math.min(1.5,orb.el+dy*.005))}
  p[0]=e.clientX;p[1]=e.clientY;if(depart&&Math.hypot(e.clientX-depart[0],e.clientY-depart[1])>8)depart=null;
  if(mode!='marche'&&pts.size==2){const[a,b]=[...pts.values()],d=Math.hypot(a[0]-b[0],a[1]-b[1]);if(pince)orb.d=Math.max(4,Math.min(40,orb.d*pince/d));pince=d}});
const leve=e=>{pts.delete(e.pointerId);pince=0;if(depart&&e.type=='pointerup'&&performance.now()-depart[2]<350)clic(e.clientX,e.clientY);depart=null};
canvas.addEventListener('pointerup',leve);canvas.addEventListener('pointercancel',leve);
canvas.addEventListener('wheel',e=>{e.preventDefault();if(mode!='marche')orb.d=Math.max(4,Math.min(40,orb.d*Math.exp(e.deltaY*.001)));else avance(-Math.sin(E.lacet)*-e.deltaY*.0016,Math.cos(E.lacet)*-e.deltaY*.0016)},{passive:false});
const ray=new T.Raycaster;
function clic(x,y){ray.setFromCamera(new T.Vector2(x/innerWidth*2-1,1-y/innerHeight*2),cam);
  const vu=o=>{for(;o;o=o.parent)if(!o.visible)return false;return true};
  const h=ray.intersectObjects(S.children,true).filter(i=>i.object!==dome&&i.object!==cielEnv&&vu(i.object));if(!h.length)return;
  let o=h[0].object;if(o.userData.vitre&&!o.parent.userData.porte&&h[1])o=(h.splice(0,1),h[0].object);
  if(mode!='marche'){if(maqEt=='X')return;const p=h[0].point,z=maqEt,b=J.zh[z];for(const[ax,ay]of[[0,0],[.4,0],[-.4,0],[0,.4],[0,-.4]]){const X=p.x+ax,Y=-p.z+ay;if(hauteur(X,Y,b+.1)>-5&&!touche(X,Y,Math.max(b,hauteur(X,Y,b+.1)))){vers(z,[X,Y,0],[5,3.4,1.3]);return}}return}
  if(o.parent.userData.porte&&h[0].distance<4.5){bascule(o.parent.userData.porte);return}
  const p=h[0].point;cibleM=[p.x,-p.z,0]}
const st=$('stick'),bout=st.firstElementChild;let J2=[0,0],sid=null;
const jm=e=>{const b=st.getBoundingClientRect();let x=(e.clientX-b.left-58)/46,y=(e.clientY-b.top-58)/46;const l=Math.hypot(x,y);if(l>1){x/=l;y/=l}J2=[x,y];bout.style.transform=`translate(${x*34}px,${y*34}px)`};
st.addEventListener('pointerdown',e=>{sid=e.pointerId;st.setPointerCapture(sid);jm(e);cibleM=null;fini()});st.addEventListener('pointermove',e=>e.pointerId===sid&&jm(e));
for(const t of['pointerup','pointercancel'])st.addEventListener(t,()=>{sid=null;J2=[0,0];bout.style.transform=''});
$('aide').textContent=tactile?'Rond à gauche pour marcher, glissez pour regarder, touchez une porte pour l’ouvrir':'Glissez pour regarder, flèches ou ZQSD pour marcher, cliquez sur le sol ou une porte';
let aideT=0;const fini=()=>{if(!aideT)aideT=setTimeout(()=>{$('aide').style.opacity=0},tactile?2500:4000)};

// ---------- boucle ----------
function taille(){R.setSize(innerWidth,innerHeight,false);cam.aspect=innerWidth/innerHeight;cam.fov=cam.aspect<1?84:70;cam.updateProjectionMatrix();if(mode!='marche')orb.d=cadre(maqEt)}
addEventListener('resize',taille);taille();
let av=performance.now(),lent=0,vx=0,vy=0;const v3=new T.Vector3;
function pas(dt,t){
  dome.material.uniforms.g.value=mode=='marche'&&(E.y<-.05||E.x>10.05)?1.3:1.75;
  if(mode=='marche'){
    E.lacet+=((T_.tg||0)-(T_.td||0))*1.9*dt;let a=(T_.av||0)-(T_.re||0)-J2[1],b=(T_.dr||0)-(T_.ga||0)+J2[0];
    if(a||b)cibleM=null;const s=Math.sin(E.lacet),c=Math.cos(E.lacet);let wx=-s*a+c*b,wy=c*a+s*b;
    if(cibleM){const dx=cibleM[0]-E.x,dy=cibleM[1]-E.y,d=Math.hypot(dx,dy);if(d<.25||cibleM[2]>.5)cibleM=null;else{wx=dx/d;wy=dy/d}}
    const l=Math.hypot(wx,wy),v=T_.vite?3:1.75;if(l>1){wx/=l;wy/=l}const k=1-Math.exp(-dt*11);vx+=(wx*v-vx)*k;vy+=(wy*v-vy)*k;
    if(Math.hypot(vx,vy)>.01){const X=E.x,Y=E.y;avance(vx*dt,vy*dt);if(cibleM&&Math.hypot(E.x-X,E.y-Y)<.3*Math.hypot(vx,vy)*dt)cibleM[2]+=dt}
    const cible=Math.min(1.62,plafond()-E.z);E.oeil+=(Math.max(.8,cible)-E.oeil)*Math.min(1,dt*9);
    E.pz=(E.pz==null||Math.abs(E.pz-E.z)>1)?E.z:E.pz+(E.z-E.pz)*Math.min(1,dt*12);
    cam.position.set(E.x,Math.min(E.pz+E.oeil,E.z+Math.max(.8,cible)+.03),-E.y);cam.rotation.set(E.tangage,E.lacet,0);cam.near=.04;
    const s2=salleDe();if(s2&&s2.z+s2.n+s2.b[0]+s2.b[1]!==piece){const zc=piece?.[0];piece=s2.z+s2.n+s2.b[0]+s2.b[1];applique(s2);if(zc!==s2.z){maj()}
      montre(s2.z,s2.ext);
      $('piece').textContent=nomDe(s2);$('etage').textContent=ETAGES.find(e=>e[0]==s2.z)[2]}
    expoC=zoneDe()=='A'&&(E.y<-.05||E.x>10.05)?1.15:{G:4.6,A:4.4,B:4.4,C:4.2}[zoneDe()];
  }else{orb.cc.lerp(orb.c,Math.min(1,dt*8));const e=orb.el;cam.position.set(orb.cc.x-Math.sin(orb.az)*Math.cos(e)*orb.d,orb.cc.y+Math.sin(e)*orb.d,orb.cc.z+Math.cos(orb.az)*Math.cos(e)*orb.d);cam.lookAt(orb.cc);cam.rotation.setFromQuaternion(cam.quaternion,'YXZ');expoC=maqEt=='X'?.85:3.6;
    for(const[el,p]of ETQ){v3.copy(p).project(cam);el.style.transform=`translate(${(v3.x*.5+.5)*innerWidth}px,${(.5-v3.y*.5)*innerHeight}px) translate(-50%,-50%)`}}
  expo+=(expoC-expo)*Math.min(1,dt*3.5);R.toneMappingExposure=expo;dome.position.copy(cam.position);
  for(const k in DY){const d=DY[k];if(d.t!==d.cible){d.t+=Math.sign(d.cible-d.t)*Math.min(Math.abs(d.cible-d.t),dt*2.2);const u=d.t*d.t*(3-2*d.t);d.g.rotation.y=T.MathUtils.degToRad(d.a)*u}}
  for(const m of miroirs)m.visible=m.userData.c.distanceTo(cam.position)<6;
  const f=.85+.15*Math.sin(t*.011)+.12*Math.sin(t*.027+1);for(const m of feu)m.color.setRGB(1.6*f,.42*f,.07*f);
}
function boucle(t){const dt=Math.min(.05,(t-av)/1000);const brut=t-av;av=t;if(!window.__fige){pas(dt,t);R.render(S,cam);
  if(brut<400){lent=lent*.96+brut*.04;if(lent>27&&ratio>1&&t>6000){ratio=Math.max(1,ratio-.25);R.setPixelRatio(ratio);taille();lent=16}}}
  requestAnimationFrame(boucle)}
canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();$('load').classList.remove('off');$('msg').textContent='L’affichage 3D s’est interrompu. Rechargez la page.'});
vers('A',...J.views.A[0].slice(1));expo=expoC=4.4;
window.V={E,vers,entreMaquette,pas,R,S,cam,Z,DY,bascule,avance,touche,hauteur,orb,maj,J,T};
pas(.016,0);R.compile(S,cam);R.render(S,cam);$('bar').style.width='100%';$('load').classList.add('off');setTimeout(()=>$('load').remove(),900);setTimeout(fini,6000);
requestAnimationFrame(t=>{av=t;boucle(t)});
