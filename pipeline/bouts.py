"""Bouts cachés : un manche de pelle, le tube d'un cadre de vélo ou un barreau n'ont de points de mesure qu'à leurs deux extrémités, enfouies dans une
poignée ou dans un raccord. La lumière y est presque nulle, et toute la longueur visible serait noire dans la visite. Ces points reprennent ici la lumière
des points visibles les plus proches, tournés du même côté. De même pour les vestes pendues, dont les épaisseurs se frôlent : celle de dessous, à l'ombre, perce
par endroits celle de dessus. De même enfin pour les creux d'une étoffe (repli d'une couette,
coussin pincé), qui ressortiraient en entailles noires. À l'inverse, le pied d'un lampadaire, mesuré dans son abat-jour, est ramené à la lumière qui l'entoure.
Usage : python3 pipeline/bouts.py G A B C X   (lancé par lumiere.py ; le refaire ne change plus rien ; sans effet sur les images calculées)"""
import sys
import numpy as np
import bpy  # contient mathutils, à charger avant lui
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
from sortie import *
LONG=.06            # côté d'une face, en mètres : sur une face plus petite, un point visible est toujours tout près
PRES,LOIN=.03,.20   # un point est caché si presque tout l'arrête avant 3 cm ; la face ressort si, en son milieu, le regard porte à 20 cm
_u,_a=(np.arange(14)+.5)/14,np.arange(14)*2.39996
DEMI=np.c_[np.sqrt(_u)*np.cos(_a),np.sqrt(_u)*np.sin(_a),np.sqrt(1-_u)]  # directions réparties comme la lumière reçue par une surface mate
norme=lambda v:v/(np.linalg.norm(v,axis=1,keepdims=True)+1e-9)
def libre(B,P,N,d):
    """part des directions que rien n'arrête avant la distance d"""
    X=norme(np.cross(np.where(abs(N[:,:1])>.7,[[0,1.,0]],[[1.,0,0]]),N));Y=np.cross(N,X);D=np.einsum('kj,jnc->nkc',DEMI,np.stack([X,Y,N]));o=np.zeros(len(P))
    for i,(p,dirs) in enumerate(zip((P+N*.0015).tolist(),D.tolist())): p=Vector(p);o[i]=sum(B.ray_cast(p,Vector(q),d)[0] is None for q in dirs)/len(DEMI)
    return o
VESTES={'n1-banc-entree':'toilebleue','n2-pateres':'linocre','rdc-banc--affaires':'toilebleue','rdc-tenue-atelier':'toilebleue'}  # objet, étoffe
def vestes(G,o,L):
    """épaisseurs cachées des vestes : un point deux fois plus sombre que l'étoffe voisine tournée du même côté prend sa lumière ; la doublure, qui se voit au revers
    d'un pli, en prend la moitié ; rend le nombre de points repris"""
    f=np.zeros(len(o['T']),bool)
    for n,m in VESTES.items():
        if n in G['noms'] and m in o['mats']: f|=(o['ob'][o['tp']]==G['noms'].index(n))&(o['mi'][o['tp']]==list(o['mats']).index(m))
    v=np.unique(o['T'][f])
    if not len(v): return 0
    q,i,j=np.unique(np.round(np.c_[o['P'][v],o['N'][v]],3),axis=0,return_index=True,return_inverse=True);j=j.ravel();P,N,C=q[:,:3],norme(q[:,3:]),L[v[i]].astype('f8')
    d,k=cKDTree(P).query(P,k=min(120,len(P)));repris=np.zeros(len(P),bool)
    for cote,seuil,part in ((.4,.5,.85),(-2,.35,.5))*12:  # jusqu'à ce que plus rien ne change
        l=C.mean(1);bon=(d<.05)&(np.einsum('nkc,nc->nk',N[k],N)>cote);t=np.nanpercentile(np.where(bon,l[k],np.nan),75,axis=1)
        w=bon&(l[k]>=.8*t[:,None]);y=part*np.einsum('nk,nkc->nc',w,C[k])/w.sum(1)[:,None];s=l<seuil*t;C[s]=y[s];repris|=s
    s=repris[j];L[v[s]]=C[j[s]];return int(s.sum())
LITERIE,PLI=('lit','canape','fauteuil'),.4  # objets concernés, et part de la lumière voisine gardée dans un creux
def plis(G,o,L):
    """creux d'une étoffe (entre les deux épaisseurs d'une couette repliée, coussin pincé) : bien plus sombres que leurs bords, ils y dessineraient des entailles
    noires aux arêtes droites ; rend le nombre de points repris"""
    ob,mi=o['ob'][o['tp']],o['mi'][o['tp']];n=0
    for i,m in enumerate(o['mats']):
        for q in np.unique(ob[mi==i]) if m.startswith('lin') else ():
            v=np.unique(o['T'][(mi==i)&(ob==q)]);r=v[::4];k=min(64,len(r));repris=np.zeros(len(v),bool)
            if k<8 or not any(c in G['noms'][q] for c in LITERIE): continue
            d,j=cKDTree(o['P'][r]).query(o['P'][v],k=k,distance_upper_bound=.07);w=np.isfinite(d);j[~w]=0;w&=np.einsum('nkc,nc->nk',o['N'][r[j]],o['N'][v])>.3;w[:,0]=True  # tournés du même côté : sinon la face d'un coussin prend le jour qui tombe sur son dos
            for _ in range(30):  # jusqu'à ce que plus rien ne change
                y=L[r].mean(1);Y=np.where(w,y[j],np.nan);t=np.nanpercentile(Y,90,axis=1);s=L[v].mean(1)<.98*PLI*t
                if not s.any(): break
                b=(w[s]&(Y[s]>=.8*t[s][:,None]))[...,None];c=(L[r].astype('f8')[j[s]]*b).sum(1);L[v[s]]=c/c.mean(1)[:,None]*PLI*t[s][:,None];repris|=s
            n+=int(repris.sum())
    return n
