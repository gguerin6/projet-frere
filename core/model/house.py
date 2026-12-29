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
            for _ in range(s.k if 'vers' in q else 0): q['vers']=(-q['vers'][1],q['vers'][0],q['vers'][2])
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
class tirages:
    """le fil du bois est tiré au hasard, dans l'ordre du modèle : ce qui est dessiné ici compte pour n tirages, comme les formes d'origine, et le bois des meubles suivants ne bouge pas"""
    def __init__(s,n): s.n=n
    def __enter__(s):
        e=random.getstate()
        for _ in range(s.n): random.random()
        s.fin=random.getstate();random.setstate(e)
    def __exit__(s,*a): random.setstate(s.fin)
def arete(r,d,s=1,large=False):
    """arête arrondie de rayon r, du chant vers un parement à la profondeur d : [(retrait, profondeur)] ; s = -1 : parement tourné vers le dehors ;
    large : un rang de plus sur le plat, sinon la lumière ferait bomber une face large"""
    return [(r*(1-math.cos(q)),d-s*r*(1-math.sin(q))) for q in np.linspace(0,pi/2,6 if FIN else 3)]+[(r+.002,d)]*(large or FIN)
def profilee(zone,m,L,S,f,ang=50,bouts=False):
    """pièce profilée. L : suites de colonnes (travers, profondeur, début, fin), dans l'ordre où l'on fait le tour du bois ; S : sections intermédiaires, pour la lumière ;
    f(long, travers, profondeur) -> repère courant ; bouts : ferme les deux bouts d'un profil refermé. Le fil suit la longueur et tourne avec la pièce, comme dans du bois massif"""
    M=MAT[m];e=M['scale'];h=(random.random(),random.random()) if M['grain'] else (0,0);vs,ix,fs,uv=[],{},[],[]
    l0=[C[0][0]+C[0][1] for C in L];l1=[l+sum(math.hypot(q[0]-p[0],q[1]-p[1]) for p,q in zip(C,C[1:])) for l,C in zip(l0,L)];h=(placage(m,h[0],max(l1)-min(l0),-min(l0)),h[1])  # développé de la pièce, dans une seule feuille
    q=np.array([f(0,0,0),f(1,0,0),f(0,1,0),f(0,0,1)],float);droit=np.linalg.det(q[1:]-q[0])>0
    def v(*k):
        k=tuple(round(c,5) for c in k)
        if k not in ix: ix[k]=len(vs);vs.append(f(*k))
        return ix[k]
    def face(K): # K : coins (long, travers, profondeur, développé)
        K=K[::-1] if droit else K;fs.append([v(*k[:3]) for k in K]);uv.extend((l/e+h[0],t_/e+h[1]) if M['grain']!='u' else (t_/e+h[1],l/e+h[0]) for t_,_,_,l in K)
    for C in L:
        l=C[0][0]+C[0][1]
        for (w0,d0,a0,b0),(w1,d1,a1,b1) in zip(C,C[1:]):
            l1=l+math.hypot(w1-w0,d1-d0);T=[(a0,a1),*((t_,t_) for t_ in sorted(S) if max(a0,a1)+1e-4<t_<min(b0,b1)-1e-4),(b0,b1)]
            for (p0,p1),(q0,q1) in zip(T,T[1:]): face([(p0,w0,d0,l),(p1,w1,d1,l1),(q1,w1,d1,l1),(q0,w0,d0,l)])
            l=l1
        if bouts: K=[(w,d) for w,d,*_ in C[:-1]];face([(C[0][2],w,d,w) for w,d in K][::-1]);face([(C[0][3],w,d,w) for w,d in K])
    add(zone,m,vs,fs,uv,ang=ang)
