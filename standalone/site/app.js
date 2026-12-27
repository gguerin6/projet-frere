import * as T from 'three';
import {Reflector} from 'three/addons/objects/Reflector.js';
addEventListener('unhandledrejection',e=>{console.error(e.reason);const m=document.getElementById('msg');if(m)m.textContent='Le chargement a échoué. Vérifiez la connexion puis rechargez la page.'});
const $=i=>document.getElementById(i),tactile=matchMedia('(pointer:coarse)').matches,PLAGE=4;
const ETAGES=[['G','RDC','Rez-de-chaussée, commun'],['A','1er','1er étage, logement 1'],['B','2e','2e étage, logement 2'],['C','Combles','Combles, logement 2']];
const DEHORS=['X','Dehors','Extérieur'],ECLATEE=['E','Éclatée','Les quatre niveaux'],TOUT=['X','Tout','Façades et abords'];
const GROUPES=[['maison','Maison','GABC'],['l1','Logement 1','A'],['l2','Logement 2','BC'],['commun','Commun','G']]; // ce que montre la vue éclatée
const nomEtage=z=>[...ETAGES,DEHORS].find(e=>e[0]==z)[2];

// ---------- retouches des shaders : lumière précalculée, grisé des vues à thème ----------
const SC=T.ShaderChunk;
SC.tonemapping_pars_fragment=SC.tonemapping_pars_fragment.replace('color = AgXOutsetMatrix * color;','color=pow(max(color,0.),vec3(1.6));{float l=dot(color,vec3(.2126,.7152,.0722));color=l+(color-l)*1.14;}\ncolor = AgXOutsetMatrix * color;'); // même courbe dans pipeline/photos.py
const V3=(x=0,y=0,z=0)=>new T.Vector3(x,y,z),fade={value:0},coupe={value:0},plat={value:0},soleil={value:1},phase={value:0},cadres={value:[V3(1,1,1),V3(1,1,1)]};
// coupe : en maquette, ce que la lumière n'atteint jamais (dessus de placard, mur caché par un faux plafond) prend la teinte des murs coupés ; plat : lumière uniforme des vues sans mobilier
// deux jeux de réglages : intérieur (reflets de la pièce) et extérieur (reflets du ciel) ; gain = équilibre dedans-dehors, wb = balance des blancs ;
// soleil : part du soleil direct ; cadres : largeur, hauteur et profondeur en mètres des deux cartes d'ombre ; phase : tirage des ombres douces
const RG={int:{boxMin:{value:V3(-1,-1,-1)},boxMax:{value:V3(1,1,1)},boxPos:{value:V3()},gain:{value:1},wb:{value:V3(.925,1,1.16)},fade,coupe,plat,soleil,phase,cadres},ext:{boxMin:{value:V3(-99,-99,-99)},boxMax:{value:V3(99,99,99)},boxPos:{value:V3()},gain:{value:1},wb:{value:V3(.985,1,1.03)},fade,coupe:{value:0},plat:{value:0},soleil,phase,cadres}};
// lecture bicubique des cartes de lumière : efface les paliers de 8 bits et les blocs de compression sur les murs unis
const BICUBIQUE=`
#ifdef USE_LIGHTMAP
vec4 lumiere(sampler2D t,vec2 uv){vec2 s=vec2(textureSize(t,0)),dx=dFdx(uv)*s,dy=dFdy(uv)*s;float n=.5*log2(max(dot(dx,dx),dot(dy,dy)));if(n>0.)return textureLod(t,uv,n);
  vec2 p=uv*s-.5,f=fract(p),f2=f*f,f3=f2*f;p-=f;
  vec2 w0=(1.-3.*f+3.*f2-f3)/6.,w1=(4.-6.*f2+3.*f3)/6.,w3=f3/6.,g0=w0+w1,g1=1.-g0,a=(p-.5+w1/g0)/s,b=(p+1.5+w3/g1)/s;
  return g0.y*(g0.x*textureLod(t,a,0.)+g1.x*textureLod(t,vec2(b.x,a.y),0.))+g1.y*(g0.x*textureLod(t,vec2(a.x,b.y),0.)+g1.x*textureLod(t,b,0.));}
#endif
`;
// soleil direct, absent de la lumière précalculée : ombre dont le flou grandit avec la distance de l'obstacle (diamètre apparent du soleil), lue dans la
// carte fine autour de la maison ou, plus loin, dans la carte large ; la pente de la surface corrige l'auto-ombrage
const OMBRE=`
#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 1
vec2 pente(vec3 c){vec3 a=dFdx(c),b=dFdy(c);float d=a.x*b.y-a.y*b.x;return abs(d)<1e-14?vec2(0.):clamp(vec2(b.y*a.z-a.y*b.z,a.x*b.z-b.x*a.z)/d,-4.,4.);}
vec2 disque(int i,float n,float a){float r=sqrt((float(i)+.5)/n),t=float(i)*2.39996323+a;return r*vec2(cos(t),sin(t));}
float profondeur(sampler2D t,vec2 u){return unpackRGBAToDepth(textureLod(t,u,0.));}
float ombre(sampler2D t,vec3 c,vec2 g,vec3 k,vec2 n,float cherche){
  float a=6.2831853*fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))+phase),e=.004/k.z,s=0.,q=0.;
  for(int i=0;i<10;i++){vec2 o=disque(i,10.,a)*cherche/k.xy;float z=profondeur(t,c.xy+o);if(z<c.z+dot(o,g)-e){s+=z;q++;}}
  if(q<.5)return 1.;
  float w=max(max(c.z-s/q,0.)*k.z*.0085,1.1*k.x/n.x),l=0.;
  for(int i=0;i<NTIR;i++){vec2 o=disque(i,float(NTIR),a+1.7)*w/k.xy;l+=step(c.z+dot(o,g)-e,profondeur(t,c.xy+o));}
  return l/float(NTIR);}
bool dedans(vec3 c){return all(greaterThan(c,vec3(.004)))&&all(lessThan(c,vec3(.996)));}
#endif
`;
const ECLAIRE=SC.lights_fragment_begin.replace(/#if \( NUM_DIR_LIGHTS > 0 \) && defined\( RE_Direct \)[\s\S]*?#pragma unroll_loop_end\n#endif/,`#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 1
{vec3 a=vDirectionalShadowCoord[0].xyz,b=vDirectionalShadowCoord[1].xyz;vec2 ga=pente(a),gb=pente(b);getDirectionalLightInfo(directionalLights[0],directLight);
 float f=smoothstep(.0,.05,dot(nonPerturbedNormal,directLight.direction))*soleil;
 if(f>0.){if(dedans(a))f*=ombre(directionalShadowMap[0],a,ga,cadres[0],directionalLightShadows[0].shadowMapSize,.05);else if(dedans(b))f*=ombre(directionalShadowMap[1],b,gb,cadres[1],directionalLightShadows[1].shadowMapSize,.12);
  if(f>0.){directLight.color*=f;RE_Direct(directLight,geometryPosition,geometryNormal,geometryViewDir,geometryClearcoatNormal,material,reflectedLight);}}}
#endif`);
if(!ECLAIRE.includes('dedans(a)')||!SC.tonemapping_pars_fragment.includes('vec3(1.6)'))console.error('shaders de three.js modifiés : retouches sans effet');
// enduits : légères inégalités de teinte, à l'échelle du mètre puis de la main ; murs de façade : coulures, pied de mur un peu plus gris et, de près, grain du crépi
const ENDUITS={mur:[.055,0],plafond:[.035,0],teinte:[.07,0],facade:[.13,1],ocre:[.15,1],voisin:[.16,1],betonmur:[.10,0],neige:[.07,0],herbe:[.42,0],asphalte:[.22,0],trottoir:[.16,0],tole:[.10,1],voisintoit:[.16,0],terre:[.22,0]};
const BRUIT=`
float alea(vec3 p){p=fract(p*.3183099+vec3(.71,.113,.419));p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float bruit(vec3 x){vec3 p=floor(x),f=fract(x);f=f*f*(3.-2.*f);
 return mix(mix(mix(alea(p),alea(p+vec3(1.,0.,0.)),f.x),mix(alea(p+vec3(0.,1.,0.)),alea(p+vec3(1.,1.,0.)),f.x),f.y),mix(mix(alea(p+vec3(0.,0.,1.)),alea(p+vec3(1.,0.,1.)),f.x),mix(alea(p+vec3(0.,1.,1.)),alea(p+vec3(1.)),f.x),f.y),f.z);}
`;
function patch(m,vtx,ext,nom){const enduit=ENDUITS[nom];
  m.onBeforeCompile=s=>{
    Object.assign(s.uniforms,RG[ext?'ext':'int']);
    s.vertexShader=s.vertexShader.replace('#include <common>',`#include <common>\nvarying vec3 vWP;varying float vH;${vtx?'attribute vec3 vl;varying vec3 vL;':''}`)
      .replace('#include <project_vertex>',`#include <project_vertex>\nvWP=(modelMatrix*vec4(transformed,1.)).xyz;vH=position.y-(position.y>8.6?8.72:position.y>5.75?5.8:position.y>2.85?2.9:0.);${vtx?'vL=vl;':''}`);
    s.fragmentShader=s.fragmentShader.replace('#include <common>',`#include <common>\nvarying vec3 vWP;varying float vH;uniform vec3 boxMin,boxMax,boxPos,wb,cadres[2];uniform float gain,fade,coupe,plat,soleil,phase;${vtx?'varying vec3 vL;':''}${enduit?BRUIT:''}\n#define NTIR ${tactile?10:18}`)
      .replace('#include <shadowmap_pars_fragment>',SC.shadowmap_pars_fragment+OMBRE)
      .replace('#include <color_fragment>',`#include <color_fragment>${enduit?`\n{float n=bruit(vWP*.9)*.45+bruit(vWP*3.7)*.33+bruit(vWP*17.)*.22;diffuseColor.rgb*=1.+${enduit[0].toFixed(3)}*(n-.5)*2.*(1.-plat);${enduit[1]?'float c=bruit(vec3(vWP.x*7.,vWP.y*.55,vWP.z*7.))*bruit(vec3(vWP.x*1.3,vWP.y*.3,vWP.z*1.3));diffuseColor.rgb*=1.-.16*smoothstep(.22,.62,c)-.13*(1.-smoothstep(-.4,1.1,vWP.y))*(.6+.8*n);float px=length(dFdx(vWP))+length(dFdy(vWP));diffuseColor.rgb*=1.+.26*(bruit(vWP*78.)*.6+bruit(vWP*190.)*.4-.5)*smoothstep(.016,.003,px);':''}}`:''}`)
      .replace('#include <lightmap_pars_fragment>',SC.lightmap_pars_fragment+(tactile?'':BICUBIQUE))
      .replace('#include <envmap_physical_pars_fragment>',SC.envmap_physical_pars_fragment.replace('reflectVec = inverseTransformDirection( reflectVec, viewMatrix );',`reflectVec = inverseTransformDirection( reflectVec, viewMatrix );
        {vec3 a=(boxMax-vWP)/reflectVec,b=(boxMin-vWP)/reflectVec,c=max(a,b);float d=min(min(c.x,c.y),c.z);if(d>0.)reflectVec=normalize(vWP+reflectVec*d-boxPos);}`))
      .replace('#include <lights_fragment_maps>',SC.lights_fragment_maps.replace('texture2D( lightMap, vLightMapUv )',tactile?'$&':'lumiere( lightMap, vLightMapUv )').replace('iblIrradiance += getIBLIrradiance( geometryNormal );','')
        .replace('radiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness );',`{float oc=metalnessFactor>.5?.8:clamp(dot(irradiance,vec3(.3,.6,.1))*1.1,.12,1.);radiance += oc*getIBLRadiance( geometryViewDir, geometryNormal, material.roughness );}`))
      .replace('#include <lights_fragment_begin>',`${ECLAIRE}\n${vtx?`irradiance+=vL*vL*${PLAGE}.*PI;`:''}`)
      .replace('#include <lights_fragment_end>',`float nuit=dot(irradiance,vec3(.333));{vec3 dl=normalize((viewMatrix*vec4(.25,.75,.6,0.)).xyz);irradiance=mix(irradiance,vec3(.62,.60,.57)*(.72+.45*dot(nonPerturbedNormal,dl)),plat)*clamp(1.+dot(normal-nonPerturbedNormal,dl)*.95,.45,1.6)*gain*wb;radiance*=gain*wb*(1.-.7*plat);reflectedLight.directDiffuse*=gain*wb*(1.-plat);reflectedLight.directSpecular*=gain*wb*(1.-plat);}\n#include <lights_fragment_end>`)
      .replace('#include <dithering_fragment>','#include <dithering_fragment>\n{float g=dot(gl_FragColor.rgb,vec3(.3,.59,.11));gl_FragColor.rgb=mix(gl_FragColor.rgb,(.56+.40*g)*vec3(.995,.995,.975),fade);gl_FragColor.rgb=mix(gl_FragColor.rgb,vec3(.227,.212,.196),coupe*(1.-smoothstep(.006,.03,nuit))*mix(1.,step(1.9,vH),plat));}');
  };
  m.customProgramCacheKey=()=>'p'+vtx+(enduit||'');m.shadowSide=T.DoubleSide;
}

// ---------- chargement avec progression réelle ----------
let recu=0,total=1;
async function octets(u){const r=await fetch(u);if(!r.ok)throw Error(u);if(!r.body)return r.arrayBuffer();
  const rd=r.body.getReader(),p=[];let l=0;for(;;){const{done,value}=await rd.read();if(done)break;p.push(value);l+=value.length;recu+=value.length;const b=$('bar');if(b)b.style.width=Math.min(100,recu/total*100)+'%'}
  const a=new Uint8Array(l);let o=0;for(const c of p){a.set(c,o);o+=c.length}return a.buffer}
const[J,K]=await Promise.all(['maison.json','calques.json'].map(f=>fetch(f).then(r=>r.json())));
total=J.poids||3e7;
const canvas=$('vue'),R=new T.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance'});
let ratio=Math.min(devicePixelRatio||1,tactile?2:1.75);R.setPixelRatio(ratio);
R.toneMapping=T.AgXToneMapping;R.toneMappingExposure=5.4;R.outputColorSpace=T.SRGBColorSpace;
const S=new T.Scene(),cam=new T.PerspectiveCamera(72,1,.04,400);cam.rotation.order='YXZ';
const aniso=Math.min(8,R.capabilities.getMaxAnisotropy());
const texs={}; // noms de fichiers dans maison.json (images)
function tex(n,ext='webp',srgb=true){return texs[n]??=(async()=>{const b=new Blob([await octets(J.images[n])],{type:ext=='jpg'?'image/jpeg':'image/webp'});
  let im,flip=false;try{im=await createImageBitmap(b,{imageOrientation:'flipY',premultiplyAlpha:'none',colorSpaceConversion:'none'})}catch{im=new Image;im.src=URL.createObjectURL(b);await im.decode();flip=true}
  if(tactile&&im.width==1024&&n[0]!='L'){const c=document.createElement('canvas');c.width=c.height=512;const x=c.getContext('2d');x.imageSmoothingQuality='high';x.drawImage(im,0,0,512,512);im.close?.();im=c} // mémoire des téléphones
  const t=new T.Texture(im);t.flipY=flip;t.wrapS=t.wrapT=T.RepeatWrapping;t.colorSpace=srgb?T.SRGBColorSpace:T.NoColorSpace;t.anisotropy=aniso;t.needsUpdate=true;return t})()}
const noms=new Set;for(const m of Object.values(J.mats)){m.map&&noms.add(m.map);m.nmap&&noms.add(m.nmap)}
const[bin,ciel]=await Promise.all([octets('maison.bin'),tex('ciel','jpg')]);
const L={};
const file=[...noms].map(n=>()=>tex(n,'webp',!n.endsWith('_n'))).concat([...'GABCXN'].map(z=>async()=>{const t=await tex('L'+z);t.channel=1;t.wrapS=t.wrapT=T.ClampToEdgeWrapping;t.anisotropy=1;t.generateMipmaps=true;L[z]=t}));
await Promise.all(Array.from({length:8},async()=>{while(file.length)await file.shift()()}));
const TX={};for(const n of noms)TX[n]=await texs[n];
$('msg').textContent='Installation des meubles…';await new Promise(r=>setTimeout(r,30));

// ---------- matières et maillages ----------
const MATS={},tous={int:[],ext:[]};
function matiere(n,z,vtx){const dehors=z=='X'||z=='N',k=n+(vtx?'|v'+(dehors?'X':''):'|'+z);if(MATS[k])return MATS[k];const d=J.mats[n];let m;
  if(n=='cap')m=new T.MeshBasicMaterial({color:0x3a3632,toneMapped:false});
  else if(d.emit)m=new T.MeshBasicMaterial({color:new T.Color(...d.col).multiplyScalar(d.emit*.32)});
  else{m=new T.MeshStandardMaterial({color:new T.Color(...d.col),roughness:d.rough,metalness:d.metal,map:d.map?TX[d.map]:null,normalMap:d.nmap?TX[d.nmap]:null});
    if(d.nmap){const s=(d.ns??1);m.normalScale.set(s,s)}
    if(d.kind=='voile')m.side=T.DoubleSide;
    if(!vtx){m.lightMap=L[z];m.lightMapIntensity=PLAGE*Math.PI}
    patch(m,vtx?1:0,dehors,n);tous[dehors?'ext':'int'].push(m)}
  return MATS[k]=m}
const Z={},lots=[];for(const z of 'GABCXN'){Z[z]=new T.Group;S.add(Z[z])}
const DY={};
for(const[k,d]of Object.entries(J.dyns)){const g=new T.Group;Z[d.z].add(g);DY[k]={...d,g,cible:d.o?1:0,t:d.o?1:0,gl:d.gl&&V3(...d.gl),p:V3(...d.p)};g.userData.porte=k;pose(DY[k])}
function pose(d){const u=d.t*d.t*(3-2*d.t);d.g.position.copy(d.p);if(d.gl)d.g.position.addScaledVector(d.gl,u);else d.g.rotation.y=T.MathUtils.degToRad(d.a)*u}
for(const p of J.parts){
  const g=new T.BufferGeometry,A=(C,o,n)=>new C(bin,o,n);
  g.setAttribute('position',new T.BufferAttribute(A(Float32Array,p.p,p.n*3),3));
  const n4=new T.InterleavedBuffer(A(Int8Array,p.k,p.n*4),4);g.setAttribute('normal',new T.InterleavedBufferAttribute(n4,3,0,true));
  g.setAttribute('uv',new T.BufferAttribute(A(Float32Array,p.u,p.n*2),2));
  if(p.v!=null)g.setAttribute('uv1',new T.BufferAttribute(A(Uint16Array,p.v,p.n*2),2,true));
  if(p.l!=null)g.setAttribute('vl',new T.InterleavedBufferAttribute(new T.InterleavedBuffer(A(Uint8Array,p.l,p.n*4),4),3,0,true));
  g.setIndex(new T.BufferAttribute(A(p.w==2?Uint16Array:Uint32Array,p.i,p.c),1));
  const nom=p.z.slice(1),d=DY[nom],zone=p.z[0]=='A'?nom:d?d.z:nom[0],me=new T.Mesh(g,matiere(p.m,zone,p.l!=null));
  me.matrixAutoUpdate=!!d;me.userData={g:p.z[0]=='D'&&nom.length==2&&nom[1]=='T'?'plaf':p.g,q:p.q||''};
  me.castShadow=me.userData.g!='cap';me.receiveShadow=true;lots.push(me);(d?d.g:Z[zone]).add(me)}
// maisons voisines : dans la maquette, celle qui passe devant la caméra s'efface
const voisins={};let ecartes='';for(const m of lots)if(/^v\d/.test(m.userData.q)){m.geometry.computeBoundingBox();(voisins[m.userData.q]??=new T.Box3).union(m.geometry.boundingBox)}
// vitres et miroirs
const vitre=new T.MeshStandardMaterial({color:0xffffff,roughness:.02,metalness:0,transparent:true,opacity:.09,depthWrite:false,side:T.DoubleSide}),
 depoli=new T.MeshBasicMaterial({color:0xd8d5ce,transparent:true,opacity:.84,toneMapped:false,side:T.DoubleSide}),miroirs=[];
for(const s of J.special){const P=s.P.map(p=>V3(...p));
  if(s.k=='mirror'){const w=P[0].distanceTo(P[1]),h=P[1].distanceTo(P[2]);const dpr=tactile?1:1.5;const r=new Reflector(new T.PlaneGeometry(w,h),{textureWidth:512*dpr,textureHeight:512*dpr,color:0xe8ecea,clipBias:.002,multisample:4});
Object.assign(r.getRenderTarget().texture,{generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter}); // vu de loin ou de biais, sans pointillés
    r.position.copy(P[0]).add(P[2]).multiplyScalar(.5);const n=V3().crossVectors(P[1].clone().sub(P[0]),P[3].clone().sub(P[0])).normalize();r.lookAt(r.position.clone().add(n));Z[s.z].add(r);miroirs.push(r);r.userData.n=n;const pts=[];for(const u of[.5,.06,.35,.65,.94])for(const v of[.5,.06,.94])pts.push(P[0].clone().lerp(P[1],u).addScaledVector(P[3].clone().sub(P[0]),v).addScaledVector(n,.04));r.userData.pts=pts;continue}
  const o=s.d?DY[s.d]:null,g=new T.BufferGeometry;const q=P.map(p=>o?p.clone().sub(o.p):p);
  g.setAttribute('position',new T.Float32BufferAttribute(q.flatMap(p=>[p.x,p.y,p.z]),3));g.setIndex([0,1,2,0,2,3]);g.computeVertexNormals();
  const me=new T.Mesh(g,s.f?depoli:vitre);me.renderOrder=5;me.userData.vitre=1;(o?o.g:Z[s.z]).add(me)}
// ciel et lointain : panorama dessiné d'après le relief réel (pipeline/paysage.py), zénith et sol comprimés
const lointain=t=>{t.wrapT=T.ClampToEdgeWrapping;t.minFilter=T.LinearFilter;t.generateMipmaps=false;t.needsUpdate=true;return t},cieux=[lointain(ciel)];
const dome=new T.Mesh(new T.SphereGeometry(320,64,40),new T.ShaderMaterial({side:T.BackSide,depthWrite:false,uniforms:{t:{value:ciel},g:{value:1.6}},
 vertexShader:'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
 fragmentShader:'uniform sampler2D t;uniform float g;varying vec3 d;void main(){vec3 n=normalize(d);float e=degrees(asin(clamp(n.y,-1.,1.))),f=e>50.?(90.-e)/400.:e>-35.?.1+(50.-e)*.82/85.:.92-(e+35.)*.08/55.;vec2 u=vec2(atan(n.z,n.x)/6.2831853+.5,1.-f);vec3 c=textureGrad(t,u,vec2(0.),vec2(0.)).rgb*g;gl_FragColor=vec4(pow(min(c,1.),vec3(1./2.2)),1.);}'}));
dome.frustumCulled=false;dome.renderOrder=-9;S.add(dome);
const cielEnv=dome.clone();cielEnv.material=dome.material.clone();cielEnv.material.uniforms={t:{value:ciel},g:{value:.9}};cielEnv.material.fragmentShader=dome.material.fragmentShader.replace('pow(min(c,1.),vec3(1./2.2))','c');cielEnv.visible=false;S.add(cielEnv);

// ---------- soleil ----------
// même direction et même force que dans pipeline/scene.py ; deux cartes d'ombre, calculées à la demande : l'une fine autour de la maison, l'autre large
R.shadowMap.enabled=true;R.shadowMap.type=T.BasicShadowMap;
const DIRSOL=V3(Math.sin(22*Math.PI/180)*Math.cos(33*Math.PI/180),Math.sin(33*Math.PI/180),Math.cos(22*Math.PI/180)*Math.cos(33*Math.PI/180));
const soleils=[[[-1.6,-.7,-8.7],[17.2,12.9,5.2],tactile?2048:4096,.012,9],[[-34,-4,-30],[42,14,34],2048,.05,0]].map(([a,b,n,biais,force],i)=>{const l=new T.DirectionalLight(new T.Color(1,.93,.82),force),c=l.shadow.camera,m=V3(...a).add(V3(...b)).multiplyScalar(.5),B=new T.Box3;
  l.target.position.copy(m);l.position.copy(m).addScaledVector(DIRSOL,90);l.castShadow=true;l.shadow.autoUpdate=false;l.shadow.mapSize.set(n,n);l.shadow.normalBias=biais;l.shadow.bias=0;S.add(l,l.target);
  c.position.copy(l.position);c.lookAt(m);c.updateMatrixWorld();c.matrixWorldInverse.copy(c.matrixWorld).invert();for(const x of[a[0],b[0]])for(const y of[a[1],b[1]])for(const z of[a[2],b[2]])B.expandByPoint(V3(x,y,z).applyMatrix4(c.matrixWorldInverse));
  c.left=B.min.x;c.right=B.max.x;c.bottom=B.min.y;c.top=B.max.y;c.near=Math.max(.5,-B.max.z-(i?30:45));c.far=-B.min.z+1;c.updateProjectionMatrix();cadres.value[i].set(c.right-c.left,c.top-c.bottom,c.far-c.near);return l});
const camVide=new T.PerspectiveCamera(5,1,.01,.02),rtVide=new T.WebGLRenderTarget(1,1);camVide.position.set(0,-900,0);
function ombres(...k){const vis={},lv=lots.map(m=>m.visible);for(const z in Z){vis[z]=[Z[z].visible,Z[z].position.y];Z[z].visible=z!='N'||neige;Z[z].position.y=0}
  for(const m of lots)m.visible=m.userData.g!='cap';for(const i of k)soleils[i].shadow.needsUpdate=true;
  const rt=R.getRenderTarget();R.setRenderTarget(rtVide);R.render(S,camVide);R.setRenderTarget(rt);lots.forEach((m,i)=>m.visible=lv[i]);for(const z in Z)[Z[z].visible,Z[z].position.y]=vis[z]}

// ---------- marche, collisions ----------
const E={x:4.2,y:3.55,z:2.9,lacet:0,tangage:0,oeil:1.62,champ:70,bas:0,dx:0,dy:0},r0=.2; // y vers le nord, z altitude des pieds ; bas : décentrement vertical de l'image
// à l'arrivée sur un point de vue, l'appareil est cadré comme pour une photographie d'intérieur (de niveau, plus bas, champ plus étroit) ; dès que l'on bouge, il revient doucement au regard du marcheur
let prise=null;const champ0=()=>cam.aspect<1?84:70;
const decale=(dx=0,dy=0)=>{const W=canvas.width,H=canvas.height;if(E.bas||dx||dy)cam.setViewOffset(W,H,dx,dy+E.bas*H,W,H);else cam.clearViewOffset()};
const sol=J.solids.filter(s=>!s.door),portes=J.solids.filter(s=>s.door),murs=sol.filter(s=>s[6]);
const ouverte=k=>DY[k].cible>.5;
function bascule(k,v){const n=v??!ouverte(k);DY[k].cible=n?1:0;const q=DY[k].q;if(q)DY[q].cible=n?1:0}
function hauteur(x,y,z){let h=-9;for(const f of J.floors){if(x<f[0]||x>f[2]||y<f[1]||y>f[3])continue;let q=f[4];
  if(f.length>5){const s=f[6]||'x-',t=s=='x-'?(f[2]-x)/(f[2]-f[0]):s=='x+'?(x-f[0])/(f[2]-f[0]):s=='y+'?(y-f[1])/(f[3]-f[1]):(f[3]-y)/(f[3]-f[1]);q+=(f[5]-f[4])*Math.min(1,Math.max(0,t))}
  if(q<=z+.45&&q>h)h=q}return h}
function touche(x,y,z){const t=s=>x+r0>s[0]&&x-r0<s[2]&&y+r0>s[1]&&y-r0<s[3]&&s[4]<z+1.5&&s[5]>z+.36;
  for(const s of sol)if(t(s))return true;
  for(const p of portes)if(t(p.r)){if(ouverte(p.door)){if(DY[p.door].t<.35)return true;continue}bascule(p.door,true);return true}
  return hauteur(x,y,z)<z-.9}
// même contrôle que touche, sans ouvrir les portes ; sortie : place libre la plus proche dans la pièce, quand l'appareil est posé au-dessus d'un meuble
const degage=(x,y,z)=>{const t=s=>x+r0>s[0]&&x-r0<s[2]&&y+r0>s[1]&&y-r0<s[3]&&s[4]<z+1.5&&s[5]>z+.36;return !sol.some(t)&&!portes.some(p=>t(p.r)&&!ouverte(p.door))&&hauteur(x,y,z)>=z-.9};
function sortie(){if(degage(E.x,E.y,E.z))return null;for(let r=.03;r<1;r+=.03)for(let a=0;a<6.28;a+=.2){const x=E.x+r*Math.cos(a),y=E.y+r*Math.sin(a);if(ici.rects.some(q=>x>q[0]&&x<q[2]&&y>q[1]&&y<q[3])&&degage(x,y,E.z))return[x,y]}return null}
function traverse(s,x,y,z,a,b,c){let u=0,v=1; // le segment (x,y,z) → (a,b,c) coupe-t-il la boîte s ?
  for(let i=0;i<3;i++){const o=i?i>1?z:y:x,d=(i?i>1?c:b:a)-o,p=s[i>1?4:i],q=s[i>1?5:i+2];if(Math.abs(d)<1e-6){if(o<p||o>q)return false;continue}
    const m=(p-o)/d,n=(q-o)/d;u=Math.max(u,Math.min(m,n));v=Math.min(v,Math.max(m,n));if(u>v)return false}return true}
function enVue(m){const c=cam.position,n=m.userData.n,p=m.userData.pts;if(V3().subVectors(c,p[0]).dot(n)<0||p[0].distanceTo(c)>7)return false;
  const L=[...murs,...portes.filter(q=>DY[q.door].t<.04).map(q=>q.r)].filter(s=>c.x<s[0]||c.x>s[2]||-c.z<s[1]||-c.z>s[3]);
  return p.some(q=>!L.some(s=>traverse(s,c.x,-c.z,c.y,q.x,-q.z,q.y)))}
function avance(dx,dy){const n=Math.max(1,Math.ceil(Math.hypot(dx,dy)/.05));let b=false;for(let i=0;i<n;i++){const a=dx/n,c=dy/n;
  if(!touche(E.x+a,E.y,E.z))E.x+=a;else b=true;if(!touche(E.x,E.y+c,E.z))E.y+=c;else b=true;const h=hauteur(E.x,E.y,E.z);if(h>-5)E.z=h}return b}

// ---------- pièces ----------
const salles=[];
J.rooms.forEach((r,i)=>{const id=J.ids[i],b=r.slice(2,6);let s=salles.find(s=>s.id==id);if(!s)salles.push(s={id,z:r[0],n:r[1],ext:!!r[6],rects:[],b0:r[7],b1:r[8]});s.rects.push(b)});
const aire=b=>(b[2]-b[0])*(b[3]-b[1]);
for(const s of salles){s.grand=s.rects.reduce((a,b)=>aire(b)>aire(a)?b:a);s.b=[0,1,2,3].map(k=>Math[k<2?'min':'max'](...s.rects.map(r=>r[k])))}
let ici=salles.find(s=>s.id=='n1-sejour-cuisine'),mode='marche',vue='A',theme=K.themes[0],neige=false,usage='skis',groupe=GROUPES[0];
function salleDe(){let m=null,a=1e9;for(const s of salles)if(E.z>=s.b0&&E.z<=s.b1)for(const b of s.rects)if(E.x>=b[0]-.06&&E.x<=b[2]+.06&&E.y>=b[1]-.06&&E.y<=b[3]+.06&&aire(b)<a){a=aire(b);m=s}return m}
const zoneDe=()=>ici.ext?'X':ici.z,plafond=()=>ici.z=='C'?J.toit[0]-Math.abs(E.x-5)*J.toit[1]-.13:99;

// ---------- reflets : une sonde par pièce, une seule pour l'extérieur ----------
const pm=new T.PMREMGenerator(R),sondes={};
function sonde(s){const k=s.ext?'dehors':s.id;if(sondes[k])return sondes[k];
  const b=s.grand,h=J.zh[s.z],top={G:2.65,A:5.55,B:8.47,C:J.toit[0]}[s.z],p=s.ext?V3(12.6,4.4,-4.6):V3((b[0]+b[2])/2,h+1.25,-(b[1]+b[3])/2);
  const rt=new T.WebGLCubeRenderTarget(tactile?128:512,{type:T.HalfFloatType,generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter}),cc=new T.CubeCamera(.05,400,rt);cc.position.copy(p);S.add(cc);cc.updateMatrixWorld(true);
  const tm=R.toneMapping,vis={},g=[RG.int.gain.value,RG.ext.gain.value,fade.value],dv=dome.visible;for(const z in Z){vis[z]=[Z[z].visible,Z[z].position.y];Z[z].position.y=0}
  const lv=lots.map(m=>m.visible),cv=[coupe.value,plat.value];for(const m of lots)m.visible=m.userData.g!='cap';for(const k in calques)calques[k].visible=false;
  R.toneMapping=T.NoToneMapping;RG.int.gain.value=RG.ext.gain.value=1;fade.value=coupe.value=plat.value=RG.ext.coupe.value=0;montre(s.ext?'X':s.z);for(const m of miroirs)m.visible=false;dome.visible=false;cielEnv.visible=true;
  cc.update(R,S);const o=pm.fromCubemap(rt.texture);
  R.toneMapping=tm;[RG.int.gain.value,RG.ext.gain.value,fade.value]=g;[coupe.value,plat.value]=cv;lots.forEach((m,i)=>m.visible=lv[i]);for(const z in Z)[Z[z].visible,Z[z].position.y]=vis[z];for(const m of miroirs)m.visible=true;dome.visible=dv;cielEnv.visible=false;S.remove(cc);rt.dispose();
  return sondes[k]={t:o.texture,rt:o,p,a:V3(s.b[0],h,-s.b[3]),b:V3(s.b[2],top,-s.b[1])}}
function reflets(jeu,q,libre){for(const m of jeu=='int'?[...tous.int,vitre]:tous.ext){const avant=m.envMap;m.envMap=q.t;if(!avant)m.needsUpdate=true}
  const u=RG[jeu];u.boxPos.value.copy(q.p);if(libre){u.boxMin.value.set(-99,-99,-99);u.boxMax.value.set(99,99,99)}else{u.boxMin.value.copy(q.a);u.boxMax.value.copy(q.b)}}
function applique(s,libre){frais=3;const x=sonde(salles.find(s=>s.ext));if(tous.ext[0].envMap!==x.t)reflets('ext',x,true);if(!s.ext)reflets('int',sonde(s),libre)}
function montre(z){for(const k of 'GABC')Z[k].visible=z=='X'||k==z||(z=='B'&&k=='C')||(z=='C'&&k=='B');Z.X.visible=true;Z.N.visible=neige}

// ---------- calques des vues à thème ----------
const encres={},calques={};
const encre=(c,o,derriere,face=T.FrontSide)=>encres[[c,o,derriere,face]]??=[[T.LessEqualDepth,o],[T.GreaterDepth,derriere]].map(([f,op])=>new T.MeshBasicMaterial({color:c,transparent:true,opacity:op,depthWrite:false,depthFunc:f,toneMapped:false,side:face})); // devant, puis estompé derrière les murs
const P3=(x,y,z)=>V3(x,z,-y);
function prisme(o,a,b,r0,r1=r0){const d=b.clone().sub(a),l=d.length();if(l<1e-4)return;d.divideScalar(l);const u=V3(Math.abs(d.y)>.9?1:0,Math.abs(d.y)>.9?0:1,0).cross(d).normalize(),v=d.clone().cross(u),n=o.P.length/3;
  for(let i=0;i<6;i++){const c=Math.cos(i*Math.PI/3),s=Math.sin(i*Math.PI/3);for(const[p,r]of[[a,r0],[b,r1]])o.P.push(p.x+(u.x*c+v.x*s)*r,p.y+(u.y*c+v.y*s)*r,p.z+(u.z*c+v.z*s)*r)}
  for(let i=0;i<6;i++){const p=n+2*i,q=n+2*((i+1)%6);o.I.push(p,q,q+1,p,q+1,p+1);if(i&&i<5)o.I.push(n,q,p,n+1,p+1,q+1)}}
function trace(o,pts,r,sens){const P=pts.map(p=>P3(...p));let reste=.7;
  for(let i=1;i<P.length;i++){const a=P[i-1],b=P[i],d=b.clone().sub(a),l=d.length();if(l<1e-4)continue;d.divideScalar(l);prisme(o,a.clone().addScaledVector(d,-r*.5),b.clone().addScaledVector(d,r*.5),r);
    if(sens){while(reste<l){const p=a.clone().addScaledVector(d,reste);prisme(o,p.clone().addScaledVector(d,-r*3.5),p.clone().addScaledVector(d,r*4),r*3.4,.001);reste+=1.3}reste-=l}}
  if(sens){const b=P.at(-1),d=b.clone().sub(P.at(-2)).normalize();prisme(o,b,b.clone().addScaledVector(d,r*9),r*4.2,.001)}}
function construit(el){const g=new T.Group,jeux={},aretes={};
  const jeu=(k,...m)=>jeux[k+m]??={P:[],I:[],m,ordre:{s:6,b:7,l:8}[k]};
  for(const[k,c,...v]of el){
    if(k=='b'){const[x0,y0,z0,x1,y1,z1]=v,o=jeu('b',c,.36,.1),n=o.P.length/3,C=[[x0,y0,z0],[x1,y0,z0],[x1,y1,z0],[x0,y1,z0],[x0,y0,z1],[x1,y0,z1],[x1,y1,z1],[x0,y1,z1]].map(p=>P3(...p));for(const p of C)o.P.push(p.x,p.y,p.z);
      for(const[a,b,d,e]of[[4,5,6,7],[3,2,1,0],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]])o.I.push(n+a,n+b,n+d,n+a,n+d,n+e);
      const l=aretes[c]??=[];for(const[a,b]of[[0,1],[1,2],[2,3],[3,0],[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]])l.push(C[a],C[b])}
    else if(k=='s'){const[x0,y0,x1,y1,z]=v,o=jeu('s',c,.55,.12),n=o.P.length/3;o.P.push(x0,z,-y0,x1,z,-y0,x1,z,-y1,x0,z,-y1);o.I.push(n,n+1,n+2,n,n+2,n+3)}
    else if(k=='l')trace(jeu('l',c,1,.45),v[1],v[0],v[2]);
    else if(k=='c'){const o=jeu('l','#c8501c',1,.35),a=P3(c,v[0],v[1]),b=P3(v[2],v[3],v[4]),vert=Math.abs(b.y-a.y)>.5,t=vert?V3(.08,0,0):Math.abs(b.x-a.x)>.5?V3(0,0,.08):V3(.08,0,0);prisme(o,a,b,.011);for(const p of[a,b])prisme(o,p.clone().add(t),p.clone().sub(t),.011)}}
  for(const o of Object.values(jeux)){const q=new T.BufferGeometry;q.setAttribute('position',new T.Float32BufferAttribute(o.P,3));q.setIndex(o.I);for(const m of encre(...o.m)){const me=new T.Mesh(q,m);me.renderOrder=o.ordre;me.raycast=()=>{};g.add(me)}}
  for(const[c,p]of Object.entries(aretes)){const me=new T.LineSegments(new T.BufferGeometry().setFromPoints(p),new T.LineBasicMaterial({color:c,transparent:true,opacity:.9,depthWrite:false,toneMapped:false}));me.renderOrder=7;me.raycast=()=>{};g.add(me)}
  return g}
