import bpy,bmesh,math,random,json,os
import numpy as np
from mathutils import Vector as V,Matrix
from mathutils.geometry import tessellate_polygon,delaunay_2d_cdt
from objets import *
RACINE=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D=RACINE+'/assets/'
random.seed(4)
FIN=os.environ.get('MAISON_FIN')=='1' # images calculées : mêmes formes que l'application, plus finement découpées
fin=lambda n,haut=72: min(max(n,haut),n*2) if FIN else n
def srgb(h):
    c=[int(h[i:i+2],16)/255 for i in(1,3,5)]
    return tuple(x/12.92 if x<=.04045 else((x+.055)/1.055)**2.4 for x in c)
# matière : tex, scale (m par tuile), couleur (sRGB) multipliée ou teinte, rugosité, metal, kind
MAT={};LAMES={} # LAMES : image faite de pièces entières (assets/textures/genere_bois.py) et leur place : lames d'un sol (appareille), feuilles d'un placage (placage)
def mat(n,tex=None,scale=1,col='#ffffff',rough=.6,metal=0,kind='',tint=False,nor=None,ns=1,grain=None,emit=0,gain=1):
    MAT[n]=dict(tex=tex,scale=scale,col=srgb(col),rough=rough,metal=metal,kind=kind,tint=tint,nor=nor or tex,ns=ns,grain=grain,emit=emit,gain=gain)
    f=f'{D}textures/{tex}/lames.json'
    if os.path.exists(f): LAMES[n]=json.load(open(f,encoding='utf-8'))