def chassis(zone,m,P,R,rive,D=None,J=(),jour=(),dos=False,cotes='gdbh',pas=.36,ang=50):
    """une face d'un cadre de menuiserie : montants sur toute la hauteur, traverses entre eux, moulures raccordées d'onglet dans les angles.
    P(u, profondeur, z) -> repère courant, profondeur comptée vers la pièce ; R = (u0, u1, z0, z1) hors tout ; D = (u0, u1) et J = [(z0, z1), …] : jours, de bas en haut ;
    rive, jour : profils [(retrait, profondeur)] du chant vers le plat, puis du plat vers le jour. Sans jour : simple baguette d'onglet ; dos : face tournée vers le dehors"""
    u0,u1,z0,z1=R;kb,kh='b' in cotes,'h' in cotes;er=rive[-1][0];pas=pas/(1.7 if FIN else 1)
    coupe=lambda a,b:[a+(b-a)*i/n for n in [max(1,round((b-a)/pas))] for i in range(1,n)]
    lot=lambda f,S,*C:profilee(zone,m,[c[::-1] if dos else c for c in C],S,f,ang)
    debout=[(e,d,z0+e*kb,z1-e*kh) for e,d in rive];couche=[(e,d,u0+e,u1-e) for e,d in rive]
    if jour:
        (ua,ub),(j0,dj),n=D,jour[0],len(J)-1;SV=[q for a,b in J for q in(a-j0,b+j0,*coupe(a,b))];SH=[ua-j0,ub+j0,*coupe(ua,ub)]
        B=[[(j,d,a-j*(kb or i>0),b+j*(kh or i<n)) for j,d in jour] for i,(a,b) in enumerate(J)];H=[(j,d,ua-j,ub+j) for j,d in jour]
        for c,f,l in(('g',lambda t_,w,d:P(u0+w,d,t_),ua-u0),('d',lambda t_,w,d:P(u1-w,d,t_),u1-ub)):
            if c in cotes: lot(f,SV,debout+[(l-j0,dj,z0+er*kb,z1-er*kh)],*[[(l-j,*q) for j,*q in b] for b in B])
        for c,f,l in(('b',lambda t_,w,d:P(t_,d,z0+w),J[0][0]-z0),('h',lambda t_,w,d:P(t_,d,z1-w),z1-J[-1][1])):
            if c in cotes: lot(f,SH,couche,[(er,*H[0][1:])]+[(l-j,*q) for j,*q in H])
        for (_,a),(b,_) in zip(J,J[1:]): lot(lambda t_,w,d:P(t_,d,a+w),SH,H[::-1]+[(b-a-j,*q) for j,*q in H])
    else:
        for c,f,C in(('g',lambda t_,w,d:P(u0+w,d,t_),debout),('d',lambda t_,w,d:P(u1-w,d,t_),debout),('b',lambda t_,w,d:P(t_,d,z0+w),couche),('h',lambda t_,w,d:P(t_,d,z1-w),couche)):
            if c in cotes: lot(f,coupe(*C[0][2:]),C)
def parcloses(zone,m,P,R,f,v):
    """baguettes de 10 mm qui tiennent la vitre, et leur joint ; R = (u0, u1, z0, z1) : rive du bois ; f : profondeur du dessus de la baguette ; v : celle du verre"""
    u0,u1,z0,z1=R;e=.0095;chassis(zone,m,P,R,[(0,f),(.0035,f),(.010,max(f-.0075,v+.0040)),(.010,v+.0025)],ang=30,pas=.5)
    chassis(zone,'joint',P,(u0+e,u1-e,z0+e,z1-e),[(0,v+.0025),(.002,v+.0025),(.002,v+.0005),(0,v+.0005)],ang=30,pas=9)
def pave(zone,m,P,u,d,z,sauf='',**k):
    """box dans le repère d'une menuiserie : u, d, z = (début, fin) ; sauf : faces absentes, g d (gauche, droite), a r (vers la pièce, vers le dehors), h b (haut, bas)"""
    o=np.array(P(0,0,0));n=lambda q:{(1,0):'E',(-1,0):'W',(0,1):'N',(0,-1):'S'}[tuple(int(round(c)) for c in (np.array(P(*q))-o)[:2])]
    N=dict(g=n((-1,0,0)),d=n((1,0,0)),a=n((0,1,0)),r=n((0,-1,0)),h='T',b='B');box(zone,m,P(u[0],d[0],z[0]),P(u[1],d[1],z[1]),skip=''.join(N[c] for c in sauf),**k)
def rond(zone,m,c,n,prof,seg=20,ang=40):
    """pièce tournée posée sur un parement : c = centre, n = direction qui sort du parement, prof = [(rayon, avancée)] ; le côté du parement reste ouvert"""
    seg=fin(seg,48);c,n=V(c),V(n).normalized();u=n.cross(V((0,0,1)) if abs(n.z)<.9 else V((1,0,0))).normalized();w=n.cross(u);A=[2*pi*k/seg for k in range(seg)]
    vs=[tuple(c+n*h+(u*math.cos(q)+w*math.sin(q))*r) for r,h in prof for q in A];fs=[(i*seg+k,i*seg+(k+1)%seg,(i+1)*seg+(k+1)%seg,(i+1)*seg+k) for i in range(len(prof)-1) for k in range(seg)]
    couvercle(vs,fs,[(len(prof)-1)*seg+k for k in range(seg)],True);add(zone,m,vs,fs,ang=ang)