const elements=z=>theme.id=='evolution'?theme.zones[z].usages.find(u=>u.id==usage).el:theme.zones[z]?.el||[];
function calque(z){const k=theme.id+z+(theme.id=='evolution'?usage:'');if(!calques[k]){calques[k]=construit(elements(z));Z[z].add(calques[k])}return calques[k]}
const zonesVues=()=>vue=='E'?[...groupe[2]]:[vue];
const dispo=(t,z)=>t.fantome==0||(z=='E'?[...'GABC'].filter(k=>t.zones[k]).length>1:!!t.zones[z]);

// ---------- état de l'affichage ----------
const orb={az:-.5,el:.95,d:15,dd:15,c:V3(5,3,-3.5),cc:V3(5,3,-3.5),ox:0,oy:0,oox:0,ooy:0},papier=new T.Color('#dfe5df'),ECART={G:0,A:3.1,B:6.2,C:9.3};
let expo=5.4,expoC=5.4,frais=3; // frais : images encore à dessiner
function etat(){frais=3;const maq=mode=='maquette',plan=maq&&vue!='X';
  for(const m of lots){const{g,q}=m.userData;m.visible=(g=='cap'?plan:!g||!plan)&&(!maq||!q||(q[1]?!ecartes.includes(q):q!='v'&&theme.meubles&&!(q=='l'&&theme.id=='evolution'&&usage!='skis')))}
  for(const k in calques)calques[k].visible=false;
  if(maq){for(const z in Z)Z[z].visible=vue=='X'?z!='N'||neige:zonesVues().includes(z);for(const z of zonesVues())if(theme.zones[z])calque(z).visible=true}else montre(zoneDe());
  dome.visible=!maq;S.background=maq?papier:null;for(const m of miroirs)m.visible=true;
  cam.near=maq?.4:.04;if(maq){prise=null;cam.fov=champ0()}else{cam.fov=E.champ;decale();for(const z in Z)Z[z].position.y=0}cam.updateProjectionMatrix()}
