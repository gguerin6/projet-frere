"""Assemble l'application autonome dans standalone/site (généré), après donnees.py. Sans Blender.
Usage : python3 pipeline/web.py"""
import glob,json,re,shutil,sys
from PIL import Image
from sortie import *
import herbe,textures
Image.MAX_IMAGE_PIXELS=None
PLAGE=lambda nom:4. if (nom[1:] if nom[0]=='A' else G['dyns'][nom[1:]]['zone'] if nom[1:] in G['dyns'] else nom[1]) in 'XN' else 2.  # PLAGES de lumiere.py, PLAGE de app.js
SITE=RACINE+'/standalone/site/';O=SITE
buf=bytearray();parts=[]
def put(a):
    while len(buf)%4: buf.append(0)
    o=len(buf);buf.extend(a.tobytes());return o
# classe d'affichage de chaque objet : '' gros oeuvre et menuiseries, 'm' mobilier et équipements,
# 's' matériel de ski, 'r' coin du bois et rangements du fond de l'atelier : retirés par les autres usages (building.json, local_evolutif, retire et fond),
# 'v' environs, au-delà de la maquette : seulement en marchant
MEUBLES={'mobilier','electromenager','sanitaire','equipement','decoration','eclairage','vehicule','revetement'}
SKIS={'rdc-ratelier-skis','rdc-seche-chaussures'};FOND=set(json.load(open(RACINE+'/core/data/building.json',encoding='utf-8'))['local_evolutif']['fond'])
def classes(noms,fiches,objets):
    c=[]
    for n in noms:
        k=fiches[n]['categorie'];b=n.split('--')[0]
        v=re.fullmatch(r'ext-(?:neige-)?voisins?-(?:-toit-)?(\d)',n)  # maisons voisines : une classe chacune, pour écarter celle qui masque la maquette
        c.append('v'+v[1] if v else 'v' if 'environs' in b else '' if k not in MEUBLES else 's' if b in SKIS else 'r' if b in FOND else 'm')
    return np.array(c,object)
def emit(name,o,L,L2=None): # L2 : lumière du vantail dans son autre position
    P=np.c_[o['P'][:,0],o['P'][:,2],-o['P'][:,1]].astype('f4');N=np.c_[o['N'][:,0],o['N'][:,2],-o['N'][:,1]]
    mi=o['mi'][o['tp']];gr=np.array([str(g) for g in o['grp']]) if o['grp'] is not None else None
    gt=gr[o['tp']] if gr is not None else np.array(['']*len(mi));ct=CLASSE[o['ob'][o['tp']]]
    for a,g,q in sorted({(int(a),g,q) for a,g,q in zip(mi,gt,ct)}):
        T=o['T'][(mi==a)&(gt==g)&(ct==q)];l=T.ravel();mm=o['mats'][a]
        cols=[np.round(P[l],4),np.round(N[l],2),np.round(o['u0'][l],4)]
        if o['u1'] is not None: cols.append(o['u1'][l])
        K=np.ascontiguousarray(np.concatenate(cols,1).astype('f4'));_,ix,inv=np.unique(K.view(np.dtype((np.void,K.shape[1]*4))).ravel(),return_index=True,return_inverse=True);inv=inv.ravel()
        n=len(ix);d=dict(z=name,g=g,q=q,m=mm,n=n,p=put(P[l][ix]),k=put(np.c_[np.round(N[l][ix]*127),np.zeros(n)].astype('i1')))
        u=o['u0'][l][ix].copy()
        if mm in MAT and 'map' in MAT[mm] or 'nmap' in MAT.get(mm,{}): u-=np.floor(u.min(0))
        d['u']=put(u.astype('f4'))
        if o['u1'] is not None: d['v']=put((np.clip(o['u1'][l][ix],0,1)*65535+.5).astype('u2'))
        for cle,V in (('l',L),('l2',L2)):
            if V is None: continue
            # moyenne par position+normale (coins confondus)
            K2=np.ascontiguousarray(np.round(np.c_[P[l],N[l]],3).astype('f4'));_,j2=np.unique(K2.view(np.dtype((np.void,24))).ravel(),return_inverse=True);j2=j2.ravel()
            c=np.bincount(j2);S=np.stack([np.bincount(j2,V[l][:,k])/c for k in range(3)],1)[j2][ix]
            if mm.startswith('ph:'): S=np.maximum(S,(np.percentile(S,75,axis=0)*.75 if 'shelves' in mm else np.median(S,0)*.3))
            d[cle]=put(np.c_[np.sqrt(np.clip(S/PLAGE(name),0,1))*255+.5,np.zeros(n)].astype('u1'))
        d['i']=put(inv.astype('u2' if n<65536 else 'u4'));d['c']=len(inv);d['w']=2 if n<65536 else 4;parts.append(d)

