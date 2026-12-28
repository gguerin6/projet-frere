import * as T from 'three';
import {Reflector} from 'three/addons/objects/Reflector.js';
addEventListener('unhandledrejection',e=>{console.error(e.reason);const m=document.getElementById('msg');if(m)m.textContent='Le chargement a échoué. Vérifiez la connexion puis rechargez la page.'});
const $=i=>document.getElementById(i),tactile=matchMedia('(pointer:coarse)').matches,PLAGE={int:2,ext:4}; // lumière maximale des cartes, dedans et dehors (PLAGES de pipeline/lumiere.py)
const ETAGES=[['G','RDC','Rez-de-chaussée, commun'],['A','1er','1er étage, logement 1'],['B','2e','2e étage, logement 2'],['C','Combles','Combles, logement 2']];
const DEHORS=['X','Dehors','Extérieur'],ECLATEE=['E','Éclatée','Les quatre niveaux'],TOUT=['X','Tout','Façades et abords'];
const GROUPES=[['maison','Maison','GABC'],['l1','Logement 1','A'],['l2','Logement 2','BC'],['commun','Commun','G']]; // ce que montre la vue éclatée
const nomEtage=z=>[...ETAGES,DEHORS].find(e=>e[0]==z)[2];

// ---------- retouches des shaders : lumière précalculée, grisé des vues à thème ----------
const SC=T.ShaderChunk;
SC.tonemapping_pars_fragment=SC.tonemapping_pars_fragment.replace('color = AgXOutsetMatrix * color;','color=pow(max(color,0.),vec3(1.6));{float l=dot(color,vec3(.2126,.7152,.0722));color=l+(color-l)*1.1;}\ncolor = AgXOutsetMatrix * color;'); // même courbe dans pipeline/photos.py
const V3=(x=0,y=0,z=0)=>new T.Vector3(x,y,z),fade={value:0},coupe={value:0},plat={value:0},soleil={value:1},phase={value:0},cadres={value:[V3(1,1,1),V3(1,1,1)]};
// coupe : en maquette, ce que la lumière n'atteint jamais (dessus de placard, mur caché par un faux plafond) prend la teinte des murs coupés ; plat : lumière uniforme des vues sans mobilier
// deux jeux de réglages : intérieur (reflets de la pièce) et extérieur (reflets du ciel) ; gain = équilibre dedans-dehors, wb = balance des blancs ;
// soleil : part du soleil direct ; cadres : largeur, hauteur et profondeur en mètres des deux cartes d'ombre ; phase : tirage des ombres douces
// box, box2 : murs où ramener les reflets, et endroit d'où ils ont été pris ; deux, env2 : seconde prise, pour une pièce en L
const prises=()=>({deux:{value:0},env2:{value:null},...Object.fromEntries(['box','box2'].flatMap(n=>['Min','Max','Pos'].map(k=>[n+k,{value:V3()}])))});
const RG={int:{...prises(),plage:{value:PLAGE.int},gain:{value:1},wb:{value:V3(1,1,1)},fade,coupe,plat,soleil,phase,cadres},ext:{...prises(),plage:{value:PLAGE.ext},gain:{value:1},wb:{value:V3(1,1,1)},fade,coupe:{value:0},plat:{value:0},soleil,phase,cadres}};
RG.ext.wb=RG.int.wb; // un seul appareil photo : même balance des blancs dedans et dehors
// lecture bicubique des cartes de lumière : efface les paliers de 8 bits et les blocs de compression sur les murs unis
const BICUBIQUE=`
#ifdef USE_LIGHTMAP
vec4 lumiere(sampler2D t,vec2 uv){vec2 s=vec2(textureSize(t,0)),dx=dFdx(uv)*s,dy=dFdy(uv)*s;float n=.5*log2(max(dot(dx,dx),dot(dy,dy)));if(${tactile}||n>0.)return textureLod(t,uv,clamp(n,0.,1.)); // plus réduite, l'image mêlerait la lumière des surfaces voisines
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
// enduits : légères inégalités de teinte, à l'échelle du mètre puis de la main ; murs de façade : coulures (pas sur les plafonds), pied de mur un peu plus gris et, de près, grain du crépi
const ENDUITS={mur:[.055,0],plafond:[.035,0],teinte:[.07,0],facade:[.06,1],ocre:[.07,1],voisin:[.09,1],betonmur:[.10,0],neige:[.07,0],herbe:[.42,0],asphalte:[.22,0],trottoir:[.16,0],tole:[.10,1],voisintoit:[.16,0],terre:[.22,0]};
const BRUIT=`
float alea(vec3 p){p=fract(p*.3183099+vec3(.71,.113,.419));p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float bruit(vec3 x){vec3 p=floor(x),f=fract(x);f=f*f*(3.-2.*f);
 return mix(mix(mix(alea(p),alea(p+vec3(1.,0.,0.)),f.x),mix(alea(p+vec3(0.,1.,0.)),alea(p+vec3(1.,1.,0.)),f.x),f.y),mix(mix(alea(p+vec3(0.,0.,1.)),alea(p+vec3(1.,0.,1.)),f.x),mix(alea(p+vec3(0.,1.,1.)),alea(p+vec3(1.)),f.x),f.y),f.z);}
`;
// reflet ramené aux murs de la pièce, au lieu d'être vu à l'infini ; dans une pièce en L, les deux prises se fondent à la jonction
const PRISE=`#include <envmap_physical_pars_fragment>
uniform vec3 boxMin,boxMax,boxPos,box2Min,box2Max,box2Pos;uniform sampler2D env2;uniform float deux;
vec3 ramene(vec3 r,vec3 m,vec3 n,vec3 p){vec3 c=max((n-vWP)/r,(m-vWP)/r);float d=min(min(c.x,c.y),c.z);return d>0.?normalize(vWP+r*d-p):r;}
float ecart(vec3 m,vec3 n){return length(max(max(m-vWP,vWP-n),0.).xz);}
float suite(vec3 r,vec3 m,vec3 n,vec3 k,vec3 l){vec3 c=max((n-vWP)/r,(m-vWP)/r),h=vWP+r*max(0.,min(min(c.x,c.y),c.z));return 1.-smoothstep(.05,.35,length(max(max(k-h,h-l),0.)));} // le rayon sort-il d'une partie dans l'autre ?
vec3 reflet(vec3 r,float u,bool mur){float w=deux*smoothstep(-.4,.4,ecart(boxMin,boxMax)-ecart(box2Min,box2Max));vec3 c=vec3(0.);
  if(mur&&deux>.5)w=mix(suite(r,boxMin,boxMax,box2Min,box2Max),1.-suite(r,box2Min,box2Max,boxMin,boxMax),w);
  if(w<1.)c+=(1.-w)*textureCubeUV(envMap,mur?ramene(r,boxMin,boxMax,boxPos):r,u).rgb;
  if(w>0.)c+=w*textureCubeUV(env2,mur?ramene(r,box2Min,box2Max,box2Pos):r,u).rgb;return c;}
`,EPROUVE='radiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness );';
const PRE_SOL=new T.Vector3(0,.28,1),NEUTRE=new T.Vector3(1,1,1); // herbe : aucun reflet ; sol assombri au pied des brins, près de la maison puis au loin
const FEUILLES=/_leaves|potted_plant_04/; // une feuille n'a pas d'épaisseur : elle se voit des deux côtés, plus sombre de dos
function patch(m,vtx,ext,nom){const enduit=ENDUITS[nom],dos={value:FEUILLES.test(nom)?.8:1},force={value:enduit?.[0]??0},pre={value:nom=='herbe'?PRE_SOL:nom=='brins'?new T.Vector3(0,1,1):/^auto/.test(nom)?new T.Vector3(2.2,1,1):NEUTRE}; // ce sont des réglages : tous les enduits partagent le même programme
  m.onBeforeCompile=s=>{
    Object.assign(s.uniforms,RG[ext?'ext':'int'],{force,pre,dos});
    for(const c of['vertex','fragment'])s[c+'Shader']=s[c+'Shader'].replace(`#include <uv_pars_${c}>`,SC['uv_pars_'+c].replace('varying vec2 vLightMapUv','centroid varying vec2 vLightMapUv')); // jamais lue hors de la surface, même au bord d'un pixel
    s.vertexShader=s.vertexShader.replace('#include <common>',`#include <common>\nvarying vec3 vWP;varying float vH;${vtx?'attribute vec3 vl;varying vec3 vL;':''}`)
      .replace('#include <project_vertex>',`#include <project_vertex>\nvWP=(modelMatrix*vec4(transformed,1.)).xyz;vH=position.y-(position.y>8.6?8.72:position.y>5.75?5.8:position.y>2.85?2.9:0.);${vtx?'vL=vl;':''}`);
    s.fragmentShader=s.fragmentShader.replace('#include <common>',`#include <common>\nvarying vec3 vWP;varying float vH;uniform vec3 wb,pre,cadres[2];uniform float plage,gain,fade,coupe,plat,soleil,phase,force,dos;${vtx?'varying vec3 vL;':''}${enduit?BRUIT:''}\n#define NTIR ${tactile?10:18}`)
      .replace('#include <shadowmap_pars_fragment>',SC.shadowmap_pars_fragment+OMBRE)
      .replace('#include <color_fragment>',`#include <color_fragment>${enduit?`\n{float n=bruit(vWP*.9)*.45+bruit(vWP*3.7)*.33+bruit(vWP*17.)*.22;diffuseColor.rgb*=(1.+force*(n-.5)*2.*(1.-plat))*mix(mix(pre.y,pre.z,smoothstep(15.,75.,distance(vWP.xz,vec2(5.,-3.5)))),mix(.5,1.,pre.x),plat);${enduit[1]?'vec3 pl=cross(dFdx(vWP),dFdy(vWP));float c=bruit(vec3(vWP.x*7.,vWP.y*.55,vWP.z*7.))*bruit(vec3(vWP.x*1.3,vWP.y*.3,vWP.z*1.3))*(1.-smoothstep(.1,.5,abs(pl.y)/max(length(pl),1e-12)));diffuseColor.rgb*=1.-.09*smoothstep(.22,.62,c)-.13*(1.-smoothstep(-.4,1.1,vWP.y))*(.6+.8*n);float px=length(dFdx(vWP))+length(dFdy(vWP));diffuseColor.rgb*=1.+.26*(bruit(vWP*78.)*.6+bruit(vWP*190.)*.4-.5)*(1.-smoothstep(.003,.016,px));':''}}`:''}`)
      .replace('#include <lights_physical_fragment>',SC.lights_physical_fragment+'\nmaterial.specularColor*=pre.x;material.specularF90*=min(pre.x,1.);')
      .replace('#include <lightmap_pars_fragment>',SC.lightmap_pars_fragment+BICUBIQUE)
      .replace('#include <envmap_physical_pars_fragment>',PRISE)
      .replace('#include <lights_fragment_maps>',SC.lights_fragment_maps.replace('texture2D( lightMap, vLightMapUv )','lumiere( lightMap, vLightMapUv )').replace('iblIrradiance += getIBLIrradiance( geometryNormal );','')
        .replace(EPROUVE,`{const vec3 y=vec3(.3,.6,.1);float u=material.roughness,c=max(dot(reflet(inverseTransformDirection(geometryNormal,viewMatrix),1.,false),y),1e-4),e=max(dot(irradiance,y)/PI,.02*c);
          vec3 r=reflet(inverseTransformDirection(normalize(mix(reflect(-geometryViewDir,geometryNormal),geometryNormal,u*u)),viewMatrix),u,true);
          radiance+=r*min(min((.8+.3*u*u)*pow(e/c,u*u),1.),(metalnessFactor>.5?max(1.5,.004/(u*u*u*u)):max(1.,.25/(u*u*u*u)))*e/max(dot(r,y),1e-6));}`)) // la prise vaut pour le milieu de la pièce (clarté c) : un reflet flou suit la clarté d'ici (e), qu'il ne peut guère dépasser, surtout dans un métal brossé (évier, façade d'appareil), souvent en creux ou contre un mur ; réglé sur 13 images calculées
      .replace('#include <lights_fragment_begin>',`${ECLAIRE}\n${vtx?'irradiance+=vL*vL*plage*PI*(gl_FrontFacing?1.:dos);':''}`)
      .replace('#include <lights_fragment_end>',`float nuit=dot(irradiance,vec3(.333));{vec3 dl=normalize((viewMatrix*vec4(.25,.75,.6,0.)).xyz);irradiance=mix(irradiance,vec3(.62,.60,.57)*(.72+.45*dot(nonPerturbedNormal,dl)),plat)*clamp(1.+dot(normal-nonPerturbedNormal,dl)*.95,.45,1.6)*gain*wb;radiance*=gain*wb*(1.-.7*plat);reflectedLight.directDiffuse*=gain*wb*(1.-plat);reflectedLight.directSpecular*=gain*wb*(1.-plat);
        vec3 a=vec3(0.),b=vec3(0.);computeMultiscattering(geometryNormal,geometryViewDir,material.specularColor,material.specularF90,material.roughness,a,b);reflectedLight.directDiffuse*=1.-max(max(a.r+b.r,a.g+b.g),a.b+b.b);iblIrradiance=irradiance;irradiance=vec3(0.);} // la part renvoyée en reflet ne l'est plus en lumière mate, comme dans les images\n#include <lights_fragment_end>`)
      .replace('#include <dithering_fragment>','#include <dithering_fragment>\n{float g=dot(gl_FragColor.rgb,vec3(.3,.59,.11));gl_FragColor.rgb=mix(gl_FragColor.rgb,(.56+.40*g)*vec3(.995,.995,.975),fade);gl_FragColor.rgb=mix(gl_FragColor.rgb,vec3(.227,.212,.196),coupe*(1.-smoothstep(.006,.03,nuit))*mix(1.,step(1.9,vH),plat));}');
  };
  m.customProgramCacheKey=()=>'p'+vtx+(enduit?'e'+enduit[1]:'');m.shadowSide=T.DoubleSide;
}