mat('mur',nor='painted_plaster_wall',scale=1.6,col='#eeebe5',rough=.92,ns=.13)
mat('plafond',col='#f3f2ef',rough=.95)
mat('teinte',nor='painted_plaster_wall',scale=1.6,col='#6f7b70',rough=.92,ns=.13)
mat('parquet','projet_parquet',3.2,rough=.42,grain='u',gain=1.15,ns=.8)  # lames de 20 cm posées une à une (appareille) ; bois dessinés par assets/textures/genere_bois.py
mat('lambris','projet_lambris',3.0,col='#fff3e4',rough=.6,grain='u',gain=1.55,ns=.8)  # lames d'épicéa de 11,5 cm posées une à une (appareille)
mat('panne','projet_panne',2.9,col='#fff3e4',rough=.72,grain='u',gain=1.4,ns=.5)  # résineux massif des pannes et des baguettes des combles : une rangée de l'image par face (fil(), niveau_combles.py), dessinée par assets/textures/genere_poutres.py
mat('chene','projet_chene',2.4,rough=.5,grain='v',ns=.6)  # placage de fil, feuilles de 13 à 17 cm (genere_bois.py) ; chaque pièce y prend son propre morceau
mat('chenefonce','projet_chene',2.4,col='#8a6a50',rough=.5,grain='v',ns=.6)
mat('pierre','projet_pierre',4.8,rough=.9,ns=1.2); mat('moellon','projet_moellon',5.95,rough=.9,ns=1.2)  # murs dessinés pierre par pierre (assets/textures/genere_moellons.py) : le premier se raccorde, 4,80 m de côté ; le second est un mur entier, celui du salon du 2e, posé une seule fois
mat('quartzite','projet_quartzite',3.0,rough=.24,ns=.5); mat('calcaire','projet_calcaire',2.4,rough=.46,ns=.8)  # plaque veinée des crédences ; grandes dalles des pièces d'eau (assets/textures/genere_pierres.py)
mat('granit','granite_tile_03',1.8,col='#f4f1ee',rough=.45,gain=1.9)
mat('plan','slate_floor_02',2,tint=True,col='#4a4a4a',rough=.35,nor='plastered_stone_wall',ns=.15)
mat('beton','projet_beton',4.0,col='#ebe3d9',rough=.7,ns=.6)
mat('betonmur','concrete_wall_008',2.4,tint=True,col='#b6b3ac',rough=.9)  # béton brut clair : le motif de la photo, sans sa teinte jaune
mat('facade',nor='painted_plaster_wall',scale=1.3,col='#e9e6df',rough=.95,ns=.8)
mat('ocre',nor='painted_plaster_wall',scale=1.3,col='#d9c39a',rough=.95,ns=.8)
mat('tole',col='#cbc4a6',rough=.7); mat('toleext',col='#817d71',rough=.78)  # plaques ondulées de l'appentis, dedans et dehors. Dehors, mesuré sur la photographie aérienne (IGN) : 1,3 à 1,45 fois la clarté de la cour, 1,6 à 1,8 fois celle de la chaussée, un peu jaune
mat('neige',nor='painted_plaster_wall',scale=2.2,col='#f4f6f8',rough=.9)
mat('laque',col='#dedbd2',rough=.38)
mat('laquev',col='#59675c',rough=.4)
mat('blanc',col='#f1f0ed',rough=.25)
mat('ceram',col='#f4f3f0',rough=.08)
mat('noir',col='#1b1b1c',rough=.42)  # métal peint : c'est la peinture qu'on voit
mat('fonte',col='#1a1a1b',rough=.55)
mat('verrenoir',col='#08090a',rough=.06)
mat('chrome',col='#d9dadb',rough=.12,metal=1)
mat('laiton',col='#cdab74',rough=.26,metal=1)
mat('joint',col='#2a2826',rough=.9)
mat('lin','rough_linen',.28,tint=True,col='#cfc6b8',rough=.95)
mat('linblanc','rough_linen',.28,tint=True,col='#ebe7df',rough=.95)
mat('linvert','rough_linen',.28,tint=True,col='#66756a',rough=.95)
mat('linocre','rough_linen',.28,tint=True,col='#96694c',rough=.95)
mat('toilebleue','rough_linen',.18,tint=True,col='#3f5670',rough=.95)
mat('voile','rough_linen',.35,tint=True,col='#f3f0ea',rough=.95,kind='voile')
mat('sofa','poly_wool_herringbone',.35,tint=True,col='#b3a894',rough=.95)
mat('sofa2','poly_wool_herringbone',.35,tint=True,col='#77756f',rough=.95)
mat('teddy','curly_teddy_natural',.45,tint=True,col='#d9cfbd',rough=1,ns=1.3)
mat('eponge','curly_teddy_natural',.11,tint=True,col='#e6e1d8',rough=1,ns=.9)  # serviettes : les boucles du teddy, quatre fois plus fines ; aucune image de plus
mat('tartan','wool_boucle',.36,rough=1); mat('coco',col='#6a5138',rough=1)
mat('bardage','weathered_brown_planks',2.2,col='#ffd2a8',rough=.8,grain='u',gain=1.5)
mat('volet','weathered_brown_planks',1.6,col='#d8a883',rough=.7,grain='u')
mat('bois_ext','oak_veneer_01',1.8,col='#7f6047',rough=.6,grain='v')
mat('bac',col='#8d9194',rough=.45,metal=.3)
mat('cap',col='#34312e',rough=1)
mat('ecorce','rock_wall_10',.5,col='#c9a98a',rough=1)
mat('verre',kind='glass',col='#ffffff',rough=.03)
mat('miroir',kind='mirror',col='#ffffff',rough=.0,metal=1)
mat('lampe',col='#ffd9a6',emit=4,rough=1)  # verre d'ampoule, bandeau, tube allumé : clarté d'une vraie lampe, 11 000 candelas au m² à l'échelle du ciel ; elle n'éclaire rien, voir lumineux() dans scene.py
mat('opale',col='#ffe2b8',emit=.24,rough=.3)  # globe de verre opale allumé : retenu, pour garder son dessin à l'exposition des combles ; plus sombre et plus chaud vers le bord (matieres.py, app.js)
mat('toile','rough_linen',.24,tint=True,col='#f1e8d9',rough=.95,kind='voile')  # abat-jour : lin tendu que l'ampoule éclaire au travers, sans lumière propre
mat('feu',col='#ff7a22',emit=5,rough=1)
mat('ecran',col='#0b0c0e',rough=.12)
for i in range(1,6): mat(f'art{i}',tex=f'art{i}',rough=.8,nor='none')  # tirages encadrés : 1 à 3, genere_objets.py ; 4 et 5, genere_tirages.py
mat('reliures','projet_reliures',1.0,rough=.62,nor='none'); mat('pages',col='#e6dfcf',rough=.95); mat('couverture','projet_couverture',1.0,rough=.35,nor='none'); mat('cafe',col='#2a1509',rough=.08); mat('berbere','projet_berbere',.90,rough=1,ns=1.3); mat('osier','projet_osier',.20,rough=.75,ns=1.2); mat('skis','projet_skis',1.0,rough=.22,nor='none')  # textures dessinées par assets/textures/genere_objets.py
mat('bleu',col='#2f4a63',rough=.4); mat('rouge',col='#a53a2c',rough=.35)
# matières ajoutées en 2026-12 : équipements, local à skis, garages, abords
mat('inox',col='#b4b7ba',rough=.32,metal=1); mat('jaune',col='#d9a441',rough=.4); mat('vert',col='#3f6b52',rough=.4)
mat('vertmachine',col='#4c7657',rough=.42); mat('acier',col='#86888b',rough=.38,metal=1)  # machine-outil : tôles peintes, table et glissières
mat('resine','projet_beton',4.0,tint=True,col='#93938f',rough=.5,ns=.4)
mat('caoutchouc',col='#161617',rough=.95); mat('isolant',col='#26282a',rough=.9); mat('manchon',col='#85898b',rough=.88); mat('cuivre',col='#b87448',rough=.35,metal=1)
mat('auto1',col='#6f787d',rough=.16,metal=.45); mat('auto2',col='#2c3d48',rough=.14,metal=.3); mat('auto3',col='#e2e2de',rough=.13)
mat('laquenoire',col='#0b0c0d',rough=.12); mat('noirmat',col='#1d1e1f',rough=.72); mat('vitreauto',col='#0d1112',rough=.03); mat('jante',col='#a3a6a9',rough=.3,metal=.9)
mat('optique',col='#c9d0d4',rough=.06,metal=.55); mat('feuauto',col='#5e0b0e',rough=.08); mat('miroirauto',col='#c8ccce',rough=.03,metal=1)
mat('asphalte','projet_enrobe',1.5,rough=.95,ns=.7); mat('trottoir','projet_beton',4.0,col='#e3e2de',rough=.95,ns=.8)
mat('herbe','projet_herbe',1.6,col='#d3d5d3',rough=1,ns=.9); mat('terre','projet_terre',1.2,rough=1,ns=.9)  # textures dessinées par assets/textures/genere_sols.py
mat('voisin',nor='painted_plaster_wall',scale=1.6,col='#dccfba',rough=.95,ns=.5)
mat('ledvert',col='#7dff9a',emit=.5,rough=1); mat('signal',col='#ffcf6a',emit=.4,rough=1)
mat('coque',nor='painted_plaster_wall',scale=.4,col='#3b3e41',rough=.9,ns=.45)  # mousse grise des groupes hydrauliques
# atelier et garage : images dessinées par assets/textures/genere_atelier.py ; peintures de machine, gomme et housse ont leur recette dans matieres.py
mat('chenebout','projet_boisdebout',.30,rough=.75,nor='none'); mat('etiquettes','projet_etiquettes',1.0,rough=.5,nor='none'); mat('tapis','projet_tapis',.28,rough=.95)
mat('vitreclaire',col='#dbe3df',rough=.03); mat('grismachine',col='#65727a',rough=.42); mat('gristole',col='#b9bcb8',rough=.42); mat('bleumachine',col='#2f4a63',rough=.42); mat('housse','rough_linen',.12,tint=True,col='#999ea2',rough=.8)

PH={} # matières de modèles importés
ZH={'G':0,'A':2.5,'B':5.26,'C':7.6,'X':0,'N':0}
patches=Suivi() # zone,mat,pts2d/tris...
dense={}   # (zone|dyn)-> list of (mat, verts Nx3, faces, uv per corner, smooth)
dyns={}
solids=Suivi();floors=Suivi();lights=Suivi();specials=Suivi();labels=[]
dense_ob={}  # parallèle à dense : objet de chaque morceau
cur=[None]
class dyn:
    """partie mobile : pivot vertical, angle ouvert, état initial ; paire = vantail qui s'ouvre en même temps ; glisse = déplacement (dx,dy) d'une porte coulissante ;
    dedans = objet que la porte cache quand elle est fermée : sa lumière se calcule porte ouverte (bake_local.py)"""
    def __init__(s,id,zone,pivot,ang,open0,paire=None,glisse=None,dedans=None): s.id=id;dyns[id]=dict(zone=zone,pivot=pivot,ang=ang,open=open0,paire=paire,glisse=glisse)|(dict(dedans=dedans) if dedans else {})
    def __enter__(s): cur[0]=s.id
    def __exit__(s,*a): cur[0]=None
