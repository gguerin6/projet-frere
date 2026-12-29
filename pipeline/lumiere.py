"""Finalise la lumière précalculée : .cache/bk (sorties brutes de bake.py) -> core/lighting (versions débruitées, conservées).
Usage : python3 pipeline/lumiere.py A B     (seulement les zones recalculées)   Dépendances : numpy scipy opencv oidn pillow

Tout se fait en lumière linéaire. Lisser des valeurs déjà converties en gamma assombrit les zones bruitées, donc les ombres,
d'autant plus que le précalcul est court ; ici la luminosité moyenne ne dépend pas du nombre d'échantillons."""
import sys,os,glob,ctypes,cv2
import numpy as np
from PIL import Image
from sortie import *
import meubles
SOIR=os.environ.get('MAISON_SOIR')=='1' # lumière du soir : seule la lumière totale est gardée, pour les rebonds des vues à 360 degrés du soir
def _tbb():
    """sous Linux, oidn livre libtbb dans son propre dossier, où le système ne la cherche pas : on la charge avant lui"""
    from importlib.util import find_spec
    for f in glob.glob(os.path.dirname(find_spec('oidn').origin)+'/lib.linux*/libtbb.so.12*'): ctypes.CDLL(f,mode=ctypes.RTLD_GLOBAL)
_tbb()
import oidn
PLAGES=dict(G=2.,A=2.,B=2.,C=2.,X=4.,N=4.)  # lumière maximale enregistrée : plus fine dedans, où elle est faible (PLAGE dans l'application)
CRETE=12.   # valeurs isolées écrêtées avant lissage
l2s=lambda x:np.where(x<=.0031308,12.92*x,1.055*np.maximum(x,1e-9)**(1/2.4)-.055)

def _hdr():
    """réglage « HDR » d'Open Image Denoise, absent du module python : on l'appelle dans la bibliothèque qu'il a chargée"""
    d=os.path.dirname(oidn.__file__);b=[f for f in glob.glob(d+'/**/*OpenImageDenoise*',recursive=True) if not f.endswith('.py')]
    for f in b:
        try: L=ctypes.CDLL(f)
        except OSError: continue
        for n in('oidnSetFilterBool','oidnSetFilter1b'):
            if hasattr(L,n): q=getattr(L,n);q.argtypes=[ctypes.c_void_p,ctypes.c_char_p,ctypes.c_bool];q.restype=None;return q
    raise RuntimeError('Open Image Denoise : réglage HDR introuvable')
_HDR=_hdr()
def denoise(a):
    H_,W_,_=a.shape
    if H_>1100: # par tuiles, recouvrement 48 px
        o=np.zeros((H_,W_,3),'f4');s=H_//2
        for y in(0,s):
            for x in(0,s):
                y0,x0=max(0,y-48),max(0,x-48);y1,x1=min(H_,y+s+48),min(W_,x+s+48);t=denoise(a[y0:y1,x0:x1]);o[y:y+s,x:x+s]=t[y-y0:y-y0+s,x-x0:x-x0+s]
        return o
    a=np.ascontiguousarray(a.astype('f4'));h,w,_=a.shape;out=np.zeros_like(a)
    d=oidn.NewDevice();oidn.CommitDevice(d);f=oidn.NewFilter(d,'RT')
    oidn.SetSharedFilterImage(f,'color',a,oidn.FORMAT_FLOAT3,w,h);oidn.SetSharedFilterImage(f,'output',out,oidn.FORMAT_FLOAT3,w,h)
    _HDR(f,b'hdr',True)
    oidn.CommitFilter(f);oidn.ExecuteFilter(f);e=oidn.GetDeviceError(d);oidn.ReleaseFilter(f);oidn.ReleaseDevice(d);assert not e,f'Open Image Denoise : erreur {e}'
    return np.maximum(out,0)
