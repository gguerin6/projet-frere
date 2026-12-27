"""Cotes de l'enveloppe, repère local, menuiseries et mobilier paramétrique."""
from lib import *
import math
pi=math.pi
# --- cotes de l'enveloppe : core/data/building.json fait autorité ---
import json
from mathutils.bvhtree import BVHTree
BAT=json.load(open(RACINE+'/core/data/building.json',encoding='utf-8'));_e=BAT['enveloppe'];_n=BAT['niveaux'];_o=BAT['ouvertures']
W,DP,t,XR=_e['largeur'],_e['profondeur'],_e['epaisseur_murs'],_e['faitage_x']; ix0,ix1,iy0,iy1=t,W-t,t,DP-t
zA,cA,zB,cB,zC=_n['n1']['sol'],_n['n1']['plafond'],_n['n2']['sol'],_n['n2']['plafond'],_n['combles']['sol'];ridge,sl=_e['faitage_z_interieur'],_e['pente_toit']
ZH.update(A=zA,B=zB,C=zC)
rz_=lambda x:ridge-abs(x-XR)*sl
_op=lambda *i:[tuple(_o[k]['rect']) for k in i]
S1=_op('n1-porte-fenetre-1','n1-porte-fenetre-2','n1-porte-fenetre-3')
S2=_op('n2-fenetre-sud-1','n2-fenetre-sud-2','n2-fenetre-sud-3')
SG=_op('rdc-porte-garage')
E1=_op('n1-porte-terrasse','n1-fenetre-est');E2=_op('n2-fenetre-est')
N2=_op('n2-fenetre-nord','n2-baie-nord');LUC=_op('combles-lucarne')[0]
N1=_op('n1-fenetre-nord') # existence signalée par l'utilisateur, cotes supposées
PS=_op('combles-fenetre-pignon-so','combles-fenetre-pignon-se');PN=_op('combles-fenetre-pignon-ne') # percements proposés des pignons
PG=_op('rdc-passage-garages');GP=_op('rdc-garage-porte-1','rdc-garage-porte-2')
class place:
    """repère local -> maison : rotation k*90 puis translation, appliqué à tout ce qui est créé dedans"""
    def __init__(s,k,tx,ty): s.k=k%4;s.t=(tx,ty)
    def f(s,x,y):
        for _ in range(s.k): x,y=-y,x
        return x+s.t[0],y+s.t[1]
    def __enter__(s): PLACE.append((s.k,s.t));s.n=(len(patches),{k:len(v) for k,v in dense.items()},len(specials),len(solids),len(lights),set(dyns),len(floors))
    def __exit__(s,*a):
        PLACE.pop();p,d,sp,so,li,dy,fl=s.n;g=lambda q:(*s.f(q[0],q[1]),q[2])
        for q in patches[p:]: q['P']=[g(v) for v in q['P']]
        for k,v in dense.items():
            for i in range(d.get(k,0),len(v)):
                m,vs,*r=v[i];vs=np.array(vs);X,Y=vs[:,0].copy(),vs[:,1].copy()
                for _ in range(s.k): X,Y=-Y,X
                vs[:,0],vs[:,1]=X+s.t[0],Y+s.t[1];v[i]=(m,vs,*r)
        for q in specials[sp:]: q['P']=[g(v) for v in q['P']]
        def bb(r): 
            a,b=s.f(r[0],r[1]),s.f(r[2],r[3]);return [min(a[0],b[0]),min(a[1],b[1]),max(a[0],b[0]),max(a[1],b[1]),*r[4:]]
        for i in range(so,len(solids)): 
            q=solids[i]
            if isinstance(q,dict): q['r']=bb(q['r'])
            else: solids[i]=bb(q)
        for q in lights[li:]:
            q['p']=g(q['p'])
            if q['kind']=='area' and s.k%2: q['size']=(q['size'][1],q['size'][0])
        for k in set(dyns)-dy:
            dyns[k]['pivot']=g(dyns[k]['pivot'])
            if dyns[k]['glisse']:
                X,Y=dyns[k]['glisse']
                for _ in range(s.k): X,Y=-Y,X
                dyns[k]['glisse']=(X,Y)