def solid(z,x0,y0,x1,y1,h0=0,h1=2.4): 
    b=ZH[z]; solids.append([round(v,3) for v in(min(x0,x1),min(y0,y1),max(x0,x1),max(y0,y1),b+h0,b+h1)])
@gen
def light(kind,p,size,power,col=(1,.78,.54),**k): # teinte : ampoule de 2 900 K vue par un appareil réglé vers 3 500 K, la même pour toute la maison ; vers=(x,y,z) : direction, sinon vers le bas ; ampoule : sphère posée autour d'un verre dessiné
    lights.append(dict(kind=kind,p=p,size=size,power=power,col=col,**k))

def placage(m,ou,l,d=0):
    """tirage ou, décalé pour qu'une pièce étroite (largeur l, mesurée depuis d) tienne dans une seule feuille de placage : pas de raccord au milieu d'un montant"""
    S=MAT[m]['scale'];a,e=next(((a,e) for a,e in LAMES.get(m,{}).get('feuilles',()) if ou*S<=a+e),(0,0))
    return ou if l>e-.004 else (a+.002+(ou*S-a)/e*(e-l-.004)+d)/S
def appareille(m,loops,rot):
    """pose une face lame par lame, comme le parqueteur : premier et dernier rang coupés à la même largeur, première lame de chaque rang coupée au hasard, aboutages à 30 cm au
    moins de ceux du rang voisin, aucune lame à côté de sa pareille. Chaque lame a ses propres sommets, donc sa place dans l'image et sa nuance (matieres.py) ; là où deux lames
    finissent, leurs voisines reçoivent un sommet : la face reste d'un seul tenant, sans fente à l'écran, et sa lumière dans un seul morceau de carte, sans trait aux joints
    (lumiere.py réunit les triangles par leurs sommets). Renvoie sommets, triangles, coordonnées de texture"""
    from shapely import LineString,Point,Polygon,box as cadre
    S,e,L=MAT[m]['scale'],LAMES[m]['rang'],LAMES[m]['lames'];q=(lambda p:(p[1],p[0])) if rot else (lambda p:(p[0],p[1])) # q : le long des lames, puis en travers
    F=Polygon([q(p) for p in loops[0]],[[q(p) for p in h] for h in loops[1:]]);x0,y0,x1,y1=F.bounds;r=random.Random(f'{tag()} {m} {[round(v,2) for v in F.bounds]}') # la pose ne dépend que de l'objet et de sa place
    b=(y1-y0)%e;b=e if min(b,e-b)<.004 else b/2 if b>.6*e else (b+e)/2;avant=[[],[]];posees=[];use=[0]*len(L);co=[];T=[];uv=[]
    for k in range(math.ceil((y1-y0-b)/e-1e-6)+1):
        y=y0+b+(k-1)*e;c=min(max(y+e/2,y0+.001),y1-.001);I=F.intersection(LineString([(x0-1,c),(x1+1,c)]));I=[(g.bounds[0],g.bounds[2]) for g in getattr(I,'geoms',[I]) if g.length>.002];mieux=None
        pres=[q for q in posees if k-q[2]<7];coupe=lambda x: any(p-.02<x<p_+.02 for p,p_ in I)
        def cher(i,a,z): # prix de la lame i posée de a à z : bout trop près de ceux d'à côté, chute trop courte contre un mur, même lame dans les parages, lame trop servie
            c=.15*use[i]+sum(6 for p,p_ in I if .004<min(z,p_)-max(a,p)<.28)+sum(3 for j,u,_ in pres if i==j and abs((a+z)/2-u)<2.6)
            return c+(sum(9 for v in avant[-1] if abs(z-v)<.30)+sum(1.5 for v in avant[-2] if abs(z-v)<.12) if z<x1 and coupe(z) else 0)
        for n in range(120):
            i=r.randrange(len(L));x=x0-r.uniform(0,L[i][2]-.35);X=[];cout=0
            while x<x1-.002:
                if X: i=min(r.sample(range(len(L)),12),key=lambda i:cher(i,x,x+L[i][2])+9*any(i==j[0] for j in X))
                z=x+L[i][2];cout+=cher(i,x,z);X.append((i,x,z,r.random()<.5,r.random()<.5));x=z
            if mieux is None or cout<mieux[0]: mieux=cout,X
            if n>11 and mieux[0]<.15*sum(use[q[0]] for q in mieux[1])+3: break # rien à redire
        avant.append([a for _,a,*_ in mieux[1][1:]])
        for i,a,z,fu,fv in mieux[1]: use[i]+=1;posees.append((i,(a+z)/2,k));co.append((i,a,y,z,fu,fv,cadre(a,y,z,y+e).intersection(F)))
    lames=[(i,a,y,z,fu,fv,[[(round(u,6),round(v,6)) for u,v in h.coords[:-1]] for h in (g.exterior,*g.interiors)]) for i,a,y,z,fu,fv,G in co for g in getattr(G,'geoms',[G]) if g.geom_type=='Polygon' and g.area>1e-8]
    N=np.array(sorted({p for *_,R in lames for h in R for p in h}));co=[]
    for i,a,y,z,fu,fv,R in lames:
        P=[];E=[]
        for h in R:
            n=len(P);h=[p for p,s in zip(h,h[1:]+h[:1]) if p!=s]
            for p,s in zip(h,h[1:]+h[:1]): # sommets des voisines posés sur cette arête
                d=np.subtract(s,p);l2=d@d;t=(N-p)@d/l2;P.append(p);P+=[tuple(N[j]) for j in sorted(np.flatnonzero((t>1e-6)&(t<1-1e-6)&(np.abs((N-p)@(-d[1],d[0]))<1e-6*l2**.5)),key=lambda j:t[j])]
            E+=[(n+j,n+(j+1)%(len(P)-n)) for j in range(len(P)-n)]
        o=P[0];_,_,f,ov,*_=delaunay_2d_cdt([V((u-o[0],v-o[1])) for u,v in P],E,[],0,1e-7);n=len(co);aire=0;s0,l0=L[i][1:];G=Polygon(R[0],R[1:])
        for t in f:
            t=[ov[j][0] for j in t];A,B,C=(P[j] for j in t)
            if not G.contains(Point((A[0]+B[0]+C[0])/3,(A[1]+B[1]+C[1])/3)): continue
            A,B,C=q(A),q(B),q(C);cr=(B[0]-A[0])*(C[1]-A[1])-(B[1]-A[1])*(C[0]-A[0]);aire+=abs(cr)/2
            if abs(cr)>1e-10: T.append(tuple(n+j for j in (t if cr>0 else t[::-1])))
        assert abs(aire-G.area)<1e-6,(m,'lame mal découpée',P)
        co+=[q(p) for p in P];uv+=[((s0+(a+l0-u if fu else u-a))/S,(L[i][0]*e+(y+e-v if fv else v-y))/S) for u,v in P]
    return co,T,uv