let tourne;
function entreMaquette(z){ferme();const neuve=mode!='maquette';let autre=neuve||z!=vue;mode='maquette';vue=z;if(!dispo(theme,z))theme=K.themes[0];
  const az=theme.zones[z]?.az;autre||=az!=tourne;tourne=az;// certains thèmes montrent l'arrière de la maison
  if(autre){const haut=innerWidth<innerHeight;orb.el={E:groupe[2].length>1?.40:.85,X:.46}[z]??1.12;orb.az=az??{E:-.42,X:-.30}[z]??(haut?-1.4:-.28)}
  applique(salles.find(s=>s.z==({E:'A',X:'A'}[z]??z)),true);etat();maj();recadre(autre);if(neuve||vue!='E')for(const k in Z)Z[k].position.y=vue=='E'?ECART[k]||0:0;
  if(neuve){orb.cc.copy(orb.c);orb.dd=orb.d;orb.oox=orb.ox;orb.ooy=orb.oy}}
function choisit(t){theme=t;entreMaquette(dispo(t,vue)?vue:[...'GABCX'].find(z=>dispo(t,z)))}
function vers(z,p,q,c){mode='marche';c=cam.aspect<1?null:c;E.x=p[0];E.y=p[1];E.z=J.zh[z]+p[2];cibleM=null;const h=hauteur(E.x,E.y,E.z+.1);if(h>-5)E.z=h;ici=salleDe()||salles.find(s=>s.z==z);applique(ici);E.oeil=Math.min(c?c.oeil:1.62,plafond()-E.z);E.champ=c?c.champ:champ0();E.bas=c?c.bas:0;
  const dx=q[0]-p[0],dy=q[1]-p[1],dz=J.zh[z]+q[2]-E.z-E.oeil;E.lacet=Math.atan2(-dx,dy);E.tangage=c?0:Math.atan2(dz,Math.hypot(dx,dy));E.dx=E.dy=0;prise=c?{...c,l:E.lacet,t:0,s:sortie()}:null;const i=J.views[z].findIndex(v=>v[1]==p);arret=i<0?null:{k:z+i,p:[E.x,E.y,E.lacet,E.tangage].map(v=>v.toFixed(4)).join()};etat();maj();canvas.focus({preventScroll:true})}