def pieds(G,o,L):
    """pied de lampe : mesuré à ses deux bouts seulement, sous la lampe et dans l'abat-jour allumé, il serait cent fois trop clair sur toute sa hauteur ; il prend
    la lumière des objets voisins de son milieu ; rend le nombre de points repris"""
    P,T,ob=o['P'].astype('f8'),o['T'],o['ob'][o['tp']];l=np.array([q['p'] for q in G['lights'] if q['kind']=='point'],float).reshape(-1,3);n=0
    e=np.stack([np.linalg.norm(P[T[:,i]]-P[T[:,(i+1)%3]],axis=1) for i in range(3)],1);f=(e.max(1)>.5)&(e.min(1)<.05)
    if not len(l) or not f.any(): return 0
    d,_=cKDTree(l).query(P);f&=(d[T]<.35).any(1)
    for q in np.unique(ob[f]):
        v=np.unique(T[f&(ob==q)]);r=np.setdiff1d(np.arange(len(P)),np.unique(T[ob==q]));m,i=cKDTree(P[r]).query(P[v].mean(0),k=min(400,len(r)));i=i[m<1.5]
        if not len(i): continue
        y=np.median(L[r[i]],0);x=L[v].mean(1)>4*y.mean();L[v[x]]=y;n+=int(x.sum())
    return n
def bouts(z,G,L):
    """L : lumière par sommet de chaque forme dense de l'étage, corrigée sur place ; rend le nombre de sommets repris"""
    O=G['obj'];K=[k for k in L if k in O];V,F,n=[],[],0
    for k in [k for k in ('A'+z,) if k in O]+K: V.append(O[k]['P']);F.append(O[k]['T']+n);n+=len(O[k]['P'])
    B=BVHTree.FromPolygons(np.concatenate(V).tolist(),np.concatenate(F).tolist(),all_triangles=True);d0=0;T=[];P,N,C=([] for _ in range(3))
    for k in K: o=O[k];P.append(o['P']);N.append(o['N']);C.append(L[k]);T.append(o['T']+d0);d0+=len(o['P'])
    P,N,C,T=np.concatenate(P).astype('f8'),norme(np.concatenate(N).astype('f8')),np.concatenate(C).astype('f8'),np.concatenate(T)
    e=np.stack([np.linalg.norm(P[T[:,i]]-P[T[:,(i+1)%3]],axis=1) for i in range(3)],1);g=np.where(e.max(1)>LONG)[0];i=e[g].argmax(1);a,b=T[g,i],T[g,(i+1)%3]
    v=np.unique(np.r_[a,b]);l=np.ones(len(P));l[v]=libre(B,P[v],N[v],PRES);k=(l[a]<.3)&(l[b]<.3);a,b=a[k],b[k]
    if not len(a): return 0
    k=libre(B,(P[a]+P[b])/2,norme(N[a]+N[b]),LOIN)>.4;a,b=np.r_[a[k],b[k]],np.r_[b[k],a[k]]
    if not len(a): return 0
    k=np.argsort(np.linalg.norm(P[a]-P[b],axis=1),kind='stable')[::-1];s,j=np.unique(a[k],return_index=True);b=b[k][j]  # chaque bout, et l'autre extrémité de sa plus longue face
    p=P[s]+.2*(P[b]-P[s]);r=np.setdiff1d(np.unique(T),s);A=cKDTree(np.c_[P[r]/.10,N[r]])  # proche et tourné du même côté : 10 cm comptent autant que 60 degrés
    d,q=A.query(np.c_[p/.10,N[s]],k=48);c=r[q];u=np.unique(c);vu=np.zeros(len(P));vu[u]=libre(B,P[u],N[u],PRES)
    m=np.linalg.norm(P[c]-p[:,None],axis=2);h=np.einsum('nkc,nc->nk',N[c],N[s]);w=np.where((vu[c]>.5)&(h>.5)&(m<.8),h**2/(m**2+.04**2),0);t=w.sum(1);k=t>0
    y=np.einsum('nk,nkc->nc',w[k],C[c[k]])/t[k,None];s=s[k];x=y.mean(1)>C[s].mean(1);C[s[x]]=y[x];d0=0
    for k in K: n=len(L[k]);L[k]=C[d0:d0+n].astype('f4');d0+=n
    return int(x.sum())
if __name__=='__main__':
    G=lire_geometrie();D=RACINE+'/core/lighting/'
    for n,m in VESTES.items():
        if n not in G['noms'] or not any(m in o['mats'] and ((o['ob']==G['noms'].index(n))&(o['mi']==list(o['mats']).index(m))).any() for k,o in G['obj'].items() if k[0]=='D'): print('ATTENTION, veste introuvable, corriger VESTES :',n,m,flush=True)
    for z in sys.argv[1:]:
        with np.load(D+f'D{z}.npz') as q: L={k:q[k] for k in q}
        n=bouts(z,G,L)+sum(f(G,G['obj'][k],L[k]) for f in(vestes,plis,pieds) for k in L if k in G['obj'])
        for k in L:
            if k[1:] in G['dyns']: L[k]=bouts_de_metal(G['obj'][k],L[k],G['MAT']).astype('f4')
        npz(D+f'D{z}.npz',L);print('BOUTS',z,n,'sommets repris',flush=True)