def assise(o,U,s):
    """départ du dessin d'un mur de pierre : il suit la place réelle du mur, et chaque orientation commence ailleurs, pour que deux murs d'un même angle ne montrent pas les mêmes pierres"""
    y=abs(U.y)>.5;return (o.dot(U)+((2.3 if U.y<0 else 3.1) if y else 0 if U.x<0 else 1.1))/s%1,(o.z+2.4*y)/s%1
def poly(zone,m,o,U,Vv,pts,holes=(),rot=None,fit=False,lm=1,grp='',off=None):
    """face plane : pts 2D dans la base (U,V) unitaires, normale U x V"""
    U=V(U).normalized();Vv=V(Vv).normalized();o=V(o)
    loops=[pts]+[h for h in holes]
    co=[p for l in loops for p in l]
    tris=tessellate_polygon([[V((p[0],p[1],0)) for p in l] for l in loops])
    T=[]
    for t in tris:
        a,b,c=[co[i] for i in t]
        cr=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(cr)<1e-9: continue
        T.append(t if cr>0 else (t[0],t[2],t[1]))
    us=[p[0] for p in co];vs=[p[1] for p in co]
    w=max(us)-min(us);h=max(vs)-min(vs)
    M=MAT[m];g=M['grain']
    if rot is None: rot= g=='v' and (w*.7>h if 'feuilles' in LAMES.get(m,{}) and abs(Vv.z)>.7 and h>.3 else w>h) or g=='u' and h>w # un panneau plaqué garde le fil vertical, même un peu plus large que haut
    s=M['scale']; ou,ov=off if off else (random.random(),random.random()) if M['tex'] in('oak_veneer_01','projet_chene') else (0,0)
    if not off: ou=placage(m,ou,h if rot else w,-min(vs if rot else us))
    fit=fit or m=='moellon'
    if m=='pierre': ou,ov=assise(o,U,s)
    uv=[]
    for p in co:
        if fit: uv.append(((p[0]-min(us))/w,(p[1]-min(vs))/h))
        else:
            a,b=(p[1],p[0]) if rot else (p[0],p[1])
            uv.append((a/s+ou,b/s+ov))
    if 'lames' in LAMES.get(m,{}) and not fit and not cur[0]: # w, h et l'origine restent ceux de la face entière : sa place dans la carte de lumière ne bouge pas
        try: co,T,uv=appareille(m,loops,rot)
        except Exception as x: print('ATTENTION, pose lame par lame impossible, image posée en continu :',tag(),m,repr(x)[:200],flush=True) # l'image se raccorde aussi toute seule
    if cur[0]:  # dans un vantail : la face doit suivre le mouvement, elle rejoint donc sa géométrie mobile
        add(zone,m,[tuple(o+U*p[0]+Vv*p[1]) for p in co],T,[uv[i] for q in T for i in q],False);return
    patches.append(dict(zone=zone,mat=m,P=[tuple(o+U*p[0]+Vv*p[1]) for p in co],T=T,uv=uv,
        l=[(p[0]-min(us),p[1]-min(vs)) for p in co],w=w,h=h,lm=lm,grp=grp))
def rect(zone,m,o,U,Vv,w,h,holes=(),**k):
    # trous touchant le bord : découpe en grille ; sinon polygone à trous
    H=[(max(0,a),max(0,b),min(w,c),min(h,d)) for a,b,c,d in holes]
    H=[q for q in H if q[2]-q[0]>1e-4 and q[3]-q[1]>1e-4]
    if any(a<=1e-6 or b<=1e-6 or c>=w-1e-6 or d>=h-1e-6 for a,b,c,d in H):
        # contour : seuls trous portes (bas) gérés par encoche
        pts=[(0,0)];bot=sorted([q for q in H if q[1]<=1e-6])
        for a,b,c,d in bot: pts+= [(a,0),(a,d),(c,d),(c,0)]
        pts+=[(w,0),(w,h),(0,h)]
        q=[]
        for p in pts:
            if not q or (abs(p[0]-q[-1][0])+abs(p[1]-q[-1][1]))>1e-6:q.append(p)
        inn=[[(a,b),(c,b),(c,d),(a,d)] for a,b,c,d in H if b>1e-6]
        poly(zone,m,o,U,Vv,q,inn,**k)
    else: poly(zone,m,o,U,Vv,[(0,0),(w,0),(w,h),(0,h)],[[(a,b),(c,b),(c,d),(a,d)] for a,b,c,d in H],**k)
