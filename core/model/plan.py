from house import *
F=lambda z,x0,y0,x1,y1,h=0:floors.append([x0,y0,x1,y1,ZH[z]+h])
def floor(z,m,x0,y0,x1,y1,h=0,rot=False,**k): rect(z,m,(x0,y0,ZH[z]+h),(1,0,0),(0,1,0),x1-x0,y1-y0,rot=rot,off=(x0/MAT[m]['scale'],y0/MAT[m]['scale']) if not rot else (y0/MAT[m]['scale'],x0/MAT[m]['scale']),**k)
def ceil(z,m,x0,y0,x1,y1,c,**k): rect(z,m,(x0,y1,c),(1,0,0),(0,-1,0),x1-x0,y1-y0,grp='plaf',**k)
_NZ=dict(G='rdc',A='n1',B='n2',C='combles')
def shell(z,z0,z1,S=(),Wo=(),No=(),Eo=(),mS='mur',mW='mur',mN='mur',mE='mur',T=None):
    T=T or t;k=dict(z0=z0,z1=z1,ends=None)
    ob(_NZ[z]+'-mur-sud','Mur sud, face intérieure','mur-exterieur');wall(z,0,0,W,T,op=S,neg=None,pos=mS,**k);ob(_NZ[z]+'-mur-nord','Mur nord, face intérieure','mur-exterieur');wall(z,0,DP-T,W,DP,op=No,neg=mN,pos=None,**k)
    ob(_NZ[z]+'-mur-ouest','Mur ouest, face intérieure','mur-exterieur')
    wall(z,0,T,T,DP-T,op=Wo,neg=None,pos=mW,**k);ob(_NZ[z]+'-mur-est','Mur est, face intérieure','mur-exterieur');wall(z,W-T,T,W,DP-T,op=Eo,neg=mE,pos=None,**k)
g_=.45;gx1=W-g_;gy1=DP-g_
# ==================== REZ-DE-CHAUSSÉE ====================
cG=2.65
shell('G',0,cG,S=SG,mS=[(g_,gx1,'pierre')],mN=[(g_,gx1,'pierre')],mW=[(g_,gy1,'pierre')],mE=[(g_,gy1,'pierre')],T=g_)
ob('rdc-sol','Sol béton','sol');floor('G','beton',0,0,W,DP);F('G',.3,.2,W-.3,gy1);ob('rdc-plafond','Plafond','plafond');ceil('G','betonmur',g_,g_,gx1,gy1,cG)
ob('rdc-cloison-garage','Cloison du garage','cloison');wall('G',5.30,g_,5.40,gy1,0,cG,op=[(3.9,4.8,0,2.04)],neg='mur',pos='betonmur',jamb='mur',ends=None)
ob('rdc-cloison-technique','Cloison du local technique','cloison');wall('G',g_,3.55,5.30,3.65,0,cG,op=[(3.4,4.3,0,2.04)],neg='betonmur',pos='mur',jamb='mur',ends=None)
ob('rdc-porte-garage','Porte du garage','porte');solids.append([6.8,.05,8.85,.2,0,2.3]);solids.append([0,0,6.83,g_,0,cG]) if 0 else None
def tube(x,y,L,p):
    light('area',(x,y,cG-.06),(L,.12),p,(1,.88,.74));box('G','lampe',(x-L/2,y-.06,cG-.04),(x+L/2,y+.06,cG-.01),skip='T',lm=.3)
ob('rdc-luminaire-1','Réglette lumineuse 1','eclairage');tube(7.4,2.2,1.4,44);ob('rdc-luminaire-2','Réglette lumineuse 2','eclairage');tube(7.4,5.0,1.2,30);ob('rdc-luminaire-3','Réglette lumineuse 3','eclairage');tube(2.8,2.0,1.2,38);ob('rdc-luminaire-4','Réglette lumineuse 4','eclairage');tube(2.8,5.2,1.2,32)
@gen
def skis(x,y,c,n):
    for i in range(n):
        for k in(0,1):
            q=x+i*.30+k*.09;pts=[(q,y-.03,.02),(q,y-.03,1.45),(q,y-.06,1.62),(q,y-.13,1.72)];vs=[];fs=[]
            for (a,b,z),w in zip(pts,(.05,.042,.05,.02)):
                for dx,dy in((-w,0),(w,0),(w,.012),(-w,.012)): vs.append((a+dx*.95,b+dy,z))
            for j in range(3):
                for e in range(4): fs.append((j*4+e,j*4+(e+1)%4,j*4+4+(e+1)%4,j*4+4+e))
            add('G',c[i%len(c)],vs,fs)
        for s in(-.03,.2): sweep('G','noir',[(x+i*.3+.045+s,y-.09,.02),(x+i*.3+.045+s,y-.05,1.2)],.007,6)
ob('rdc-ratelier-skis','Râtelier et skis','mobilier');
for z0 in(1.05,.12): box('G','chene',(6.6,gy1-.04,z0),(8.6,gy1,z0+.09),skip='N')
skis(6.7,gy1-.04,('rouge','bleu','blanc','laquev'),6)
for y in(1.6,2.7): ob(f'rdc-etagere-metal-{1+(y>2)}',f'Étagère métallique {1+(y>2)}','mobilier');ph('G','steel_frame_shelves_01',(gx1-.26,y,0),pi/2,.092);solid('G',gx1-.5,y-.52,gx1,y+.52)
for x,y,z,r in((gx1-.26,1.4,.62,.1),(gx1-.26,1.85,.62,1.7),(gx1-.26,2.5,1.03,.2),(gx1-.26,2.95,.23,1.5),(gx1-.26,1.35,.23,1.6)): ob('rdc-cartons','Cartons','decoration');ph('G','cardboard_box_01',(x,y,z),r,.95)
ob('rdc-panier','Panier','decoration');ph('G','wicker_basket_01',(gx1-.26,2.85,.62),pi/2,1.3)
# atelier (sud-ouest)
ob('rdc-etabli','Établi','mobilier');box('G','chene',(1.2,3.0,.84),(3.2,3.55,.90),skip='N');[box('G','noir',(x,3.03,0),(x+.05,3.08,.84)) for x in(1.24,3.11)];box('G','chene',(1.25,3.05,.22),(3.15,3.5,.25));solid('G',1.2,3.0,3.2,3.55,0,1)
ob('rdc-caisse-outils','Caisse à outils','decoration');ph('G','metal_tool_chest',(2.6,3.27,.90),0);ob('rdc-caisse-bois','Caisse en bois','decoration');ph('G','wooden_crate_01',(2.0,3.3,.25),0);ob('rdc-lanterne','Lanterne','decoration');ph('G','wooden_lantern_01',(1.5,3.3,.90),.5);ob('rdc-panneau-outils','Panneau à outils','mobilier');box('G','chene',(1.4,3.525,1.25),(3.0,3.548,1.95),skip='N')
ob('rdc-banc','Banc de l’atelier','mobilier');rbox('G','chene',(.5,.8,.40),(.95,2.6,.44));[rbox('G','chene',(.55,y,0),(.9,y+.05,.40)) for y in(.95,2.4)];solid('G',.45,.8,.95,2.6,0,.5)
# local technique / buanderie (nord-ouest)
for x in(.95,1.75):
    ob(f'rdc-ballon-eau-{1+(x>1)}',f'Ballon d’eau chaude {1+(x>1)}','equipement')
    lathe('G','blanc',[(.27,.12),(.29,.14),(.29,1.55),(.27,1.6),(.0001,1.62)],(x,gy1-.36,0),32);[sweep('G','laiton',[(x+d,gy1-.36,1.6),(x+d,gy1-.36,2.3),(x+d,gy1,2.3)],.012,8) for d in(-.08,.08)];solid('G',x-.3,gy1-.7,x+.3,gy1)
for x in(2.35,3.05): ob(f'rdc-coffret-technique-{1+(x>3)}',f'Coffret technique {1+(x>3)}','equipement');rbox('G','blanc',(x,gy1-.30,1.0),(x+.55,gy1-.01,1.85),.02)
@gen
def laveuse(zo,x,y1,z):
    rbox(zo,'blanc',(x,y1-.61,z+.01),(x+.6,y1-.01,z+.85),.015);yy=y1-.62
    sweep(zo,'chrome',[(x+.3+.17*math.cos(a),yy,z+.45+.17*math.sin(a)) for a in np.linspace(0,2*pi,29)],.02,8);poly(zo,'verrenoir',(x+.3,yy-.001,z+.45),(1,0,0),(0,0,1),[(.155*math.cos(a),.155*math.sin(a)) for a in np.linspace(0,2*pi,24,endpoint=False)]);solid(zo,x,y1-.62,x+.6,y1,0,.9)
