"""Finalise la lumière précalculée : .cache/bk (sorties brutes de bake.py) -> core/lighting (versions débruitées, conservées).
Usage : python3 pipeline/lumiere.py A B     (seulement les zones recalculées)   Dépendances : numpy scipy opencv oidn pillow"""
import sys,os,cv2
import numpy as np
from PIL import Image
from sortie import *
RNG=4.
l2s=lambda x:np.where(x<=.0031308,12.92*x,1.055*np.maximum(x,1e-9)**(1/2.4)-.055)
import oidn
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
    try: oidn.SetFilter1b(f,'hdr',True)
    except Exception:
        try: oidn.capi.__dict__
        except Exception: pass
    oidn.CommitFilter(f);oidn.ExecuteFilter(f);e=oidn.GetDeviceError(d);oidn.ReleaseFilter(f);oidn.ReleaseDevice(d);return out
def lisse(o,L,it=5):
    # filtre bilatéral sur le maillage : retire le bruit du précalcul, garde les bords d'ombre nets
    K=np.ascontiguousarray(np.round(np.c_[o['P'],o['N']],3).astype('f4'));_,j=np.unique(K.view(np.dtype((np.void,24))).ravel(),return_inverse=True);j=j.ravel();n=j.max()+1
    c=np.bincount(j);v=np.stack([np.bincount(j,L[:,k])/c for k in range(3)],1)
    T=j[o['T']];e=np.r_[T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]];e=np.unique(np.sort(e,1),axis=0);e=e[e[:,0]!=e[:,1]]
    a,b=np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]]
    for _ in range(it):
        lv=np.log(v.mean(1)+.01);w=np.exp(-((lv[a]-lv[b])/.55)**2)
        W=np.bincount(a,w,n)+.6;v=np.stack([(np.bincount(a,w*v[b,k],n)+.6*v[:,k])/W for k in range(3)],1)
    return v[j]

def zone(k,dyns): return k[1] if k[0]=='A' or len(k)==2 or k.endswith('T') else dyns[k[1:]]['zone']
def finaliser(zones,G,BK=RACINE+'/.cache/bk/'):
    O=RACINE+'/core/lighting/';os.makedirs(O,exist_ok=True)
    for z in zones:
        a=np.load(BK+f'L{z}.npy').astype('f4')
        m=(a[...,3]<.5).astype('uint8');rgb=np.nan_to_num(a[...,:3]);rgb=np.minimum(rgb,20)
        _,lab=cv2.distanceTransformWithLabels(m,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
        ys,xs=np.nonzero(m==0);lut=np.zeros((lab.max()+1,2),int);lut[lab[ys,xs]]=np.c_[ys,xs];p=lut[lab];rgb=rgb[p[...,0],p[...,1]]
        # débruitage îlot par îlot (bords prolongés en miroir) : pas de contamination entre surfaces voisines
        R_=rgb.shape[0];o=G['obj']['A'+z];uv=np.round(o['u1']*R_*8).astype(int);_,j=np.unique(uv[:,0]*100000+uv[:,1],return_inverse=True)
        from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components
        T=j[o['T']];n=j.max()+1;c=connected_components(coo_matrix((np.ones(len(T)*2),(np.r_[T[:,0],T[:,1]],np.r_[T[:,1],T[:,2]])),(n,n)))[1][j]
        q=np.clip(rgb/RNG,0,1)**(1/2.2);px=o['u1']*R_;nc=c.max()+1
        lo=np.full((nc,2),1e9);hi=np.zeros((nc,2));[np.minimum.at(lo[:,k],c,px[:,k]) for k in(0,1)];[np.maximum.at(hi[:,k],c,px[:,k]) for k in(0,1)]
        cov=(m==0)
        # couverture vraie : triangles pleins (la marge du précalcul est exclue)
        M=np.zeros((R_,R_),'uint8');cv2.fillPoly(M,[],1)
        for t in o['T']: cv2.fillConvexPoly(M,np.round((px[t]-.5)*16).astype('i4'),1,shift=4)
        out=q.copy()
        for i in range(nc):
            x0,y0=np.floor(lo[i]).astype(int);x1,y1=np.ceil(hi[i]).astype(int);w,h=x1-x0,y1-y0
            if w<3 or h<3: 
                s=q[y0:y1,x0:x1];out[y0:y1,x0:x1]=cv2.GaussianBlur(s,(0,0),2) if min(s.shape[:2])>0 else s;continue
            s=q[y0:y1,x0:x1].astype('f4');k=(M[y0:y1,x0:x1]*cov[y0:y1,x0:x1]).astype('f4')
            if k.mean()<.995:
                g=cv2.GaussianBlur(k,(0,0),4);bl=cv2.GaussianBlur(s*k[...,None],(0,0),4)/np.maximum(g,1e-4)[...,None]
                g2=cv2.GaussianBlur(k,(0,0),25);b2=cv2.GaussianBlur(s*k[...,None],(0,0),25)/np.maximum(g2,1e-5)[...,None]
                f=np.clip(g*8,0,1)[...,None];s=np.where(k[...,None]>0,s,bl*f+b2*(1-f)).astype('f4')
            if min(w,h)<14: s=cv2.GaussianBlur(cv2.medianBlur(s,3),(0,0),1.6);out[y0:y1,x0:x1]=s;continue
            P_=min(24,w-1,h-1);t=cv2.copyMakeBorder(s,P_,P_,P_,P_,cv2.BORDER_REFLECT_101)
            out[y0:y1,x0:x1]=denoise(t)[P_:P_+h,P_:P_+w]
        allm=np.zeros((R_,R_),'uint8');[cv2.rectangle(allm,tuple(int(v) for v in np.floor(lo[i])),tuple(int(v)-1 for v in np.ceil(hi[i])),1,-1) for i in range(nc)]
        _,lab=cv2.distanceTransformWithLabels(1-allm,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);ys,xs=np.nonzero(allm);lut=np.zeros((lab.max()+1,2),int);lut[lab[ys,xs]]=np.c_[ys,xs];p=lut[lab];out=out[p[...,0],p[...,1]]
        enc=l2s(np.clip(out,0,1)**2.2)
        Image.fromarray((enc*255+.5).clip(0,255).astype('uint8')[::-1]).save(O+f'L{z}.webp',quality=93,method=5)
        print(z,'couverture',1-m.mean(),'moy',rgb.mean(),os.path.getsize(O+f'L{z}.webp')//1024,'Ko')

        sommets(z,G,BK)
def sommets(z,G,BK=RACINE+'/.cache/bk/'):
    """lumière des objets denses : une valeur RVB par coin de face, lissée"""
    tab={}
    for k,o in G['obj'].items():
        if k[0]!='D' or zone(k,G['dyns'])!=z: continue
        L=np.nan_to_num(np.load(BK+k+'.npy'));assert len(L)==len(o['P']),(k,'précalcul périmé : relancer bake.py');tab[k]=lisse(o,np.minimum(L,12)).astype('f4')
    if tab: npz(RACINE+f'/core/lighting/D{z}.npz',tab);print('D',z,len(tab),'objets')
if __name__=='__main__': finaliser(sys.argv[1:],lire_geometrie())