# ---------- menuiseries ----------
@gen
def frenchdoor(zone,id,a,b,z0,z1,ang=88):
    y=.26;fr=.05
    box(zone,'chene',(a,y-.04,z0),(a+fr,y+.04,z1));box(zone,'chene',(b-fr,y-.04,z0),(b,y+.04,z1));box(zone,'chene',(a,y-.04,z1-fr),(b,y+.04,z1))
    box(zone,'granit',(a,-.015,z0-.02),(b,t,z0+.012),skip='B')
    m=(a+b)/2
    for k,(x0,x1,px,s) in enumerate(((a+fr,m-.002,a+fr,-1),(m+.002,b-fr,b-fr,1))):
        with dyn(f'{id}{k}',zone,(px,y+.02,z0),ang if s<0 else -ang,False,f'{id}{1-k}'):
            part(f'vantail-{k+1}',f'vantail {k+1}','porte');w=.075;z=z0+.018;yy=(y-.028,y+.028);top=z1-fr-.004
            rbox(zone,'chene',(x0,yy[0],z),(x0+w,yy[1],top),.006);rbox(zone,'chene',(x1-w,yy[0],z),(x1,yy[1],top),.006)
            rbox(zone,'chene',(x0+w,yy[0],z),(x1-w,yy[1],z+.14),.006);rbox(zone,'chene',(x0+w,yy[0],top-w),(x1-w,yy[1],top),.006)
            if s<0:
                hx=x1-.035;sweep(zone,'noir',[(hx,yy[1],z+1.0),(hx,yy[1]+.045,z+1.0),(hx-.11,yy[1]+.045,z+1.0)],.008,8)
            specials.append(dict(kind='glass',zone=zone,dyn=f'{id}{k}',P=[(x0+w,y,z+.14),(x1-w,y,z+.14),(x1-w,y,top-w),(x0+w,y,top-w)]))
    part(None)
    solids.append(dict(door=f'{id}0',r=[a,.18,b,.34,z0,z1]))
@gen
def curtains(zone,a,b,z0,z1,y=.65):
    sweep(zone,'noir',[(a-.42,y,z1),(b+.42,y,z1)],.012,8)
    for x0,x1 in((a-.38,a+.02),(b-.02,b+.38)):
        nx,nz=46,14;vs=[];fs=[]
        for j in range(nz+1):
            v=j/nz
            for i in range(nx+1):
                u=i/nx;am=.028+.012*(1-v);vs.append((x0+(x1-x0)*u+.008*math.sin(7*v+u*3),y+am*math.sin(u*2*pi*5+.5*math.sin(3*v)),z0+.015+(z1-z0-.03)*v))
        for j in range(nz):
            for i in range(nx): N=nx+1;fs.append((j*N+i,j*N+i+1,j*N+N+i+1,j*N+N+i))
        add(zone,'voile',vs,fs)
@gen
def windowfix(zone,face,a,b,z0,z1,y,bars=False,mat_='chene'):
    """châssis fixe ; face 'N'/'S' (plan y) ou 'W' (plan x)"""
    fr=.06
    def bx(p,q,m=mat_):
        if face in'NS': box(zone,m,(p[0],y-.03,p[1]),(q[0],y+.03,q[1]))
        else: box(zone,m,(y-.03,p[0],p[1]),(y+.03,q[0],q[1]))
    bx((a,z0),(a+fr,z1));bx((b-fr,z0),(b,z1));bx((a+fr,z0),(b-fr,z0+fr));bx((a+fr,z1-fr),(b-fr,z1))
    if b-a>.9: m=(a+b)/2;bx((m-.045,z0+fr),(m+.045,z1-fr))
    P=[(a+fr,z0+fr),(b-fr,z0+fr),(b-fr,z1-fr),(a+fr,z1-fr)]
    specials.append(dict(kind='glass',zone=zone,P=[(p[0],y,p[1]) if face in 'NS' else (y,p[0],p[1]) for p in P],frost=(face=='W' and bars)))
