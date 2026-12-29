"""Assemble l'application autonome dans standalone/site (généré), après donnees.py. Sans Blender. Le nouveau site est préparé à part et prend la place de l'ancien
une fois complet : un visiteur ne tombe jamais sur un site à moitié écrit, et une erreur laisse l'ancien en place.
Usage : python3 pipeline/web.py                   assemble standalone/site
        python3 pipeline/web.py --vers <dossier>  essai : écrit ailleurs, sans toucher à standalone
        --sans-vieilles-vues                      retire aussi les vues à 360 degrés de l'ancien modèle, gardées sinon
Ce qui est périmé n'entre pas dans la visite, et c'est dit à la fin : neige ou lumière des portes calculées pour une autre géométrie, images fixes de l'ancien modèle (releve.py).
La lumière d'un étage, elle, est indispensable : périmée, elle arrête tout."""
import collections,concurrent.futures,glob,hashlib,json,re,shutil,sys
from PIL import Image
from sortie import *
import cube360,herbe,maillage,meubles,releve,textures
Image.MAX_IMAGE_PIXELS=None
ESSAI=sys.argv[sys.argv.index('--vers')+1].rstrip('/')+'/' if '--vers' in sys.argv else None
SITE=ESSAI or RACINE+'/standalone/site/';O=RACINE+'/.cache/site.neuf/' if not ESSAI else ESSAI
lire=lambda f: json.load(open(RACINE+'/'+f,encoding='utf-8'))
G=lire_geometrie();MAT=G['MAT'];EXPO=lire('core/lighting/expositions.json')|{'dehors':[dehors_vu('ete'),dehors_vu('hiver')],'paysage':[1/PAYSAGE['ete'],1/PAYSAGE['hiver']]};LUM=lire_lumiere(G,facultatif='N');PORTES=lire_portes(G)
SANS='' if 'DN' in LUM else 'N';ZONES=[z for z in 'GABCXN' if z not in SANS];A_SAVOIR=['neige absente : sa lumière date d\'une autre géométrie (bake.py N, lumiere.py N)'] if SANS else [];RELEVES=releve.Releves(G);PERIMEES=collections.defaultdict(dict)
if any(z not in {G['dyns'][k]['zone'] for k in PORTES} for z in 'GABC'): A_SAVOIR.append('lumière des portes absente aux étages '+' '.join(z for z in 'GABC' if z not in {G['dyns'][k]['zone'] for k in PORTES})+' : ouvrir une porte n\'y change que les ombres (bake_local.py portes)')
OBJETS={o['id']:o for o in lire('core/generated/objets.json')['objets']};assert set(G['noms'])>=set(OBJETS)-set(G['OBJ']),'relancer donnees.py'
CLASSE=maillage.classes(G['noms'],G['OBJ'],set(lire('core/data/building.json')['local_evolutif']['fond']))
shutil.rmtree(O,ignore_errors=True);os.makedirs(O+'i')
def empreinte(*L): h=hashlib.sha1();[h.update(open(O+f,'rb').read()) for f in L];return '?'+h.hexdigest()[:8]  # ajoutée à chaque adresse : un navigateur ne garde jamais un ancien fichier à côté des nouveaux
MEU=meubles.pretes(G)  # grands meubles éclairés par leur propre carte
def bin_(f,b): c=maillage.compresse(b);open(O+f,'wb').write(c);return dict(f=f+empreinte(f),o=len(b),t=len(c))  # nom, octets une fois ouvert, octets à recevoir
GEO_={z:([],bytearray()) for z in ZONES}  # un fichier par étage (maillage.py) : l'application monte la maison étage par étage
for z,f,c in maillage.lots(G,LUM,PORTES,CLASSE,SANS,MEU): e,b=maillage.code(c);GEO_[z][0].append(f|e);GEO_[z][1].extend(b)
geo={z:bin_(f'maison-{z}.bin',bytes(b))|dict(parts=L) for z,(L,b) in GEO_.items()}
touffes,brins,carres=herbe.touffes(G,LUM,RACINE+'/core/lighting/LX.webp');HERBE=dict(n=len(touffes),c=carres)|bin_('herbe.bin',touffes.tobytes()+brins.tobytes())  # herbe en relief autour de la maison
mats={}
used={p['m'] for g in geo.values() for p in g['parts']}
tx=set()
for m in used|{'verre','miroir'}:
    M=MAT[m];r=dict(col=[round(float(c),4) for c in M['col'][:3]],rough=M['rough'],metal=M['metal'])
    for a in('kind','emit','ns'):
        if M.get(a) not in('',0,None) : r[a]=M[a]
    for a in('map','nmap'):
        if a in M: r[a]=M[a];tx.add(M[a])
    if m in BOIS: # même retenue que dans les images calculées
        a=np.asarray(Image.open(textures.image(M['map'],MAT)).convert('RGB').resize((64,64),Image.BOX),'f4')/255;c=textures.s2l(a).mean((0,1))*r['col'];r['col']=[round(float(v),4) for v in r['col']*(c.max()-(c.max()-c)*BOIS[m])/c]
    if m in ACCORD: r['col']=[round(c*ACCORD[m],4) for c in r['col']]
    r['rough']=ACCORD_RUGOSITE.get(m,r['rough'])
    mats[m]=r