// ---------- chargement avec progression réelle ----------
let recu=0,total=1;
async function octets(...L){ // un fichier, ou plusieurs tranches mises bout à bout
  const p=(await Promise.all(L.map(async u=>{const r=await fetch(u);if(!r.ok)throw Error(u);if(!r.body)return[new Uint8Array(await r.arrayBuffer())];
    const rd=r.body.getReader(),p=[];for(;;){const{done,value}=await rd.read();if(done)return p;p.push(value);recu+=value.length;const b=$('bar');if(b)b.style.width=Math.min(100,recu/total*100)+'%'}}))).flat();
  const a=new Uint8Array(p.reduce((l,c)=>l+c.length,0));let o=0;for(const c of p){a.set(c,o);o+=c.length}return a.buffer}
const[J,K]=await Promise.all(['maison.json','calques.json'].map(f=>fetch(f).then(r=>r.json())));
total=J.poids||3e7;
const canvas=$('vue'),R=new T.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance'});
let ratio=Math.min(devicePixelRatio||1,tactile?2:1.75);R.setPixelRatio(ratio);
R.toneMapping=T.AgXToneMapping;R.outputColorSpace=T.SRGBColorSpace;
const S=new T.Scene(),cam=new T.PerspectiveCamera(72,1,.04,400);cam.rotation.order='YXZ';
const aniso=Math.min(8,R.capabilities.getMaxAnisotropy());
// ---------- accueil : la visite s'ouvre sur une photo à 360 degrés (pipeline/tours.py), affichée avant la vue 3D ; on y tourne déjà la tête pendant que la maison se charge ----------
const E={x:4.2,y:3.55,z:2.9,lacet:0,tangage:0,oeil:1.62,champ:70,bas:0,dx:0,dy:0},champ0=()=>cam.aspect<1?84:70; // y vers le nord, z altitude des pieds ; bas : décentrement vertical de l'image
// TR : on, vue à 360 degrés affichée ; pref, on visite ainsi tant que l'on n'a pas choisi de marcher ; k, point où l'on se tient ; a, opacité de la photo ; va, trajet en cours ; z, grossissement ; tex, dernières photos chargées
const TOUR=J.tours?.points||{},TR={on:false,pref:true,k:null,vu:null,a:0,va:null,z:1,s:new T.Scene,tex:new Map,liens:[]},calme=matchMedia('(prefers-reduced-motion:reduce)').matches;
{const m=TR.m=new T.Mesh(new T.BoxGeometry(2,2,2),new T.ShaderMaterial({side:T.BackSide,transparent:true,depthTest:false,depthWrite:false,uniforms:{c:{value:null},d:{value:null},a:{value:0},m:{value:0}},
  vertexShader:'varying vec3 r;void main(){r=position;gl_Position=projectionMatrix*vec4(mat3(viewMatrix)*position,1.);}',
  fragmentShader:'uniform samplerCube c,d;uniform float a,m;varying vec3 r;void main(){gl_FragColor=vec4(mix(textureCube(c,r).rgb,textureCube(d,r).rgb,m),a);}'}));m.frustumCulled=false;TR.s.add(m)}
const TU=TR.m.material.uniforms;
function photo360(k){let q=TR.tex.get(k);if(q){TR.tex.delete(k);TR.tex.set(k,q);return q}
  q=(async()=>{const f=await fetch('tours/'+k+'.webp');if(!f.ok)throw Error(f.status);const o={premultiplyAlpha:'none',colorSpaceConversion:'none'},im=await createImageBitmap(new Blob([await f.arrayBuffer()],{type:'image/webp'}),o),n=im.width,
    t=new T.CubeTexture(await Promise.all([0,1,2,3,4,5].map(i=>createImageBitmap(im,0,i*n,n,n,o))));im.close();t.colorSpace=T.NoColorSpace;t.generateMipmaps=!tactile;t.minFilter=tactile?T.LinearFilter:T.LinearMipmapLinearFilter;t.needsUpdate=true;R.initTexture(t);for(const i of t.image)i.close();return t})();
  TR.tex.set(k,q);q.catch(()=>TR.tex.delete(k));
  for(const[i,p]of[...TR.tex])if(TR.tex.size>(tactile?2:6)&&i!=k&&i!=TR.k&&i!=TR.vu){TR.tex.delete(i);p.then(t=>{if(t!==TU.c.value&&t!==TU.d.value)t.dispose()},()=>{})}
  return q}
const premier=z=>Object.keys(TOUR).find(k=>TOUR[k].z==z),DEBUT=premier('A'),chargement=$('load'),annonce=t=>{if(!accueil)$('msg').textContent=t};
let accueil=null,mains=false; // accueil : null avant, objet pendant (doigts posés, de quoi rendre la main), false une fois la visite prête ; mains : les commandes de la visite sont en place
async function ouvre360(){const q=TOUR[DEBUT],t=await photo360(DEBUT);if(accueil===false)return;TU.c.value=TU.d.value=t;TU.a.value=1;E.lacet=Math.atan2(q.p[0]-q.v[0],q.v[1]-q.p[1]);
  annonce('Glissez pour regarder, la visite se prépare');accueil={pts:new Map,fin:new AbortController,vu:'',f:0};const signal=accueil.fin.signal,D=accueil.pts;
  if(!mains){canvas.addEventListener('pointerdown',e=>{canvas.setPointerCapture(e.pointerId);D.set(e.pointerId,[e.clientX,e.clientY])},{signal});
  canvas.addEventListener('pointermove',e=>{const p=D.get(e.pointerId);if(!p)return;regarde(e.clientX-p[0],e.clientY-p[1]);p[0]=e.clientX;p[1]=e.clientY},{signal});
  for(const n of['pointerup','pointercancel'])canvas.addEventListener(n,e=>D.delete(e.pointerId),{signal})}
  const cadre=()=>{R.setSize(innerWidth,innerHeight,false);cam.aspect=innerWidth/innerHeight;cam.fov=E.champ=champ0();cam.updateProjectionMatrix();accueil.f=2},image=()=>{if(!accueil)return;requestAnimationFrame(image);const v=E.lacet+' '+E.tangage;if(v==accueil.vu&&!accueil.f)return;accueil.vu=v;if(accueil.f)accueil.f--;cam.rotation.set(E.tangage,E.lacet,0);R.render(TR.s,cam)}; // redessinée seulement quand la tête tourne
  cadre();addEventListener('resize',()=>accueil&&cadre());image();document.body.classList.add('accueil');chargement.classList.add('petit')}
const regarde=(dx,dy)=>{const k=(tactile?.0052:.0036)*(TR.on?TR.z:1);E.lacet+=dx*k;E.tangage=Math.max(-1.35,Math.min(1.35,E.tangage+dy*k))};
if(DEBUT)await Promise.race([ouvre360().catch(e=>console.error(e)),new Promise(r=>setTimeout(r,3000))]); // la photo d'abord : elle ne partage pas la connexion avec les 50 Mo de la maison
const texs={}; // noms de fichiers dans maison.json (images)
function tex(n,ext='webp',srgb=true){return texs[n]??=(async()=>{const b=new Blob([await octets(J.images[n])],{type:ext=='jpg'?'image/jpeg':'image/webp'});
  let im,flip=false;try{im=await createImageBitmap(b,{imageOrientation:'flipY',premultiplyAlpha:'none',colorSpaceConversion:'none'})}catch{im=new Image;im.src=URL.createObjectURL(b);await im.decode();flip=true}
  if(tactile&&im.width==1024&&!/^[LP][A-Z]$/.test(n)){const c=document.createElement('canvas');c.width=c.height=512;const x=c.getContext('2d');x.imageSmoothingQuality='high';x.drawImage(im,0,0,512,512);im.close?.();im=c} // mémoire des téléphones
  const t=new T.Texture(im);t.flipY=flip;t.wrapS=t.wrapT=n.includes('arbres')?T.ClampToEdgeWrapping:T.RepeatWrapping;t.colorSpace=srgb?T.SRGBColorSpace:T.NoColorSpace;t.anisotropy=aniso;t.needsUpdate=true;return t})()}
const noms=new Set;for(const m of Object.values(J.mats)){m.map&&noms.add(m.map);m.nmap&&noms.add(m.nmap)}
const[bin,ciel]=await Promise.all([octets(...J.bin),tex('ciel','jpg')]);
const L={};
const file=[...noms].map(n=>()=>tex(n,'webp',!n.endsWith('_n'))).concat([...'GABCXN'].map(z=>async()=>{const t=await tex('L'+z);t.channel=1;t.wrapS=t.wrapT=T.ClampToEdgeWrapping;t.anisotropy=1;t.generateMipmaps=true;L[z]=t}));
await Promise.all(Array.from({length:8},async()=>{while(file.length)await file.shift()()}));
const TX={};for(const n of noms)TX[n]=await texs[n];
annonce('Installation des meubles…');await new Promise(r=>setTimeout(r,30));