ob('rdc-lave-linge','Lave-linge du local technique','electromenager');laveuse('G',4.0,gy1,0)
ob('rdc-porte-garage-atelier','Porte garage / technique','porte');door('G','g1','y',3.9,4.8,5.35,0,2.02,0,-86,style='blanc');ob('rdc-porte-atelier-technique','Porte atelier / technique','porte');door('G','g2','x',3.4,4.3,3.60,0,2.02,0,86,style='blanc')

# ==================== 1er ÉTAGE : logement 1 ====================
_p=BAT['plan']['n1'];Z=zA;P0,P1=_p['cloison_chambre1_x']
CX,CY,BX=_p['degagement_x'],_p['degagement_y'],_p['cloison_chambre2_x'] # dégagement (x,y) et cloison est de la chambre 2
shell('A',Z,cA,S=S1,Eo=E1,No=N1,mS=[(ix0,P0,'mur'),(P1,ix1,'mur')],mW=[(t,3.57,'teinte'),(3.66,iy1,'zellige')],mN=[(ix0,P0,'zellige'),(P1,BX,'mur'),(BX+.09,ix1,'mur')],mE=[(t,iy1,'mur')])
ob('n1-cloison-chambre1','Cloison chambre 1 et salle d’eau','cloison');wall('A',P0,t,P1,iy1,Z,cA,op=[(2.80,3.50,Z,Z+2.04),(3.68,4.38,Z,Z+2.04)],neg=[(t,3.57,'mur'),(3.66,iy1,'mur')],pos=[(t,CY,'mur'),(CY+.09,iy1,'mur')],ends=None)
ob('n1-cloison-salle-eau','Cloison chambre 1 / salle d’eau','cloison');wall('A',ix0,3.57,P0,3.66,Z,cA,neg='mur',pos='mur',ends=None)
ob('n1-cloison-chambre2-sud','Cloison sud de la chambre 2','cloison');wall('A',CX,3.41,BX+.09,3.50,Z,cA,neg='mur',pos=[(CX+.09,BX,'mur')],ends='mur')
ob('n1-cloison-degagement','Cloison du dégagement, porte chambre 2','cloison');wall('A',CX,3.50,CX+.09,CY,Z,cA,op=[(3.62,4.32,Z,Z+2.04)],neg='mur',pos='mur',ends=None)
ob('n1-cloison-alcove','Cloison de l’alcôve penderie','cloison');wall('A',P1,CY,CX+.09,CY+.09,Z,cA,neg=[(P1,CX,'mur')],pos='mur',ends='mur')
ob('n1-cloison-cuisine','Cloison chambre 2 / cuisine','cloison');wall('A',BX,3.50,BX+.09,iy1,Z,cA,neg='teinte',pos='mur',ends=None)
ob('n1-sol-parquet','Parquet du 1er','sol');floor('A','parquet',ix0,iy0,ix1,iy1);ob('n1-sol-salle-eau','Carrelage de la salle d’eau','sol');floor('A','granit',ix0,3.62,3.6,iy1,.003);ob('n1-sol-entree','Carrelage de l’entrée','sol');floor('A','granit',8.05,3.55,ix1,4.80,.004)
ob('n1-sol-parquet','Parquet du 1er','sol');F('A',ix0,.2,W-.02,iy1)
ob('n1-plafond','Plafond du 1er','plafond');
for a in((ix0,iy0,P0,3.57),(P1,iy0,ix1,3.41),(P1,3.41,CX,CY),(ix0,3.66,P0,iy1),(CX+.09,3.50,BX,CY),(P1,CY+.09,BX,iy1),(CX,CY,CX+.09,CY+.09),(BX+.09,3.41,ix1,iy1)): ceil('A','plafond',*a,cA)
ob('n1-fenetre-nord','Petite fenêtre nord','fenetre');windowfix('A','N',*N1[0],DP-.25);box('A','chene',(N1[0][0]+.001,iy1-.05,N1[0][2]-.03),(N1[0][1]-.001,DP-.27,N1[0][2]+.006),skip='N')
for k,(a,b,c,d) in enumerate(S1): ob(f'n1-porte-fenetre-{k+1}',f'Porte-fenêtre sud {k+1}','porte');frenchdoor('A','fa fb fc'.split()[k],a,b,Z,d);ob(f'n1-rideaux-{k+1}',f'Rideaux de la porte-fenêtre {k+1}','decoration');curtains('A',a,b,Z,Z+2.45)
# entrée sur la terrasse (mur est) : porte vitrée battante
@gen
def extdoor(zone,id,y0,y1,z0,z1):
    xx=W-.26
    for p,q in((y0,y0+.05),(y1-.05,y1)): box(zone,'chene',(xx-.045,p,z0),(xx+.045,q,z1))
    box(zone,'chene',(xx-.045,y0+.05,z1-.05),(xx+.045,y1-.05,z1));box(zone,'granit',(ix1,y0,z0),(W,y1,z0+.012),skip='BNS')
    part('vantail','vantail','porte')
    with dyn(id,zone,(xx-.03,y0+.05,z0),86,False):
        a,b=y0+.053,y1-.053;z=z0+.016;top=z1-.054;x=(xx-.058,xx-.002);w=.09
        rbox(zone,'chene',(x[0],a,z),(x[1],a+w,top),.005);rbox(zone,'chene',(x[0],b-w,z),(x[1],b,top),.005);rbox(zone,'chene',(x[0],a+w,z),(x[1],b-w,z+.85),.005);rbox(zone,'chene',(x[0],a+w,top-w),(x[1],b-w,top),.005)
        sweep(zone,'noir',[(x[0],b-.045,z+1.03),(x[0]-.05,b-.045,z+1.03),(x[0]-.05,b-.16,z+1.03)],.009,8)
        X=(x[0]+x[1])/2;specials.append(dict(kind='glass',zone=zone,dyn=id,P=[(X,a+w,z+.85),(X,b-w,z+.85),(X,b-w,top-w),(X,a+w,top-w)]))
    part(None)
    solids.append(dict(door=id,r=[xx-.08,y0,xx+.08,y1,z0,z1]))
