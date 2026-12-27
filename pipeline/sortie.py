"""Lecture et écriture de la géométrie intermédiaire (numpy seulement, sans Blender)."""
import json,os,zipfile,io
import numpy as np
RACINE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEO=RACINE+'/core/geometry/geometrie.npz'
def _j(v):
    if isinstance(v,dict): return {k:_j(x) for k,x in v.items()}
    if isinstance(v,(list,tuple)): return [_j(x) for x in v]
    if isinstance(v,(bool,int,str)) or v is None: return v
    return float(v)
def npz(chemin,tab):
    """npz compressé reproductible (dates figées)"""
    os.makedirs(os.path.dirname(chemin),exist_ok=True)
    with zipfile.ZipFile(chemin,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for k in sorted(tab):
            b=io.BytesIO();np.lib.format.write_array(b,np.ascontiguousarray(tab[k]),allow_pickle=False)
            i=zipfile.ZipInfo(k+'.npy',(2026,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o644<<16;z.writestr(i,b.getvalue())
def ecrire_geometrie(G):
    tab={};meta={k:v for k,v in G.items() if k!='obj'};meta['obj']={}
    for k,o in G['obj'].items():
        meta['obj'][k]=dict(mats=o['mats'],grp=sorted(set(o['grp'])) if o['grp'] else None)
        gi=meta['obj'][k]['grp']
        for a in('P','N','u0','u1','T','tp','mi','ob'):
            if o[a] is not None: tab[f'{k}|{a}']=o[a]
        if gi: tab[f'{k}|grp']=np.array([gi.index(g) for g in o['grp']],'u1')
    tab['meta']=np.frombuffer(json.dumps(_j(meta),ensure_ascii=False).encode(),'u1')
    npz(GEO,tab);print('géométrie :',GEO,os.path.getsize(GEO)>>20,'Mo')
def meme_geometrie(G):
    """vrai si le fichier enregistré contient exactement les mêmes sommets et triangles que G"""
    if not os.path.exists(GEO): return False
    z=np.load(GEO);n={k.split('|')[0] for k in z.files if '|' in k}
    return n==set(G['obj']) and all(z[f'{k}|{a}'].shape==np.shape(o[a]) and np.array_equal(z[f'{k}|{a}'],o[a]) for k,o in G['obj'].items() for a in('P','T'))
def lire_geometrie(chemin=GEO):
    z=np.load(chemin);G=json.loads(z['meta'].tobytes().decode())
    for k,o in G['obj'].items():
        gi=o['grp'];o['grp']=None;o['u1']=None
        for a in('P','N','u0','u1','T','tp','mi','ob'):
            if f'{k}|{a}' in z: o[a]=z[f'{k}|{a}']
        if gi: o['grp']=np.array(gi,object)[z[f'{k}|grp']]
    return G

def adaptation(G):
    """{pièce: exposition à ajouter, de 0 à 1} : l'œil s'habitue à une pièce sombre, l'appareil aussi ; d'après la lumière médiane que reçoivent ses parois"""
    from PIL import Image
    g=np.random.default_rng(1);ev={}
    for z in 'GABC':
        o=G['obj']['A'+z];P,U=o['P'][o['T']],o['u1'][o['T']];N=o['N'][o['T']].mean(1)
        l=np.asarray(Image.open(RACINE+f'/core/lighting/L{z}.webp').convert('RGB'),'f4')/255;l=np.where(l<=.04045,l/12.92,((l+.055)/1.055)**2.4)*4;H,W=l.shape[:2]
        A=np.linalg.norm(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]),axis=1);t=g.choice(len(A),60000,p=A/A.sum());r=g.random((60000,2));r=np.where(r.sum(1,keepdims=True)>1,1-r,r);w=np.c_[1-r.sum(1),r][...,None]
        X,u=(P[t]*w).sum(1)+N[t]*.12,(U[t]*w).sum(1);v=l[((1-u[:,1])*H).astype(int).clip(0,H-1),(u[:,0]*W).astype(int).clip(0,W-1)].mean(1);p={}
        for q,i in zip(G['ROOMS'],G['ROOM_IDS']):
            if q[0]==z and not (len(q)>6 and q[6]): p.setdefault(i,[]).append(v[(X[:,0]>q[2])&(X[:,0]<q[4])&(X[:,1]>q[3])&(X[:,1]<q[5])&(X[:,2]<G['ZH'][z]+2.6)&(v>.002)])
        for i,a in p.items():
            a=np.concatenate(a)
            if len(a)>30: ev[i]=round(float(np.clip(.35*np.log2(.14/np.median(a)),0,1)),2)
    return ev

def lire_lumiere(G,exige=True):
    """lumière par sommet des formes denses ; exige=False : None si elle date d'une géométrie précédente, au lieu d'arrêter"""
    L={}
    for z in 'GABCXN':
        f=RACINE+f'/core/lighting/D{z}.npz'
        if os.path.exists(f):
            with np.load(f) as q:
                for k in q: L[k]=q[k]
    for k,o in G['obj'].items():
        if k[0]=='D':
            if k not in L: L[k]=np.full((len(o['P']),3),.3,'f4');print('lumière manquante, valeur neutre :',k)
            if len(L[k])!=len(o['P']) and not exige: print('lumière précalculée non à jour (',k,') : ignorée');return None
            assert len(L[k])==len(o['P']),f'{k} : la géométrie a changé depuis le précalcul. Relancer bake.py puis lumiere.py sur cette zone.'
    for k,o in G['obj'].items():
        if 'tartan' in o['mats']: # plaid : reprend la lumière du canapé là où il est trop sombre
            from scipy.spatial import cKDTree
            ti=o['mats'].index('tartan');l=L[k];lm=np.zeros(len(o['P']),bool);lm[o['T'][o['mi'][o['tp']]==ti].ravel()]=1;cu=[i for i,m in enumerate(o['mats']) if m.startswith('sofa')]
            s=np.zeros(len(o['P']),bool);s[o['T'][np.isin(o['mi'][o['tp']],cu)].ravel()]=1;w=l.mean(1);s&=(w>.02)&(o['N'][:,2]>-.2)
            if s.any() and lm.any(): d,ix=cKDTree(o['P'][s]).query(o['P'][lm],k=6);nb=l[s][ix].mean(1);tmp=l[lm];dk=(tmp.mean(1)<.6*nb.mean(1))&(d[:,0]<.15);tmp[dk]=nb[dk];l=l.copy();l[lm]=tmp;L[k]=l
    return L