def bequille(zone,p,n,u,m='noir',r=.025,l=.125):
    """béquille coudée sur rosace de 7 mm d'épaisseur : p = (x, y, z) de l'axe sur le parement du vantail, n = (x, y) qui sort du parement, u = (x, y) vers où pointe la poignée ; r : rayon de la rosace"""
    p,n,u=V(p),V((*n,0)),V((*u,0));a=p+n*.046;b=a+u*l;rond(zone,m,p,n,[(r,-.0005),(r,.0055),(r-.0015,.007)],24)
    sweep(zone,m,[p+n*.004,*arc(a-n*.014,a+u*.014,a,5),b-u*.002,b],[.0092]*7+[.0076],10)
def condamnation(zone,p,n,dedans,m='noir'):
    """verrou de pièce d'eau, rosace de 28 mm : bouton à tourner du côté où l'on s'enferme, fente de secours de l'autre ; p, n : comme bequille"""
    p,n,t_=V(p),V((*n,0)),V((n[1],n[0],0));rond(zone,m,p,n,[(.014,-.0005),(.014,.0050),(.0128,.0062)],20);A,B=((.0035,.011,.006),.0205) if dedans else ((.0055,.0008,.0055),.0067)
    q=t_*A[0]+V((0,0,A[1]));rbox(zone,m if dedans else 'joint',tuple(p+n*A[2]-q),tuple(p+n*B+q),.0015 if dedans else .0002,1)
def paumelle(zone,p,h=.09,r=.007,m='noir'):
    """paumelle de porte, deux bagues l'une sur l'autre ; p = (x, y, z) du milieu de l'axe"""
    x,y,z=p
    for s in(-1,1): sweep(zone,m,[(x,y,z+s*.0006),(x,y,z+s*(h/2-.003)),(x,y,z+s*h/2)][::s],[r,r,r-.0018][::s],10)
def poignee_croisee(zone,P,u,d,z,l=.115,m='noir'):
    """poignée de fenêtre fermée, tournée vers le bas, sur rosace de 22 x 62 mm ; P : repère de la menuiserie ; d : parement de l'ouvrant"""
    rbox(zone,m,P(u-.011,d-.001,z-.031),P(u+.011,d+.007,z+.031),.0025,1)
    sweep(zone,m,[P(*q) for q in((u,d+.005,z),*arc((u,d+.028,z),(u,d+.040,z-.012),(u,d+.040,z),4),(u,d+.040,z-l+.002),(u,d+.040,z-l))],[.0068]*6+[.0052],8)
