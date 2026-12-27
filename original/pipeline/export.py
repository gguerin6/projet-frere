import pickle,numpy as np,json,os,cv2,sys,shutil
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
O='site/';shutil.rmtree(O,ignore_errors=True);os.makedirs(O+'t')
# chaque étage vient de son dernier calcul : B, C : geoBC ; A, X : geoA ; G : geo
G=pickle.load(open('bk/geoC.pkl','rb'));GB=pickle.load(open('bk/geoBC.pkl','rb'));G0=pickle.load(open('bk/geoA.pkl','rb'));G1=pickle.load(open('bk/geo.pkl','rb'))
for k_ in list(G['obj']):
    s_=k_[1] if k_[0]=='A' or len(k_)==2 or k_.endswith('T') else {'a':'A','e':'A','f':'A','b':'B','c':'C','g':'G'}[k_[1]]
    if s_ in 'AX': G['obj'][k_]=G0['obj'][k_]
    elif s_=='B': G['obj'][k_]=GB['obj'][k_]
    elif s_=='G': G['obj'][k_]=G1['obj'][k_]
    o_=G['obj'][k_]
    if k_ in('AA','AB'):
        T_=o_['T'][o_['mi'][o_['tp']]==o_['mats'].index('chrome')].ravel();o_['P'][T_,2]=np.maximum(o_['P'][T_,2],G['ZH'][k_[1]]+.858)
