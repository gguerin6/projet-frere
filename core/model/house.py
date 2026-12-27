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
    onde=lambda u:sum(k*math.sin(2*pi*n*u+p) for n,p,k in a)/1.5
    R=[(-r,-l*(1-j/11),1) for j in range(12)]+[(-r*math.cos(q),r*math.sin(q),0) for q in np.linspace(.35,pi-.35,5)]+[(r,-dos*j/8,-1) for j in range(9)]
    G=[]
    for dy,dz,c in R:
        t=max(0,-dz)/l;serre=.022*w*math.sin(min(1,t*1.4)*pi)*.6
        G.append([(x0+w*i/nx+serre*(1-2*i/nx),y+dy-(c*(.004+.011*t)*(1+onde(i/nx)) if c>0 else -.0025*t*(1+onde(1-i/nx)) if c<0 else 0),z+dz+(.005*math.sin(5*i/nx+graine) if t>.98 else 0)) for i in range(nx+1)])
    feuille(zone,m,G,w,l+dos,.006)
def jete(zone,m,deb,f,rz,taille,centre,h0,images=46):
    """plaid posé sur les morceaux ajoutés à la zone depuis le rang deb : simulation de tissu, 7 mm d'épaisseur, franges. f : repère du meuble -> maison ; centre = (x, y, rotation), longueur selon y"""
    sc=bpy.context.scene;Vb,Fb=[],[]
    for q in dense[cur[0] or zone][deb:]: Fb+=[[len(Vb)+i for i in g] for g in q[2]];Vb+=[tuple(p) for p in q[1]]
    keep=list(bpy.data.objects);me=bpy.data.meshes.new('b');me.from_pydata(Vb,[],Fb);o=bpy.data.objects.new('b',me);sc.collection.objects.link(o)
    o.modifiers.new('c','COLLISION');o.collision.thickness_outer=.008;o.collision.cloth_friction=28
    w,l=taille;nx,ny=max(8,round(w/.022)),max(8,round(l/.022));N=nx+1
    ca,sa=math.cos(centre[2]),math.sin(centre[2]);vs=[]
    for j in range(ny+1):
        for i in range(N): a_,b_=-w/2+w*i/nx+.004*math.sin(j*.4),-l/2+l*j/ny+.004*math.sin(i*.7);vs.append(f((centre[0]+a_*ca-b_*sa,centre[1]+a_*sa+b_*ca,h0+.006*math.sin(i*.9+j*.23)+.005*math.sin(j*.61))))
    fs=[(j*N+i,j*N+i+1,j*N+N+i+1,j*N+N+i) for j in range(ny) for i in range(nx)]
    me=bpy.data.meshes.new('t');me.from_pydata(vs,[],fs);t_=bpy.data.objects.new('t',me);sc.collection.objects.link(t_)
    k=t_.modifiers.new('k','CLOTH');s=k.settings;s.quality=8;s.mass=.32;s.tension_stiffness=s.compression_stiffness=14;s.shear_stiffness=5;s.bending_stiffness=.35;s.air_damping=2.5
    k.collision_settings.distance_min=.008;k.collision_settings.collision_quality=3;k.collision_settings.use_self_collision=False
    sc.frame_start=1;sc.frame_end=k.point_cache.frame_end=images
    for i in range(1,images+1): sc.frame_set(i)
    e=t_.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();G=np.empty(len(e.vertices)*3);e.vertices.foreach_get('co',G);G=G.reshape(ny+1,N,3)
    nm=np.cross(np.gradient(G,axis=1),np.gradient(G,axis=0));nm/=np.maximum(np.linalg.norm(nm,axis=2,keepdims=True),1e-9);H=(G+nm*.007).reshape(-1,3);G=G.reshape(-1,3);M=len(G)
    tour=[i for i in range(nx)]+[j*N+nx for j in range(ny)]+[ny*N+i for i in range(nx,0,-1)]+[j*N for j in range(ny,0,-1)]
    p=lambda q:((q%M)%N/nx*w/MAT[m]['scale'],(q%M)//N/ny*l/MAT[m]['scale'])
    V2=np.r_[H,G];F=[tuple(g) for g in fs]+[tuple(M+q for q in g[::-1]) for g in fs]+[(tour[i],tour[i-1],M+tour[i-1],M+tour[i]) for i in range(len(tour))]
    add(zone,m,V2,F,[p(q) for g in F for q in g],ang=70)
    # franges aux deux bouts : brins plats, dans le prolongement du tissu, un peu tombants
    vf,ff=[],[]
    for j,sg in((0,-1),(ny,1)):
        for i in range(2*nx):
            u=i/2;a_,b_=int(u),min(int(u)+1,nx);t0=u-a_;P=G[j*N+a_]*(1-t0)+G[j*N+b_]*t0;Q=G[(j-2*sg)*N+a_]*(1-t0)+G[(j-2*sg)*N+b_]*t0
            d=P-Q;d/=max(np.linalg.norm(d),1e-9);c=np.array(G[j*N+b_]-G[j*N+a_] if b_>a_ else G[j*N+a_]-G[j*N+a_-1]);c/=max(np.linalg.norm(c),1e-9);n0=len(vf)
            for z_,(av,ba) in enumerate(((0,0),(.022,.002),(.044,.012))): 
                for x_ in(-.0022,.0022): vf.append(tuple(P+d*av+np.array((0,0,.0035-ba))+c*(x_+.004*math.sin(i*2.3)*z_)))
            ff+=[(n0,n0+1,n0+3,n0+2),(n0+2,n0+3,n0+5,n0+4)]
    vf=np.array(vf);n1=len(vf);add(zone,m,np.r_[vf,vf-(0,0,.0012)],ff+[tuple(n1+q for q in g[::-1]) for g in ff],ang=70)
    for q in [q for q in bpy.data.objects if q not in keep]: bpy.data.objects.remove(q)
    sc.frame_set(1)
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
        gonfle(zone,m,'assise',f((c,-d/2+pr/2-.004,h-.062)),(w+.004,pr+.012,.185),rz,mou=.62,ganse=m)
        gonfle(zone,m,'dossier',f((c,d/2-dos-.085,h+.215)),(w-.012,.46,.215),rz,rx=pi/2-.17,mou=.72,ganse=m)
        if coin: gonfle(zone,m,'dossier',f((sg*(L/2-dos-.085),-d/2+pr/2-.115,h+.205)),(pr-.24,.44,.20),rz-sg*pi/2,rx=pi/2-.17,mou=.72,ganse=m)
        u+=w
    for sx in(-1,1):
        for sy in(-1,1): sweep(zone,'chene',[f((sx*(L/2-.10),sy*(d/2-.09),.115)),f((sx*(L/2-.085),sy*(d/2-.075),0))],[.021,.013],12)
    for mt,cx,l,rot in cush: gonfle(zone,mt,'coussin',f((cx,d/2-dos-.235-.02*abs(rot),h+.030+l*.46)),(l,l,.165),rz+rot,rx=pi/2-.36,mou=.74,ganse=mt if mt!='teddy' else None)
    if plaid: jete(zone,plaid[0],deb,f,rz,plaid[1],plaid[2],1.0)
DUV={}
def drape(size,h,over):
    """couette : drapé calculé par simulation de tissu, puis lissé. Le dessous se limite à la bande visible des bords."""
    key=(size,h,over)
    if key in DUV: return DUV[key]
    w,l=size;sc=bpy.context.scene;keep=list(bpy.data.objects)
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,h/2));c=bpy.context.object;c.scale=(w-.06,l-.02,h);c.modifiers.new('b','BEVEL').width=.05;c.modifiers['b'].segments=4;c.modifiers.new('c','COLLISION');c.collision.thickness_outer=.012
    n=72;nn=n+1;me=bpy.data.meshes.new('d');W_=w+2*over;L_=l*.74;vs=[];fs=[]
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
    m=o.modifiers.new('cl','CLOTH');s=m.settings;s.quality=6;s.mass=.35;s.tension_stiffness=12;s.bending_stiffness=2;s.air_damping=2;s.shrink_min=-.03;m.collision_settings.use_self_collision=False;m.collision_settings.distance_min=.012
    sc.frame_start=1;sc.frame_end=70;m.point_cache.frame_end=70
    vg=o.vertex_groups.new(name='p');vg.add([n*nn+i for i in range(int(n*.25),int(n*.75))],1,'REPLACE');s.vertex_group_mass='p'
    for f in range(1,71): sc.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get();e=o.evaluated_get(dg).to_mesh();G=np.array([v.co for v in e.vertices]).reshape(nn,nn,3)
    for _ in range(2): # peu lissée : une couette garnie garde ses grands plis, pas ceux d'un drap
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
def bed(zone,x,y,z,rz,w=1.4,l=2.0,duvet='linblanc',plaid='',head=True,low=.0):
    """tête vers +y local ; plaid = matière d'un jeté au pied du lit"""
    deb=len(dense.get(cur[0] or zone,[]));f=lambda c:tuple(xf([c],(x,y,z),rz)[0]);b=.30-low
    soft(zone,'chenefonce',f((0,0,b-.09)),(w+.06,l+.04,.10),.012,0,6,rz)
    soft(zone,'joint',f((0,0,(b-.14)/2)),(w-.2,l-.2,max(.02,b-.14)),.01,0,4,rz)
    soft(zone,'linblanc',f((0,0,b+.07)),(w,l,.22),.05,.0,12,rz)
    P,F,uv=drape((w,l),.18,.19 if low==0 else .14);add(zone,duvet,xf(P,f((0,0,b)),rz),F,uv)
    if plaid: jete(zone,plaid,deb,f,rz,(.60,w+.42),(0,-l/2+.52,pi/2+.03),b+.31)
    npl=2 if w>1.2 else 1
    for k in range(npl):
        px=(k-.5)*w*.48 if npl==2 else 0
        gonfle(zone,'linblanc','oreiller',f((px,l/2-.27,b+.285)),(.64,.50,.19),rz+.03*(k-.5),rx=.40,mou=.9)
        gonfle(zone,duvet if duvet!='linblanc' else 'linvert','coussin',f((px*.92,l/2-.50,b+.335)),(.48,.42,.17),rz-.05*(k-.5),rx=.82)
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