ob('n1-porte-terrasse','Porte d’entrée du logement 1, sur la terrasse','porte');extdoor('A','ea',*E1[0])
ob('n1-fenetre-est','Fenêtre est','fenetre');windowfix('A','W',5.60,6.30,3.86,4.97,W-.18);box('A','chene',(W-.24,5.60,2.9),(W-.12,6.30,3.86));box('A','chene',(ix1-.02,5.57,3.84),(W-.2,6.33,3.86),skip='E')
ob('n1-porte-chambre1','Porte de la chambre 1','porte');door('A','a1','y',2.80,3.50,3.595,Z,2.04,1,-86);ob('n1-porte-salle-eau','Porte de la salle d’eau','porte');door('A','a3','y',3.68,4.38,3.595,Z,2.04,1,-86);ob('n1-porte-chambre2','Porte de la chambre 2','porte');door('A','a4','y',3.62,4.32,4.585,Z,2.04,0,-86)
ob('n1-salle-eau','Équipement de la salle d’eau','sanitaire');bath('A',Z,cA,(1.62,2.80),(ix0,1.47),1.47,5.10,(ix0,4.40,pi/2),1.75,y0=3.66)
ob('n1-lave-linge','Lave-linge','electromenager');laveuse('A',2.90,iy1,Z);ob('n1-buanderie','Plan et étagères de buanderie','mobilier');box('A','plan',(2.88,iy1-.62,Z+.87),(3.55,iy1,Z+.90),skip='N')
for h in(1.35,1.75): box('A','chene',(2.90,iy1-.32,Z+h),(3.55,iy1,Z+h+.025),skip='NE')
ph('A','wicker_basket_01',(3.22,6.34,Z+1.375),0,1);soft('A','linblanc',(3.10,6.34,Z+1.83),(.32,.24,.10),.03,.005,8);soft('A','linvert',(3.10,6.34,Z+1.925),(.32,.24,.08),.03,.005,8);ob('n1-spot-salle-eau-1','Spot salle d’eau 1','eclairage');spot('A',2.7,4.3,cA,16);ob('n1-spot-salle-eau-2','Spot buanderie','eclairage');spot('A',3.2,5.6,cA,12)
# séjour
ob('n1-canape','Canapé','mobilier');sofa('A',P1+.50,1.60,Z,pi/2,2.0);ob('n1-tapis-salon','Tapis du salon','decoration');rug('A','teddy',4.35,.62,6.0,2.62,Z)
ob('n1-table-basse','Table basse','mobilier');ph('A','modern_coffee_table_01',(5.12,1.60,Z+.02),0,.80);solid('A',4.87,1.12,5.37,2.08,0,.5);ob('n1-objets-table-basse','Objets de la table basse','decoration');ph('A','wooden_bowl_01',(5.12,1.82,Z+.336),.4,.75);ph('A','ceramic_vase_02',(5.14,1.35,Z+.336),0,.5)
# claustra chêne entre salon et repas, avec écran et meuble bas
CLX=6.40
ob('n1-claustra','Claustra chêne','cloison');box('A','chenefonce',(CLX,1.00,Z),(CLX+.05,2.62,Z+.07),skip='B');box('A','chenefonce',(CLX,1.00,cA-.07),(CLX+.05,2.62,cA),skip='T')
for k in range(27): y=1.005+k*.0615;box('A','chene',(CLX+.005,y,Z+.07),(CLX+.045,y+.026,cA-.07),skip='TB',lm=.5)
solid('A',CLX,1.0,CLX+.05,2.62)
ob('n1-meuble-tv','Meuble bas','mobilier');ph('A','modern_wooden_cabinet',(CLX-.235,1.81,Z),-pi/2,.62);solid('A',CLX-.47,1.05,CLX,2.57,0,.5)
ob('n1-ecran','Écran','equipement');rbox('A','ecran',(CLX-.035,1.21,Z+.72),(CLX-.004,2.41,Z+1.40),.006);ob('n1-vase-meuble-tv','Vase','decoration');ph('A','ceramic_vase_01',(CLX-.24,2.42,Z+.425),0,.7);ob('n1-plante','Plante','decoration');ph('A','potted_plant_02',(9.05,.85,Z),.7,.72,.30);solid('A',8.85,.62,9.3,1.05,0,.9)
ob('n1-lampadaire','Lampadaire','eclairage');lx,ly=6.05,.80;lathe('A','noir',[(.14,0),(.14,.015),(.012,.025),(.011,1.42)],(lx,ly,Z),24);lathe('A','lampe',[(.20,1.36),(.13,1.62)],(lx,ly,Z),30);light('point',(lx,ly,Z+1.48),.08,16);solid('A',5.9,.65,6.2,.95)
ob('n1-tableau-salon','Tableau du salon','decoration');pic('A','art1',(P1,1.60,Z+1.62),1.15,.78,'E');ob('n1-tableau-repas','Tableau du coin repas','decoration');pic('A','art2',(ix1,2.0,Z+1.55),.95,.66,'W')
@gen
def table(zo,tx,ty,L,cm,z):
    part('plateau','table','mobilier');rbox(zo,'chene',(tx-L/2,ty-.42,z+.71),(tx+L/2,ty+.42,z+.75),.012)
    for sx in(-1,1):
        for sy in(-1,1): sweep(zo,'noir',[(tx+sx*(L/2-.12),ty+sy*.32,z+.71),(tx+sx*(L/2-.06),ty+sy*.36,z)],.016,8)
    e_=L/4 if L<1.9 else .64
    for q,r in(((-e_,-.60),pi),((e_,-.60),pi),((-e_,.60),0),((e_,.60),0)): part('chaise-'+('s' if q[1]<0 else 'n')+('o' if q[0]<0 else 'e'),'chaise','mobilier');chair(zo,tx+q[0],ty+q[1],z,r,cm)
    part('plateau')
    solid(zo,tx-L/2,ty-.45,tx+L/2,ty+.45,0,.8);part('vase','vase','decoration');ph(zo,'ceramic_vase_02',(tx,ty,z+.75),0,.8)
ob('n1-table-repas','Table de repas et chaises','mobilier');tx,ty=7.98,1.98;table('A',tx,ty,1.6,'linvert',Z);ob('n1-plante-table','Plante de table','decoration');ph('A','potted_plant_04',(tx+.28,ty+.05,Z+.75),0,.7)
for dx in(-.42,.42): ob(f'n1-suspension-{1+(dx>0)}',f'Suspension {1+(dx>0)}','eclairage');pendant('A',tx+dx,ty,Z+1.62,cA,.15,'noir',26)
ob('n1-cuisine','Cuisine','mobilier');kitchen('A',BX+.095,ix1,iy1,Z,cA-Z,'laquev','W',objs=False)
# buffet cuisine contre la cloison de la chambre 2 : plan d'appoint et rangement
ob('n1-buffet-cuisine','Buffet de cuisine','mobilier');bx0,bx1=BX+.095,BX+.50
box('A','joint',(bx0,3.72,Z),(bx1-.06,5.10,Z+.10),skip='BW');box('A','joint',(bx0,3.72,Z+.10),(bx1-.021,5.10,Z+.855),skip='W');box('A','laquev',(bx0,3.70,Z),(bx1,3.718,Z+.86),skip='BW');box('A','laquev',(bx0,5.102,Z),(bx1,5.12,Z+.86),skip='BW')
for k in range(3):
    y=3.72+k*.46
    for c,d in((.105,.62),(.624,.83)): box('A','laquev',(bx1-.02,y+.002,Z+c),(bx1,y+.458,Z+d),skip='W')