@gen
def frenchdoor(zone,id,a,b,z0,z1,ang=88):
    """porte-fenêtre à deux vantaux ouvrant vers la pièce : dormant à feuillure, butée et joint, battement sur le vantail à poignée. Aucun jour ne passe autour des vantaux"""
    y=.26;fr=.05;m=(a+b)/2;P=lambda u,d,z:(u,y+d,z);e=fr-.004;zs=z0+.012                           # e : dormant visible, avant un joint sombre de 4 mm
    with tirages(52):
        box(zone,'calcaire',(a,-.015,z0-.02),(b,t,zs),skip='B')
        chassis(zone,'chene',P,(a,b,z0,z1),[(0,.018)],(a+e,b-e),[(z0,z1-e)],arete(.003,.018)[::-1],cotes='gdh')
        # feuillure, butée et joint : faces planes, dont la lumière est calculée porte ouverte et porte fermée (bake_local.py)
        for u,v,w,c in((a,a+e,a+e+.016,'g'),(b-e,b,b-e-.016,'d')):
            j=v if c=='g' else u;i=lambda p,q:(min(p,q),max(p,q))
            pave(zone,'chene',P,(u,v),(-.040,.015),(z0,z1),'abh');pave(zone,'chene',P,i(j,w),(-.040,-.0285),(z0,z1-e),c+'bh');pave(zone,'joint',P,i(j,j+(w-j)*.21),(.002,.010),(zs,z1-e),c+'rbh',lm=.3)
        pave(zone,'chene',P,(a+e,b-e),(-.040,.015),(z1-e,z1),'gda');pave(zone,'chene',P,(a+e+.016,b-e-.016),(-.040,-.0285),(z1-e-.016,z1-e),'gdh');pave(zone,'joint',P,(a+e+.0034,b-e-.0034),(.002,.010),(z1-e-.0034,z1-e),'gdrh',lm=.3)
        pave(zone,'noir',P,(a+e+.016,b-e-.016),(-.040,-.0285),(zs,z0+.030),'gdb',lm=.4)          # butée du seuil
        for px in(a+fr,b-fr):
            for h in(z0+.25,(z0+z1)/2+.1,z1-.28): paumelle(zone,(px,y+.020,h),.09,.0075)
        for k,(x0,x1,px,s) in enumerate(((a+fr,m-.002,a+fr,-1),(m+.002,b-fr,b-fr,1))):
            with dyn(f'{id}{k}',zone,(px,y+.02,z0),ang if s<0 else -ang,False,f'{id}{1-k}'):
                part(f'vantail-{k+1}',f'vantail {k+1}','porte');w=.075;z=z0+.018;top=z1-fr-.004;R=(x0,x1,z,top);B=(x0+w-.010,x1-w+.010,z+.130,top-w+.010);r=arete(.004,.028,large=True)
                chassis(zone,'chene',P,R,[(0,-.024)]+r,B[:2],[B[2:]],r[::-1]+[(0,.0205)]);parcloses(zone,'chene',P,B,.022,.008)
                chassis(zone,'chene',P,R,arete(.004,-.028,-1,True),(x0+w,x1-w),[(z+.14,top-w)],arete(.003,-.028,-1,True)[::-1]+[(0,.0105)],dos=True)
                if s<0:
                    q=arete(.003,.038)[:6 if FIN else 3];C=[(-.018,.0275),*((e_-.018,d) for e_,d in q),*((.018-e_,d) for e_,d in q[::-1]),(.018,.0275),(-.018,.0275)]
                    profilee(zone,'chene',[[(*c,z+.002,top-.002) for c in C]],np.linspace(z,top,7)[1:-1].tolist(),lambda t_,c,d:P(m+c,d,t_),bouts=True)  # battement, 36 x 10 mm
                    poignee_croisee(zone,P,x1-.0405,.028,z0+1.05,.130)
                specials.append(dict(kind='glass',zone=zone,dyn=f'{id}{k}',P=[(x0+w,y+.008,z+.14),(x1-w,y+.008,z+.14),(x1-w,y+.008,top-w),(x0+w,y+.008,top-w)]))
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
def windowfix(zone,face,a,b,z0,z1,y,bars=False,mat_='chene',depoli=False,fixe=False,tirant='d'):
    """fenêtre à un ou deux ouvrants (au-delà de 90 cm) : dormant de 22 mm, joint sombre de 4 mm, ouvrant de 34 mm en avant de 10 mm, parcloses de 10 mm, paumelles et poignée.
    face 'N'/'S' (plan y) ou 'W' (plan x) : mur nord, sud ou est ; depoli : verre qui laisse passer le jour sans laisser voir ; fixe : châssis sans ouvrant ;
    tirant : côté de la poignée d'un ouvrant seul, 'd' ou 'g', vu de la pièce"""
    fr=.06;w,h=b-a,z1-z0;k,tx,ty=dict(N=(0,a,y),S=(2,b,y),W=(3,y,b),E=(1,y,a))[face];s=1 if face in'SE' else -1
    P=lambda u,d,z:(u,-d,z0+z);C=lambda *q,**o:chassis(zone,mat_,P,*q,**o);deux=w>.9+1e-6 and not fixe    # u : vers la droite, vu de la pièce ; une baie de 90 cm n'a qu'un vantail, quel que soit l'arrondi du calcul
    with tirages(60 if w>.9 else 48),place(k,tx,ty):
        C((0,w,0,h),[(0,-.030),(0,.030)],pas=9)                                                         # chant contre le mur : la maquette le montre quand elle retire la façade
        def verre(u0,u1,l0,l1,z,f): # parcloses, et derrière elles la feuillure du dehors ; l0, l1 : bois à gauche et à droite ; z : rive basse du bois ; f : parement de la pièce
            B=(u0+l0,u1-l1,z,h-z);parcloses(zone,mat_,P,B,f-.006,.020);return B,(B[0]+.010,B[1]-.010),[(B[2]+.010,B[3]-.010)]
        if fixe:
            B,D,J=verre(0,w,fr,fr,fr,.0305);C((0,w,0,h),[(0,.030)],B[:2],[B[2:]],arete(.004,.030)[::-1]+[(0,.0235)]);C((0,w,0,h),[(0,-.030)],D,J,arete(.003,-.030,-1)[::-1]+[(0,.0225)],dos=True)
        else:
            C((0,w,0,h),[(0,.030)],(.022,w-.022),[(.022,h-.022)],arete(.003,.030)[::-1]+[(0,.0215)]);C((0,w,0,h),[(0,-.030)],(.022,w-.022),[(.022,h-.022)],[(0,-.030),(0,-.0175)],dos=True)
            for d in(.022,-.018): chassis(zone,'joint',P,(.0215,w-.0215,.0215,h-.0215),[(0,d),(.005,d)],pas=9,dos=d<0)
            for u0,u1,l0,l1 in((.026,w/2-.0015,.034,.0435),(w/2+.0015,w-.026,.0435,.034)) if deux else ((.026,w-.026,.034,.034),):
                R=(u0,u1,.026,h-.026);B,D,J=verre(u0,u1,l0,l1,fr,.040)
                C(R,[(0,.0215)]+arete(.004,.040),B[:2],[B[2:]],arete(.004,.040)[::-1]+[(0,.0330)]);C(R,[(0,-.0175),(0,-.022)],D,J,arete(.003,-.022,-1)[::-1]+[(0,.0225)],dos=True)
            if deux: # couvre-joint sur l'ouvrant de droite, et joint derrière lui
                q=arete(.003,.048)[:6 if FIN else 3];L=[(-.012,.0395),*((e-.012,d) for e,d in q),*((.012-e,d) for e,d in q[::-1]),(.012,.0395),(-.012,.0395)]
                profilee(zone,mat_,[[(*c,.026,h-.026) for c in L]],[h*.35,h*.65],lambda t_,c,d:P(w/2+c,d,t_),bouts=True);rect(zone,'joint',P(w/2+.0025,-.018,.026),(-1,0,0),(0,0,1),.005,h-.052,lm=.2)
            for u in(.024,w-.024) if deux else (.024 if tirant=='d' else w-.024,):
                for z in(min(.16,h*.2),h-min(.16,h*.2)): sweep(zone,'noir',[P(u,.041,z+c) for c in(-.031,-.0275,.0275,.031)],[.0045,.0065,.0065,.0045],8)
            poignee_croisee(zone,P,w/2+.0265 if deux else w-.043 if tirant=='d' else .043,.040,h*.45)
    # verre avancé de 2 cm vers la pièce : au milieu du cadre, la moitié intérieure de la feuillure, en plein jour, faisait un liseré blanc autour des vitres
    Q=[(a+fr,z0+fr),(b-fr,z0+fr),(b-fr,z1-fr),(a+fr,z1-fr)];y+=s*.020
    specials.append(dict(kind='glass',zone=zone,P=[(p[0],y,p[1]) if face in 'NS' else (y,p[0],p[1]) for p in Q],frost=depoli or (face=='W' and bars)))