live=lire('standalone/src/images.json');num=max(int(v[2:].split('.')[0]) for v in live.values());idx={}
def nom(k,ext):
    global num
    if k not in live: num+=1;live[k]=f'i/{num}.{ext}';print('nouvelle image',live[k])
    idx[k]=live[k];return O+live[k]
for t in sorted(tx): Image.open(textures.image(t,MAT)).save(nom(t,'webp'),quality=(72 if t.endswith('_n') else 76) if t.startswith(('projet_moellon','projet_pierre')) else 80 if t.endswith('_n') else 92 if t in textures.GRANDS and t[7:] in ('parquet','chene','lambris') else 82,method=5)
if not SANS: shutil.copy(RACINE+'/assets/textures/projet_arbres/hiver.webp',nom('arbres_hiver','webp'))  # arbres isolés sous la neige, chargés à la demande
for z in ZONES: shutil.copy(RACINE+f'/core/lighting/L{z}.webp',nom('L'+z,'webp'))
for f in[f'{n}{k[1:]}' for k in MEU for n in'MR']:  # leur lumière, et le relief de leurs étoffes quand il est là (meubles.py --plis)
    if os.path.exists(RACINE+f'/core/lighting/{f}.webp'): shutil.copy(RACINE+f'/core/lighting/{f}.webp',nom(f,'webp'))
lum={} # autour de chaque porte, rectangles de la carte de lumière : x, y, largeur, hauteur, puis place dans l'image P<étage>, qui donne leur lumière dans l'autre position
for z in 'GABC':
    F=[]
    for k,q in PORTES.items():
        if G['dyns'][k]['zone']==z and 'r' in q:
            lum[k]=q['r'].tolist();F+=[(r,q['p'][i-r[2]*r[3]:i].reshape(r[3],r[2],3)) for r,i in zip(lum[k],np.cumsum([r[2]*r[3] for r in lum[k]]))]
    if not F: continue
    W=max(1024,*(r[2] for r,_ in F));x=y=h=0
    for r,_ in sorted(F,key=lambda f:-f[0][3]): # en étagères, des plus hauts aux plus bas
        if x+r[2]>W: x=0;y+=h;h=0
        r+=[x,y];x+=r[2];h=max(h,r[3])
    im=np.zeros((y+h,W,3),'u1')
    for (_,_,w,h_,x,y),p in F: im[y:y+h_,x:x+w]=p
    Image.fromarray(im[::-1]).save(nom('P'+z,'webp'),lossless=True,quality=100,method=5)  # première ligne en bas, comme les cartes
