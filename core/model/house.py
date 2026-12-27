from lib import *
import math
pi=math.pi
# --- cotes de l'enveloppe : core/data/building.json fait autorité ---
import json
BAT=json.load(open(RACINE+'/core/data/building.json'));_e=BAT['enveloppe'];_n=BAT['niveaux'];_o=BAT['ouvertures']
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
N1=_op('n1-fenetre-nord') # existence signalée par Guillaume, cotes supposées
VEL=[tuple(_o[k]['rect']) for k in('combles-fenetre-toit-1','combles-fenetre-toit-2')] # y0,y1, distance horizontale au faîtage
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
        for k in set(dyns)-dy: dyns[k]['pivot']=g(dyns[k]['pivot'])
def outer():
    H=lambda L,z=0:[(a,c-z,b,d-z) for a,b,c,d in L]
    ob('ext-facade-sud','Façade sud','facade');rect('X','pierre',(0,0,0),(1,0,0),(0,0,1),W,2.68,H(SG),grp='ext')
    rect('X','facade',(0,0,2.68),(1,0,0),(0,0,1),W,6.12,H(S1+S2,2.68),grp='ext')
    ev=9.62
    ob('ext-facade-ouest','Façade ouest','facade');rect('X','ocre',(0,DP,0),(0,-1,0),(0,0,1),DP,ev,grp='ext')
    ob('ext-facade-est','Façade est','facade');rect('X','ocre',(W,0,0),(0,1,0),(0,0,1),DP,ev,H(E1+E2),grp='ext')
    g=lambda z0:[(0,0),(W,0),(W,ev-z0),(W/2,11.72-z0),(0,ev-z0)]
    ob('ext-pignon-sud','Pignon sud en bardage','facade');a,b,c,d=LUC;poly('X','bardage',(0,-.02,8.8),(1,0,0),(0,0,1),g(8.8),[[(a,c-8.8),(b,c-8.8),(b,d-8.8),(a,d-8.8)]],grp='ext',rot=True)
    pts=[(0,0),(W-7.80,0)] ;n=[(W-b,c,W-a,d) for a,b,c,d in N1+N2]
    ob('ext-facade-nord','Façade nord et pignon','facade');rect('X','ocre',(W,DP,0),(-1,0,0),(0,0,1),W,8.8,n,grp='ext');poly('X','ocre',(W,DP,8.8),(-1,0,0),(0,0,1),g(8.8),grp='ext')
    # linteaux béton au-dessus des fenêtres du 2e
    ob('ext-linteaux-n2','Linteaux béton du 2e étage','facade')
    for a,b,c,d in S2: box('X','betonmur',(a-.18,-.035,d+.0),(b+.18,.0,d+.13),skip='N',grp='ext')
    # balcon bois sur toute la largeur
    ob('ext-balcon','Balcon bois du 1er étage','exterieur');z=2.80;yb=-1.05
    box('X','volet',(0,yb,z-.10),(W,0,z),skip='N',grp='bal')
    for x in np.linspace(.35,W-.35,6): box('X','volet',(x-.06,yb+.08,z-.26),(x+.06,0,z-.10),skip='NT',grp='bal')
    P=[(.05,-.05),(.05,yb+.05),(W-.05,yb+.05),(W-.05,-.05)]
    for a,b in zip(P,P[1:]):
        for h,q in((.93,.045),(.10,.035)): box('X','volet',(min(a[0],b[0])-q*.7,min(a[1],b[1])-q*.7,z+h-.035),(max(a[0],b[0])+q*.7,max(a[1],b[1])+q*.7,z+h+.035),grp='bal',lm=.5)
        L=math.dist(a,b);n_=int(L/.15);dx,dy=(b[0]-a[0])/L,(b[1]-a[1])/L
        for i in range(1,n_):
            x,y=a[0]+dx*L*i/n_,a[1]+dy*L*i/n_
            lathe('X','volet',[(.017,.13),(.03,.22),(.018,.32),(.032,.50),(.018,.68),(.03,.80),(.017,.90)],(x,y,z),6)
    solids.extend([[0,yb-.1,W,yb+.12,z-.3,z+1],[-.2,yb,.1,0,z-.3,z+1],[W-.1,yb,W+.1,0,z-.3,z+1]])
    floors.append([0,yb,W,t+.01,z+.02])
    for a,b,c,d in S1:
        ob(f'ext-volets-{1+S1.index((a,b,c,d))}',f'Volets de la porte-fenêtre {1+S1.index((a,b,c,d))}','menuiserie');w=(b-a)/2+.02
        for x in(a-w-.03,b+.03):
            box('X','volet',(x,-.05,2.88),(x+w,-.012,d),skip='N',grp='ext')
            for h in(.35,1.75): box('X','volet',(x+.02,-.07,2.88+h),(x+w-.02,-.05,2.88+h+.1),skip='N',grp='ext')
    # porte du garage de la maison + abri en tôle + deux garages sous terrasse
    def gdoor(a,b,d,y,both=True):
        w=(b-a)/3
        for i in range(3):
            x=a+i*w
            box('X','volet',(x+.05,y+.01,.03),(x+w-.05,y+.05,1.80),skip='NTB',grp='ext',rot=True)
            if both: box('G','volet',(x+.05,y+.01,.03),(x+w-.05,y+.05,1.80),skip='STB')
            z_='G' if both else 'X'
            for p,q in(((x,y,0),(x+.05,y+.06,d)),((x+w-.05,y,0),(x+w,y+.06,d)),((x,y,1.80),(x+w,y+.06,1.86)),((x,y,d-.05),(x+w,y+.06,d))): box(z_,'bac',p,q,grp='' if both else 'ext')
            if both: specials.append(dict(kind='glass',zone='G',P=[(x+.05,y+.03,1.86),(x+w-.05,y+.03,1.86),(x+w-.05,y+.03,d-.05),(x+.05,y+.03,d-.05)]))
            else: box('X','verrenoir',(x+.05,y+.03,1.86),(x+w-.05,y+.04,d-.05),skip='NTBWE',grp='ext')
    ob('rdc-porte-garage','Porte du garage','porte');gdoor(6.83,8.80,2.30,.10)
    TX,TY,tz=15.35,5.70,2.75
    ob('ext-garages-voisins','Garages sous la terrasse','exterieur');rect('X','ocre',(W,0,0),(1,0,0),(0,0,1),TX-W,tz,[(.10,0,2.2,2.35),(2.65,0,4.95,2.42)],grp='ter')
    gdoor(10.10,12.20,2.35,.02,False);gdoor(12.65,14.95,2.42,.02,False)
    rect('X','ocre',(TX,0,0),(0,1,0),(0,0,1),TY,tz,grp='ter');rect('X','ocre',(TX,TY,0),(-1,0,0),(0,0,1),TX-W,tz,grp='ter')
    ob('ext-terrasse','Terrasse est','exterieur');rect('X','granit',(W,0,tz),(1,0,0),(0,1,0),TX-W,TY,grp='ter');floors.append([W-t-.02,.0,TX,TY,tz+.0])
    ob('ext-terrasse-garde-corps','Garde-corps de la terrasse','garde-corps');Q=[(W+.06,.06),(TX-.06,.06),(TX-.06,TY-.06),(W+.06,TY-.06)]
    for a,b in zip(Q,Q[1:]):
        for h in(.98,.12): sweep('X','fonte',[(*a,tz+h),(*b,tz+h)],.017,6)
        L=math.dist(a,b);n_=int(L/.13)
        for i in range(n_+1): x,y=a[0]+(b[0]-a[0])*i/n_,a[1]+(b[1]-a[1])*i/n_;sweep('X','fonte',[(x,y,tz),(x,y,tz+.98)],.02 if i%12==0 else .006,5,close=False)
    solids.extend([[W,-.1,TX,.14,tz-.4,tz+1],[TX-.14,0,TX+.1,TY,tz-.4,tz+1],[W,TY-.14,TX,TY+.1,tz-.4,tz+1]])
    ob('ext-abri-tole','Abri en tôle','exterieur');box('X','tole',(-.3,-1.9,0),(6.45,0,2.5),skip='NB',grp='abri')
    # table et bancs sur la terrasse
    ob('ext-table-terrasse','Table et bancs de la terrasse','mobilier');box('X','bois_ext',(12.1,2.3,tz+.70),(13.9,3.15,tz+.75),grp='ter')
    for y in(1.85,3.35): box('X','bois_ext',(12.1,y,tz+.42),(13.9,y+.3,tz+.46),grp='ter')
    for x in(12.35,13.55): box('X','bois_ext',(x+.1,1.95,tz+.34),(x+.17,3.55,tz+.419),grp='ter');box('X','bois_ext',(x,2.55,tz),(x+.09,2.9,tz+.699),grp='ter');[box('X','bois_ext',(x,y,tz),(x+.09,y+.09,tz+.38),grp='ter') for y in(1.95,3.46)]
    solids.append([12.1,1.85,13.9,3.65,tz,tz+.8])
    # sol enneigé à l'arrière (niveau de la porte nord)
    ob('ext-terrain-nord','Sol enneigé au nord','terrain');box('X','neige',(-.8,DP,0),(W,DP+3.4,4.45),skip='B',grp='ter',lm=.4);box('X','neige',(6.0,DP,4.45),(W,DP+3.4,5.74),skip='B',grp='ter',lm=.6)
    ob('ext-terrain-sud','Sol enneigé de démonstration','terrain');box('X','neige',(-2.5,-6.5,-.4),(17.5,DP+3.4,-.01),skip='B',grp='terrain',lm=.35)
    # bûcher adossé au nord
    ob('ext-bucher','Bûcher adossé au nord','exterieur');rect('X','bac',(6.0,DP+2.3,5.95),(-1,0,0),(0,-2.3,1.02),5.9,math.hypot(2.3,1.02),grp='ter',lm=.6);rect('X','bardage',(.1,DP+2.3,5.93),(1,0,0),(0,-2.3,1.02),5.9,math.hypot(2.3,1.02),grp='ter',lm=.4)
    for x in(.15,2.9,5.6): box('X','volet',(x,DP+2.1,4.45),(x+.12,DP+2.22,5.95),skip='TB',grp='ter')
    box('X','ecorce',(.4,DP+1.2,4.45),(3.6,DP+1.7,5.85),skip='B',grp='ter')
    # toiture
    ob('ext-toiture','Toiture bac acier','toiture');rt=11.90;HW=6.0;y0r,y1r=-1.0,DP+.75;wd=y1r-y0r;k=math.hypot(1,sl)
    for s in(-1,1):
        L=HW*k;ex=XR+s*HW;ez=rt-HW*sl;U=V((0,-1,0)) if s<0 else V((0,1,0));Vv=V((-s,0,sl)).normalized()
        o=V((ex,y1r if s<0 else y0r,ez));hs=[]
        for a,b,xa,xb in VEL:
            u0,u1=(y1r-b,y1r-a) if s<0 else (a-y0r,b-y0r);hs.append((u0,(HW-xb)*k,u1,(HW-xa)*k))
        rect('X','bac',o,U,Vv,wd,L,hs,grp='toit',lm=.5)
        o2=o-V((0,0,.14));U2=-U
        rect('X','bardage',o2+U*wd,U2,Vv,wd,L,[(wd-c,b,wd-a,d) for a,b,c,d in hs],grp='toit',lm=.5)
        rect('X','bac',o2,U,(0,0,1),wd,.14,grp='toit',lm=.4)
        for yy,dr in((y0r,1),(y1r,-1)):
            a=V((XR,yy,rt-.14));b=V((ex,yy,ez-.14));p,q=(b,a) if (s<0)==(dr>0) else (a,b)
            patches.append(dict(zone='X',mat='bac',P=[tuple(p),tuple(q),tuple(q+V((0,0,.14))),tuple(p+V((0,0,.14)))],T=[(0,1,2),(0,2,3)],uv=[(0,0),(0,5),(.1,5),(.1,0)],l=[(0,0),(L,0),(L,.14),(0,.14)],w=L,h=.14,lm=.4,grp='toit'))
        for d_ in(1.9,4.55):   # abouts de pannes
            x=XR+s*d_;zz=rt-.16-d_*sl
            box('X','betonmur',(x-.10,y0r+.12,zz-.26),(x+.10,0,zz),skip='N',grp='toit');box('X','betonmur',(x-.10,DP,zz-.26),(x+.10,y1r-.12,zz),skip='S',grp='toit')
    ob('ext-cheminees','Souches de cheminée','toiture')
    for x,y,h in((6.30,1.0,1.1),(5.35,6.35,.9)): box('X','ocre',(x-.32,y-.28,rz_(x)+.2),(x+.32,y+.28,rt+h-.35),skip='B',grp='toit');box('X','bac',(x-.38,y-.34,rt+h-.28),(x+.38,y+.34,rt+h-.22),grp='toit')