def box(zone,m,a,b,skip='',lm=.7,rot=None,grp='',col=False,suite=False):
    """suite : façade d'un meuble ; le placage se suit d'une façade à l'autre du même objet, comme débité dans un seul panneau"""
    x0,y0,z0=[min(p,q) for p,q in zip(a,b)];x1,y1,z1=[max(p,q) for p,q in zip(a,b)]
    X,Y,Z=x1-x0,y1-y0,z1-z0;k=dict(lm=lm,grp=grp)
    M=MAT[m];L=max(X,Y,Z);g=M['grain'];pl='feuilles' in LAMES.get(m,{})
    def R(ax,w,h): # aligne le fil sur la plus grande dimension de la boîte
        if not g: return False
        lon='Z' if pl and Z>max(.3,.7*L) and min(X,Y)<.04 else 'X' if L==X else 'Y' if L==Y else 'Z' # panneau plaqué presque carré : fil vertical, comme ses voisins
        if lon not in ax: return None
        return (ax[0]==lon)==(g=='v')
    for f,o,U,W,w,h,ax in(('S',(x0,y0,z0),(1,0,0),(0,0,1),X,Z,'XZ'),('N',(x1,y1,z0),(-1,0,0),(0,0,1),X,Z,'XZ'),
        ('W',(x0,y1,z0),(0,-1,0),(0,0,1),Y,Z,'YZ'),('E',(x1,y0,z0),(0,1,0),(0,0,1),Y,Z,'YZ'),
        ('T',(x0,y0,z1),(1,0,0),(0,1,0),X,Y,'XY'),('B',(x0,y1,z0),(1,0,0),(0,-1,0),X,Y,'XY')):
        if f in skip or w<1e-5 or h<1e-5: continue
        t=R(ax,w,h)
        if suite and pl and f=='S' and t is not None:
            random.random();random.random();c=random.Random(tag());c=c.random(),c.random();q=M['scale'];rect(zone,m,o,U,W,w,h,rot=t,off=(c[0]+(z0 if t else x0)/q,c[1]+(x0 if t else z0)/q),**k)
        else: rect(zone,m,o,U,W,w,h,rot=t,**k)
    if col: solids.append([x0,y0,x1,y1,z0,z1])
@gen
def wall(zone,x0,y0,x1,y1,z0,z1,op=(),neg='mur',pos='mur',ends='mur',jamb='mur',lm=1,cap=True,grpn='',grpp='',coll=True):
    """mur ; op=(a0,a1,z0,z1) le long du grand axe, altitudes absolues. neg = face côté S/W, pos = N/E (matière, ou liste [(a0,a1,mat)]) ; ends = matière des abouts, ou (début,fin)"""
    alongx=(x1-x0)>(y1-y0); a0,a1=(x0,x1) if alongx else(y0,y1)
    def face(mm,side,grp):
        if mm is None: return
        L=mm if isinstance(mm,list) else [(a0,a1,mm)]
        for s0,s1,m in L:
            hs=[(p-s0,r-z0,q-s0,t-z0) for p,q,r,t in op]
            if side=='n':
                if alongx: rect(zone,m,(s0,y0,z0),(1,0,0),(0,0,1),s1-s0,z1-z0,hs,lm=lm,grp=grp,off=(0 if m=='calcaire' and s1-s0<1.2 else s0/MAT[m]['scale'],0) )
                else: rect(zone,m,(x0,s1,z0),(0,-1,0),(0,0,1),s1-s0,z1-z0,[(s1-s0-c,b,s1-s0-a,d) for a,b,c,d in hs],lm=lm,grp=grp)
            else:
                if alongx: rect(zone,m,(s1,y1,z0),(-1,0,0),(0,0,1),s1-s0,z1-z0,[(s1-s0-c,b,s1-s0-a,d) for a,b,c,d in hs],lm=lm,grp=grp)
                else: rect(zone,m,(x1,s0,z0),(0,1,0),(0,0,1),s1-s0,z1-z0,hs,lm=lm,grp=grp)
    face(neg,'n',grpn);face(pos,'p',grpp)
    T=(y1-y0) if alongx else (x1-x0)
    def P(a,t,z): return (a,y0+t,z) if alongx else (x0+t,a,z)
    A=(1,0,0) if alongx else(0,1,0);TT=(0,1,0) if alongx else(1,0,0);Zz=(0,0,1);n=lambda v:tuple(-c for c in v)
    for p,q,r,t in op:
        if jamb is None: break
        fl=alongx
        # joue gauche (regarde +A), droite, dessous linteau, appui
        rect(zone,jamb,P(p,0 if fl else T,r),TT if fl else n(TT),Zz,T,t-r,lm=lm)
        rect(zone,jamb,P(q,T if fl else 0,r),n(TT) if fl else TT,Zz,T,t-r,lm=lm)
        rect(zone,jamb,P(p,T if fl else 0,t),A,n(TT) if fl else TT,q-p,T,lm=lm)
        if r>z0+.03: rect(zone,jamb,P(p,0 if fl else T,r),A,TT if fl else n(TT),q-p,T,lm=lm)
    e0,e1=ends if isinstance(ends,tuple) else (ends,ends);fl=alongx
    if e0: rect(zone,e0,P(a0,T if fl else 0,z0),n(TT) if fl else TT,Zz,T,z1-z0,lm=lm)
    if e1: rect(zone,e1,P(a1,0 if fl else T,z0),TT if fl else n(TT),Zz,T,z1-z0,lm=lm)
    e=.003 # les coupes débordent de 3 mm : bord à bord, un filet clair passe entre deux murs dans la maquette
    if cap: rect(zone,'cap',P(a0-e,-e if alongx else T+e,z1+.001),A,TT if alongx else n(TT),a1-a0+2*e,T+2*e,lm=.05,grp='cap')
    if coll:
        segs=[a0]+[v for p,q,r,t in sorted(op) if r<z0+.5 for v in(p,q)]+[a1]
        for s,e in zip(segs[::2],segs[1::2]):
            if e-s>.01: solids.append([s,y0,e,y1,z0,z1] if alongx else [x0,s,x1,e,z0,z1])

# ---------- géométrie dense ----------
def add(zone,m,vs,fs,uv=None,smooth=True,ang=42):
    vs=np.asarray(vs,float)
    if uv is None and 'feuilles' in LAMES.get(m,{}): # plateau massif : un seul sens de fil, celui de la longueur ; il court sur les chants et s'arrête net aux bouts, sans s'étirer
        s=MAT[m]['scale'];e=np.ptp(vs,axis=0);L=0 if e[0]>1.05*e[1] else 1
        if e[2]<.5*e[L]: uv=[((vs[i][1-L]+vs[i][2])/s,(vs[i][L]+8*vs[i][2])/s) for f in fs for i in f]
    if uv is None:
        s=MAT[m]['scale'] if m in MAT else 1; uv=[]
        for f in fs:
            p=vs[list(f)];n=np.zeros(3)
            for i in range(len(f)):
                a,b=p[i],p[(i+1)%len(f)];n+=np.cross(a,b)
            k=int(np.argmax(np.abs(n)));ax=[(1,2),(0,2),(0,1)][k]
            uv+= [(q[ax[0]]/s,q[ax[1]]/s) for q in p]
    dense_ob.setdefault(cur[0] or zone,[]).append(tag())
    dense.setdefault(cur[0] or zone,[]).append((m,vs,[tuple(f) for f in fs],uv,smooth,ang))
