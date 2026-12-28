"""Cotes de l'enveloppe, repère local, menuiseries et mobilier paramétrique."""
from lib import *
from pieces import PIECES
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
PS=_op('combles-fenetre-pignon-se');PN=_op('combles-fenetre-pignon-ne') # percements proposés des pignons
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

class penche:
    """repère local -> repère courant, rotation quelconque ; seulement pour des formes denses (add, tole, sweep, lathe, rbox…)"""
    def __init__(s,loc,rx=0,ry=0,rz=0): s.a=(loc,rz,rx,ry)
    def __enter__(s): s.n={k:len(v) for k,v in dense.items()}
    def __exit__(s,*a):
        for k,v in dense.items():
            for i in range(s.n.get(k,0),len(v)): m,vs,*r=v[i];v[i]=(m,xf(vs,*s.a),*r)

# ---------- menuiseries ----------
@gen
def frenchdoor(zone,id,a,b,z0,z1,ang=88):
    y=.26;fr=.05
    box(zone,'chene',(a,y-.04,z0),(a+fr,y+.04,z1));box(zone,'chene',(b-fr,y-.04,z0),(b,y+.04,z1));box(zone,'chene',(a,y-.0395,z1-fr),(b,y+.0405,z1))  # un demi-millimètre d'écart : deux faces dans le même plan font une tache noire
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
def rideau(zone,m,x0,x1,z0,z1,y,prof=.045,ampleur=2.0,graine=0,f=None):
    """rideau à plis souples, de x0 à x1 : plis serrés à la tringle, de largeur inégale, qui s'ouvrent et se couchent vers le bas ; f : repère du rideau -> maison"""
    rnd=np.random.default_rng(1798+graine);L=abs(x1-x0);n=max(3,round(L*ampleur/.23));e=2 if FIN else 1;nx,nz=n*10*e,18*e
    c=np.cumsum(rnd.uniform(.65,1.35,n+1));c=(c-c[0])/(c[-1]-c[0])                          # bords des plis en haut
    d=np.clip(c+rnd.normal(0,.20/n,n+1),0,1);d[0],d[-1]=0,1;d.sort()                         # et en bas : ils se décalent
    am=prof*rnd.uniform(.75,1.15,n);u=np.linspace(0,n,nx+1);i=np.minimum(u.astype(int),n-1);t_=u-i;G=np.zeros((nz+1,nx+1,3))
    for j in range(nz+1):
        v=j/nz;k=(1-v)**1.3 # 0 en haut, 1 en bas
        X=(c[i]*(1-t_)+c[np.minimum(i+1,n)]*t_)*(1-k)+(d[i]*(1-t_)+d[np.minimum(i+1,n)]*t_)*k
        o=np.sin(2*math.pi*t_);o=np.sign(o)*np.abs(o)**.8
        Y=am[i]*o*(.72+.42*k)+.012*k*np.sin(5*X+graine)+.004*np.sin(9*v+3*X*n)*k
        G[j]=np.c_[x0+(x1-x0)*X+.010*k*np.sin(2*math.pi*t_+1.1),y+Y,np.full(nx+1,z0+.012+(z1-z0-.012)*v)]
    P=G.reshape(-1,3);N=nx+1;F=[(j*N+q,j*N+q+1,j*N+N+q+1,j*N+N+q) for j in range(nz) for q in range(nx)];sc_=MAT[m]['scale']
    uv=[((q%N)/nx*L*ampleur/sc_,(q//N)/nz*(z1-z0)/sc_) for g in F for q in g]
    add(zone,m,P if f is None else np.array([f(tuple(p)) for p in P]),F,uv,ang=80)
@gen
def curtains(zone,a,b,z0,z1,y=.65):
    sweep(zone,'noir',[(a-.42,y,z1),(b+.42,y,z1)],.012,10)
    for x in(a-.43,b+.43): lathe(zone,'noir',[(.0001,-.020),(.014,-.014),(.020,0),(.014,.014),(.0001,.020)],(x,y,z1),12)
    for i,(x0,x1) in enumerate(((a-.38,a+.02),(b-.02,b+.38))): rideau(zone,'voile',x0,x1,z0,z1-.014,y,graine=round(a*100)+i)
@gen
def windowfix(zone,face,a,b,z0,z1,y,bars=False,mat_='chene',depoli=False):
    """châssis fixe ; face 'N'/'S' (plan y) ou 'W' (plan x) ; depoli : verre qui laisse passer le jour sans laisser voir"""
    fr=.06
    def bx(p,q,m=mat_):
        if face in'NS': box(zone,m,(p[0],y-.03,p[1]),(q[0],y+.03,q[1]))
        else: box(zone,m,(y-.03,p[0],p[1]),(y+.03,q[0],q[1]))
    bx((a,z0),(a+fr,z1));bx((b-fr,z0),(b,z1));bx((a+fr,z0),(b-fr,z0+fr));bx((a+fr,z1-fr),(b-fr,z1))
    if b-a>.9: m=(a+b)/2;bx((m-.045,z0+fr),(m+.045,z1-fr))
    P=[(a+fr,z0+fr),(b-fr,z0+fr),(b-fr,z1-fr),(a+fr,z1-fr)]
    specials.append(dict(kind='glass',zone=zone,P=[(p[0],y,p[1]) if face in 'NS' else (y,p[0],p[1]) for p in P],frost=depoli or (face=='W' and bars)))
@gen
def door(zone,id,axis,a,b,at,z0,h=2.04,hinge=0,ang=88,open0=True,style='chene',plaque=False):
    """porte battante intérieure. axis 'x' : baie le long de x à y=at ; mur 9 cm. hinge 0 => charnière côté a. ang signe = sens
    plaque : charnières au nu de la cloison, côté ouverture ; la porte peut s'ouvrir à 175° et se ranger à plat contre le mur"""
    T=.045;c=.05;e=.012;zt=z0+h+.05
    pt=(lambda u,v,k:(u,at-T+v,k)) if axis=='x' else (lambda u,v,k:(at-T+v,u,k))
    # montants et traverse ; leur dos, noyé dans la cloison, ne dépasse que de 1,2 cm de chaque côté
    for s0,s1,dos in((a-c,a+.015,'W' if axis=='x' else 'S'),(b-.015,b+c,'E' if axis=='x' else 'N')): box(zone,'chene',pt(s0,-e,z0),pt(s1,2*T+e,zt),skip='TB'+dos)
    box(zone,'chene',pt(a+.015,-e,z0+h-.015),pt(b-.015,2*T+e,zt),skip='T'+('WE' if axis=='x' else 'NS'))
    for v0,v1 in((-e,0),(2*T,2*T+e)):
        box(zone,'chene',pt(a-c,v0,z0),pt(b+c,v1,zt),skip='B'+('NS' if axis=='x' else 'WE'),lm=.4)
    part('vantail','vantail','porte')
    pv=a+.017 if hinge==0 else b-.017
    ax=at+(T+e+.008)*(1 if (hinge==(axis!='x'))==(ang>0) else -1)*plaque
    piv=(pv,ax,z0) if axis=='x' else (ax,pv,z0)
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
def souple(P,n):
    """courbe régulière par les points P (Catmull-Rom), n points"""
    P=np.asarray(P,float);Q=np.r_[[2*P[0]-P[1]],P,[2*P[-1]-P[-2]]];o=[]
    for u in np.linspace(0,len(P)-1,n):
        i=min(int(u),len(P)-2);t_=u-i;a,b,c,d=Q[i:i+4];o.append(.5*(2*b+(c-a)*t_+(2*a-5*b+4*c-d)*t_**2+(3*b-a-3*c+d)*t_**3))
    return np.array(o)
def planche(zone,m,C,U,N,h,ep,f,carre=3.4,seg=20):
    """planche cintrée à bords doux : centres C dans sa longueur, U et N : sens de la hauteur et de l'épaisseur, h et ep : par point ; f : repère du meuble -> maison"""
    seg=fin(seg,36);C=np.asarray(C,float);n=len(C);U=np.asarray(U,float);U=U/np.linalg.norm(U);vs=[];l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]
    for i in range(n):
        for k in range(seg):
            q=2*math.pi*k/seg;c,s_=math.cos(q),math.sin(q);vs.append(C[i]+U*h[i]/2*math.copysign(abs(c)**(2/carre),c)+np.asarray(N[i])*ep[i]/2*math.copysign(abs(s_)**(2/2.4),s_))
    F=[(i*seg+k,i*seg+(k+1)%seg,(i+1)*seg+(k+1)%seg,(i+1)*seg+k) for i in range(n-1) for k in range(seg)];e=MAT[m]['scale'];o=(C[0][0]*3.1+C[0][2]*7.7)%1
    uv=[(k_/seg*2*max(h)/e+o,l[i_]/e+o*.6) for i in range(n-1) for k in range(seg) for k_,i_ in((k,i),(k+1,i),(k+1,i+1),(k,i+1))]
    F+=[tuple(range(seg))[::-1],tuple((n-1)*seg+k for k in range(seg))];uv+=[(.1+.02*math.cos(k),.1+.02*math.sin(k)) for _ in(0,1) for k in range(seg)]
    v=np.array(vs);G=plein(v,F)
    if G[0]!=tuple(F[0]): uv=[uv[j] for q in np.split(np.arange(len(uv)),np.cumsum([len(g) for g in F])[:-1]) for j in q[::-1]]
    add(zone,m,np.array([f(tuple(p)) for p in v]),G,uv,ang=50)
@gen
def chair(zone,x,y,z,rz,m='linvert',l=.50):
    """chaise en chêne massif : pieds effilés, dossier cintré, assise garnie et passepoilée ; l = largeur hors tout, dossier vers +y"""
    P=lambda p:tuple(xf([p],(x,y,z),rz)[0]);a=l/2;h=.440;k=11 if FIN else 6
    for s in(-1,1):
        sweep(zone,'chene',[P(p) for p in souple([(s*(a-.026),-.212,0),(s*(a-.034),-.206,.22),(s*(a-.039),-.202,h)],4)],[.0105,.0135,.0160,.0172],12)
        sweep(zone,'chene',[P(p) for p in souple([(s*(a-.030),.252,0),(s*(a-.038),.220,.22),(s*(a-.042),.206,h),(s*(a-.042),.220,.61),(s*(a-.043),.247,.790)],k+3)],list(np.interp(np.linspace(0,1,k+3),[0,.28,.56,.78,.985,1],[.0105,.0140,.0172,.0150,.0118,.0085])),12)
        planche(zone,'chene',[(s*(a-.040),q,h-.030) for q in(-.195,0,.200)],(0,0,1),[(1,0,0)]*3,[.046]*3,[.018]*3,P,4,14)
        sweep(zone,'chene',[P((s*(a-.035),-.206,.190)),P((s*(a-.037),.222,.190))],.0078,10)
    for q,hz in((-.202,.046),(.200,.046)): planche(zone,'chene',[(t_*(a-.045),q,h-.030) for t_ in(-1,0,1)],(0,0,1),[(0,1,0)]*3,[hz]*3,[.018]*3,P,4,14)
    # dossier : une planche cintrée, plus haute au milieu, posée devant les montants
    T=np.linspace(-1,1,15 if FIN else 9);C=[(t_*(a-.014),.222+.034*(1-t_*t_),.706) for t_ in T]
    D_=np.gradient(np.array(C),axis=0);D_/=np.linalg.norm(D_,axis=1,keepdims=True);U=np.array((0,.13,.99));N=[np.cross(U,d) for d in D_]
    planche(zone,'chene',C,U,N,[.128-.030*t_*t_-(.05 if abs(t_)==1 else 0) for t_ in T],[.017-(.006 if abs(t_)==1 else 0) for t_ in T],P)
    gonfle(zone,m,'assise',P((0,-.003,h+.017)),(l-.030,.436,.062),rz,mou=.55,ganse=m)
def feuille(zone,m,G,w,l,ep=.005):
    """tissu épais sur une grille de points G (rangs, colonnes, 3) ; w, l : dimensions à plat, pour le fil"""
    G=np.asarray(G,float);ny,nx=G.shape[0]-1,G.shape[1]-1;N=nx+1;nm=np.cross(np.gradient(G,axis=1),np.gradient(G,axis=0));nm/=np.maximum(np.linalg.norm(nm,axis=2,keepdims=True),1e-9)
    V2=np.r_[(G+nm*ep/2).reshape(-1,3),(G-nm*ep/2).reshape(-1,3)];M=N*(ny+1);fs=[(j*N+i,j*N+i+1,j*N+N+i+1,j*N+N+i) for j in range(ny) for i in range(nx)]
    tour=[i for i in range(nx)]+[j*N+nx for j in range(ny)]+[ny*N+i for i in range(nx,0,-1)]+[j*N for j in range(ny,0,-1)]
    F=fs+[tuple(M+q for q in g[::-1]) for g in fs]+[(tour[i],tour[i-1],M+tour[i-1],M+tour[i]) for i in range(len(tour))]
    add(zone,m,V2,F,[((q%M)%N/nx*w/MAT[m]['scale'],(q%M)//N/ny*l/MAT[m]['scale']) for g in F for q in g],ang=70)
def serviette(zone,m,x0,x1,y,z,l=.48,dos=.38,r=.014,graine=0):
    """linge plié sur une barre horizontale, de x0 à x1 ; l et dos : longueurs devant et derrière"""
    rnd=random.Random(graine);w=x1-x0;nx=16;a=[(rnd.uniform(1.2,2.0),rnd.uniform(0,6.3),1),(rnd.uniform(2.6,3.8),rnd.uniform(0,6.3),.5)]
    e=2 if FIN else 1;nx*=e
    onde=lambda u:sum(k*math.sin(2*pi*n*u+p) for n,p,k in a)/1.5
    R=[(-r,-l*(1-j/(12*e)),1) for j in range(12*e)]+[(-r*math.cos(q),r*math.sin(q),0) for q in np.linspace(.12,pi-.12,4*e+3)]+[(r,-dos*j/(8*e),-1) for j in range(8*e+1)]
    G=[]
    for dy,dz,c in R:
        t=max(0,-dz)/l;serre=.022*w*math.sin(min(1,t*1.4)*pi)*.6
        G.append([(x0+w*i/nx+serre*(1-2*i/nx),y+dy-(c*(.004+.013*t)*(1+onde(i/nx))*min(1,t*9) if c>0 else -.0025*t*(1+onde(1-i/nx)) if c<0 else 0),z+dz+(.005*math.sin(5*i/nx+graine) if t>.98 else 0)) for i in range(nx+1)])
    feuille(zone,m,G,w,l+dos,.006)
def serre(zone,P):
    """tissu contre un mur : ce qui dépasserait de la pièce s'aplatit contre la paroi. P : points dans le repère local en cours (place)"""
    P=np.array(P,float);Q=P[:,:2].copy()
    for k,t in PLACE[::-1]:
        for _ in range(k): Q=np.stack([-Q[:,1],Q[:,0]],1)
        Q=Q+t
    o=np.median(Q,0);R=next((q['rects'] for q in PIECES if q['zone']==zone[0] and any(a<=o[0]<=c and b<=o[1]<=d for a,b,c,d in q['rects'])),None)
    if R is None: return P
    e=.014;dans=lambda S:np.any([(S[:,0]>=a)&(S[:,0]<=c)&(S[:,1]>=b)&(S[:,1]<=d) for a,b,c,d in R],0)
    trop=~np.all([dans(Q+s) for s in((e,0),(-e,0),(0,e),(0,-e))],0) # à moins de e d'une paroi, ou au-delà ; un passage entre deux rectangles d'une même pièce reste libre
    if not trop.any(): return P
    r=np.array(R)[np.array([np.minimum.reduce((Q[:,0]-a,c-Q[:,0],Q[:,1]-b,d-Q[:,1])) for a,b,c,d in R]).argmax(0)];g=lambda d:np.where(d<e,.006+(e-.006)*np.exp(np.minimum(d-e,0)/.06),d)
    Q[trop]=np.stack([r[:,i+2]-g(r[:,i+2]-(r[:,i]+g(Q[:,i]-r[:,i]))) for i in(0,1)],1)[trop]
    for k,t in PLACE:
        Q=Q-t
        for _ in range(k): Q=np.stack([Q[:,1],-Q[:,0]],1)
    P[:,:2]=Q;return P
def jete(zone,m,deb,f,rz,taille,centre,h0,cle,fronce=.10,franges=True,ep=.006,travers=0.):
    """plaid jeté sur les morceaux ajoutés à la zone depuis le rang deb (textile.plaid). f : repère du meuble -> maison ; centre = (x, y, rotation), longueur selon y ;
    cle : tout ce qui décrit le meuble dessous, la simulation n'est refaite que s'il change ; fronce : part de la largeur prise par les plis ; travers : biais, m"""
    import textile
    O=np.array(f((0,0,0)));M_=np.array([np.array(f(e))-O for e in((1,0,0),(0,1,0),(0,0,1))]);Vb,Fb=[],[]
    for q in dense[cur[0] or zone][deb:]: Fb+=[[len(Vb)+i for i in g] for g in q[2]];Vb+=[*((np.asarray(q[1])-O)@M_.T)]
    w,l=taille;pas=.0125;nx,ny=2*max(6,round(w/pas/2)),2*max(6,round(l/pas/2));rnd=np.random.default_rng(round(1e3*(w+l+centre[0])))
    u,v=np.meshgrid(np.linspace(-.5,.5,nx+1),np.linspace(-.5,.5,ny+1));n=max(2,round(w/.15));p=2*math.pi*n*u+1.3*np.sin(2.2*math.pi*v+1)+.8*np.sin(5*v)
    lam=w/n;am=lam/math.pi*math.sqrt(max(fronce,0))*(.75+.45*np.sin(3.1*v+2*u+.7))                       # plis dans la longueur : la largeur se resserre d'autant
    A_=u*w*(1-fronce)+travers*v*1.0+.012*np.sin(4*v+1);B_=v*l+.012*np.sin(9*u);H=h0+am*np.sin(p)+.010*np.sin(7*v+5*u)
    ca,sa=math.cos(centre[2]),math.sin(centre[2]);P0=np.stack([centre[0]+A_*ca-B_*sa,centre[1]+A_*sa+B_*ca,H],-1)
    G=textile.plaid(('plaid',cle,taille,centre,h0,fronce,travers),P0,Vb,Fb)
    if not FIN: G=G[::2,::2]
    ny,nx=G.shape[0]-1,G.shape[1]-1;W_=np.array(G)@M_+O;W_=serre(zone,W_.reshape(-1,3)).reshape(W_.shape);feuille(zone,m,W_,w,l,ep)
    if not franges: return
    vf,ff=[],[];n=4*nx if not FIN else 3*nx
    for j,sg in((0,-1),(ny,1)): # franges : mèches torsadées, dans le prolongement du tissu, un peu tombantes
        for i in range(n+1):
            q=i/n*nx;a_=min(int(q),nx-1);t0=q-a_;P=W_[j,a_]*(1-t0)+W_[j,a_+1]*t0;Q=W_[j-2*sg,a_]*(1-t0)+W_[j-2*sg,a_+1]*t0
            d=P-Q;d/=max(np.linalg.norm(d),1e-9);c=W_[j,a_+1]-W_[j,a_];c/=max(np.linalg.norm(c),1e-9);k=np.cross(c,d);n0=len(vf);bi,L_=rnd.normal(0,.35),rnd.uniform(.040,.052)
            for z_,(av,ba) in enumerate(((0,0),(.5,.004),(1,.016))):
                for r_ in range(3): e=2.09*r_+z_*1.2;vf.append(P+d*av*L_+c*(bi*av*.018+.0021*math.cos(e))+k*.0021*math.sin(e)-np.array((0,0,ba*(1-abs(d[2])))))
            ff+=[(n0+3*z_+r_,n0+3*z_+(r_+1)%3,n0+3*z_+3+(r_+1)%3,n0+3*z_+3+r_) for z_ in(0,1) for r_ in range(3)]
    add(zone,m,serre(zone,vf),ff,ang=80)
@gen
def sofa(zone,x,y,z,rz,L=2.1,m='sofa',cush=(),depth=.88,places=3,bras=(.11,.11),dos=.14,angle='',h=.45,plaid=None):
    """canapé à coussins libres. Repère local : dossier vers +y, x de gauche à droite pour qui le regarde de face depuis -y.
    places = nombre d'assises, ou leurs largeurs ; bras = largeur des accoudoirs gauche et droit, 0 = côté ouvert ; angle = 'g' ou 'd' : ce côté porte un second dossier
    cush = coussins jetés (matière, x, côté, rotation) ; plaid = (matière, (largeur, longueur), (x, y, rotation)) ; h = hauteur de l'assise"""
    f=lambda c:tuple(xf([c],(x,y,z),rz)[0]);d=depth;deb=len(dense.get(cur[0] or zone,[]))
    g,r=(dos if angle=='g' else bras[0]),(dos if angle=='d' else bras[1])
    # châssis, accoudoirs et dossiers garnis : panneaux séparés, arêtes à grand rayon
    soft(zone,m,f((0,.0,.205)),(L-.014,d-.024,.205),.022,.0,12,rz)
    for c,e,s in((angle=='g',g,-1),(angle=='d',r,1)):
        if e: soft(zone,m,f((s*(L/2-e/2),0,.41 if c else .345)),(e,d,.62 if c else .49),min(.045,e/2-.006),.003,14,rz)
    soft(zone,m,f(((g-r)/2,d/2-dos/2,.41)),(L-g-r+.02,dos,.62),.045,.003,14,rz)
    W_=[(L-g-r)/places]*places if isinstance(places,int) else list(places);u=-L/2+g;pr=d-dos
    for i,w in enumerate(W_):
        c=u+w/2;coin=(angle=='g' and i==0) or (angle=='d' and i==len(W_)-1);sg=-1 if angle=='g' else 1
        gonfle(zone,m,'assise',f((c,-d/2+pr/2-.004,h-.068)),(w+.002,pr+.012,.178),rz,mou=.80,ganse=m)
        gonfle(zone,m,'dossier',f((c,d/2-dos-.080,h+.215)),(w-.010,.47,.205),rz,rx=pi/2-.17,mou=1.,ganse=m)
        if coin: gonfle(zone,m,'dossier',f((sg*(L/2-dos-.080),-d/2+pr/2-.115,h+.205)),(pr-.24,.44,.19),rz-sg*pi/2,rx=pi/2-.17,mou=1.,ganse=m)
        u+=w
    for sx in(-1,1):
        for sy in(-1,1): sweep(zone,'chene',[f((sx*(L/2-.10),sy*(d/2-.09),.115)),f((sx*(L/2-.085),sy*(d/2-.075),0))],[.021,.013],12)
    for mt,cx,l,rot in cush: gonfle(zone,mt,'coussin',f((cx,d/2-dos-.225-.02*abs(rot),h+.030+l*.46)),(l,l,.155),rz+rot,rx=pi/2-.36,mou=1.,ganse=mt if mt!='teddy' else None)
    # passepoil sur le devant et le dessus des accoudoirs
    for c,e,s in((angle=='g',g,-1),(angle=='d',r,1)):
        if e and not c:
            r_=min(.045,e/2-.006);k=r_*.293-.0015;x0,x1,y0,z0,z1,q=s*(L/2-k),s*(L/2-e+k),-d/2+k,.115,.59-k,r_*.707 # au milieu de l'arrondi, à demi noyé
            T=[(x0,y0,z0),(x0,y0,z1-q)]+arc((x0,y0,z1-q),(x0-s*q,y0,z1),(x0,y0,z1),5)[1:]+[(x1+s*q,y0,z1)]+arc((x1+s*q,y0,z1),(x1,y0,z1-q),(x1,y0,z1),5)[1:]+[(x1,y0,z0)]
            sweep(zone,m,[f(p) for p in T],.0036,6 if FIN else 4,False)
    if plaid: jete(zone,plaid[0],deb,f,rz,plaid[1],plaid[2],h+.62,('canape',L,places,bras,dos,angle,h,depth,tuple(cush),'dossiers garnis'),fronce=.16)
def literie(zone,f,rz,w,l,h,duvet,bord=.19,haut=.60,repli=.26,graine=0):
    """couette simulée (textile.couette) posée sur un matelas w x l x h ; f : repère du lit, au pied du matelas -> maison"""
    import textile
    Q,nR=textile.couette(w,l,h,bord,haut,repli,graine=graine);e=1 if FIN else 2;fi=.0125
    Q=Q[::e,::e]
    P=np.array(Q).reshape(-1,3);ny,nx=Q.shape[0]-1,Q.shape[1]-1;N=nx+1;F=textile.grille(nx,ny);s_=MAT[duvet]['scale']
    # dessous : une bande de 7 cm le long des bords, et tout le rabat, qui montre l'envers de la couette
    k=max(2,round(.07/fi/e));rab=ny-math.ceil(nR/e)-round(.06/fi/e) if nR else ny;B=[g for g in F if min(g[0]%N,nx-1-g[0]%N,g[0]//N,ny-1-g[0]//N)<k or g[0]//N>=rab];ix={v:i for i,v in enumerate(sorted({v for g in B for v in g}))}
    L=textile.envers(Q,k,pas=e).reshape(-1,3)[list(ix)];V2=np.r_[P,L];src=[*range(len(P)),*ix]
    F2=F+[tuple(len(P)+ix[v] for v in g[::-1]) for g in B]
    add(zone,duvet,serre(zone,[f(tuple(p)) for p in V2]),F2,[((src[v]%N)*fi*e/s_,(src[v]//N)*fi*e/s_) for g in F2 for v in g],ang=80)
@gen
def bed(zone,x,y,z,rz,w=1.4,l=2.0,duvet='linblanc',plaid='',head=True,low=.0,cadre=.06):
    """tête vers +y local ; plaid = matière d'un jeté au pied du lit ; cadre = ce que le châssis ajoute à la largeur du matelas"""
    deb=len(dense.get(cur[0] or zone,[]));f=lambda c:tuple(xf([c],(x,y,z),rz)[0]);b=.30-low;gr=round(w*100+l*10+x*7+y*13)
    soft(zone,'chenefonce',f((0,0,b-.09)),(w+cadre,l+.04,.10),.012,0,6,rz)
    soft(zone,'joint',f((0,0,(b-.14)/2)),(w-.2,l-.2,max(.02,b-.14)),.01,0,4,rz)
    soft(zone,'linblanc',f((0,0,b+.07)),(w,l,.22),.05,.0,12,rz)
    literie(zone,lambda p:f((p[0],p[1],p[2]+b)),rz,w,l,.18,duvet,.19 if low==0 else .14,graine=gr)
    if plaid: jete(zone,plaid,deb,f,rz,(.95,w+.50),(0,-l/2+.50,pi/2+.05),b+.36,('lit',w,l,low,gr),fronce=.24,travers=.10)
    npl=2 if w>1.2 else 1;clair='linblanc'
    for k in range(npl):
        px=(k-.5)*w*.49 if npl==2 else 0
        gonfle(zone,clair,'oreiller',f((px,l/2-.225,b+.292)),(.66,.48,.175),rz+.03*(k-.5),rx=.62,mou=1.)
        gonfle(zone,clair if npl==2 else (duvet if duvet!='linblanc' else 'linvert'),'oreiller' if npl==2 else 'coussin',f((px*.96,l/2-.385,b+.330)),(.62,.45,.155) if npl==2 else (.46,.44,.15),rz-.05*(k-.5),rx=.80,mou=1.)
    if npl==2: gonfle(zone,duvet if duvet!='linblanc' else 'linvert','coussin',f((.05,l/2-.555,b+.345)),(.52,.36,.14),rz+.06,rx=.86,mou=1.)
    if head: soft(zone,'linvert',f((0,l/2+.06,.55)),(w+.3,.09,.95-.0),.035,.01,10,rz)
@gen
def pic(zone,m,c,w,h,face):
    """cadre en chêne : quatre baguettes de 14 mm, tirage en retrait de 9 mm ; face = côté vers lequel il regarde"""
    x,y,z=c;k={'S':0,'W':3,'N':2,'E':1}[face];d,b=.024,.014
    with place(k,x,y):
        for a0,a1,z0,z1 in((-w/2,w/2,z+h/2-b,z+h/2),(-w/2,w/2,z-h/2,z-h/2+b),(-w/2,-w/2+b,z-h/2+b,z+h/2-b),(w/2-b,w/2,z-h/2+b,z+h/2-b)): box(zone,'chene',(a0,-d,z0),(a1,0,z1),skip='N')
        rect(zone,m,(-w/2+b,-d+.009,z-h/2+b),(1,0,0),(0,0,1),w-2*b,h-2*b,fit=True)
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
    lathe(zone+'T',m,[(.048,0),(.048,-.017),(.045,-.021),(.009,-.023),(.007,-.034),(.0001,-.035)],(x,y,ztop),24)  # pavillon au plafond
    coupole(zone+'T',m,'blanc',(x,y,z0),r,h)
    lathe(zone+'T',m,[(r*.23,-.006),(r*.20,.012),(.014,.022),(.010,.045)],(x,y,z0+h),20)
    lathe(zone+'T','lampe',[(.0001,-.02),(.022,-.012),(.034,.010),(.034,.03),(.018,.055),(.0001,.06)],(x,y,z0+.02),18)
    light('point',(x,y,z0-.03),.05,p)
@gen
def rug(zone,m,x0,y0,x1,y1,z):
    TAPIS.append((zone,m,x0,y0,x1,y1,z+.020))  # les images calculées y plantent des poils (pipeline/photos.py)
    soft(zone,m,((x0+x1)/2,(y0+y1)/2,z+.011),(x1-x0,y1-y0,.022),.01,.0,22)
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
