import * as T from 'three';
import {Reflector} from 'three/addons/objects/Reflector.js';
const echec=e=>{console.error(e);const m=document.getElementById('msg');if(m)m.textContent=/webgl/i.test(e?.message||e)?'La 3D est arrêtée sur cet appareil. Fermez les autres onglets, puis rechargez la page.':'Le chargement a échoué. Vérifiez la connexion, puis rechargez la page.'};
addEventListener('unhandledrejection',e=>echec(e.reason));addEventListener('error',e=>echec(e.error||e.message)); // un échec au premier niveau d'un module n'arrive que par « error »
const $=i=>document.getElementById(i),tactile=matchMedia('(pointer:coarse)').matches,PLAGE={int:2,ext:4}; // lumière maximale des cartes, dedans et dehors (PLAGES de pipeline/lumiere.py)
const ETAGES=[['G','RDC','Rez-de-chaussée, commun'],['A','1er','1er étage, logement 1'],['B','2e','2e étage, logement 2'],['C','Combles','Combles, logement 2']];
const DEHORS=['X','Dehors','Extérieur'],ECLATEE=['E','Niveaux','Du garage aux combles'],TOUT=['X','Dehors','Façades et abords'];
const GROUPES=[['maison','Maison','GABC'],['l1','Logement 1','A'],['l2','Logement 2','BC'],['commun','Commun','G']]; // ce que montre la vue éclatée
const nomEtage=z=>[...ETAGES,DEHORS].find(e=>e[0]==z)[2];

// ---------- retouches des shaders : lumière précalculée, grisé des vues à thème ----------
const SC=T.ShaderChunk;
SC.tonemapping_pars_fragment=SC.tonemapping_pars_fragment.replace('color = AgXOutsetMatrix * color;','color=pow(max(color,0.),vec3(2.1));{float l=dot(color,vec3(.2126,.7152,.0722));color=l+(color-l)*1.08;}\ncolor = AgXOutsetMatrix * color;'); // même courbe dans pipeline/photos.py
const V3=(x=0,y=0,z=0)=>new T.Vector3(x,y,z),fade={value:0},coupe={value:0},plat={value:0},soleil={value:1},phase={value:0},cadres={value:[V3(1,1,1),V3(1,1,1)]};
// coupe : en maquette, ce que la lumière n'atteint jamais (dessus de placard, mur caché par un faux plafond) prend la teinte des murs coupés ; plat : lumière uniforme des vues sans mobilier
// deux jeux de réglages : intérieur (reflets de la pièce) et extérieur (reflets du ciel) ;
// soleil : part du soleil direct ; cadres : largeur, hauteur et profondeur en mètres des deux cartes d'ombre ; phase : tirage des ombres douces
// expo : exposition et balance des blancs tous les 30 degrés, depuis le nord en tournant vers l'ouest, puis leur moyenne, pour le zénith et le sol ; dvu : exposition du dehors vu de dedans ;
// dehors : 1 pour ce qui s'expose ainsi ; regard : direction de chaque point de l'écran. Chaque pixel a le réglage de sa direction, comme dans les photos à 360 degrés (reglage,
// pipeline/tours.py) : la clarté des murs ne change plus quand on tourne la tête, ni quand on passe de la photo à la 3D
const EXPO={expo:{value:Array.from({length:13},()=>new T.Vector4(3,1,1,1))},dvu:{value:Array(12).fill(9)},regard:{value:new T.Matrix3}},DEDANS={value:0},DEHORS_={value:1};
SC.tonemapping_pars_fragment=SC.tonemapping_pars_fragment.replace(/vec3 AgXToneMapping\( vec3 color \) \{([\s\S]*?)color \*= toneMappingExposure;/,`uniform vec4 expo[13];uniform float dvu[12],dehors;uniform mat3 regard;
vec3 reglage(){vec3 d=regard*vec3(gl_FragCoord.xy,1.);float a=atan(-d.x,-d.z)*1.9098593+12.,n=floor(a+.5),t=a-n,u=.5*(.5-t)*(.5-t),v=.5*(.5+t)*(.5+t),w=1.-u-v;int i=int(n)%12,p=(i+11)%12,q=(i+1)%12;
 vec4 e=mix(expo[12],u*expo[p]+w*expo[i]+v*expo[q],sqrt(length(d.xz)/length(d)));float k=exp2(e.x);if(dehors>0.)k=min(k,dehors*(u*dvu[p]+w*dvu[i]+v*dvu[q]));return k*e.yzw;}
// hautes lumières retenues, couleur gardée : au soleil, le bois et les tissus ne pâlissent pas (doux, pipeline/photos.py)
vec3 AgXToneMapping( vec3 color ) {$1color *= toneMappingExposure*reglage();{float x=log2(max(dot(color,vec3(.2126,.7152,.0722)),1e-6)/2.);if(x>0.)color*=exp2(-.58*(x-.6*(1.-exp(-x/.6))));}`);
// box, box2 : murs où ramener les reflets, et endroit d'où ils ont été pris ; deux, env2 : seconde prise, pour une pièce en L
const prises=()=>({deux:{value:0},env2:{value:null},...Object.fromEntries(['box','box2'].flatMap(n=>['Min','Max','Pos'].map(k=>[n+k,{value:V3()}])))});
// net0, net1 : profondeur des deux cartes d'ombre, comparée par la carte graphique elle-même ; bMin, bMax, nb : meubles de la pièce, qui arrêtent les reflets du sol
const NB=tactile?0:24,commun={...EXPO,fade,soleil,phase,cadres,net0:{value:null},net1:{value:null},nb:{value:0},...Object.fromEntries(['bMin','bMax'].map(k=>[k,{value:Array.from({length:NB||1},()=>V3())}]))};
const RG={int:{...prises(),...commun,plage:{value:PLAGE.int},dehors:DEDANS,coupe,plat},ext:{...prises(),...commun,plage:{value:PLAGE.ext},dehors:DEHORS_,coupe:{value:0},plat:{value:0}}};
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
uniform highp sampler2DShadow net0,net1;
float ombre(sampler2D t,highp sampler2DShadow f,vec3 c,vec2 g,vec3 k,vec2 n,float cherche){
  float a=6.2831853*fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))+phase),e=.004/k.z,s=0.,q=0.;
  for(int i=0;i<10;i++){vec2 o=disque(i,10.,a)*cherche/k.xy;float z=profondeur(t,c.xy+o);if(z<c.z+dot(o,g)-e){s+=z;q++;}}
  if(q<.5)return 1.;
  float w=max(max(c.z-s/q,0.)*k.z*.0085,1.2*k.x/n.x),l=0.; // chaque lecture compare quatre points et les fond : ni franges en marchant, ni marches d'escalier à l'arrêt
  for(int i=0;i<NTIR;i++){vec2 o=disque(i,float(NTIR),a+1.7)*w/k.xy;l+=texture(f,vec3(c.xy+o,c.z+dot(o,g)-e));}
  return l/float(NTIR);}
bool dedans(vec3 c){return all(greaterThan(c,vec3(.004)))&&all(lessThan(c,vec3(.996)));}
#endif
`;
const ECLAIRE=SC.lights_fragment_begin.replace(/#if \( NUM_DIR_LIGHTS > 0 \) && defined\( RE_Direct \)[\s\S]*?#pragma unroll_loop_end\n#endif/,`#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 1
{vec3 a=vDirectionalShadowCoord[0].xyz,b=vDirectionalShadowCoord[1].xyz;vec2 ga=pente(a),gb=pente(b);getDirectionalLightInfo(directionalLights[0],directLight);
 float f=smoothstep(.0,.05,dot(nonPerturbedNormal,directLight.direction))*soleil;
 if(f>0.){if(dedans(a))f*=ombre(directionalShadowMap[0],net0,a,ga,cadres[0],directionalLightShadows[0].shadowMapSize,.05);else if(dedans(b))f*=ombre(directionalShadowMap[1],net1,b,gb,cadres[1],directionalLightShadows[1].shadowMapSize,.12);
  if(f>0.){directLight.color*=f;RE_Direct(directLight,geometryPosition,geometryNormal,geometryViewDir,geometryClearcoatNormal,material,reflectedLight);}}}
#endif`);
if(!ECLAIRE.includes('dedans(a)')||!SC.tonemapping_pars_fragment.includes('vec3(2.1)')||!SC.tonemapping_pars_fragment.includes('*reglage()'))console.error('shaders de three.js modifiés : retouches sans effet');
// enduits : légères inégalités de teinte, à l'échelle du mètre puis de la main ; murs de façade : coulures (pas sur les plafonds), pied de mur un peu plus gris et, de près, grain du crépi
const ENDUITS={mur:[.055,0],plafond:[.035,0],teinte:[.07,0],facade:[.06,1],ocre:[.07,1],voisin:[.09,1],betonmur:[.10,0],beton_dehors:[.10,0],neige:[.07,0],herbe:[.42,0],asphalte:[.30,0],enrobe_cour:[.26,0],enrobe_reprise:[.18,0],gravier:[.22,0],accotement:[.30,0],trottoir:[.16,0],tole:[.10,1],terre:[.22,0],
 voisin_blanc:[.08,1],voisin_ocre:[.09,1],pierre_voisin:[.10,1],toit_sombre:[.08,0],toit_moyen:[.08,0],toit_clair:[.08,0],toit_galva:[.08,0],toit_rouille:[.12,0]};
// sous la neige : givre sur l'herbe et la terre ; chaussée mouillée, plus sombre et plus brillante, avec des plaques de neige tassée
const NUL={value:0},GIVRE={value:0},MOUILLE={value:0},GEL={herbe:GIVRE,terre:GIVRE,gravier:GIVRE,accotement:GIVRE},EAU={asphalte:MOUILLE,enrobe_cour:MOUILLE,enrobe_reprise:MOUILLE};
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
float ailleurs(){float d=length(max(max(boxMin-vWP,vWP-boxMax),0.));if(deux>.5)d=min(d,length(max(max(box2Min-vWP,vWP-box2Max),0.)));return smoothstep(.25,.9,d);} // 1 dans une autre pièce que celle où l'on est
float suite(vec3 r,vec3 m,vec3 n,vec3 k,vec3 l,float u){vec3 c=max((n-vWP)/r,(m-vWP)/r);float t=max(0.,min(min(c.x,c.y),c.z));vec3 h=vWP+r*t;return 1.-smoothstep(.05,.35+1.5*u*t,length(max(max(k-h,h-l),0.)));} // le rayon sort-il d'une partie dans l'autre ? passage d'autant plus doux que la matière est mate et le mur loin
${NB?`uniform vec3 bMin[${NB}],bMax[${NB}];uniform int nb;
// part du reflet que les meubles laissent passer : la prise, faite au milieu de la pièce, ignore ce qui est posé sur le sol
float passe(vec3 d,float u){float v=1.;for(int i=0;i<nb;i++){vec3 a=(bMin[i]-vWP)/d,b=(bMax[i]-vWP)/d,p=min(a,b),q=max(a,b);float e=max(max(max(p.x,p.y),p.z),0.),f=min(min(q.x,q.y),q.z);v=min(v,1.-smoothstep(0.,.06+.6*u*e,f-e));}return v;}`:''}
vec3 reflet(vec3 r,float u,bool mur){float w=deux*smoothstep(-.4,.4,ecart(boxMin,boxMax)-ecart(box2Min,box2Max));vec3 c=vec3(0.);
  if(mur&&deux>.5)w=mix(suite(r,boxMin,boxMax,box2Min,box2Max,u),1.-suite(r,box2Min,box2Max,boxMin,boxMax,u),w);
  if(w<1.)c+=(1.-w)*textureCubeUV(envMap,mur?ramene(r,boxMin,boxMax,boxPos):r,u).rgb;
  if(w>0.)c+=w*textureCubeUV(env2,mur?ramene(r,box2Min,box2Max,box2Pos):r,u).rgb;return c;}
`,EPROUVE='radiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness );';
const PRE_SOL=new T.Vector3(0,.4,.42); // herbe : aucun reflet ; sol assombri au pied des brins, près de la maison puis au loin
const FEUILLES=/_leaves|potted_plant_04/; // une feuille n'a pas d'épaisseur : elle se voit des deux côtés, plus sombre de dos
const SOLS=/^(parquet|calcaire|resine|beton)/,ETOFFES=/^(lin|sofa|teddy|eponge|tartan|toile|berbere|laine|housse|tapis)/; // sols : les meubles y arrêtent les reflets ; étoffes : un duvet clair accroche la lumière sur leurs bords
// pli : relief des étoffes à grande maille (plis, creux des coussins), une normale par point de la carte des meubles, tirée du tissu fin des photos (pipeline/meubles.py)
function patch(m,vtx,ext,nom,pli){const enduit=ENDUITS[nom],sol={value:SOLS.test(nom)?1:0},duvet={value:ETOFFES.test(nom)?.3:0},dos={value:FEUILLES.test(nom)?.8:1},force={value:enduit?.[0]??0},pre={value:nom=='herbe'?PRE_SOL:nom=='brins'?new T.Vector3(0,1,1):new T.Vector3((/^auto/.test(nom)?2.2:1)*(J.accord?.reflets?.[nom]??1),1,1)}; // ce sont des réglages : tous les enduits partagent le même programme
  m.onBeforeCompile=s=>{
    Object.assign(s.uniforms,RG[ext?'ext':'int'],{force,pre,dos,sol,duvet,plis:{value:pli},givre:GEL[nom]||NUL,mouille:EAU[nom]||NUL});
    for(const c of['vertex','fragment'])s[c+'Shader']=s[c+'Shader'].replace(`#include <uv_pars_${c}>`,SC['uv_pars_'+c].replace('varying vec2 vLightMapUv','centroid varying vec2 vLightMapUv')); // jamais lue hors de la surface, même au bord d'un pixel
    s.vertexShader=s.vertexShader.replace('#include <common>',`#include <common>\nvarying vec3 vWP;varying float vH;${vtx?'attribute vec3 vl;varying vec3 vL;':''}`)
      .replace('#include <project_vertex>',`#include <project_vertex>\nvWP=(modelMatrix*vec4(transformed,1.)).xyz;vH=position.y-(position.y>8.6?8.72:position.y>5.75?5.8:position.y>2.85?2.9:0.);${vtx?'vL=vl;':''}`);
    s.fragmentShader=s.fragmentShader.replace('#include <common>',`#include <common>\nvarying vec3 vWP;varying float vH;uniform vec3 pre,cadres[2];uniform float plage,fade,coupe,plat,soleil,phase,force,dos,sol,duvet,givre,mouille;${vtx?'varying vec3 vL;':''}${pli?'uniform sampler2D plis;':''}${enduit?BRUIT:''}\n#define NTIR ${tactile?7:12}`)
      .replace('#include <normal_fragment_begin>',pli?SC.normal_fragment_begin.replace('vec3 normal = normalize( vNormal );','vec3 normal = normalize( vNormal ),nette=normal;{vec3 q=texture2D(plis,vLightMapUv).xyz*2.-1.;if(dot(q,q)>.3)normal=normalize((viewMatrix*vec4(q,0.)).xyz);}'):'#include <normal_fragment_begin>')
      .replace('#include <shadowmap_pars_fragment>',SC.shadowmap_pars_fragment+OMBRE)
      .replace('#include <color_fragment>',`#include <color_fragment>${enduit?`\nfloat mouillure=1.;{float px=length(dFdx(vWP))+length(dFdy(vWP)),n=bruit(vWP*.9)*.45+bruit(vWP*3.7)*.33+mix(bruit(vWP*17.),.5,smoothstep(.02,.06,px))*.22;diffuseColor.rgb*=(1.+force*(n-.5)*2.*(1.-plat))*mix(mix(pre.y,pre.z,smoothstep(15.,75.,distance(vWP.xz,vec2(5.,-3.5)))),mix(.5,1.,pre.x),plat);if(givre>0.)diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.60,.62,.64)*(.85+.3*n),givre);if(mouille>0.){diffuseColor.rgb=mix(diffuseColor.rgb,mix(diffuseColor.rgb*.55,vec3(.62,.64,.66),smoothstep(.62,.78,bruit(vWP*1.3)*.6+bruit(vWP*5.)*.4)),mouille);mouillure=1.-.45*mouille;}${enduit[1]?'vec3 pl=cross(dFdx(vWP),dFdy(vWP));float c=bruit(vec3(vWP.x*7.,vWP.y*.55,vWP.z*7.))*bruit(vec3(vWP.x*1.3,vWP.y*.3,vWP.z*1.3))*(1.-smoothstep(.1,.5,abs(pl.y)/max(length(pl),1e-12)));diffuseColor.rgb*=1.-.09*smoothstep(.22,.62,c)-.13*(1.-smoothstep(-.4,1.1,vWP.y))*(.6+.8*n);diffuseColor.rgb*=1.+.26*(bruit(vWP*78.)*.6+bruit(vWP*190.)*.4-.5)*(1.-smoothstep(.003,.016,px));':''}}`:''}`)
      .replace('#include <roughnessmap_fragment>',`#include <roughnessmap_fragment>${enduit?'\nroughnessFactor*=mouillure;':''}`)
      .replace('#include <lights_physical_fragment>',SC.lights_physical_fragment+'\nmaterial.specularColor*=pre.x;material.specularF90*=min(pre.x,1.);')
      .replace('#include <lightmap_pars_fragment>',SC.lightmap_pars_fragment+BICUBIQUE)
      .replace('#include <envmap_physical_pars_fragment>',PRISE)
      .replace('#include <lights_fragment_maps>',SC.lights_fragment_maps.replace('texture2D( lightMap, vLightMapUv )','lumiere( lightMap, vLightMapUv )').replace('iblIrradiance += getIBLIrradiance( geometryNormal );','')
        .replace(EPROUVE,`{const vec3 y=vec3(.3,.6,.1);float u=material.roughness;vec3 n=inverseTransformDirection(geometryNormal,viewMatrix),d=inverseTransformDirection(normalize(mix(reflect(-geometryViewDir,geometryNormal),geometryNormal,u*u)),viewMatrix),r=reflet(d,u,true),i=irradiance/PI;
          float c=max(dot(reflet(n,1.,false),y),1e-4),e=max(dot(i,y),.02*c),pose=sol*step(.9,n.y);
          r*=min(min((.8+.3*u*u)*pow(e/c,mix(u*u,1.5,pose)),1.),(metalnessFactor>.5?max(1.5,.004/(u*u*u*u)):max(1.,.25/(u*u*u*u)))*e/max(dot(r,y),1e-6));
          ${NB?'if(pose>.5&&nb>0)r=min(r,mix(.35*i,r,passe(d,u)));':''}r=mix(r,.8*i,ailleurs());if(metalnessFactor>.5)r=max(r,.5*i);radiance+=r;}`)) // la prise vaut pour le milieu de la pièce (clarté c) : un reflet flou suit la clarté d'ici (e), qu'il ne peut guère dépasser, surtout dans un métal brossé, souvent en creux ou contre un mur, sans tomber non plus bien au-dessous. Un sol la suit de près, et les meubles posés dessus arrêtent ses reflets : sinon un voile clair le couvre sous les tables. Dans une pièce voisine, vue par la porte, la prise d'ici ne vaut plus rien : le reflet y a la clarté du lieu. Mesuré sur les photos à 360 degrés
      .replace('#include <lights_fragment_begin>',`${ECLAIRE}\n${vtx?'irradiance+=vL*vL*plage*PI*(gl_FrontFacing?1.:dos);':''}`)
      .replace('#include <lights_fragment_end>',`float nuit=dot(irradiance,vec3(.333));{vec3 dl=normalize((viewMatrix*vec4(.25,.75,.6,0.)).xyz);irradiance=mix(irradiance,vec3(.62,.60,.57)*(.72+.45*dot(nonPerturbedNormal,dl)),plat)*clamp(1.+dot(normal-${pli?'nette':'nonPerturbedNormal'},dl)*.7,.45,1.6)*(1.+duvet*(pow(1.-min(abs(dot(normal,geometryViewDir)),1.),3.)-.1));radiance*=1.-.7*plat;reflectedLight.directDiffuse*=1.-plat;reflectedLight.directSpecular*=1.-plat;
        vec3 a=vec3(0.),b=vec3(0.);computeMultiscattering(geometryNormal,geometryViewDir,material.specularColor,material.specularF90,material.roughness,a,b);reflectedLight.directDiffuse*=1.-max(max(a.r+b.r,a.g+b.g),a.b+b.b);iblIrradiance=irradiance;irradiance=vec3(0.);} // la part renvoyée en reflet ne l'est plus en lumière mate, comme dans les images\n#include <lights_fragment_end>`)
      .replace('#include <dithering_fragment>','#include <dithering_fragment>\nif(!(dot(gl_FragColor.rgb,vec3(1.))<3000.))gl_FragColor.rgb=vec3(.05,.035,.022);{float g=dot(gl_FragColor.rgb,vec3(.3,.59,.11));gl_FragColor.rgb=mix(gl_FragColor.rgb,(.56+.40*g)*vec3(.995,.995,.975),fade);gl_FragColor.rgb=mix(gl_FragColor.rgb,vec3(.227,.212,.196),coupe*(1.-smoothstep(.006,.03,nuit))*mix(1.,step(1.9,vH),plat));}');
  };
  m.customProgramCacheKey=()=>'p'+vtx+(enduit?'e'+enduit[1]:'')+(pli?'r':'');m.shadowSide=T.DoubleSide;
}