def xf(vs,loc=(0,0,0),rz=0,rx=0,ry=0,sc=1):
    M=Matrix.Translation(loc)@Matrix.Rotation(rz,4,'Z')@Matrix.Rotation(ry,4,'Y')@Matrix.Rotation(rx,4,'X')
    M=np.array(M);vs=np.asarray(vs,float)*sc
    return vs@M[:3,:3].T+M[:3,3]
def plein(vs,fs):
    """retourne les faces si le volume signé est négatif (maillage fermé attendu)"""
    vs=np.asarray(vs,float);v=0
    for f in fs:
        for i in range(1,len(f)-1): v+=np.dot(vs[f[0]],np.cross(vs[f[i]],vs[f[i+1]]))
    return [tuple(f) for f in fs] if v>0 else [tuple(f[::-1]) for f in fs]
def cubegrid(n):
    vs={};fs=[]
    def vid(p):
        p=tuple(round(q,5) for q in p)
        return vs.setdefault(p,len(vs))
    L=np.linspace(-1,1,n+1)
    for ax in range(3):
        for s in(-1,1):
            for i in range(n):
                for j in range(n):
                    q=[]
                    for a,b in((0,0),(1,0),(1,1),(0,1)):
                        p=[0,0,0];p[ax]=s;p[(ax+1)%3]=L[i+a];p[(ax+2)%3]=L[j+b];q.append(vid(p))
                    fs.append(q if s>0 else q[::-1])
    return np.array(list(vs)),fs
CG={}
TAPIS=[] # tapis posés : (zone, matière, x0, y0, x1, y1, dessus)
def soft(zone,m,c,size,r=.05,bulge=0,n=8,rz=0,rx=0,ry=0,sag=0):
    n=fin(n,28)
    if n not in CG: CG[n]=cubegrid(n)
    p,fs=CG[n];p=p.copy();h=np.array(size)/2
    # répartition : concentre les points vers les bords
    t=np.sign(p)*np.abs(p)**.75
    q=t*h;inner=np.clip(q,-(h-r),h-r);d=q-inner;l=np.linalg.norm(d,axis=1,keepdims=True)
    q=np.where(l>1e-9,inner+d/np.maximum(l,1e-9)*np.minimum(r,np.maximum(np.abs(d).max(1,keepdims=True),0)),q)
    b=(1-p[:,0]**2).clip(0)*(1-p[:,1]**2).clip(0)
    q[:,2]+=np.sign(p[:,2])*bulge*b*(np.abs(p[:,2])>.99) - sag*b*(p[:,2]>0)
    b2=(1-p[:,0]**2).clip(0)*(1-p[:,2]**2).clip(0);q[:,1]+=np.sign(p[:,1])*bulge*.6*b2*(np.abs(p[:,1])>.99)
    add(zone,m,xf(q,c,rz,rx,ry),fs)
def pillow(zone,m,c,w,h,t,rz=0,rx=0,ry=0,n=14):
    L=np.sin(np.linspace(-math.pi/2,math.pi/2,n+1));vs=[];fs=[]
    for s in(1,-1):
        o=len(vs)
        for v in L:
            for u in L:
                e=max(0,(1-abs(u)**2.6)*(1-abs(v)**2.6))**.45
                pin=1-.07*(1-abs(v)**2)*(abs(u)**3); pin2=1-.07*(1-abs(u)**2)*(abs(v)**3)
                vs.append((w/2*u*pin,h/2*v*pin2,s*t/2*e+.004*math.sin(9*u+5*v)*e))
        N=n+1
        for j in range(n):
            for i in range(n):
                f=[o+j*N+i,o+j*N+i+1,o+j*N+N+i+1,o+j*N+N+i];fs.append(f if s>0 else f[::-1])
    add(zone,m,xf(vs,c,rz,rx,ry),fs)
COUSSINS={}
def gonfle(zone,m,forme,c,size,rz=0,rx=0,ry=0,mou=1.,ganse=None,k=None):
    """coussin simulé (textile.py) ramené à la taille voulue (largeur, profondeur, épaisseur).
    mou : 0 = pièce nette, 1 = tout gonflé ; ganse = matière du passepoil ; k = variante, sinon une différente à chaque appel"""
    import textile
    i=COUSSINS[forme]=COUSSINS.get(forme,-1)+1;nb=textile.FORMES[forme][6]
    Q,R,Fc,G=textile.forme(forme,(i if k is None else k)%nb);W_=R*(1-mou)+Q*mou;Fc=np.array(Fc)
    if i//nb%2: W_=W_*(-1,1,1);R=R*(-1,1,1);Fc=Fc[:,::-1]
    e=np.array(size)/np.ptp(W_,axis=0);W_=(W_-(W_.max(0)+W_.min(0))/2)*e;R=R*(size[0]/np.ptp(R[:,0]),size[1]/np.ptp(R[:,1]),e[2])
    # fil du tissu : mis à plat sur la pièce non gonflée, décalé d'un coussin à l'autre
    s=MAT[m]['scale'];P=R[Fc];n=np.abs(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]));a=np.argmax(n,1);ax=np.array([(1,2),(0,2),(0,1)])[a];I=np.arange(len(P))[:,None]
    uv=np.stack([P[I,np.arange(4),ax[:,:1]],P[I,np.arange(4),ax[:,1:]]],2)/s+(i*.37%1,i*.61%1)
    vs=xf(W_,c,rz,rx,ry);add(zone,m,vs,[tuple(int(v) for v in g) for g in Fc],[tuple(p) for p in uv.reshape(-1,2)],ang=75)
    if ganse and FIN: # images seulement : dans l'application, ce tube est plus fin qu'un pixel et cerne chaque coussin d'un trait clair
        for g in G: P=vs[g];sweep(zone,ganse,[tuple(p) for p in P]+[tuple(P[0])],.0034,5,False)