MAT=G['MAT'];RNG=4.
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
tail=dict(G='G',A='A',B='B',C='C',X='X')
for z in tail:
    a=np.load(f'bk/L{z}.npy').astype('f4')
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
    Image.fromarray((enc*255+.5).clip(0,255).astype('uint8')[::-1]).save(O+f't/L{z}.webp',quality=93,method=5)
    print(z,'couverture',1-m.mean(),'moy',rgb.mean(),os.path.getsize(O+f't/L{z}.webp')//1024,'Ko')
MAT['mur'].update(ns=.13,scale=1.6);MAT['teinte'].update(ns=.13)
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
buf=bytearray();parts=[]
def put(a):
    while len(buf)%4: buf.append(0)
    o=len(buf);buf.extend(a.tobytes());return o
def emit(name,o,L):
    P=np.c_[o['P'][:,0],o['P'][:,2],-o['P'][:,1]].astype('f4');N=np.c_[o['N'][:,0],o['N'][:,2],-o['N'][:,1]]
    mi=o['mi'][o['tp']];gr=np.array(o['grp']) if o['grp'] else None
    keys=sorted({(int(a),g) for a,g in zip(mi,gr[o['tp']] if gr is not None else ['']*len(mi))})
    gt=gr[o['tp']] if gr is not None else np.array(['']*len(mi))
    for a,g in keys:
        T=o['T'][(mi==a)&(gt==g)];l=T.ravel();mm=o['mats'][a]
        cols=[np.round(P[l],4),np.round(N[l],2),np.round(o['u0'][l],4)]
        if o['u1'] is not None: cols.append(o['u1'][l])
        K=np.ascontiguousarray(np.concatenate(cols,1).astype('f4'));_,ix,inv=np.unique(K.view(np.dtype((np.void,K.shape[1]*4))).ravel(),return_index=True,return_inverse=True);inv=inv.ravel()
        n=len(ix);d=dict(z=name,g=g,m=mm,n=n,p=put(P[l][ix]),k=put(np.c_[np.round(N[l][ix]*127),np.zeros(n)].astype('i1')))
        u=o['u0'][l][ix].copy()
        if mm in MAT and 'map' in MAT[mm] or 'nmap' in MAT.get(mm,{}): u-=np.floor(u.min(0))
        d['u']=put(u.astype('f4'))
        if o['u1'] is not None: d['v']=put((np.clip(o['u1'][l][ix],0,1)*65535+.5).astype('u2'))
        if L is not None:
            # moyenne par position+normale (coins confondus)
            K2=np.ascontiguousarray(np.round(np.c_[P[l],N[l]],3).astype('f4'));_,j2=np.unique(K2.view(np.dtype((np.void,24))).ravel(),return_inverse=True);j2=j2.ravel()
            c=np.bincount(j2);S=np.stack([np.bincount(j2,L[l][:,k])/c for k in range(3)],1)[j2][ix]
            if mm.startswith('ph:'): S=np.maximum(S,(np.percentile(S,75,axis=0)*.75 if 'shelves' in mm else np.median(S,0)*.3))
            d['l']=put(np.c_[np.sqrt(np.clip(S/RNG,0,1))*255+.5,np.zeros(n)].astype('u1'))
        d['i']=put(inv.astype('u2' if n<65536 else 'u4'));d['c']=len(inv);d['w']=2 if n<65536 else 4;parts.append(d)
for k,o in G['obj'].items():
    L=None
    if k[0]=='D':
        f=f'bk/{k}.npy';L=np.nan_to_num(np.load(f)) if os.path.exists(f) else np.full((len(o['P']),3),.3,'f4');L=lisse(o,np.minimum(L,12));assert len(L)==len(o['P']),k
    if L is not None and 'tartan' in o['mats']: # plaid fin posé sur le canapé : reprend la lumière du support
        from scipy.spatial import cKDTree
        ti=o['mats'].index('tartan');tt=np.nonzero((o['mi'][o['tp']]==ti)&(o['P'][o['T'][:,0],1]>2.2))[0]
        if not o.get('ret'): o['T'][tt]=o['T'][tt][:,::-1];q_=np.unique(o['T'][tt]);o['N'][q_]*=-1;o['ret']=1
        lm=np.zeros(len(o['P']),bool);lm[o['T'][o['mi'][o['tp']]==ti].ravel()]=1;cu=[i for i,m in enumerate(o['mats']) if m.startswith('sofa')]
        s=np.zeros(len(o['P']),bool);s[o['T'][np.isin(o['mi'][o['tp']],cu)].ravel()]=1;w=L.mean(1);s&=(w>.02)&(o['N'][:,2]>-.2)
        if s.any() and lm.any():
            d,ix=cKDTree(o['P'][s]).query(o['P'][lm],k=6);nb=L[s][ix].mean(1);tmp=L[lm];dk=tmp.mean(1)<.6*nb.mean(1);tmp[dk]=nb[dk];L=L.copy();L[lm]=tmp
    emit(k,o,L)
open(O+'maison.bin','wb').write(buf)
mats={}
used={p['m'] for p in parts}
tx=set()
for m in used|{'verre','miroir'}:
    M=MAT[m];r=dict(col=[round(float(c),4) for c in M['col'][:3]],rough=M['rough'],metal=M['metal'])
    for a in('kind','emit','ns'):
        if M.get(a) not in('',0,None) : r[a]=M[a]
    for a in('map','nmap'):
        if a in M: r[a]=M[a];tx.add(M[a])
    mats[m]=r
sz=0
for t in tx:
    im=Image.open(f'out/t/{t}.png');im.save(O+f't/{t}.webp',quality=80 if t.endswith('_n') else 82,method=5);sz+=os.path.getsize(O+f't/{t}.webp')
im=Image.open('../dl/hdr/lago_disola.jpg').convert('RGB').resize((4096,2048),Image.LANCZOS);a=np.roll(np.asarray(im),int((.75-.70)*4096),1);Image.fromarray(a).save(O+'t/ciel.jpg',quality=84)
r3=lambda v:[round(float(q),3) for q in v]
sp=[dict(k=s['kind'],z=s['zone'],d=s.get('dyn'),f=bool(s.get('frost')),P=[r3((p[0],p[2],-p[1])) for p in s['P']]) for s in G['specials']]
dy={k:dict(z=d['zone'],p=r3((d['pivot'][0],d['pivot'][2],-d['pivot'][1])),a=d['ang'],o=bool(d['open'])) for k,d in G['dyns'].items()}
for s in G['solids']:
    if not isinstance(s,dict) and abs(s[1]-3.55)<.01 and abs(s[3]-3.64)<.01 and s[5]>9.5: s[5]=8.62;print('garde escalier corrigée')
sol=[[round(float(v),3) for v in s] if not isinstance(s,dict) else dict(door=s['door'],r=[round(float(v),3) for v in s['r']]) for s in G['solids']]
fl=[[v if isinstance(v,str) else round(float(v),3) for v in f] for f in G['floors']]
idx={}
live=json.load(open('live.json'))['images'];num=max(int(v[2:].split('.')[0]) for v in live.values())
for f in sorted(os.listdir(O+'t')):
    k_,e_=f.rsplit('.',1)
    if k_ in live: n=live[k_]
    else: num+=1;n=f'i/{num}.{e_}';print('nouvelle image',n)
    os.makedirs(O+'i',exist_ok=True);shutil.copy(O+'t/'+f,O+n);idx[k_]=n
print('images à retirer',[v for k,v in live.items() if k not in idx])
sz2=sum(os.path.getsize(O+'t/'+f) for f in os.listdir(O+'t'))+len(buf)
json.dump(dict(images=idx,poids=sz2,parts=parts,mats=mats,special=sp,dyns=dy,solids=sol,floors=fl,views=G['VIEWS'],rooms=G['ROOMS'],zh=G['ZH']),open(O+'maison.json','w'),separators=(',',':'))
for f in('index.html','app.js'): shutil.copy('page/'+f,O+f)
print('total',sz2>>20,'Mo');print(len(parts),'parts',sum(p['n'] for p in parts),'sommets',sum(p['c'] for p in parts)//3,'tri; bin',len(buf)>>20,'Mo; textures',sz>>10,'Ko; ciel',os.path.getsize(O+'t/ciel.jpg')>>10)

shutil.rmtree(O+'t')