box('A','plan',(bx0,3.69,Z+.865),(bx1+.02,5.13,Z+.90),skip='W');solid('A',BX,3.69,bx1+.02,5.13,0,1)
for zz in(1.42,1.78): box('A','chene',(bx0,3.75,Z+zz),(bx0+.22,5.08,Z+zz+.03),skip='W')
ob('n1-buffet-lumiere','Bandeau lumineux du buffet','eclairage');light('area',(bx0+.12,4.41,Z+1.40),(.03,1.2),6);box('A','lampe',(bx0+.10,3.8,Z+1.414),(bx0+.12,5.03,Z+1.419),skip='T',lm=.2)
ob('n1-buffet-objets','Objets du buffet','decoration');ph('A','wooden_cutting_board',(bx0+.17,3.98,Z+.90),1.7);ph('A','wooden_bowl_01',(bx0+.20,4.72,Z+.90),.4,.95);ph('A','food_pears_asian_01',(bx0+.18,4.72,Z+.955),0,1.15)
for i in range(4): lathe('A','ceram',[(.03,0),(.04,.01),(.043,.08),(.04,.085),(.037,.08),(.034,.012),(.0001,.01)],(bx0+.11,3.9+i*.11,Z+1.45),20)
for i in range(6): lathe('A','blanc',[(.05,0),(.12,.018),(.122,.022),(.05,.006),(.0001,.005)],(bx0+.125,4.75,Z+1.45+i*.011),28)
ph('A','ceramic_vase_01',(bx0+.12,4.0,Z+1.81),0,.7);ph('A','potted_plant_04',(bx0+.12,4.6,Z+1.81),0,.9)
for q in((4.1,3.0),(5.6,3.0),(4.6,.95),(7.3,3.05),(8.7,3.1),(8.0,.95),(8.3,4.6),(8.6,5.5),(4.1,3.95)): ob('n1-spot-'+str(round(q[0]*100))+'-'+str(round(q[1]*100)),'Spot','eclairage');spot('A',*q,cA,10)
# porte-manteau et banc près de l'entrée
ob('n1-banc-entree','Banc d’entrée','mobilier');box('A','chene',(ix1-.42,4.94,Z+.42),(ix1,5.54,Z+.46),skip='E');box('A','chene',(ix1-.42,4.94,Z),(ix1,4.97,Z+.42),skip='E');box('A','chene',(ix1-.42,5.51,Z),(ix1,5.54,Z+.42),skip='E');soft('A','linocre',(ix1-.21,5.24,Z+.485),(.40,.58,.05),.02,.005,10);solid('A',ix1-.42,4.94,ix1,5.54,0,.5)
# chambre
ob('n1-ch1-lit','Lit 140 de la chambre 1','mobilier');bed('A',ix0+.14+1.0,1.88,Z,pi/2,1.4,2.0,'linblanc');solid('A',ix0,1.16,ix0+2.1,2.60,0,.6);ob('n1-ch1-chevet-sud','Chevet sud','mobilier');nightstand('A',.78,.93,Z);ob('n1-ch1-chevet-nord','Chevet nord','mobilier');nightstand('A',.78,2.80,Z)
ob('n1-ch1-penderie','Penderie de la chambre 1','mobilier');wardrobe('A',ix0,3.0,2.62,3.57,Z,2.4,4);box('A','mur',(ix0,3.02,Z+2.4),(2.62,3.57,cA),skip='BN');ob('n1-ch1-tableau','Tableau','decoration');pic('A','art2',(P0,1.75,Z+1.55),.62,.86,'W');ob('n1-ch1-tapis','Tapis','decoration');rug('A','teddy',2.5,1.2,3.35,2.6,Z);ob('n1-ch1-spot-1','Spot','eclairage');spot('A',2.9,.95,cA,8);ob('n1-ch1-spot-2','Spot','eclairage');spot('A',2.9,2.6,cA,8)
# chambre 2 (nord, petite fenêtre) : lit tête à l'est, penderie dans l'alcôve ouest, bureau au sud
ob('n1-ch2-lit','Lit 140 de la chambre 2','mobilier');bed('A',BX-.12-1.0,5.77,Z,-pi/2,1.4,2.0,'linblanc',head=False);soft('A','linvert',(BX-.055,5.77,Z+.55),(.09,1.42,.95),.035,.01,10);solid('A',BX-2.1,5.07,BX,iy1,0,.6);ob('n1-ch2-chevet','Chevet','mobilier');nightstand('A',BX-.24,4.80,Z)
with place(1,P1+.60,CY+.13): ob('n1-ch2-penderie','Penderie de la chambre 2','mobilier');wardrobe('A',0,0,iy1-CY-.17,.60,Z,2.4,4)
ob('n1-ch2-bureau','Bureau','mobilier');rbox('A','chene',(5.35,3.50,Z+.72),(6.45,3.98,Z+.75),.01);[rbox('A','noir',(x,y,Z),(x+.04,y+.04,Z+.72)) for x in(5.39,6.37) for y in(3.52,3.90)];solid('A',5.35,3.50,6.45,3.98,0,.8)
ob('n1-ch2-chaise','Chaise de bureau','mobilier');chair('A',5.9,4.22,Z,0,'linocre');ob('n1-ch2-lampe-bureau','Lampe de bureau','eclairage');ph('A','desk_lamp_arm_01',(6.25,3.66,Z+.75),pi,.62);ob('n1-ch2-vase','Vase','decoration');ph('A','ceramic_vase_02',(5.5,3.66,Z+.75),0,.5)
ob('n1-ch2-etagere','Étagère et livres','mobilier');box('A','chene',(5.35,3.50,Z+1.45),(6.45,3.70,Z+1.475),skip='S')
random.seed(21);x=5.45
for i in range(11): w=random.uniform(.02,.04);h_=random.uniform(.17,.25);box('A',random.choice(['bleu','rouge','laquev','laque','linocre','joint']),(x,3.51,Z+1.475),(x+w,3.67,Z+1.475+h_));x+=w+.002
ob('n1-ch2-tableau','Tableau','decoration');pic('A','art3',(5.9,3.50,Z+2.05),.62,.44,'N');ob('n1-ch2-tapis','Tapis','decoration');rug('A','teddy',4.85,4.30,6.45,5.25,Z)
for q in((5.3,4.4),(4.7,5.6),(6.0,5.9)): ob('n1-ch2-spot-'+str(round(q[0]*100)),'Spot','eclairage');spot('A',*q,cA,19)