outer()

# ---------- menuiseries ----------
@gen
def frenchdoor(zone,id,a,b,z0,z1,ang=88):
    y=.26;fr=.05
    box(zone,'chene',(a,y-.04,z0),(a+fr,y+.04,z1));box(zone,'chene',(b-fr,y-.04,z0),(b,y+.04,z1));box(zone,'chene',(a,y-.04,z1-fr),(b,y+.04,z1))
    box(zone,'granit',(a,.02,z0-.0),(b,t,z0+.012),skip='BEW')
    m=(a+b)/2
    for k,(x0,x1,px,s) in enumerate(((a+fr,m-.002,a+fr,-1),(m+.002,b-fr,b-fr,1))):
        with dyn(f'{id}{k}',zone,(px,y+.02,z0),-s*ang*-1 if False else (ang if s<0 else -ang),False):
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
    T=.045;c=.05
    def B(p,q,m='chene'):
        if axis=='x': box(zone,m,(p[0],at-T+p[1],p[2]),(q[0],at-T+q[1],q[2]))
        else: box(zone,m,(at-T+p[1],p[0],p[2]),(at-T+q[1],q[0],q[2]))
    for s0,s1 in((a-c,a+.015),(b-.015,b+c)): B((s0,-.012,z0),(s1,2*T+.012,z0+h+.05))
    B((a+.015,-.012,z0+h-.015),(b-.015,2*T+.012,z0+h+.05))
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
    lathe(zone+'T','blanc',[(.045,0),(.045,-.004),(.036,-.004)],(x,y,z),20);
    lathe(zone+'T','lampe',[(.034,-.003),(.0001,-.003)][::1],(x,y,z),16)
    light('spot',(x,y,z-.02),.05,p)
