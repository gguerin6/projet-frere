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
def lire_geometrie(chemin=GEO):
    z=np.load(chemin);G=json.loads(z['meta'].tobytes().decode())
    for k,o in G['obj'].items():
        gi=o['grp'];o['grp']=None;o['u1']=None
        for a in('P','N','u0','u1','T','tp','mi','ob'):
            if f'{k}|{a}' in z: o[a]=z[f'{k}|{a}']
        if gi: o['grp']=np.array(gi,object)[z[f'{k}|grp']]
    return G

def corriger(G):
    """petites corrections appliquées à toute sortie (héritées de l'export d'origine)"""
    for k in('AA','AB'):
        o=G['obj'][k];T_=o['T'][o['mi'][o['tp']]==o['mats'].index('chrome')].ravel();o['P'][T_,2]=np.maximum(o['P'][T_,2],G['ZH'][k[1]]+.858) # fond d'évier au-dessus du meuble
    for k,o in G['obj'].items():
        if 'tartan' in o['mats']: # plaid : faces retournées
            ti=o['mats'].index('tartan');tt=np.nonzero((o['mi'][o['tp']]==ti)&(o['P'][o['T'][:,0],1]>2.2))[0]
            o['T'][tt]=o['T'][tt][:,::-1];q_=np.unique(o['T'][tt]);o['N'][q_]*=-1
    for s in G['solids']:
        if not isinstance(s,dict) and abs(s[1]-3.55)<.01 and abs(s[3]-3.64)<.01 and s[5]>9.5: s[5]=8.62
    G['MAT']['mur'].update(ns=.13,scale=1.6);G['MAT']['teinte'].update(ns=.13)
    return G
def lire_lumiere(G):
    L={}
    for z in 'GABCX':
        f=RACINE+f'/core/lighting/D{z}.npz'
        if os.path.exists(f):
            with np.load(f) as q:
                for k in q: L[k]=q[k]
    for k,o in G['obj'].items():
        if k[0]=='D':
            if k not in L: L[k]=np.full((len(o['P']),3),.3,'f4');print('lumière manquante, valeur neutre :',k)
            assert len(L[k])==len(o['P']),f'{k} : la géométrie a changé depuis le précalcul. Relancer bake.py puis lumiere.py sur cette zone.'
    for k,o in G['obj'].items():
        if 'tartan' in o['mats']: # plaid : reprend la lumière du canapé là où il est trop sombre
            from scipy.spatial import cKDTree
            ti=o['mats'].index('tartan');l=L[k];lm=np.zeros(len(o['P']),bool);lm[o['T'][o['mi'][o['tp']]==ti].ravel()]=1;cu=[i for i,m in enumerate(o['mats']) if m.startswith('sofa')]
            s=np.zeros(len(o['P']),bool);s[o['T'][np.isin(o['mi'][o['tp']],cu)].ravel()]=1;w=l.mean(1);s&=(w>.02)&(o['N'][:,2]>-.2)
            if s.any() and lm.any(): d,ix=cKDTree(o['P'][s]).query(o['P'][lm],k=6);nb=l[s][ix].mean(1);tmp=l[lm];dk=tmp.mean(1)<.6*nb.mean(1);tmp[dk]=nb[dk];l=l.copy();l[lm]=tmp;L[k]=l
    return L