# ==================== 2e ÉTAGE + COMBLES : logement 2 ====================
_p=BAT['plan']['escalier'];Z=zB;N=_p['hauteurs'];rh=(zC-zB)/N;g=_p['giron'];SX0=_p['depart_x'];SX1=SX0-(N-1)*g;SY0,SY1=_p['y0'],_p['y1'] # départ à l'est, arrivée à l'ouest
HOLE=(SX1,SY0-.02,_p['tremie_x_est'],_p['tremie_y_nord']) # 2,64 m : échappée de plus de 1,95 m sur les premières marches
shell('B',Z,cB,S=S2,No=N2,Eo=E2,mS=[(ix0,ix1,'mur')],mW=[(t,3.51,'pierre'),(3.60,iy1,'mur')],mN=[(ix0,2.71,'mur'),(2.80,5.94,'zellige'),(6.03,ix1,'mur')],mE=[(t,iy1,'mur')])
ob('n2-cloison-cellier-sud','Cloison sud du cellier','cloison');wall('B',ix0,3.51,2.80,3.60,Z,cB,op=[(1.70,2.42,Z,Z+2.04)],neg='mur',pos='mur',ends='mur')
ob('n2-cloison-cellier-est','Cloison cellier / salle de bain','cloison');wall('B',2.71,3.60,2.80,iy1,Z,cB,neg='mur',pos=[(3.60,4.50,'mur'),(4.59,iy1,'zellige')],ends=None)
ob('n2-cloison-salle-bain-sud','Cloison sud de la salle de bain','cloison');wall('B',2.80,4.50,6.03,4.59,Z,cB,neg='teinte',pos=[(2.80,5.94,'zellige')],ends='mur')
ob('n2-cloison-salle-bain-est','Cloison salle de bain / entrée','cloison');wall('B',5.94,4.59,6.03,iy1,Z,cB,op=[(4.68,5.38,Z,Z+2.04)],neg='zellige',pos='mur',ends=None)
ob('n2-sol-parquet','Parquet du 2e','sol');floor('B','parquet',ix0,iy0,ix1,4.55);floor('B','parquet',6.0,4.55,ix1,5.15);ob('n2-sol-entree','Carrelage de l’entrée','sol');floor('B','granit',6.0,5.15,8.6,iy1);ob('n2-sol-parquet','Parquet du 2e','sol');floor('B','parquet',8.6,5.15,ix1,iy1);ob('n2-sol-salle-bain','Carrelage de la salle de bain','sol');floor('B','granit',2.75,4.55,6.0,iy1);ob('n2-sol-cellier','Carrelage du cellier','sol');floor('B','granit',ix0,3.55,2.75,iy1,.002);ob('n2-sol-parquet','Parquet du 2e','sol');F('B',ix0,.2,ix1,iy1)
hx0,hy0,hx1,hy1=HOLE
ob('n2-plafond','Plafond du 2e','plafond');
for a in((ix0,iy0,ix1,3.51),(2.80,3.51,ix1,hy0),(2.80,hy0,hx0,4.50),(hx1,hy0,ix1,4.50),(ix0,3.60,2.71,iy1),(2.80,4.59,5.94,iy1),(6.03,4.50,ix1,iy1)): ceil('B','plafond',*a,cB)
ob('n2-tremie','Habillage de la trémie','escalier');rect('B','chene',(hx1,hy0,cB),(-1,0,0),(0,0,1),hx1-hx0,zC-cB);rect('B','chene',(hx0,hy1,cB),(1,0,0),(0,0,1),hx1-hx0,zC-cB) if 0 else None
# rives de trémie (vues depuis le vide)
rect('B','chene',(hx1,hy0,cB),(-1,0,0),(0,0,1),hx1-hx0,zC-cB) if 0 else None
rect('B','chene',(hx0,hy1,cB),(1,0,0),(0,0,1),hx1-hx0,zC-cB);rect('B','chene',(hx0,hy0,cB),(0,1,0),(0,0,1),hy1-hy0,zC-cB);rect('B','chene',(hx1,hy1,cB),(0,-1,0),(0,0,1),hy1-hy0,zC-cB)
for k,(a,b,c,d) in enumerate(S2): ob(f'n2-fenetre-sud-{k+1}',f'Fenêtre sud {k+1}','fenetre');windowfix('B','S',a,b,c,d,.30);box('B','chene',(a+.001,.32,c-.03),(b-.001,t+.05,c+.006),skip='S')
def rideaux(a,b): curtains('B',a,b,Z+.02,Z+2.6)
ob('n2-rideaux-1','Rideaux de la fenêtre sud 1','decoration');rideaux(*S2[0][:2]);ob('n2-rideaux-3','Rideaux de la fenêtre sud 3','decoration');rideaux(*S2[2][:2])
ob('n2-fenetre-nord','Fenêtre nord','fenetre');windowfix('B','N',*N2[0],DP-.25,bars=False);ob('n2-fenetre-est','Fenêtre est','fenetre');windowfix('B','W',*E2[0],W-.25);box('B','chene',(ix1-.02,4.401,E2[0][2]-.03),(W-.27,5.399,E2[0][2]+.006),skip='E')
# grande baie nord : porte d'entrée vitrée + châssis fixe
a,b,c,d=N2[1];m=a+1.0;ob('n2-porte-entree','Porte d’entrée du logement 2','porte');windowfix('B','N',a,m,c,d,DP-.25);ob('n2-baie-nord-fixe','Châssis fixe de la baie nord','fenetre');windowfix('B','N',m,b,c,d,DP-.25);ob('n2-porte-entree','Porte d’entrée du logement 2','porte');box('B','chene',(a+.055,DP-.287,c+.055),(m-.055,DP-.213,c+.80));ob('n2-seuil-entree','Seuil de l’entrée nord','sol');box('B','granit',(a,iy1,c-.01),(b,DP,c+.008),skip='BWE');ob('n2-porte-entree','Porte d’entrée du logement 2','porte');sweep('B','noir',[(m-.09,DP-.28,Z+1.02),(m-.09,DP-.33,Z+1.02),(m-.21,DP-.33,Z+1.02)],.01,8)
ob('n2-porte-cellier','Porte du cellier','porte');door('B','b2','x',1.70,2.42,3.555,Z,2.04,0,86);ob('n2-porte-salle-bain','Porte de la salle de bain','porte');door('B','b1','y',4.68,5.38,5.985,Z,2.04,0,86)
ob('n2-salle-bain','Équipement de la salle de bain','sanitaire');bath('B',Z,cB,(3.76,4.74),(2.80,3.72),3.72,5.45,(4.28,4.59,pi),4.72)
# escalier : repère local (montée vers +y), tourné de 90° -> montée vers l'ouest
ob('n2-escalier','Escalier vers les combles','escalier');
with place(1,SX0,SY0):   # local (x,y) -> (SX0-y, SY0+x)
    w=.85;run=(N-1)*g
    for i in range(1,N):
        y=(i-1)*g;zt=Z+i*rh;rbox('B','chene',(.012,y-.025,zt-.045),(w-.012,y+g+.012,zt),.006)
    for x in(0,w-.012):
        pts=[(-.05,Z),(.21,Z),(run,zC-.27),(run,zC),(run-.07,zC),(-.05,Z+.20)]
        poly('B','noir',(x+.012,0,0),(0,1,0),(0,0,1),pts,lm=.6);poly('B','noir',(x,0,0),(0,-1,0),(0,0,1),[(-p,q) for p,q in pts][::-1],lm=.6)
        for p,q in zip(pts,pts[1:]+pts[:1]):
            A=V((x,p[0],p[1]));B=V((x,q[0],q[1]));L=(B-A).length;e=V((.012,0,0))
            patches.append(dict(zone='B',mat='noir',P=[tuple(A),tuple(A+e),tuple(B+e),tuple(B)],T=[(0,2,1),(0,3,2)],uv=[(0,0)]*4,l=[(0,0),(.012,0),(.012,L),(0,L)],w=.012,h=L,lm=.5,grp=''))
    ob('n2-escalier-claire-voie','Claire-voie et garde-corps de l’escalier','garde-corps')
    # claire-voie chêne côté séjour (x local = 0), sur la moitié haute ; garde-corps fin sur le bas
    for k in range(13):
        y=1.62+k*.14;xw=SX0-y;box('B','chene',(-.055,y,Z+(2.06 if xw<4.33 else 1.55 if xw<4.93 else 1.04)),(-.015,y+.04,zC-.01),skip='B',lm=.5)
    sweep('B','chene',[(-.035,.02,Z+1.0),(-.035,run,zC+.95)],.021,12)
    for i in(1,3,5,7): y=(i-.5)*g;sweep('B','noir',[(-.035,y,Z+i*rh-.1),(-.035,y,Z+1.0+y/run*(zC-zB))],.008,6)
    for off in(.3,.62): sweep('B','noir',[(-.035,.07,Z+off+.05),(-.035,1.62,Z+off+1.62/run*(zC-zB))],.004,6)
    sweep('B','noir',[(w-.03,.02,Z+1.0),(w-.03,run,zC+.93)],.016,10)
    solids.append([-.09,.35,0,run,Z,zC-.1])
ob('n2-escalier','Escalier vers les combles','escalier');floors.append([SX1-.02,SY0-.05,SX0+.02,4.52,zB,zC,'x-'])
# salon (ouest)
ob('n2-canape','Canapé','mobilier');sofa('B',ix0+.50,1.95,Z,pi/2,2.2,'sofa2',('tartan','teddy'),.92);ob('n2-tapis-salon','Tapis du salon','decoration');rug('B','teddy',1.35,.95,3.5,3.0,Z)
ob('n2-table-basse','Table basse ronde','mobilier');ph('B','coffee_table_round_01',(2.35,1.95,Z+.02),.3,.68);solid('B',1.95,1.55,2.75,2.35,0,.5);ob('n2-bol','Bol','decoration');ph('B','wooden_bowl_01',(2.35,1.97,Z+.355),1.1,.8)
ob('n2-fauteuil','Fauteuil','mobilier');ph('B','modern_arm_chair_01',(3.92,2.42,Z),-pi/2+.25,.82);solid('B',3.52,2.05,4.32,2.79,0,.8)
# chauffage au sol : aucun radiateur, le mur sud sert de banquette-coffre et de bibliothèque basse
ob('n2-banquette','Banquette-coffre sous les fenêtres','mobilier');BA,BB=3.20,6.42;yq=iy0+.46
box('B','joint',(BA+.01,iy0,Z),(BB-.01,yq-.05,Z+.07),skip='BS');box('B','chenefonce',(BA+.018,iy0,Z+.07),(BB-.018,yq-.02,Z+.40),skip='BSTWE')
box('B','chene',(BA,iy0,Z+.40),(BB,yq,Z+.435),skip='S')
for x in(BA,BB-.018): box('B','chene',(x,iy0,Z),(x+.018,yq,Z+.40),skip='BST')
nq=5;wq=(BB-BA)/nq
for k in range(nq): box('B','chene',(BA+k*wq+.0025,yq-.02,Z+.075),(BA+(k+1)*wq-.0025,yq,Z+.396),skip='S')
for a,b in((3.95,4.92),(4.94,5.91)): soft('B','linvert',((a+b)/2,iy0+.235,Z+.475),(b-a,.44,.075),.028,.006,14)
pillow('B','linocre',(4.2,iy0+.16,Z+.70),.44,.44,.15,pi,rx=pi/2-.35);pillow('B','teddy',(5.62,iy0+.16,Z+.70),.44,.44,.15,pi-.1,rx=pi/2-.35);pillow('B','linblanc',(5.2,iy0+.18,Z+.68),.40,.40,.14,pi+.12,rx=pi/2-.4)
ob('n2-banquette-objets','Livres et vase de la banquette','decoration');random.seed(5);x=3.27
for i in range(12): w=random.uniform(.02,.04);h_=random.uniform(.17,.26);box('B',random.choice(['bleu','rouge','laquev','laque','linocre','joint']),(x,iy0+.05,Z+.435),(x+w,iy0+.22,Z+.435+h_));x+=w+.002
ph('B','ceramic_vase_01',(6.17,iy0+.22,Z+.435),0,.9);ob('n2-banquette','Banquette-coffre sous les fenêtres','mobilier');solid('B',BA,iy0,BB,yq,0,.5)
# placards sous l'escalier (façades au nu du limon)
for a,b,hh in((3.72,4.32,2.04),(4.32,4.92,1.53),(4.92,5.52,1.02)):
    ob(f'n2-placard-escalier-{1+(a>4)+(a>4.5)}',f'Placard sous l’escalier {1+(a>4)+(a>4.5)}','mobilier')
    box('B','joint',(a+.002,3.576,Z),(b-.002,4.46,Z+hh-.002),skip='B');box('B','chene',(a+.002,3.555,Z+.06),(b-.002,3.576,Z+hh),skip='N');box('B','chene',(b-.001,3.576,Z),(b+.012,4.46,Z+hh),skip='BW');box('B','chene',(a,3.555,Z+hh),(b+.012,4.46,Z+hh+.015),skip='')
    sweep('B','noir',[(b-.05,3.53,Z+min(hh-.35,.95)),(b-.05,3.53,Z+min(hh-.10,1.2))],.006,8)