@gen
def door(zone,id,axis,a,b,at,z0,h=2.04,hinge=0,ang=88,open0=True,style='chene',plaque=False,cadre='chene',verrou=0):
    """porte battante intérieure. axis 'x' : baie le long de x à y=at ; mur 9 cm. hinge 0 => charnière côté a. ang signe = sens
    Le vantail est au nu du chambranle du côté où il s'ouvre, jeu de 3 mm tout autour et butée de 12 x 25 mm derrière lui ; il tourne sur ses paumelles et peut s'ouvrir à 175°,
    à plat contre le mur (plaque : gardé pour les appels existants). style, cadre : matières du vantail et de l'encadrement ;
    verrou : condamnation d'une pièce d'eau, côté où l'on s'enferme, 1 vers +x ou +y, -1 vers -x ou -y"""
    T=.045;c=.05;e=.012;sx=axis=='x';s=1 if (hinge==(not sx))==(ang>0) else -1;zt=h+c             # s : côté où s'ouvre la porte
    P=(lambda u,d,z:(u,at+d,z0+z)) if sx else (lambda u,d,z:(at+d,u,z0+z));g,d_='WE' if sx else 'SN'  # d : profondeur depuis le milieu du mur
    with tirages(32 if MAT[style]['grain'] else 30):
        # montants et traverse ; leur dos, noyé dans la cloison, ne dépasse que de 1,2 cm de chaque côté
        for u0,u1,dos in((a-c,a+.015,g),(b-.015,b+c,d_)): box(zone,cadre,P(u0,-T-e,0),P(u1,T+e,zt),skip='TB'+dos)
        box(zone,cadre,P(a+.015,-T-e,h-.015),P(b-.015,T+e,zt),skip='T'+g+d_)
        for q in(-1,1): box(zone,cadre,P(a-c,min(q*T,q*(T+e)),0),P(b+c,max(q*T,q*(T+e)),zt),skip='B'+('NS' if sx else 'WE'),lm=.4)
        p=s*(T+e-.003);k=p-s*.040;d0,d1=sorted((k-s*.0005,k-s*.0255))                              # parements du vantail, côté ouverture et côté butée ; butée
        for u0,u1,dos in((a+.015,a+.027,g),(b-.027,b-.015,d_)): box(zone,cadre,P(u0,d0,0),P(u1,d1,h-.015),skip='TB'+dos,lm=.6)
        box(zone,cadre,P(a+.027,d0,h-.027),P(b-.027,d1,h-.015),skip='T'+g+d_,lm=.6)
        pv=a+.0165 if hinge==0 else b-.0165;ax=p+s*.003
        for z in(.22,h-.24): paumelle(zone,P(pv,ax,z))
        part('vantail','vantail','porte')
        with dyn(id,zone,P(pv,ax,0),ang,open0):
            x0,x1=a+.018,b-.018;rbox(zone,style,P(x0,min(p,k),.008),P(x1,max(p,k),h-.018),.003)
            hx,u=(x1-.06,-1) if hinge==0 else (x0+.06,1);vers=lambda q:(0,q) if sx else (q,0)
            for q,d in((s,p),(-s,k)):
                bequille(zone,P(hx,d,1.),vers(q),(u,0) if sx else (0,u))
                if verrou: condamnation(zone,P(hx,d,.925),vers(q),q==verrou)
        part(None)
    solids.append(dict(door=id,r=[a,at-.05,b,at+.05,z0,z0+h] if sx else [at-.05,a,at+.05,b,z0,z0+h]))
