"""Assemble l'application autonome dans standalone/site (généré). Sans Blender.
Usage : python3 pipeline/web.py"""
import json,shutil,sys
from PIL import Image
from sortie import *
import textures
Image.MAX_IMAGE_PIXELS=None
RNG=4.;SITE=RACINE+'/standalone/site/';O=SITE
buf=bytearray();parts=[]
def put(a):
    while len(buf)%4: buf.append(0)
    o=len(buf);buf.extend(a.tobytes());return o
def emit(name,o,L):
    P=np.c_[o['P'][:,0],o['P'][:,2],-o['P'][:,1]].astype('f4');N=np.c_[o['N'][:,0],o['N'][:,2],-o['N'][:,1]]
    mi=o['mi'][o['tp']];gr=np.array([str(g) for g in o['grp']]) if o['grp'] is not None else None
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

G=corriger(lire_geometrie());MAT=G['MAT'];LUM=lire_lumiere(G)
shutil.rmtree(O,ignore_errors=True);os.makedirs(O+'i')
for k,o in G['obj'].items(): emit(k,o,LUM.get(k))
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
live=json.load(open(RACINE+'/standalone/src/images.json'));num=max(int(v[2:].split('.')[0]) for v in live.values());idx={}
def nom(k,ext):
    global num
    if k not in live: num+=1;live[k]=f'i/{num}.{ext}';print('nouvelle image',live[k])
    idx[k]=live[k];return O+live[k]
for t in sorted(tx): Image.open(textures.image(t,MAT)).save(nom(t,'webp'),quality=80 if t.endswith('_n') else 82,method=5)
for z in 'ABCGX': shutil.copy(RACINE+f'/core/lighting/L{z}.webp',nom('L'+z,'webp'))
im=Image.open(RACINE+'/assets/hdri/lago_disola_4096.png');a=np.roll(np.asarray(im),int((.75-.70)*4096),1);Image.fromarray(a).save(nom('ciel','jpg'),quality=84)
r3=lambda v:[round(float(q),3) for q in v]
sp=[dict(k=s['kind'],z=s['zone'],d=s.get('dyn'),f=bool(s.get('frost')),P=[r3((p[0],p[2],-p[1])) for p in s['P']]) for s in G['specials']]
dy={k:dict(z=d['zone'],p=r3((d['pivot'][0],d['pivot'][2],-d['pivot'][1])),a=d['ang'],o=bool(d['open'])) for k,d in G['dyns'].items()}
sol=[[round(float(v),3) for v in s] if not isinstance(s,dict) else dict(door=s['door'],r=[round(float(v),3) for v in s['r']]) for s in G['solids']]
fl=[[v if isinstance(v,str) else round(float(v),3) for v in f] for f in G['floors']]
sz2=sum(os.path.getsize(O+v) for v in idx.values())+len(buf)
json.dump(dict(images=dict(sorted(idx.items())),poids=sz2,parts=parts,mats=mats,special=sp,dyns=dy,solids=sol,floors=fl,views=G['VIEWS'],rooms=G['ROOMS'],zh=G['ZH']),open(O+'maison.json','w'),separators=(',',':'))
json.dump(live,open(RACINE+'/standalone/src/images.json','w'),indent=0)
for f in('index.html','app.js'): shutil.copy(RACINE+'/standalone/src/'+f,O+f)
print('application :',O,sz2>>20,'Mo,',len(parts),'lots,',sum(p['c'] for p in parts)//3,'triangles')