// cadrage : la vue remplit la place laissée libre par les panneaux
function libre(){const W=innerWidth,H=innerHeight,r=i=>$(i).hidden?null:$(i).getBoundingClientRect(),t=r('themes'),l=r('legende');
  return W>=900?[t.right+12,58,l?l.left-12:W-14,r('bas').top-8]:[6,(l||r('ou')).bottom+6,W-6,t.top-6]}
function recadre(tout=true){const W=innerWidth,H=innerHeight,[x0,y0,x1,y1]=libre();orb.ox=(x0+x1-W)/2;orb.oy=(y0+y1-H)/2;if(!tout)return;
  const P=[],coins=(b,h0,h1,m=.45)=>{for(const x of[b[0]-m,b[2]+m])for(const y of[b[1]-m,b[3]+m])for(const h of[h0,h1])P.push(V3(x,h,-y))};
  if(vue=='X'){coins([-1,-1,11,7.8],0,J.toit[2],0);coins([-.5,-4,17,11.5],0,.5,0)}else for(const z of zonesVues())for(const s of salles)if(s.z==z&&!s.ext){const h=J.zh[z]+(vue=='E'?ECART[z]:0);if(z=='C'){coins(s.b,h,h+1.1);coins([4,s.b[1],6,s.b[3]],h,h+2.75,0)}else coins(s.b,h,h+2.65)}
  const k=Math.tan(cam.fov*Math.PI/360)*.95,ty=k*(y1-y0)/H,tx=k*cam.aspect*(x1-x0)/W,dir=V3(-Math.sin(orb.az)*Math.cos(orb.el),Math.sin(orb.el),Math.cos(orb.az)*Math.cos(orb.el)),dr=V3(Math.cos(orb.az),0,Math.sin(orb.az)),ha=dir.clone().cross(dr),c=new T.Box3().setFromPoints(P).getCenter(orb.c),q=V3();
  for(let i=0;i<4;i++){let d=3,a=[9,-9,9,-9];for(const p of P){q.copy(p).sub(c);d=Math.max(d,q.dot(dir)+Math.max(Math.abs(q.dot(dr))/tx,Math.abs(q.dot(ha))/ty))}
    for(const p of P){q.copy(p).sub(c);const w=d-q.dot(dir),x=q.dot(dr)/w/tx,y=q.dot(ha)/w/ty;a=[Math.min(a[0],x),Math.max(a[1],x),Math.min(a[2],y),Math.max(a[3],y)]}
    orb.d=d;if(i<3)c.addScaledVector(dr,(a[0]+a[1])/2*tx*d).addScaledVector(ha,(a[2]+a[3])/2*ty*d)}}