@gen
def spot(zone,x,y,z,p=9):
    """spot encastré (z = plafond) : collerette blanche, lentille en retrait au fond d'un petit cône ; p : 75 candelas par unité, à l'échelle du ciel de scene.py"""
    lathe(zone+'T','blanc',[(.045,0),(.045,-.003),(.043,-.005),(.037,-.005),(.0335,-.0012),(.0001,-.0012)],(x,y,z),20)
    lathe(zone+'T','lampe',[(.0325,-.0020),(.0001,-.0020)],(x,y,z),16)
    light('spot',(x,y,z-.008),.033,p)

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
def drap(zone,m,x0,x1,y,z,l=.50,dos=.41,r=.014,graine=0,ep=.007):
    """serviette épaisse pliée en deux dans sa largeur, puis posée sur une barre, de x0 à x1 : un seul tissu, le pli à droite, deux bords libres à gauche ; la nappe de dessous dépasse
    d'un doigt. Rang par rang : ourlet rond en bas, liteau tissé à plat (3 cm) un peu plus haut ; l et dos : longueurs devant et derrière ; ep : épaisseur d'une nappe"""
    rnd=random.Random(graine);n=20 if FIN else 9;k=5 if FIN else 3;w=x1-x0;f=ep*.62;b=rnd.uniform(0,6.3),rnd.uniform(0,6.3),rnd.uniform(1.1,1.6),rnd.uniform(2.3,3.1)
    # colonnes : nappe de dessous de gauche à droite, pli, nappe de dessus de droite à gauche ; (x, écart à la barre, dessus)
    u=np.linspace(0,1,n+1);C=[(x0+.004+(w-.004-f)*t_,ep*.5,0.) for t_ in u]+[(x1-f+f*math.sin(q),ep*.5+ep*1.12*(1-math.cos(q))/2,(1-math.cos(q))/2) for q in np.linspace(0,pi,k+2)[1:-1]]+[(x1-f-(w-f)*t_,ep*1.62,1.) for t_ in u]
    bas=[0,.010,.013,.049,.052,.055,.083,.086,.089];haut=lambda t_:[v for v in bas if v<t_-.02]+list(np.linspace(.089,t_,(15 if FIN else 7))[1:-1])
    R=[(1,v) for v in haut(l)]+[(0,q) for q in np.linspace(.0,pi,11 if FIN else 7)]+[(-1,v) for v in haut(dos)[::-1]]
    E=np.array([ep*(1.3 if v<=.010 or v in(.052,.086) else .45 if .054<v<.0835 else 1.) if c else ep for c,v in R])
    onde=lambda x,t_:(.55*math.sin(2*pi*b[2]*(x-x0)/w+b[0])+.45*math.sin(2*pi*b[3]*(x-x0)/w+b[1]))*t_
    G=[]
    for c,v in R:
        g=[]
        for x,o,h in C:
            p=r+o;L_=(l if c>0 else dos)+.012*(1-h)  # longueur de cette nappe
            if c==0: g.append((x,y-p*math.cos(v),z+p*math.sin(v)));continue
            d=L_-v*(L_/(l if c>0 else dos));t_=d/L_;g.append((x+.010*w*math.sin(pi*t_)*(1-2*(x-x0)/w)+.004*t_*(1-h),y-c*(p+(.007+.020*t_)*min(1,t_*7)*(1+onde(x,.95))*(1 if c>0 else .35)+.003*h*t_),z-d+.004*math.sin(3.4*(x-x0)/w*pi+b[0])*(t_>.93)))
        G.append(g)
    feuille(zone,m,G,2*w,l+dos,E[:,None,None])