ob('n2-placard-escalier-1','Placard sous l’escalier 1','mobilier');solid('B',3.70,3.54,5.54,4.49,0,1.0)
ob('n2-lampadaire','Lampadaire','eclairage');lx,ly=.85,.80;lathe('B','noir',[(.14,0),(.14,.015),(.012,.025),(.011,1.42)],(lx,ly,Z),24);lathe('B','lampe',[(.20,1.36),(.13,1.61)],(lx,ly,Z),30);light('point',(lx,ly,Z+1.48),.08,16);solid('B',.65,.6,1.05,.95)
ob('n2-meuble-bas','Meuble bas','mobilier');ph('B','modern_wooden_cabinet',(ix0+1.0 if 0 else .95,3.30,Z),0,.42);solid('B',ix0,3.1,1.5,3.51,0,.4);ob('n2-vases-meuble-bas','Vases','decoration');ph('B','ceramic_vase_01',(.75,3.30,Z+.285),0,.8);ph('B','ceramic_vase_02',(1.2,3.32,Z+.285),0,.7);ob('n2-tableau-salon','Tableau du salon','decoration');pic('B','art1',(1.02,3.51,Z+1.45),.80,.56,'S')
ob('n2-plante','Plante','decoration');ph('B','potted_plant_01',(9.12,.88,Z),1.1,.95,.12);solid('B',8.92,.68,9.32,1.08)
# cuisine mur est, évier sous la fenêtre
ob('n2-cuisine','Cuisine','mobilier');
with place(-1,ix1,6.10): kitchen('B',0,3.40,0,Z,cB-Z,'laque','W',win=(6.10-5.40,6.10-4.40),snk=1,hob=3)
ob('n2-table-repas','Table de repas pour 6','mobilier');tx,ty=7.68,1.93;table('B',tx,ty,2.0,'linocre',Z);part('chaise-s','chaise','mobilier');chair('B',tx,ty-.60,Z,pi,'linocre');part('chaise-n','chaise','mobilier');chair('B',tx,ty+.60,Z,0,'linocre')
for dx in(-.5,.5): ob(f'n2-suspension-{1+(dx>0)}',f'Suspension {1+(dx>0)}','eclairage');pendant('B',tx+dx,ty,Z+1.60,cB,.17,'laquev',22)
ob('n2-tableau-repas','Tableau du coin repas','decoration');pic('B','art2',(ix1,1.55,Z+1.55),.95,.66,'W')
# entrée nord : patères, banc
ob('n2-pateres','Patères','mobilier');box('B','chene',(6.03,5.55,Z+1.62),(6.055,iy1-.05,Z+1.74),skip='W');[sweep('B','noir',[(6.055,y,Z+1.67),(6.11,y,Z+1.66),(6.12,y,Z+1.71)],.006,8) for y in(5.65,5.85,6.05,6.25)]
ob('n2-banc-entree','Banc d’entrée','mobilier');box('B','chene',(6.03,5.55,Z+.42),(6.40,6.45,Z+.46),skip='W');[box('B','chene',(6.03,y,Z),(6.40,y+.03,Z+.42),skip='W') for y in(5.55,6.42)];solid('B',6.03,5.55,6.40,iy1,0,.5);soft('B','linvert',(6.215,6.0,Z+.485),(.35,.82,.05),.02,.005,10)
for q in((1.9,.95),(3.2,2.9),(5.2,2.5),(7.2,3.1),(8.3,3.4),(8.2,4.9),(7.0,5.6),(1.6,4.6),(1.6,5.8)): ob('n2-spot-'+str(round(q[0]*100))+'-'+str(round(q[1]*100)),'Spot','eclairage');spot('B',*q,cB,10)
# cellier du 2e
ob('n2-lave-linge','Lave-linge','electromenager');laveuse('B',.62,iy1,Z);ob('n2-cellier-etageres','Étagères du cellier','mobilier');[box('B','chene',(ix0,iy1-.35,Z+h),(2.71,iy1,Z+h+.025),skip='WEN') for h in(1.25,1.65,2.05)];ph('B','wicker_basket_01',(.85,6.32,Z+1.275),0,1);ph('B','wicker_basket_01',(1.8,6.32,Z+1.675),0,1);ph('B','cardboard_box_01',(1.6,6.30,Z+1.275),0,.8)
with place(1,ix0+.0,3.66): pass
with place(1,ix0+.60,3.70): ob('n2-cellier-armoire','Armoire du cellier','mobilier');wardrobe('B',0,0,1.9,.60,Z,2.3,3)

# ---------- combles ----------
_p=BAT['plan']['combles'];Z=zC;kx0,kx1=_p['pied_droit_ouest_x'],_p['pied_droit_est_x'];kh=rz_(kx0)
def gab(z,m,yy,holes,U,a=kx0,b=kx1):
    ps=[(a,Z),(b,Z),(b,rz_(b))]+([(XR,ridge)] if a<XR<b else [])+[(a,rz_(a))]
    if U>0: poly(z,m,(0,yy,0),(1,0,0),(0,0,1),ps,holes,grp='')
    else: poly(z,m,(0,yy,0),(-1,0,0),(0,0,1),[(-p,q) for p,q in ps][::-1],[[(-p,q) for p,q in h][::-1] for h in holes])
ob('combles-pignon-nord','Pignon nord, face intérieure','mur-exterieur');gab('C','mur',iy1,[],1)
ob('combles-pignon-sud','Pignon sud, face intérieure','mur-exterieur');a,b,c,d=LUC;gab('C','mur',iy0,[[(a,c),(b,c),(b,d),(a,d)]],-1)
rect('C','chene',(a,iy0,c),(0,-1,0),(0,0,1),iy0,d-c);rect('C','chene',(b,0,c),(0,1,0),(0,0,1),iy0,d-c);rect('C','chene',(a,iy0,d),(1,0,0),(0,-1,0),b-a,iy0);rect('C','chene',(a,0,c),(1,0,0),(0,1,0),b-a,iy0)
ob('combles-lucarne','Lucarne','fenetre');windowfix('C','S',*LUC,.25)
ob('combles-pignon-nord','','mur-exterieur');solids.append([0,iy1-.02,W,DP,Z,ridge]);ob('combles-pignon-sud','','mur-exterieur');solids.append([0,0,W,iy0+.02,Z,ridge]);ob('combles-pied-droit-ouest','Pied-droit ouest et placards sous pente','cloison');solids.append([0,0,kx0+.05,DP,Z,ridge]);ob('combles-pied-droit-est','Pied-droit est et placards sous pente','cloison');solids.append([kx1-.05,0,W,DP,Z,ridge])
x0,y0,x1,y1=HOLE
ob('combles-sol','Parquet des combles','sol');
for a in((kx0,iy0,kx1,y0),(kx0,y0,x0,iy1),(x1,y0,kx1,iy1),(x0,y1,x1,iy1)): floor('C','parquet',*a,rot=True);F('C',*a)
CH=_p['cloison_chambres_x'] # cloison est de la chambre
# cloison chambre : mur sud de la trémie (y=3.53..3.62) de kx0 à CH, avec porte ; retour x=CH
do=tuple(_p['porte_chambre1_x']);de=tuple(_p['porte_chambre2_x']);HD=_p['hauteur_portes']
def cl(m,yy,U,a,b,doors):
    ps=[(a,Z)]
    for q,r in doors: ps+=[(q,Z),(q,Z+HD),(r,Z+HD),(r,Z)]
    ps+=[(b,Z),(b,rz_(b))]+([(XR,ridge)] if a<XR<b else [])+[(a,rz_(a))]
    if U>0: poly('C',m,(0,yy,0),(1,0,0),(0,0,1),ps)
    else: poly('C',m,(0,yy,0),(-1,0,0),(0,0,1),[(-p,q) for p,q in ps][::-1])