@gen
def door(zone,id,axis,a,b,at,z0,h=2.04,hinge=0,ang=88,open0=True,style='chene'):
    """porte battante intérieure. axis 'x' : baie le long de x à y=at ; mur 9 cm. hinge 0 => charnière côté a. ang signe = sens"""
    T=.045;c=.05;e=.012;zt=z0+h+.05
    pt=(lambda u,v,k:(u,at-T+v,k)) if axis=='x' else (lambda u,v,k:(at-T+v,u,k))
    # montants et traverse ; leur dos, noyé dans la cloison, ne dépasse que de 1,2 cm de chaque côté
    for s0,s1,dos in((a-c,a+.015,'W' if axis=='x' else 'S'),(b-.015,b+c,'E' if axis=='x' else 'N')): box(zone,'chene',pt(s0,-e,z0),pt(s1,2*T+e,zt),skip='TB'+dos)
    box(zone,'chene',pt(a+.015,-e,z0+h-.015),pt(b-.015,2*T+e,zt),skip='T'+('WE' if axis=='x' else 'NS'))
    for v0,v1 in((-e,0),(2*T,2*T+e)):
        box(zone,'chene',pt(a-c,v0,z0),pt(b+c,v1,zt),skip='B'+('NS' if axis=='x' else 'WE'),lm=.4)
    part('vantail','vantail','porte')
    pv=a+.017 if hinge==0 else b-.017
    piv=(pv,at,z0) if axis=='x' else (at,pv,z0)
    with dyn(id,zone,piv,ang,open0):
        x0,x1=a+.018,b-.018;r=(x0,-.02,z0+.008),(x1,.02,z0+h-.018)
        if axis=='x': rbox(zone,style,(x0,at-.02,r[0][2]),(x1,at+.02,r[1][2]),.003)
        else: rbox(zone,style,(at-.02,x0,r[0][2]),(at+.02,x1,r[1][2]),.003)
        hx=x1-.06 if hinge==0 else x0+.06;d=-.11 if hinge==0 else .11
        for s in(-1,1):
            P=[(hx,s*.02),(hx,s*.065),(hx+d,s*.065)]
            sweep(zone,'noir',[((p,at+q,z0+1.0) if axis=='x' else (at+q,p,z0+1.0)) for p,q in P],.009,8)
    part(None)
    solids.append(dict(door=id,r=[a,at-.05,b,at+.05,z0,z0+h] if axis=='x' else [at-.05,a,at+.05,b,z0,z0+h]))
@gen
def spot(zone,x,y,z,p=9):
    lathe(zone+'T','blanc',[(.045,0),(.045,-.005),(.035,-.005),(.035,-.002)],(x,y,z),20)
    lathe(zone+'T','lampe',[(.034,-.003),(.0001,-.003)][::1],(x,y,z),16)
    light('spot',(x,y,z-.02),.05,p)

# ---------- mobilier ----------
@gen
def chair(zone,x,y,z,rz,m='linvert',l=.56):
    """chaise coque ; l = largeur hors tout"""
    k=l/.56;P=lambda p:xf([(p[0]*k,p[1]*k,p[2])],(x,y,z),rz)[0]
    # assise + dossier enveloppant
    soft(zone,m,tuple(P((0,0,.455))),(.46*k,.45*k,.07),.03,.012,8,rz)
    nx,nz=18,7;vs=[];fs=[]
    for s in(0,1):
        for j in range(nz+1):
            v=j/nz
            for i in range(nx+1):
                a=(i/nx-.5)*2.5;R=.245+(.03 if s else 0)+.02*v
                e=math.sqrt(max(0,1-(abs(i/nx-.5)*2)**6))
                h=.50+.32*v*(.55+.45*e) ; vs.append((k*R*math.sin(a),k*R*math.cos(a)*.98,h))
    N=nx+1;M=N*(nz+1)
    for j in range(nz):
        for i in range(nx):
            f=(j*N+i,j*N+i+1,j*N+N+i+1,j*N+N+i);fs.append(f);fs.append(tuple(M+q for q in f[::-1]))
    for i in range(nx):
        o=nz*N;fs.append((o+i,o+i+1,M+o+i+1,M+o+i));fs.append((i+1,i,M+i,M+i+1))
    for j in range(nz): fs.append((j*N,j*N+N,M+j*N+N,M+j*N));fs.append((j*N+N+nx,j*N+nx,M+j*N+nx,M+j*N+N+nx))
    add(zone,m,xf(vs,(x,y,z),rz),fs)
    for sx in(-1,1):
        for sy in(-1,1): sweep(zone,'chene',[P((sx*.17,sy*.16,.43)),P((sx*.215,sy*.21,0))],[.018,.011],10)