// ---------- panneaux ----------
// espaces insécables : ponctuation double, guillemets, nombre et unité
const typo=s=>String(s).replace(/ (?=[;:!?»])/g,'\u00a0').replace(/« /g,'«\u00a0').replace(/(\d) (?=(?:m[²³]?|cm|kg|L|kW)(?!\p{L}))/gu,'$1\u00a0');
const cree=(t,txt,parent,cls)=>{const e=document.createElement(t);if(txt!=null)e.textContent=typo(txt);if(cls)e.className=cls;parent?.append(e);return e};
const boutons=(p,L,f)=>L.map(([k,n,...v])=>{const b=cree('button',n,p);b.onclick=()=>f(k,...v);return[k,b,...v]});
const bEtages=[...boutons($('bas'),ETAGES,z=>mode=='marche'?vers(z,...J.views[z][0].slice(1)):entreMaquette(z)).map(b=>[...b.slice(0,2),'']),
 ...boutons($('bas'),[DEHORS],z=>vers(z,...J.views[z][0].slice(1))).map(b=>[...b.slice(0,2),'marche']),...boutons($('bas'),[ECLATEE,TOUT],z=>entreMaquette(z)).map(b=>[...b.slice(0,2),'maquette'])];
const bThemes=boutons($('themes'),K.themes.map(t=>[t,t.nom]),choisit);
function maj(){const m=mode=='marche';document.body.classList.toggle('marche',m);$('bmaq').textContent=m?'Maquette':'Visiter';
  for(const[z,b,quand]of bEtages){b.hidden=!!quand&&quand!=mode;b.setAttribute('aria-pressed',z==(m?zoneDe():vue))}
  $('themes').hidden=m;for(const[t,b]of bThemes){b.setAttribute('aria-pressed',t==theme);if(t==theme&&!m&&innerWidth<900)b.scrollIntoView({inline:'center',block:'nearest'})}
  legende();etiquettes();
  $('piece').textContent=m?ici.n:vue=='X'?'La maison':vue=='E'?groupe==GROUPES[0]?'Vue éclatée':groupe[1]:ETAGES.find(e=>e[0]==vue)[2].split(',')[0];
  $('etage').textContent=m?nomEtage(zoneDe()):vue=='X'?TOUT[2]:vue=='E'?{maison:ECLATEE[2],l1:'1er étage',l2:'2e étage et combles',commun:'Rez-de-chaussée'}[groupe[0]]:ETAGES.find(e=>e[0]==vue)[2].split(', ')[1].replace(/^./,c=>c.toUpperCase())}