ob('combles-cloison-chambres','Cloison des chambres','cloison');cl('teinte',3.53,1,kx0,CH,[do]) ; cl('mur',3.53,1,CH+.09,kx1,[de]);cl('mur',3.62,-1,kx0,kx1,[do,de])
for q in(do,de):
    for xx,s in((q[0],1),(q[1],-1)): rect('C','mur',(xx,3.62 if s>0 else 3.53,Z),(0,-s,0),(0,0,1),.09,HD)
    rect('C','mur',(q[0],3.62,Z+HD),(1,0,0),(0,-1,0),q[1]-q[0],.09)
for a,b in((kx0,do[0]),(do[1],de[0]),(de[1],kx1)): solids.append([a,3.53,b,3.62,Z,ridge])
ob('combles-cloison-entre-chambres','Cloison entre les chambres','cloison');solids.append([CH,iy0,CH+.09,3.62,Z,ridge])
h_=rz_(CH);h2=rz_(CH+.09)
ob('combles-cloison-entre-chambres','Cloison entre les chambres','cloison');rect('C','mur',(CH,3.53,Z),(0,-1,0),(0,0,1),3.53-iy0,h_-Z);rect('C','teinte',(CH+.09,iy0,Z),(0,1,0),(0,0,1),3.53-iy0,h2-Z)
rect('C','cap',(kx0,3.53,Z+1.0),(1,0,0),(0,1,0),.001,.001,grp='cap')
ob('combles-porte-chambre1','Porte de la chambre 1','porte');door('C','c1','x',*do,3.575,Z,HD,0,-86);ob('combles-porte-chambre2','Porte de la chambre 2','porte');door('C','c2','x',*de,3.575,Z,HD,1,86,open0=False)
for s in(-1,1):
    k=math.hypot(1,sl);L=(XR-kx0)*k;ex=kx0 if s<0 else kx1;wd=iy1-iy0
    U=V((0,1,0)) if s<0 else V((0,-1,0));Vv=V((-s,0,sl)).normalized();o=V((ex,iy0 if s<0 else iy1,kh));hs=[]
    for a,b,xa,xb in VEL:
        v0,v1=(XR-kx0-xb)*k,(XR-kx0-xa)*k;u0,u1=(a-iy0,b-iy0) if s<0 else (iy1-b,iy1-a);hs.append((u0,v0,u1,v1))
        ob(f"combles-fenetre-toit-{1+(a>3)}-{'ouest' if s<0 else 'est'}",f"Fenêtre de toit {'ouest' if s<0 else 'est'} {1+(a>3)}",'fenetre')
        T=.33;nz=V((s*sl,0,1)).normalized()*T;P=[o+U*u+Vv*v for u,v in((u0,v0),(u1,v0),(u1,v1),(u0,v1))]
        for i in range(4):
            A,B=P[i],P[(i+1)%4];q=[A,B,B+nz,A+nz];w=(B-A).length;nn=(B-A).cross(nz);cen=sum(P,V((0,0,0)))/4;fl=nn.dot(cen-A)<0
            patches.append(dict(zone='C',mat='blanc',P=[tuple(p) for p in q],T=[(0,2,1),(0,3,2)] if fl else [(0,1,2),(0,2,3)],uv=[(0,0)]*4,l=[(0,0),(w,0),(w,T),(0,T)],w=w,h=T,lm=1,grp='toitint'))
            sweep('CT','chene',[tuple(A+nz*.92),tuple(B+nz*.92)],.035,4)
        specials.append(dict(kind='glass',zone='C',P=[tuple(p+nz*.95) for p in P]))
    cote='ouest' if s<0 else 'est';ob(f'combles-rampant-{cote}',f'Rampant {cote} en lambris','plafond')
    rect('C','lambris',tuple(o),tuple(U),tuple(Vv),wd,L,hs,grp='toitint',rot=False)
    ob(f'combles-pied-droit-{cote}',f'Pied-droit {cote} et placards sous pente','cloison')
    if s<0: rect('C','mur',(kx0,iy0,Z),(0,1,0),(0,0,1),wd,kh-Z)
    else: rect('C','mur',(kx1,iy1,Z),(0,-1,0),(0,0,1),wd,kh-Z)
    for i in range(6):
        y=iy0+.12+i*(wd-.24)/6;w=(wd-.24)/6-.006
        if s<0: box('C','chene',(kx0,y,Z+.05),(kx0+.018,y+w,Z+.80),skip='W')
        else: box('C','chene',(kx1-.018,y,Z+.05),(kx1,y+w,Z+.80),skip='E')
    ob(f'combles-panne-{cote}',f'Panne {cote}','structure');p_=XR+s*1.45;zb=rz_(p_);box('C','chenefonce',(p_-.08,iy0,zb-.15),(p_+.08,iy1,zb+.03),skip='TNS',grp='toitint')
ob('combles-panne-faitiere','Panne faîtière','structure');box('C','chenefonce',(XR-.08,iy0,ridge-.16),(XR+.08,iy1,ridge),skip='TNS',grp='toitint')
@gen
def guard(p,q):
    L=math.dist(p,q);sweep('C','chene',[(*p,Z+.95),(*q,Z+.95)],.021,12);n=int(L/.11)
    for i in range(n+1): r=i/n;x,y=p[0]+(q[0]-p[0])*r,p[1]+(q[1]-p[1])*r;sweep('C','noir',[(x,y,Z),(x,y,Z+.94)],.012 if i in(0,n) else .006,6)