for f,k in(('ete','ciel'),('hiver','ciel_n'))[:1 if SANS else 2]: shutil.copy(RACINE+f'/assets/paysage/{f}.jpg',nom(k,'jpg'))  # lointain réel, dessiné par paysage.py ; l'hiver n'est chargé qu'à la demande
r3=lambda v:[round(float(q),3) for q in v]
VD=json.load(open(RACINE+'/core/lighting/vitres.json'))  # vitre dépolie : clarté des deux côtés, puis 1 au soleil, où elle suit l'exposition du dehors
sp=[dict(k=s['kind'],z=s['zone'],d=s.get('dyn'),f=[*vitre_depolie(s,VD),int(s['zone']=='G')] if s.get('frost') else 0,P=[r3((p[0],p[2],-p[1])) for p in s['P']]) for s in G['specials']]
# lampes de scene.py, visibles seulement dans les reflets et les miroirs : étage, position, côtés (ou rayon et 0), clarté telle que Cycles la calcule (puissance / pi x surface) ;
# sans les spots, dont le faisceau dirigé ne se voit que de dessous
lampes=[['GABC'[('rdc','n1','n2','combles').index(q['objet'].split('-')[0])],*r3((q['p'][0],q['p'][2],-q['p'][1])),*r3(s:=q['size'] if q['kind']=='area' else (q['size'],0)),
    *r3(np.array(q['col'])*q['power']*.1375/np.pi/(s[0]*s[1] if s[1] else 4*np.pi*s[0]**2))] for q in G['lights'] if q['kind']!='spot']
dy={k:dict(z=d['zone'],p=r3((d['pivot'][0],d['pivot'][2],-d['pivot'][1])),a=d['ang'],o=bool(d['open']),**({'q':d['paire']} if d.get('paire') else {}),**({'gl':r3((d['glisse'][0],0,-d['glisse'][1]))} if d.get('glisse') else {})) for k,d in G['dyns'].items()}
MURS={'mur-exterieur','cloison'}  # septième valeur : paroi pleine et haute, cache les miroirs situés derrière
sol=[[*(round(float(v),3) for v in s),*([1] if G['OBJ'][G['noms'][o] if not isinstance(o,str) else o]['categorie'] in MURS and s[5]-s[4]>1.8 else [])] if not isinstance(s,dict) else dict(door=s['door'],r=[round(float(v),3) for v in s['r']]) for s,o in zip(G['solids'],G['solids_ob'])]
fl=[[v if isinstance(v,str) else round(float(v),3) for v in f] for f in G['floors']]
tailles={k:os.path.getsize(O+v) for k,v in idx.items()}  # octets à recevoir, image par image : l'application en tire la part déjà arrivée d'un étage
sz2=sum(v for k,v in tailles.items() if k not in('ciel_n','arbres_hiver') and not re.fullmatch('P[GABC]',k))+sum(g['t'] for g in geo.values())  # chargés après coup : l'hiver et la lumière des portes
photos={os.path.basename(p)[:-5]:'photos/'+os.path.basename(p) for p in sorted(glob.glob(RACINE+'/core/lighting/photos/*.webp'))}  # images calculées aux points de vue (photos.py)
for k,q in{k:RELEVES.juge('photos/'+k,k[0],RACINE+f'/core/lighting/photos/{k}.webp') for k in photos}.items(): # celles de l'ancien modèle restent dehors
    if q: photos.pop(k);PERIMEES['images fixes de l\'ancien modèle, laissées de côté'][k]=', '.join(q[:6])+(' …' if len(q)>6 else '')
for k,p in photos.items(): # et sa petite version, pour la liste des pièces et le téléphone tenu debout
    os.makedirs(O+'photos',exist_ok=True);shutil.copy(RACINE+'/core/lighting/photos/'+k+'.webp',O+p);Image.open(O+p).convert('RGB').resize((400,225),Image.LANCZOS).save(O+p[:-5]+'-p.webp',quality=78,method=5)