@gen
def sofa(zone,x,y,z,rz,L=2.1,m='sofa',cush=('linocre','teddy'),depth=.92,n=None,bras=.18):
    """canapé ; n = nombre de places (assises de 55 cm au moins), bras = largeur d'un accoudoir"""
    f=lambda c:tuple(xf([c],(x,y,z),rz)[0]);d=depth;deb=len(dense.get(cur[0] or zone,[]))
    soft(zone,m,f((0,0,.24)),(L-.016,d-.016,.20),.035,0,10,rz) # en retrait de 8 mm : pas de face commune avec les accoudoirs
    for s in(-1,1): soft(zone,m,f((s*(L/2-bras/2),0,.34)),(bras,d,.42),min(.06,bras/2-.005),.0,10,rz)
    soft(zone,m,f((0,d/2-.10,.46)),(L-2*bras+.06,.20,.56),.06,0,10,rz)
    n_=n or (3 if L>2.2 else 2);w=(L-2*bras-.02)/n_
    for i in range(n_):
        u=(i-(n_-1)/2)*w
        soft(zone,m,f((u,-.09,.41)),(w-.01,d-.22,.17),.055,.022,14,rz)
        soft(zone,m,f((u,d/2-.27,.66)),(w-.02,.17,.42),.07,.03,14,rz,rx=-.16)
    for sx in(-1,1):
        for sy in(-1,1): sweep(zone,'chene',[f((sx*(L/2-.12),sy*(d/2-.1),.15)),f((sx*(L/2-.10),sy*(d/2-.08),0))],[.022,.015],10)
    Vb,Fb=[],[]
    for q_ in dense[cur[0] or zone][deb:]: Fb+=[[len(Vb)+i for i in g] for g in q_[2]];Vb+=[tuple(p) for p in q_[1]]
    arbre=BVHTree.FromPolygons(Vb,Fb)
    pillow(zone,cush[0],f((-L/2+.40,-.02,.70)),.46,.46,.17,rz,rx=pi/2-.42,ry=.0)
    pillow(zone,cush[1],f((-L/2+.72,-.06,.67)),.42,.42,.16,rz+.12,rx=pi/2-.5)
    pillow(zone,cush[1],f((L/2-.42,-.02,.69)),.46,.46,.17,rz-.1,rx=pi/2-.42)
    # plaid posé sur l'accoudoir
    nx,ny=16,34;vs=[];path=[]
    a,h_=L/2-bras/2,bras/2
    prof=[(a-.32,.505),(a-.2,.515),(a-h_-.03,.53),(a-h_-.01,.57),(a,.568),(a+h_+.005,.56),(a+h_+.018,.50),(a+h_+.02,.35),(a+h_+.025,.18)]
    P=np.array(prof);s=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];q=np.linspace(0,s[-1],ny+1)
    px,pz=np.interp(q,s,P[:,0]),np.interp(q,s,P[:,1]);uv=[];F=[]
    X=px[:,None]+.004*np.sin(np.arange(nx+1)*1.7+np.arange(ny+1)[:,None]*.3);Y=-.38+.55*np.arange(nx+1)/nx+.01*np.sin(np.arange(ny+1)*.35)[:,None]
    # posé sur l'assise et l'accoudoir réels : hauteur touchée, tendue au-dessus des creux, puis lissée
    H=np.repeat(pz[:,None],nx+1,1);haut=px<a+h_-.005
    for j in np.nonzero(haut)[0]:
        for i in range(nx+1):
            p=arbre.ray_cast(V(f((X[j,i],Y[j,i],1.1))),V((0,0,-1)))[0]
            if p: H[j,i]=p.z-z
    k=int(haut.sum());T=H[:k].copy();E=np.pad(T,((2,2),(1,1)),'edge')
    T=np.max([E[a_:a_+k,b_:b_+nx+1] for a_ in range(5) for b_ in range(3)],0)
    for _ in range(3): E=np.pad(T,1,'edge');T=np.maximum((E[:-2,1:-1]+E[2:,1:-1]+E[1:-1,:-2]+E[1:-1,2:]+4*T)/8,H[:k])
    H[:k]=T
    for j in range(ny+1):
        for i in range(nx+1): vs.append((X[j,i],Y[j,i],H[j,i]+.008+.002*math.sin(i*2.1)))
    for j in range(ny):
        for i in range(nx):
            N=nx+1;f_=(j*N+i,j*N+N+i,j*N+N+i+1,j*N+i+1);F.append(f_);uv+=[((k%N)/nx,q[k//N]/.55) for k in f_]
    add(zone,'tartan',xf(vs,(x,y,z),rz),F,uv)
DUV={}
def drape(size,h,over):
    """couette : drapé calculé par simulation de tissu, puis lissé. Le dessous se limite à la bande visible des bords."""
    key=(size,h,over)
    if key in DUV: return DUV[key]
    w,l=size;sc=bpy.context.scene;keep=list(bpy.data.objects)
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,h/2));c=bpy.context.object;c.scale=(w-.06,l-.02,h);c.modifiers.new('b','BEVEL').width=.05;c.modifiers['b'].segments=4;c.modifiers.new('c','COLLISION');c.collision.thickness_outer=.012
    n=60;nn=n+1;me=bpy.data.meshes.new('d');W_=w+2*over;L_=l*.74;vs=[];fs=[]
    for j in range(nn):
        for i in range(nn):
            x=-W_/2+W_*i/n;y=-l/2-over+(L_+over)*j/n
            vs.append((x+.010*math.sin(y*19),y,h+.02+(.03+.018*math.sin(x*13+y*10)*math.cos(y*8))*min(1,(n-j)/9)))
    # coins arrondis côté pied : un coin carré pendrait en pointe jusqu'au sol
    Rc=over+.03;cx,cy=W_/2-Rc,-l/2-over+Rc
    for i,(x,y,zz) in enumerate(vs):
        p,q=(abs(x)-cx)/Rc,(cy-y)/Rc
        if p>0 and q>0: p,q=min(p,1),min(q,1);vs[i]=(math.copysign(cx+Rc*p*math.sqrt(1-q*q/2),x),cy-Rc*q*math.sqrt(1-p*p/2),zz)
    for j in range(n):
        for i in range(n): f=j*nn+i;fs.append((f,f+1,f+nn+1,f+nn))
    me.from_pydata(vs,[],fs);o=bpy.data.objects.new('d',me);sc.collection.objects.link(o)
    m=o.modifiers.new('cl','CLOTH');s=m.settings;s.quality=6;s.mass=.35;s.tension_stiffness=12;s.bending_stiffness=2.5;s.air_damping=2;m.collision_settings.use_self_collision=False;m.collision_settings.distance_min=.012
    sc.frame_start=1;sc.frame_end=70;m.point_cache.frame_end=70
    vg=o.vertex_groups.new(name='p');vg.add([n*nn+i for i in range(int(n*.25),int(n*.75))],1,'REPLACE');s.vertex_group_mass='p'
    for f in range(1,71): sc.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get();e=o.evaluated_get(dg).to_mesh();G=np.array([v.co for v in e.vertices]).reshape(nn,nn,3)
    for _ in range(4): # lissage : une couette garnie ne garde pas les petits plis d'un drap
        I=G.copy();I[1:-1,1:-1]=(G[:-2,1:-1]+G[2:,1:-1]+G[1:-1,:-2]+G[1:-1,2:])/4
        for a in(0,-1): I[a,1:-1]=(G[a,:-2]+G[a,2:])/2;I[1:-1,a]=(G[:-2,a]+G[2:,a])/2
        G=G*.4+I*.6
    nm=np.cross(np.gradient(G,axis=1),np.gradient(G,axis=0));nm/=np.linalg.norm(nm,axis=2,keepdims=True)
    # épaissir : bord arrondi, plein gonflant à 12 cm du bord
    u=np.arange(nn)/n;ed=np.minimum(np.minimum(u,1-u)[None,:]*12,1)**.5*np.minimum(np.minimum(u,1-u)[:,None]*12,1)**.5
    P=G.reshape(-1,3);Q=(G+nm*(.045*ed)[...,None]).reshape(-1,3)
    k_=6;bande=[f for f in fs if min(f[0]%nn,f[0]//nn,n-1-f[0]%nn,n-1-f[0]//nn)<k_];ix={v:i for i,v in enumerate(sorted({v for f in bande for v in f}))}
    N=nn*nn;F2=[tuple(f) for f in fs]+[tuple(N+ix[q] for q in f[::-1]) for f in bande];src=list(range(N))+list(ix)
    V2=np.r_[Q,P[list(ix)]];uvs=[(vs[src[k]][0]/.28,vs[src[k]][1]/.28) for f in F2 for k in f]
    for ob in [ob for ob in bpy.data.objects if ob not in keep]: bpy.data.objects.remove(ob)
    sc.frame_set(1);DUV[key]=(V2,F2,uvs);print('drapé',key,V2.min(0),V2.max(0));return DUV[key]
@gen
def bed(zone,x,y,z,rz,w=1.4,l=2.0,duvet='linblanc',thr='tartan',head=True,low=.0):
    """tête vers +y local"""
    f=lambda c:tuple(xf([c],(x,y,z),rz)[0]);b=.30-low
    soft(zone,'chenefonce',f((0,0,b-.09)),(w+.06,l+.04,.10),.012,0,6,rz)
    soft(zone,'joint',f((0,0,(b-.14)/2)),(w-.2,l-.2,max(.02,b-.14)),.01,0,4,rz)
    soft(zone,'linblanc',f((0,0,b+.07)),(w,l,.22),.05,.0,12,rz)
    P,F,uv=drape((w,l),.18,.19 if low==0 else .14);add(zone,duvet,xf(P,f((0,0,b)),rz),F,uv)
    npl=2 if w>1.2 else 1
    for k in range(npl):
        px=(k-.5)*w*.48 if npl==2 else 0
        pillow(zone,'linblanc',f((px,l/2-.30,b+.29)),.62,.46,.17,rz,rx=.38)
        pillow(zone,duvet if duvet!='linblanc' else 'linvert',f((px*.95,l/2-.50,b+.33)),.5,.38,.15,rz,rx=.75)
    if head: soft(zone,'linvert',f((0,l/2+.06,.55)),(w+.3,.09,.95-.0),.035,.01,10,rz)
@gen
def pic(zone,m,c,w,h,face):
    x,y,z=c;d=.022
    if face=='E': # accroché au mur ouest, regarde l'est
        box(zone,'chene',(x,y-w/2,z-h/2),(x+d,y+w/2,z+h/2),skip='W');rect(zone,m,(x+d+.001,y-w/2+.02,z-h/2+.02),(0,1,0),(0,0,1),w-.04,h-.04,fit=True)
    if face=='W':
        box(zone,'chene',(x-d,y-w/2,z-h/2),(x,y+w/2,z+h/2),skip='E');rect(zone,m,(x-d-.001,y+w/2-.02,z-h/2+.02),(0,-1,0),(0,0,1),w-.04,h-.04,fit=True)
    if face=='S':
        box(zone,'chene',(x-w/2,y-d,z-h/2),(x+w/2,y,z+h/2),skip='N');rect(zone,m,(x-w/2+.02,y-d-.001,z-h/2+.02),(1,0,0),(0,0,1),w-.04,h-.04,fit=True)
    if face=='N':
        box(zone,'chene',(x-w/2,y,z-h/2),(x+w/2,y+d,z+h/2),skip='S');rect(zone,m,(x+w/2-.02,y+d+.001,z-h/2+.02),(-1,0,0),(0,0,1),w-.04,h-.04,fit=True)
def coupole(zone,m,mi,c,r,h,seg=36,e=.004,n=10):
    """abat-jour ouvert vers le bas : dessus m, intérieur mi"""
    A=np.linspace(0,1.45,n);pr=[(r*math.cos(a)**.72,h*math.sin(a)/math.sin(1.45)) for a in A]
    ring=lambda P:[(c[0]+R*math.cos(2*math.pi*k/seg),c[1]+R*math.sin(2*math.pi*k/seg),c[2]+z) for R,z in P for k in range(seg)]
    F=[(i*seg+k,i*seg+(k+1)%seg,(i+1)*seg+(k+1)%seg,(i+1)*seg+k) for i in range(n-1) for k in range(seg)];b=n*seg
    add(zone,m,ring([*pr,(r-e,0)]),F+[(k,b+k,b+(k+1)%seg,(k+1)%seg) for k in range(seg)])
    add(zone,mi,ring([(R-e,max(0,z-e)) for R,z in pr]),[f[::-1] for f in F])
@gen
def pendant(zone,x,y,z0,ztop,r=.16,m='noir',p=25):
    """suspension : coupole ouverte, claire à l'intérieur"""
    h=r*.84;sweep(zone+'T','noir',[(x,y,z0+h+.03),(x,y,ztop)],.003,6)
    coupole(zone+'T',m,'blanc',(x,y,z0),r,h)
    lathe(zone+'T',m,[(r*.23,-.006),(r*.20,.012),(.014,.022),(.010,.045)],(x,y,z0+h),20)
    lathe(zone+'T','lampe',[(.0001,-.02),(.022,-.012),(.034,.010),(.034,.03),(.018,.055),(.0001,.06)],(x,y,z0+.02),18)
    light('point',(x,y,z0-.03),.05,p)
@gen
def rug(zone,m,x0,y0,x1,y1,z): soft(zone,m,((x0+x1)/2,(y0+y1)/2,z+.011),(x1-x0,y1-y0,.022),.01,.0,22)
@gen
def tap(zone,x,y,z,h=.32,d=.2,m='noir',face=-1):
    sweep(zone,m,[(x,y,z),(x,y,z+h-.08)]+arc((x,y,z+h-.08),(x,y+face*d,z+h-.09),(x,y+face*d/2,z+h+.10),8)+[(x,y+face*d,z+h-.13)],.012,10)
    sweep(zone,m,[(x+.012,y,z+.06),(x+.07,y,z+.075)],.006,8)
@gen
def wc(zone,x,y,z,rz):
    """dos en +y local"""
    loft(zone,'ceram',[(0,.0,.12,.10,.16,2.4),(0,-.02,.20,.13,.21,2.4),(0,-.03,.30,.17,.255,2.3),(0,-.03,.385,.18,.265,2.3),(0,-.03,.40,.178,.262,2.3)],36,rz,(x,y,z))
    loft(zone,'blanc',[(0,-.03,.402,.182,.267,2.3),(0,-.03,.42,.183,.268,2.3),(0,-.03,.428,.178,.262,2.3)],36,rz,(x,y,z))
@gen
def nightstand(zone,x,y,z,rz=0,lamp=True):
    f=lambda a,b:(xf([a],(x,y,z),0)[0],xf([b],(x,y,z),0)[0])
    a,b=f((-.2,-.18,.28),(.2,.18,.46));rbox(zone,'chene',a,b,.008)
    for sx in(-1,1):
        for sy in(-1,1): sweep(zone,'chene',[(x+sx*.16,y+sy*.14,z+.29),(x+sx*.18,y+sy*.16,z)],[.014,.01],8)
    if lamp: part('lampe','lampe de chevet','eclairage')
    if lamp:
        lathe(zone,'ceram',[(.055,0),(.075,.05),(.06,.12),(.018,.16),(.012,.2)],(x,y,z+.46),24)
        lathe(zone,'lampe',[(.115,.18),(.085,.36)],(x,y,z+.46),28) ;light('point',(x,y,z+.46+.27),.06,7)
@gen
def wardrobe(zone,x0,y0,x1,y1,z,h,n,face='S',m='chene'):
    box(zone,'joint',(x0+.016,y0+.02 if face=='S' else y0,z),(x1-.016,y1,z+h-.001),skip='NB' if face=='S' else 'B');box(zone,m,(x0,y0+.02,z),(x0+.015,y1,z+h),skip='NB');box(zone,m,(x1-.015,y0+.02,z),(x1,y1,z+h),skip='NB')
    w=(x1-x0)/n
    for i in range(n): box(zone,m,(x0+i*w+.002,y0,z+.06),(x0+(i+1)*w-.002,y0+.02,z+h-.003),skip='N')
    for i in range(1,n,2): sweep(zone,'noir',[(x0+i*w-.03,y0-.02,z+.95),(x0+i*w-.03,y0-.02,z+1.25)],.006,8);sweep(zone,'noir',[(x0+i*w+.03,y0-.02,z+.95),(x0+i*w+.03,y0-.02,z+1.25)],.006,8)
    box(zone,'joint',(x0,y0+.03,z),(x1,y0+.04,z+.06));solid(zone,x0,y0,x1,y1)
@gen
def coats(zone,x0,x1,y,z,face=-1):
    """patère + manteaux contre un mur (plan y), face -1 = regarde le sud"""
    box(zone,'chene',(x0,y,z+1.62),(x1,y+face*.025,z+1.74),skip='N' if face<0 else 'S')
    n=int((x1-x0)/.18)
    for i in range(n): 
        x=x0+(i+.5)*(x1-x0)/n;sweep(zone,'noir',[(x,y+face*.02,z+1.67),(x,y+face*.07,z+1.66),(x,y+face*.08,z+1.70)],.006,8)