// ---------- chargement ----------
const souffle=(ms=0)=>new Promise(r=>setTimeout(r,ms)),RECU={}; // RECU : octets déjà arrivés, fichier par fichier
const insiste=async(f,n=4)=>{for(let i=1;;i++)try{return await f()}catch(e){if(i==n)throw e;console.warn(e);await souffle(300*2**i)}}; // réseau instable : quatre essais
let ARRIVEES=0; // paquets reçus, tous fichiers confondus : un quart de minute sans aucun, et la connexion est morte sans le dire ; on redemande
const octets=u=>insiste(async()=>{const c=new AbortController;let v=ARRIVEES,k=0;const t=setInterval(()=>{if(v!=ARRIVEES){v=ARRIVEES;k=0}else if(++k>6)c.abort()},2000);
  try{const r=await fetch(u,{signal:c.signal});ARRIVEES++;if(!r.ok)throw Error(u+' : '+r.status);if(!r.body)return await r.arrayBuffer();
    const rd=r.body.getReader(),p=[];let n=0,o=0;for(;;){const{done,value}=await rd.read();if(done)break;ARRIVEES++;p.push(value);RECU[u]=n+=value.length}const a=new Uint8Array(n);for(const c of p){a.set(c,o);o+=c.length}return a.buffer}finally{clearInterval(t)}});
const[J,K]=(await Promise.all(['maison.json','calques.json'].map(f=>octets(f+(document.documentElement.dataset.empreinte||''))))).map(b=>JSON.parse(new TextDecoder().decode(b)));
const canvas=$('vue'),R=new T.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance'});
let ratio=Math.min(devicePixelRatio||1,tactile?2:1.75);const PLEIN=ratio;R.setPixelRatio(ratio);
R.toneMapping=T.AgXToneMapping;R.outputColorSpace=T.SRGBColorSpace;
const S=new T.Scene(),cam=new T.PerspectiveCamera(72,1,.04,400);cam.rotation.order='YXZ';
const aniso=Math.min(8,R.capabilities.getMaxAnisotropy());
// ---------- la visite s'ouvre sur une photo à 360 degrés (pipeline/tours.py) : on y tourne la tête et on passe d'un lieu à l'autre pendant que la maison se monte derrière ----------
const E={x:4.2,y:3.55,z:2.9,lacet:0,tangage:0,oeil:1.62,champ:70,bas:0,dx:0,dy:0},champ0=()=>cam.aspect<1?84:70; // y vers le nord, z altitude des pieds ; bas : décentrement vertical de l'image
// TR : on, vue à 360 degrés affichée ; pref, on visite ainsi tant que l'on n'a pas choisi de marcher ; k, point où l'on se tient ; a, opacité de la photo ; va, trajet en cours ; z, grossissement ; tex, dernières photos chargées
const TOUR=J.tours?.points||{},TR={on:false,pref:true,k:null,vu:null,a:0,va:null,z:1,s:new T.Scene,tex:new Map,liens:[]},calme=matchMedia('(prefers-reduced-motion:reduce)').matches;
{const m=TR.m=new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({transparent:true,depthTest:false,depthWrite:false,uniforms:{c:{value:null},c2:{value:null},d:{value:null},d2:{value:null},a:{value:0},m:{value:0},e:{value:new T.Vector2},o:{value:new T.Matrix3}}, // c, d : clarté de la photo et de celle qui s'efface ; c2, d2 : leurs couleurs ; e : force de l'étalement de leurs teintes ; o : l'ancienne photo, d, garde sa direction pendant que la nouvelle paraît
  vertexShader:'varying vec3 r;void main(){gl_Position=vec4(position.xy,0.,1.);r=vec3((position.x+projectionMatrix[2][0])/projectionMatrix[0][0],(position.y+projectionMatrix[2][1])/projectionMatrix[1][1],-1.)*mat3(viewMatrix);}', // r : direction regardée ; un cube autour de l'œil, découpé au bord de l'image, laissait parfois un triangle faux
  // lu : teintes remises d'aplomb, l'inverse de etale (pipeline/tours.py) ; h : grain d'un niveau au plus, qui cache les paliers de l'image dans les murs unis
  fragmentShader:'uniform samplerCube c,c2,d,d2;uniform float a,m;uniform vec2 e;uniform mat3 o;varying vec3 r;'+
   'vec3 lu(float y,vec2 q,float k){q-=.5;vec3 t=vec3(1.402*q.y,-.344136*q.x-.714136*q.y,1.772*q.x),s=max(t/(1.0001-y),-t/(y+.0001));return y+t/(1.+k-k*clamp(max(s.x,max(s.y,s.z)),0.,1.));}'+
   'vec3 h(vec2 p){vec3 q=fract(p.xyx*vec3(.1031,.103,.0973));q+=dot(q,q.yxz+33.33);return fract((q.xxy+q.yzz)*q.zyx);}'+
   'void main(){vec3 k=lu(textureCube(c,r).r,textureCube(c2,r).rg,e.x);if(m>0.){vec3 s=o*r;k=mix(k,lu(textureCube(d,s).r,textureCube(d2,s).rg,e.y),m);}gl_FragColor=vec4(k+(h(gl_FragCoord.xy)+h(gl_FragCoord.xy+61.7)-1.)/255.,a);}'}));
  m.onBeforeRender=()=>{const u=m.material.uniforms;u.e.value.set(u.c.value?.etale||0,u.d.value?.etale||0);u.c2.value=u.c.value?.q??null;u.d2.value=u.d.value?.q??null};m.frustumCulled=false;TR.s.add(m)}
const TU=TR.m.material.uniforms;
// fichier à montrer : la vue entière ou sa version légère (-l, faces de 384 points, web.py), de jour ou du soir
const enSoir=k=>!!J.tours.soir?.includes(k),enHiver=k=>!!J.tours.hiver?.includes(k),enDeux=k=>!!J.tours['soir-hiver']?.includes(k),fichier=(k,e='')=>'tours/'+(TR.soir&&neige&&enDeux(k)?'soir-hiver/':TR.soir&&enSoir(k)?'soir/':neige&&enHiver(k)?'hiver/':'')+k+e+'.webp'+(J.tours.v||''),prend=octets;
// vue à 360 degrés (pipeline/cube360.py) : six images bout à bout, ouvertes tour à tour. La carte graphique les range comme le WebP, clarté pleine taille et couleur à demi : 2 048 points par face
// y tiennent dans 36 Mio sur un téléphone, 48 sur un ordinateur avec les réductions ; en rouge, vert et bleu, il en fallait 54 et 72 pour 1 536
const RANGE=(()=>{const t=new T.Texture,oeil=new T.OrthographicCamera(-1,1,1,-1,0,1),s=new T.Scene,q=new T.Mesh(new T.PlaneGeometry(2,2));let cote=0;Object.assign(t,{colorSpace:T.NoColorSpace,flipY:false,generateMipmaps:false,minFilter:T.LinearFilter});q.frustumCulled=false;s.add(q);
  const M=['y,0.,0.','(c.b-y)/1.772+.5,(c.r-y)/1.402+.5,0.'].map(f=>new T.ShaderMaterial({uniforms:{t:{value:t}},vertexShader:'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}',fragmentShader:'uniform sampler2D t;varying vec2 u;void main(){vec3 c=texture2D(t,u).rgb;float y=dot(c,vec3(.299,.587,.114));gl_FragColor=vec4('+f+',1.);}',depthTest:false,depthWrite:false})),
    cible=(f,n)=>new T.WebGLCubeRenderTarget(n,{format:f,colorSpace:T.NoColorSpace,depthBuffer:false,generateMipmaps:false,magFilter:T.LinearFilter,minFilter:tactile?T.LinearFilter:T.LinearMipmapLinearFilter});
  return{neuf:n=>[cible(T.RedFormat,n),cible(T.RGFormat,n>>1)],face(C,im,i){if(cote!=im.width){t.dispose();cote=im.width}t.image=im;t.needsUpdate=true;const o=R.getRenderTarget();
    C.forEach((r,k)=>{r.texture.generateMipmaps=!tactile&&i==5;q.material=M[k];R.setRenderTarget(r,i);R.render(s,oeil)});R.setRenderTarget(o)},fin(){t.dispose();cote=0}}})();
async function cube(b){const v=new DataView(b),F=[],D=[];let o=0,C=null;while(o+8<=b.byteLength&&v.getUint32(o)==0x52494646){const n=v.getUint32(o+4,true)+8;F.push(new Blob([new Uint8Array(b,o,n)],{type:'image/webp'}));o+=n} // « RIFF », puis les octets restants
  if(F.length!=6)throw Error('vue à 360 degrés illisible');
  for(let i=0;i<6;i++){for(let j=i;j<Math.min(6,i+(tactile?2:4));j++)D[j]??=createImageBitmap(F[j],{premultiplyAlpha:'none',colorSpaceConversion:'none'});const im=await D[i];C??=RANGE.neuf(im.width);RANGE.face(C,im,i);im.close();await souffle()}
  RANGE.fin();const t=C[0].texture;t.q=C[1].texture;t.etale=o+8<=b.byteLength?v.getFloat32(o+4,true):0;t.dispose=()=>{for(const r of C)r.dispose()};return t}
function photo360(k){const f=fichier(k);let q=TR.tex.get(f);if(q){TR.tex.delete(f);TR.tex.set(f,q);return q}
  q=prend(f).then(cube);q.then(()=>{q.la=true},()=>TR.tex.delete(f));TR.tex.set(f,q);menage(f);return q}
// la carte graphique garde peu de vues : les plus anciennes lui sont rendues, celles encore à l'écran à la fin du fondu
const perimees=new Set;
function menage(f){for(const[i,q]of[...TR.tex]){if(TR.tex.size<=(tactile?2:6))break;if(i==f||[TR.k,TR.vu,TR.va?.k].some(k=>i==fichier(k)))continue;TR.tex.delete(i);q.then(t=>{perimees.add(t);menage(f)},()=>{})}
  for(const t of perimees)if(t!==TU.c.value&&t!==TU.d.value){t.dispose();perimees.delete(t)}}
// versions légères : gardées telles quelles, 1 Mo pour toute la maison, ouvertes seulement quand on en a besoin
const LEGERES=new Map,legere=k=>{const f=fichier(k,'-l');let q=LEGERES.get(f);if(!q){LEGERES.set(f,q=prend(f));q.catch(()=>LEGERES.delete(f))}return q};
// la meilleure vue que l'on puisse montrer sans attendre : la vraie si elle est là, sinon la version légère
const prete=k=>{const q=photo360(k);return q.la||!J.tours.leger?q:Promise.any([q,legere(k).then(cube).then(t=>(t.leger=1,t))])};
const BAS=-.14,penche=q=>q.v.length>2?Math.atan2(q.v[2]-1.62,Math.hypot(q.v[0]-q.p[0],q.v[1]-q.p[1])):BAS; // regard à l'arrivée : un peu sous l'horizon, ou vers la hauteur choisie (3e nombre de « vers », core/data/tours.json) ; à l'horizontale, on verrait surtout du plafond
const premier=z=>{const L=Object.keys(TOUR).filter(k=>TOUR[k].z==z);return L.find(k=>TOUR[k].d)||L[0]},VENU=TOUR[location.hash.slice(1)]?location.hash.slice(1):'',DEBUT=VENU||premier('A'),MAQ=location.hash=='#maquette',chargement=$('load');
// la tête suit la souris ou le doigt : l'image reste sous le pointeur, un peu plus rapide au doigt, où l'écran montre peu à la fois
const ecart=a=>Math.atan2(Math.sin(a),Math.cos(a)),regarde=(dx,dy)=>{const k=2*Math.tan(cam.fov*Math.PI/360)/innerHeight*(tactile?1.4:1);E.lacet+=dx*k;E.tangage=Math.max(-1.35,Math.min(1.35,E.tangage+dy*k));if(TR.va)TR.va.main=true};
// élan : au lâcher, le mouvement des 80 dernières millisecondes continue et ralentit ; le premier contact l'arrête
const elan={L:[],f:null,x:0,y:0},note=(e,dx,dy)=>elan.L.push([e.timeStamp,dx,dy]);
function lance(e,f){const L=elan.L.filter(m=>e.timeStamp-m[0]<80);elan.L=[];if(calme||L.length<2)return;const d=Math.max(20,e.timeStamp-L[0][0])/1000,v=k=>Math.max(-2600,Math.min(2600,L.reduce((s,m)=>s+m[k],0)/d));elan.x=v(1);elan.y=v(2);if(Math.hypot(elan.x,elan.y)>70)elan.f=f}
// regard conduit vers une direction (ouverture, chevron, clavier) ; le premier geste l'arrête
let conduit=null;function conduis(l,g,T){if(calme){E.lacet=l;E.tangage=g}else conduit={l:E.lacet,dl:l-E.lacet,g:E.tangage,dg:g-E.tangage,t:0,T}}
const arrete=()=>{conduit=elan.f=null;elan.L=[]};
function tete(dt){const c=conduit;if(c){c.t=Math.min(1,c.t+dt/c.T);const u=c.t*c.t*(3-2*c.t);E.lacet=c.l+c.dl*u;E.tangage=c.g+c.dg*u;if(c.t==1)conduit=null}
  if(elan.f){elan.f(elan.x*dt,elan.y*dt);const k=Math.exp(-dt/.3);elan.x*=k;elan.y*=k;if(Math.hypot(elan.x,elan.y)<8)elan.f=null}}
const texs={}; // noms de fichiers dans maison.json (images)
function tex(n,ext='webp',srgb=true){if(!texs[n]){texs[n]=(async()=>{const b=new Blob([await octets(J.images[n])],{type:ext=='jpg'?'image/jpeg':'image/webp'}),o={premultiplyAlpha:'none',colorSpaceConversion:'none'};
  let im,flip=false;try{im=await createImageBitmap(b,{...o,imageOrientation:'flipY'})}catch{im=new Image;im.src=URL.createObjectURL(b);await im.decode();flip=true}
  if(tactile&&im.close&&im.width>=1024&&!/^[LP][A-Z]$|^ciel|arbres/.test(n)){const p=await createImageBitmap(im,{...o,resizeWidth:im.width>>1,resizeHeight:im.height>>1,resizeQuality:'high'});im.close();im=p} // mémoire des téléphones
  const t=new T.Texture(im);t.flipY=flip;t.wrapS=t.wrapT=n.includes('arbres')?T.ClampToEdgeWrapping:T.RepeatWrapping;t.colorSpace=srgb?T.SRGBColorSpace:T.NoColorSpace;t.anisotropy=aniso;t.needsUpdate=true;return t})();texs[n].catch(()=>delete texs[n])}return texs[n]}
const envoie=t=>{R.initTexture(t);t.image.close?.()}; // une fois sur la carte graphique, l'image décodée ne sert plus : 240 Mio rendus sur un ordinateur
const TX={},L={}; // images des matières et cartes de lumière déjà là