function legende(){const p=$('legende'),zs=zonesVues().filter(z=>theme.zones[z]),bref=theme.id=='amenagee'&&innerWidth<900;p.hidden=mode=='marche'||vue!='E'&&(!zs.length&&!theme.aide||bref);if(p.hidden)return;
  p.replaceChildren();p.scrollTop=0;
  if(vue=='E'){const g=cree('div',null,p,'choix ligne');for(const q of GROUPES){const b=cree('button',q[1],g);b.setAttribute('aria-pressed',q==groupe);b.onclick=()=>{groupe=q;orb.el=q[2].length>1?.40:.85;etat();maj();recadre()}}if(bref)return}
  cree('h2',theme.id=='amenagee'?'En bref':theme.nom,p);if(theme.aide&&(vue=='E'||!theme.zones[vue]?.texte||theme.id=='verifier'))cree('p',theme.aide,p);
  const dits=new Set;for(const z of zs){const t=theme.zones[z].texte;if(!t||dits.has(t))continue;dits.add(t);const q=cree('p',null,p);const[a,b]=t.split(' : ');if(b){cree('b',a+' : ',q);q.append(b)}else{if(vue=='E')cree('b',ETAGES.find(e=>e[0]==z)[1]+' : ',q);q.append(t)}}
  if(theme.id=='evolution'){const g=cree('div',null,p,'choix');for(const u of theme.zones.G.usages){const b=cree('button',u.nom,g);b.setAttribute('aria-pressed',u.id==usage);b.onclick=()=>{usage=u.id;etat();maj();recadre(false)};if(u.id==usage)p.append(cree('p',u.travaux))}}
  const l=new Map;for(const z of zs)for(const[c,t]of theme.zones[z].legende)l.set(t,c);if(l.size&&!(theme.id=='evolution'&&usage=='skis')){const u=cree('ul',null,p);for(const[t,c]of l){const i=cree('li',null,u);cree('i',null,i).style.background=c;i.append(typo(t))}}
  for(const z of zs)for(const[c,t,d]of theme.zones[z].points||[]){const i=cree('div',null,p,'point');cree('i',null,i).style.background=c;cree('b',t,i);cree('p',d,i)}}

// ---------- étiquettes ----------
const ETQ=[],virgule=v=>v.toFixed(1).replace('.',','),v3=V3();let tri=0;
function pose1(z,p,titre,detail,cls=''){const e=cree('div',titre,$('ets'),'et'+cls);if(detail)cree('small',detail,e);ETQ.push({e,z,p,fixe:!!cls})}
function etiquettes(){$('ets').replaceChildren();ETQ.length=0;tri=0;if(mode=='marche')return;
  if(vue=='E')for(const[z,,t]of ETAGES.filter(e=>zonesVues().includes(e[0]))){const[a,b]=t.split(', ');pose1(z,V3(-.7,J.zh[z]+1.2,-3.5),a,b.replace(/^./,c=>c.toUpperCase()))}
  else if(theme.fantome==0){if(vue!='X')for(const s of salles.filter(s=>s.z==vue&&!s.ext).sort((a,b)=>(K.aires[a.id][0]+99)%99.6-(K.aires[b.id][0]+99)%99.6)){const[a,h]=K.aires[s.id],b=s.grand;pose1(s.z,V3((b[0]+b[2])/2,J.zh[s.z]+.9,-(b[1]+b[3])/2),s.n,virgule(a)+' m²'+(h&&a-h>.3?`, ${virgule(h)} debout`:''))}}
  else for(const e of elements(vue)){if(e[0]=='t')pose1(vue,P3(e[1],e[2],e[3]),e[4],e[5]);else if(e[0]=='c')pose1(vue,P3((e[1]+e[4])/2,(e[2]+e[5])/2,(e[3]+e[6])/2),e[7],'',' cote')}
  for(const q of ETQ){q.w=q.e.offsetWidth/2+2;q.h=q.e.offsetHeight/2+1}}
function placeEtiquettes(t){const W=innerWidth,H=innerHeight,refait=t-tri>140||!tri,pris=[];if(refait)tri=t||1;cam.updateMatrixWorld();
  for(const q of ETQ){v3.copy(q.p);v3.y+=Z[q.z].position.y;v3.project(cam);const x=(v3.x*.5+.5)*W,y=(.5-v3.y*.5)*H;if(refait){const k=v3.z<1?(q.fixe?[0]:[0,-1,1,-2,2]).find(k=>!pris.some(p=>Math.abs(p[0]-x)<p[2]+q.w&&Math.abs(p[1]-y-k*2.1*q.h)<p[3]+q.h)):null;q.e.style.opacity=k==null?0:1;if(k!=null){q.dy=k*2.1*q.h;pris.push([x,y+q.dy,q.w,q.h])}}
    q.e.style.transform=`translate(${x}px,${y+(q.dy||0)}px) translate(-50%,-50%)`}}

for(const[z,,t]of[...ETAGES,DEHORS]){cree('h2',t,$('pieces'));for(const v of J.views[z])cree('button',v[0],$('pieces')).onclick=()=>{vers(z,...v.slice(1));ferme()}}
for(const w=document.createTreeWalker($('infos'),4);w.nextNode();)w.currentNode.data=typo(w.currentNode.data);
for(const t of K.indicateurs){const d=cree('details',null,$('bilan'));d.open=t.titre=='Maison';cree('summary',t.titre,d);const q=cree('table',null,d),h=cree('tr',null,cree('thead',null,q));for(const n of['','Avant','Après'])cree(n?'td':'th',n,h);
  const b=cree('tbody',null,q);for(const[n,...v]of t.lignes){const l=cree('tr',null,b);cree('th',n,l).scope='row';for(const x of v)cree('td',x,l)}}
const PAN=[['pieces','bpie'],['infos','binf']];
function ferme(){for(const[p,b]of PAN){$(p).hidden=true;$(b).setAttribute('aria-expanded',false)}}
for(const[p,b]of PAN)$(b).onclick=()=>{const o=$(p).hidden;ferme();$(p).hidden=!o;$(b).setAttribute('aria-expanded',o)};
$('bmaq').onclick=()=>{ferme();if(mode=='marche')entreMaquette(zoneDe());else{const z=vue=='E'?'A':vue;vers(z,...J.views[z][0].slice(1))}};
async function saison(){const n=+neige;cieux[n]??=lointain(await tex('ciel_n','jpg'));if(n!=neige)return;ombres(0,1);dome.material.uniforms.t.value=cielEnv.material.uniforms.t.value=cieux[n];
  for(const k in sondes){sondes[k].rt.dispose();delete sondes[k]}applique(mode=='marche'?ici:salles.find(s=>s.z==({E:'A',X:'A'}[vue]??vue)),mode!='marche')} // les reflets suivent la saison