def skirting(zone,pts,z,m='chene'):pass

# ---------- mobilier ----------
@gen
def chair(zone,x,y,z,rz,m='linvert'):
    P=lambda p:xf([p],(x,y,z),rz)[0]
    # assise + dossier enveloppant
    soft(zone,m,tuple(P((0,0,.455))),(.46,.45,.07),.03,.012,8,rz)
    nx,nz=18,7;vs=[];fs=[]
    for s in(0,1):
        for j in range(nz+1):
            v=j/nz
            for i in range(nx+1):
                a=(i/nx-.5)*2.5;R=.245+(.03 if s else 0)+.02*v
                e=math.sqrt(max(0,1-(abs(i/nx-.5)*2)**6))
                h=.50+.32*v*(.55+.45*e) ; vs.append((R*math.sin(a),-.0+R*math.cos(a)*.98,h))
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
def sofa(zone,x,y,z,rz,L=2.1,m='sofa',cush=('linocre','teddy'),depth=.92):
    f=lambda c:tuple(xf([c],(x,y,z),rz)[0]);d=depth
    soft(zone,m,f((0,0,.24)),(L,d,.20),.035,0,10,rz)
    for s in(-1,1): soft(zone,m,f((s*(L/2-.09),0,.34)),(.18,d,.42),.06,.0,10,rz)
    soft(zone,m,f((0,d/2-.10,.46)),(L-.3,.20,.56),.06,0,10,rz)
    w=(L-.38)/2
    for s in(-1,1):
        soft(zone,m,f((s*w/2,-.09,.41)),(w-.01,d-.22,.17),.055,.022,14,rz)
        soft(zone,m,f((s*w/2,d/2-.27,.66)),(w-.02,.17,.42),.07,.03,14,rz,rx=-.16)
    for sx in(-1,1):
        for sy in(-1,1): sweep(zone,'chene',[f((sx*(L/2-.12),sy*(d/2-.1),.15)),f((sx*(L/2-.10),sy*(d/2-.08),0))],[.022,.015],10)
    pillow(zone,cush[0],f((-L/2+.40,-.02,.70)),.46,.46,.17,rz,rx=pi/2-.42,ry=.0)
    pillow(zone,cush[1],f((-L/2+.72,-.06,.67)),.42,.42,.16,rz+.12,rx=pi/2-.5)
    pillow(zone,cush[1],f((L/2-.42,-.02,.69)),.46,.46,.17,rz-.1,rx=pi/2-.42)
    # plaid posé sur l'accoudoir
    nx,ny=16,34;vs=[];path=[]
    a=L/2-.09
    prof=[(a-.32,.505),(a-.2,.515),(a-.12,.53),(a-.10,.57),(a,.568),(a+.095,.56),(a+.108,.50),(a+.11,.35),(a+.115,.18)]
    P=np.array(prof);s=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];q=np.linspace(0,s[-1],ny+1)
    px,pz=np.interp(q,s,P[:,0]),np.interp(q,s,P[:,1]);uv=[];F=[]
    for j in range(ny+1):
        for i in range(nx+1): vs.append((px[j]+.004*math.sin(i*1.7+j*.3),-.38+.55*i/nx+.01*math.sin(j*.35),pz[j]+.006+.004*math.sin(i*2.1)))
    for j in range(ny):
        for i in range(nx):
            N=nx+1;f_=(j*N+i,j*N+N+i,j*N+N+i+1,j*N+i+1);F.append(f_[::-1]);uv+=[((k%N)/nx*.55/.55,q[k//N]/.55) for k in f_[::-1]]
    add(zone,'tartan',xf(vs,(x,y,z),rz),F,uv)
DUV={}
def drape(size,h,over,seed=0,key=None):
    """couette : drapé calculé par simulation de tissu"""
    key=(size,h,over)
    if key in DUV: return DUV[key]
    w,l=size;sc=bpy.context.scene;keep=list(bpy.data.objects)
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,h/2));c=bpy.context.object;c.scale=(w-.06,l-.02,h);c.modifiers.new('b','BEVEL').width=.05;c.modifiers['b'].segments=4;c.modifiers.new('c','COLLISION');c.collision.thickness_outer=.012
    n=52;me=bpy.data.meshes.new('d');W_=w+2*over;L_=l*.74;vs=[];fs=[]
    for j in range(n+1):
        for i in range(n+1): vs.append((-W_/2+W_*i/n+.015*math.sin(j*.9),-l/2-over+(L_+over)*j/n,h+.02+(.03+.02*math.sin(i*.8+j*.5)*math.cos(j*.37))*min(1,(n-j)/6)))
    for j in range(n):
        for i in range(n): f=j*(n+1)+i;fs.append((f,f+1,f+n+2,f+n+1))
    me.from_pydata(vs,[],fs);o=bpy.data.objects.new('d',me);sc.collection.objects.link(o)
    m=o.modifiers.new('cl','CLOTH');s=m.settings;s.quality=6;s.mass=.35;s.tension_stiffness=12;s.bending_stiffness=.9;s.air_damping=2;m.collision_settings.use_self_collision=False;m.collision_settings.distance_min=.012
    sc.frame_start=1;sc.frame_end=70;m.point_cache.frame_end=70
    vg=o.vertex_groups.new(name='p');vg.add([n*(n+1)+i for i in range(int(n*.25),int(n*.75))],1,'REPLACE');s.vertex_group_mass='p'
    for f in range(1,71): sc.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get();e=o.evaluated_get(dg).to_mesh();P=np.array([v.co for v in e.vertices])
    # épaissir
    nm=np.array([v.normal for v in e.vertices]);nm*=np.sign(nm[:,2:3]+1e-6)*0+1
    nn=n+1;u=np.arange(nn)/n;ed=np.minimum(np.minimum(u,1-u)[None,:]*12,1)**.5*np.minimum(np.minimum(u,1-u)[:,None]*12,1)**.5
    th=(.045*ed).reshape(-1,1);Q=P+nm*th
    F=[tuple(f) for f in fs];N=nn*nn;F2=F+[tuple(N+q for q in f[::-1]) for f in F]
    V2=np.r_[Q,P];uvs=[(vs[k%N][0]/.28,vs[k%N][1]/.28) for f in F2 for k in f]
    for ob in [ob for ob in bpy.data.objects if ob not in keep]: bpy.data.objects.remove(ob)
    sc.frame_set(1);DUV[key]=(V2,F2,uvs);print('drapé',key,V2.min(0),V2.max(0));return DUV[key]
@gen
def bed(zone,x,y,z,rz,w=1.4,l=2.0,duvet='linblanc',thr='tartan',head=True,low=.0):
    """tête vers +y local"""
    f=lambda c:tuple(xf([c],(x,y,z),rz)[0]);b=.30-low
    soft(zone,'chene' if False else 'chenefonce',f((0,0,b-.09)),(w+.06,l+.04,.10),.012,0,6,rz)
    soft(zone,'joint',f((0,0,(b-.14)/2)),(w-.2,l-.2,max(.02,b-.14)),.01,0,4,rz)
    soft(zone,'linblanc',f((0,0,b+.07)),(w,l,.22),.05,.0,12,rz)
    P,F,uv=drape((w,l),.18,.24 if low==0 else .14);add(zone,duvet,xf(P,f((0,0,b)),rz),F,uv)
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
@gen
def pendant(zone,x,y,z0,ztop,r=.16,m='noir',p=25):
    sweep(zone+'T','noir',[(x,y,z0+r*.75),(x,y,ztop)],.003,5)
    lathe(zone+'T',m,[(r,0),(r*.96,r*.3),(r*.7,r*.62),(r*.25,r*.8),(.02,r*.86),(.02,r*.95)],(x,y,z0),30)
    lathe(zone+'T','lampe',[(.0001,-.02),(.03,-.005),(.038,.03),(.0001,.06)],(x,y,z0+.02),14)
    light('point',(x,y,z0-.03),.05,p)
@gen
def rug(zone,m,x0,y0,x1,y1,z): soft(zone,m,((x0+x1)/2,(y0+y1)/2,z+.011),(x1-x0,y1-y0,.022),.01,.0,22)
@gen
def tap(zone,x,y,z,h=.32,d=.2,m='noir',face=-1):
    sweep(zone,m,[(x,y,z),(x,y,z+h-.08)]+arc((x,y,z+h-.08),(x,y+face*d,z+h-.09),(x,y+face*d/2,z+h+.10),8)+[(x,y+face*d,z+h-.13)],.012,10)
    sweep(zone,m,[(x+.012,y,z+.06),(x+.07,y,z+.075)],.006,8)
@gen
def kitchen(zone,x0,x1,yb,z,H,front='laque',tall='W',win=None,snk=None,hob=None,objs=True):
    """linéaire sur mur nord (dos à y=yb), façades au sud"""
    dp=.60;tw=.60;yf=yb-dp
    tx=(x0,x0+tw) if tall=='W' else (x1-tw,x1);bx=(x0+tw,x1) if tall=='W' else (x0,x1-tw)
    part('colonne-froid','colonne réfrigérateur intégré','electromenager')
    # colonne réfrigérateur
    box(zone,'joint',(tx[0]+.004,yf+.02,z+.02),(tx[1]-.004,yb,z+H),skip='NB');g=.0022
    qx=tx[1]-.004 if tall=='W' else tx[0];box(zone,front,(qx,yf+.02,z),(qx+.004,yb,z+H),skip='NBS')
    for a,b in((.08,.72),(.72,H-.0)): box(zone,front,(tx[0]+g,yf,z+a+g),(tx[1]-g,yf+.02,z+b-g),skip='N')
    hx=tx[1]-.05 if tall=='W' else tx[0]+.03
    sweep(zone,'noir',[(hx,yf-.03,z+.95),(hx,yf-.03,z+1.35)],.007,8)
    box(zone,'joint',(tx[0],yf+.05,z),(tx[1],yf+.06,z+.08))
    part('meubles-bas','meubles bas','mobilier')
    # meubles bas
    box(zone,'joint',(bx[0],yf+.05,z),(bx[1],yf+.06,z+.10));box(zone,'joint',(bx[0]+.002,yf+.021,z+.10),(bx[1]-.002,yb-.02,z+.855),skip='NB')
    if tall=='W': box(zone,front,(bx[1]-.018,yf,z),(bx[1],yb,z+.86),skip='NB')
    else: box(zone,front,(bx[0],yf,z),(bx[0]+.018,yb,z+.86),skip='NB')
    L=bx[1]-bx[0];n=round(L/.6);w=L/n;hob=(n-2 if tall=='W' else 1) if hob is None else hob;snk=(0 if tall=='W' else n-1) if snk is None else snk
    for i in range(n):
        a,b=bx[0]+i*w+g,bx[0]+(i+1)*w-g
        if i==hob:
            part('four','four encastré','electromenager');box(zone,'verrenoir',(a,yf,z+.26),(b,yf+.02,z+.83),skip='N');box(zone,front,(a,yf,z+.105),(b,yf+.02,z+.256),skip='N')
            sweep(zone,'noir',[(a+.05,yf-.035,z+.74),(b-.05,yf-.035,z+.74)],.008,8)
            for q in(a+.07,b-.07): sweep(zone,'noir',[(q,yf-.035,z+.74),(q,yf,z+.74)],.005,6)
            part('meubles-bas')
        elif i==snk: box(zone,front,(a,yf,z+.105),(b,yf+.02,z+.83),skip='N')
        else:
            for c,d in((.105,.36),(.364,.62),(.624,.83)): box(zone,front,(a,yf,z+c),(b,yf+.02,z+d),skip='N')
    part('plan-de-travail','plan de travail','mobilier')
    # plan de travail avec cuve
    sx=(bx[0]+(snk+.5)*w);cu=(sx-.25,yb-.50,sx+.25,yb-.11)
    zt=z+.90;ov=.025
    rect(zone,'plan',(bx[0],yf-ov,zt),(1,0,0),(0,1,0),L,dp+ov,[(cu[0]-bx[0],cu[1]-yf+ov,cu[2]-bx[0],cu[3]-yf+ov)])
    box(zone,'plan',(bx[0],yf-ov,zt-.035),(bx[1],yb,zt),skip='TN')
    part('evier','évier et mitigeur','sanitaire')
    a,b,c,d=cu;q=.19
    rect(zone,'chrome',(a,b,zt-q),(1,0,0),(0,1,0),c-a,d-b)
    rect(zone,'chrome',(c,b,zt-q),(-1,0,0),(0,0,1),c-a,q);rect(zone,'chrome',(a,d,zt-q),(1,0,0),(0,0,1),c-a,q)
    rect(zone,'chrome',(a,b,zt-q),(0,1,0),(0,0,1),d-b,q);rect(zone,'chrome',(c,d,zt-q),(0,-1,0),(0,0,1),d-b,q)
    tap(zone,sx,yb-.06,zt)
    part('plaque','plaque de cuisson','electromenager')
    hc=bx[0]+(hob+.5)*w;box(zone,'verrenoir',(hc-.29,yb-.54,zt),(hc+.29,yb-.04,zt+.006),skip='B')
    part('credence','crédence','revetement')
    # crédence, hotte, étagères chêne
    top=min(1.45,H-.62)
    rect(zone,'zellige',(bx[0],yb-.008,zt),(1,0,0),(0,0,1),L,top-.90+.0,[(win[0]-bx[0]-.03,-1,win[1]-bx[0]+.03,9)] if 0 else ())if not win else [rect(zone,'zellige',(p,yb-.008,zt),(1,0,0),(0,0,1),q-p,top-.90) for p,q in((bx[0],win[0]),(win[1],bx[1]))]
    part('hotte','hotte','electromenager')
    box(zone,front,(hc-.30,yb-.32,z+top+.10),(hc+.30,yb,z+H),skip='N');box(zone,'noir',(hc-.29,yb-.31,z+top+.085),(hc+.29,yb-.01,z+top+.10))
    part('etageres','étagères et bandeau lumineux','mobilier')
    segs=[(bx[0],hc-.30),(hc+.30,bx[1])] if not win else [(bx[0],win[0]-.04),(win[1]+.04,hc-.30),(hc+.30,bx[1])]
    for a,b in segs:
        if b-a<.25: continue
        for zz in ((top,top+.36) if H>2.3 else (top,)):
            box(zone,'chene',(a+.01,yb-.24,z+zz),(b-.01,yb-.0,z+zz+.03),skip='N')
        box(zone,'lampe',(a+.03,yb-.12,z+top-.006),(b-.03,yb-.10,z+top-.001),skip='T',lm=.2);light('area',((a+b)/2,yb-.11,z+top-.02),(b-a-.06,.03),5*(b-a))
    part('objets','vaisselle, plantes et objets posés','decoration')
    # objets
    s0=max(segs,key=lambda q:q[1]-q[0]);sh=z+top+.03
    for i in range(3): lathe(zone,'ceram',[(.03,0),(.04,.01),(.043,.08),(.04,.085),(.037,.08),(.034,.012),(.0001,.01)],(s0[0]+.10+i*.105,yb-.12,sh),20)
    for i in range(6): lathe(zone,'blanc',[(.05,0),(.12,.018),(.122,.022),(.05,.006),(.0001,.005)],(s0[1]-.18,yb-.125,sh+i*.011),28)
    ph(zone,'potted_plant_04',(s0[0]+(s0[1]-s0[0])*.52,yb-.12,sh),.6,.75 if H<2.3 else .95)
    ph(zone,'wooden_cutting_board',(sx+(.52 if tall=='W' else -.55),yb-.035,zt+.16),0,1) if False else None
    if objs:
        bxm=sx+.42*(1 if tall=='W' else -1)
        ph(zone,'wooden_cutting_board',(bxm+.12,yb-.25,zt),.3)
        ph(zone,'wooden_bowl_01',(hc+(.62 if tall!='W' and False else -.62 if tall=='W' else .62),yb-.26,zt),.4,.95)
        c=(hc+(-.62 if tall=='W' else .62),yb-.26,zt+.035)
        ph(zone,'food_pears_asian_01',(c[0]-.02,c[1],c[2]+.02),0,1.15)
    if H>2.3:
        for i,k in enumerate(('ceramic_vase_01','ceramic_vase_02')): ph(zone,k,(s0[0]+.2+i*.32,yb-.12,z+top+.39),0,.72)
    part(None)
    solid(zone,x0,yf-.02,x1,yb,0,H)
@gen
def wc(zone,x,y,z,rz):
    """dos en +y local"""
    loft(zone,'ceram',[(0,.0,.12,.10,.16,2.4),(0,-.02,.20,.13,.21,2.4),(0,-.03,.30,.17,.255,2.3),(0,-.03,.385,.18,.265,2.3),(0,-.03,.40,.178,.262,2.3)],36,rz,(x,y,z))
    loft(zone,'blanc',[(0,-.03,.402,.182,.267,2.3),(0,-.03,.42,.183,.268,2.3),(0,-.03,.428,.178,.262,2.3)],36,rz,(x,y,z))
@gen
def bath(zone,z,cz,vx,sh,gx,gy,wcp,tw,y0=4.59):
    """vx: meuble vasque (x0,x1) mur nord ; sh: douche (x0,x1) ; gx: vitrage, gy: son début ; wcp=(x,y,rz) ; tw: x du sèche-serviettes mur sud"""
    part('meuble-vasque','meuble vasque','sanitaire')
    y1=iy1;vx0,vx1=vx;yf=y1-.48
    box(zone,'chene',(vx0,yf+.02,z+.38),(vx1,y1,z+.82),skip='N');m=(vx0+vx1)/2
    for a,b in((vx0,m),(m,vx1)):
        for c,d in((.38,.60),(.603,.82)): box(zone,'chene',(a+.002,yf,z+c+.002),(b-.002,yf+.018,z+d-.002),skip='N')
    box(zone,'plan',(vx0-.01,yf-.01,z+.82),(vx1+.01,y1,z+.85),skip='N')
    lathe(zone,'ceram',[(.13,0),(.19,.03),(.215,.10),(.217,.125),(.207,.125),(.198,.10),(.16,.035),(.0001,.02)],(m,y1-.25,z+.85),40)
    sweep(zone,'laiton',[(m,y1,z+1.10),(m,y1-.13,z+1.10),(m,y1-.15,z+1.085)],.011,10);sweep(zone,'laiton',[(m+.09,y1,z+1.10),(m+.09,y1-.05,z+1.10)],.014,10)
    part('miroir','miroir éclairé','sanitaire')
    mz0,mz1=z+1.18,z+2.05;a,b=vx0+.08,vx1-.08;specials.append(dict(kind='mirror',zone=zone,P=[(a,y1-.031,mz0),(b,y1-.031,mz0),(b,y1-.031,mz1),(a,y1-.031,mz1)]))
    box(zone,'noir',(a-.01,y1-.03,mz0-.01),(b+.01,y1-.005,mz1+.01),skip='N');light('area',(m,y1-.10,mz1+.02),(1,.04),9);part('meuble-vasque');solid(zone,vx0,yf,vx1,y1)
    part('objets','objets de toilette','decoration');ph(zone,'ceramic_vase_03',(vx1-.10,y1-.14,z+.85),.4,.55);lathe(zone,'laiton',[(.03,0),(.032,.12),(.012,.13),(.012,.16),(.0001,.165)],(vx0+.12,y1-.14,z+.85),18)
    part('douche','douche','sanitaire')
    sx0,sx1=sh;box(zone,'granit',(sx0,max(y0,4.59),z),(sx1,y1,z+.012),skip='BN')
    specials.append(dict(kind='glass',zone=zone,P=[(gx,gy+.02,z+.02),(gx,y1,z+.02),(gx,y1,z+2.0),(gx,gy+.02,z+2.0)]))
    box(zone,'noir',(gx-.012,gy,z),(gx+.012,gy+.02,z+2.0));box(zone,'noir',(gx-.012,gy+.02,z+2.0),(gx+.012,y1,z+2.02));box(zone,'noir',(gx-.012,gy+.02,z),(gx+.012,y1,z+.02));solids.append([gx-.03,gy,gx+.03,y1,z,z+2])
    sx=(sx0+sx1)/2;hh=2.12;sweep(zone,'laiton',[(sx,y1,z+1.05),(sx,y1-.06,z+1.05),(sx,y1-.06,z+hh-.05)]+arc((sx,y1-.06,z+hh-.05),(sx,y1-.12,z+hh),(sx,y1-.06,z+hh),5)+[(sx,y1-.40,z+hh)],.011,10)
    lathe(zone,'laiton',[(.12,-.03),(.12,-.018),(.02,-.01),(.012,.0)],(sx,y1-.40,z+hh),36);box(zone,'laiton',(sx-.14,y1-.05,z+1.02),(sx+.14,y1,z+1.06),skip='N')
    part('seche-serviettes','sèche-serviettes électrique','equipement')
    for k in range(9): sweep(zone,'noir',[(tw,y0+.05,z+.65+k*.12),(tw+.33,y0+.05,z+.65+k*.12)],.009,8)
    for q in(tw,tw+.33): sweep(zone,'noir',[(q,y0+.05,z+.58),(q,y0+.05,z+1.68)],.012,8)
    soft(zone,'linvert',(tw+.165,y0+.055,z+1.20),(.30,.06,.52),.022,0,10)
    part('wc','WC suspendu','sanitaire')
    x,y,r=wcp
    if r>0 and r<3: # dos au mur ouest
        wc(zone,x+.31,y,z,r);box(zone,'zellige',(x,y-.32,z),(x+.12,y+.32,z+1.08),skip='WB');box(zone,'chene',(x,y-.33,z+1.08),(x+.135,y+.33,z+1.105),skip='W');solid(zone,x,y-.2,x+.63,y+.2);box(zone,'blanc',(x+.12,y-.07,z+.93),(x+.127,y+.07,z+1.02),skip='W')
    else: # dos au mur sud
        wc(zone,x,y+.31,z,r);box(zone,'zellige',(x-.32,y,z),(x+.32,y+.12,z+1.08),skip='SB');box(zone,'chene',(x-.33,y,z+1.08),(x+.33,y+.135,z+1.105),skip='S');solid(zone,x-.2,y,x+.2,y+.63);box(zone,'blanc',(x-.07,y+.12,z+.93),(x+.07,y+.127,z+1.02),skip='S')
    part('spots','spots','eclairage')
    for q in((m,5.4),(sx,5.4)): spot(zone,*q,cz)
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
def art_objs(zone):pass