// ---------- matières et maillages ----------
const MATS={},tous={int:[],ext:[]};
function matiere(n,z,vtx){const dehors=z=='X'||z=='N',k=n+(vtx?'|v'+(dehors?'X':''):'|'+z);if(MATS[k])return MATS[k];const d=J.mats[n];let m;
  if(n=='cap')m=new T.MeshBasicMaterial({color:0x3a3632,toneMapped:false});
  else if(d.kind=='decoupe'){m=new T.MeshBasicMaterial({map:TX[d.map],transparent:true,depthWrite:false,side:T.DoubleSide}); // arbres isolés : images déjà éclairées, sur la même échelle que le panorama
    m.onBeforeCompile=s=>{Object.assign(s.uniforms,EXPO,{ciel:dome.material.uniforms.g,dehors:DEHORS_});s.fragmentShader='uniform vec3 ciel;\n'+s.fragmentShader.replace('#include <map_fragment>','#include <map_fragment>\ndiffuseColor.rgb*=ciel;')};m.customProgramCacheKey=()=>'arbres'}
  else if(d.emit){m=new T.MeshBasicMaterial({color:new T.Color(...d.col).multiplyScalar(d.emit*.8)});const globe=n=='opale'; // globe de verre opale : bord plus sombre et plus chaud, comme dans les photos
    m.onBeforeCompile=s=>{Object.assign(s.uniforms,EXPO,{dehors:DEDANS});if(!globe)return;s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 nV,pV;').replace('#include <project_vertex>','#include <project_vertex>\nnV=normalMatrix*normal;pV=mvPosition.xyz;');
      s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 nV,pV;').replace('#include <opaque_fragment>','outgoingLight*=mix(vec3(1.),vec3(.40,.33,.23),pow(1.-abs(dot(normalize(nV),normalize(pV))),1.8));\n#include <opaque_fragment>')};m.customProgramCacheKey=()=>globe?'opale':'lampe'}
  else{m=new T.MeshStandardMaterial({color:new T.Color(...d.col).multiplyScalar(J.accord?.matieres?.[n]??1),roughness:d.rough,metalness:d.metal,map:d.map?TX[d.map]:null,normalMap:d.nmap?TX[d.nmap]:null});
    if(d.nmap){const s=(d.ns??1);m.normalScale.set(s,s)}
    if(d.kind=='voile'||FEUILLES.test(n))m.side=T.DoubleSide;
    if(!vtx){m.lightMap=L[z];m.lightMapIntensity=(dehors?PLAGE.ext:PLAGE.int)*Math.PI}
    patch(m,vtx?1:0,dehors,n,z[0]=='M'&&ETOFFES.test(n)?L['R'+z[1]]:null);const M=tous[dehors?'ext':'int'];m.envMap=M[0]?.envMap||neutre;M.push(m)} // un étage monté plus tard prend les reflets en cours
  m.name=n;return MATS[k]=m} // le nom sert à pipeline/accord.py, qui compare la 3D aux photos matière par matière
const Z={},lots=[];for(const z of 'GABCXN'){Z[z]=new T.Group;S.add(Z[z])}
const DY={};
for(const[k,d]of Object.entries(J.dyns)){const g=new T.Group;Z[d.z].add(g);DY[k]={...d,g,cible:d.o?1:0,t:d.o?1:0,gl:d.gl&&V3(...d.gl),p:V3(...d.p)};g.userData.porte=k;pose(DY[k])}
function pose(d){const u=d.t*d.t*(3-2*d.t);d.g.position.copy(d.p);if(d.gl)d.g.position.addScaledVector(d.gl,u);else d.g.rotation.y=T.MathUtils.degToRad(d.a)*u}
// <lecture des maillages> inverse de pipeline/maillage.py, un lot à la fois ; tests/test_maillage.py essaie ces lignes telles quelles
function*lisLots(B,fiches,[pp,pu]){let p=0;const col=(T,i,pas,n,f)=>{for(let k=0,v=0,a=p,b=p+n,c=b+n;k<n;k++,i+=pas){const d=B[a+k]|B[b+k]<<8|B[c+k]<<16;v+=d&1?-(d+1>>1):d>>1;T[i]=v*f}p+=3*n},oct=(T,i,n)=>{for(let k=0,v=0;k<n;k++,i+=4)T[i]=v=v+B[p+k]&255;p+=n};
  for(const q of fiches){const n=q.n,c=q.c,r={P:new Float32Array(n*3),N:new Int8Array(n*4)};for(let k=0;k<3;k++)col(r.P,k,3,n,1/pp);for(let k=0;k<3;k++)oct(r.N,k,n);
    if(q.u){r.U=new Float32Array(n*2);for(let k=0;k<2;k++)col(r.U,k,2,n,1/pu)}if(q.v){r.V=new Uint16Array(n*2);for(let k=0;k<2;k++)col(r.V,k,2,n,1)}for(const a of['l','l2'])if(q[a]){r[a]=new Uint8Array(n*4);for(let k=0;k<3;k++)oct(r[a],k,n)}
    const long=n>65535,I=r.I=new(long?Uint32Array:Uint16Array)(c);for(let k=0,h=0,a=p,b=p+c,e=b+c;k<c;k++){const d=B[a+k]|B[b+k]<<8|(long?B[e+k]<<16:0);I[k]=h-d;if(!d)h++}p+=c*(long?3:2);yield r}
  if(p!=B.length)throw Error('géométrie illisible')}
// </lecture des maillages>
// un lot devient un maillage, et l'endroit où l'accrocher quand l'étage sera prêt
function maille(p,r){const g=new T.BufferGeometry,par4=a=>new T.InterleavedBufferAttribute(new T.InterleavedBuffer(a,4),3,0,true);
  g.setAttribute('position',new T.BufferAttribute(r.P,3));g.setAttribute('normal',par4(r.N));if(r.U)g.setAttribute('uv',new T.BufferAttribute(r.U,2));if(r.V)g.setAttribute('uv1',new T.BufferAttribute(r.V,2,true));if(r.l)g.setAttribute('vl',par4(r.l));g.setIndex(new T.BufferAttribute(r.I,1));
  const nom=p.z.slice(1),d=DY[nom],zone=p.z[0]=='A'?nom:d?d.z:nom[0],me=new T.Mesh(g,matiere(p.m,p.z[0]=='D'&&r.V?'M'+zone:zone,!!r.l));me.matrixAutoUpdate=!!d;me.userData={g:p.z[0]=='D'&&nom.length==2&&nom[1]=='T'?'plaf':p.g,q:p.q||''};me.castShadow=me.userData.g!='cap';me.receiveShadow=true;
  if(r.l2)(d.vl??=[]).push({at:g.attributes.vl.data,a:r.l,b:r.l2});return[me,d?d.g:Z[zone]]}

// ---------- la maison se monte derrière les photos, étage par étage ----------
// VUS : ce que l'on voit d'un étage, donc ce qu'il faut avoir monté pour y marcher : lui-même et le dehors, les combles depuis le 2e et l'inverse ; tout, depuis dehors ou en vue éclatée
// sur un téléphone, page fermée net la dernière fois (aucun « pagehide ») : sans doute faute de mémoire. On repart alors avec les photos seules
const TUEE=tactile&&(()=>{try{const s=sessionStorage,t=s.getItem('ouverte');s.setItem('ouverte',1);addEventListener('pagehide',()=>s.removeItem('ouverte'));return!!t}catch{return false}})();
const ECO=TUEE||!!navigator.connection?.saveData; // données réduites : la maison ne se charge que si on la demande (charge)
const VUS=z=>({X:'XABCG',E:'XABCG',B:'BCX',C:'CBX'}[z]||z+'X'),MONTES=new Set,ETAGE_PRET=[],pret3d=(z=zoneDe())=>[...VUS(z)].every(k=>MONTES.has(k)); // ETAGE_PRET : fonctions appelées à chaque étage monté
const cartesDe=z=>['L'+z,'M'+z,...tactile?[]:['R'+z]].filter(n=>J.images[n]), // lumière d'un étage : ses faces planes, puis ses grands meubles (pipeline/meubles.py), et le relief de leurs étoffes
  matieresDe=z=>[...new Set(J.geo[z].parts.flatMap(p=>[J.mats[p.m].map,J.mats[p.m].nmap]).filter(Boolean))],FICHIERS={},RECEPTION={},A_MONTER=[],ATTENTES={};
for(const z in J.geo){FICHIERS[z]=[[J.geo[z].f,J.geo[z].t],...[...cartesDe(z),...matieresDe(z),...z=='X'?['ciel']:[]].map(n=>[J.images[n],J.tailles[n]])];const a=ATTENTES[z]={};a.p=new Promise(r=>a.ok=r)}
// part déjà arrivée de ce qu'il faut pour marcher à cet étage, de 0 à 1
const avance3d=(z=zoneDe())=>{if(pret3d(z))return 1;let a=0,b=0;for(const k of VUS(z))for(const[u,t]of FICHIERS[k]){b+=t;a+=MONTES.has(k)?t:.95*Math.min(t,RECU[u]||0)}return a/b};
const floue=()=>{const k=TR.va?.k||TR.k,q=k&&TR.tex.get(fichier(k));return q&&!q.la}; // la vue où l'on se tient n'est pas encore nette : elle passe avant la maison, qui prendrait sinon presque toute la connexion
const reception=z=>RECEPTION[z]??=(async()=>{let g;const file=[()=>octets(J.geo[z].f).then(b=>g=b),...cartesDe(z).map(n=>()=>tex(n,'webp',n[0]!='R').then(t=>{t.channel=1;t.wrapS=t.wrapT=T.ClampToEdgeWrapping;t.anisotropy=1;t.generateMipmaps=true;L[n[0]=='L'?z:n]=t})),
    ...matieresDe(z).map(n=>()=>tex(n,'webp',!n.endsWith('_n')).then(t=>{TX[n]=t})),...z=='X'?[()=>tex('ciel','jpg').then(t=>{cieux[0]??=lointain(t)})]:[]];
  await Promise.all(Array.from({length:8},async()=>{while(file.length){while(floue())await souffle(150);await file.shift()?.()}}));return g})().catch(e=>{delete RECEPTION[z];throw e});
async function monte(z){const g=J.geo[z],B=new Uint8Array(await new Response(new Blob([await reception(z)]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer()),M=[],G=new T.Group,premier=!MONTES.size;let t=performance.now(),i=0;
  for(const r of lisLots(B,g.parts,J.pas)){M.push(maille(g.parts[i++],r));if(performance.now()-t>12){await souffle();t=performance.now()}} // par petits morceaux : on tourne la tête dans la photo pendant ce temps
  for(const n of matieresDe(z))if(!TX[n].la){envoie(TX[n]);TX[n].la=true;await souffle()}
  if(z=='X'){envoie(cieux[0]);if(!neige)dome.material.uniforms.t.value=cielEnv.material.uniforms.t.value=cieux[0]}
  for(const r of LP)if(r.z==z)r.a=lit(L[z],r.x,r.y,r.w,r.h);envoie(L[z]);await souffle();for(const n of cartesDe(z).slice(1)){envoie(L[n]);await souffle()} // autour des portes, la lumière de départ reste sous la main ; le reste de la carte n'est plus que sur la carte graphique
  // programmes graphiques, demandés d'un coup, vers l'écran puis vers une texture (reflets, miroirs) : le navigateur les compile en parallèle, la page reste vivante
  for(const[m]of M)G.add(m);const rt=new T.WebGLRenderTarget(1,1),P=R.info.programs,A=[G,...premier?[S]:[]],Q=new Map;if(!R.extensions.has('KHR_parallel_shader_compile'))for(const o of A)o.traverse(m=>{if(m.isMesh&&!Q.has(m.material))Q.set(m.material,m)}); // Firefox ne compile pas en parallèle : un programme à la fois, et la page souffle entre deux
  for(const c of[null,rt])for(const o of Q.size?Q.values():A){const n=P.length;R.setRenderTarget(c);R.compile(o,cam,S);R.setRenderTarget(null);if(Q.size&&P.length>n){for(const p of P.slice(n))p.getUniforms();await souffle()}}rt.dispose();while(P.some(p=>!p.isReady()))await souffle(40);
  for(const[m,p]of M){p.add(m);lots.push(m);if(/^v\d/.test(m.userData.q)){m.geometry.computeBoundingBox();(voisins[m.userData.q]??=new T.Box3).union(m.geometry.boundingBox)}}
  MONTES.add(z);etat();ombres(0,1);if(MONTES.size>4&&!A_MONTER.length)for(const k in COTES)oublie(k); // la maison est entière : les reflets du dehors sont repris
  if(pret3d()){rafraichit();R.render(S,cam);frais=3} // dessinée une fois derrière la photo, la vue 3D sera prête au premier pas
  if(z=='X')setTimeout(herbe,1500)}
// un étage demandé passe devant les autres ; la promesse est tenue quand on peut y marcher
let chantier=false;function charge(z=zoneDe()){const L=[...VUS(z)].filter(k=>!MONTES.has(k));for(const k of L)if(!A_MONTER.includes(k)&&chantier!=k)A_MONTER.push(k);A_MONTER.sort((a,b)=>L.includes(b)-L.includes(a));travaille();return Promise.all(L.map(k=>ATTENTES[k].p))}
async function travaille(){if(chantier)return;while(A_MONTER.length){const z=chantier=A_MONTER.shift();reception(z).then(()=>A_MONTER[0]&&reception(A_MONTER[0]).catch(()=>{}),()=>{}); // les fichiers de l'étage suivant arrivent pendant que celui-ci s'installe
    try{await monte(z);ATTENTES[z].ok(z);for(const f of ETAGE_PRET)f(z)}catch(e){console.warn(e);if(!TR.on)echec(e);if(document.querySelector('.part'))dit('La maison en 3D n’arrive pas : vérifiez la connexion. Les vues à 360° restent là, nouvel essai dans un instant',8000);A_MONTER.push(z);chantier=true;await souffle(8000)}}chantier=false} // réseau perdu : on réessaie, les photos restent
// ce que l'on peut toucher : les objets visibles seulement, sans le ciel ni l'herbe
const visibles=()=>{const L=[];S.traverseVisible(o=>{if(o.isMesh&&o!==dome&&o!==cielEnv&&o.parent!==PRE&&o.layers.test(ray.layers))L.push(o)});return L};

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
function eclaire(K){const part=k=>{const d=DY[k],u=d.t*d.t*(3-2*d.t);return d.o?1-u:u},R_=LP.filter(r=>K.includes(r.k)&&MONTES.has(r.z)&&abords(r.z).image);
  R_.forEach((r,i)=>{const n=r.w*r.h*4,t=r.t??=new T.DataTexture(new Uint8Array(n),r.w,r.h),o=t.image.data,V=[r,...r.v].filter(q=>part(q.k)>0);
    for(const q of[r,...V]){q.b??=lit(ABORDS[q.z],q.px,q.py,q.w,q.h)}
    const nu=!V.length?r.a:V.length==1&&V[0]==r&&part(r.k)==1?r.b:null;
    if(nu)o.set(nu);
    else{const s=r.s??=new Float32Array(n);for(let q=0;q<n;q++)s[q]=LIN[r.a[q]];
      for(const v of V){const f=part(v.k),x0=Math.max(r.x,v.x),x1=Math.min(r.x+r.w,v.x+v.w),y1=Math.min(r.y+r.h,v.y+v.h);
        for(let y=Math.max(r.y,v.y);y<y1;y++)for(let p=((y-r.y)*r.w+x0-r.x)*4,q=((y-v.y)*v.w+x0-v.x)*4,e=q+(x1-x0)*4;q<e;)s[p++]+=f*(LIN[v.b[q]]-LIN[v.a[q++]])}
      for(let q=0;q<n;q++)o[q]=COD[Math.sqrt(Math.min(1,Math.max(0,s[q])))*4096|0]}
    const c=L[r.z],f=c.flipY,der=!R_.some((q,j)=>j>i&&q.z==r.z);c.flipY=false;c.generateMipmaps=der;R.copyTextureToTexture(t,c,null,new T.Vector2(r.x,r.y));c.flipY=f;c.generateMipmaps=true}); // réductions refaites une seule fois par carte
  if(K.every(k=>DY[k].t==DY[k].cible))for(const r of R_)for(const q of[r,...r.v])q.b=q.s=q.t=null; // refaites au prochain mouvement
  for(const k of K){const f=part(k);for(const v of DY[k].vl||[]){if(!f)v.at.array=v.a;else{v.o??=new Uint8Array(v.a.length);for(let i=0;i<v.o.length;i++)v.o[i]=v.a[i]+(v.b[i]-v.a[i])*f+.5;v.at.array=v.o}v.at.needsUpdate=true}}}
// herbe en relief autour de la maison : touffes semées par pipeline/herbe.py, brins dressés après le premier affichage, comme dans les images calculées. Écran tactile : l'image seule
const PRE=new T.Group;Z.X.add(PRE);
async function herbe(){const q=J.herbe;if(!q||tactile||PRE.children.length)return;const B=await new Response(new Blob([await octets(q.f)]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer(),p=new Float32Array(B,0,q.n*3),b=new Uint8Array(B,q.n*12),n=14;let t0=performance.now();let g=1798,i=0;
  const h=()=>{g=g+0x6D2B79F5|0;let t=Math.imul(g^g>>>15,1|g);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296},TON=[[0,.059,.099,.026],[.55,.086,.14,.033],[.86,.149,.2,.051],[1,.3,.245,.12]]; // d'un vert sombre à la paille
  const m=new T.MeshStandardMaterial({vertexColors:true,roughness:.8,side:T.DoubleSide});patch(m,1,true,'brins');const avant=m.onBeforeCompile;
  m.onBeforeCompile=s=>{avant(s);s.fragmentShader=s.fragmentShader.replace('normal *= faceDirection;','')}; // un brin est éclairé de la même façon des deux côtés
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
    const me=new T.Mesh(G,m);me.userData={g:'',q:loin?'v':''};me.receiveShadow=true;lots.push(me);PRE.add(me);if(performance.now()-t0>12){await souffle();t0=performance.now()}}
  etat()}
// maisons voisines : dans la maquette, celle qui passe devant la caméra s'efface
const voisins={};let ecartes='';
// vitres et miroirs
// vitrage : il laisse passer ce qu'il y a derrière et n'ajoute que son reflet (double vitrage, quatre faces), plus fort de biais
const RV={...prises(),...EXPO,dehors:DEHORS_}; // le reflet d'une fenêtre s'expose avec le dehors que l'on voit au travers, comme dans les images (filtre)
// fenêtre : double vitrage, quatre faces ; paroi de douche, écran de machine : deux faces, et leur reflet s'expose avec la pièce
const verre=(faces,dehors,roughness)=>{const franc=dehors===DEDANS,flou=franc&&roughness>.2,m=new T.MeshStandardMaterial({color:0,roughness,metalness:0,transparent:true,depthWrite:false,side:T.DoubleSide,blending:T.CustomBlending,blendDst:T.OneMinusSrcAlphaFactor});m.onBeforeCompile=s=>compose(s,{dehors,faces:{value:faces}},franc,flou);m.customProgramCacheKey=()=>'verre'+franc+flou;return m},
 miroirs=[],
 // verre dépoli : clarté mesurée de chaque côté (sortie.py, vitre_depolie), en 5 x 3 points, pour que la lueur du ciel y descende comme dans la photo ; une seule valeur dans les anciens fichiers.
 // Celui des grandes portes, au soleil, s'expose de dedans avec le dehors, comme dans les images (filtre)
 lueur=v=>{const g=v[0].length?v:[v],n=g.length>1?3:1,t=new T.DataTexture(Uint16Array.from(g.flatMap(c=>[...c,1]),T.DataUtils.toHalfFloat),n,g.length/n,T.RGBAFormat,T.HalfFloatType);t.minFilter=t.magFilter=T.LinearFilter;t.needsUpdate=true;return{value:t}},
 depoli=([a,b,s])=>{const m=new T.MeshBasicMaterial({side:T.DoubleSide}),u={...EXPO,devant:lueur(a),derriere:lueur(b),dehors:s?{value:.45}:DEDANS};m.customProgramCacheKey=()=>'depoli';m.onBeforeCompile=q=>{Object.assign(q.uniforms,u);
  q.vertexShader=q.vertexShader.replace('#include <common>','#include <common>\nattribute vec2 coin;varying vec2 ou;').replace('#include <begin_vertex>','#include <begin_vertex>\nou=coin;');
  q.fragmentShader=q.fragmentShader.replace('#include <common>','#include <common>\nuniform sampler2D devant,derriere;varying vec2 ou;').replace('#include <opaque_fragment>','gl_FragColor=vec4(gl_FrontFacing?texture2D(devant,ou).rgb:texture2D(derriere,ou).rgb,1.);')};return m};
// part renvoyée par une vitre ; à l'écran, les couleurs que l'on mêle sont déjà développées : la même retenue y pèse moins, et un reflet se voit moins sur un fond clair.
// MELE, pour les vitres de l'intérieur : un reflet clair assombrit moins ce qu'il recouvre, sans quoi une paroi de douche vue de biais, presque un miroir, devient grise ;
// et un reflet faible ajoute moins qu'il ne semble : additionnées avant d'être développées, les deux lumières donnent une pierre à peine plus claire derrière la vitre que sans elle
const PART=`float part(vec3 n,vec3 v,float faces){return 1.-pow(1.-(.04+.96*pow(1.-abs(dot(n,v)),5.)),faces);}
#ifdef TONE_MAPPING
#define VOILE(f) (1.-pow(1.-f,.45))
#define MELE {gl_FragColor.rgb*=min(1.,.5+1.6*fr);gl_FragColor.a*=1.-dot(gl_FragColor.rgb,vec3(.3,.59,.11));}
#else
#define VOILE(f) f
#define MELE
#endif
`;
function compose(s,u,franc,flou,tain){Object.assign(s.uniforms,RV,u);s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 vWP;').replace('#include <project_vertex>','#include <project_vertex>\nvWP=(modelMatrix*vec4(transformed,1.)).xyz;');
  s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 vWP;uniform float faces;\n'+PART).replace('#include <envmap_physical_pars_fragment>',PRISE)
    .replace('#include <lights_fragment_maps>',SC.lights_fragment_maps.replace(EPROUVE,'radiance+=reflet(inverseTransformDirection(reflect(-geometryViewDir,geometryNormal),viewMatrix),material.roughness,true);'))
    .replace('#include <opaque_fragment>',`float fr=${flou?'clamp(part(normal,normalize(vViewPosition),faces)-.08,0.,.35)':'part(normal,normalize(vViewPosition),faces)'};gl_FragColor=vec4(radiance*fr,VOILE(fr));`);if(tain)s.fragmentShader=s.fragmentShader.replace('gl_FragColor=vec4(radiance*fr,VOILE(fr));','gl_FragColor=vec4(radiance*.9,1.);');if(franc)s.fragmentShader=s.fragmentShader.replace('#include <dithering_fragment>',`#include <dithering_fragment>\n${flou?'gl_FragColor.rgb=min(gl_FragColor.rgb,.55);':''}MELE`)}
const vitre=verre(4,DEHORS_,.02),paroi=verre(2,DEDANS,tactile?.25:.02),verreFlou=tactile?paroi:verre(2,DEDANS,.25);tous.vitres=[vitre,paroi,verreFlou];
// miroir vu dans le reflet d'une vitre ou d'un autre miroir : la prise de la pièce, un peu floue, y tient lieu de ce qu'il montrerait
const tain=new T.MeshStandardMaterial({color:0,roughness:.15,metalness:0}),tains=[];tain.onBeforeCompile=s=>compose(s,{dehors:DEDANS,faces:{value:1}},false,false,true);tain.customProgramCacheKey=()=>'tain';tous.vitres.push(tain);
// un miroir renvoie 9/10 de la lumière, comme dans les images ; celui de three.js, prévu pour des couleurs d'écran, éclaircissait tout et écrasait les fenêtres
const TAIN={...Reflector.ReflectorShader,fragmentShader:Reflector.ReflectorShader.fragmentShader.replace('blendOverlay( base.rgb, color )','base.rgb*color')};if(!TAIN.fragmentShader.includes('base.rgb*color'))console.error('miroir de three.js modifié : retouche sans effet');
// paroi de douche : son vrai reflet, comme un miroir ; la prise du milieu de la pièce y mettrait des vasques fantômes. Une face de chaque côté, dessinée seulement en vue ; au téléphone, la prise, floutée
const GLACE={...Reflector.ReflectorShader,vertexShader:Reflector.ReflectorShader.vertexShader.replace('varying vec4 vUv;','varying vec4 vUv;varying vec3 vN,vV;').replace('vUv =','vN=normalMatrix*normal;vV=-(modelViewMatrix*vec4(position,1.)).xyz;vUv ='),
 fragmentShader:Reflector.ReflectorShader.fragmentShader.replace('varying vec4 vUv;','varying vec4 vUv;varying vec3 vN,vV;\n'+PART).replace('gl_FragColor = vec4( blendOverlay( base.rgb, color ), 1.0 );','float fr=part(normalize(vN),normalize(vV),2.);gl_FragColor=vec4(base.rgb*fr,VOILE(fr));').replace('#include <colorspace_fragment>','#include <colorspace_fragment>\nMELE')};
if(!GLACE.fragmentShader.includes('VOILE(fr)')||!GLACE.fragmentShader.includes('\nMELE')||!GLACE.vertexShader.includes('vN=normalMatrix'))console.error('miroir de three.js modifié : parois sans reflet');
// pièces sans fenêtre : dans leurs miroirs, le dehors n'est pas dessiné. Bien plus lumineux que la pièce, il percerait en points blancs par des fentes d'un pixel entre deux cloisons
const CLOSES=new Set(['n1-salle-eau','n1-wc','n2-wc','combles-salle-eau']),MUR=new T.Color().setRGB(.05,.035,.022);
function plan(P,z,shader,cote){const w=P[0].distanceTo(P[1]),h=P[1].distanceTo(P[2]),r=new Reflector(new T.PlaneGeometry(w,h),{textureWidth:cote,textureHeight:cote,color:0xf3f6f4,shader,clipBias:shader==GLACE?0:.002,multisample:4});
  Object.assign(r.getRenderTarget().texture,{generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter}); // vu de loin ou de biais, sans pointillés
  r.position.copy(P[0]).add(P[2]).multiplyScalar(.5);const n=V3().crossVectors(P[1].clone().sub(P[0]),P[3].clone().sub(P[0])).normalize();r.up.copy(P[3]).sub(P[0]).normalize();r.lookAt(r.position.clone().add(n));Z[z].add(r);miroirs.push(r);r.userData.n=n;
  const pts=[];for(const u of[.5,.06,.35,.65,.94])for(const v of[.5,.06,.94])pts.push(P[0].clone().lerp(P[1],u).addScaledVector(P[3].clone().sub(P[0]),v).addScaledVector(n,.04));r.userData.pts=pts;
  const q=r.position.clone().addScaledVector(n,.25);r.userData.clos=J.rooms.some((a,i)=>CLOSES.has(J.ids[i])&&a[0]==z&&q.x>=a[2]&&q.x<=a[4]&&-q.z>=a[3]&&-q.z<=a[5]);return r}
const couvert=(z,p)=>J.rooms.some(r=>r[0]==z&&!r[6]&&p.x>=r[2]&&p.x<=r[4]&&-p.z>=r[3]&&-p.z<=r[5]); // l'endroit est-il dans une pièce de cet étage ?
for(const s of J.special){const P=s.P.map(p=>V3(...p));
  if(s.k=='mirror'){const r=plan(P,s.z,TAIN,tactile?512:768),t=r.userData.tain=new T.Mesh(r.geometry,tain);t.position.copy(r.position);t.quaternion.copy(r.quaternion);t.visible=false;Z[s.z].add(t);tains.push(t);continue}
  const c=P[0].clone().add(P[2]).multiplyScalar(.5),n=V3().crossVectors(P[1].clone().sub(P[0]),P[3].clone().sub(P[0])).normalize().multiplyScalar(.25),interieur=!s.f&&couvert(s.z,c.clone().add(n))&&couvert(s.z,c.clone().sub(n));
  // porte de douche : son reflet la suit quand elle tourne ; hors de vue, dans une photo et au téléphone, la prise floutée le remplace. De face elle ne montre
  // rien, les arêtes de la pièce y feraient des rectangles pâles ; de biais elle est retenue, elle ferait un voile blanc.
  // Fermée, elle ne cache pas ce qui est derrière (enVue)
  const o=s.d?DY[s.d]:null,claire=o&&interieur;if(claire){o.claire=[];o.plans=[]}
  if(interieur&&!tactile&&P[0].distanceTo(P[1])*P[1].distanceTo(P[2])>.6){for(const Q of[P,[P[1],P[0],P[3],P[2]]]){const r=plan(Q,s.z,GLACE,512);Object.assign(r.material,{transparent:true,depthWrite:false,blending:T.CustomBlending,blendDst:T.OneMinusSrcAlphaFactor});r.renderOrder=5;r.userData.vitre=1;if(o){o.g.add(r);r.position.sub(o.p);const u=r.userData;Object.assign(u,{vantail:o,t:0,n0:u.n,p0:u.pts.map(p=>p.clone().sub(o.p))});o.plans.push(r)}}if(!o)continue}
  const g=new T.BufferGeometry;const q=P.map(p=>o?p.clone().sub(o.p):p);
  g.setAttribute('position',new T.Float32BufferAttribute(q.flatMap(p=>[p.x,p.y,p.z]),3));if(s.f)g.setAttribute('coin',new T.Float32BufferAttribute([0,0,0,1,1,1,1,0],2));g.setIndex([0,1,2,0,2,3]);g.computeVertexNormals();
  const me=new T.Mesh(g,s.f?depoli(s.f):claire?verreFlou:interieur?paroi:vitre);me.renderOrder=5;me.userData.vitre=1;if(claire)o.claire.push(me);me.castShadow=!!s.f; // le verre dépoli arrête le soleil : pas de tache nette derrière lui, sa lueur est dans la lumière précalculée
  me.onBeforeRender=()=>{me.material.blendSrc=R.getRenderTarget()?T.OneFactor:T.OneMinusDstColorFactor}; // à l'écran, un reflet se voit moins sur un fond clair
  (o?o.g:Z[s.z]).add(me)}
const claires=Object.keys(DY).filter(k=>DY[k].claire);
// lampes des images calculées : invisibles dans la pièce, elles brillent dans les miroirs et les reflets
const ronde=new T.SphereGeometry(1,16,12),plane=new T.PlaneGeometry(1,1).rotateX(Math.PI/2);
for(const[z,x,y,w,a,b,...c]of J.lampes){const m=new T.Mesh(b?plane:ronde,new T.MeshBasicMaterial({color:new T.Color(...c)}));m.position.set(x,y,w);m.scale.set(a,b?1:a,b||a);m.layers.set(1);Z[z].add(m)}
// une fenêtre vue dans un miroir garde toute sa clarté, comme sur les images : l'exposition ne se règle qu'à l'écran, où le miroir prend celle de la direction où l'on regarde
let dansReflet=false; // un miroir ou une vitre ne se dessine pas dans le reflet d'un autre : il y montrerait son image d'avant, faite pour un autre regard ; sa doublure (tain) prend sa place, et deux reflets ne coûtent pas quatre rendus
for(const r of miroirs){Object.assign(r.material.uniforms,EXPO,{dehors:DEDANS});const rend=r.onBeforeRender;r.onBeforeRender=function(...a){if(r.userData.vitre)r.material.blendSrc=R.getRenderTarget()?T.OneFactor:T.OneMinusDstColorFactor;if(dansReflet)return;
  const v=miroirs.map(m=>m.visible);for(const m of miroirs)m.visible=false;for(const t of tains)t.visible=t!==r.userData.tain;const D=r.userData.clos?[Z.X,Z.N,dome].filter(o=>o?.visible):[],f=S.background;for(const o of D)o.visible=false;if(r.userData.clos)S.background=MUR;
  dansReflet=true;rend.apply(this,a);dansReflet=false;S.background=f;for(const o of D)o.visible=true;for(const t of tains)t.visible=false;miroirs.forEach((m,i)=>m.visible=v[i])}}
// ciel et lointain : panorama calculé d'après le relief réel (pipeline/panorama.py), zénith et sol comprimés
const lointain=t=>{t.wrapT=T.ClampToEdgeWrapping;t.minFilter=T.LinearFilter;t.generateMipmaps=false;t.needsUpdate=true;return t},cieux=[],brume=new T.DataTexture(new Uint8Array([150,170,195,255]),1,1);brume.needsUpdate=true; // brume : en attendant le ciel
const LIT_CIEL='uniform sampler2D t;uniform vec3 g;varying vec3 d;void main(){vec3 n=normalize(d);float e=degrees(asin(clamp(n.y,-1.,1.))),f=e>50.?(90.-e)/400.:e>-35.?.1+(50.-e)*.82/85.:.92-(e+35.)*.08/55.;vec2 u=vec2(atan(n.z,n.x)/6.2831853+.5,1.-f);gl_FragColor=vec4(textureGrad(t,u,vec2(0.),vec2(0.)).rgb*g,1.);';
const dome=new T.Mesh(new T.SphereGeometry(320,64,40),new T.ShaderMaterial({side:T.BackSide,depthWrite:false,uniforms:{...EXPO,dehors:DEHORS_,t:{value:brume},g:{value:V3(2,2,2)}},
 vertexShader:'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:LIT_CIEL+'\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}'}));
dome.frustumCulled=false;dome.renderOrder=-9;S.add(dome);
const cielEnv=dome.clone();cielEnv.material=dome.material.clone();cielEnv.material.uniforms={t:{value:brume},g:{value:V3(2.07,2.07,2.07)}};cielEnv.material.fragmentShader=LIT_CIEL+'}';cielEnv.material.toneMapped=false;cielEnv.visible=false;S.add(cielEnv);

// ---------- soleil ----------
// même direction et même force que dans pipeline/scene.py ; deux cartes d'ombre, calculées à la demande : l'une fine autour de la maison, l'autre large
R.shadowMap.enabled=true;R.shadowMap.type=T.BasicShadowMap;
const DIRSOL=V3(Math.sin(22*Math.PI/180)*Math.cos(33*Math.PI/180),Math.sin(33*Math.PI/180),Math.cos(22*Math.PI/180)*Math.cos(33*Math.PI/180));
const soleils=[[[-1.6,-.7,-8.7],[17.2,12.9,5.2],tactile?2048:4096,.012,22],[[-34,-4,-30],[42,14,34],2048,.05,0]].map(([a,b,n,biais,force],i)=>{const l=new T.DirectionalLight(new T.Color(1,.93,.82),force),c=l.shadow.camera,m=V3(...a).add(V3(...b)).multiplyScalar(.5),B=new T.Box3;
  l.target.position.copy(m);l.position.copy(m).addScaledVector(DIRSOL,90);l.castShadow=true;l.shadow.autoUpdate=false;l.shadow.mapSize.set(n,n);l.shadow.normalBias=biais;l.shadow.bias=0;S.add(l,l.target);
  l.shadow.map=new T.WebGLRenderTarget(n,n,{minFilter:T.NearestFilter,magFilter:T.NearestFilter});const pr=l.shadow.map.depthTexture=new T.DepthTexture(n,n,T.UnsignedIntType);pr.compareFunction=T.LessEqualCompare;pr.minFilter=pr.magFilter=T.LinearFilter;commun['net'+i].value=pr;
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
  const L=[...murs,...portes.filter(q=>DY[q.door].t<.04&&!DY[q.door].claire).map(q=>q.r)].filter(s=>c.x<s[0]||c.x>s[2]||-c.z<s[1]||-c.z>s[3]);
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
const neutre=new T.DataTexture(new Uint8Array(16*COTE),1,4*COTE);neutre.mapping=T.CubeUVReflectionMapping;neutre.needsUpdate=true;for(const m of Object.values(tous).flat())m.envMap=neutre;for(const u of[RG.int,RG.ext,RV])u.env2.value=neutre;
// parties d'une pièce : la plus grande, une seconde si elle dépasse 4 m² ; les recoins rejoignent la plus proche
const loin=(a,b)=>Math.hypot(Math.max(a[0]-b[2],b[0]-a[2],0),Math.max(a[1]-b[3],b[1]-a[3],0));
function parties(s){if(!s.parts){const L=[...s.rects].sort((a,b)=>aire(b)-aire(a)),n=L[1]&&aire(L[1])>4?2:1;s.parts=L.slice(0,n).map(r=>({r,b:[...r]}));
  for(const r of L.slice(n)){const p=s.parts.reduce((a,b)=>loin(b.r,r)<loin(a.r,r)-.02?b:a);p.b=p.b.map((v,k)=>Math[k<2?'min':'max'](v,r[k]))}}return s.parts}
const COTES={dehors:V3(8.6,1.5,5.6),est:V3(12.6,4.4,-4.6),nord:V3(7,7.4,-10.4)},SOL_={dehors:0,est:2.9,nord:4.25}, // d'où sont pris les reflets du dehors, et hauteur du sol qu'ils montrent
 cote=s=>/terrasse|escalier|passage|montee/.test(s.id)?'est':/camp|nord/.test(s.id)?'nord':'dehors';
const sonde=(s,k=cote(s))=>s.ext?[capte(s,k,{r:s.grand,b:s.b})]:parties(s).map((p,i)=>capte(s,s.id+i,p));
const oublie=k=>{if(sondes[k]){sondes[k].rt.dispose();delete sondes[k]}},rafraichit=()=>applique(mode=='marche'?ici:salles.find(s=>s.z==({E:'A',X:'A'}[vue]??vue)),mode!='marche');
function capte(s,k,{r:b,b:m}){if(sondes[k]){const q=sondes[k];delete sondes[k];return sondes[k]=q} // la dernière servie passe en queue de liste
  const h=J.zh[s.z],cage=s.id=='n2-cage-escalier',top={G:2.65,A:5.55,B:8.47,C:J.toit[0]}[cage?'C':s.z],p=s.ext?COTES[k]:V3((b[0]+b[2])/2,h+(cage?3.1:1.25),-(b[1]+b[3])/2); // la cage d'escalier monte jusqu'au toit : prise au-dessus des marches
  const rt=new T.WebGLCubeRenderTarget(COTE,{type:T.HalfFloatType,generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter}),cc=new T.CubeCamera(.05,400,rt);cc.layers.enable(1);cc.position.copy(p);S.add(cc);cc.updateMatrixWorld(true);
  const tm=R.toneMapping,vis={},fa=fade.value,dv=dome.visible;for(const z in Z){vis[z]=[Z[z].visible,Z[z].position.y];Z[z].position.y=0}
  const lv=lots.map(m=>m.visible),cv=[coupe.value,plat.value];for(const m of lots)m.visible=m.userData.g!='cap';for(const k in calques)calques[k].visible=false;
  R.toneMapping=T.NoToneMapping;fade.value=coupe.value=plat.value=RG.ext.coupe.value=0;montre(s.ext?'X':s.z);for(const m of miroirs)m.visible=false;dome.visible=false;cielEnv.visible=true;
  cc.update(R,S);const o=pm.fromCubemap(rt.texture);
  R.toneMapping=tm;fade.value=fa;[coupe.value,plat.value]=cv;lots.forEach((m,i)=>m.visible=lv[i]);for(const z in Z)[Z[z].visible,Z[z].position.y]=vis[z];for(const m of miroirs)m.visible=true;dome.visible=dv;cielEnv.visible=false;S.remove(cc);rt.dispose();
  return sondes[k]={t:o.texture,rt:o,p,a:V3(m[0],h,-m[3]),b:V3(m[2],top,-m[1]),sol:s.ext?SOL_[k]:-99}}
function reflets(jeu,[q,d],libre){for(const m of tous[jeu])m.envMap=q.t;
  const u=RG[jeu]||RV,pose=(n,q)=>{u[n+'Pos'].value.copy(q.p);u[n+'Min'].value.copy(libre?V3(-99,q.sol,-99):q.a);u[n+'Max'].value.copy(libre?V3(99,99,99):q.b)};
  pose('box',q);u.deux.value=d&&!libre?1:0;if(d){u.env2.value=d.t;pose('box2',d)}}
function applique(s,libre){frais=3;const z=s.ext?'X':s.z;if(!pret3d(z)){if(!ECO)charge(z);return} // étage pas encore monté : rien à refléter, il passe en premier
  const q=sonde(s),x=s.ext?q:sonde(salles.find(s=>s.ext),'dehors'); // dehors, les reflets sont ceux du côté de la maison où l'on se trouve
  if(tous.ext[0].envMap!==x[0].t)reflets('ext',x,true);reflets('vitres',q,libre||s.ext);if(!s.ext){reflets('int',q,libre);if(window.V&&mode=='marche')abords(s.z)}
  if(!tactile){const pris=new Set(Object.values(tous).flat().map(m=>m.envMap).concat([RG.int,RG.ext,RV].map(u=>u.env2.value)));for(const k of Object.keys(sondes).slice(0,-6))if(!pris.has(sondes[k].t))oublie(k)} // 24 Mio par prise : on garde les six dernières
  const h=J.zh[s.z],L=!NB||s.ext||libre?[]:J.solids.filter(b=>b.length==6&&b[0]<s.b[2]&&b[2]>s.b[0]&&b[1]<s.b[3]&&b[3]>s.b[1]&&b[4]<h+1.2&&b[5]>h+.2&&b[4]>h-.3).sort((a,b)=>aire(b)-aire(a)).slice(0,NB); // meubles : les mêmes boîtes que pour la marche
  commun.nb.value=L.length;L.forEach((b,i)=>{commun.bMin.value[i].set(b[0],b[4],-b[3]);commun.bMax.value[i].set(b[2],b[5],-b[1])})}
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
  PRE.visible=!neige;PRE_SOL.y=neige?1:maq?.6:PRE.children.length?.3:.4;PRE.children[0]?.material.color.setScalar(maq?1.1:.68); // entre les brins, le sol est à l'ombre ; la maquette reste claire
  dome.visible=!maq;S.background=maq?papier:null;for(const m of miroirs)m.visible=true;
  cam.near=maq?.4:.04;if(maq){prise=null;cam.fov=champ0()}else{cam.fov=E.champ;decale();for(const z in Z)Z[z].position.y=0}cam.updateProjectionMatrix()}
let tourne;
function entreMaquette(z,net){const neuve=mode!='maquette';quitte();ferme();if(neuve){voile();TR.a=TU.a.value=0}let autre=net||neuve||z!=vue;mode='maquette';vue=z;if(!dispo(theme,z))theme=K.themes[0];
  const az=theme.zones[z]?.az;autre||=az!=tourne;tourne=az;// certains thèmes montrent l'arrière de la maison
  if(autre){orb.main=false;const haut=innerWidth<innerHeight;orb.el={E:groupe[2].length>1?.40:.85,X:.46}[z]??1.12;orb.az=az??{E:-.42,X:-.30}[z]??(haut?-1.4:-.28)}
  applique(salles.find(s=>s.z==({E:'A',X:'A'}[z]??z)),true);etat();maj();adresse('maquette');recadre(autre||!orb.main);if(neuve||vue!='E')for(const k in Z)Z[k].position.y=vue=='E'?ECART[k]||0:0;
  if(neuve){orb.cc.copy(orb.c);orb.dd=orb.d;orb.oox=orb.ox;orb.ooy=orb.oy}}
// un thème qui n'existe pas à cet étage en montre un autre ; la légende le dit
let ailleurs='';function choisit(t){const avant=vue,L=[...'GABCX'].filter(z=>dispo(t,z)),z=dispo(t,vue)?vue:L[0],ou={G:'au rez-de-chaussée',A:'au 1er étage',B:'au 2e étage',C:'dans les combles',X:'dehors',E:''};
  ailleurs=z==avant?'':L.length==1?ou[z].replace(/^./,c=>c.toUpperCase())+' seulement.':`Rien ${ou[avant]} sur ce thème.`;const mot=ailleurs;avec3d(z,$('bthe'),()=>{ailleurs=mot;theme=t;entreMaquette(z);ailleurs=''})}
function vers(z,p,q,c,photo){quitte(photo);mode='marche';c=cam.aspect<1?null:c;E.x=p[0];E.y=p[1];E.z=J.zh[z]+p[2];cibleM=null;vx=vy=0;const h=hauteur(E.x,E.y,E.z+.1);if(h>-5)E.z=h;ici=salleDe()||salles.find(s=>s.z==z);if(photo)TR.sale=true;else{TR.sale=false;applique(ici)}E.oeil=Math.min(c?c.oeil:1.62,plafond()-E.z);E.champ=c?c.champ:champ0();E.bas=c?c.bas:0;
  const dx=q[0]-p[0],dy=q[1]-p[1],dz=J.zh[z]+q[2]-E.z-E.oeil;E.lacet=Math.atan2(-dx,dy);E.tangage=c?0:Math.atan2(dz,Math.hypot(dx,dy));E.dx=E.dy=0;prise=c?{...c,l:E.lacet,t:0,s:sortie()}:null;const i=J.views[z].findIndex(v=>v[1]==p);arret=i<0?null:{k:z+i,p:[E.x,E.y,E.lacet,E.tangage].map(v=>v.toFixed(4)).join()};etat();if(!photo)maj();const f=document.activeElement;if(!f||f==document.body||f.closest('[hidden]'))canvas.focus({preventScroll:true})}

// cadrage : la vue remplit la place laissée libre par les panneaux
const colonnes=()=>innerWidth>=900||innerWidth>640&&innerHeight<=480; // thèmes à gauche, légende à droite : même seuil que dans index.html
function libre(){const W=innerWidth,H=innerHeight,r=i=>$(i).hidden?null:$(i).getBoundingClientRect(),t=r('themes'),l=r('legende');
  return colonnes()?[$('listeth').hidden?14:t.right+12,64,l?l.left-12:W-14,r('bas').top-8]:[6,(l||r('ou')).bottom+6,W-6,t.top-6]}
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
const boutons=(p,L,f)=>L.map(([k,n])=>{const b=cree('button',n,p);b.onclick=()=>f(k,b);return[k,b]});
const etage=(z,b)=>{const k=premier(z);if(TR.pref&&(!neige||TR.on)&&k)tour360(k,true,b);else avec3d(z,b,()=>vers(z,...J.views[z][0].slice(1)))};
const bEtages=[...boutons($('bas'),ETAGES,(z,b)=>mode=='marche'?etage(z,b):avec3d(z,b,()=>entreMaquette(z,true))).map(b=>[...b,'']),
 ...boutons($('bas'),[DEHORS],etage).map(b=>[...b,'marche']),...boutons($('bas'),[ECLATEE,TOUT],(z,b)=>avec3d(z,b,()=>entreMaquette(z,true))).map(b=>[...b,'maquette'])];
const TRAVAUX=['circulations','souspente','reseaux','chauffage','evolution','verifier'],bThemes=[]; // thèmes rangés en deux groupes : la maison, puis ce qui sert aux travaux
for(const[n,v]of[['La maison',false],['Les travaux',true]]){cree('h2',n,$('listeth'));bThemes.push(...boutons($('listeth'),K.themes.filter(t=>TRAVAUX.includes(t.id)==v).map(t=>[t,t.nom]),choisit))}
const maj1=s=>s.replace(/^./,c=>c.toUpperCase());
function maj(){const m=mode=='marche',c=document.body.classList;c.toggle('marche',m);c.toggle('tour',TR.on);for(const[b,v]of[['btou',m&&TR.on],['bmar',m&&!TR.on],['bmaq',!m]])$(b).setAttribute('aria-pressed',v);
  for(const[z,b,quand]of bEtages){b.hidden=!!quand&&quand!=mode;b.setAttribute('aria-pressed',z==(m?zoneDe():vue))}
  $('themes').hidden=m;$('nomth').textContent=typo(theme.nom);for(const[t,b]of bThemes)b.setAttribute('aria-pressed',t==theme);
  legende();etiquettes();titres();passager()}
// où l'on est : le nom du lieu, pas celui de la pièce ; dans la maquette, l'étage en une ligne. Pendant un trajet, rien ne change avant l'arrivée
let lu='',luT=0;function titres(){if(TR.va)return;const m=mode=='marche',[e,l='']=nomEtage(m?zoneDe():vue=='E'?'A':vue).split(', ');let n,s,t='';
  if(m){n=TR.k?TOUR[TR.k].n:ici.n;s=e;t=l&&', '+l}else if(vue=='X'){n='La maison';s=TOUT[2]}else if(vue=='E'){n=groupe==GROUPES[0]?'Les niveaux':groupe[1];s={maison:ECLATEE[2],l1:'1er étage',l2:'2e étage et combles',commun:'Rez-de-chaussée'}[groupe[0]]}
  else{n=e;s=maj1(l);const b=theme.id=='amenagee'&&theme.zones[vue]?.bref;if(b)t=' · '+b}
  $('piece').textContent=typo(n);$('etage').firstChild.data=typo(s);$('etage').lastChild.textContent=typo(t);$('bou').disabled=!m;const d=n+', '+s+t;if(d!=lu){lu=d;clearTimeout(luT);luT=setTimeout(()=>{$('lu').textContent=typo(d)},400)}planEtage()} // annoncé aux lecteurs d'écran
// bouton passager, au-dessus des étages : revenir à la vue à 360 degrés quand on l'a quittée sans le demander (placard, neige, image de la galerie), ou la voir le soir, là où cette vue existe
function passager(){const b=$('act'),s=TR.on&&TR.k&&enSoir(TR.k),r=mode=='marche'&&!TR.on&&TR.pref;b.hidden=!s&&!r;TR.bas=0;neigeVisible();
  if(r){b.textContent=typo('Revenir à la vue 360°');b.onclick=()=>tour360(proche360(),null,b)}else if(s){b.textContent=TR.soir?'Revenir au jour':'Voir le soir';b.onclick=()=>moment(()=>{TR.soir=!TR.soir;neige&&=TR.soir?enDeux(TR.k):enHiver(TR.k)},b)}}
// même lieu, autre moment : de jour, le soir, sous la neige. La vue change en fondu, le regard ne bouge pas ; si elle ne vient pas, on garde celle d'avant
const revient=()=>{if(TR.on&&TR.quand)[TR.soir,neige]=TR.quand;$('bnei').setAttribute('aria-pressed',neige);passager()}; // soir et neige tels que sur la photo affichée
async function moment(f,b){const k=TR.k,n=++demande,fini=attend(b);f();let t;try{t=await prete(k)}catch{if(n==demande){revient();dit('Cette vue ne s’est pas chargée. Vérifiez la connexion, puis réessayez.')}return}finally{fini();$('bnei').setAttribute('aria-pressed',neige)}if(n!=demande||TR.k!=k)return;TU.o.value.identity();mets(t,k,1);passager();arrive(k)}
function legende(){const p=$('legende'),zs=zonesVues().filter(z=>theme.zones[z]),bref=theme.id=='amenagee'&&innerWidth<900;p.hidden=mode=='marche'||vue!='E'&&(theme.id=='amenagee'||!zs.length&&!theme.aide);if(p.hidden)return;
  p.replaceChildren();p.scrollTop=0;
  if(vue=='E'){const g=cree('div',null,p,'choix ligne');for(const q of GROUPES){const b=cree('button',q[1],g);b.setAttribute('aria-pressed',q==groupe);b.onclick=()=>{groupe=q;orb.el=q[2].length>1?.40:.85;etat();maj();recadre()}}if(bref)return}
  cree('h2',theme.id=='amenagee'?'En bref':theme.nom,p);if(ailleurs)cree('p',ailleurs,p,'seul');if(theme.aide&&(vue=='E'||!theme.zones[vue]?.texte||theme.id=='verifier'))cree('p',theme.aide,p);
  const dits=new Set;for(const z of zs){const t=theme.zones[z].texte;if(!t||dits.has(t))continue;dits.add(t);const q=cree('p',null,p);const d=t.indexOf(' : ');if(d>0&&d<32){cree('b',t.slice(0,d+3),q);q.append(typo(t.slice(d+3)))}else{if(vue=='E')cree('b',ETAGES.find(e=>e[0]==z)[1]+' : ',q);q.append(typo(t))}}
  if(theme.id=='evolution'){const g=cree('div',null,p,'choix');for(const u of theme.zones.G.usages){const b=cree('button',u.nom,g);b.setAttribute('aria-pressed',u.id==usage);b.onclick=()=>{usage=u.id;etat();maj();recadre(false)};if(u.id==usage)p.append(cree('p',u.travaux))}}
  const l=new Map;for(const z of zs)for(const[c,t]of theme.zones[z].legende)l.set(t,c);if(l.size&&!(theme.id=='evolution'&&usage=='skis')){const u=cree('ul',null,p);for(const[t,c]of l){const i=cree('li',null,u);cree('i',null,i).style.background=c;i.append(typo(t))}}
  for(const z of zs)for(const[c,t,d]of theme.zones[z].points||[]){const i=cree('div',null,p,'point');cree('i',null,i).style.background=c;cree('b',t,i);cree('p',d,i)}}

// ---------- étiquettes ----------
const ETQ=[],virgule=v=>v.toFixed(1).replace('.',','),v3=V3();let tri=0;
// va : où mène l'étiquette quand on la touche ; c'est alors un bouton, et le doigt posé dessus peut quand même faire tourner la maquette (nomSous)
function pose1(z,p,titre,detail,cls='',P=[p],va){const e=cree(va?'button':'div',titre,$('ets'),'et'+cls);if(detail)cree('small',detail,e);if(va)e.onclick=()=>va(e);ETQ.push({e,z,P,va,fixe:!!cls,k:[0,0]})}
const nomSous=(x,y)=>document.body.classList.contains('nu')?null:ETQ.find(q=>q.va&&q.la&&Math.abs(q.x-x)<q.w+3&&Math.abs(q.y-y)<Math.max(q.h,22));
// entre dans une pièce : sa vue à 360 degrés, sinon son image fixe, sinon son milieu
function entre(s,b){const x=(s.grand[0]+s.grand[2])/2,y=(s.grand[1]+s.grand[3])/2,k=point360(s,x,y),v=VUES[s.id]?.[0];if(k&&!neige)tour360(k,true,b);else if(v)vers(v.z,...v.v.slice(1));else{vers(s.z,[x,y,0],[x+Math.sin(orb.az),y+Math.cos(orb.az),1.2]);const p=sortie();if(p)[E.x,E.y]=p}} // au milieu des WC et de l'escalier, il y a un objet : on se pose à côté, sinon aucun pas ne serait possible
const RANG=[/sejour|atelier|garage|velos/,/chambre/,/salle|technique/,/entree|palier/]; // les pièces de vie et les chambres gardent leur nom quand la place manque
function etiquettes(){$('ets').replaceChildren();ETQ.length=0;tri=0;if(mode=='marche'){document.body.classList.toggle('sans',!TR.on);return}
  if(vue=='E')for(const[z,,t]of ETAGES.filter(e=>zonesVues().includes(e[0]))){const[a,b]=t.split(', ');pose1(z,V3(-.7,J.zh[z]+1.2,-3.5),a,maj1(b),'',undefined,()=>entreMaquette(z))}
  else if(theme.fantome==0){const rang=s=>{const i=RANG.findIndex(r=>r.test(s.id));return i<0?9:i};if(vue!='X')for(const s of salles.filter(s=>s.z==vue&&!s.ext).sort((a,b)=>rang(a)-rang(b)||K.aires[b.id][0]-K.aires[a.id][0])){const[a]=K.aires[s.id],P=placesNom(s);pose1(s.z,P[0],s.n,a<2?'':virgule(a)+' m²'+(s.z=='C'?' au sol':''),'',P,b=>entre(s,b))}}
  else for(const e of elements(vue)){if(e[0]=='t')pose1(vue,P3(e[1],e[2],e[3]),e[4],e[5]);else if(e[0]=='c')pose1(vue,P3((e[1]+e[4])/2,(e[2]+e[5])/2,(e[3]+e[6])/2),e[7],'',' cote')}
  if('AB'.includes(vue)){pose1(vue,P3(5,.2,J.zh[vue]+2.66),'côté rue','',' rue');ETQ.at(-1).axe=[3,7].map(x=>P3(x,.2,J.zh[vue]+2.66))}
  if(zonesVues().includes(zoneDe())){pose1(zoneDe(),P3(E.x,E.y,E.z+.1),'','',' ici');ETQ.at(-1).e.title='Vous étiez ici'}
  document.body.classList.toggle('sans',!ETQ.some(q=>!q.fixe));
  for(const q of ETQ){q.w=q.e.offsetWidth/2+2;q.h=q.e.offsetHeight/2+1}}
// où poser le nom d'une pièce : au milieu, sinon ailleurs dans la même pièce, pour ne pas le retrouver au-dessus de la voisine
function placesNom(s){const b=s.grand,l=b[2]-b[0]>b[3]-b[1],h=J.zh[s.z]+.9,p=(x,y)=>V3(x,h,-y),m=[(b[0]+b[2])/2,(b[1]+b[3])/2],R=[.5,.2,.8,.35,.65].map(t=>l?p(b[0]+(b[2]-b[0])*t,m[1]):p(m[0],b[1]+(b[3]-b[1])*t));
  for(const r of s.rects)if(r!=b&&aire(r)>.8)R.push(p((r[0]+r[2])/2,(r[1]+r[3])/2));return R}
// une étiquette reste entière à l'écran tant que son point y est ; les cotes, elles, ne quittent pas leur trait
const DECAL=[[0,-1],[0,1],[0,-2],[0,2]];
const COFFRES=[[.4,.4,9.6,6.6,.2,8.8],[2.6,.4,7.4,6.6,8.8,10.65]],derriere=q=>{if(vue!='X'||theme.id=='circulations')return false;const c=cam.position,p=q.P[0];return COFFRES.some(s=>traverse(s,c.x,-c.z,c.y,p.x,-p.z,p.y))}; // façades : une étiquette dont le point est caché par la maison ne se pose pas sur la façade d'en face ; un trajet, lui, garde le nom de son arrivée
function placeEtiquettes(t){const W=innerWidth,H=innerHeight,refait=t-tri>140||!tri,pris=[];if(refait){tri=t||1;for(const i of['ou','betq','legende','themes','bas']){const r=$(i).getBoundingClientRect();if(r.width)pris.push([(r.left+r.right)/2,(r.top+r.bottom)/2,r.width/2,r.height/2])}} // un nom ne se glisse pas sous un panneau
  cam.updateMatrixWorld();
  const ecran=(q,[i,k])=>{v3.copy(q.P[i]);v3.y+=Z[q.z].position.y;v3.project(cam);let x=(v3.x*.5+.5)*W;if(!q.fixe)x+=Math.min(Math.max(0,q.w+4-x),q.w)-Math.min(Math.max(0,x+q.w+4-W),q.w);return[x,(.5-v3.y*.5)*H+k*2.1*q.h,v3.z<1]};
  for(const q of ETQ){if(refait){const k=derriere(q)?null:(q.fixe?[[0,0]]:[...q.P.map((_,i)=>[i,0]),...DECAL.slice(0,q.P.length>1?2:4)]).find(k=>{const[x,y,devant]=ecran(q,k);return devant&&!pris.some(p=>Math.abs(p[0]-x)<p[2]+q.w&&Math.abs(p[1]-y)<p[3]+q.h)});q.e.style.opacity=k?1:0;q.la=!!k;if(q.va)q.e.tabIndex=k?0:-1;if(k){q.k=k;pris.push([...ecran(q,k).slice(0,2),q.w,q.h])}}
    const[x,y]=ecran(q,q.k);q.x=x;q.y=y;let w='';if(q.axe){const[a,b]=q.axe.map(p=>(v3.copy(p).project(cam),[v3.x*W,-v3.y*H]));w=` rotate(${Math.atan((b[1]-a[1])/(b[0]-a[0]||1e-6)).toFixed(3)}rad)`}q.e.style.transform=`translate(${x}px,${y}px) translate(-50%,-50%)`+w}}

const mini=k=>J.photos?.[k]?.replace('.webp','-p.webp'),vignette=(e,src)=>{e.loading='lazy';e.alt='';e.src=src}; // petite version d'une image calculée (web.py)
// plan de situation, déplié sous le nom du lieu : l'étage vu d'en haut, nord en haut, dessiné d'après les pièces du modèle ; le point ocre est là où l'on se tient, son éventail montre où l'on regarde
const svg=(n,a,p)=>{const e=document.createElementNS('http://www.w3.org/2000/svg',n);for(const k in a)e.setAttribute(k,a[k]);p?.append(e);return e};
let planZ='',ouIci=null;function planEtage(){const p=$('plan');if(mode!='marche')p.hidden=true;$('bou').setAttribute('aria-expanded',!p.hidden);if(p.hidden)return;const z=zoneDe();
  if(planZ!=z){planZ=z;const L=salles.filter(s=>s.z==z&&s.id!='ext-route-du-camp').flatMap(s=>s.id=='ext-route-des-launes'?[[-.2,-10.6,17,-5.2]]:s.rects),M=[[0,0,10,7.05]],B=[0,1,2,3].map(i=>Math[i<2?'min':'max'](...[...L,...(z=='X'?M:[])].map(r=>r[i]))+(i<2?-.45:.45)),U=272/(B[2]-B[0]),X=x=>(x-B[0])*U,Y=y=>(B[3]-y)*U,boite=(r,m,f)=>svg('rect',{x:X(r[0]-m),y:Y(r[3]+m),width:(r[2]-r[0]+2*m)*U,height:(r[3]-r[1]+2*m)*U,fill:f},g);
    p.replaceChildren();const g=svg('svg',{viewBox:`0 0 272 ${(B[3]-B[1])*U+(z=='X'?0:15)}`,role:'group','aria-label':'Plan de l’étage, nord en haut'},p);if(z!='X')for(const r of[...L,M[0]])boite(r,r==M[0]?0:.3,'#c4beae');for(const r of L)boite(r,0,z=='X'?'#e6e1d3':'#fffdf8');if(z=='X'){boite(M[0],0,'#c4beae');svg('text',{x:X(5),y:Y(3.4)},g).textContent='Maison'}
    ouIci=svg('g',{},g);const r=52,c=.62;svg('path',{d:`M0 0L${-r*Math.sin(c)} ${-r*Math.cos(c)}A${r} ${r} 0 0 1 ${r*Math.sin(c)} ${-r*Math.cos(c)}Z`,fill:'#a8552a',opacity:.24},ouIci);
    for(const k in TOUR)if(TOUR[k].z==z){const q=TOUR[k],n=maj1(q.n.split(', ').at(-1)),e=svg('g',{class:'lieu',role:'button',tabindex:0,'aria-label':typo('Aller : '+q.n)},g),x=X(q.p[0]),y=Y(q.p[1]);svg('circle',{cx:x,cy:y,r:21,fill:'transparent'},e);svg('circle',{cx:x,cy:y,r:4.5,fill:'#fff',stroke:'#4c5d56','stroke-width':2},e);const m=n.length*2.95+7;svg('text',{x:Math.max(m,Math.min(272-m,x)),y:y+18},e).textContent=typo(n);
      e.onclick=()=>{if(k!=TR.k)tour360(k,TR.liens.some(l=>l.k==k)?null:true);if(innerWidth<901)plie()};e.onkeydown=v=>{if(v.code=='Enter'||v.code=='Space'){v.preventDefault();e.onclick()}}}
    svg('circle',{r:6,fill:'#a8552a',stroke:'#fff','stroke-width':2.5},ouIci);if(z!='X')Object.assign(svg('text',{class:'rue',x:X((B[0]+B[2])/2),y:(B[3]-B[1])*U+11},g),{textContent:'côté rue'});p.X=X;p.Y=Y;g.append(ouIci)}
  ouIci.setAttribute('transform',`translate(${p.X(E.x)} ${p.Y(E.y)}) rotate(${-E.lacet*180/Math.PI})`)}
const plie=()=>{$('plan').hidden=true;$('bou').setAttribute('aria-expanded',false)};
$('bou').onclick=()=>{const p=$('plan');ferme();p.hidden=!p.hidden;planEtage()};
// liste des lieux : l'étage où l'on est d'abord, le lieu où l'on est entouré
const lieux={};for(const[z,,t]of[...ETAGES,DEHORS]){const s=lieux[z]=cree('section',null,$('lieux'));cree('h2',t,s);const g=cree('div',null,s,'grille');for(const k in TOUR)if(TOUR[k].z==z){const b=cree('button',null,g,'im');b.dataset.k=k;vignette(cree('img',null,b),'tours/'+k+'-p.webp');cree('span',TOUR[k].n,b);b.onclick=()=>tour360(k,true,b)}}
// galerie : les images fixes, en plein écran ; on passe de l'une à l'autre du doigt ou aux flèches, on touche pour agrandir, et de là on entre dans la pièce
const IMAGES=[...'ABCGX'].flatMap(z=>J.views[z].map((v,i)=>({k:z+i,z,v})).filter(q=>J.photos?.[q.k])),rang=$('rang'),plein=$('plein');let image=-1;
IMAGES.forEach((q,i)=>{const b=cree('button',null,$('galerie'),'im');vignette(cree('img',null,b),mini(q.k));cree('span',q.v[0],b);b.onclick=()=>galerie(i);const d=cree('div',null,rang),m=cree('img',null,d);m.alt=q.v[0];m.loading='lazy';m.onclick=()=>{if(innerWidth<innerHeight){plein.classList.toggle('grand');d.scrollLeft=(d.scrollWidth-d.clientWidth)/2;rang.scrollLeft=i*rang.clientWidth}}});
$('ongg').hidden=!IMAGES.length; // web.py n'emporte que les images à jour avec le modèle : il peut n'y en avoir aucune
function montre1(i){if(i==image)return;image=i;plein.classList.remove('grand');[...rang.children].forEach((d,j)=>{d.classList.toggle('la',j==i);const m=d.firstChild;if(Math.abs(j-i)<2&&!m.src)m.src=J.photos[IMAGES[j].k]});const q=IMAGES[i];$('ptit').textContent=typo(q.v[0]);$('pnum').textContent=`${i+1} / ${IMAGES.length}`;const[g,d]=plein.querySelectorAll('.bord');g.disabled=!i;d.disabled=i==IMAGES.length-1}
function galerie(i){ferme();plein.hidden=false;image=-1;montre1(i);rang.scrollLeft=i*rang.clientWidth;plein.querySelector('.clos').focus({preventScroll:true})}
const defile=n=>{const i=Math.max(0,Math.min(IMAGES.length-1,image+n));rang.scrollTo({left:i*rang.clientWidth,behavior:calme?'auto':'smooth'})},fermePlein=()=>{plein.hidden=true;$('bpie').focus({preventScroll:true})};
rang.onscroll=()=>{if(!plein.classList.contains('grand')&&rang.clientWidth)montre1(Math.round(rang.scrollLeft/rang.clientWidth))};addEventListener('resize',()=>{if(!plein.hidden){plein.classList.remove('grand');rang.scrollLeft=image*rang.clientWidth}});
plein.querySelector('.gauche').onclick=()=>defile(-1);plein.querySelector('.droite').onclick=()=>defile(1);plein.querySelector('.clos').onclick=fermePlein;
$('pent').onclick=()=>{const q=IMAGES[image],p=q.v[1],e=J.zh[q.z]+p[2],h=hauteur(p[0],p[1],e+.1),s=salleDe(p[0],p[1],h>-5?h:e),k=s&&point360(s,p[0],p[1]);plein.hidden=true;if(k&&(!neige||TR.on))tour360(k,Math.atan2(p[0]-q.v[2][0],q.v[2][1]-p[1]));else avec3d(q.z,null,()=>vers(q.z,...q.v.slice(1)))};
for(const[o,p,q]of[['ongp','lieux','galerie'],['ongg','galerie','lieux']])$(o).onclick=()=>{$(p).hidden=false;$(q).hidden=true;for(const b of['ongp','ongg'])$(b).setAttribute('aria-pressed',b==o);$('pieces').scrollTop=0};
// infos
for(const e of document.querySelectorAll('[data-aire]'))e.textContent=Math.round(salles.filter(s=>e.dataset.aire.includes(s.z)&&!s.ext).reduce((t,s)=>t+K.aires[s.id][0],0));
for(const w=document.createTreeWalker($('infos'),4);w.nextNode();)w.currentNode.data=typo(w.currentNode.data);
const ecran=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen?.().catch(()=>{});$('becr').hidden=!document.fullscreenEnabled||tactile&&!/Android/.test(navigator.userAgent); // sur iPad, glisser vers le bas quitterait le plein écran
$('becr').onclick=()=>{ferme();ecran()};
// panneaux qui s'ouvrent : un seul à la fois ; ils se referment par leur croix, par leur bouton, ou en touchant l'image
const PAN=[['pieces','bpie'],['infos','binf'],['listeth','bthe']];
function ferme(){for(const[p,b]of PAN){$(p).hidden=true;$(b).setAttribute('aria-expanded',false)}if(innerWidth<901)plie()}
for(const[p,b]of PAN){$(b).onclick=()=>{const o=$(p).hidden;ferme();$(p).hidden=!o;$(b).setAttribute('aria-expanded',o);if(o&&p=='pieces'){const z=mode=='marche'?zoneDe():vue;for(const k in lieux)lieux[k].style.order=k==z?-1:0;for(const i of $('lieux').querySelectorAll('.im'))i.dataset.k==TR.k?i.setAttribute('aria-current',true):i.removeAttribute('aria-current')}if(o)$(p).scrollTop=0};
  const c=$(p).querySelector('.clos');if(c)c.onclick=()=>{ferme();$(b).focus({preventScroll:true})}}
$('betq').onclick=()=>{const nu=document.body.classList.toggle('nu'),b=$('betq');b.setAttribute('aria-pressed',!nu);b.title=(nu?'Afficher':'Masquer')+' les étiquettes'}; // étiquettes de la maquette et des vues à 360 degrés, affichées ou masquées ; les cotes, elles, restent
// marche, maquette et neige demandent la maison en 3D : si l'étage n'est pas encore monté derrière la photo, le bouton touché montre où cela en est, et la photo reste là
let appel=0;async function avec3d(z,b,f){const n=++appel,d=demande;if(!pret3d(z)){const passe=()=>n!=appel||d!=demande,fini=()=>{clearInterval(t);if(b&&(n==appel||!b.dataset.n||b.dataset.n==n))b.classList.remove('attend','part')},suit=()=>{if(passe())fini();else b?.style.setProperty('--p',avance3d(z).toFixed(3))},t=setInterval(suit,150);if(b){b.dataset.n=n;b.classList.add('attend','part')}suit();dit('La maison se prépare, encore un instant',4000);await charge(z);fini();if(passe())return}f()}
// trois façons de voir : la vue à 360 degrés, la marche, la maquette. Seuls ces boutons font passer de l'une à l'autre pour de bon (pref)
const voile=()=>{const v=$('voile');v.classList.remove('la');void v.offsetWidth;v.classList.add('la')},zoneVue=()=>vue=='E'?'A':vue;
$('btou').onclick=()=>{ferme();if(TR.on)return;const b=$('btou');if(mode=='marche'){tour360(proche360(),null,b);return}const k=TR.der,z=zoneVue();k&&TOUR[k].z==z?tour360(k,TR.dl,b):tour360(premier(z),true,b)};
$('bmar').onclick=()=>{ferme();if(mode=='marche'){avec3d(zoneDe(),$('bmar'),()=>{TR.pref=false;TR.on?marche():maj()});return}TR.pref=false;const z=zoneVue();voile();if(zoneDe()==z){mode='marche';prise=null;etat();applique(ici);maj()}else vers(z,...J.views[z][0].slice(1));aide(0)};
$('bmaq').onclick=()=>{ferme();if(mode=='marche')avec3d(zoneDe(),$('bmaq'),()=>entreMaquette(zoneDe()))};
// adresse : le lieu où l'on est (#n2-salon) ; on peut l'envoyer, et le bouton Retour ramène au lieu d'avant
function adresse(k){if(location.hash.slice(1)==k||guide)return;try{if(location.hash)location.hash=k;else history.replaceState(null,'','#'+k)}catch{}}
addEventListener('hashchange',()=>{const k=location.hash.slice(1),la=mode=='marche'?TR.k:'maquette';if(k==la)return;if(!plein.hidden||guide){plein.hidden?finGuide():fermePlein();if(la)adresse(la);return}if(k=='maquette'){if(mode=='marche')$('bmaq').click()}else if(TOUR[k]&&(k!=TR.k||mode!='marche')&&TR.va?.k!=k)tour360(k,true)});
async function saison(){const n=+neige;if(n&&!MONTES.has('N')){A_MONTER.unshift('N');travaille();await ATTENTES.N.p}envoie(cieux[n]??=lointain(await tex(n?'ciel_n':'ciel','jpg')));if(n!=neige)return;ombres(0,1);dome.material.uniforms.t.value=cielEnv.material.uniforms.t.value=cieux[n];cielEnv.material.uniforms.g.value.setScalar(LOIN*J.expo.paysage[n]);
  const sapins=n?await tex('arbres_hiver'):TX[J.mats.arbres?.map];if(n!=neige)return;if(sapins)envoie(sapins);for(const k in MATS)if(k.startsWith('arbres|')&&sapins)MATS[k].map=sapins;
  for(const k in sondes)oublie(k);rafraichit()} // les reflets suivent la saison
const neigeVisible=()=>{$('bnei').hidden=!J.geo.N&&!(TR.on&&enHiver(TR.k))}; // sans neige à jour en 3D (web.py), le bouton ne reste que devant les vues d'hiver
$('bnei').onclick=()=>TR.on&&TR.k&&enHiver(TR.k)?moment(()=>{neige=!neige;TR.soir&&=neige?enDeux(TR.k):enSoir(TR.k)},$('bnei')):neige?neiger():avec3d(mode=='maquette'?'X':zoneDe(),$('bnei'),()=>avec3d('N',$('bnei'),neiger));
// la maison en 3D ne prend la saison de la photo qu'au moment où on la voit
let neige3d=false;function accorde(){if(neige&&!J.geo.N){neige=false;$('bnei').setAttribute('aria-pressed',false)}if(neige==neige3d)return;neige3d=neige;GIVRE.value=MOUILLE.value=+neige;saison();etat()}
function neiger(){neige=!neige;if(neige&&TR.on){quitte();dit('Ici, la neige se voit en marchant et dans la maquette')}accorde();$('bnei').setAttribute('aria-pressed',neige);if(mode=='maquette'&&vue!='X'){theme=K.themes[0];entreMaquette('X')}else etat();passager()};

// ---------- commandes ----------
const T_={},CODES={KeyW:'av',ArrowUp:'av',KeyS:'re',ArrowDown:'re',KeyA:'ga',ArrowLeft:'tg',KeyD:'dr',ArrowRight:'td',ShiftLeft:'vite',ShiftRight:'vite'};
addEventListener('keydown',e=>{const c=CODES[e.code],m=mode=='marche',dans=e.target.closest?.('#pieces,#infos,#plan,#listeth,#plein');
  if(e.code=='Escape'){if(guide)finGuide();else if(!plein.hidden)fermePlein();else{ferme();plie()}return}
  if(e.ctrlKey||e.metaKey||e.altKey||e.target.closest?.('button')&&(e.code=='Space'||e.code=='Enter'))return;
  if(!plein.hidden){if(c=='tg')defile(-1);if(c=='td')defile(1);return}if(dans)return;
  if(guide){if(c=='tg'||c=='td')plan1(guide.i+(c=='td'?1:-1));else if(e.code=='Space')pause();else return;e.preventDefault();return}
  if(e.code=='KeyF')ecran();else if(c){e.preventDefault();if(!m)pivote({tg:26,td:-26}[c]||0,{av:22,re:-22}[c]||0);else if(TR.on&&/av|re|ga|dr/.test(c)){if(c=='av'&&!e.repeat){const l=TR.liens.filter(l=>Math.abs(l.c)<.7).sort((a,b)=>Math.abs(a.c)-Math.abs(b.c))[0];if(l)tour360(l.k,null,l.e)}}else{T_[c]=1;cibleM=null;arrete()}} // devant une vue à 360 degrés, la flèche du haut mène au passage que l'on regarde
  if(e.code=='KeyE'&&m&&!TR.on){let k=null,d=1.6;for(const p of portes){const q=Math.hypot((p.r[0]+p.r[2])/2-E.x,(p.r[1]+p.r[3])/2-E.y);if(q<d&&Math.abs(p.r[4]-E.z)<.6){d=q;k=p.door}}k&&bascule(k)}});
addEventListener('keyup',e=>{if(CODES[e.code])T_[CODES[e.code]]=0});addEventListener('blur',()=>{for(const k in T_)T_[k]=0});
let cibleM=null;const pts=new Map;let depart=null,pince=0;
const zoome=f=>{orb.main=true;orb.d=Math.max(3,Math.min(60,orb.d*f))};
function glisse(dx,dy){orb.main=true;const k=2*orb.d*Math.tan(cam.fov*Math.PI/360)/innerHeight,s=Math.sin(orb.az),c=Math.cos(orb.az),v=dy*k/Math.max(.35,Math.sin(orb.el));orb.c.x+=-c*dx*k+s*v;orb.c.z+=-s*dx*k-c*v}
canvas.addEventListener('contextmenu',e=>e.preventDefault());
canvas.addEventListener('pointerdown',e=>{canvas.setPointerCapture(e.pointerId);$('aide').style.opacity=0;if(e.isPrimary)pts.clear();arrete();pts.set(e.pointerId,[e.clientX,e.clientY,e.button==2||e.shiftKey]);depart=pts.size==1&&!e.button?[e.clientX,e.clientY,PAN.some(q=>!$(q[0]).hidden)||innerWidth<901&&!$('plan').hidden?-1e9:e.timeStamp]:null;ferme()}); // un appui qui referme un panneau ne fait que cela
$('sauts').addEventListener('pointerdown',e=>{depart=[e.clientX,e.clientY,-1e9]});$('sauts').addEventListener('pointermove',e=>{if(depart&&!pts.size&&e.buttons&1&&Math.hypot(e.clientX-depart[0],e.clientY-depart[1])>8){arrete();pts.set(e.pointerId,[e.clientX,e.clientY,false]);canvas.setPointerCapture(e.pointerId)}}); // un glissement parti d'un anneau ou d'un chevron tourne la tête comme ailleurs
const pivote=(dx,dy)=>{orb.main=true;orb.az-=dx*.006;orb.el=Math.max(.06,Math.min(1.54,orb.el+dy*.005))};
// pendant que l'on tourne la tête, tout s'efface devant l'image ; les barres reviennent peu après le dernier geste
let barresT=0;const barres=v=>{clearTimeout(barresT);if(v)barresT=setTimeout(()=>document.body.classList.remove('tourne'),600);else if(!calme)document.body.classList.add('tourne')};
canvas.addEventListener('pointermove',e=>{const p=pts.get(e.pointerId);if(!p){if(e.pointerType=='mouse')survole(e.clientX,e.clientY);return}const dx=e.clientX-p[0],dy=e.clientY-p[1];if(pts.size==1&&!p[2])note(e,dx,dy);
  if(mode=='marche'&&TR.on&&pts.size==2){}else if(mode=='marche')regarde(dx,dy);
  else if(pts.size==2)glisse(dx/2,dy/2);else if(p[2])glisse(dx,dy);else pivote(dx,dy);
  p[0]=e.clientX;p[1]=e.clientY;if(depart&&Math.hypot(e.clientX-depart[0],e.clientY-depart[1])>8){depart=null;canvas.style.cursor='grabbing';if(guide)pause(true);if(mode=='marche')barres(false)}
  if((mode!='marche'||TR.on)&&pts.size==2){const[a,b]=[...pts.values()],d=Math.hypot(a[0]-b[0],a[1]-b[1]);if(pince)mode=='marche'?grossit(pince/d):zoome(pince/d);pince=d}});
const leve=e=>{pts.delete(e.pointerId);pince=0;if(depart&&e.type=='pointerup'&&e.timeStamp-depart[2]<350)clic(e.clientX,e.clientY);else if(!depart&&!pts.size){lance(e,mode=='marche'?regarde:pivote);aide(2)}depart=null;canvas.style.cursor='';if(!pts.size)barres(true)};
// souris : le nom d'un passage paraît quand on le survole
function survole(x,y){const l=mode=='marche'&&TR.on&&!TR.va?passage(x,y):null,q=mode=='maquette'?nomSous(x,y):null;TR.survol=l;for(const e of ETQ)e.e.classList.toggle('survol',e==q);canvas.style.cursor=l||q?'pointer':''}
canvas.addEventListener('pointerup',leve);canvas.addEventListener('pointercancel',leve);
canvas.addEventListener('wheel',e=>{e.preventDefault();if(mode!='marche')zoome(Math.exp(e.deltaY*.001));else if(TR.on)grossit(Math.exp(e.deltaY*.0008));else avance(-Math.sin(E.lacet)*-e.deltaY*.0016,Math.cos(E.lacet)*-e.deltaY*.0016)},{passive:false});
// Safari n'envoie pas de molette quand on pince le pavé tactile d'un Mac : sans ceci, il agrandit toute la page au lieu de la photo ; sur iPhone, les doigts sont déjà suivis un à un
let geste=1;canvas.addEventListener('gesturestart',e=>{e.preventDefault();geste=1});canvas.addEventListener('gesturechange',e=>{e.preventDefault();if(tactile)return;const f=geste/e.scale;geste=e.scale;if(mode!='marche')zoome(f);else if(TR.on)grossit(f)});
const ray=new T.Raycaster;
function clic(x,y){if(guide){plan1(guide.i+(x<innerWidth*.33?-1:1));return}if(TR.on){clic360(x,y);return}const q=mode=='maquette'&&nomSous(x,y);if(q){q.va(q.e);return}ray.setFromCamera(new T.Vector2(x/innerWidth*2-1,1-y/innerHeight*2),cam);
  const vu=o=>{for(;o;o=o.parent)if(!o.visible)return false;return true};
  const h=ray.intersectObjects(S.children,true).filter(i=>i.object!==dome&&i.object!==cielEnv&&vu(i.object));if(!h.length)return;
  let o=h[0].object;if(o.userData.vitre&&!o.parent.userData.porte&&h[1])o=(h.splice(0,1),h[0].object);
  if(mode!='marche'){const p=h[0].point,z=[...'GABCX'].find(k=>{for(let q=o;q;q=q.parent)if(q===Z[k])return true});if(!z)return;if(vue=='E'){entreMaquette(z);return}
    if(!neige){const s=salles.filter(s=>s.z==z&&s.rects.some(q=>p.x>q[0]&&p.x<q[2]&&-p.z>q[1]&&-p.z<q[3])).sort((a,b)=>aire(a.grand)-aire(b.grand))[0],k=point360(s,p.x,-p.z);if(k){tour360(k,true);return}} // n'importe où dans la pièce, meubles compris
    const b=z=='X'?p.y:J.zh[z];for(const[ax,ay]of[[0,0],[.4,0],[-.4,0],[0,.4],[0,-.4]]){const X=p.x+ax,Y=-p.z+ay,s=hauteur(X,Y,b+(z=='X'?.05:.15));if(s>-5&&Math.abs(s-b)<.6&&!touche(X,Y,s)){
      const r=salles.filter(s=>s.z==z).find(s=>s.rects.some(q=>X>q[0]&&X<q[2]&&Y>q[1]&&Y<q[3])),c=r&&[(r.grand[0]+r.grand[2])/2,(r.grand[1]+r.grand[3])/2],q=c&&Math.hypot(c[0]-X,c[1]-Y)>.7?c:[X+Math.sin(orb.az),Y+Math.cos(orb.az)];vers(z,[X,Y,z=='X'?s:s-b],[...q,(z=='X'?s:0)+1.2]);return}}return}
  if(o.parent.userData.porte&&h[0].distance<4.5){bascule(o.parent.userData.porte);return}
  const p=h[0].point;cibleM=[p.x,-p.z,0]}
// passage visé : un panneau d'un mètre sur 2,10 dressé là où l'on passe, tourné vers soi ; le plus proche, s'il n'est pas caché par un mur
function passage(x,y){ray.setFromCamera(new T.Vector2(x/innerWidth*2-1,1-y/innerHeight*2),cam);const o=cam.position,d=ray.ray.direction;let m=null,a=1e9;
  for(const l of TR.liens){const X=l.px-o.x,Y=l.py+o.z,D=Math.hypot(X,Y),u=(d.x*X-d.z*Y)/D;if(!l.libre||D>=a||u<.05)continue;const t=D/u,c=(d.x*Y+d.z*X)/D*t,h=o.y+d.y*t-l.pz;if(Math.abs(c)<.5&&h>-.15&&h<2.15){m=l;a=D}}return m}
// dans une photo : un passage ou sa porte, on y va ; le sol, on va au lieu voisin de ce côté ; un placard, on revient à la vue 3D pour l'ouvrir ; ailleurs, les anneaux se signalent
function clic360(x,y){if(TR.va)return;let l=passage(x,y);if(l){tour360(l.k,null,l.e);return}
  const d=ray.ray.direction,h=ray.intersectObjects(visibles(),false).find(i=>!i.object.userData.vitre||DY[i.object.parent.userData.porte]?.claire),k=h?.object.parent.userData.porte;
  if(k&&h.distance<4.5){const q=portes.find(p=>p.door==k)?.r;l=q&&TR.liens.find(l=>Math.hypot((q[0]+q[2])/2-l.px,(q[1]+q[3])/2-l.py)<.9);if(l)tour360(l.k,null,l.e);else{quitte();bascule(k);passager()}return}
  if(h&&h.point.y<TOUR[TR.k].o-1.5){const c=Math.atan2(-d.x,-d.z),e=l=>Math.abs(ecart(Math.atan2(cam.position.x-l.px,l.py+cam.position.z)-c));l=TR.liens.reduce((a,b)=>a&&e(a)<e(b)?a:b,null);if(l&&e(l)<.6){tour360(l.k,null,l.e);return}}
  const p=$('sauts');TR.tous=performance.now()+1600;p.classList.remove('bat');void p.offsetWidth;p.classList.add('bat')}
const st=$('stick'),bout=st.firstElementChild;let J2=[0,0],sid=null;
const jm=e=>{const b=st.getBoundingClientRect();let x=(e.clientX-b.left-58)/46,y=(e.clientY-b.top-58)/46;const l=Math.hypot(x,y);if(l>1){x/=l;y/=l}J2=[x,y];bout.style.transform=`translate(${x*34}px,${y*34}px)`};
st.addEventListener('pointerdown',e=>{sid=e.pointerId;st.setPointerCapture(sid);jm(e);cibleM=null});st.addEventListener('pointermove',e=>e.pointerId===sid&&jm(e));
for(const t of['pointerup','pointercancel'])st.addEventListener(t,()=>{sid=null;J2=[0,0];bout.style.transform=''});
// aide : une phrase à la fois, chacune une seule fois. 0 : en marche ; 1 : devant une vue à 360 degrés ; 2 : après le premier geste
const AIDE=tactile?['Le rond de gauche fait marcher, touchez une porte pour l’ouvrir','Glissez pour regarder autour de vous','Touchez un anneau ou une porte pour avancer']
 :['Flèches ou ZQSD pour marcher, cliquez sur le sol ou sur une porte','Faites glisser l’image pour regarder autour de vous','Cliquez sur un anneau ou sur une porte pour avancer'];
let aideT=0;const dit=(t,ms=6000)=>{const a=$('aide');a.textContent=typo(t);a.style.opacity=1;clearTimeout(aideT);aideT=setTimeout(()=>{a.style.opacity=0},ms)},aide=i=>{if(!AIDE[i]||i==2&&!TR.on)return;const t=AIDE[i];AIDE[i]='';dit(t)};

// ---------- boucle ----------
function taille(){frais=3;TR.bas=0;R.setSize(innerWidth,innerHeight,false);cam.aspect=innerWidth/innerHeight;if(cam.aspect<1)prise=null;cam.fov=mode=='marche'?E.champ:champ0();cam.updateProjectionMatrix();if(mode!='marche'){maj();recadre()}}
addEventListener('resize',taille);document.addEventListener('visibilitychange',()=>{frais=3});
let av=performance.now(),lent=0,nd=0,essai=null,fixe=false,fin=false,leger=tactile, // leger : carte graphique lente ou téléphone, le halo ne se dessine qu'à l'arrêt
  // essai : cadence et définition d'avant ; sans progrès, c'est le navigateur qui limite (économie d'énergie), on rend la définition
  // fin : l'image a été essayée une fois à 1,5 point par point d'écran. Sur un écran ordinaire, une rainure de 4 mm pointille tant que l'on bouge ; une bonne carte graphique dessine plus grand sans ralentir
  vx=0,vy=0,bouge=false,tOmbre=0;
// exposition et balance des blancs : mesurées par pipeline/photos.py dans chaque pièce, tous les 30 degrés, et à chaque point de vue, comme l'automatisme d'un
// appareil photo ; [k, rouge, vert, bleu], exposition 2^k. Vu de l'intérieur, le dehors garde sa propre exposition, sinon les fenêtres seraient blanches ; elle dépend
// de la direction (dehors_vu, pipeline/sortie.py) : à contre-jour, le paysage est plus sombre, on l'expose davantage
const LOIN=2.07,regC=new Float32Array(52).fill(1),reg=new Float32Array(52).fill(1); // douze directions, puis la moyenne
// mêmes réglages adoucis d'une direction à l'autre que dans les photos (adoucit, pipeline/tours.py) ; ceux des points à 360 degrés le sont déjà
for(const k in J.expo.pieces){const t=J.expo.pieces[k],q=t.map((v,i)=>v.map((x,c)=>.25*t[(i+11)%12][c]+.5*x+.25*t[(i+1)%12][c])),m=t[0].map((_,c)=>q.reduce((n,v)=>n+v[c],0)/12);J.expo.pieces[k]=q.map(v=>v.map((x,c)=>m[c]+(x-m[c])*.6))}
// maquette : moyenne des réglages des pièces de l'étage, selon leur surface, un peu moins claire que de l'intérieur
const MAQUETTE={X:[.8,1,1,1]};for(const z of 'GABCE'){const L=salles.filter(s=>!s.ext&&(z=='E'||s.z==z)&&J.expo.pieces[s.id]).map(s=>[s.rects.reduce((t,r)=>t+(r[2]-r[0])*(r[3]-r[1]),0),J.expo.pieces[s.id]]),n=L.reduce((t,q)=>t+q[0],0);
  MAQUETTE[z]=[0,1,2,3].map(k=>L.reduce((t,q)=>t+q[0]*q[1].reduce((u,v)=>u+v[k],0)/q[1].length,0)/n+(k?0:.1))}
// points de vue photographiés : leur exposition corrige celle de la pièce quand on est près d'eux, tourné du même côté (coin sombre d'une grande pièce)
const PRISES=Object.entries(J.expo.vues).map(([k,e])=>{const[,p,q]=J.views[k[0]][k.slice(1)];return{s:salleDe(p[0],p[1],J.zh[k[0]]+p[2]),x:p[0],y:p[1],l:Math.atan2(p[0]-q[0],q[1]-p[1]),e}});
const uniforme=v=>{for(let j=0;j<13;j++)for(let c=0;c<4;c++)regC[j*4+c]=v[c]};
function regle(){const t=J.expo.pieces[ici.id],v=prise&&arret&&J.expo.vues[arret.k];if(v)return uniforme(v);if(!t)return;
  const P=PRISES.filter(q=>q.s===ici).map(q=>[q,4*Math.exp(-((E.x-q.x)**2+(E.y-q.y)**2)/1.5)]),Q=Object.values(TOUR).filter(q=>q.s===ici&&q.e).map(q=>[q,30*Math.exp(-((E.x-q.p[0])**2+(E.y-q.p[1])**2)/.8)]); // réglages mesurés aux points des vues à 360 degrés
  for(let c=0;c<4;c++)regC[48+c]=0;
  for(let j=0;j<12;j++)for(let c=0;c<4;c++){let n=1,x=t[j][c];for(const[q,w]of P){const p=w*Math.max(0,Math.cos(j*Math.PI/6-q.l))**3;n+=p;x+=p*q.e[c]}for(const[q,w]of Q){n+=w;x+=w*q.e[j][c]}regC[48+c]+=(regC[j*4+c]=x/n)/12}}
// à appeler après chaque changement de reg ; dehors, plus aucune retenue sur ce que l'on voit
function expose(v=1){const D=EXPO.dvu.value,t=J.expo.dehors[+neige];for(let j=0;j<13;j++)EXPO.expo.value[j].fromArray(reg,j*4);for(let j=0;j<12;j++)D[j]*=((mode!='marche'||ici.ext?2*2**reg[j*4]:t[j])/D[j])**v}
// direction de chaque point de l'écran, pour reglage() : à chaque image, cadrage compris
const M3=new T.Matrix3;S.onBeforeRender=(r,_,c)=>{if(r.getRenderTarget())return;const p=c.projectionMatrix.elements,W=canvas.width,H=canvas.height;EXPO.regard.value.setFromMatrix4(c.matrixWorld).multiply(M3.set(2/(W*p[0]),0,(p[8]-1)/p[0],0,2/(H*p[5]),(p[9]-1)/p[5],0,0,-1))};
function pas(dt,t){tete(dt);if(guide)pasGuide();const vite=k=>Math.min(1,dt*k);let fa=0;coupe.value=mode=='maquette'&&vue!='X'?1:0;plat.value=coupe.value&&!theme.meubles?1:0;soleil.value=mode=='maquette'&&vue=='E'?0:1;RG.ext.coupe.value=mode=='maquette'&&vue=='X'?1:0;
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
    regle();
  }else{orb.cc.lerp(orb.c,vite(8));orb.dd+=(orb.d-orb.dd)*vite(8);orb.oox+=(orb.ox-orb.oox)*vite(8);orb.ooy+=(orb.oy-orb.ooy)*vite(8);cam.setViewOffset(innerWidth,innerHeight,-orb.oox,-orb.ooy,innerWidth,innerHeight);
    const e=orb.el,h=vue!='X'||e>1.1?'':Object.keys(voisins).filter(k=>{const c=voisins[k].getCenter(v3),x=c.x-5,z=c.z+3.5;return Math.cos(orb.az)*z-Math.sin(orb.az)*x>.6*Math.hypot(x,z)}).join();if(h!=ecartes){ecartes=h;etat()}
    cam.position.set(orb.cc.x-Math.sin(orb.az)*Math.cos(e)*orb.dd,orb.cc.y+Math.sin(e)*orb.dd,orb.cc.z+Math.cos(orb.az)*Math.cos(e)*orb.dd);cam.lookAt(orb.cc);uniforme(MAQUETTE[vue]);fa=theme.fantome;
    for(const k in ECART)Z[k].position.y+=((vue=='E'?ECART[k]:0)-Z[k].position.y)*vite(7);placeEtiquettes(t)}
  for(let k=0;k<52;k++)reg[k]+=(regC[k]-reg[k])*vite(3.5);expose(vite(3.5));dome.material.uniforms.g.value.setScalar(LOIN*J.expo.paysage[+neige]);fade.value+=(fa-fade.value)*vite(9);dome.position.copy(cam.position);
  const mues=Object.keys(DY).filter(k=>DY[k].t!==DY[k].cible);for(const k of mues){const d=DY[k];d.t+=Math.sign(d.cible-d.t)*Math.min(Math.abs(d.cible-d.t),dt*2.2);pose(d);bouge=true}if(mues.length)eclaire(mues);
  if(bouge&&(t-tOmbre>70||!Object.values(DY).some(d=>d.t!==d.cible))){bouge=false;tOmbre=t;ombres(0)}
  for(const m of miroirs){const u=m.userData,d=u.vantail;if(d&&u.t!==d.t){u.t=d.t;u.n=u.n0.clone().applyQuaternion(d.g.quaternion);u.pts=u.p0.map(p=>p.clone().applyQuaternion(d.g.quaternion).add(d.g.position))}m.visible=mode=='marche'&&enVue(m)&&TR.a<1}for(const k of claires)for(const v of DY[k].claire)v.visible=!DY[k].plans.some(r=>r.visible);pas360(dt)}
// au repos, rien n'est redessiné : l'image ne change que si la caméra, une porte, l'exposition ou l'affichage changent
let vu0=-1;
function empreinte(){let h=0;const a=v=>{h=(h*31+Math.round(v*2e4)+9e6)%4294967291},{position:p,quaternion:q}=cam;
  for(const v of[p.x,p.y,p.z,q.x,q.y,q.z,q.w,cam.fov,E.bas,orb.oox/50,orb.ooy/50,...reg,...EXPO.dvu.value,fade.value,coupe.value,plat.value,TR.a,TU.m.value])a(v);
  for(const k in DY)a(DY[k].t);for(const k in ECART)a(Z[k].position.y);return h}
// caméra arrêtée : vues décalées d'une fraction de pixel, moyennées (bords nets, ombres sans grain)
const REPOS={n:0,max:tactile?6:20,s:new T.Scene,c:new T.OrthographicCamera(-1,1,1,-1,0,1)};
// halo autour de ce qui est très clair (fenêtres, soleil, lampes), comme dans les photos (developpe_tour, pipeline/tours.py) : trois flous de la lumière qui dépasse ECLAT, calculés sur l'image réduite.
// L'image à l'écran est déjà développée : ses clairs sont ramenés en lumière par la courbe inverse, le halo s'y ajoute, puis le tout est développé de nouveau. Grain d'un demi-niveau contre les paliers
const ECLAT=2.2,CONTRASTE_=2.1,gris=x=>{const h=Math.max(0,Math.log2(Math.max(x,1e-6)/2));x*=2**(-.58*(h-.6*(1-Math.exp(-h/.6))));const c=Math.min(1,Math.max(0,(Math.log2(Math.max(x,1e-10))+12.47393)/16.5)),a=c*c,b=a*a,v=Math.max(0,15.5*b*a-40.14*b*c+31.96*b-6.868*a*c+.4298*a+.1191*c-.00232)**(CONTRASTE_*2.2);return v<=.0031308?12.92*v:1.055*v**(1/2.4)-.055};
const INVERSE=(()=>{const t=new Float32Array(1024);let x=1e-4;for(let i=0;i<1024;i++){while(gris(x)<i/1023&&x<9)x*=1.004;t[i]=x}const q=new T.DataTexture(t,1024,1,T.RedFormat,T.FloatType);q.needsUpdate=true;return q})(); // lumière qui donne chaque niveau de gris
const HALO=[[.0079,.10],[.0276,.05],[.0887,.03]].map(([l,k])=>({l,k,n:4}));
{const plein=(uniforms,f,opt)=>{const m=new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({uniforms,vertexShader:'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}',fragmentShader:'varying vec2 u;\n'+f,depthTest:false,depthWrite:false,toneMapped:false,...opt}));m.frustumCulled=false;m.visible=false;REPOS.s.add(m);return m},v=()=>({value:null}),inv={value:INVERSE},
  lum='uniform sampler2D inv;float lu(float d){return texelFetch(inv,ivec2(clamp(d,0.,1.)*1023.,0),0).r;}vec3 lum(vec3 d){return vec3(lu(d.r),lu(d.g),lu(d.b));}\n';
  REPOS.q=plein({t:v(),a:{value:1}},'uniform sampler2D t;uniform float a;void main(){gl_FragColor=vec4(texture2D(t,u).rgb,a);}',{transparent:true});
  REPOS.e=plein({t:v(),p:{value:new T.Vector2},inv},lum+`uniform sampler2D t;uniform vec2 p;vec3 h(vec2 o){return min(max(lum(texture2D(t,u+o*p).rgb)-${ECLAT},0.),6.);}void main(){gl_FragColor=vec4((h(vec2(-1.,-1.))+h(vec2(1.,-1.))+h(vec2(-1.,1.))+h(vec2(1.,1.)))*.25,1.);}`); // ce qui éblouit
  REPOS.g=plein({t:v(),p:{value:new T.Vector2},g:{value:1}},'uniform sampler2D t;uniform vec2 p;uniform float g;void main(){vec3 c=vec3(0.);float n=0.;for(int i=-5;i<=5;i++){float x=float(i),w=exp(-.5*x*x/(g*g));c+=w*texture2D(t,u+x*p).rgb;n+=w;}gl_FragColor=vec4(c/n,1.);}'); // flou, un sens après l'autre
  REPOS.f=plein({t:v(),h0:v(),h1:v(),h2:v(),k:{value:1},inv},lum+`uniform sampler2D t,h0,h1,h2;uniform float k;
vec3 dev(vec3 x){vec3 o=max(log2(max(x,vec3(1e-6))/2.),0.);x*=exp2(-.58*(o-.6*(1.-exp(-o/.6))));vec3 c=clamp((log2(max(x,vec3(1e-10)))+12.47393)/16.5,0.,1.),a=c*c,b=a*a,v=pow(max(15.5*b*a-40.14*b*c+31.96*b-6.868*a*c+.4298*a+.1191*c-.00232,0.),vec3(${CONTRASTE_*2.2}));return mix(1.055*pow(v,vec3(1./2.4))-.055,12.92*v,vec3(lessThanEqual(v,vec3(.0031308))));}
void main(){vec3 d=texture2D(t,u).rgb;if(k>0.){vec3 h=k*(${HALO.map((q,i)=>`${q.k.toFixed(3)}*texture2D(h${i},u).rgb`).join('+')}),l=lum(d);d+=max(dev(l+h)-dev(l),0.);}
 vec3 q=fract(gl_FragCoord.xyx*vec3(.1031,.103,.0973));q+=dot(q,q.yxz+33.33);gl_FragColor=vec4(d+(fract((q.xxy+q.yzz)*q.zyx)-.5)/255.,1.);}`);R.compile(REPOS.s,REPOS.c)}
const halton=(i,b)=>{let f=1,r=0;for(;i;i=Math.floor(i/b)){f/=b;r+=f*(i%b)}return r-.5};
function passe(m,u,vers){for(const k in u)m.material.uniforms[k].value=u[k];const ac=R.autoClear;R.autoClear=false;m.visible=true;R.setRenderTarget(vers);R.render(REPOS.s,REPOS.c);R.setRenderTarget(null);m.visible=false;R.autoClear=ac}
function copie(){const W=canvas.width,H=canvas.height;if(REPOS.t?.image.width!=W||REPOS.t.image.height!=H){REPOS.t?.dispose();REPOS.a?.dispose();REPOS.t=new T.FramebufferTexture(W,H);REPOS.t.colorSpace=T.NoColorSpace;REPOS.t.minFilter=REPOS.t.magFilter=T.LinearFilter;REPOS.a=new T.WebGLRenderTarget(W,H,{type:T.HalfFloatType,depthBuffer:false});
    for(const q of HALO){q.n=Math.max(4,Math.round(q.l*H*.36));for(const c of'ab'){q[c]?.dispose();q[c]=new T.WebGLRenderTarget(Math.ceil(W/q.n),Math.ceil(H/q.n),{type:T.HalfFloatType,depthBuffer:false})}}}R.copyFramebufferToTexture(REPOS.t)} // plus le flou est large, plus l'image où on le calcule est petite
function eblouit(){const W=canvas.width,H=canvas.height;let t=REPOS.t,n=1;for(const q of HALO){if(n==1)passe(REPOS.e,{t,p:new T.Vector2(1/W,1/H)},q.a);else passe(REPOS.g,{t,p:new T.Vector2(n/W,n/H),g:1.5},q.a);
    const g=q.l*H/2/Math.tan(cam.fov*Math.PI/360)/q.n;passe(REPOS.g,{t:q.a.texture,p:new T.Vector2(q.n/W,0),g},q.b);passe(REPOS.g,{t:q.b.texture,p:new T.Vector2(0,q.n/H),g},q.a);t=q.a.texture;n=q.n}}
const revele=(t,k)=>passe(REPOS.f,{t,k,h0:HALO[0].a.texture,h1:HALO[1].a.texture,h2:HALO[2].a.texture},null);
function repos(){const k=++REPOS.n;decale(halton(k,2),halton(k,3));phase.value=k*.61803;R.render(S,cam);decale();cam.updateProjectionMatrix();phase.value=0;copie();if(k==1&&leger)eblouit(); // sur ordinateur, le halo est déjà celui de la dernière image en mouvement
  passe(REPOS.q,{t:REPOS.t,a:1/k},REPOS.a);revele(REPOS.a.texture,leger?k/REPOS.max:1)}
// images calculées à l'avance (pipeline/photos.py) aux points de vue : posées sur la vue 3D, même cadrage, elles s'effacent dès que l'on bouge
const PH=J.photos||{},photo=$('photo');let arret=null,posee=null,forme=9;
const bords=()=>photo.classList.toggle('bords',innerWidth/innerHeight>forme);addEventListener('resize',bords); // écran plus large que l'image : ses côtés se fondent dans la vue 3D
const ici_=()=>[E.x,E.y,E.lacet,E.tangage].map(v=>v.toFixed(4)).join();
let couche=innerWidth>innerHeight;
const VUES={};for(const z in J.views)J.views[z].forEach((v,i)=>{const[,p,q]=v,e=J.zh[z]+p[2],h=hauteur(p[0],p[1],e+.1),s=PH[z+i]&&salleDe(p[0],p[1],h>-5?h:e);if(s)(VUES[s.id]??=[]).push({k:z+i,z,v,l:Math.atan2(p[0]-q[0],q[1]-p[1])})});
addEventListener('resize',()=>{const c=innerWidth>innerHeight;if(c==couche)return;couche=c;if(mode=='marche'&&arret?.p==ici_())vers(arret.k[0],...J.views[arret.k[0]][+arret.k.slice(1)].slice(1));else if(mode=='maquette'&&!orb.main)entreMaquette(vue,true)}); // téléphone tourné : même point de vue, avec le cadre du nouveau sens
function photos(){const ok=mode=='marche'&&!TR.on&&prise&&arret&&PH[arret.k]&&!neige&&cam.aspect>1&&arret.p==ici_()&&!Object.values(DY).some(d=>d.cible!=(d.o?1:0)),k=ok?arret.k:null;if(k==posee)return;posee=k;
  if(!k){photo.classList.remove('la');return}
  const im=new Image;im.onload=()=>{if(posee!=k)return;photo.src=im.src;forme=im.width/im.height;bords();photo.classList.add('la')};im.src=PH[k]}
// ---------- vues à 360 degrés (pipeline/tours.py) : une photo calculée tout autour d'un point. On y tourne la tête ; un anneau posé au sol mène au lieu voisin, à travers la vue 3D ----------
for(const k in TOUR){const q=TOUR[k];q.s=salleDe(q.p[0],q.p[1],q.o-1.62);q.l=Math.atan2(q.p[0]-q.v[0],q.v[1]-q.p[1])} // l : première direction, celle de la vignette
const grossit=f=>{TR.z=Math.max(.45,Math.min(1.12,TR.z*f))};
const point360=(s,x,y)=>{const d=k=>Math.hypot(TOUR[k].p[0]-x,TOUR[k].p[1]-y);return Object.keys(TOUR).filter(k=>TOUR[k].s&&TOUR[k].s===s).sort((a,b)=>d(a)-d(b))[0]};
const proche360=()=>{let m=null,a=1e9;for(const k in TOUR){const q=TOUR[k],d=Math.hypot(q.p[0]-E.x,q.p[1]-E.y)+(q.s===ici?0:20)+(q.z==zoneDe()?0:100);if(d<a){a=d;m=k}}return m};
const portesDepart=()=>{for(const k in DY)DY[k].cible=DY[k].o?1:0}; // les photos sont prises portes dans leur position habituelle
const marche=()=>{if(TR.on){TR.pref=false;quitte();aide(0)}};
let demande=0; // numéro du dernier lieu demandé : une vue arrivée après une autre demande est ignorée
function quitte(photo){demande++;if(!TR.on)return;TR.der=TR.k||TR.va?.k;TR.dl=E.lacet;if(TR.sale&&!photo){TR.sale=false;applique(ici)}TR.on=false;TR.k=TR.va=null;TR.z=1;arrete();if(!photo)accorde();etiquettes360();maj()} // photo : on passe à une autre photo, la maison en 3D reste cachée et garde sa saison
// direction d'arrivée : parmi les belles directions du lieu (vers et caps, core/data/tours.json), la plus proche du sens de la marche
const face=q=>q.t!=null&&innerHeight>innerWidth?q.t*Math.PI/180:q.l; // première direction ; sur un téléphone tenu debout, l'image est étroite : celle qui y donne la plus belle (« debout », core/data/tours.json)
const arrivee=(q,l)=>[face(q),...(q.c||[]).map(c=>c*Math.PI/180)].reduce((a,b)=>Math.abs(ecart(b-l))<Math.abs(ecart(a-l))?b:a);
// bouton touché : un trait avance dessous si la vue se fait attendre
const attend=b=>{const t=setTimeout(()=>b?.classList.add('attend'),150);return()=>{clearTimeout(t);b?.classList.remove('attend')}};
// va au lieu k : à pied s'il est voisin, sinon d'une photo à l'autre ; vise : direction voulue (true, celle de la vignette ; rien, une belle direction proche du sens de la marche) ; b : bouton touché
async function tour360(k,vise,b,o={}){const q=TOUR[k];if(!q)return;const n=++demande,libre=vise==null;
  const l=TR.on&&mode=='marche'?TR.liens.find(l=>l.k==k):null,pres=l||mode=='marche'&&q.s===ici,P=[[E.x,E.y],...(l?l.par:[]),q.p],D=[];let d=0,j=P.length-1;for(let i=1;i<P.length;i++)D.push(d+=Math.hypot(P[i][0]-P[i-1][0],P[i][1]-P[i-1][1]));
  while(j>1&&D[j-1]-D[j-2]<.4)j--;const sens=d<.4?E.lacet:Math.atan2(P[j-1][0]-P[j][0],P[j][1]-P[j-1][1]),cap=libre?arrivee(q,sens):vise===true?face(q):vise,g=o.g??(Math.abs(ecart(cap-q.l))<.2?penche(q):BAS);
  if(pres&&(libre||o.pied)&&d<15&&!calme&&!TR.soir&&!neige&&pret3d()&&pret3d(q.z)){photo360(k).catch(()=>{});accorde();arrete();if(TR.sale){TR.sale=false;applique(ici)}if(prise){if(prise.s)[E.x,E.y]=P[0]=prise.s;prise=null}cibleM=null;vx=vy=0;TR.on=true;TR.k=null;TR.z=1;TR.va={k,P,D,d,t:0,T:.5+Math.min(d/3,1+d/6)+.45*Math.abs(ecart(cap-sens)),cap,g}; // plus il faut tourner en arrivant, plus on prend son temps
    for(const p of portes)for(let i=1;i<P.length;i++)if(traverse([p.r[0]-.05,p.r[1]-.05,p.r[2]+.05,p.r[3]+.05,0,1],P[i-1][0],P[i-1][1],.5,P[i][0],P[i][1],.5)&&Math.abs(p.r[4]-E.z)<3.2)bascule(p.door,true);
    TR.pref=true;etiquettes360();maj()}
  else{ // tant que la nouvelle vue n'est pas là, rien ne change à l'écran : ni l'image, ni le nom du lieu
    const fini=attend(b);let t;try{t=await prete(k)}catch{if(n==demande){if(guide)finGuide();revient();dit('Cette vue ne s’est pas chargée. Vérifiez la connexion, puis réessayez.')}return}finally{fini()}
    if(n!=demande)return;if(!enSoir(k))TR.soir=false;if(neige&&!(TR.soir?enDeux(k):enHiver(k))){neige=false;$('bnei').setAttribute('aria-pressed',false)} // le soir et la neige s'arrêtent aux lieux qui n'ont pas cette photo ; la cour les a ensemble
    const maquette=mode!='marche',photo=!maquette&&TR.on&&TR.a>.5,w=new T.Matrix3().setFromMatrix4(cam.matrixWorld);ferme();if(maquette)voile();
    vers(q.z,[...q.p,q.o-1.62-J.zh[q.z]],[q.v[0],q.v[1],q.o-J.zh[q.z]],null,true);E.lacet=cap;E.tangage=g;TR.on=TR.pref=true;TR.k=k;TR.z=1;portesDepart();
    cam.rotation.set(g,cap,0);cam.updateMatrixWorld();TU.o.value.copy(w).multiply(new T.Matrix3().setFromMatrix4(cam.matrixWorld).transpose());if(!photo)TR.a=maquette?1:0;mets(t,k,photo?1:0);etiquettes360();maj();arrive(k)}
  if(!guide&&$('entree').hidden)aide(1)}
// met une vue à l'écran ; m : part de l'ancienne, qui s'efface derrière elle
function mets(t,k,m){const v=TU.c.value;TR.vu=k;TR.quand=[TR.soir,neige];frais=3;if(v===t)return;if(v?.leger)perimees.add(v);TU.d.value=m&&v||t;TU.m.value=m;TU.c.value=t}
// arrivé : la vue nette remplace la version légère ; puis, sur ordinateur, les lieux voisins se chargent d'avance
async function arrive(k){const f=fichier(k);TR.tous=performance.now()+2600;adresse(k);const reflete=()=>{if(TR.k!=k||!TR.sale||tactile&&(guide||ici.ext)&&!pret3d())return;if(pts.size||TU.m.value>0){setTimeout(reflete,500);return}TR.sale=false;applique(ici)};setTimeout(reflete,1100);let t;for(;;)try{t=await photo360(k);break}catch{if(TR.k!=k||fichier(k)!=f)return;if(TR.vu!=k){quitte();if(guide)finGuide();return}await souffle(4000);if(TR.k!=k||fichier(k)!=f)return}if(TR.k!=k||fichier(k)!=f)return; // la version légère reste là, on redemande la nette ; f : si l'on a choisi le soir ou la neige entre-temps, celle-ci arrive trop tard
 
  if(TR.vu==k&&TU.m.value>.25&&TU.c.value!==t){perimees.add(TU.c.value);TU.c.value=t}else if(TR.vu==k){if(TU.c.value!==t){TU.o.value.identity();mets(t,k,.6)}}else mets(t,k,0);frais=3;
  if(!tactile)setTimeout(async()=>{for(const l of[...TR.liens])if(TR.k==k)await photo360(l.k).catch(()=>{})},1500)}
function trajet360(dt){const v=TR.va;v.t=Math.min(1,v.t+dt/v.T);const s=v.d*(v.t<.5?2*v.t*v.t:1-2*(1-v.t)**2);let i=v.D.findIndex(d=>d>=s-1e-6);if(i<0)i=v.D.length-1;const a=v.P[i],b=v.P[i+1],o=v.D[i-1]||0,u=v.D[i]>o?(s-o)/(v.D[i]-o):1;
  E.x=a[0]+(b[0]-a[0])*u;E.y=a[1]+(b[1]-a[1])*u;const h=hauteur(E.x,E.y,E.z);if(h>-5)E.z=h;
  if(!v.main){if(v.t>.5){v.l??=E.lacet;v.h??=E.tangage;const w=v.t*2-1,f=w*w*(3-2*w);E.lacet=v.l+ecart(v.cap-v.l)*f;E.tangage=v.h+(v.g-v.h)*f} // la seconde moitié du trajet amène le regard vers la belle direction
    else{if(v.D[i]-o>.25)E.lacet+=ecart(Math.atan2(a[0]-b[0],b[1]-a[1])-E.lacet)*Math.min(1,dt*4);E.tangage+=(BAS-E.tangage)*Math.min(1,dt*3)}}
  if(v.t==1){TR.va=null;TR.k=v.k;portesDepart();etiquettes360();maj();arrive(v.k)}}
// passages vers les lieux voisins : un anneau au sol, là où l'on passe ; s'il est caché par un meuble, plus près, sur le trajet
function etiquettes360(){const p=$('sauts'),clavier=p.contains(document.activeElement);p.replaceChildren();TR.liens=[];TR.survol=null;TR.bas=0;if(!TR.on||!TR.k)return;
  const o=TOUR[TR.k],z0=o.o-1.62,libre=(x,y,z)=>!sol.some(s=>traverse(s,o.p[0],o.p[1],o.o,x,y,z)),au=(x,y,z)=>{const v=hauteur(x,y,z);return v<-5?z0:v};
  for(const[a,b,na,nb,ea,eb,par]of J.tours.liens){const ici_=a==TR.k;if(!ici_&&b!=TR.k)continue;const k=ici_?b:a,e=ici_?ea:eb,n=ici_?nb:na,q=TOUR[k],P=ici_?par:[...par].reverse(),[px,py]=e||q.p,pz=e?au(px,py,z0+Math.max(0,e[2]-.35)):q.o-1.62,c=cree('button',null,p,'saut'),
      l={k,n,e:c,s:cree('span',n,c),par:P,px,py,pz,r:[px,py,pz],libre:libre(px,py,pz+1.1)};
    c.setAttribute('aria-label',typo('Aller : '+n));c.onclick=()=>tour360(k,null,c);c.onfocus=()=>{if(c.matches(':focus-visible'))conduis(E.lacet+(l.c||0),BAS,.5)};TR.liens.push(l);
    if(!libre(px,py,pz+.05)){const j=P.length?P.map(w=>Math.hypot(w[0]-px,w[1]-py)).reduce((m,v,i,L)=>v<L[m]?i:m,0):0,L=[o.p,...P.slice(0,j),[px,py]];let reste=.25;
      recule:for(let i=L.length-1;i>0;i--){const[x0,y0]=L[i-1],[x1,y1]=L[i],d=Math.hypot(x1-x0,y1-y0);for(;reste<d;reste+=.25){const x=x1+(x0-x1)*reste/d,y=y1+(y0-y1)*reste/d,z=au(x,y,pz+.3);if(Math.hypot(x-o.p[0],y-o.p[1])<1.1)break recule;if(libre(x,y,z+.05)){l.r=[x,y,z];break recule}}reste-=d}}}
  TR.bords=['‹','›'].map((t,i)=>{const c=cree('button',t,p,'bord '+(i?'droite':'gauche'));c.tabIndex=-1;c.setAttribute('aria-hidden',true);c.onclick=()=>{const l=TR.liens.filter(l=>l.hors&&l.c>0==!i).sort((a,b)=>Math.abs(a.c)-Math.abs(b.c))[0];if(l){arrete();conduis(E.lacet+l.c,BAS,.7)}};return c}); // au clavier, on passe d'un anneau à l'autre et la tête suit
  for(const l of TR.liens)l.w=l.s.offsetWidth/2;if(clavier)$('bou').focus({preventScroll:true})}
// un seul nom à la fois : celui du passage que l'on regarde, survole ou atteint au clavier ; tous un instant en arrivant. Un chevron au bord de l'écran quand il reste un passage hors du champ
function placeSauts(){if(!TR.liens.length)return;const W=innerWidth,H=innerHeight,o=cam.position,haut_=TR.bas?0:$($('act').hidden?'bas':'act').getBoundingClientRect().top,bas=TR.bas||(haut_>0?TR.bas=haut_-26:H-92),tous=performance.now()<TR.tous,f=document.activeElement,pris=[];cam.updateMatrixWorld();let m=null,a=.27,g=false,d=false;
  for(const l of TR.liens){l.c=ecart(Math.atan2(o.x-l.r[0],l.r[1]+o.z)-E.lacet);for(let h=.03;h<1.5;h+=.12){v3.set(l.r[0],l.r[2]+h,-l.r[1]).project(cam);l.x=(v3.x*.5+.5)*W;l.y=(.5-v3.y*.5)*H;if(l.y<=bas)break} // trop près pour que le seuil soit dans l'image : l'anneau monte le long du passage
    l.hors=Math.abs(l.c)>1.5||v3.z>=1||l.x<12||l.x>W-12;l.y=Math.min(l.y,bas);l.vu=!l.hors&&l.y>74;if(l.hors)l.c>0?g=true:d=true;const e=Math.abs(l.x/W-.5);if(l.vu&&e<a){a=e;m=l}}
  m=TR.liens.find(l=>l.e==f&&f.matches(':focus-visible'))||TR.survol||m;
  for(const l of[...TR.liens].sort((a,b)=>Math.abs(a.x-W/2)-Math.abs(b.x-W/2))){const nom=l.vu&&(l==m||tous&&!pris.some(p=>Math.abs(p.x-l.x)<p.w+l.w+26&&Math.abs(p.y-l.y)<32));if(nom)pris.push(l);
    l.e.classList.toggle('la',l.vu);l.e.classList.toggle('nom',nom);l.e.style.transform=`translate(${l.x.toFixed(1)}px,${l.y.toFixed(1)}px)`;if(nom)l.s.style.setProperty('--d',(Math.min(W-l.w-18,Math.max(l.w+18,l.x))-l.x).toFixed(1)+'px')}
  TR.bords[0].classList.toggle('la',g);TR.bords[1].classList.toggle('la',d)}
function pas360(dt){if(!$('plan').hidden)planEtage();const v=TR.on&&TR.k&&TR.vu==TR.k&&!Object.values(DY).some(d=>d.t!==(d.o?1:0)&&d.z==TOUR[TR.k].z)?1:0;TR.a=v>TR.a?Math.min(1,TR.a+dt/.45):Math.max(TR.on&&!TR.va&&TU.m.value>0?TR.a:0,TR.a-(v<TR.a?dt/.3:0));TU.a.value=TR.a*TR.a*(3-2*TR.a);
  if(TU.m.value>0&&TR.vu==TR.k){TU.m.value=Math.max(0,TU.m.value-dt/.6);if(!TU.m.value){TU.d.value=TU.c.value;menage()}}placeSauts()}
function rendu(){const plein=TR.a>=1&&TU.c.value;if(!plein&&MONTES.size){R.render(S,cam);if(mode=='marche'&&!leger){copie();eblouit();revele(REPOS.t,1)}}if(TR.a>0&&TU.c.value){R.autoClear=false;R.render(TR.s,cam);R.autoClear=true}}
$('btou').hidden=!Object.keys(TOUR).length;
// ---------- visite guidée : onze plans, montés comme un film. À chaque lieu la tête tourne lentement et finit sur la fenêtre ou la profondeur ; on passe au suivant par la porte s'il est voisin, en fondu sinon ----------
// lieu, direction de départ et de fin (degrés, 0 au nord, 90 à l'ouest), degrés sous l'horizon, phrase ; puis départ et fin sur un téléphone tenu debout, où l'image est étroite. Ce que dit la phrase doit se voir au-dessus d'elle
const PLANS=[['ext-cour',352,16,-9,'La maison existe déjà. À l’intérieur, tout est à faire : voici le projet.',354,22],['n1-repas',112,142,14,'Au 1er, un premier logement. On entre par la terrasse, à côté de la table.',136,165],['n1-sejour',232,200,9,'Le séjour s’ouvre au sud, sur le balcon.',207,178],['n1-chambre1',94,122,12,'La grande chambre a sa porte-fenêtre.',108,137],
  ['n2-cuisine',122,92,6,`Au 2e, un second logement : une seule grande pièce de ${Math.round(K.aires['n2-sejour-cuisine'][0])} m².`,122,95],['n2-repas',282,254,14,'La table, entre l’escalier et les fenêtres.',271,242],['n2-salon',202,172,8,'Le salon, contre le mur de pierre.',199,170],['n2-salle-bain',38,6,20,'La baignoire, sous la fenêtre.',14,345],
  ['combles-chambre2',188,160,11,'Sous le toit, trois chambres.',200,172],['rdc-atelier-bois',318,286,7,'En bas, un atelier pour le métal et le bois.',304,275],['ext-terrasse',150,182,4,'Et la terrasse, face à la vallée.',157,186]].filter(p=>TOUR[p[0]]),DUREE=8,RAD=Math.PI/180,sensPlan=p=>innerHeight>innerWidth?p.slice(5):p.slice(1,3);
let guide=null; // i : plan en cours ; t : avance, de 0 à 1 ; pause ; l, h : regard au départ du plan
function guideDepart(){fermeEntree();ferme();plie();TR.soir=false;if(neige)neiger();document.body.classList.add('guide');$('guide').hidden=false;$('gpos').replaceChildren(...PLANS.map(()=>{const i=document.createElement('i');i.append(document.createElement('b'));return i}));guide={i:-1,t:0};pause(false);$('gpau').focus({preventScroll:true});plan1(0)}
function plan1(i){if(!guide)return;if(i>=PLANS.length){finGuide(true);return}i=Math.max(0,i);const p=PLANS[i],[k,,,g,t]=p,[a,b]=sensPlan(p);guide.i=i;guide.t=0;guide.la=false;pause(false);$('gtxt').textContent=typo(t);[...$('gpos').children].forEach((e,j)=>{e.firstChild.style.width=j<i?'100%':0});
  tour360(k,(calme?b:a)*RAD,null,{pied:true,g:-g*RAD});const s=PLANS[i+1];if(s)setTimeout(()=>{if(guide?.i==i)photo360(s[0]).catch(()=>{})},2500)}
function pause(v=!guide.pause){guide.pause=v;$('gpau').lastChild.textContent=v?'Reprendre':'Pause';$('gpau').querySelector('path').setAttribute('d',v?'M8.5 6l9 6-9 6z':'M9 6v12M15 6v12');if(!v)guide.l=null}
function finGuide(fin){guide=null;document.body.classList.remove('guide');$('guide').hidden=true;arrete();maj();canvas.focus({preventScroll:true});if(TR.k)adresse(TR.k);dit(fin?'À vous : touchez un anneau ou une porte pour avancer':AIDE[2]||'La visite guidée reste dans les infos',7000);AIDE[2]=''}
function pasGuide(){const q=guide,[k,,,g]=PLANS[q.i],b=sensPlan(PLANS[q.i])[1],n=performance.now(),dt=Math.min(.3,(n-(q.n||n))/1000);q.n=n;if(q.pause||TR.va||TR.k!=k||TR.vu!=k)return;if(q.l==null){q.l=E.lacet;q.h=E.tangage;q.t0=q.t}q.t=Math.min(1,q.t+dt/DUREE);
  if(!calme){const u=(q.t-q.t0)/Math.max(.001,1-q.t0),v=u<.15?u*u/.255:u>.85?1-(1-u)**2/.255:(u-.075)/.85;E.lacet=q.l+ecart(b*RAD-q.l)*v;E.tangage=q.h+(-g*RAD-q.h)*v} // départ et arrêt adoucis
  $('gpos').children[q.i].firstChild.style.width=q.t*100+'%';if(q.t==1)plan1(q.i+1)}
$('bgui').onclick=$('egui').onclick=guideDepart;$('gpau').onclick=()=>pause();$('gfin').onclick=()=>finGuide();
// carte d'accueil : à la première ouverture seulement, et pas quand l'adresse mène à un lieu
function fermeEntree(){$('entree').hidden=true;document.body.classList.remove('entree');try{localStorage.setItem('visite-1798','vue')}catch{}}
function ouvreEntree(){let vue_=0;try{vue_=localStorage.getItem('visite-1798')}catch{}if(vue_||VENU)return false;document.body.classList.add('entree');$('entree').hidden=false;return true}
$('eseu').onclick=()=>{fermeEntree();aide(1)};
function boucle(t){requestAnimationFrame(boucle);const dt=Math.min(.05,(t-av)/1000);const brut=t-av;av=t;if(!window.__fige){pas(dt,t);const n=TR.a>=1?Math.max(PLEIN,ratio):ratio;if(n!=R.getPixelRatio()){R.setPixelRatio(n);taille()}const e=empreinte();if(e!=vu0){vu0=e;frais=3}if(frais>0){frais--;REPOS.n=0;rendu()}else if(mode=='marche'&&REPOS.n<REPOS.max&&!document.hidden&&TR.a<=0)repos();photos()
  if(brut<400&&frais>0&&TR.a<1){lent=lent*.96+brut*.04;nd++;if(essai){const plus=ratio>essai[1];if(nd>(plus?90:45)){if(plus){if(lent>19.5)ratio=essai[1]}else if(lent>essai[0]*.92){ratio=essai[1];fixe=true}essai=null;lent=Math.min(lent,27)}}
      else if(!fixe&&lent>27&&ratio>1&&t>6000){essai=[lent,ratio];nd=0;fin=true;ratio=Math.max(1,ratio-.5)}
      else if(!fin&&!leger&&!fixe&&ratio<1.5&&lent<18&&nd>150&&t>9000){fin=true;essai=[lent,ratio];nd=0;ratio=1.5}
      else if(!leger&&lent>33&&nd>90&&t>8000)leger=true}}}
canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();chargement.classList.remove('off');document.body.append(chargement);$('msg').textContent='L’affichage 3D s’est interrompu. Rechargez la page.'});
canvas.addEventListener('webglcontextrestored',()=>{if(performance.now()>6e4||performance.getEntriesByType('navigation')[0]?.type!='reload')location.reload()}); // le navigateur rend l'affichage : on repart au même endroit (adresse de la page), une fois par minute au plus
taille();regle();reg.set(regC);expose();
window.V={pret3d,charge,avance3d,MONTES,E,TR,TU,EXPO,clic,passage,conduis,tete,tour360,quitte,rendu,ombres,soleils,RG,reg,MAQUETTE,repos,REPOS,SC,vers,entreMaquette,choisit,pas,R,S,cam,Z,DY,bascule,avance,touche,hauteur,orb,maj,recadre,J,K,T,salles,get theme(){return theme},get ici(){return ici},neige:v=>{if(v!=neige)neiger()}};
requestAnimationFrame(t=>{av=t;boucle(t)});
// la photo d'abord, seule sur la connexion ; la maison vient ensuite, derrière elle : en entier sur un ordinateur, l'étage où l'on est sur un téléphone ou en données réduites
if(DEBUT){await tour360(DEBUT,true);TR.a=1}
if(TR.on&&!calme&&!VENU){const[d,f]=[innerWidth<innerHeight?.47:.42,0],l=E.lacet;E.lacet+=d;conduis(l+f,E.tangage,8)} // la vue tourne d'elle-même un moment : on comprend que l'on peut regarder autour ; elle finit sur la fenêtre, qu'un téléphone debout ne montrerait pas d'emblée
if(!TR.on){await charge('A');vers('A',...J.views.A[0].slice(1))}
chargement.classList.add('off');if(MAQ)$('bmaq').click();else ouvreEntree();setTimeout(()=>chargement.remove(),900);
if(!ECO)charge(zoneDe());if(!tactile&&!ECO){for(const z of'ABCGN')if(J.geo[z]&&!MONTES.has(z)&&chantier!=z&&!A_MONTER.includes(z))A_MONTER.push(z)}
if(J.tours?.leger)for(const k in TOUR)await legere(k).catch(()=>{});