$('bnei').onclick=()=>{neige=!neige;$('bnei').setAttribute('aria-pressed',neige);saison();if(mode=='maquette'&&vue!='X'){theme=K.themes[0];entreMaquette('X')}else etat()};

// ---------- commandes ----------
const T_={},CODES={KeyW:'av',ArrowUp:'av',KeyS:'re',ArrowDown:'re',KeyA:'ga',ArrowLeft:'tg',KeyD:'dr',ArrowRight:'td',ShiftLeft:'vite',ShiftRight:'vite'};
addEventListener('keydown',e=>{if(e.target.closest?.('button')&&(e.code=='Space'||e.code=='Enter'))return;if(CODES[e.code]){T_[CODES[e.code]]=1;cibleM=null;e.preventDefault()}if(e.code=='Escape')ferme();
  if(e.code=='KeyE'&&mode=='marche'){let k=null,d=1.6;for(const p of portes){const q=Math.hypot((p.r[0]+p.r[2])/2-E.x,(p.r[1]+p.r[3])/2-E.y);if(q<d&&Math.abs(p.r[4]-E.z)<.6){d=q;k=p.door}}k&&bascule(k)}});
addEventListener('keyup',e=>{if(CODES[e.code])T_[CODES[e.code]]=0});addEventListener('blur',()=>{for(const k in T_)T_[k]=0});
let cibleM=null;const pts=new Map;let depart=null,pince=0;
const zoome=f=>{orb.d=Math.max(3,Math.min(60,orb.d*f))};
function glisse(dx,dy){const k=2*orb.d*Math.tan(cam.fov*Math.PI/360)/innerHeight,s=Math.sin(orb.az),c=Math.cos(orb.az),v=dy*k/Math.max(.35,Math.sin(orb.el));orb.c.x+=-c*dx*k+s*v;orb.c.z+=-s*dx*k-c*v}
canvas.addEventListener('contextmenu',e=>e.preventDefault());
canvas.addEventListener('pointerdown',e=>{canvas.setPointerCapture(e.pointerId);pts.set(e.pointerId,[e.clientX,e.clientY,e.button==2||e.shiftKey]);depart=pts.size==1&&!e.button?[e.clientX,e.clientY,performance.now()]:null;ferme();fini()});
canvas.addEventListener('pointermove',e=>{const p=pts.get(e.pointerId);if(!p)return;const dx=e.clientX-p[0],dy=e.clientY-p[1];
  if(mode=='marche'){const k=(tactile?.0052:.0036);E.lacet+=dx*k;E.tangage=Math.max(-1.35,Math.min(1.35,E.tangage+dy*k))}
  else if(pts.size==2)glisse(dx/2,dy/2);else if(p[2])glisse(dx,dy);else{orb.az-=dx*.006;orb.el=Math.max(.06,Math.min(1.54,orb.el+dy*.005))}
  p[0]=e.clientX;p[1]=e.clientY;if(depart&&Math.hypot(e.clientX-depart[0],e.clientY-depart[1])>8)depart=null;
  if(mode!='marche'&&pts.size==2){const[a,b]=[...pts.values()],d=Math.hypot(a[0]-b[0],a[1]-b[1]);if(pince)zoome(pince/d);pince=d}});
const leve=e=>{pts.delete(e.pointerId);pince=0;if(depart&&e.type=='pointerup'&&performance.now()-depart[2]<350)clic(e.clientX,e.clientY);depart=null};
canvas.addEventListener('pointerup',leve);canvas.addEventListener('pointercancel',leve);
canvas.addEventListener('wheel',e=>{e.preventDefault();if(mode!='marche')zoome(Math.exp(e.deltaY*.001));else avance(-Math.sin(E.lacet)*-e.deltaY*.0016,Math.cos(E.lacet)*-e.deltaY*.0016)},{passive:false});
const ray=new T.Raycaster;
function clic(x,y){ray.setFromCamera(new T.Vector2(x/innerWidth*2-1,1-y/innerHeight*2),cam);
  const vu=o=>{for(;o;o=o.parent)if(!o.visible)return false;return true};
  const h=ray.intersectObjects(S.children,true).filter(i=>i.object!==dome&&i.object!==cielEnv&&vu(i.object));if(!h.length)return;
  let o=h[0].object;if(o.userData.vitre&&!o.parent.userData.porte&&h[1])o=(h.splice(0,1),h[0].object);
  if(mode!='marche'){const p=h[0].point,z=[...'GABCX'].find(k=>{for(let q=o;q;q=q.parent)if(q===Z[k])return true});if(!z)return;if(vue=='E'){entreMaquette(z);return}
    const b=z=='X'?p.y:J.zh[z];for(const[ax,ay]of[[0,0],[.4,0],[-.4,0],[0,.4],[0,-.4]]){const X=p.x+ax,Y=-p.z+ay,s=hauteur(X,Y,b+(z=='X'?.05:.15));if(s>-5&&Math.abs(s-b)<.6&&!touche(X,Y,s)){
      const r=salles.filter(s=>s.z==z).find(s=>s.rects.some(q=>X>q[0]&&X<q[2]&&Y>q[1]&&Y<q[3])),c=r&&[(r.grand[0]+r.grand[2])/2,(r.grand[1]+r.grand[3])/2],q=c&&Math.hypot(c[0]-X,c[1]-Y)>.7?c:[X+Math.sin(orb.az),Y+Math.cos(orb.az)];vers(z,[X,Y,z=='X'?s:s-b],[...q,(z=='X'?s:0)+1.2]);return}}return}
  if(o.parent.userData.porte&&h[0].distance<4.5){bascule(o.parent.userData.porte);return}
  const p=h[0].point;cibleM=[p.x,-p.z,0]}
const st=$('stick'),bout=st.firstElementChild;let J2=[0,0],sid=null;
const jm=e=>{const b=st.getBoundingClientRect();let x=(e.clientX-b.left-58)/46,y=(e.clientY-b.top-58)/46;const l=Math.hypot(x,y);if(l>1){x/=l;y/=l}J2=[x,y];bout.style.transform=`translate(${x*34}px,${y*34}px)`};
st.addEventListener('pointerdown',e=>{sid=e.pointerId;st.setPointerCapture(sid);jm(e);cibleM=null;fini()});st.addEventListener('pointermove',e=>e.pointerId===sid&&jm(e));
for(const t of['pointerup','pointercancel'])st.addEventListener(t,()=>{sid=null;J2=[0,0];bout.style.transform=''});
$('aide').textContent=tactile?'Rond à gauche pour marcher, glissez pour regarder, touchez une porte pour l’ouvrir':'Glissez pour regarder, flèches ou ZQSD pour marcher, cliquez sur le sol ou une porte';
let aideT=0;const fini=()=>{if(!aideT)aideT=setTimeout(()=>{$('aide').style.opacity=0},tactile?2500:4000)};