def serviette(zone,m,x0,x1,y,z,l=.48,dos=.38,r=.014,graine=0):
    """torchon ou linge mince posé sur une barre horizontale, de x0 à x1 ; l et dos : longueurs devant et derrière ; plus épais, plié en deux : drap"""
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
    # passepoil sur le devant et le dessus des accoudoirs, dans les images seulement (voir gonfle)
    for c,e,s in((angle=='g',g,-1),(angle=='d',r,1)):
        if FIN and e and not c:
            r_=min(.045,e/2-.006);k=r_*.293-.0015;x0,x1,y0,z0,z1,q=s*(L/2-k),s*(L/2-e+k),-d/2+k,.115,.59-k,r_*.707 # au milieu de l'arrondi, à demi noyé
            T=[(x0,y0,z0),(x0,y0,z1-q)]+arc((x0,y0,z1-q),(x0-s*q,y0,z1),(x0,y0,z1),5)[1:]+[(x1+s*q,y0,z1)]+arc((x1+s*q,y0,z1),(x1,y0,z1-q),(x1,y0,z1),5)[1:]+[(x1,y0,z0)]
            sweep(zone,m,[f(p) for p in T],.0036,6,False)
    if plaid: jete(zone,plaid[0],deb,f,rz,plaid[1],plaid[2],h+.62,('canape',L,places,bras,dos,angle,h,depth,tuple(cush),'dossiers garnis'),fronce=.16)
def literie(zone,f,rz,w,l,h,duvet,bord=.19,haut=.60,repli=.26,graine=0):
    """couette simulée (textile.couette) posée sur un matelas w x l x h ; f : repère du lit, au pied du matelas -> maison"""
    import textile
    Q,nR=textile.couette(w,l,h,bord,haut,repli,graine=graine);e=1 if FIN else 2;fi=.0125
    if e>1: # application : le bord ondule plus serré que la maille gardée, sa silhouette serait en dents de scie
        Q=np.array(Q)
        for b in (Q[0],Q[-1],Q[:,0],Q[:,-1]):
            for _ in range(4): b[1:-1]=.25*b[:-2]+.5*b[1:-1]+.25*b[2:]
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
    if head: soft(zone,'linvert',f((0,l/2+.06,.55)),(w+.08,.09,.95),.035,.01,10,rz) # à peine plus large que le lit : les prises et les chevets restent libres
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
    add(zone,mi,ring([*((R-e,max(0,z-e)) for R,z in pr),(.012,h-e-.001)]),[f[::-1] for f in F+[(b-seg+k,b-seg+(k+1)%seg,b+(k+1)%seg,b+k) for k in range(seg)]])  # clair jusqu'à la douille
def ampoule(zone,c,p,a=.0225,bas=True,m='noir'):
    """ampoule opale allumée, de centre c et de rayon a, et sa douille, dessous (bas) ou au-dessus. Sa lumière est une sphère d'un millimètre de plus que le verre (L, dans scene.py) : elle part
    de l'ampoule que l'on voit. p : 470 lumens par unité, à l'échelle du ciel de scene.py. Rend la hauteur du bout de la douille"""
    s=1 if bas else -1;b=.0150 if a<.03 else .0185;f=-1.1*a
    lathe(zone,'lampe',[(r_,s*z_) for r_,z_ in [(min(.6*a,b-.001),-1.2*a),*((max(.0001,a*math.sin(q)),-a*math.cos(q)) for q in np.linspace(.6435,math.pi,fin(8)))]],c,16)
    lathe(zone,m,[(r_,s*z_) for r_,z_ in((.0001,f-.040),(b-.0025,f-.040),(b,f-.037),(b,f-.002),(b-.002,f),(.0001,f))],c,16)
    light('point',tuple(c),a+.001,p,ampoule=True);return c[2]+s*(f-.040)
@gen
def pendant(zone,x,y,z0,ztop,r=.16,m='noir',p=None):
    """suspension : coupole ouverte, claire à l'intérieur ; l'ampoule opale est au fond, sous sa douille. z0 = bord bas ; p : 2 (940 lumens) pour une petite coupole, 4 pour une grande"""
    h=r*.84;sweep(zone+'T','noir',[(x,y,z0+h+.03),(x,y,ztop)],.003,6)
    lathe(zone+'T',m,[(.048,0),(.048,-.017),(.045,-.021),(.009,-.023),(.007,-.034),(.0001,-.035)],(x,y,ztop),24)  # pavillon au plafond
    coupole(zone+'T',m,'blanc',(x,y,z0),r,h)
    lathe(zone+'T',m,[(r*.23,-.006),(r*.20,.012),(.014,.022),(.010,.045)],(x,y,z0+h),20)
    zb=ampoule(zone+'T',(x,y,z0+h*.46),p or (2 if r<.25 else 4),.0225 if r<.25 else .040,False,'noir')
    sweep(zone+'T','noir',[(x,y,zb-.002),(x,y,z0+h)],.006,8)