def sweep(zone,m,pts,r,seg=10,close=True):
    """tube le long de pts ; r : rayon, ou un rayon par point. Sur une matière à fil (bois), le fil suit la longueur"""
    pts=[V(p) for p in pts];R=list(r) if hasattr(r,'__len__') else [r]*len(pts);vs=[];fs=[];seg=fin(seg,24);q,s=pts[:1],R[:1]
    for a,b,u,v in zip(pts,pts[1:],R,R[1:]): # tronçon droit : la lumière n'est mesurée qu'aux sommets, et ses bouts sont souvent noyés dans un raccord ; un anneau à 2,5 cm de chacun, puis un tous les 35 cm au plus
        l=(b-a).length
        for t in np.linspace(.025/l,1-.025/l,max(1,math.ceil((l-.05)/.35))+1) if l>.12 else (): q.append(a.lerp(b,float(t)));s.append(u+(v-u)*float(t))
        q.append(b);s.append(v)
    pts,R=q,s
    up=None;rond=close and len(pts)>3 and (pts[0]-pts[-1]).length<1e-5 # anneau : les deux bouts partagent la même section (les coutures des coussins, close=False, gardent leur tracé)
    for i,p in enumerate(pts):
        t=((pts[i]-pts[i-1]).normalized() if i else (pts[-1]-pts[-2]).normalized() if rond else V())+((pts[i+1]-pts[i]).normalized() if i<len(pts)-1 else (pts[1]-pts[0]).normalized() if rond else V())
        t.normalize()
        if up is None:
            a=V((0,0,1)) if abs(t.z)<.9 else V((1,0,0)); up=(a-t*a.dot(t)).normalized()
        else: up=(up-t*up.dot(t)).normalized()
        b=t.cross(up)
        for k in range(seg):
            q=2*math.pi*k/seg;vs.append(tuple(p+(up*math.cos(q)+b*math.sin(q))*R[i]))
    n=len(pts)
    for i in range(n-1):
        for k in range(seg):
            k2=(k+1)%seg;fs.append((i*seg+k,i*seg+k2,(i+1)*seg+k2,(i+1)*seg+k))
    uv=None;g=MAT[m]['grain'] if m in MAT else None
    if g:
        e=MAT[m]['scale'];l=np.r_[0,np.cumsum([(pts[i+1]-pts[i]).length for i in range(n-1)])];h=(vs[0][0]*3.7+vs[0][1]*5.3+vs[0][2])%1;r_=max(R);h=placage(m,h,2*math.pi*r_)
        uv=[((k_/seg*2*math.pi*r_/e+h),l[i_]/e+h*.7) for i in range(n-1) for k in range(seg) for k_,i_ in((k,i),(k+1,i),(k+1,i+1),(k,i+1))]
        if g=='u': uv=[(v_,u_) for u_,v_ in uv]
    if close:
        fs.append(tuple(range(seg))[::-1]);fs.append(tuple((n-1)*seg+k for k in range(seg)))
        if uv: uv+=[(vs[i][0]/e,vs[i][1]/e) for f_ in fs[-2:] for i in f_]
    add(zone,m,vs,fs,uv)
def arc(p,q,c,n=6): # coin arrondi quadratique
    p,q,c=V(p),V(q),V(c);return [tuple((1-t)**2*p+2*t*(1-t)*c+t*t*q) for t in np.linspace(0,1,n)]
def couvercle(vs,fs,anneau,haut):
    """ferme un anneau de sommets par des anneaux concentriques : la lumière, calculée par sommet, y reste régulière"""
    A=np.array([vs[i] for i in anneau]);c=A.mean(0);n=len(anneau);r=np.linalg.norm(A-c,axis=1).max();L=list(anneau)
    for k in ((.78,.5,.2) if r>.13 else (.6,.2) if r>.05 else ()):
        b=len(vs);vs.extend(tuple(p) for p in c+(A-c)*k)
        for i in range(n):
            q=(L[i],L[(i+1)%n],b+(i+1)%n,b+i);fs.append(q if haut else q[::-1])
        L=list(range(b,b+n))
    fs.append(tuple(L) if haut else tuple(L)[::-1])
def lathe(zone,m,prof,c,seg=28,sx=1,sy=1):
    vs=[];fs=[];seg=fin(seg)
    for r,z in prof:
        for k in range(seg):
            q=2*math.pi*k/seg;vs.append((c[0]+r*sx*math.cos(q),c[1]+r*sy*math.sin(q),c[2]+z))
    for i in range(len(prof)-1):
        for k in range(seg):
            k2=(k+1)%seg;fs.append((i*seg+k,i*seg+k2,(i+1)*seg+k2,(i+1)*seg+k))
    if prof[0][0]>1e-4: couvercle(vs,fs,range(seg),False)
    if prof[-1][0]>1e-4: couvercle(vs,fs,[(len(prof)-1)*seg+k for k in range(seg)],True)
    add(zone,m,vs,plein(vs,fs))
def loft(zone,m,secs,seg=32,rz=0,loc=(0,0,0),cap0=True,cap1=True):
    vs=[];fs=[];seg=fin(seg)
    for cx,cy,z,rx,ry,n in secs:
        for k in range(seg):
            q=2*math.pi*k/seg;c,s=math.cos(q),math.sin(q)
            vs.append((cx+rx*math.copysign(abs(c)**(2/n),c),cy+ry*math.copysign(abs(s)**(2/n),s),z))
    for i in range(len(secs)-1):
        for k in range(seg):
            k2=(k+1)%seg;fs.append((i*seg+k,i*seg+k2,(i+1)*seg+k2,(i+1)*seg+k))
    if cap0: couvercle(vs,fs,range(seg),False)
    if cap1: couvercle(vs,fs,[(len(secs)-1)*seg+k for k in range(seg)],True)
    add(zone,m,xf(vs,loc,rz),fs)