# vues à 360 degrés déjà calculées (tours.py) : lieu, altitude de l'œil, première direction, et passages d'un point à l'autre
TD=lire('core/data/tours.json');f=RACINE+'/core/lighting/tours/tours.json';faits=json.load(open(f)) if os.path.exists(f) else {};tours=dict(points={},liens=[])
def vue360(a): # vue entière, recopiée telle quelle, et version légère, faces de 384 points, montrée tout de suite en attendant l'autre (cube360.py)
    f,g=a;F,e=cube360.lit(f)
    if cube360.bout_a_bout(f): shutil.copy(f,g+'.webp')
    else: cube360.ecrit(F,g+'.webp',e,90,4)  # bande d'avant, déjà compressée une fois : qualité un peu au-dessus, 43 à 53 dB d'écart avec elle, rien de visible
    cube360.ecrit([np.asarray(Image.fromarray(v).resize((384,384),Image.LANCZOS)) for v in F],g+'-l.webp',e,72,5)
VUES=[]
for q in TD['points']:
    f=RACINE+f"/core/lighting/tours/{q['id']}"
    if faits.get(q['id'],[0,0])[:2]!=q['lieu'] or not os.path.exists(f+'.webp'): A_SAVOIR.append(f"pas de vue à 360 degrés : {q['id']}");continue
    if vieux:=RELEVES.juge('tours/'+q['id'],q['zone'],f+'.webp'):
        PERIMEES['vues à 360 degrés de l\'ancien modèle, '+('retirées' if '--sans-vieilles-vues' in sys.argv else 'gardées')][q['id']]=', '.join(vieux[:6])+(' …' if len(vieux)>6 else '')
        if '--sans-vieilles-vues' in sys.argv: continue
    tours['points'][q['id']]=dict(n=q['nom'],z=q['zone'],p=q['lieu'],o=faits[q['id']][2],v=q['vers'],**(dict(c=q['caps']) if q.get('caps') else {}),**(dict(t=q['debout']) if 'debout' in q else {}),**(dict(d=1) if q.get('depart') else {}),**(dict(e=faits[q['id']][3]) if len(faits[q['id']])>3 else {}));os.makedirs(O+'tours',exist_ok=True)
    for d in('','soir/','hiver/','soir-hiver/'): # soir, dehors sous la neige, et les deux à la fois : mêmes noms dans un dossier à part, quand ces vues existent et montrent le modèle
        f=RACINE+f"/core/lighting/tours/{d}{q['id']}"
        if not os.path.exists(f+'.webp'): continue
        if d and (vieux:=RELEVES.juge(f"tours/{d}{q['id']}",q['zone'],f+'.webp')): PERIMEES[f'vues à 360 degrés ({d[:-1]}) de l\'ancien modèle, retirées'][q['id']]=', '.join(vieux[:6])+(' …' if len(vieux)>6 else '');continue
        os.makedirs(O+'tours/'+d,exist_ok=True);shutil.copy(f+'-p.webp',O+'tours/'+d);VUES.append((f+'.webp',O+f"tours/{d}{q['id']}"));tours['leger']=1
        if d: tours.setdefault(d[:-1],[]).append(q['id'])