@gen
def rug(zone,m,x0,y0,x1,y1,z):
    TAPIS.append((zone,m,x0,y0,x1,y1,z+.020))  # les images calculées y plantent des poils (pipeline/photos.py)
    soft(zone,m,((x0+x1)/2,(y0+y1)/2,z+.011),(x1-x0,y1-y0,.022),.01,.0,22)
@gen
def tap(zone,x,y,z,h=.32,d=.2,m='noir',face=-1):
    sweep(zone,m,[(x,y,z),(x,y,z+h-.08)]+arc((x,y,z+h-.08),(x,y+face*d,z+h-.09),(x,y+face*d/2,z+h+.10),8)+[(x,y+face*d,z+h-.13)],.012,10)
    sweep(zone,m,[(x+.012,y,z+.06),(x+.07,y,z+.075)],.006,8)
@gen
def wc(zone,x,y,z,rz,dos=.19):
    """cuvette suspendue, 36 x 52 cm, dos plat contre le bâti (+y local, à la distance dos) ; lunette et couvercle séparés, arrêtés à 45 mm du bâti sur deux charnières"""
    n=fin(12,20);q=np.linspace(0,math.pi,2*n+1);co,si=np.cos(q),np.sin(q)
    def tour(h,a,nez,b,c): # contour en D : hauteur, demi-largeur, nez, fond, rayon des deux angles du fond
        m=nez+a*1.32;k=np.linspace(0,math.pi/2,5);g=lambda p,r:np.linspace(p,r,4)[1:-1]
        D=[*zip(a*np.sign(co)*np.abs(co)**.88,m-(m-nez)*si**.88),*((-a,v) for v in g(m,b-c)),*((-a+c-c*math.cos(t_),b-c+c*math.sin(t_)) for t_ in k),*((u,b) for u in g(-a+c,a-c)),*((a-c+c*math.sin(t_),b-c+c*math.cos(t_)) for t_ in k),*((a,v) for v in g(b-c,m))]
        return [(u,v,h) for u,v in D]
    def piece(m,T): # contours empilés, dessus fermé
        vs=[p for t_ in T for p in t_];s=len(T[0]);fs=[(i*s+k,i*s+(k+1)%s,(i+1)*s+(k+1)%s,(i+1)*s+k) for i in range(len(T)-1) for k in range(s)]
        fs.append(tuple(range(s))[::-1]);couvercle(vs,fs,[(len(T)-1)*s+k for k in range(s)],True);add(zone,m,xf(vs,(x,y,z),rz),plein(vs,fs))
    P=lambda *p:tuple(xf([p],(x,y,z),rz)[0])
    piece('ceram',[tour(h,a,u,dos,.012) for h,a,u in((.104,.062,.075),(.110,.090,.030),(.132,.116,-.040),(.172,.139,-.118),(.222,.157,-.190),(.278,.169,-.250),(.330,.1755,-.293),(.368,.1790,-.319),(.388,.1800,-.328),(.3965,.1785,-.3265),(.400,.1740,-.322))])
    f=dos-.045
    piece('blanc',[tour(h,.183-e,-.333+e,f-e,.030) for h,e in((.404,.003),(.4075,0),(.418,0),(.4215,.0035))])                 # lunette, 18 mm, sur quatre plots de 4 mm
    piece('blanc',[tour(h,.184-e,-.335+e,f-e,.030) for h,e in((.4245,.003),(.4275,0),(.434,0),(.4375,.0035),(.4390,.014))])  # couvercle, 14 mm
    for s in(-1,1):
        sweep(zone,'chrome',[P(s*.078,f+.020,.398),P(s*.078,f+.020,.412)],.0120,14);sweep(zone,'chrome',[P(s*.078-.021,f+.020,.4205),P(s*.078+.021,f+.020,.4205)],.0092,14)
        sweep(zone,'blanc',[P(s*.078,f-.006,.4205),P(s*.078,f+.014,.4205)],.0075,10)
@gen
def nightstand(zone,x,y,z,rz=0,lamp=True):
    f=lambda a,b:(xf([a],(x,y,z),0)[0],xf([b],(x,y,z),0)[0])
    a,b=f((-.2,-.18,.28),(.2,.18,.46));rbox(zone,'chene',a,b,.008)
    for sx in(-1,1):
        for sy in(-1,1): sweep(zone,'chene',[(x+sx*.16,y+sy*.14,z+.29),(x+sx*.18,y+sy*.16,z)],[.014,.01],8)
    if lamp:
        from equipements import lampe_poser  # catalogue chargé après ce module
        part('lampe','lampe de chevet','eclairage');lampe_poser(zone,x,y,z+.46)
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