def uni(s,moities,k):
    """retire les taches et les stries que le débruiteur invente dans les coins sombres. L'image a été calculée en deux moitiés
    indépendantes, débruitées chacune de leur côté : une nuance n'est gardée que si elle se retrouve dans les deux et dépasse 4 %.
    Filtre guidé par la luminosité, donc bords d'ombre et de soleil intacts ; la teinte, qui varie lentement, est lissée sur une
    trentaine de centimètres."""
    k=np.maximum(k,1e-3).astype('f4');borne=lambda r:min(r,(min(k.shape)-1)//2)
    moy=lambda x,r: cv2.blur(x*k,(2*r+1,)*2,borderType=cv2.BORDER_REFLECT_101)/np.maximum(cv2.blur(k,(2*r+1,)*2,borderType=cv2.BORDER_REFLECT_101),1e-4)
    clair=lambda a:np.log(np.maximum(a,1e-5).mean(2)+.004).astype('f4');u,v=map(clair,moities)
    def commun(r): # part reproductible des nuances : covariance des deux moitiés sur leur variance
        r=borne(r);mu,mv=moy(u,r),moy(v,r);return np.clip(((moy(u*v,r)-mu*mv)/((moy(u*u,r)-mu*mu+moy(v*v,r)-mv*mv)/2+1e-5)-.3)/.5,0,1)
    def guide(I,p,r,e,q): r=borne(r);mi,mp=moy(I,r),moy(p,r);a=q*(moy(I*p,r)-mi*mp)/(moy(I*I,r)-mi*mi+e);return moy(a,r)*I+moy(mp-a*mi,r)
    s=np.maximum(s,1e-5).astype('f4');l=clair(s);q=commun(16);n=guide(l,l,6,.0016,commun(8))
    n=np.exp(np.stack([guide(l,np.log(s[...,i]+.004)-l,16,.03,q)+n for i in range(3)],2))-.004
    n*=((s*k[...,None]).sum()/np.maximum((n*k[...,None]).sum(),1e-6))
    return np.maximum(n,0).astype('f4')
def bande(s,k):
    """îlot de moins de 14 pixels de large : moyenne en travers, puis lissage en long aussi fort que le bruit le permet sans
    effacer une ombre (choix de l'échelle par la méthode de Lepski) ; ignore les colonnes noyées dans un mur"""
    if s.shape[1]>s.shape[0]: return bande(s.transpose(1,0,2),k.T).transpose(1,0,2)
    h,w,_=s.shape;k=k if k.any() else np.ones((h,w),'f4')
    c=(s.mean(2)*k).sum(0)/np.maximum(k.sum(0),1e-6);bon=(c>.35*np.quantile(c,.8))&(k.sum(0)>0)
    if bon.any() and not bon.all(): i=np.nonzero(bon)[0];p=i[np.abs(np.arange(w)[:,None]-i).argmin(1)];s,k=s[:,p],k[:,p]
    n=k.sum(1);plein=np.nonzero(n>0)[0];r=plein[np.abs(np.arange(h)[:,None]-plein).argmin(1)];s,k,n=s[r],k[r],n[r]
    y=(s*k[...,None]).sum(1)/n[:,None]
    if h<4: return np.repeat(np.repeat(y.mean(0)[None,None],w,1),h,0).astype('f4')
    flou=lambda q,g:cv2.GaussianBlur(np.asarray(q,'f4').reshape(h,-1),(1,2*min(int(3*g+1),h-1)+1),sigmaX=1,sigmaY=g,borderType=cv2.BORDER_REFLECT_101).reshape(h,-1)
    l=s.mean(2);m=y.mean(1);v=((l-m[:,None])**2*k).sum(1)/n/n if w>=3 else np.r_[np.diff(m)**2/2,0]
    v=np.maximum(flou(v,4)[:,0],1e-8)*(1 if w<3 else w/(w-1));S=[];V=[]
    for g in(.8,1.3,2,3.2,5,8,13,21):
        if 4*g>h: break
        S.append(flou(y,g));V.append(v/max(1,3.545*g))
    a=np.zeros(h);ok=np.ones(h,bool);L=[q.mean(1) for q in S]
    for i in range(1,len(S)):
        for j in range(i): ok&=np.abs(L[i]-L[j])<=2.5*np.sqrt(V[j])
        a[ok]=i
    if S: a=flou(a,2)[:,0];i=np.floor(a).astype(int);j=np.minimum(i+1,len(S)-1);t=(a-i)[:,None];q=np.arange(h);S=np.stack(S);lig=S[i,q]*(1-t)+S[j,q]*t
    else: lig=np.repeat(y.mean(0)[None],h,0)
    o=np.repeat(lig[:,None],w,1)
    if w>=5: c=((l*k).sum(0)+.3*m.sum())/((lig.mean(1)[:,None]*k).sum(0)+.3*m.sum()+1e-6);o=o*np.clip(cv2.GaussianBlur(c[None].astype('f4'),(0,0),1.)[0],.6,1.5)[None,:,None]  # profil en travers
    return o.astype('f4')
def lisse(o,L,it=5):
    """filtre bilatéral sur le maillage : écarte les valeurs aberrantes, retire le bruit du précalcul, garde les bords d'ombre nets"""
    K=np.ascontiguousarray(np.round(np.c_[o['P'],o['N']],3).astype('f4'));_,j=np.unique(K.view(np.dtype((np.void,24))).ravel(),return_inverse=True);j=j.ravel();n=j.max()+1
    c=np.bincount(j);v=np.stack([np.bincount(j,L[:,k])/c for k in range(3)],1)
    T=j[o['T']];e=np.r_[T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]];e=np.unique(np.sort(e,1),axis=0);e=e[e[:,0]!=e[:,1]]
    a,b=np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]]
    d=np.bincount(a,minlength=n)
    # un sommet noyé dans un autre objet (pied dans le sol, coussin dans le matelas) ne reçoit rien : sans correction, la face qui sort de
    # l'objet finit en triangle noir. Il reprend la lumière des sommets visibles les plus proches sur la même surface.
    vu=v.mean(1)>1e-4
    for _ in range(80):
        k=vu[b]&~vu[a];c=np.bincount(a[k],minlength=n);q=c>0
        if not q.any(): break
        v[q]=np.stack([np.bincount(a[k],v[b[k],i],n)[q]/c[q] for i in range(3)],1);vu|=q
    for _ in range(2):  # un sommet isolé trois fois plus sombre ou deux fois plus clair que la médiane de ses voisins est une erreur
        lv=v.mean(1);i=np.lexsort((lv[b],a));deb=np.r_[0,np.cumsum(d)[:-1]];ok=d>=3
        med=np.where(ok,lv[b][i][np.minimum(deb+d//2,len(i)-1)],lv);f=ok&((lv<med/3)|(lv>med*2.2+.02))
        W=np.maximum(np.bincount(a,minlength=n),1);moy=np.stack([np.bincount(a,np.minimum(v[b,k],med[a]*1.6),n)/W for k in range(3)],1);v=np.where(f[:,None],moy,v)
    for _ in range(it):
        lv=np.log(v.mean(1)+.01);w=np.exp(-((lv[a]-lv[b])/.55)**2)
        W=np.bincount(a,w,n)+.6;v=np.stack([(np.bincount(a,w*v[b,k],n)+.6*v[:,k])/W for k in range(3)],1)
    return v[j]

def plan(px,P):
    """position dans la pièce d'un point de la carte, pour une face plane"""
    return np.linalg.lstsq(np.c_[px,np.ones(len(px))],P,rcond=None)[0]
def pixels(px,A):
    """points de la carte qui entourent une face, et leur position dans la pièce"""
    x,y=np.meshgrid(*(np.arange(int(np.floor(q.min())),int(np.ceil(q.max()))) for q in px.T));return x,y,np.stack([x+.5,y+.5,np.ones(x.shape)],2)@A
def caches(o,out):
    """bandes de mur cachées au-dessus d'un faux plafond ou derrière une poutre : l'entre-deux les éclaire autrement et un filet clair ou sombre en déborderait.
    Elles reprennent la lumière du mur, juste sous le plafond"""
    R_=out.shape[0];px,P,N=o['u1']*R_,o['P'],o['N'];F=[(p,o['T'][o['tp']==p].ravel()) for p in np.unique(o['tp'])]
    H=[(P[v].min(0)-.02,P[v].max(0)+.02,P[v[0],2]) for p,v in F if o['grp'][p]=='plaf' and N[v[0],2]<-.9]
    for _,v in F:
        a,b=P[v].min(0),P[v].max(0)
        if abs(N[v[0],2])>.1 or b[2]-a[2]<.3: continue
        A=plan(px[v],P[v])
        for c,d,z in H:
            if not(a[2]+.3<z<b[2]-.015 and (c[:2]<b[:2]).all() and (d[:2]>a[:2]).all()): continue
            x,y,Q=pixels(px[v],A)
            k=(Q[...,2]>z-.012)&((Q>c)&(Q<d))[...,:2].all(2);g=A[:2,2];s=(Q[k][:,2]-z+.03)[:,None]*g/(g@g)
            out[y[k],x[k]]=out[np.clip(np.round(y[k]-s[:,1]).astype(int),0,R_-1),np.clip(np.round(x[k]-s[:,0]).astype(int),0,R_-1)]
def talus(o,out,noms):
    """petits talus de terre, de quelques centimètres : trop bas pour être mesurés, ils prennent la lumière de l'herbe voisine"""
    R_=out.shape[0];mt,ob=(np.array([n[i] for i in o[c]])[o['tp']] for n,c in ((o['mats'],'mi'),(noms,'ob')))
    pre=np.unique(o['T'][mt=='herbe']);pre=pre[o['N'][pre,2]>.6];p=np.clip((o['u1'][pre]*R_).astype(int),0,R_-1)
    for f in np.unique(o['tp'][(mt=='terre')&(ob=='ext-murets')]):
        v=o['T'][o['tp']==f].ravel();d=np.linalg.norm(o['P'][pre]-o['P'][v].mean(0),axis=1);k=np.argsort(d)[:4];px=o['u1'][v]*R_
        (x0,y0),(x1,y1)=np.floor(px.min(0)).astype(int),np.ceil(px.max(0)).astype(int);out[y0:y1+1,x0:x1+1]=out[p[k,1],p[k,0]].mean(0)
def zone(k,dyns): return k[1] if k[0]=='A' or len(k)==2 or k.endswith('T') else dyns[k[1:]]['zone']
def finaliser(zones,G,BK=RACINE+'/.cache/bk'+'-soir'*SOIR+'/'):
    O=RACINE+'/core/lighting/';os.makedirs(O,exist_ok=True);MEU={} if SOIR else meubles.calculees(G,BK)  # L : faces planes de l'étage ; M : ses grands meubles
    for nom,z in [(n,z) for z in zones for n in('ML' if z in MEU else 'L')]:
        a=[np.load(BK+f'{nom}{z}.{i}.npy').astype('f4') for i in (1,2)] # deux moitiés indépendantes du même calcul
        s=np.nan_to_num(np.load(BK+f'{nom}{z}.s.npy').astype('f4')[...,:3])
        for b in a: b[...,:3]=np.maximum(np.nan_to_num(b[...,:3])-s,0) # le soleil direct est dessiné par l'application
        m=(a[0][...,3]<.5).astype('uint8');rgb=np.concatenate([np.minimum(np.nan_to_num(b[...,:3]),CRETE) for b in a],2)
        _,lab=cv2.distanceTransformWithLabels(m,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
        ys,xs=np.nonzero(m==0);lut=np.zeros((lab.max()+1,2),int);lut[lab[ys,xs]]=np.c_[ys,xs];p=lut[lab];rgb=rgb[p[...,0],p[...,1]];soleil=s[p[...,0],p[...,1]];moitie=rgb;rgb=(rgb[...,:3]+rgb[...,3:])/2
        # débruitage îlot par îlot (bords prolongés en miroir) : pas de contamination entre surfaces voisines
        R_=rgb.shape[0];o=G['obj']['A'+z] if nom=='L' else MEU[z];uv=np.round(o['u1']*R_*8).astype(int);_,j=np.unique(uv[:,0]*100000+uv[:,1],return_inverse=True)
        from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components
        T=j[o['T']];n=j.max()+1;c=connected_components(coo_matrix((np.ones(len(T)*2),(np.r_[T[:,0],T[:,1]],np.r_[T[:,1],T[:,2]])),(n,n)))[1][j]
        q=rgb;px=o['u1']*R_;nc=c.max()+1
        lo=np.full((nc,2),1e9);hi=np.zeros((nc,2));[np.minimum.at(lo[:,k],c,px[:,k]) for k in(0,1)];[np.maximum.at(hi[:,k],c,px[:,k]) for k in(0,1)]
        cov=(m==0)
        # couverture vraie : triangles pleins (la marge du précalcul est exclue)
        M=np.zeros((R_,R_),'uint8');cv2.fillPoly(M,[],1)
        for t in o['T']: cv2.fillConvexPoly(M,np.round((px[t]-.5)*16).astype('i4'),1,shift=4)
        out=q.copy()
        for i in range(nc):
            x0,y0=np.floor(lo[i]).astype(int);x1,y1=np.ceil(hi[i]).astype(int);w,h=x1-x0,y1-y0
            if w<3 or h<3:
                s=q[y0:y1,x0:x1]
                if min(s.shape[:2])>0: out[y0:y1,x0:x1]=bande(s,(M[y0:y1,x0:x1]*cov[y0:y1,x0:x1]).astype('f4'))
                continue
            k=(M[y0:y1,x0:x1]*cov[y0:y1,x0:x1]).astype('f4')
            def plein(s):
                if k.mean()>=.995: return s
                g=cv2.GaussianBlur(k,(0,0),4);bl=cv2.GaussianBlur(s*k[...,None],(0,0),4)/np.maximum(g,1e-4)[...,None]
                g2=cv2.GaussianBlur(k,(0,0),25);b2=cv2.GaussianBlur(s*k[...,None],(0,0),25)/np.maximum(g2,1e-5)[...,None]
                f=np.clip(g*8,0,1)[...,None];return np.where(k[...,None]>0,s,bl*f+b2*(1-f)).astype('f4')
            if min(w,h)<14: out[y0:y1,x0:x1]=bande(plein(q[y0:y1,x0:x1]),k);continue
            P_=min(24,w-1,h-1);net=lambda s:denoise(cv2.copyMakeBorder(plein(s),P_,P_,P_,P_,cv2.BORDER_REFLECT_101))[P_:P_+h,P_:P_+w]
            out[y0:y1,x0:x1]=uni(net(q[y0:y1,x0:x1]),[net(moitie[y0:y1,x0:x1,i:i+3]) for i in (0,3)],k)
        if nom=='L': caches(o,out)
        else: out=meubles.raccorde(out,o)  # chaque morceau a été débruité à part
        if z=='X': talus(o,out,G['noms'])
        allm=np.zeros((R_,R_),'uint8');[cv2.rectangle(allm,tuple(int(v) for v in np.floor(lo[i])),tuple(int(v)-1 for v in np.ceil(hi[i])),1,-1) for i in range(nc)]
        _,lab=cv2.distanceTransformWithLabels(1-allm,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);ys,xs=np.nonzero(allm);lut=np.zeros((lab.max()+1,2),int);lut[lab[ys,xs]]=np.c_[ys,xs];p=lut[lab];out=out[p[...,0],p[...,1]]
        if nom=='L': np.save(BK+f'T{z}.neuf.npy',(out+soleil[p[...,0],p[...,1]]).astype('f2'));os.replace(BK+f'T{z}.neuf.npy',BK+f'T{z}.npy')  # lumière totale, soleil compris : raccourci des images calculées (photos.py)
        if SOIR: sommets(z,G,BK);continue
        enc=l2s(np.clip(out/PLAGES[z],0,1))
        if z in 'GABC': # intérieurs : lumière faible sur des murs unis. Une compression avec pertes y dessine des taches roses et vertes
            # (2 % d'écart de teinte sur 10 à 30 cm) ; enregistrement exact, et trame de 2 x 2 points contre les paliers des 8 bits
            t=np.tile(np.array([[-.375,.125],[.375,-.125]]),(R_//2,R_//2))[...,None];dans=cv2.dilate(allm,np.ones((9,9),'uint8'))[...,None]>0
            Image.fromarray(np.where(dans,enc*255+t+.5,60).clip(0,255).astype('uint8')[::-1]).save(O+f'{nom}{z}.webp',lossless=True,quality=100,method=5)
        else:
            n=np.random.default_rng(1798).normal(0,1,enc.shape[:2]).astype('f4');n-=cv2.GaussianBlur(n,(0,0),1.2);n/=n.std()
            Image.fromarray((enc*255+n[...,None]+.5).clip(0,255).astype('uint8')[::-1]).save(O+f'{nom}{z}.webp',quality=94,method=6)
        pl=(M*cov)>0;print(nom+z,'couverture',round(float(1-m.mean()),2),'lumière moyenne brute',round(float(rgb[pl].mean()),4),'lissée',round(float(out[pl].mean()),4),os.path.getsize(O+f'{nom}{z}.webp')//1024,'Ko')

        if nom=='L': sommets(z,G,BK)
        else: meubles.signe(z)
def bouts(o):
    """derniers points des tôles intérieures de l'appentis : cachés derrière les lisses, en plein jour, ils éclaireraient la tôle jusqu'au rang suivant"""
    v=np.unique(o['T'][np.isin(o['mi'][o['tp']],[i for i,n in enumerate(o['mats']) if n=='tole'])]);P,h=o['P'][v],o['N'][v,2]<-.5
    if not h.any(): return v[:0]
    a,b=np.polyfit(P[h,1],P[h,2],1);return v[np.where(h,P[:,1]<P[~h,1].min()+.05,P[:,2]>a*P[:,1]+b-.03)]
def sommets(z,G,BK=RACINE+'/.cache/bk'+'-soir'*SOIR+'/'):
    """lumière des objets denses : une valeur RVB par coin de face, lissée"""
    tab={};tot={}
    for k,o in G['obj'].items():
        if k[0]!='D' or zone(k,G['dyns'])!=z: continue
        L,s=(np.nan_to_num(np.load(BK+k+e)) for e in('.npy','.s.npy'));assert len(L)==len(o['P']),(k,'précalcul périmé : relancer bake.py');c=bouts(o);L[c]=s[c]=0  # lisse() leur donne la lumière du rang voisin
        tab[k]=lisse(o,np.minimum(np.maximum(L-s,0),12)).astype('f4');tot[k]=(tab[k]+np.maximum(s,0)).astype('f2')
    if tot: np.savez(BK+f'T{z}.neuf.npz',**tot);os.replace(BK+f'T{z}.neuf.npz',BK+f'T{z}.npz')
    if tab and not SOIR: npz(RACINE+f'/core/lighting/D{z}.npz',tab|{f'empreinte|{z}':np.frombuffer(empreinte_forme(z,G).encode(),'u1')});print('D',z,len(tab),'objets')
if __name__=='__main__':
    import subprocess
    finaliser(sys.argv[1:],lire_geometrie());Z=[z for z in sys.argv[1:] if z!='N']
    if Z and not SOIR: subprocess.run([sys.executable,RACINE+'/pipeline/bouts.py',*Z],check=True)  # à part : Blender et Open Image Denoise ne partagent pas leurs bibliothèques
