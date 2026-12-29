"""Lecture et écriture de la géométrie intermédiaire (numpy seulement, sans Blender)."""
import hashlib,json,os,zipfile,io
import numpy as np
RACINE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEO=RACINE+'/core/geometry/geometrie.npz'
def _j(v):
    if isinstance(v,dict): return {k:_j(x) for k,x in v.items()}
    if isinstance(v,(list,tuple)): return [_j(x) for x in v]
    if isinstance(v,(bool,int,str)) or v is None: return v
    return float(v)
def npz(chemin,tab):
    """npz compressé reproductible (dates figées) ; remplacé d'un coup, jamais lisible à moitié écrit"""
    os.makedirs(os.path.dirname(chemin),exist_ok=True)
    with zipfile.ZipFile(chemin+'.tmp','w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for k in sorted(tab):
            b=io.BytesIO();np.lib.format.write_array(b,np.ascontiguousarray(tab[k]),allow_pickle=False)
            i=zipfile.ZipInfo(k+'.npy',(2026,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o644<<16;z.writestr(i,b.getvalue())
    os.replace(chemin+'.tmp',chemin)
def ecrire_geometrie(G):
    if os.path.exists(GEO): # les images calculées avec la géométrie que l'on remplace sont d'abord notées avec elle (releve.py) : seules celles des étages changés se périment
        try: import releve;releve.note_tout()
        except Exception as e: print('images non relevées :',e)
    tab={};meta={k:v for k,v in G.items() if k!='obj'};meta['obj']={}
    for k,o in G['obj'].items():
        meta['obj'][k]=dict(mats=o['mats'],grp=sorted(set(o['grp'])) if o['grp'] else None)
        gi=meta['obj'][k]['grp']
        for a in('P','N','u0','u1','T','tp','mi','ob'):
            if o[a] is not None: tab[f'{k}|{a}']=o[a]
        if gi: tab[f'{k}|grp']=np.array([gi.index(g) for g in o['grp']],'u1')
    tab['meta']=np.frombuffer(json.dumps(_j(meta),ensure_ascii=False).encode(),'u1')
    npz(GEO,tab);print('géométrie :',GEO,os.path.getsize(GEO)>>20,'Mo')
def lire_geometrie(chemin=GEO):
    z=np.load(chemin);G=json.loads(z['meta'].tobytes().decode())
    for k,o in G['obj'].items():
        gi=o['grp'];o['grp']=None;o['u1']=None
        for a in('P','N','u0','u1','T','tp','mi','ob'):
            if f'{k}|{a}' in z: o[a]=z[f'{k}|{a}']
        if gi: o['grp']=np.array(gi,object)[z[f'{k}|grp']]
    return G
BOIS=dict(parquet=.92,lambris=.88,panne=.88,chenefonce=.85,chene=.93,bois_ext=.93,bardage=.93,volet=.93)  # saturation gardée : les photos d'origine des bois sont un peu trop vives
# accord de la visite avec les images calculées, mesuré matière par matière : couleur (la laine d'un tapis se fait de l'ombre, les ondes d'une tôle s'éclairent l'une l'autre), rugosité
ACCORD=dict(berbere=.56,granit=1.25,tole=1.2,skis=1.15,auto2=1.35,coco=1.05);ACCORD_RUGOSITE=dict(laquev=.5,noirmat=.62)
PAYSAGE=dict(ete=1.,hiver=.25)  # valeur écrite dans l'image du lointain pour une clarté de 1 : la neige au soleil dépasse 2, elle serait toute blanche dans une image à 8 bits
def dehors_vu(saison):
    """exposition du dehors vu de l'intérieur, tous les 30 degrés depuis le nord, en tournant vers l'ouest : clair sans être brûlé. Un paysage à contre-jour
    est plus sombre : on l'expose davantage, comme le ferait un photographe. Mesurée sur le panorama, entre 14 degrés sous l'horizon et 14 au-dessus"""
    from PIL import Image
    a=np.asarray(Image.open(RACINE+f'/assets/paysage/{saison}.jpg').convert('RGB').resize((720,448),Image.BOX),'f4')/255;a=np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)/PAYSAGE[saison]
    el=np.interp((np.arange(448)+.5)/448,(0,.10,.92,1),(90,50,-35,-90));q=np.log(np.maximum(a[abs(el)<14]@np.array((.2126,.7152,.0722),'f4'),1e-3)).mean(0);T=[]
    for k in range(12):
        d=((np.arange(720)+.5)/720-(.25-k/12)+.5)%1-.5;w=np.where(abs(d)<1/6,np.cos(d*3*np.pi)**2,0)
        T.append(round(float(np.clip(2.6*(.34/np.exp((q*w).sum()/w.sum()))**.7,1.3*PAYSAGE[saison]**.5,3.4)),2))
    return T
def cle_vitre(s):
    """repère d'une vitre dépolie dans core/lighting/vitres.json : étage et milieu"""
    return s['zone']+' '+' '.join(f'{v:.2f}' for v in np.mean(s['P'],0))
def vitre_depolie(s,L,k=np.array((1.14,1.17,1.22))):
    """clarté d'une vitre dépolie vue de devant et de derrière, d'après la lumière reçue de chaque côté : même verre que givree() dans photos.py ;
    k : accord mesuré sur les images (porte d'entrée et salle de bains du 2e), où ces vitres sont un peu plus claires et plus froides"""
    d,q=(np.array(v) for v in L[cle_vitre(s)]);return [(k*(.55*np.array((.92,.95,.95))*b+.45*np.array((.85,.89,.89))*a)).round(4).tolist() for a,b in((d,q),(q,d))]
def empreinte_forme(z,G):
    """résume les formes d'un étage, sommet par sommet : la lumière enregistrée est rangée dans leur ordre et ne vaut que pour elles. Notée par lumiere.py dans D<étage>.npz"""
    h=hashlib.sha256()
    for k in sorted(G['obj']):
        if (k[1:] if k[0]=='A' else G['dyns'][k[1:]]['zone'] if k[1:] in G['dyns'] else k[1])==z:
            for a in('P','T','u1'):
                if G['obj'][k].get(a) is not None: h.update(np.round(G['obj'][k][a],4).tobytes())
    return h.hexdigest()[:16]
def empreinte_lumiere(z,G):
    """résume la carte de lumière et les portes d'un étage : portes.npz ne vaut que pour elles"""
    h=hashlib.sha256(open(RACINE+f'/core/lighting/L{z}.webp','rb').read())
    for k in sorted(G['dyns']):
        if G['dyns'][k]['zone']==z: h.update(json.dumps(_j(G['dyns'][k]),sort_keys=True).encode());h.update(G['obj']['D'+k]['P'].tobytes())
    return h.hexdigest()[:16]
def bouts_de_metal(o,L,MAT):
    """vantail à cadre de métal : l'attache d'une poignée n'a de points de mesure qu'à ses deux bouts, enfouis dans le verre et dans la barre, et serait noire. Un point bien plus sombre
    que le reste du même métal prend la lumière des points clairs les plus proches ; o : objet, L : lumière de ses sommets"""
    from scipy.spatial import cKDTree
    L=np.array(L);Y=L@np.array((.2126,.7152,.0722));T=o['T'].reshape(-1,3);m=np.asarray(o['mi'])[o['tp']]
    for i,n in enumerate(o['mats']):
        v=np.unique(T[m==i]) if MAT.get(n,{}).get('metal',0)>.5 else []
        if len(v)<8: continue
        noir=Y[v]<.25*np.median(Y[v]);c=v[~noir]
        if noir.any() and len(c): d,j=cKDTree(o['P'][c]).query(o['P'][v[noir]],k=min(8,len(c)));w=1/(d.reshape(len(d),-1)+.005);L[v[noir]]=(L[c][j.reshape(len(d),-1)]*w[...,None]).sum(1)/w.sum(1)[:,None]
    return L
def sans_taches(r,p):
    """bandes étroites (montant de porte, chant, plinthe) : quelques points de large, donc rien pour y débruiter la lumière, et des taches tout du long.
    Chaque point y prend la moyenne de ses voisins de même clarté, dans la longueur ; r : rectangles (x, y, largeur, hauteur), p : leurs couleurs à la suite"""
    p=p.copy();i=0
    for _,_,w,h in r:
        n=w*h
        if min(w,h)<=14 and max(w,h)>=24:
            q=p[i:i+n].reshape(h,w,3).astype('f4');q=q if h>w else q.transpose(1,0,2);e=np.arange(len(q))
            for _ in range(2): g=q.mean((1,2));k=np.exp(-.5*((e[:,None]-e)/6)**2-.5*((g[:,None]-g)/(.25*g[:,None]+3))**2);q=np.einsum('ij,jkc->ikc',k/k.sum(1)[:,None],q)
            p[i:i+n]=(q if h>w else q.transpose(1,0,2)).round().reshape(-1,3)
        i+=n
    return p
def lire_portes(G):
    """lumière autour des portes dans leur autre position (bake_local.py) : {porte : tableaux}, limitée aux étages dont la lumière n'a pas changé depuis"""
    f=RACINE+'/core/lighting/portes.npz'
    if not os.path.exists(f): return {}
    q=dict(np.load(f));P={}
    for z in 'GABC':
        if f'empreinte|{z}' not in q or q[f'empreinte|{z}'].tobytes().decode()!=empreinte_lumiere(z,G): print('lumière des portes non à jour, étage',z,': ignorée (bake_local.py portes',z+')');continue
        for k,v in q.items():
            d,a=k.split('|')
            if d in G['dyns'] and G['dyns'][d]['zone']==z: P.setdefault(d,{})[a]=v
    for v in P.values():
        if 'p' in v: v['p']=sans_taches(v['r'],v['p'])
    return P

def lire_lumiere(G,exige=True,facultatif=''):
    """lumière par sommet des formes denses ; exige=False : None si elle date d'une géométrie précédente, au lieu d'arrêter ; facultatif : étages dont on peut se passer
    (la neige), absents du résultat si leur lumière est périmée"""
    L={};perimes=set()
    for z in 'GABCXN':
        f=RACINE+f'/core/lighting/D{z}.npz'
        if os.path.exists(f):
            with np.load(f) as q:
                L.update({k:q[k] for k in q if k[:9]!='empreinte'})
                if f'empreinte|{z}' in q and q[f'empreinte|{z}'].tobytes().decode()!=empreinte_forme(z,G): perimes.add(z)
    for k,o in G['obj'].items():
        if k[0]=='D':
            z=G['dyns'][k[1:]]['zone'] if k[1:] in G['dyns'] else k[1]
            if k not in L:
                if z in facultatif: perimes.add(z);continue
                L[k]=np.full((len(o['P']),3),.3,'f4');print('lumière manquante, valeur neutre :',k)
            if len(L[k])==len(o['P']) and z not in perimes: continue
            if z in facultatif: perimes.add(z);continue
            if not exige: print('lumière précalculée non à jour (',k,') : ignorée');return None
            raise SystemExit(f'{k} : la géométrie a changé depuis le précalcul. Relancer bake.py {z} puis lumiere.py {z}.')
    for z in perimes: print('lumière de l\'étage',z,'périmée : étage laissé de côté');L={k:v for k,v in L.items() if (G['dyns'][k[1:]]['zone'] if k[1:] in G['dyns'] else k[1])!=z}
    for k,o in G['obj'].items():
        if 'tartan' in o['mats']: # plaid : reprend la lumière du canapé là où il est trop sombre
            from scipy.spatial import cKDTree
            ti=o['mats'].index('tartan');l=L[k];lm=np.zeros(len(o['P']),bool);lm[o['T'][o['mi'][o['tp']]==ti].ravel()]=1;cu=[i for i,m in enumerate(o['mats']) if m.startswith('sofa')]
            s=np.zeros(len(o['P']),bool);s[o['T'][np.isin(o['mi'][o['tp']],cu)].ravel()]=1;w=l.mean(1);s&=(w>.02)&(o['N'][:,2]>-.2)
            if s.any() and lm.any(): d,ix=cKDTree(o['P'][s]).query(o['P'][lm],k=6);nb=l[s][ix].mean(1);tmp=l[lm];dk=(tmp.mean(1)<.6*nb.mean(1))&(d[:,0]<.15);tmp[dk]=nb[dk];l=l.copy();l[lm]=tmp;L[k]=l
    return L