with concurrent.futures.ThreadPoolExecutor(4) as x: list(x.map(vue360,VUES))
tours['v']=empreinte(*sorted(os.path.relpath(f,O).replace('\\','/') for f in glob.glob(O+'tours/**/*.webp',recursive=True)))
noms={q['id']:q['nom'] for q in TD['points']}
tours['liens']=[[q['de'],q['a'],*(e or noms[k] for e,k in zip(q.get('etiquettes',(None,None)),(q['de'],q['a']))),q['aller'],q['retour'],q['par']] for q in TD['passages'] if q['de'] in tours['points'] and q['a'] in tours['points']]
fz=lire('core/data/building.json')['enveloppe_info']['faitage_exterieur_z']['valeur']
json.dump(dict(accord=lire('core/lighting/accord.json') if os.path.exists(RACINE+'/core/lighting/accord.json') else {},geo=geo,pas=[maillage.PAS_P,maillage.PAS_U],photos={k:p+empreinte(p) for k,p in photos.items()},tours=tours,lum=lum,expo=EXPO,toit=[round(float(G['ridge']),3),round(float(G['sl']),3),fz],images={k:v+empreinte(v) for k,v in sorted(idx.items())},tailles=tailles,poids=sz2,mats=mats,special=sp,lampes=lampes,herbe=HERBE,dyns=dy,solids=sol,floors=fl,views=G['VIEWS'],rooms=G['ROOMS'],ids=G['ROOM_IDS'],zh=G['ZH']),open(O+'maison.json','w',encoding='utf-8'),separators=(',',':'),ensure_ascii=False)
K=lire('core/generated/calques.json');json.dump({**{k:K[k] for k in('themes','aires')},'indicateurs':lire('core/generated/indicateurs.json')['tableaux']},open(O+'calques.json','w',encoding='utf-8'),separators=(',',':'),ensure_ascii=False)
if not ESSAI: json.dump(live,open(RACINE+'/standalone/src/images.json','w',encoding='utf-8',newline='\n'),indent=0)
shutil.copy(RACINE+'/standalone/src/app.js',O+'app.js');s=open(O+'app.js',encoding='utf-8').read();h=open(RACINE+'/standalone/src/index.html',encoding='utf-8').read();v=empreinte('maison.json','calques.json')
# la page demande d'avance ce qui se suivrait sinon l'un après l'autre : three.js, maison.json, puis la première photo, en version légère
CDN=json.loads(re.search(r'<script type="importmap">(.*?)</script>',h)[1])['imports'];P=[k for k,q in tours['points'].items() if q['z']=='A'];P=[next((k for k in P if tours['points'][k].get('d')),P[0])] if P else []
avant=''.join(f'<link rel="modulepreload" href="{CDN[m] if m in CDN else CDN["three/addons/"]+m[13:]}">' for m in re.findall(r"^import .*? from '(three[^']*)'",s,re.M))
avant+=''.join(f'<link rel="preload" as="fetch" crossorigin href="{f}">' for f in('maison.json'+v,'calques.json'+v,*(f"tours/{k}-l.webp{tours['v']}" for k in P)))
for a,b in(('<html lang="fr">',f'<html lang="fr" data-empreinte="{v}">'),('</head>',avant+'\n</head>'),('src="app.js"','src="app.js'+empreinte('app.js')+'"')): assert h.count(a)==1,a;h=h.replace(a,b)
open(O+'index.html','w',encoding='utf-8',newline='\n').write(h)
if not ESSAI: # l'ancien site ne s'en va qu'une fois le nouveau complet
    V=RACINE+'/.cache/site.vieux';shutil.rmtree(V,ignore_errors=True)
    if os.path.exists(SITE): shutil.move(SITE[:-1],V)
    shutil.move(O[:-1],SITE[:-1]);shutil.rmtree(V,ignore_errors=True)
if not ESSAI: RELEVES.enregistre()
for a in A_SAVOIR: print('À SAVOIR',a)
for quoi,Q in PERIMEES.items():
    for raison in dict.fromkeys(Q.values()): print('À SAVOIR',quoi,':',' '.join(k for k,v in Q.items() if v==raison),'(',raison,')')
L=[p for g in geo.values() for p in g['parts']];print('application :',SITE,round(sz2/1e6,1),'Mo pour toute la maison, dont',round(sum(g['t'] for g in geo.values())/1e6,1),'de géométrie ;',len(L),'lots,',sum(p['c'] for p in L)//3,'triangles')