ob('combles-garde-corps','Garde-corps de la trémie','garde-corps');guard((x0+.0,y1+.04),(x1+.04,y1+.04));guard((x1+.04,y1+.04),(x1+.04,y0+.02))
solids+=[[x0,y1,x1+.08,y1+.08,Z,Z+1],[x1,y0-.08,x1+.08,y1+.08,Z,Z+1]]
# chambre (sud-ouest) : lit tête contre la cloison est, sous le plus haut
ob('combles-ch1-lit','Lit 160 de la chambre 1','mobilier');bed('C',CH-.14-1.0,1.95,Z,-pi/2,1.6,2.0,'linblanc');solid('C',CH-2.15,1.13,CH,2.77,0,.6);ob('combles-ch1-chevet-sud','Chevet sud','mobilier');nightstand('C',CH-.24,.90,Z);ob('combles-ch1-chevet-nord','Chevet nord','mobilier');nightstand('C',CH-.24,3.05,Z);ob('combles-ch1-tapis','Tapis','decoration');rug('C','teddy',2.55,1.15,3.6,2.8,Z)
ob('combles-ch1-bureau','Bureau','mobilier');rbox('C','chene',(1.0,.75,Z+.72),(1.55,2.05,Z+.75),.01);[rbox('C','chene',(x,y,Z),(x+.04,y+.04,Z+.72)) for x in(1.03,1.47) for y in(.8,1.97)];solid('C',1.0,.75,1.55,2.05,0,.8);ob('combles-ch1-chaise','Chaise de bureau','mobilier');chair('C',1.95,1.4,Z,-pi/2,'linocre');ob('combles-ch1-lampe-bureau','Lampe de bureau','eclairage');ph('C','desk_lamp_arm_01',(1.2,.98,Z+.75),2.4,.62);ob('combles-ch1-vase','Vase','decoration');ph('C','ceramic_vase_02',(1.2,1.8,Z+.75),0,.6)
ob('combles-ch1-tableau-sud','Tableau','decoration');pic('C','art3',(3.95,iy0,Z+1.5),.62,.44,'N');ob('combles-ch1-tableau-est','Tableau','decoration');pic('C','art2',(CH,1.95,Z+1.65),.9,.62,'W')
# chambre 2 fermée (sud-est) : lit 140 + lit 90 = 3 couchages
ob('combles-ch2-lit-140','Lit 140 de la chambre 2','mobilier');bed('C',6.80,iy0+.12+1.0,Z,pi,1.4,2.0,'linblanc');solid('C',6.05,iy0,7.55,2.66,0,.6)
ob('combles-ch2-chevet-ouest','Chevet ouest','mobilier');nightstand('C',5.89,.78,Z) ;ob('combles-ch2-chevet-est','Chevet est','mobilier');nightstand('C',7.76,.78,Z)
ob('combles-ch2-lit-90','Lit 90 de la chambre 2','mobilier');bed('C',8.52,2.12,Z,0,.9,1.95,'linocre',head=False,low=.10);solid('C',8.06,1.12,kx1,3.12,0,.9)
ob('combles-ch2-etageres','Étagères','mobilier');
for zz in(.80,1.18): box('C','chene',(7.22,3.33,Z+zz),(8.0,3.53,Z+zz+.025),skip='N')
ob('combles-ch2-objets','Vase, plante et livres','decoration');ph('C','ceramic_vase_02',(7.40,3.43,Z+.825),0,.6);ph('C','potted_plant_04',(7.80,3.43,Z+.825),0,.8)
random.seed(12);x=7.27
for i in range(9): w=random.uniform(.02,.04);h_=random.uniform(.16,.23);box('C',random.choice(['bleu','rouge','laquev','laque','linocre','joint']),(x,3.36,Z+1.205),(x+w,3.51,Z+1.205+h_));x+=w+.002
ob('combles-ch2-pateres','Patères','mobilier');
for x in(5.76,6.0,6.24): sweep('C','noir',[(x,3.53,Z+1.62),(x,3.46,Z+1.61),(x,3.45,Z+1.66)],.006,8)
box('C','chene',(5.70,3.505,Z+1.56),(6.30,3.53,Z+1.68),skip='N')
ob('combles-ch2-tableau','Tableau','decoration');pic('C','art1',(CH+.09,2.2,Z+1.55),.95,.66,'E');ob('combles-ch2-tapis','Tapis','decoration');rug('C','teddy',5.95,1.9,7.75,3.05,Z)
for y in(1.2,2.75): ob(f'combles-ch2-luminaire-{1+(y>2)}',f'Luminaire {1+(y>2)}','eclairage');light('point',(6.45,y,rz_(6.45)-.24),.06,16);lathe('CT','lampe',[(.0001,-.09),(.04,-.075),(.055,-.045),(.04,-.012),(.0001,0)],(6.45,y,rz_(6.45)-.03),18)
# mezzanine nord : lecture et bibliothèque basse
ob('combles-mezz-matelas','Grand matelas de sol et coussins','mobilier');soft('C','sofa',(1.75,5.5,Z+.15),(1.0,1.7,.30),.07,.025,14);[pillow('C',m,(1.35,y,Z+.46),.5,.5,.18,-pi/2,rx=.75) for m,y in(('linocre',4.95),('teddy',5.5),('linvert',6.05))];solid('C',.95,4.6,2.25,6.4,0,.5)
ob('combles-mezz-tapis','Tapis','decoration');rug('C','teddy',2.35,4.75,4.2,6.3,Z)
for k,x in enumerate((4.55,5.62)): ob(f'combles-mezz-bibliotheque-{k+1}',f'Bibliothèque {k+1}','mobilier');ph('C','wooden_display_shelves_01',(x+.54,iy1-.20,Z),pi/2,1.0);solid('C',x,iy1-.4,x+1.08,iy1)
ob('combles-mezz-livres','Livres','decoration');
random.seed(9)
for x_,zz in((4.60,1.205),(4.98,.80),(5.67,1.205),(6.05,1.205),(5.67,.80),(4.98,1.205)):
    x=x_
    for i in range(random.randint(5,8)):
        w=random.uniform(.02,.04);h=random.uniform(.17,.27);box('C',random.choice(['bleu','rouge','laquev','laque','linocre','joint']),(x,iy1-.30,Z+zz),(x+w,iy1-.13,Z+zz+h));x+=w+.002
ob('combles-mezz-bureau','Bureau de la mezzanine','mobilier');rbox('C','chene',(7.3,iy1-.62,Z+.72),(8.7,iy1-.02,Z+.75),.01);[rbox('C','noir',(x,y,Z),(x+.04,y+.04,Z+.72)) for x in(7.34,8.62) for y in(iy1-.58,iy1-.08)];solid('C',7.3,iy1-.62,8.7,iy1,0,.8);ob('combles-mezz-chaise','Chaise de bureau','mobilier');chair('C',7.9,iy1-.80,Z,pi,'linvert');ob('combles-mezz-lampe-bureau','Lampe de bureau','eclairage');ph('C','desk_lamp_arm_01',(8.45,iy1-.25,Z+.75),pi,.62);ob('combles-mezz-plante','Plante','decoration');ph('C','potted_plant_04',(7.5,iy1-.22,Z+.75),0,.9)
for y in(1.5,2.9,4.9,6.0): ob(f'combles-luminaire-faitage-{(1.5,2.9,4.9,6.0).index(y)+1}',f'Luminaire de faîtage {(1.5,2.9,4.9,6.0).index(y)+1}','eclairage');light('point',(5,y,ridge-.28),.06,20);lathe('CT','lampe',[(.0001,-.09),(.04,-.075),(.055,-.045),(.04,-.012),(.0001,0)],(5,y,ridge-.16),18)
VIEWS=dict(
 G=[('Garage',[6.0,1.2,0],[8.2,6.0,1.0]),('Atelier',[4.6,.95,0],[2.0,3.2,1.0])],
 A=[('Séjour',[5.95,2.98,0],[3.95,.95,.95]),('Coin repas',[6.75,3.05,0],[8.7,1.2,.95]),('Cuisine',[8.0,3.0,0],[8.1,6.3,1.0]),('Chambre 1',[3.2,.9,0],[.8,2.4,.9]),('Chambre 2',[4.85,3.8,0],[6.4,6.1,.85]),('Salle d’eau',[3.25,4.72,0],[1.3,6.1,1.0]),('Terrasse',[10.6,.8,-.25],[13.6,3.4,.9])],
 B=[('Salon',[5.9,3.0,0],[1.8,1.5,.8]),('Banquette et placards',[2.95,2.95,0],[6.3,1.9,.8]),('Cuisine et repas',[5.75,2.75,0],[9.2,2.6,.95]),('Entrée nord',[7.75,2.95,0],[7.6,6.6,1.15]),('Salle de bain',[5.55,4.9,0],[3.7,6.4,1.0])],
 C=[('Chambre 1',[2.45,.95,0],[5.0,2.5,.85]),('Chambre 2, 3 couchages',[5.95,3.2,0],[7.75,1.35,.6]),('Mezzanine',[7.3,4.95,0],[2.0,5.7,.7])])
ROOMS=[('A','Séjour, cuisine',P1,iy0,ix1,3.41,0),('A','',BX+.09,3.41,ix1,iy1,0),('A','Chambre 1',ix0,iy0,P0,3.57,0),('A','Chambre 2',P1,CY+.09,BX,iy1,0),('A','',CX+.09,3.50,BX,CY+.09,0),('A','Salle d’eau, buanderie',ix0,3.66,P0,iy1,0),('A','Terrasse',W-.2,-.1,15.35,5.7,0),
 ('B','Séjour, cuisine',ix0,iy0,ix1,3.6,0),('B','',2.8,3.51,ix1,4.5,0),('B','Entrée',6.03,4.5,ix1,iy1,0),('B','Salle de bain',2.8,4.59,5.94,iy1,0),('B','Cellier',ix0,3.6,2.71,iy1,0),
 ('C','Chambre 1',kx0,iy0,CH,3.53,0),('C','Chambre 2, 3 couchages',CH+.09,iy0,kx1,3.53,0),('C','Mezzanine',kx0,3.62,kx1,iy1,0),
 ('G','Garage',5.4,g_,gx1,gy1,0),('G','Atelier',g_,g_,5.3,3.55,0),('G','Technique',g_,3.65,5.3,gy1,0)]

# identifiants permanents des pièces, dans l'ordre de ROOMS (une pièce peut avoir plusieurs rectangles)
ROOM_IDS=['n1-sejour-cuisine','n1-sejour-cuisine','n1-chambre1','n1-chambre2','n1-chambre2','n1-salle-eau','ext-terrasse-est',
 'n2-sejour-cuisine','n2-sejour-cuisine','n2-entree','n2-salle-bain','n2-cellier','combles-chambre1','combles-chambre2','combles-mezzanine','rdc-garage','rdc-atelier','rdc-technique']
assert len(ROOM_IDS)==len(ROOMS)