// ---------- matières et maillages ----------
const MATS={},tous={int:[],ext:[]};
function matiere(n,z,vtx){const dehors=z=='X'||z=='N',k=n+(vtx?'|v'+(dehors?'X':''):'|'+z);if(MATS[k])return MATS[k];const d=J.mats[n];let m;
  if(n=='cap')m=new T.MeshBasicMaterial({color:0x3a3632,toneMapped:false});
  else if(d.kind=='decoupe'){m=new T.MeshBasicMaterial({map:TX[d.map],transparent:true,depthWrite:false,side:T.DoubleSide}); // arbres isolés : images déjà éclairées, sur la même échelle que le panorama
    m.onBeforeCompile=s=>{s.uniforms.ciel=dome.material.uniforms.g;s.fragmentShader='uniform vec3 ciel;\n'+s.fragmentShader.replace('#include <map_fragment>','#include <map_fragment>\ndiffuseColor.rgb*=ciel;')}}
  else if(d.emit)m=new T.MeshBasicMaterial({color:new T.Color(...d.col).multiplyScalar(d.emit*.8)});
  else{m=new T.MeshStandardMaterial({color:new T.Color(...d.col),roughness:d.rough,metalness:d.metal,map:d.map?TX[d.map]:null,normalMap:d.nmap?TX[d.nmap]:null});
    if(d.nmap){const s=(d.ns??1);m.normalScale.set(s,s)}
    if(d.kind=='voile'||FEUILLES.test(n))m.side=T.DoubleSide;
    if(!vtx){m.lightMap=L[z];m.lightMapIntensity=(dehors?PLAGE.ext:PLAGE.int)*Math.PI}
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
  me.castShadow=me.userData.g!='cap';me.receiveShadow=true;lots.push(me);(d?d.g:Z[zone]).add(me);
  if(p.l2!=null)(d.vl??=[]).push({at:g.attributes.vl.data,a:g.attributes.vl.data.array,b:A(Uint8Array,p.l2,p.n*4)})}
// lumière des portes (pipeline/bake_local.py) : les cartes valent pour les portes dans leur position de départ ; autour de chacune, une seconde lumière
// est calculée dans l'autre position (images P, une par étage, chargées après le premier affichage), et le mélange des deux suit le vantail
const LIN=Float32Array.from({length:256},(_,i)=>i<=10?i/3294.6:((i/255+.055)/1.055)**2.4),COD=Uint8Array.from({length:4097},(_,i)=>{const v=(i/4096)**2;return 255*(v<=.0031308?v*12.92:1.055*v**(1/2.4)-.055)+.5}),LP=[],ABORDS={};
const toile=document.createElement('canvas').getContext('2d',{willReadFrequently:true});toile.fillStyle='#0a78e6';toile.fillRect(0,0,4,4);
if([...toile.getImageData(0,0,4,4).data].every((v,i)=>Math.abs(v-[10,120,230,255][i%4])<3)) // un navigateur réglé contre le pistage brouille la lecture des images : la lumière de départ reste alors
  for(const[k,l]of Object.entries(J.lum||{}))for(const[x,y,w,h,px,py]of l)LP.push({k,z:DY[k].z,x,y,w,h,px,py});
for(const r of LP)r.v=LP.filter(q=>q.k!=r.k&&q.z==r.z&&q.x<r.x+r.w&&r.x<q.x+q.w&&q.y<r.y+r.h&&r.y<q.y+q.h); // portes voisines : leurs effets s'ajoutent
function abords(z){return ABORDS[z]??=LP.some(r=>r.z==z)?tex('P'+z).then(t=>{ABORDS[z]=t;eclaire(Object.keys(DY).filter(k=>DY[k].z==z&&DY[k].t!=(DY[k].o?1:0)));frais=3}).catch(()=>{}):{}}
function lit(t,x,y,w,h){const c=toile.canvas;c.width=w;c.height=h;toile.drawImage(t.image,x,t.flipY?t.image.height-y-h:y,w,h,0,0,w,h);const d=toile.getImageData(0,0,w,h).data; // première ligne en bas
  if(t.flipY)for(let i=0;i<h>>1;i++){const a=i*w*4,b=(h-1-i)*w*4,q=d.slice(a,a+w*4);d.copyWithin(a,b,b+w*4);d.set(q,b)}return d}
function eclaire(K){const part=k=>{const d=DY[k],u=d.t*d.t*(3-2*d.t);return d.o?1-u:u},R_=LP.filter(r=>K.includes(r.k)&&abords(r.z).image);
  R_.forEach((r,i)=>{const n=r.w*r.h*4,t=r.t??=new T.DataTexture(new Uint8Array(n),r.w,r.h),o=t.image.data,V=[r,...r.v].filter(q=>part(q.k)>0);
    for(const q of[r,...V]){q.a??=lit(L[q.z],q.x,q.y,q.w,q.h);q.b??=lit(ABORDS[q.z],q.px,q.py,q.w,q.h)}
    const nu=!V.length?r.a:V.length==1&&V[0]==r&&part(r.k)==1?r.b:null;
    if(nu)o.set(nu);
    else{const s=r.s??=new Float32Array(n);for(let q=0;q<n;q++)s[q]=LIN[r.a[q]];
      for(const v of V){const f=part(v.k),x0=Math.max(r.x,v.x),x1=Math.min(r.x+r.w,v.x+v.w),y1=Math.min(r.y+r.h,v.y+v.h);
        for(let y=Math.max(r.y,v.y);y<y1;y++)for(let p=((y-r.y)*r.w+x0-r.x)*4,q=((y-v.y)*v.w+x0-v.x)*4,e=q+(x1-x0)*4;q<e;)s[p++]+=f*(LIN[v.b[q]]-LIN[v.a[q++]])}
      for(let q=0;q<n;q++)o[q]=COD[Math.sqrt(Math.min(1,Math.max(0,s[q])))*4096|0]}
    const c=L[r.z],f=c.flipY,der=!R_.some((q,j)=>j>i&&q.z==r.z);c.flipY=false;c.generateMipmaps=der;R.copyTextureToTexture(t,c,null,new T.Vector2(r.x,r.y));c.flipY=f;c.generateMipmaps=true}); // réductions refaites une seule fois par carte
  if(K.every(k=>DY[k].t==DY[k].cible))for(const r of R_)for(const q of[r,...r.v])q.a=q.b=q.s=q.t=null; // relues au prochain mouvement : rien ne reste en mémoire
  for(const k of K){const f=part(k);for(const v of DY[k].vl||[]){if(!f)v.at.array=v.a;else{v.o??=new Uint8Array(v.a.length);for(let i=0;i<v.o.length;i++)v.o[i]=v.a[i]+(v.b[i]-v.a[i])*f+.5;v.at.array=v.o}v.at.needsUpdate=true}}}
// herbe en relief autour de la maison : touffes semées par pipeline/herbe.py, brins dressés après le premier affichage, comme dans les images calculées. Écran tactile : l'image seule
const PRE=new T.Group;Z.X.add(PRE);
function herbe(){const q=J.herbe;if(!q||tactile||PRE.children.length)return;const p=new Float32Array(bin,q.p,q.n*3),b=new Uint8Array(bin,q.b,q.n*8),n=14;let g=1798,i=0;
  const h=()=>{g=g+0x6D2B79F5|0;let t=Math.imul(g^g>>>15,1|g);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296},TON=[[0,.039,.066,.017],[.55,.057,.093,.022],[.86,.099,.133,.034],[1,.3,.245,.12]]; // d'un vert sombre à la paille
  const m=new T.MeshStandardMaterial({vertexColors:true,roughness:.8,side:T.DoubleSide});patch(m,1,true,'brins');const avant=m.onBeforeCompile;
  m.onBeforeCompile=s=>{avant(s);s.fragmentShader=s.fragmentShader.replace('#include <normal_fragment_begin>',SC.normal_fragment_begin.replace('normal *= faceDirection;',''))}; // un brin est éclairé de la même façon des deux côtés
  m.customProgramCacheKey=()=>'brins';m.envMap=tous.ext[0].envMap;tous.ext.push(m);
  for(const[c,loin]of q.c){const N=c*n,P=new Float32Array(N*15),Q=new Int8Array(N*20),V=new Uint8Array(N*20),C=new Uint16Array(N*20),I=new Uint32Array(N*9);let k=0;
    for(const fin=i+c;i<fin;i++){const[X,Y,W]=p.subarray(i*3,i*3+3),o=i*8,nx=(b[o]-128)/127,nz=(b[o+1]-128)/127,ny=Math.sqrt(Math.max(.1,1-nx*nx-nz*nz));
      for(let j=0;j<n;j++,k++){const a=h()*6.283,e=h()*.11,sec=h()<.07,ca=Math.cos(a),sa=Math.sin(a),x=X+ca*e,z=W+sa*e,y=Y-(nx*ca+nz*sa)*e/ny-.01;
        let H=b[o+5]/800*(.55+.7*h());if(sec)H=H*1.5+.06;const d=H*(.15+.6*h()),l=sec?.004:.006+.006*h(),t=a+.8+1.5*h(),cx=Math.cos(t)*l,cz=Math.sin(t)*l,u=sec?1:h()*.95,f=h()*1.2-.6,v=k*5;
        P.set([x-cx,y,z-cz,x+cx,y,z+cz,x+ca*d*.35+cx*.7,y+H*.62,z+sa*d*.35+cz*.7,x+ca*d*.35-cx*.7,y+H*.62,z+sa*d*.35-cz*.7,x+ca*d,y+H,z+sa*d],v*3);I.set([v,v+1,v+2,v,v+2,v+3,v+3,v+2,v+4],k*9);
        let w=0;while(TON[w+1][0]<u)w++;const A=TON[w],B=TON[w+1],r=(u-A[0])/(B[0]-A[0]),nn=127/Math.hypot(1,f);
        for(let s=0;s<5;s++){const ec=s<2?.35:s<4?.85:1.15,O=(v+s)*4;for(let c=0;c<3;c++){C[O+c]=(A[c+1]+(B[c+1]-A[c+1])*r)*ec*65535;V[O+c]=b[o+2+c]}C[O+3]=65535;Q[O]=-Math.sin(t)*f*nn;Q[O+1]=nn;Q[O+2]=Math.cos(t)*f*nn}}}
    const G=new T.BufferGeometry;G.setAttribute('position',new T.BufferAttribute(P,3));G.setAttribute('normal',new T.InterleavedBufferAttribute(new T.InterleavedBuffer(Q,4),3,0,true));
    G.setAttribute('vl',new T.InterleavedBufferAttribute(new T.InterleavedBuffer(V,4),3,0,true));G.setAttribute('color',new T.BufferAttribute(C,4,true));G.setIndex(new T.BufferAttribute(I,1));
    const me=new T.Mesh(G,m);me.userData={g:'',q:loin?'v':''};me.receiveShadow=true;lots.push(me);PRE.add(me)}
  etat()}
// maisons voisines : dans la maquette, celle qui passe devant la caméra s'efface
const voisins={};let ecartes='';for(const m of lots)if(/^v\d/.test(m.userData.q)){m.geometry.computeBoundingBox();(voisins[m.userData.q]??=new T.Box3).union(m.geometry.boundingBox)}
// vitres et miroirs
// vitrage : il laisse passer ce qu'il y a derrière et n'ajoute que son reflet (deux faces), plus fort de biais
const RV={...prises(),gain:{value:1},wb:RG.int.wb};
const vitre=new T.MeshStandardMaterial({color:0,roughness:.02,metalness:0,transparent:true,depthWrite:false,side:T.DoubleSide,blending:T.CustomBlending,blendDst:T.OneMinusSrcAlphaFactor}),
 JOUR={value:1},miroirs=[],
 // verre dépoli : clarté mesurée de chaque côté (sortie.py, vitre_depolie) ; celui des grandes portes, au soleil, s'expose de dedans avec le dehors, comme dans les images (filtre)
 depoli=([a,b,s])=>{const m=new T.MeshBasicMaterial({side:T.DoubleSide}),u={devant:{value:V3(...a)},derriere:{value:V3(...b)},wb:RG.int.wb,jour:s?JOUR:RV.gain};m.onBeforeCompile=q=>{Object.assign(q.uniforms,u);
  q.fragmentShader=q.fragmentShader.replace('#include <common>','#include <common>\nuniform vec3 devant,derriere,wb;uniform float jour;').replace('#include <opaque_fragment>','gl_FragColor=vec4((gl_FrontFacing?devant:derriere)*wb*jour,1.);')};return m};
vitre.onBeforeCompile=s=>{Object.assign(s.uniforms,RV);s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 vWP;').replace('#include <project_vertex>','#include <project_vertex>\nvWP=(modelMatrix*vec4(transformed,1.)).xyz;');
  s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 vWP;uniform vec3 wb;uniform float gain;').replace('#include <envmap_physical_pars_fragment>',PRISE)
    .replace('#include <lights_fragment_maps>',SC.lights_fragment_maps.replace(EPROUVE,'radiance+=reflet(inverseTransformDirection(reflect(-geometryViewDir,geometryNormal),viewMatrix),material.roughness,true);'))
    .replace('#include <opaque_fragment>','float fr=.08+.92*pow(1.-abs(dot(normal,normalize(vViewPosition))),5.);gl_FragColor=vec4((reflectedLight.indirectSpecular+reflectedLight.directSpecular)*gain*wb*(2.-fr),fr);')};
// un miroir renvoie 9/10 de la lumière, comme dans les images ; celui de three.js, prévu pour des couleurs d'écran, éclaircissait tout et écrasait les fenêtres
const TAIN={...Reflector.ReflectorShader,fragmentShader:Reflector.ReflectorShader.fragmentShader.replace('blendOverlay( base.rgb, color )','base.rgb*color')};if(!TAIN.fragmentShader.includes('base.rgb*color'))console.error('miroir de three.js modifié : retouche sans effet');
for(const s of J.special){const P=s.P.map(p=>V3(...p));
  if(s.k=='mirror'){const w=P[0].distanceTo(P[1]),h=P[1].distanceTo(P[2]);const dpr=tactile?1:1.5;const r=new Reflector(new T.PlaneGeometry(w,h),{textureWidth:512*dpr,textureHeight:512*dpr,color:0xf3f6f4,shader:TAIN,clipBias:.002,multisample:4});
Object.assign(r.getRenderTarget().texture,{generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter}); // vu de loin ou de biais, sans pointillés
    r.position.copy(P[0]).add(P[2]).multiplyScalar(.5);const n=V3().crossVectors(P[1].clone().sub(P[0]),P[3].clone().sub(P[0])).normalize();r.lookAt(r.position.clone().add(n));Z[s.z].add(r);miroirs.push(r);r.userData.n=n;const pts=[];for(const u of[.5,.06,.35,.65,.94])for(const v of[.5,.06,.94])pts.push(P[0].clone().lerp(P[1],u).addScaledVector(P[3].clone().sub(P[0]),v).addScaledVector(n,.04));r.userData.pts=pts;continue}
  const o=s.d?DY[s.d]:null,g=new T.BufferGeometry;const q=P.map(p=>o?p.clone().sub(o.p):p);
  g.setAttribute('position',new T.Float32BufferAttribute(q.flatMap(p=>[p.x,p.y,p.z]),3));g.setIndex([0,1,2,0,2,3]);g.computeVertexNormals();
  const me=new T.Mesh(g,s.f?depoli(s.f):vitre);me.renderOrder=5;me.userData.vitre=1;me.onBeforeRender=()=>{vitre.blendSrc=R.getRenderTarget()?T.OneFactor:T.OneMinusDstColorFactor}; // à l'écran, un reflet se voit moins sur un fond clair
  (o?o.g:Z[s.z]).add(me)}
// lampes des images calculées : invisibles dans la pièce, elles brillent dans les miroirs et les reflets
const ronde=new T.SphereGeometry(1,16,12),plane=new T.PlaneGeometry(1,1).rotateX(Math.PI/2);
for(const[z,x,y,w,a,b,...c]of J.lampes){const m=new T.Mesh(b?plane:ronde,new T.MeshBasicMaterial({color:new T.Color(...c)}));m.position.set(x,y,w);m.scale.set(a,b?1:a,b||a);m.layers.set(1);Z[z].add(m)}
// une fenêtre vue dans un miroir garde toute sa clarté, comme sur les images : seules celles que l'on regarde en face sont exposées à part
for(const r of miroirs){r.camera.layers.enable(1);const rend=r.onBeforeRender;r.onBeforeRender=function(...a){const g=RG.ext.gain.value,d=dome.material.uniforms.g.value,k=Math.max(1,1/g);RG.ext.gain.value=g*k;d.multiplyScalar(k);rend.apply(this,a);RG.ext.gain.value=g;d.multiplyScalar(1/k)}}
// ciel et lointain : panorama calculé d'après le relief réel (pipeline/panorama.py), zénith et sol comprimés
const lointain=t=>{t.wrapT=T.ClampToEdgeWrapping;t.minFilter=T.LinearFilter;t.generateMipmaps=false;t.needsUpdate=true;return t},cieux=[lointain(ciel)];
const LIT_CIEL='uniform sampler2D t;uniform vec3 g;varying vec3 d;void main(){vec3 n=normalize(d);float e=degrees(asin(clamp(n.y,-1.,1.))),f=e>50.?(90.-e)/400.:e>-35.?.1+(50.-e)*.82/85.:.92-(e+35.)*.08/55.;vec2 u=vec2(atan(n.z,n.x)/6.2831853+.5,1.-f);gl_FragColor=vec4(textureGrad(t,u,vec2(0.),vec2(0.)).rgb*g,1.);';
const dome=new T.Mesh(new T.SphereGeometry(320,64,40),new T.ShaderMaterial({side:T.BackSide,depthWrite:false,uniforms:{t:{value:ciel},g:{value:V3(2,2,2)}},
 vertexShader:'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:LIT_CIEL+'\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}'}));
dome.frustumCulled=false;dome.renderOrder=-9;S.add(dome);
const cielEnv=dome.clone();cielEnv.material=dome.material.clone();cielEnv.material.uniforms={t:{value:ciel},g:{value:V3(2.07,2.07,2.07)}};cielEnv.material.fragmentShader=LIT_CIEL+'}';cielEnv.material.toneMapped=false;cielEnv.visible=false;S.add(cielEnv);

// ---------- soleil ----------
// même direction et même force que dans pipeline/scene.py ; deux cartes d'ombre, calculées à la demande : l'une fine autour de la maison, l'autre large
R.shadowMap.enabled=true;R.shadowMap.type=T.BasicShadowMap;
const DIRSOL=V3(Math.sin(22*Math.PI/180)*Math.cos(33*Math.PI/180),Math.sin(33*Math.PI/180),Math.cos(22*Math.PI/180)*Math.cos(33*Math.PI/180));
const soleils=[[[-1.6,-.7,-8.7],[17.2,12.9,5.2],tactile?2048:4096,.012,22],[[-34,-4,-30],[42,14,34],2048,.05,0]].map(([a,b,n,biais,force],i)=>{const l=new T.DirectionalLight(new T.Color(1,.93,.82),force),c=l.shadow.camera,m=V3(...a).add(V3(...b)).multiplyScalar(.5),B=new T.Box3;
  l.target.position.copy(m);l.position.copy(m).addScaledVector(DIRSOL,90);l.castShadow=true;l.shadow.autoUpdate=false;l.shadow.mapSize.set(n,n);l.shadow.normalBias=biais;l.shadow.bias=0;S.add(l,l.target);
  c.position.copy(l.position);c.lookAt(m);c.updateMatrixWorld();c.matrixWorldInverse.copy(c.matrixWorld).invert();for(const x of[a[0],b[0]])for(const y of[a[1],b[1]])for(const z of[a[2],b[2]])B.expandByPoint(V3(x,y,z).applyMatrix4(c.matrixWorldInverse));
  c.left=B.min.x;c.right=B.max.x;c.bottom=B.min.y;c.top=B.max.y;c.near=Math.max(.5,-B.max.z-(i?30:45));c.far=-B.min.z+1;c.updateProjectionMatrix();cadres.value[i].set(c.right-c.left,c.top-c.bottom,c.far-c.near);return l});
const camVide=new T.PerspectiveCamera(5,1,.01,.02),rtVide=new T.WebGLRenderTarget(1,1);camVide.position.set(0,-900,0);
function ombres(...k){const vis={},lv=lots.map(m=>m.visible);for(const z in Z){vis[z]=[Z[z].visible,Z[z].position.y];Z[z].visible=z!='N'||neige;Z[z].position.y=0}
  for(const m of lots)m.visible=m.userData.g!='cap';for(const i of k)soleils[i].shadow.needsUpdate=true;
  const rt=R.getRenderTarget();R.setRenderTarget(rtVide);R.render(S,camVide);R.setRenderTarget(rt);lots.forEach((m,i)=>m.visible=lv[i]);for(const z in Z)[Z[z].visible,Z[z].position.y]=vis[z]}

// ---------- marche, collisions ----------
const r0=.2;
// à l'arrivée sur un point de vue, l'appareil est cadré comme pour une photographie d'intérieur (de niveau, plus bas, champ plus étroit) ; dès que l'on bouge, il revient doucement au regard du marcheur
let prise=null;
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
function salleDe(x=E.x,y=E.y,z=E.z){let m=null,a=1e9;for(const s of salles)if(z>=s.b0&&z<=s.b1)for(const b of s.rects)if(x>=b[0]-.06&&x<=b[2]+.06&&y>=b[1]-.06&&y<=b[3]+.06&&aire(b)<a){a=aire(b);m=s}return m}
const zoneDe=()=>ici.ext?'X':ici.z,plafond=()=>ici.z=='C'?J.toit[0]-Math.abs(E.x-5)*J.toit[1]-.13:99;

// ---------- reflets : une sonde par pièce ; dehors, une dans la cour pour tout, plus une par façade pour les vitres quand on la regarde ----------
const pm=new T.PMREMGenerator(R),sondes={},COTE=tactile?128:512;
// avant la première sonde, un reflet noir de même taille : sans lui, chaque matière serait compilée une fois sans reflets, puis une fois avec
const neutre=new T.DataTexture(new Uint8Array(16*COTE),1,4*COTE);neutre.mapping=T.CubeUVReflectionMapping;neutre.needsUpdate=true;for(const m of [...tous.int,...tous.ext,vitre])m.envMap=neutre;for(const u of[RG.int,RG.ext,RV])u.env2.value=neutre;
// parties d'une pièce : la plus grande, une seconde si elle dépasse 4 m² ; les recoins rejoignent la plus proche
const loin=(a,b)=>Math.hypot(Math.max(a[0]-b[2],b[0]-a[2],0),Math.max(a[1]-b[3],b[1]-a[3],0));
function parties(s){if(!s.parts){const L=[...s.rects].sort((a,b)=>aire(b)-aire(a)),n=L[1]&&aire(L[1])>4?2:1;s.parts=L.slice(0,n).map(r=>({r,b:[...r]}));
  for(const r of L.slice(n)){const p=s.parts.reduce((a,b)=>loin(b.r,r)<loin(a.r,r)-.02?b:a);p.b=p.b.map((v,k)=>Math[k<2?'min':'max'](v,r[k]))}}return s.parts}
const COTES={dehors:V3(8.6,1.5,5.6),est:V3(12.6,4.4,-4.6),nord:V3(7,7.4,-10.4)},SOL_={dehors:0,est:2.9,nord:4.25}, // d'où sont pris les reflets du dehors, et hauteur du sol qu'ils montrent
 cote=s=>/terrasse|escalier|passage|montee/.test(s.id)?'est':/camp|nord/.test(s.id)?'nord':'dehors';
const sonde=(s,k=cote(s))=>s.ext?[capte(s,k,{r:s.grand,b:s.b})]:parties(s).map((p,i)=>capte(s,s.id+i,p));
function capte(s,k,{r:b,b:m}){if(sondes[k])return sondes[k];
  const h=J.zh[s.z],cage=s.id=='n2-cage-escalier',top={G:2.65,A:5.55,B:8.47,C:J.toit[0]}[cage?'C':s.z],p=s.ext?COTES[k]:V3((b[0]+b[2])/2,h+(cage?3.1:1.25),-(b[1]+b[3])/2); // la cage d'escalier monte jusqu'au toit : prise au-dessus des marches
  const rt=new T.WebGLCubeRenderTarget(COTE,{type:T.HalfFloatType,generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter}),cc=new T.CubeCamera(.05,400,rt);cc.layers.enable(1);cc.position.copy(p);S.add(cc);cc.updateMatrixWorld(true);
  const tm=R.toneMapping,vis={},g=[RG.int.gain.value,RG.ext.gain.value,fade.value],bl=RG.int.wb.value.clone(),dv=dome.visible;for(const z in Z){vis[z]=[Z[z].visible,Z[z].position.y];Z[z].position.y=0}
  const lv=lots.map(m=>m.visible),cv=[coupe.value,plat.value];for(const m of lots)m.visible=m.userData.g!='cap';for(const k in calques)calques[k].visible=false;
  R.toneMapping=T.NoToneMapping;RG.int.wb.value.set(1,1,1);RG.int.gain.value=RG.ext.gain.value=1;fade.value=coupe.value=plat.value=RG.ext.coupe.value=0;montre(s.ext?'X':s.z);for(const m of miroirs)m.visible=false;dome.visible=false;cielEnv.visible=true;
  cc.update(R,S);const o=pm.fromCubemap(rt.texture);
  R.toneMapping=tm;RG.int.wb.value.copy(bl);[RG.int.gain.value,RG.ext.gain.value,fade.value]=g;[coupe.value,plat.value]=cv;lots.forEach((m,i)=>m.visible=lv[i]);for(const z in Z)[Z[z].visible,Z[z].position.y]=vis[z];for(const m of miroirs)m.visible=true;dome.visible=dv;cielEnv.visible=false;S.remove(cc);rt.dispose();
  return sondes[k]={t:o.texture,rt:o,p,a:V3(m[0],h,-m[3]),b:V3(m[2],top,-m[1]),sol:s.ext?SOL_[k]:-99}}
function reflets(jeu,[q,d],libre){for(const m of tous[jeu]||[vitre])m.envMap=q.t;
  const u=RG[jeu]||RV,pose=(n,q)=>{u[n+'Pos'].value.copy(q.p);u[n+'Min'].value.copy(libre?V3(-99,q.sol,-99):q.a);u[n+'Max'].value.copy(libre?V3(99,99,99):q.b)};
  pose('box',q);u.deux.value=d&&!libre?1:0;if(d){u.env2.value=d.t;pose('box2',d)}}
function applique(s,libre){frais=3;const q=sonde(s),x=s.ext?q:sonde(salles.find(s=>s.ext),'dehors'); // dehors, les reflets sont ceux du côté de la maison où l'on se trouve
  if(tous.ext[0].envMap!==x[0].t)reflets('ext',x,true);reflets('vitres',q,libre||s.ext);if(!s.ext){reflets('int',q,libre);if(window.V&&mode=='marche')abords(s.z)}}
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
const autre=()=>theme.zones.G.usages.find(u=>u.id==usage),elements=z=>theme.id=='evolution'?autre().el:theme.zones[z]?.el||[];
function calque(z){const k=theme.id+z+(theme.id=='evolution'?usage:'');if(!calques[k]){calques[k]=construit(elements(z));Z[z].add(calques[k])}return calques[k]}
const zonesVues=()=>vue=='E'?[...groupe[2]]:[vue];
const dispo=(t,z)=>t.fantome==0||(z=='E'?[...'GABC'].filter(k=>t.zones[k]).length>1:!!t.zones[z]);

// ---------- état de l'affichage ----------
const orb={az:-.5,el:.95,d:15,dd:15,c:V3(5,3,-3.5),cc:V3(5,3,-3.5),ox:0,oy:0,oox:0,ooy:0},papier=new T.Color('#dfe5df'),ECART={G:0,A:3.1,B:6.2,C:9.3};
let frais=3; // frais : images encore à dessiner
function etat(){frais=3;const maq=mode=='maquette',plan=maq&&vue!='X';
  for(const m of lots){const{g,q}=m.userData;m.visible=(g=='cap'?plan:!g||!plan)&&(!maq||!q||(q[1]?!ecartes.includes(q):q!='v'&&(theme.meubles||vue=='X')&&!(theme.id=='evolution'&&q==autre().retire)))}
  for(const k in calques)calques[k].visible=false;
  if(maq){for(const z in Z)Z[z].visible=vue=='X'?z!='N'||neige:zonesVues().includes(z);for(const z of zonesVues())if(theme.zones[z])calque(z).visible=true}else montre(zoneDe());
  PRE.visible=!neige;PRE_SOL.y=maq?.6:PRE.children.length?.2:.28;PRE.children[0]?.material.color.setScalar(maq?1.1:.68); // entre les brins, le sol est à l'ombre ; la maquette reste claire
  dome.visible=!maq;S.background=maq?papier:null;for(const m of miroirs)m.visible=true;
  cam.near=maq?.4:.04;if(maq){prise=null;cam.fov=champ0()}else{cam.fov=E.champ;decale();for(const z in Z)Z[z].position.y=0}cam.updateProjectionMatrix()}
let tourne;
function entreMaquette(z){quitte();ferme();const neuve=mode!='maquette';let autre=neuve||z!=vue;mode='maquette';vue=z;if(!dispo(theme,z))theme=K.themes[0];
  const az=theme.zones[z]?.az;autre||=az!=tourne;tourne=az;// certains thèmes montrent l'arrière de la maison
  if(autre){const haut=innerWidth<innerHeight;orb.el={E:groupe[2].length>1?.40:.85,X:.46}[z]??1.12;orb.az=az??{E:-.42,X:-.30}[z]??(haut?-1.4:-.28)}
  applique(salles.find(s=>s.z==({E:'A',X:'A'}[z]??z)),true);etat();maj();recadre(autre);if(neuve||vue!='E')for(const k in Z)Z[k].position.y=vue=='E'?ECART[k]||0:0;
  if(neuve){orb.cc.copy(orb.c);orb.dd=orb.d;orb.oox=orb.ox;orb.ooy=orb.oy}}
function choisit(t){theme=t;entreMaquette(dispo(t,vue)?vue:[...'GABCX'].find(z=>dispo(t,z)))}
function vers(z,p,q,c){quitte();mode='marche';c=cam.aspect<1?null:c;E.x=p[0];E.y=p[1];E.z=J.zh[z]+p[2];cibleM=null;const h=hauteur(E.x,E.y,E.z+.1);if(h>-5)E.z=h;ici=salleDe()||salles.find(s=>s.z==z);applique(ici);E.oeil=Math.min(c?c.oeil:1.62,plafond()-E.z);E.champ=c?c.champ:champ0();E.bas=c?c.bas:0;
  const dx=q[0]-p[0],dy=q[1]-p[1],dz=J.zh[z]+q[2]-E.z-E.oeil;E.lacet=Math.atan2(-dx,dy);E.tangage=c?0:Math.atan2(dz,Math.hypot(dx,dy));E.dx=E.dy=0;prise=c?{...c,l:E.lacet,t:0,s:sortie()}:null;const i=J.views[z].findIndex(v=>v[1]==p);arret=i<0?null:{k:z+i,p:[E.x,E.y,E.lacet,E.tangage].map(v=>v.toFixed(4)).join()};etat();maj();canvas.focus({preventScroll:true})}

// cadrage : la vue remplit la place laissée libre par les panneaux
const colonnes=()=>innerWidth>=900||innerWidth>640&&innerHeight<=480; // thèmes à gauche, légende à droite : même seuil que dans index.html
function libre(){const W=innerWidth,H=innerHeight,r=i=>$(i).hidden?null:$(i).getBoundingClientRect(),t=r('themes'),l=r('legende');
  return colonnes()?[t.right+12,58,l?l.left-12:W-14,r('bas').top-8]:[6,(l||r('ou')).bottom+6,W-6,t.top-6]}
function recadre(tout=true){const W=innerWidth,H=innerHeight,[x0,y0,x1,y1]=libre();orb.ox=(x0+x1-W)/2;orb.oy=(y0+y1-H)/2;if(!tout)return;
  const P=[],coins=(b,h0,h1,m=.45)=>{for(const x of[b[0]-m,b[2]+m])for(const y of[b[1]-m,b[3]+m])for(const h of[h0,h1])P.push(V3(x,h,-y))};
  if(vue=='X'){coins([-1,-1,11,7.8],0,J.toit[2],0);coins([-.5,-4,17,11.5],0,.5,0)}else for(const z of zonesVues())for(const s of salles)if(s.z==z&&!s.ext){const h=J.zh[z]+(vue=='E'?ECART[z]:0);if(z=='C'){coins(s.b,h,h+1.1);coins([4,s.b[1],6,s.b[3]],h,h+2.75,0)}else coins(s.b,h,h+2.65)}
  const k=Math.tan(cam.fov*Math.PI/360)*.95,ty=k*(y1-y0)/H,tx=k*cam.aspect*(x1-x0)/W,dir=V3(-Math.sin(orb.az)*Math.cos(orb.el),Math.sin(orb.el),Math.cos(orb.az)*Math.cos(orb.el)),dr=V3(Math.cos(orb.az),0,Math.sin(orb.az)),ha=dir.clone().cross(dr),c=new T.Box3().setFromPoints(P).getCenter(orb.c),q=V3();
  for(let i=0;i<4;i++){let d=3,a=[9,-9,9,-9];for(const p of P){q.copy(p).sub(c);d=Math.max(d,q.dot(dir)+Math.max(Math.abs(q.dot(dr))/tx,Math.abs(q.dot(ha))/ty))}
    for(const p of P){q.copy(p).sub(c);const w=d-q.dot(dir),x=q.dot(dr)/w/tx,y=q.dot(ha)/w/ty;a=[Math.min(a[0],x),Math.max(a[1],x),Math.min(a[2],y),Math.max(a[3],y)]}
    orb.d=d;if(i<3)c.addScaledVector(dr,(a[0]+a[1])/2*tx*d).addScaledVector(ha,(a[2]+a[3])/2*ty*d)}}

// ---------- panneaux ----------
// espaces insécables : ponctuation double, guillemets, nombre et unité
const typo=s=>String(s).replace(/ (?=[;:!?»])/g,'\u00a0').replace(/« /g,'«\u00a0').replace(/(\d) (?=(?:m[²³]?|cm|kg|L|kW|%)(?!\p{L}))/gu,'$1\u00a0');
const cree=(t,txt,parent,cls)=>{const e=document.createElement(t);if(txt!=null)e.textContent=typo(txt);if(cls)e.className=cls;parent?.append(e);return e};
const boutons=(p,L,f)=>L.map(([k,n,...v])=>{const b=cree('button',n,p);b.onclick=()=>f(k,...v);return[k,b,...v]});
const etage=z=>TR.pref&&!neige&&premier(z)?tour360(premier(z),true):vers(z,...J.views[z][0].slice(1));
const bEtages=[...boutons($('bas'),ETAGES,z=>mode=='marche'?etage(z):entreMaquette(z)).map(b=>[...b.slice(0,2),'']),
 ...boutons($('bas'),[DEHORS],etage).map(b=>[...b.slice(0,2),'marche']),...boutons($('bas'),[ECLATEE,TOUT],z=>entreMaquette(z)).map(b=>[...b.slice(0,2),'maquette'])];
const bThemes=boutons($('themes'),K.themes.map(t=>[t,t.nom]),choisit);
function maj(){const m=mode=='marche';document.body.classList.toggle('marche',m);document.body.classList.toggle('tour',TR.on);$('btou').setAttribute('aria-pressed',TR.on);$('bmaq').textContent=m?'Maquette':'Visiter';
  for(const[z,b,quand]of bEtages){b.hidden=!!quand&&quand!=mode;b.setAttribute('aria-pressed',z==(m?zoneDe():vue))}
  $('themes').hidden=m;for(const[t,b]of bThemes){b.setAttribute('aria-pressed',t==theme);if(t==theme&&!m&&innerWidth<900)b.scrollIntoView({inline:'center',block:'nearest'})}
  legende();etiquettes();
  $('piece').textContent=m?ici.n:vue=='X'?'La maison':vue=='E'?groupe==GROUPES[0]?'Vue éclatée':groupe[1]:ETAGES.find(e=>e[0]==vue)[2].split(',')[0];
  $('etage').textContent=m?nomEtage(zoneDe()):vue=='X'?TOUT[2]:vue=='E'?{maison:ECLATEE[2],l1:'1er étage',l2:'2e étage et combles',commun:'Rez-de-chaussée'}[groupe[0]]:ETAGES.find(e=>e[0]==vue)[2].split(', ')[1].replace(/^./,c=>c.toUpperCase())}
function legende(){const p=$('legende'),zs=zonesVues().filter(z=>theme.zones[z]),bref=theme.id=='amenagee'&&innerWidth<900;p.hidden=mode=='marche'||vue!='E'&&(!zs.length&&!theme.aide||bref);if(p.hidden)return;
  p.replaceChildren();p.scrollTop=0;
  if(vue=='E'){const g=cree('div',null,p,'choix ligne');for(const q of GROUPES){const b=cree('button',q[1],g);b.setAttribute('aria-pressed',q==groupe);b.onclick=()=>{groupe=q;orb.el=q[2].length>1?.40:.85;etat();maj();recadre()}}if(bref)return}
  cree('h2',theme.id=='amenagee'?'En bref':theme.nom,p);if(theme.aide&&(vue=='E'||!theme.zones[vue]?.texte||theme.id=='verifier'))cree('p',theme.aide,p);
  const dits=new Set;for(const z of zs){const t=theme.zones[z].texte;if(!t||dits.has(t))continue;dits.add(t);const q=cree('p',null,p);const d=t.indexOf(' : ');if(d>0&&d<32){cree('b',t.slice(0,d+3),q);q.append(typo(t.slice(d+3)))}else{if(vue=='E')cree('b',ETAGES.find(e=>e[0]==z)[1]+' : ',q);q.append(typo(t))}}
  if(theme.id=='evolution'){const g=cree('div',null,p,'choix');for(const u of theme.zones.G.usages){const b=cree('button',u.nom,g);b.setAttribute('aria-pressed',u.id==usage);b.onclick=()=>{usage=u.id;etat();maj();recadre(false)};if(u.id==usage)p.append(cree('p',u.travaux))}}
  const l=new Map;for(const z of zs)for(const[c,t]of theme.zones[z].legende)l.set(t,c);if(l.size&&!(theme.id=='evolution'&&usage=='skis')){const u=cree('ul',null,p);for(const[t,c]of l){const i=cree('li',null,u);cree('i',null,i).style.background=c;i.append(typo(t))}}
  for(const z of zs)for(const[c,t,d]of theme.zones[z].points||[]){const i=cree('div',null,p,'point');cree('i',null,i).style.background=c;cree('b',t,i);cree('p',d,i)}}

// ---------- étiquettes ----------
const ETQ=[],virgule=v=>v.toFixed(1).replace('.',','),v3=V3();let tri=0;
function pose1(z,p,titre,detail,cls='',P=[p]){const e=cree('div',titre,$('ets'),'et'+cls);if(detail)cree('small',detail,e);ETQ.push({e,z,P,fixe:!!cls,k:[0,0]})}
function etiquettes(){$('ets').replaceChildren();ETQ.length=0;tri=0;if(mode=='marche')return;
  if(vue=='E')for(const[z,,t]of ETAGES.filter(e=>zonesVues().includes(e[0]))){const[a,b]=t.split(', ');pose1(z,V3(-.7,J.zh[z]+1.2,-3.5),a,b.replace(/^./,c=>c.toUpperCase()))}
  else if(theme.fantome==0){if(vue!='X')for(const s of salles.filter(s=>s.z==vue&&!s.ext).sort((a,b)=>(K.aires[a.id][0]+99)%99.6-(K.aires[b.id][0]+99)%99.6)){const[a,h]=K.aires[s.id],P=placesNom(s);pose1(s.z,P[0],s.n,virgule(a)+' m²'+(h&&a-h>.3?`, ${virgule(h)} debout`:''),'',P)}}
  else for(const e of elements(vue)){if(e[0]=='t')pose1(vue,P3(e[1],e[2],e[3]),e[4],e[5]);else if(e[0]=='c')pose1(vue,P3((e[1]+e[4])/2,(e[2]+e[5])/2,(e[3]+e[6])/2),e[7],'',' cote')}
  for(const q of ETQ){q.w=q.e.offsetWidth/2+2;q.h=q.e.offsetHeight/2+1}}
// où poser le nom d'une pièce : au milieu, sinon ailleurs dans la même pièce, pour ne pas le retrouver au-dessus de la voisine
function placesNom(s){const b=s.grand,l=b[2]-b[0]>b[3]-b[1],h=J.zh[s.z]+.9,p=(x,y)=>V3(x,h,-y),m=[(b[0]+b[2])/2,(b[1]+b[3])/2],R=[.5,.2,.8,.35,.65].map(t=>l?p(b[0]+(b[2]-b[0])*t,m[1]):p(m[0],b[1]+(b[3]-b[1])*t));
  for(const r of s.rects)if(r!=b&&aire(r)>.8)R.push(p((r[0]+r[2])/2,(r[1]+r[3])/2));return R}
// une étiquette reste entière à l'écran tant que son point y est ; les cotes, elles, ne quittent pas leur trait
const DECAL=[[0,-1],[0,1],[0,-2],[0,2]];
function placeEtiquettes(t){const W=innerWidth,H=innerHeight,refait=t-tri>140||!tri,pris=[];if(refait)tri=t||1;cam.updateMatrixWorld();
  const ecran=(q,[i,k])=>{v3.copy(q.P[i]);v3.y+=Z[q.z].position.y;v3.project(cam);let x=(v3.x*.5+.5)*W;if(!q.fixe)x+=Math.min(Math.max(0,q.w+4-x),q.w)-Math.min(Math.max(0,x+q.w+4-W),q.w);return[x,(.5-v3.y*.5)*H+k*2.1*q.h,v3.z<1]};
  for(const q of ETQ){if(refait){const k=(q.fixe?[[0,0]]:[...q.P.map((_,i)=>[i,0]),...DECAL.slice(0,q.P.length>1?2:4)]).find(k=>{const[x,y,devant]=ecran(q,k);return devant&&!pris.some(p=>Math.abs(p[0]-x)<p[2]+q.w&&Math.abs(p[1]-y)<p[3]+q.h)});q.e.style.opacity=k?1:0;if(k){q.k=k;pris.push([...ecran(q,k).slice(0,2),q.w,q.h])}}
    const[x,y]=ecran(q,q.k);q.e.style.transform=`translate(${x}px,${y}px) translate(-50%,-50%)`}}

const mini=k=>J.photos?.[k]?.replace('.webp','-p.webp'),vignette=(e,src)=>{e.loading='lazy';e.alt='';e.src=src}; // petite version d'une image calculée (web.py)
for(const[z,,t]of[...ETAGES,DEHORS]){cree('h2',t,$('pieces'));const g=cree('div',null,$('pieces'),'grille');
  for(const k in J.tours?.points)if(J.tours.points[k].z==z){const b=cree('button',null,g,'im rond');vignette(cree('img',null,b),'tours/'+k+'-p.webp');cree('i','360°',b);cree('span',J.tours.points[k].n,b);b.onclick=()=>{ferme();tour360(k,true)}}
  J.views[z].forEach((v,i)=>{const m=mini(z+i),b=cree('button',null,g,m?'im':'');if(m)vignette(cree('img',null,b),m);cree('span',v[0],b);b.onclick=()=>{vers(z,...v.slice(1));ferme()}})}
for(const w=document.createTreeWalker($('infos'),4);w.nextNode();)w.currentNode.data=typo(w.currentNode.data);
for(const t of K.indicateurs){const d=cree('details',null,$('bilan'));d.open=t.titre=='Maison';cree('summary',t.titre,d);const q=cree('table',null,d),h=cree('tr',null,cree('thead',null,q));for(const n of['','Avant','Après'])cree(n?'td':'th',n,h);
  const b=cree('tbody',null,q);for(const[n,...v]of t.lignes){const l=cree('tr',null,b);cree('th',n,l).scope='row';for(const x of v)cree('td',x,l)}}
const PAN=[['pieces','bpie'],['infos','binf']];
function ferme(){for(const[p,b]of PAN){$(p).hidden=true;$(b).setAttribute('aria-expanded',false)}}
for(const[p,b]of PAN)$(b).onclick=()=>{const o=$(p).hidden;ferme();$(p).hidden=!o;$(b).setAttribute('aria-expanded',o)};
$('betq').onclick=()=>{$('betq').setAttribute('aria-pressed',!document.body.classList.toggle('nu'))}; // étiquettes de la maquette et des vues à 360 degrés, affichées ou masquées
$('bmaq').onclick=()=>{ferme();if(mode=='marche')entreMaquette(zoneDe());else etage(vue=='E'?'A':vue)};
async function saison(){const n=+neige;cieux[n]??=lointain(await tex('ciel_n','jpg'));if(n!=neige)return;ombres(0,1);dome.material.uniforms.t.value=cielEnv.material.uniforms.t.value=cieux[n];cielEnv.material.uniforms.g.value.setScalar(LOIN*J.expo.paysage[n]);
  const sapins=n?await tex('arbres_hiver'):TX[J.mats.arbres?.map];if(n!=neige)return;for(const k in MATS)if(k.startsWith('arbres|')&&sapins)MATS[k].map=sapins;
  for(const k in sondes){sondes[k].rt.dispose();delete sondes[k]}applique(mode=='marche'?ici:salles.find(s=>s.z==({E:'A',X:'A'}[vue]??vue)),mode!='marche')} // les reflets suivent la saison
$('bnei').onclick=()=>{neige=!neige;if(neige)quitte();$('bnei').setAttribute('aria-pressed',neige);saison();if(mode=='maquette'&&vue!='X'){theme=K.themes[0];entreMaquette('X')}else etat()};

// ---------- commandes ----------
const T_={},CODES={KeyW:'av',ArrowUp:'av',KeyS:'re',ArrowDown:'re',KeyA:'ga',ArrowLeft:'tg',KeyD:'dr',ArrowRight:'td',ShiftLeft:'vite',ShiftRight:'vite'};
addEventListener('keydown',e=>{if(e.target.closest?.('button')&&(e.code=='Space'||e.code=='Enter'))return;if(CODES[e.code]){T_[CODES[e.code]]=1;cibleM=null;e.preventDefault()}if(e.code=='Escape'){if($('pieces').hidden&&$('infos').hidden)marche();ferme()}
  if(e.code=='KeyE'&&mode=='marche'){let k=null,d=1.6;for(const p of portes){const q=Math.hypot((p.r[0]+p.r[2])/2-E.x,(p.r[1]+p.r[3])/2-E.y);if(q<d&&Math.abs(p.r[4]-E.z)<.6){d=q;k=p.door}}k&&bascule(k)}});
addEventListener('keyup',e=>{if(CODES[e.code])T_[CODES[e.code]]=0});addEventListener('blur',()=>{for(const k in T_)T_[k]=0});
let cibleM=null;const pts=new Map;let depart=null,pince=0;
const zoome=f=>{orb.d=Math.max(3,Math.min(60,orb.d*f))};
function glisse(dx,dy){const k=2*orb.d*Math.tan(cam.fov*Math.PI/360)/innerHeight,s=Math.sin(orb.az),c=Math.cos(orb.az),v=dy*k/Math.max(.35,Math.sin(orb.el));orb.c.x+=-c*dx*k+s*v;orb.c.z+=-s*dx*k-c*v}
canvas.addEventListener('contextmenu',e=>e.preventDefault());mains=true;if(accueil){accueil.fin.abort();for(const[i,p]of accueil.pts)pts.set(i,p)} // un doigt déjà posé continue de tourner la tête
canvas.addEventListener('pointerdown',e=>{canvas.setPointerCapture(e.pointerId);pts.set(e.pointerId,[e.clientX,e.clientY,e.button==2||e.shiftKey]);depart=pts.size==1&&!e.button?[e.clientX,e.clientY,performance.now()]:null;ferme();fini()});
canvas.addEventListener('pointermove',e=>{const p=pts.get(e.pointerId);if(!p)return;const dx=e.clientX-p[0],dy=e.clientY-p[1];
  if(mode=='marche'&&TR.on&&pts.size==2){}else if(mode=='marche')regarde(dx,dy);
  else if(pts.size==2)glisse(dx/2,dy/2);else if(p[2])glisse(dx,dy);else{orb.az-=dx*.006;orb.el=Math.max(.06,Math.min(1.54,orb.el+dy*.005))}
  p[0]=e.clientX;p[1]=e.clientY;if(depart&&Math.hypot(e.clientX-depart[0],e.clientY-depart[1])>8)depart=null;
  if((mode!='marche'||TR.on)&&pts.size==2){const[a,b]=[...pts.values()],d=Math.hypot(a[0]-b[0],a[1]-b[1]);if(pince)mode=='marche'?grossit(pince/d):zoome(pince/d);pince=d}});
const leve=e=>{pts.delete(e.pointerId);pince=0;if(depart&&e.type=='pointerup'&&performance.now()-depart[2]<350)clic(e.clientX,e.clientY);depart=null};
canvas.addEventListener('pointerup',leve);canvas.addEventListener('pointercancel',leve);
canvas.addEventListener('wheel',e=>{e.preventDefault();if(mode!='marche')zoome(Math.exp(e.deltaY*.001));else if(TR.on)grossit(Math.exp(e.deltaY*.0008));else avance(-Math.sin(E.lacet)*-e.deltaY*.0016,Math.cos(E.lacet)*-e.deltaY*.0016)},{passive:false});
const ray=new T.Raycaster;
function clic(x,y){if(accueil)return;if(TR.on){clic360(x,y);return}ray.setFromCamera(new T.Vector2(x/innerWidth*2-1,1-y/innerHeight*2),cam);
  const vu=o=>{for(;o;o=o.parent)if(!o.visible)return false;return true};
  const h=ray.intersectObjects(S.children,true).filter(i=>i.object!==dome&&i.object!==cielEnv&&vu(i.object));if(!h.length)return;
  let o=h[0].object;if(o.userData.vitre&&!o.parent.userData.porte&&h[1])o=(h.splice(0,1),h[0].object);
  if(mode!='marche'){const p=h[0].point,z=[...'GABCX'].find(k=>{for(let q=o;q;q=q.parent)if(q===Z[k])return true});if(!z)return;if(vue=='E'){entreMaquette(z);return}
    if(TR.pref&&!neige){const s=salles.filter(s=>s.z==z&&s.rects.some(q=>p.x>q[0]&&p.x<q[2]&&-p.z>q[1]&&-p.z<q[3])).sort((a,b)=>aire(a.grand)-aire(b.grand))[0],k=point360(s,p.x,-p.z);if(k){tour360(k,true);return}} // n'importe où dans la pièce, meubles compris
    const b=z=='X'?p.y:J.zh[z];for(const[ax,ay]of[[0,0],[.4,0],[-.4,0],[0,.4],[0,-.4]]){const X=p.x+ax,Y=-p.z+ay,s=hauteur(X,Y,b+(z=='X'?.05:.15));if(s>-5&&Math.abs(s-b)<.6&&!touche(X,Y,s)){
      const r=salles.filter(s=>s.z==z).find(s=>s.rects.some(q=>X>q[0]&&X<q[2]&&Y>q[1]&&Y<q[3])),c=r&&[(r.grand[0]+r.grand[2])/2,(r.grand[1]+r.grand[3])/2],q=c&&Math.hypot(c[0]-X,c[1]-Y)>.7?c:[X+Math.sin(orb.az),Y+Math.cos(orb.az)];vers(z,[X,Y,z=='X'?s:s-b],[...q,(z=='X'?s:0)+1.2]);return}}return}
  if(o.parent.userData.porte&&h[0].distance<4.5){bascule(o.parent.userData.porte);return}
  const p=h[0].point;cibleM=[p.x,-p.z,0]}
// dans une photo : près d'une étiquette, on y va ; sur une porte qui ne mène nulle part (placard, fenêtre), on revient à la vue 3D pour l'ouvrir
function clic360(x,y){if(TR.va)return;ray.setFromCamera(new T.Vector2(x/innerWidth*2-1,1-y/innerHeight*2),cam);let m=null,a=.2;for(const l of TR.liens){const e=ray.ray.direction.angleTo(v3.copy(l.v).sub(cam.position));if(e<a){a=e;m=l}}if(m){tour360(m.k);return}
  const h=ray.intersectObjects(S.children,true).filter(i=>{for(let o=i.object;o;o=o.parent)if(!o.visible)return false;return i.object!==dome&&i.object!==cielEnv&&!i.object.userData.vitre})[0],k=h?.object.parent.userData.porte;if(k&&h.distance<4.5){quitte();bascule(k)}}
const st=$('stick'),bout=st.firstElementChild;let J2=[0,0],sid=null;
const jm=e=>{const b=st.getBoundingClientRect();let x=(e.clientX-b.left-58)/46,y=(e.clientY-b.top-58)/46;const l=Math.hypot(x,y);if(l>1){x/=l;y/=l}J2=[x,y];bout.style.transform=`translate(${x*34}px,${y*34}px)`};
st.addEventListener('pointerdown',e=>{sid=e.pointerId;st.setPointerCapture(sid);jm(e);cibleM=null;fini()});st.addEventListener('pointermove',e=>e.pointerId===sid&&jm(e));
for(const t of['pointerup','pointercancel'])st.addEventListener(t,()=>{sid=null;J2=[0,0];bout.style.transform=''});
const AIDE=tactile?['Rond à gauche pour marcher, glissez pour regarder, touchez une porte pour l’ouvrir','Glissez pour regarder, touchez une étiquette pour changer de pièce, « 360° » pour marcher']
 :['Glissez pour regarder, flèches ou ZQSD pour marcher, cliquez sur le sol ou une porte','Glissez pour regarder, cliquez sur une étiquette pour changer de pièce, sur « 360° » pour marcher'];
$('aide').textContent=typo(AIDE[0]);let aideT=0;const efface=ms=>{clearTimeout(aideT);aideT=setTimeout(()=>{$('aide').style.opacity=0},ms)},aide=i=>{if(!AIDE[i])return;$('aide').textContent=typo(AIDE[i]);AIDE[i]='';$('aide').style.opacity=1;efface(7000)}; // chacune une seule fois
const fini=()=>{if(!aideT)aideT=setTimeout(()=>{$('aide').style.opacity=0},tactile?2500:4000)};

// ---------- boucle ----------
function taille(){frais=3;if(accueil)accueil.f=2;R.setSize(innerWidth,innerHeight,false);cam.aspect=innerWidth/innerHeight;if(cam.aspect<1)prise=null;cam.fov=mode=='marche'?E.champ:champ0();cam.updateProjectionMatrix();if(mode!='marche'){maj();recadre()}}
addEventListener('resize',taille);document.addEventListener('visibilitychange',()=>{frais=3});
let av=performance.now(),lent=0,vx=0,vy=0,bouge=false,tOmbre=0;
// exposition et balance des blancs : mesurées par pipeline/photos.py dans chaque pièce, tous les 30 degrés, et à chaque point de vue, comme l'automatisme d'un
// appareil photo ; [k, rouge, vert, bleu], exposition 2^k. Vu de l'intérieur, le dehors garde sa propre exposition, sinon les fenêtres seraient blanches ; elle dépend
// de la direction (dehors_vu, pipeline/sortie.py) : à contre-jour, le paysage est plus sombre, on l'expose davantage
const LOIN=2.07,regC=[3,1,1,1],reg=[3,1,1,1];
// maquette : moyenne des réglages des pièces de l'étage, selon leur surface, un peu moins claire que de l'intérieur
const MAQUETTE={X:[-.45,1,1,1]};for(const z of 'GABCE'){const L=salles.filter(s=>!s.ext&&(z=='E'||s.z==z)&&J.expo.pieces[s.id]).map(s=>[s.rects.reduce((t,r)=>t+(r[2]-r[0])*(r[3]-r[1]),0),J.expo.pieces[s.id]]),n=L.reduce((t,q)=>t+q[0],0);
  MAQUETTE[z]=[0,1,2,3].map(k=>L.reduce((t,q)=>t+q[0]*q[1].reduce((u,v)=>u+v[k],0)/q[1].length,0)/n+(k?0:.1))}
const tour=()=>{const a=((E.lacet/(2*Math.PI)*12)%12+12)%12,i=Math.floor(a);return[i%12,(i+1)%12,a-i]},dehorsVu=()=>{const t=J.expo.dehors[neige?1:0],[i,j,f]=tour();return t[i]*(1-f)+t[j]*f};
// points de vue photographiés : leur exposition corrige celle de la pièce quand on est près d'eux, tourné du même côté (coin sombre d'une grande pièce)
const PRISES=Object.entries(J.expo.vues).map(([k,e])=>{const[,p,q]=J.views[k[0]][k.slice(1)];return{s:salleDe(p[0],p[1],J.zh[k[0]]+p[2]),x:p[0],y:p[1],l:Math.atan2(p[0]-q[0],q[1]-p[1]),e}});
function regle(){const t=J.expo.pieces[ici.id],v=prise&&arret&&J.expo.vues[arret.k];if(v)return v.forEach((x,i)=>regC[i]=x);if(!t)return;
  const[i,j,f]=tour();let n=1;for(let k=0;k<4;k++)regC[k]=t[i][k]*(1-f)+t[j][k]*f;
  for(const q of PRISES)if(q.s===ici){const a=Math.cos(E.lacet-q.l),p=a>0?4*a**3*Math.exp(-((E.x-q.x)**2+(E.y-q.y)**2)/1.5):0;n+=p;for(let k=0;k<4;k++)regC[k]+=p*q.e[k]}
  for(const c in TOUR){const q=TOUR[c];if(q.s!==ici||!q.e)continue;const p=10*Math.exp(-((E.x-q.p[0])**2+(E.y-q.p[1])**2)/.8);n+=p;for(let k=0;k<4;k++)regC[k]+=p*(q.e[i][k]*(1-f)+q.e[j][k]*f)} // réglages mesurés aux points des vues à 360 degrés
  for(let k=0;k<4;k++)regC[k]/=n}
function pas(dt,t){const vite=k=>Math.min(1,dt*k);let gi=1,ge=1,fa=0;coupe.value=mode=='maquette'&&vue!='X'?1:0;plat.value=coupe.value&&!theme.meubles?1:0;soleil.value=mode=='maquette'&&vue=='E'?0:1;RG.ext.coupe.value=mode=='maquette'&&vue=='X'?1:0;
  if(mode=='marche'){
    E.lacet+=((T_.tg||0)-(T_.td||0))*1.9*dt;let a=(T_.av||0)-(T_.re||0)-J2[1],b=(T_.dr||0)-(T_.ga||0)+J2[0];
    if(TR.va){a=b=0;trajet360(dt)}else if(TR.on&&(a||b||cibleM))marche();if(a||b)cibleM=null;const s=Math.sin(E.lacet),c=Math.cos(E.lacet);let wx=-s*a+c*b,wy=c*a+s*b;
    if(cibleM){const dx=cibleM[0]-E.x,dy=cibleM[1]-E.y,d=Math.hypot(dx,dy);if(d<.25||cibleM[2]>.5)cibleM=null;else{wx=dx/d;wy=dy/d}}
    const l=Math.hypot(wx,wy),v=T_.vite?3:1.75;if(l>1){wx/=l;wy/=l}const k=1-Math.exp(-dt*11);vx+=(wx*v-vx)*k;vy+=(wy*v-vy)*k;
    if(Math.hypot(vx,vy)>.01){const X=E.x,Y=E.y;avance(vx*dt,vy*dt);if(cibleM&&Math.hypot(E.x-X,E.y-Y)<.3*Math.hypot(vx,vy)*dt)cibleM[2]+=dt}
    if(prise&&(a||b||cibleM||E.lacet!=prise.l||E.tangage!=prise.t)){if(prise.s){E.dx=E.x-prise.s[0];E.dy=E.y-prise.s[1];[E.x,E.y]=prise.s}prise=null}
    E.dx*=1-vite(5);E.dy*=1-vite(5);if(Math.abs(E.dx)+Math.abs(E.dy)<.002)E.dx=E.dy=0;
    if(!prise&&E.bas){const g=v=>Math.atan(2*v*Math.tan(E.champ*Math.PI/360)),n=Math.abs(E.bas)<.0015?0:E.bas*(1-vite(4));E.tangage-=g(E.bas)-g(n);E.bas=n} // le décentrement devient une inclinaison du regard
    const f0=prise?prise.champ:champ0()*TR.z;E.champ=Math.abs(f0-E.champ)<.02?f0:E.champ+(f0-E.champ)*vite(4);cam.fov=E.champ;decale();cam.updateProjectionMatrix();
    const cible=Math.min(prise?prise.oeil:1.62,plafond()-E.z);E.oeil+=(Math.max(.8,cible)-E.oeil)*vite(prise?9:4);
    E.pz=(E.pz==null||Math.abs(E.pz-E.z)>1)?E.z:E.pz+(E.z-E.pz)*vite(12);
    cam.position.set(E.x+E.dx,Math.min(E.pz+E.oeil,E.z+Math.max(.8,plafond()-E.z)+.03),-E.y-E.dy);cam.rotation.set(E.tangage,E.lacet,0);
    const n=salleDe();if(n&&n!==ici){ici=n;applique(n);montre(zoneDe());maj()}
    regle();if(!ici.ext)ge=Math.min(1,dehorsVu()/2**regC[0]);
  }else{orb.cc.lerp(orb.c,vite(8));orb.dd+=(orb.d-orb.dd)*vite(8);orb.oox+=(orb.ox-orb.oox)*vite(8);orb.ooy+=(orb.oy-orb.ooy)*vite(8);cam.setViewOffset(innerWidth,innerHeight,-orb.oox,-orb.ooy,innerWidth,innerHeight);
    const e=orb.el,h=vue!='X'||e>1.1?'':Object.keys(voisins).filter(k=>{const c=voisins[k].getCenter(v3),x=c.x-5,z=c.z+3.5;return Math.cos(orb.az)*z-Math.sin(orb.az)*x>.6*Math.hypot(x,z)}).join();if(h!=ecartes){ecartes=h;etat()}
    cam.position.set(orb.cc.x-Math.sin(orb.az)*Math.cos(e)*orb.dd,orb.cc.y+Math.sin(e)*orb.dd,orb.cc.z+Math.cos(orb.az)*Math.cos(e)*orb.dd);cam.lookAt(orb.cc);MAQUETTE[vue].forEach((v,k)=>regC[k]=v);fa=theme.fantome;
    for(const k in ECART)Z[k].position.y+=((vue=='E'?ECART[k]:0)-Z[k].position.y)*vite(7);placeEtiquettes(t)}
  for(let k=0;k<4;k++)reg[k]+=(regC[k]-reg[k])*vite(3.5);R.toneMappingExposure=2**reg[0];RG.int.wb.value.set(reg[1],reg[2],reg[3]);RG.ext.gain.value*=(ge/RG.ext.gain.value)**vite(3.5);RV.gain.value=ici.ext?RG.ext.gain.value:RG.int.gain.value;JOUR.value=ici.ext||RG.ext.gain.value>=1?RG.ext.gain.value:.45*RG.ext.gain.value;dome.material.uniforms.g.value.copy(RG.int.wb.value).multiplyScalar(LOIN*J.expo.paysage[+neige]*RG.ext.gain.value);fade.value+=(fa-fade.value)*vite(9);dome.position.copy(cam.position);
  const mues=Object.keys(DY).filter(k=>DY[k].t!==DY[k].cible);for(const k of mues){const d=DY[k];d.t+=Math.sign(d.cible-d.t)*Math.min(Math.abs(d.cible-d.t),dt*2.2);pose(d);bouge=true}if(mues.length)eclaire(mues);
  if(bouge&&(t-tOmbre>70||!Object.values(DY).some(d=>d.t!==d.cible))){bouge=false;tOmbre=t;ombres(0)}
  for(const m of miroirs)m.visible=mode=='marche'&&enVue(m)&&TR.a<1;pas360(dt)}
// au repos, rien n'est redessiné : l'image ne change que si la caméra, une porte, l'exposition ou l'affichage changent
let vu0=-1;
function empreinte(){let h=0;const a=v=>{h=(h*31+Math.round(v*2e4)+9e6)%4294967291},{position:p,quaternion:q}=cam;
  for(const v of[p.x,p.y,p.z,q.x,q.y,q.z,q.w,cam.fov,E.bas,orb.oox/50,orb.ooy/50,...reg,RG.ext.gain.value,fade.value,coupe.value,plat.value,TR.a,TU.m.value])a(v);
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
const PH=J.photos||{},photo=$('photo');let arret=null,posee=null,forme=9;
const bords=()=>photo.classList.toggle('bords',innerWidth/innerHeight>forme);addEventListener('resize',bords); // écran plus large que l'image : ses côtés se fondent dans la vue 3D
const ici_=()=>[E.x,E.y,E.lacet,E.tangage].map(v=>v.toFixed(4)).join();
// écran en hauteur (téléphone debout) : l'image n'a pas le cadre de la vue 3D. Une vignette propose celle de la pièce la plus proche du regard ; touchée, elle s'ouvre en pleine hauteur et se parcourt du doigt
const carte=$('carte'),plein=$('plein'),[cadre,titre,replier]=[plein.firstElementChild,plein.querySelector('strong'),plein.querySelector('button')],grande=cadre.firstElementChild;let pres=null,couche=innerWidth>innerHeight;
const VUES={};for(const z in J.views)J.views[z].forEach((v,i)=>{const[,p,q]=v,e=J.zh[z]+p[2],h=hauteur(p[0],p[1],e+.1),s=PH[z+i]&&salleDe(p[0],p[1],h>-5?h:e);if(s)(VUES[s.id]??=[]).push({k:z+i,z,v,l:Math.atan2(p[0]-q[0],q[1]-p[1])})});
const proche=()=>{let m=null,a=1e9;for(const q of VUES[ici?.id]||[]){const p=q.v[1],d=Math.hypot(p[0]-E.x,p[1]-E.y)+2.5*(1-Math.cos(q.l-E.lacet))-(q.k==pres?.k?.4:0);if(d<a){a=d;m=q}}return m};
const milieu=()=>{cadre.scrollLeft=(cadre.scrollWidth-cadre.clientWidth)/2},replie=()=>{plein.hidden=true;canvas.focus({preventScroll:true})};
carte.onclick=()=>{const c=pres,g=new Image;if(!c)return;vers(c.z,...c.v.slice(1));grande.src=mini(c.k);g.onload=()=>{if(titre.dataset.k==c.k)grande.src=g.src};g.src=PH[c.k];titre.dataset.k=c.k;titre.textContent=typo(c.v[0]);plein.classList.remove('tout');plein.hidden=false;milieu();replier.focus()};
replier.onclick=replie;grande.onclick=()=>{plein.classList.toggle('tout');milieu()};plein.onkeydown=e=>{if(e.code=='Escape')replie()};
addEventListener('resize',()=>{const c=innerWidth>innerHeight;if(c==couche)return;couche=c;plein.hidden=true;if(mode=='marche'&&arret?.p==ici_())vers(arret.k[0],...J.views[arret.k[0]][+arret.k.slice(1)].slice(1))}); // téléphone tourné : même point de vue, avec le cadre du nouveau sens
function photos(){const c=mode=='marche'&&!neige&&!TR.on&&cam.aspect<=1?proche():null;if(c?.k!=pres?.k){pres=c;carte.hidden=!c;if(c)carte.firstElementChild.src=mini(c.k)}
  const ok=mode=='marche'&&!TR.on&&prise&&arret&&PH[arret.k]&&!neige&&cam.aspect>1&&arret.p==ici_()&&!Object.values(DY).some(d=>d.cible!=(d.o?1:0)),k=ok?arret.k:null;if(k==posee)return;posee=k;
  if(!k){photo.classList.remove('la');return}
  const im=new Image;im.onload=()=>{if(posee!=k)return;photo.src=im.src;forme=im.width/im.height;bords();photo.classList.add('la')};im.src=PH[k]}
// ---------- vues à 360 degrés (pipeline/tours.py) : une photo calculée tout autour d'un point. On y tourne la tête ; une étiquette mène au point voisin, à travers la vue 3D ----------
for(const k in TOUR){const q=TOUR[k];q.s=salleDe(q.p[0],q.p[1],q.o-1.62)}
const grossit=f=>{TR.z=Math.max(.45,Math.min(1.12,TR.z*f))};
const point360=(s,x,y)=>{const d=k=>Math.hypot(TOUR[k].p[0]-x,TOUR[k].p[1]-y);return Object.keys(TOUR).filter(k=>TOUR[k].s&&TOUR[k].s===s).sort((a,b)=>d(a)-d(b))[0]};
const proche360=()=>{let m=null,a=1e9;for(const k in TOUR){const q=TOUR[k],d=Math.hypot(q.p[0]-E.x,q.p[1]-E.y)+(q.s===ici?0:20)+(q.z==zoneDe()?0:100);if(d<a){a=d;m=k}}return m};
const portesDepart=()=>{for(const k in DY)DY[k].cible=DY[k].o?1:0}; // les photos sont prises portes dans leur position habituelle
const marche=()=>{if(TR.on){quitte();TR.pref=false;aide(0)}};
function quitte(){if(!TR.on)return;TR.on=false;TR.k=TR.va=null;TR.z=1;etiquettes360();maj()}
// va au point k : à pied s'il est voisin, sinon d'une photo à l'autre ; vise : regarder dans la direction prévue pour ce point
function tour360(k,vise){const q=TOUR[k];if(!q)return;if(neige)$('bnei').click();
  const l=TR.on&&mode=='marche'?TR.liens.find(l=>l.k==k):null,pres=l||mode=='marche'&&q.s===ici,P=[[E.x,E.y],...(l?l.par:[]),q.p],D=[];let d=0;for(let i=1;i<P.length;i++)D.push(d+=Math.hypot(P[i][0]-P[i-1][0],P[i][1]-P[i-1][1]));
  photo360(k).then(()=>{if(TR.k==k)montre360(k)},()=>{if(TR.k==k)quitte()});
  if(pres&&!vise&&d<9.5&&!calme){if(prise){if(prise.s)[E.x,E.y]=P[0]=prise.s;prise=null}cibleM=null;vx=vy=0;TR.on=true;TR.k=null;TR.z=1;TR.va={k,P,D,d,t:0};
    for(const p of portes)for(let i=1;i<P.length;i++)if(traverse([p.r[0]-.05,p.r[1]-.05,p.r[2]+.05,p.r[3]+.05,0,1],P[i-1][0],P[i-1][1],.5,P[i][0],P[i][1],.5)&&Math.abs(p.r[4]-E.z)<3.2)bascule(p.door,true)}
  else{const g=E.lacet,meme=TR.a>.9&&!vise;vers(q.z,[...q.p,q.o-1.62-J.zh[q.z]],[...q.v,q.o-J.zh[q.z]]);if(meme)E.lacet=g;TR.on=true;TR.k=k;TR.z=1;portesDepart();if(TR.a>.5&&TU.c.value){TU.d.value=TU.c.value;TU.m.value=1}}
  etiquettes360();maj();TR.pref=true;aide(1)}
async function montre360(k){const t=await photo360(k);if(TR.k!=k)return;if(TR.vu!=k||TU.c.value!==t){if(TU.m.value<=0)TU.d.value=TU.c.value||t;TU.c.value=t;TR.vu=k;frais=3}
  if(!tactile)setTimeout(async()=>{for(const l of[...TR.liens])if(TR.k==k)await photo360(l.k).catch(()=>{})},1500)} // les points voisins d'avance, sur ordinateur
function trajet360(dt){const v=TR.va;v.t=Math.min(1,v.t+dt/(.5+v.d/3));const s=v.d*(v.t<.5?2*v.t*v.t:1-2*(1-v.t)**2);let i=v.D.findIndex(d=>d>=s-1e-6);if(i<0)i=v.D.length-1;const a=v.P[i],b=v.P[i+1],o=v.D[i-1]||0,u=v.D[i]>o?(s-o)/(v.D[i]-o):1;
  E.x=a[0]+(b[0]-a[0])*u;E.y=a[1]+(b[1]-a[1])*u;const h=hauteur(E.x,E.y,E.z);if(h>-5)E.z=h;
  if(v.D[i]-o>.25){const c=Math.atan2(a[0]-b[0],b[1]-a[1])-E.lacet;E.lacet+=Math.atan2(Math.sin(c),Math.cos(c))*Math.min(1,dt*4)}E.tangage*=1-Math.min(1,dt*3);
  if(v.t==1){TR.va=null;TR.k=v.k;portesDepart();montre360(v.k).catch(()=>{if(TR.k==v.k)quitte()});etiquettes360();maj()}}
// étiquettes des points voisins, là où l'on passe
function etiquettes360(){const p=$('sauts');p.replaceChildren();TR.liens=[];if(!TR.on||!TR.k)return;const o=TOUR[TR.k];
  for(const[a,b,na,nb,ea,eb,par]of J.tours.liens){const ici_=a==TR.k;if(!ici_&&b!=TR.k)continue;const k=ici_?b:a,q=TOUR[k],e=ici_?ea:eb,c=cree('button',ici_?nb:na,p,'pan saut');c.onclick=()=>tour360(k);
    TR.liens.push({k,e:c,par:ici_?par:[...par].reverse(),v:e?P3(e[0],e[1],o.o-1.62+e[2]):P3(...q.p,q.o-.55)})}
  for(const l of TR.liens){l.w=l.e.offsetWidth/2+4;l.h=l.e.offsetHeight/2+3}}
// hors du champ, l'étiquette attend au bord de l'écran, du côté où il faut tourner la tête
function placeSauts(){if(!TR.liens.length)return;const W=innerWidth,H=innerHeight,pris=[],la=!!TR.k,cote=[0,0];cam.updateMatrixWorld();
  const L=TR.liens.map(l=>{v3.copy(l.v).project(cam);const x=(v3.x*.5+.5)*W,y=(.5-v3.y*.5)*H;return[l,x,y,v3.z<1&&x>-.2*l.w&&x<W+.2*l.w]});
  for(let[l,x,y,vu]of L.sort((a,b)=>b[3]-a[3])){let b=0;if(!vu){const p=TOUR[TR.k].p,c=Math.atan2(p[0]-l.v.x,-l.v.z-p[1])-E.lacet;b=Math.sin(c)>0?1:2;y=H*.46+(cote[b-1]++)*46;x=b==1?0:W}
    x=Math.min(W-l.w-8,Math.max(l.w+8,x));y=Math.min(H-150,Math.max(130,y));for(let i=0;i<8&&pris.some(p=>Math.abs(p[0]-x)<p[2]+l.w&&Math.abs(p[1]-y)<p[3]+l.h);i++)y+=l.h;pris.push([x,y,l.w,l.h]);
    l.e.classList.toggle('la',la);l.e.dataset.b=b;l.e.style.transform=`translate(${x}px,${y}px) translate(-50%,-50%)`}}
function pas360(dt){const v=TR.on&&TR.k&&TR.vu==TR.k&&!Object.values(DY).some(d=>d.t!==(d.o?1:0)&&d.z==TOUR[TR.k].z)?1:0;TR.a=v>TR.a?Math.min(1,TR.a+dt/.45):Math.max(TR.on&&!TR.va&&TU.m.value>0?TR.a:0,TR.a-(v<TR.a?dt/.3:0));TU.a.value=TR.a*TR.a*(3-2*TR.a);
  if(TU.m.value>0&&TR.vu==TR.k)TU.m.value=Math.max(0,TU.m.value-dt/.6);placeSauts();$('btou').classList.toggle('attend',!!TR.k&&TR.vu!=TR.k)}
function rendu(){const plein=TR.a>=1&&TU.c.value;if(!plein)R.render(S,cam);if(TR.a>0&&TU.c.value){R.autoClear=false;R.render(TR.s,cam);R.autoClear=true}}
$('btou').hidden=!Object.keys(TOUR).length;$('btou').onclick=()=>{ferme();if(mode=='marche'&&TR.on)marche();else if(mode=='marche')tour360(proche360());else tour360(premier(vue=='E'?'A':vue)||premier('A'),true)};
function boucle(t){const dt=Math.min(.05,(t-av)/1000);const brut=t-av;av=t;if(!window.__fige){pas(dt,t);const e=empreinte();if(e!=vu0){vu0=e;frais=3}if(frais>0){frais--;REPOS.n=0;rendu()}else if(mode=='marche'&&REPOS.n<REPOS.max&&!document.hidden&&TR.a<=0)repos();photos()
  if(brut<400){lent=lent*.96+brut*.04;if(lent>27&&ratio>1&&t>6000){ratio=Math.max(1,ratio-.25);R.setPixelRatio(ratio);taille();lent=16}}}
  requestAnimationFrame(boucle)}
canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();chargement.classList.remove('off','petit');document.body.append(chargement);$('msg').textContent='L’affichage 3D s’est interrompu. Rechargez la page.'});
// premier affichage : tous les programmes graphiques sont demandés d'un coup, vers l'écran puis vers une texture (sondes, miroirs) ; le navigateur les
// compile en parallèle pendant que la page reste vivante. Même effet que compileAsync, qui n'attend qu'une des deux variantes de chaque matière
async function prepare(){const pause=ms=>new Promise(r=>setTimeout(r,ms));
  R.compile(S,cam);const rt=new T.WebGLRenderTarget(1,1);R.setRenderTarget(rt);R.compile(S,cam);R.setRenderTarget(null);rt.dispose();
  const L=R.info.programs,n=L.length;annonce('Préparation des matières…');for(const t of Object.values(TX)){R.initTexture(t);await pause(0)}
  for(let k;(k=L.filter(p=>!p.isReady()).length);){$('bar').style.width=100*(1-k/n)+'%';await pause(40)}}
taille();await prepare();
ombres(0,1);{const l=E.lacet,t=E.tangage;if(DEBUT)tour360(DEBUT,true);else vers('A',...J.views.A[0].slice(1));if(accueil){E.lacet=l;E.tangage=t;TR.vu=DEBUT;TR.a=1}}regle();regC.forEach((v,i)=>reg[i]=v);RG.ext.gain.value=dehorsVu()/2**reg[0];
window.V={E,TR,TU,tour360,quitte,rendu,ombres,soleils,RG,reg,MAQUETTE,repos,REPOS,SC,vers,entreMaquette,choisit,pas,R,S,cam,Z,DY,bascule,avance,touche,hauteur,orb,maj,recadre,J,K,T,salles,get theme(){return theme},get ici(){return ici},neige:v=>{if(v!=neige)$('bnei').click()}};
pas(.016,0);R.render(S,cam);rendu();$('bar').style.width='100%';accueil=false;document.body.classList.remove('accueil');chargement.classList.add('off');setTimeout(()=>chargement.remove(),900);if(aideT)efface(7000); // la vue 3D est dessinée une fois derrière la photo : elle sera prête au premier pas
setTimeout(()=>abords(ici.z),1500);setTimeout(herbe,2200);setTimeout(fini,6000);
requestAnimationFrame(t=>{av=t;boucle(t)});