def rbox(zone,m,a,b,r=.004,seg=2,rz=None):
    """boîte à arêtes adoucies, subdivisée"""
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1)
    S=[abs(q-p) for p,q in zip(a,b)];C=[(p+q)/2 for p,q in zip(a,b)]
    for v in bm.verts: v.co=V([v.co[i]*S[i] for i in range(3)])
    for ax in range(3):
        k=int(S[ax]/.22)
        if k>0:
            for i in range(1,k+1):
                no=[0,0,0];no[ax]=1;co=[0,0,0];co[ax]=-S[ax]/2+S[ax]*i/(k+1)
                bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=co,plane_no=no)
    r=min(r,min(S)*.45)
    ed=[e for e in bm.edges if len(e.link_faces)==2 and e.calc_face_angle(0)>.5]
    bmesh.ops.bevel(bm,geom=ed,offset=r,segments=fin(seg,3),profile=.5,affect='EDGES')
    bm.verts.index_update();vs=[tuple(v.co) for v in bm.verts];fs=[[v.index for v in f.verts] for f in bm.faces];bm.free()
    # fil du bois : uv boîte orientées
    M=MAT[m];g=M['grain'];s=M['scale'];uv=None
    if g:
        L=int(np.argmax(S));l_=sorted(S)[1];ou=placage(m,random.random(),l_,l_/2);ov=random.random();uv=[];P=np.array(vs)  # une pièce étroite reste dans une seule feuille
        for f in fs:
            p=P[f];n=np.zeros(3)
            for i in range(len(f)): n+=np.cross(p[i],p[(i+1)%len(f)])
            k=int(np.argmax(np.abs(n)));ax=[i for i in range(3) if i!=k]
            if L in ax: o=[i for i in ax if i!=L][0];A,B=(o,L) if g=='v' else (L,o)
            else: A,B=ax
            uv+=[(q[A]/s+ou,q[B]/s+ov) for q in p]
    vs=xf(vs,C,rz or 0)
    if m=='chene' and min(S)>.017 and max(S)>2*sorted(S)[1]: # bois massif : aux deux bouts, on voit les cernes et non le fil ; mêmes tirages au hasard
        L=int(np.argmax(S));A,B=[i for i in range(3) if i!=L];e=MAT['chenebout']['scale'];P=np.array(vs) if rz is None else np.array(xf(vs,(0,0,0),-rz));P=P-P.min(0)
        n=[abs(sum(np.cross(P[f[i]],P[f[(i+1)%len(f)]]) for i in range(len(f)))) for f in fs];bout=[i for i,q in enumerate(n) if q[L]>.8*np.linalg.norm(q)]
        if bout:
            k=np.r_[0,np.cumsum([len(f) for f in fs])];long=[i for i in range(len(fs)) if i not in set(bout)]
            add(zone,'chenebout',vs,[fs[i] for i in bout],[(P[j][A]/e+ou*3.7,P[j][B]/e+ov*5.3) for i in bout for j in fs[i]],ang=35)
            fs,uv=[fs[i] for i in long],[uv[j] for i in long for j in range(k[i],k[i+1])]
    add(zone,m,vs,fs,uv,ang=35)
RATIO=dict(cardboard_box_01=.08,modern_wooden_cabinet=.35,wicker_basket_01=.4,wicker_basket_02=.45,ceramic_vase_01=.18,ceramic_vase_02=1,ceramic_vase_03=.4,wooden_bowl_01=.22,desk_lamp_arm_01=.3,metal_tool_chest=.4,wooden_lantern_01=.5,food_pears_asian_01=.3,potted_plant_04=.7,wooden_cutting_board=.5,wooden_crate_01=.5)
@gen
def ph(zone,name,loc,rz=0,sc=1,ratio=None,only=None,drop=None,remat=None):
    if FIN: ratio=1
    if ratio is None: ratio=RATIO.get(name,1)
    k=(name,ratio,only)
    if k not in PH:
        bpy.ops.object.select_all(action='DESELECT');bf=set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=f'{D}models/{name}/{name}.gltf')
        bpy.context.view_layer.update();out=[]
        for o in [o for o in bpy.data.objects if o not in bf]:
            if o.type=='MESH' and (only is None or only in o.name):
                bpy.context.view_layer.objects.active=o
                if ratio<1:
                    md=o.modifiers.new('d','DECIMATE');md.ratio=ratio
                dg=bpy.context.evaluated_depsgraph_get();e=o.evaluated_get(dg);me=e.to_mesh()
                W=np.array(o.matrix_world);n=len(me.vertices);a=np.empty(n*3);me.vertices.foreach_get('co',a)
                vs=a.reshape(-1,3)@W[:3,:3].T+W[:3,3];ul=me.uv_layers[0].data
                by={}
                for p in me.polygons: by.setdefault(p.material_index,[]).append(p)
                for mi,ps in by.items():
                    mt=o.material_slots[mi].material;mn=f'ph:{name}:{mt.name}'
                    if mn not in MAT:
                        tx={}
                        for nd in mt.node_tree.nodes:
                            if nd.type=='TEX_IMAGE' and nd.image:
                                f=os.path.basename(nd.image.filepath) or nd.image.name
                                p=f'{D}models/{name}/textures/{f}'
                                if not os.path.exists(p): p=bpy.path.abspath(nd.image.filepath)
                                l=f.lower()
                                if 'diff' in l or 'col' in l: tx['diff']=p
                                elif 'nor' in l: tx['nor']=p
                                elif 'arm' in l or 'rough' in l: tx['arm']=p
                        MAT[mn]=dict(tex=mn,scale=1,col=(1,1,1),rough=.6,metal=0,kind='glass' if 'glass' in mt.name.lower() and 'wine' not in name else '',tint=False,nor=mn,ns=1,grain=None,emit=0,gain=1,files=tx)
                        print(mn,list(tx),len(vs))
                    fs=[];uv=[];used={}
                    for p in ps:
                        fs.append([used.setdefault(v,len(used)) for v in p.vertices]);uv+=[tuple(ul[i].uv) for i in p.loop_indices]
                    out.append((mn,vs[list(used)],fs,uv))
                e.to_mesh_clear()
            
        for o in [o for o in bpy.data.objects if o not in bf]: bpy.data.objects.remove(o)
        zm=min(o[1][:,2].min() for o in out)
        if name!='food_pears_asian_01': out=[(a,b-np.array([0,0,zm]),c,d) for a,b,c,d in out]
        PH[k]=out
    for mn,vs,fs,uv in PH[k]:
        if drop and any(d in mn for d in drop): continue
        add(zone,(remat or {}).get(mn.split(':')[-1],mn),xf(vs,loc,rz,sc=sc),fs,uv,ang=60)