// ---------- boucle ----------
function taille(){frais=3;R.setSize(innerWidth,innerHeight,false);cam.aspect=innerWidth/innerHeight;if(cam.aspect<1)prise=null;cam.fov=mode=='marche'?E.champ:champ0();cam.updateProjectionMatrix();if(mode!='marche'){maj();recadre()}}
addEventListener('resize',taille);document.addEventListener('visibilitychange',()=>{frais=3});
let av=performance.now(),lent=0,vx=0,vy=0,bouge=false,tOmbre=0;
const EXPO={G:5.4,A:5.3,B:5.3,C:5.4,X:1.35}; // J.ev y ajoute l'adaptation aux pièces sombres (sortie.py)
function pas(dt,t){const vite=k=>Math.min(1,dt*k);let gi=1,ge=1,fa=0;coupe.value=mode=='maquette'&&vue!='X'?1:0;plat.value=coupe.value&&!theme.meubles?1:0;soleil.value=mode=='maquette'&&vue=='E'?0:1;RG.ext.coupe.value=mode=='maquette'&&vue=='X'?1:0;
  if(mode=='marche'){
    E.lacet+=((T_.tg||0)-(T_.td||0))*1.9*dt;let a=(T_.av||0)-(T_.re||0)-J2[1],b=(T_.dr||0)-(T_.ga||0)+J2[0];
    if(a||b)cibleM=null;const s=Math.sin(E.lacet),c=Math.cos(E.lacet);let wx=-s*a+c*b,wy=c*a+s*b;
    if(cibleM){const dx=cibleM[0]-E.x,dy=cibleM[1]-E.y,d=Math.hypot(dx,dy);if(d<.25||cibleM[2]>.5)cibleM=null;else{wx=dx/d;wy=dy/d}}
    const l=Math.hypot(wx,wy),v=T_.vite?3:1.75;if(l>1){wx/=l;wy/=l}const k=1-Math.exp(-dt*11);vx+=(wx*v-vx)*k;vy+=(wy*v-vy)*k;
    if(Math.hypot(vx,vy)>.01){const X=E.x,Y=E.y;avance(vx*dt,vy*dt);if(cibleM&&Math.hypot(E.x-X,E.y-Y)<.3*Math.hypot(vx,vy)*dt)cibleM[2]+=dt}
    if(prise&&(a||b||cibleM||E.lacet!=prise.l||E.tangage!=prise.t)){if(prise.s){E.dx=E.x-prise.s[0];E.dy=E.y-prise.s[1];[E.x,E.y]=prise.s}prise=null}
    E.dx*=1-vite(5);E.dy*=1-vite(5);if(Math.abs(E.dx)+Math.abs(E.dy)<.002)E.dx=E.dy=0;
    if(!prise&&E.bas){const g=v=>Math.atan(2*v*Math.tan(E.champ*Math.PI/360)),n=Math.abs(E.bas)<.0015?0:E.bas*(1-vite(4));E.tangage-=g(E.bas)-g(n);E.bas=n} // le décentrement devient une inclinaison du regard
    const f0=prise?prise.champ:champ0();E.champ=Math.abs(f0-E.champ)<.02?f0:E.champ+(f0-E.champ)*vite(4);cam.fov=E.champ;decale();cam.updateProjectionMatrix();
    const cible=Math.min(prise?prise.oeil:1.62,plafond()-E.z);E.oeil+=(Math.max(.8,cible)-E.oeil)*vite(prise?9:4);
    E.pz=(E.pz==null||Math.abs(E.pz-E.z)>1)?E.z:E.pz+(E.z-E.pz)*vite(12);
    cam.position.set(E.x+E.dx,Math.min(E.pz+E.oeil,E.z+Math.max(.8,plafond()-E.z)+.03),-E.y-E.dy);cam.rotation.set(E.tangage,E.lacet,0);
    const n=salleDe();if(n&&n!==ici){ici=n;applique(n);montre(zoneDe());maj()}
    expoC=EXPO[zoneDe()]*2**((J.ev[ici.id]||0)+(prise&&prise.ev||0));if(ici.ext)gi=1.7;else ge=.32;dome.material.uniforms.g.value=ici.ext?1.3:1.75;
  }else{orb.cc.lerp(orb.c,vite(8));orb.dd+=(orb.d-orb.dd)*vite(8);orb.oox+=(orb.ox-orb.oox)*vite(8);orb.ooy+=(orb.oy-orb.ooy)*vite(8);cam.setViewOffset(innerWidth,innerHeight,-orb.oox,-orb.ooy,innerWidth,innerHeight);
    const e=orb.el,h=vue!='X'||e>1.1?'':Object.keys(voisins).filter(k=>{const c=voisins[k].getCenter(v3),x=c.x-5,z=c.z+3.5;return Math.cos(orb.az)*z-Math.sin(orb.az)*x>.6*Math.hypot(x,z)}).join();if(h!=ecartes){ecartes=h;etat()}
    cam.position.set(orb.cc.x-Math.sin(orb.az)*Math.cos(e)*orb.dd,orb.cc.y+Math.sin(e)*orb.dd,orb.cc.z+Math.cos(orb.az)*Math.cos(e)*orb.dd);cam.lookAt(orb.cc);expoC=vue=='X'?.95:6.6;fa=theme.fantome;
    for(const k in ECART)Z[k].position.y+=((vue=='E'?ECART[k]:0)-Z[k].position.y)*vite(7);placeEtiquettes(t)}
  expo+=(expoC-expo)*vite(3.5);R.toneMappingExposure=expo;RG.int.gain.value+=(gi-RG.int.gain.value)*vite(3.5);RG.ext.gain.value+=(ge-RG.ext.gain.value)*vite(3.5);fade.value+=(fa-fade.value)*vite(9);dome.position.copy(cam.position);
  for(const k in DY){const d=DY[k];if(d.t!==d.cible){d.t+=Math.sign(d.cible-d.t)*Math.min(Math.abs(d.cible-d.t),dt*2.2);pose(d);bouge=true}}
  if(bouge&&(t-tOmbre>70||!Object.values(DY).some(d=>d.t!==d.cible))){bouge=false;tOmbre=t;ombres(0)}
  for(const m of miroirs)m.visible=mode=='marche'&&enVue(m);
}
// au repos, rien n'est redessiné : l'image ne change que si la caméra, une porte, l'exposition ou l'affichage changent
let vu0=-1;
function empreinte(){let h=0;const a=v=>{h=(h*31+Math.round(v*2e4)+9e6)%4294967291},{position:p,quaternion:q}=cam;
  for(const v of[p.x,p.y,p.z,q.x,q.y,q.z,q.w,cam.fov,E.bas,orb.oox/50,orb.ooy/50,expo,RG.int.gain.value,RG.ext.gain.value,fade.value,coupe.value,plat.value,dome.material.uniforms.g.value])a(v);
  for(const k in DY)a(DY[k].t);for(const k in ECART)a(Z[k].position.y);return h}
// caméra arrêtée : vues décalées d'une fraction de pixel, moyennées (bords nets, ombres sans grain)
const REPOS={n:0,max:tactile?0:20,s:new T.Scene,c:new T.OrthographicCamera(-1,1,1,-1,0,1)};
{const plein=(u,opt)=>{const m=new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({uniforms:{t:{value:null},a:{value:1}},vertexShader:'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}',fragmentShader:'uniform sampler2D t;uniform float a;varying vec2 u;void main(){gl_FragColor=vec4(texture2D(t,u).rgb,a);}',depthTest:false,depthWrite:false,...opt}));m.frustumCulled=false;m.visible=false;REPOS.s.add(m);return m};REPOS.q=plein(0,{transparent:true});REPOS.f=plein(1,{})}
const halton=(i,b)=>{let f=1,r=0;for(;i;i=Math.floor(i/b)){f/=b;r+=f*(i%b)}return r-.5};
function repos(){const W=canvas.width,H=canvas.height,k=++REPOS.n;if(REPOS.t?.image.width!=W||REPOS.t.image.height!=H){REPOS.t?.dispose();REPOS.a?.dispose();REPOS.t=new T.FramebufferTexture(W,H);REPOS.t.colorSpace=T.NoColorSpace;REPOS.a=new T.WebGLRenderTarget(W,H,{type:T.HalfFloatType,depthBuffer:false})}
  decale(halton(k,2),halton(k,3));phase.value=k*.61803;R.render(S,cam);decale();cam.updateProjectionMatrix();phase.value=0;R.copyFramebufferToTexture(REPOS.t);
  const ac=R.autoClear;R.autoClear=false;REPOS.q.visible=true;REPOS.q.material.uniforms.t.value=REPOS.t;REPOS.q.material.uniforms.a.value=1/k;R.setRenderTarget(REPOS.a);R.render(REPOS.s,REPOS.c);R.setRenderTarget(null);REPOS.q.visible=false;
  REPOS.f.visible=true;REPOS.f.material.uniforms.t.value=REPOS.a.texture;R.render(REPOS.s,REPOS.c);REPOS.f.visible=false;R.autoClear=ac}
// images calculées à l'avance (pipeline/photos.py) aux points de vue : posées sur la vue 3D, même cadrage, elles s'effacent dès que l'on bouge
const PH=J.photos||{},photo=$('photo');let arret=null,posee=null;
function photos(){const ok=mode=='marche'&&prise&&arret&&PH[arret.k]&&!neige&&cam.aspect>1&&arret.p==[E.x,E.y,E.lacet,E.tangage].map(v=>v.toFixed(4)).join()&&!Object.values(DY).some(d=>d.cible!=(d.o?1:0)),k=ok?arret.k:null;if(k==posee)return;posee=k;
  if(!k){photo.classList.remove('la');return}
  const im=new Image;im.onload=()=>{if(posee!=k)return;photo.src=im.src;photo.classList.toggle('bords',innerWidth/innerHeight>im.width/im.height);photo.classList.add('la')};im.src=PH[k]}
function boucle(t){const dt=Math.min(.05,(t-av)/1000);const brut=t-av;av=t;if(!window.__fige){pas(dt,t);const e=empreinte();if(e!=vu0){vu0=e;frais=3}if(frais>0){frais--;REPOS.n=0;R.render(S,cam)}else if(mode=='marche'&&REPOS.n<REPOS.max&&!document.hidden)repos();photos()
  if(brut<400){lent=lent*.96+brut*.04;if(lent>27&&ratio>1&&t>6000){ratio=Math.max(1,ratio-.25);R.setPixelRatio(ratio);taille();lent=16}}}
  requestAnimationFrame(boucle)}
canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();$('load').classList.remove('off');$('msg').textContent='L’affichage 3D s’est interrompu. Rechargez la page.'});
taille();ombres(0,1);vers('A',...J.views.A[0].slice(1));expo=expoC=EXPO.A;RG.ext.gain.value=.32;
window.V={E,ombres,soleils,RG,EXPO,repos,REPOS,SC,vers,entreMaquette,choisit,pas,R,S,cam,Z,DY,bascule,avance,touche,hauteur,orb,maj,recadre,J,K,T,salles,get theme(){return theme},get ici(){return ici},neige:v=>{if(v!=neige)$('bnei').click()}};
pas(.016,0);R.compile(S,cam);R.render(S,cam);$('bar').style.width='100%';$('load').classList.add('off');setTimeout(()=>$('load')?.remove(),900);setTimeout(fini,6000);
requestAnimationFrame(t=>{av=t;boucle(t)});