lire=lambda f: json.load(open(RACINE+'/'+f,encoding='utf-8'))
G=lire_geometrie();MAT=G['MAT'];EXPO=lire('core/lighting/expositions.json')|{'dehors':[dehors_vu('ete'),dehors_vu('hiver')],'paysage':[1/PAYSAGE['ete'],1/PAYSAGE['hiver']]};LUM=lire_lumiere(G);PORTES=lire_portes(G)
OBJETS={o['id']:o for o in lire('core/generated/objets.json')['objets']};assert set(G['noms'])>=set(OBJETS)-set(G['OBJ']),'relancer donnees.py'
CLASSE=classes(G['noms'],G['OBJ'],OBJETS)
shutil.rmtree(O,ignore_errors=True);os.makedirs(O+'i')
for k,o in G['obj'].items(): emit(k,o,LUM.get(k),PORTES.get(k[1:],{}).get('l') if k[0]=='D' else None)
touffes,brins,carres=herbe.touffes(G,LUM,RACINE+'/core/lighting/LX.webp');HERBE=dict(n=len(touffes),p=put(touffes),b=put(brins),c=carres)  # herbe en relief autour de la maison
TRANCHE=24<<20;BIN=[f'maison{"" if i==0 else f"-{i+1}"}.bin' for i in range(-(-len(buf)//TRANCHE))]  # en tranches : une page claude.ai n'accepte aucun fichier de plus de 32 Mo
for i,f in enumerate(BIN): open(O+f,'wb').write(buf[i*TRANCHE:(i+1)*TRANCHE])
mats={}
used={p['m'] for p in parts}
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
for t in sorted(tx): Image.open(textures.image(t,MAT)).save(nom(t,'webp'),quality=80 if t.endswith('_n') else 82,method=5)
shutil.copy(RACINE+'/assets/textures/projet_arbres/hiver.webp',nom('arbres_hiver','webp'))  # arbres isolés sous la neige, chargés à la demande
for z in 'ABCGXN': shutil.copy(RACINE+f'/core/lighting/L{z}.webp',nom('L'+z,'webp'))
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
for f,k in(('ete','ciel'),('hiver','ciel_n')): shutil.copy(RACINE+f'/assets/paysage/{f}.jpg',nom(k,'jpg'))  # lointain réel, dessiné par paysage.py ; l'hiver n'est chargé qu'à la demande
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
sz2=sum(os.path.getsize(O+v) for k,v in idx.items() if k not in('ciel_n','arbres_hiver') and not re.fullmatch('P[GABC]',k))+len(buf)  # chargés après coup : l'hiver et la lumière des portes
photos={os.path.basename(p)[:-5]:'photos/'+os.path.basename(p) for p in sorted(glob.glob(RACINE+'/core/lighting/photos/*.webp'))}  # images calculées aux points de vue (photos.py)
for k,p in photos.items(): # et sa petite version, pour la liste des pièces et le téléphone tenu debout
    os.makedirs(O+'photos',exist_ok=True);shutil.copy(RACINE+'/core/lighting/photos/'+k+'.webp',O+p);Image.open(O+p).convert('RGB').resize((400,225),Image.LANCZOS).save(O+p[:-5]+'-p.webp',quality=78,method=5)
# vues à 360 degrés déjà calculées (tours.py) : lieu, altitude de l'œil, première direction, et passages d'un point à l'autre
TD=lire('core/data/tours.json');f=RACINE+'/core/lighting/tours/tours.json';faits=json.load(open(f)) if os.path.exists(f) else {};tours=dict(points={},liens=[])
for q in TD['points']:
    if faits.get(q['id'],[0,0])[:2]!=q['lieu']: print('sans vue à 360 degrés :',q['id']);continue
    tours['points'][q['id']]=dict(n=q['nom'],z=q['zone'],p=q['lieu'],o=faits[q['id']][2],v=q['vers'],**(dict(e=faits[q['id']][3]) if len(faits[q['id']])>3 else {}));os.makedirs(O+'tours',exist_ok=True)
    for e in('','-p'): shutil.copy(RACINE+f"/core/lighting/tours/{q['id']}{e}.webp",O+'tours/')
noms={q['id']:q['nom'] for q in TD['points']}
tours['liens']=[[q['de'],q['a'],*(e or noms[k] for e,k in zip(q.get('etiquettes',(None,None)),(q['de'],q['a']))),q['aller'],q['retour'],q['par']] for q in TD['passages'] if q['de'] in tours['points'] and q['a'] in tours['points']]
fz=lire('core/data/building.json')['enveloppe_info']['faitage_exterieur_z']['valeur']
json.dump(dict(bin=BIN,photos=photos,tours=tours,lum=lum,expo=EXPO,toit=[round(float(G['ridge']),3),round(float(G['sl']),3),fz],images=dict(sorted(idx.items())),poids=sz2,parts=parts,mats=mats,special=sp,lampes=lampes,herbe=HERBE,dyns=dy,solids=sol,floors=fl,views=G['VIEWS'],rooms=G['ROOMS'],ids=G['ROOM_IDS'],zh=G['ZH']),open(O+'maison.json','w',encoding='utf-8'),separators=(',',':'),ensure_ascii=False)
K=lire('core/generated/calques.json');json.dump({**{k:K[k] for k in('themes','aires')},'indicateurs':lire('core/generated/indicateurs.json')['tableaux']},open(O+'calques.json','w',encoding='utf-8'),separators=(',',':'),ensure_ascii=False)
json.dump(live,open(RACINE+'/standalone/src/images.json','w',encoding='utf-8',newline='\n'),indent=0)
for f in('index.html','app.js'): shutil.copy(RACINE+'/standalone/src/'+f,O+f)
print('application :',O,sz2>>20,'Mo,',len(parts),'lots,',sum(p['c'] for p in parts)//3,'triangles')
