from house import *
F=lambda z,x0,y0,x1,y1,h=0,h1=None:floors.append([x0,y0,x1,y1,ZH[z]+h] if h1 is None else [x0,y0,x1,y1,ZH[z]+h,ZH[z]+h1,'y'])
def floor(z,m,x0,y0,x1,y1,h=0,rot=False,**k): rect(z,m,(x0,y0,ZH[z]+h),(1,0,0),(0,1,0),x1-x0,y1-y0,rot=rot,off=(x0/MAT[m]['scale'],y0/MAT[m]['scale']) if not rot else (y0/MAT[m]['scale'],x0/MAT[m]['scale']),**k)
def ceil(z,m,x0,y0,x1,y1,c,holes=(),**k): rect(z,m,(x0,y1,c),(1,0,0),(0,-1,0),x1-x0,y1-y0,[(a-x0,y1-d,c_-x0,y1-b) for a,b,c_,d in holes],grp='plaf',**k)
def shell(z,z0,z1,S=(),Wo=(),No=(),mS='mur',mW='mur',mN='mur',mE='mur'):
    # faces intérieures des murs périphériques + épaisseurs de baies
    k=dict(z0=z0,z1=z1,ends=None)
    wall(z,0,0,W,t,op=S,neg=None,pos=mS,**k)
    wall(z,0,iy1,W,DP,op=No,neg=mN,pos=None,**k)
    wall(z,0,t,t,iy1,op=Wo,neg=None,pos=mW,**k)
    wall(z,ix1,t,W,iy1,neg=mE,pos=None,**k)
# faces limitées à l'intérieur : liste de segments
i_=lambda *s:[(a,b,m) for a,b,m in s]
SX=lambda m:[(ix0,ix1,m)]

# ==================== REZ-DE-CHAUSSÉE : garages ====================
shell('G',0,2.28,S=[(a,b,c,d) for a,b,c,d in SG],mS=SX('pierre'),mN=SX('betonmur'),mW=[(t,iy1,'pierre')],mE=[(t,iy1,'pierre')])
floor('G','beton',0,0,W,DP);F('G',.2,.2,W-.2,iy1);ceil('G','betonmur',ix0,iy0,ix1,iy1,2.28)
wall('G',3.98,t,4.12,4.4,0,2.28,neg='betonmur',pos='betonmur',ends='betonmur')
wall('G',ix0,4.4,ix1,4.5,0,2.28,op=[(1.4,2.3,0,2.04),(5.6,6.5,0,2.04)],neg='betonmur',pos='mur',jamb='mur')
solids.append([0,.05,W,.2,0,2.2])
for x in(1.85,6.05):
    light('area',(x,2.4,2.22),(1.2,.12),42,(1,.88,.74));box('G','lampe',(x-.6,2.34,2.24),(x+.6,2.46,2.27),skip='T',lm=.3)
    light('area',(x,5.6,2.22),(1.0,.12),26,(1,.88,.74));box('G','lampe',(x-.5,5.54,2.24),(x+.5,5.66,2.27),skip='T',lm=.3)
def skis(x,y,c,n):
    for i in range(n):
        for k in(0,1):
            q=x+i*.30+k*.09;pts=[(q,y-.03,.02),(q,y-.03,1.45),(q,y-.06,1.62),(q,y-.13,1.72)]
            vs=[];fs=[]
            for (a,b,z),w in zip(pts,(.05,.042,.05,.02)):
                for dx,dy in((-w,0),(w,0),(w,.012),(-w,.012)): vs.append((a+dx*.95,b+dy,z))
            for j in range(3):
                for e in range(4): fs.append((j*4+e,j*4+(e+1)%4,j*4+4+(e+1)%4,j*4+4+e))
            add('G',c[i%len(c)],vs,fs)
        for s in(-.03,.2): sweep('G','noir',[(x+i*.3+.045+s,y-.09,.02),(x+i*.3+.045+s,y-.05,1.2)],.007,6)
for x0,c in((.5,('rouge','bleu','blanc')),(6.55,('bleu','laquev','rouge'))):
    box('G','chene',(x0-.06,4.36,1.05),(x0+.84,4.4,1.15),skip='N');box('G','chene',(x0-.06,4.36,.12),(x0+.84,4.4,.2),skip='N');skis(x0+.05,4.35,c,3)
# atelier et stockage
box('G','chene',(3.38,1.3,.84),(3.98,3.5,.90),skip='E');[box('G','noir',(3.40,y,0),(3.45,y+.05,.84)) for y in(1.34,3.41)];box('G','chene',(3.45,1.35,.22),(3.96,3.45,.25));solid('G',3.38,1.3,3.98,3.5,0,1)
ph('G','metal_tool_chest',(3.68,2.9,.90),pi/2);ph('G','wooden_crate_01',(3.7,2.0,.25),pi/2);ph('G','wooden_lantern_01',(3.7,1.6,.90),.5)
box('G','chene',(3.955,1.6,1.25),(3.978,3.2,1.95),skip='E')
for x,y,r in((4.38,1.2,pi/2),(4.38,2.4,pi/2)): ph('G','steel_frame_shelves_01',(x,y,0),r,.092);solid('G',4.13,y-.52,4.62,y+.52)
for x,y,z,r in((4.38,1.0,.62,.1),(4.38,1.5,.62,1.7),(4.38,2.2,1.03,.2),(4.38,2.65,.23,1.5),(4.4,.95,.23,1.6)): ph('G','cardboard_box_01',(x,y,z),r,.95)
ph('G','wicker_basket_01',(4.38,2.55,.62),pi/2,1.3)
# locaux techniques au fond : ballon, pompe à chaleur hydraulique, buanderie commune
for x in(.75,7.25):
    lathe('G','blanc',[(.27,.12),(.29,.14),(.29,1.55),(.27,1.6),(.0001,1.62)],(x,6.25,0),32);[sweep('G','laiton',[(x+d,6.25,1.6),(x+d,6.25,1.9),(x+d,iy1,1.9)],.012,8) for d in(-.08,.08)];solid('G',x-.3,5.95,x+.3,iy1)
rbox('G','blanc',(1.3,6.38,1.0),(1.85,6.67,1.85),.02);rbox('G','blanc',(6.15,6.38,1.0),(6.7,6.67,1.85),.02)
for x in(2.7,4.75):
    rbox('G','blanc',(x,6.06,.01),(x+.6,6.66,.85),.015);lathe_=None
    vs=[];sweep('G','chrome',[(x+.3+.17*math.cos(a),6.05,.45+.17*math.sin(a)) for a in np.linspace(0,2*pi,29)],.02,8);poly('G','verrenoir',(x+.3,6.049,.45),(1,0,0),(0,0,1),[(.155*math.cos(a),.155*math.sin(a)) for a in np.linspace(0,2*pi,24,endpoint=False)]);solid('G',x,6.06,x+.6,6.66,0,.9)
wall('G',3.98,4.5,4.12,iy1,0,2.28,neg='betonmur',pos='betonmur',ends=None)
box('G','chene',(2.6,6.05,.86),(3.95,iy1,.90),skip='NE')if False else None
door('G','g1','x',1.4,2.3,4.45,0,2.02,0,86,style='blanc');door('G','g2','x',5.6,6.5,4.45,0,2.02,1,-86,style='blanc')

# ==================== parties communes aux deux étages (gaines superposées) ====================
def core(z,c,entry_h):
    Z=ZH[z]
    wall(z,2.06,4.55,2.15,iy1,Z,c,neg='mur',pos='zellige',ends=None)
    wall(z,4.45,4.55,4.54,iy1,Z,c,neg='zellige',pos='mur',ends='mur')
    wall(z,2.15,4.55,4.45,4.64,Z,c,op=[(2.35,3.07,Z,Z+2.04 if c-Z>2.3 else Z+2.0)],neg='mur',pos=[(2.15,4.45,'zellige')],ends=None)
# ==================== 1er ÉTAGE : T2 ====================
Z=zA
shell('A',Z,cA,S=S1,Wo=W1,mS=[(ix0,3.25,'mur'),(3.34,ix1,'mur')],mW=[(t,3.46,'teinte'),(3.55,5.45,'mur'),(5.54,iy1,'mur')],mN=[(ix0,2.06,'mur'),(2.15,4.45,'zellige'),(4.54,ix1,'mur')],mE=[(t,iy1,'mur')])
core('A',cA,0)
wall('A',3.25,t,3.34,3.55,Z,cA,neg=[(t,3.46,'mur')],pos=[(t,3.55,'mur')],ends='mur')
wall('A',ix0,3.46,3.25,3.55,Z,cA,op=[(2.42,3.14,Z,Z+2.04)],neg='mur',pos='mur',ends=None)
wall('A',ix0,5.45,2.06,5.54,Z+.34,cA,op=[(1.2,1.92,Z+.34,Z+2.36)],neg='mur',pos='mur',ends=None)
floor('A','parquet',ix0,iy0,ix1,4.6);floor('A','parquet',4.54,4.6,ix1,iy1);floor('A','granit',2.06,4.6,4.5,iy1)
F('A',ix0,.2,ix1,iy1)
box('A','granit',(ix0,4.32,Z),(2.06,4.60,Z+.17),skip='BWN');box('A','granit',(ix0,4.60,Z),(2.06,5.45,Z+.34),skip='BWEN')
rect('A','granit',(2.06,4.32,Z),(0,1,0),(0,0,1),.28,.17) if False else None
floor('A','granit',ix0,5.45,2.06,iy1,.34);F('A',ix0,4.32,2.06,4.60,.17);F('A',ix0,4.60,2.06,iy1,.34)
for a in((ix0,iy0,3.25,3.46),(3.34,iy0,ix1,3.55),(ix0,3.55,ix1,4.55),(ix0,4.64 if 0 else 4.55,2.06,5.45),(ix0,5.54,2.06,iy1),(2.15,4.64,4.45,iy1),(4.54,4.55,ix1,iy1)): ceil('A','plafond',*a,cA)
frenchdoor('A','fa',1.26,2.30,Z,4.60);frenchdoor('A','fb',5.80,6.86,Z,4.60)
curtains('A',1.26,2.30,Z,Z+2.35);curtains('A',5.80,6.86,Z,Z+2.35)
# porte d'entrée
rbox('A','chenefonce',(.08,4.66,Z+.345),(.13,5.34,4.81),.004);sweep('A','noir',[(.13,5.27,Z+1.36),(.19,5.27,Z+1.36),(.19,5.15,Z+1.36)],.01,8);box('X','bois_ext',(.04,4.65,2.84),(.08,5.35,4.82),skip='E',grp='ext')
door('A','a1','x',2.42,3.14,3.505,Z,2.04,1,86);door('A','a2','x',2.35,3.07,4.595,Z,2.04,0,86);door('A','a3','x',1.2,1.92,5.495,Z+.34,2.02,1,-86)
bath('A',Z,cA)
# séjour
sofa('A',3.34+.50,1.95,Z,pi/2,2.2)
rug('A','teddy',4.15,.85,6.35,3.05,Z)
ph('A','modern_coffee_table_01',(5.05,1.95,Z+.02),0,.95);solid('A',4.75,1.38,5.35,2.52,0,.5)
ph('A','wooden_bowl_01',(5.05,2.2,Z+.395),.4,.8);ph('A','ceramic_vase_02',(5.08,1.62,Z+.395),0,.6)
box('A','chenefonce',(ix1-.015,.62,Z),(ix1,3.38,cA),skip='EB')
for k in range(69): y=.64+k*.04;box('A','chene',(ix1-.045,y,Z),(ix1-.015,y+.024,cA),skip='EBT',lm=.45)
ph('A','modern_wooden_cabinet',(ix1-.33,2.0,Z),-pi/2,.80);solid('A',ix1-.62,1.0,ix1,3.0,0,.6)
rbox('A','ecran',(ix1-.085,1.35,Z+.80),(ix1-.05,2.65,Z+1.54),.006);ph('A','ceramic_vase_01',(ix1-.34,2.75,Z+.545),0,.85);ph('A','potted_plant_02',(ix1-.40,.72,Z+.04) if 0 else (7.28,.78,Z),.7,.72,.30)
ph('A','mid_century_lounge_chair',(4.55,.98,Z+.02) if 0 else (5.0,3.45,Z),pi+.45 if 0 else pi*0+.25+0,.88);solid('A',4.62,3.1,5.38,3.85,0,1)
lx,ly=3.62,.62;lathe('A','noir',[(.14,0),(.14,.015),(.012,.025),(.011,1.42)],(lx,ly,Z),24);lathe('A','lampe',[(.20,1.36),(.13,1.62)],(lx,ly,Z),30);light('point',(lx,ly,Z+1.48),.08,16);solid('A',3.4,.4,3.8,.8)
pic('A','art1',(3.34,1.95,Z+1.62),1.15,.78,'E')
# repas
tx,ty=6.35,4.40
rbox('A','chene',(tx-.80,ty-.42,Z+.71),(tx+.80,ty+.42,Z+.75),.012)
for sx in(-1,1):
    for sy in(-1,1): sweep('A','noir',[(tx+sx*.68,ty+sy*.32,Z+.71),(tx+sx*.74,ty+sy*.36,Z)],.016,8)
for q,r in(((-.40,-.60),pi),((.40,-.60),pi),((-.40,.60),0),((.40,.60),0)): chair('A',tx+q[0],ty+q[1],Z,r,'linvert')
solid('A',tx-.8,ty-.45,tx+.8,ty+.45,0,.8)
for dx in(-.42,.42): pendant('A',tx+dx,ty,Z+1.62,cA,.15,'noir',26)
ph('A','ceramic_vase_02',(tx,ty,Z+.75),0,.8);ph('A','potted_plant_04',(tx+.28,ty+.05,Z+.75),0,.7)
kitchen('A',4.545,ix1,iy1,Z,cA-Z,'laquev','W')
for q in((4.1,4.05),(3.9,.9),(5.2,.9),(7.0,3.6),(5.3,5.65),(6.9,5.65),(1.2,4.0),(1.2,5.0),(1.2,6.1)): spot('A',*q,cA,10)
# chambre
bed('A',ix0+.14+1.0,1.62,Z,pi/2,1.4,2.0,'linblanc');solid('A',ix0,.90,ix0+2.1,2.34,0,.6)
nightstand('A',.55,.66,Z);nightstand('A',.55,2.56,Z)
wardrobe('A',ix0,2.86,2.30,3.46,Z,2.4,4) ;box('A','mur',(ix0,2.88,Z+2.4),(2.30,3.46,cA),skip='BN')
pic('A','art2',(3.25,1.9,Z+1.55),.62,.86,'W');rug('A','teddy',2.2,.95,3.1,2.4,Z);spot('A',2.6,.8,cA,8);spot('A',2.6,2.5,cA,8)
# entrée + cellier
box('A','chene',(1.56,4.66,Z+.76),(2.06,5.42,Z+.80),skip='E');box('A','chene',(1.58,4.66,Z+.34),(2.06,4.69,Z+.76),skip='E');box('A','chene',(1.58,5.39,Z+.34),(2.06,5.42,Z+.76),skip='E');solid('A',1.56,4.66,2.06,5.42,.34,.85)
soft('A','linocre',(1.8,5.04,Z+.825),(.44,.70,.06),.025,.006,10)
box('A','chene',(2.035,4.7,Z+1.85),(2.06,5.40,Z+1.97),skip='E')
for i,y in enumerate((4.84,5.05,5.26)): 
    sweep('A','noir',[(2.04,y,Z+1.9),(1.97,y,Z+1.89),(1.96,y,Z+1.94)],.006,8)
rbox('A','blanc',(.36,6.06,Z+.35),(.96,6.66,Z+1.19),.015);sweep('A','chrome',[(.66+.17*math.cos(a),6.05,Z+.80+.17*math.sin(a)) for a in np.linspace(0,2*pi,29)],.02,8)
poly('A','verrenoir',(.66,6.049,Z+.80),(1,0,0),(0,0,1),[(.155*math.cos(a),.155*math.sin(a)) for a in np.linspace(0,2*pi,24,endpoint=False)])
for h in(1.25,1.65,2.05): box('A','chene',(ix0,6.33,Z+h),(2.06,iy1,Z+h+.025),skip='WEN')
ph('A','wicker_basket_01',(.65,6.5,Z+1.275),0,1);ph('A','wicker_basket_01',(1.2,6.5,Z+1.675),0,1);ph('A','cardboard_box_01',(1.7,6.48,Z+1.275),0,.8);solid('A',ix0,6.05,1.0,iy1,.3,2.2)
pic('A','art3',(1.35,3.55,Z+1.55),.86,.6,'N')

# ==================== 2e ÉTAGE + COMBLES : T3 duplex ====================
Z=zB
HOLE=(3.42,1.15,4.53,3.79)
shell('B',Z,cB,S=S2,Wo=W2,No=N2,mS=[(ix0,ix1,'mur')],mW=[(t,3.62,'pierre'),(3.62,5.45,'mur'),(5.54,iy1,'zellige')],mN=[(ix0,2.06,'mur'),(2.15,4.45,'zellige'),(4.54,ix1,'mur')],mE=[(t,3.71,'mur'),(3.80,iy1,'teinte')])
core('B',cB,0)
wall('B',ix0,5.45,2.06,5.54,Z,cB,op=[(1.25,1.97,Z,Z+2.0)],neg='mur',pos='mur',ends=None)
wall('B',4.45,3.71,ix1,3.80,Z,cB,neg='mur',pos='mur',ends='mur')
wall('B',4.45,3.80,4.54,4.55,Z,cB,op=[(3.86,4.54,Z,Z+2.0)],neg='mur',pos='mur',ends=None)
floor('B','parquet',ix0,iy0,ix1,4.6);floor('B','parquet',4.5,4.6,ix1,iy1);floor('B','granit',ix0,4.6,4.5,iy1);F('B',ix0,.2,ix1,iy1)
for a in((ix0,iy0,3.42,4.55),(4.53,iy0,ix1,3.71),(3.42,iy0,4.53,1.15),(3.42,3.79,4.53,4.55),(4.54,3.80,ix1,iy1),(ix0,4.55,2.06,5.45),(ix0,5.54,2.06,iy1),(2.15,4.64,4.45,iy1)): ceil('B','plafond',*a,cB)
# rive de trémie
x0,y0,x1,y1=HOLE
for o,U,w in(((x0,y1,cB),(0,-1,0),y1-y0),((x1,y0,cB),(0,1,0),y1-y0),((x0,y0,cB),(1,0,0),x1-x0),((x1,y1,cB),(-1,0,0),x1-x0)): 
    rect('B','chene',(o[0]+U[0]*w,o[1]+U[1]*w,o[2]),tuple(-c for c in U),(0,0,1),w,zC-cB+.0)
frenchdoor('B','ba',1.26,2.30,Z,7.26);frenchdoor('B','bb',5.86,6.98,Z,7.26)
curtains('B',1.26,2.30,Z,Z+2.08);curtains('B',5.86,6.98,Z,Z+2.08)
# porte vitrée d'entrée, fenêtre WC, fenêtre nord
windowfix('B','W',4.70,5.40,Z,7.30,.12);box('B','chene',(.09,4.76,Z+.06),(.15,5.34,Z+.75),skip='');sweep('B','noir',[(.15,5.33,Z+1.02),(.20,5.33,Z+1.02),(.20,5.21,Z+1.02)],.01,8)
windowfix('B','W',5.80,6.55,6.14,7.30,.12,bars=True);windowfix('B','N',6.07,7.17,5.95,7.07,DP-.13)
box('B','chene',(6.05,iy1-.03,5.93),(7.19,DP-.16,5.95),skip='N')
door('B','b1','x',2.35,3.07,4.595,Z,2.0,0,86);door('B','b2','x',1.25,1.97,5.495,Z,2.0,0,-60 if 0 else 86);door('B','b3','y',3.86,4.54,4.495,Z,2.0,0,-86)
bath('B',Z,cB,toilet=False)
# WC
wc('B',.95,iy1-.36,Z,0);box('B','zellige',(.62,iy1-.12,Z),(1.28,iy1,Z+1.08),skip='NB');box('B','chene',(.61,iy1-.135,Z+1.08),(1.29,iy1,Z+1.105),skip='N');box('B','blanc',(.88,iy1-.127,Z+.93),(1.02,iy1-.12,Z+1.02),skip='N');solid('B',.75,6.0,1.15,iy1,0,.6);spot('B',1.2,6.0,cB,8)
box('B','chene',(1.78,6.05,Z+.78),(2.06,6.45,Z+.82),skip='E');loft('B','ceram',[(1.92,6.25,Z+.82,.09,.14,3),(1.92,6.25,Z+.93,.125,.18,3),(1.92,6.25,Z+.93,.115,.17,3),(1.92,6.25,Z+.85,.08,.12,3)],32);tap('B',2.0,6.25,Z+.82,.3,.1) if False else sweep('B','laiton',[(2.06,6.25,Z+1.05),(1.95,6.25,Z+1.05),(1.93,6.25,Z+1.03)],.01,8);solid('B',1.78,6.05,2.06,6.45)
# escalier central
n=13;rh=(zC-zB)/n;g=.22;sx0,sx1=3.55,4.40
for i in range(1,n):
    y=1.15+(i-1)*g;zt=Z+i*rh
    rbox('B','chene',(sx0+.012,y-.025,zt-.045),(sx1-.012,y+g+.012,zt),.006)
for x in(sx0,sx1-.012):
    a=(1.15-.04,Z);b=(1.15+12*g+.0,zC)
    pts=[(1.10,Z),(1.36,Z),(1.15+12*g,zC-.26),(1.15+12*g,zC-.0),(1.15+11.7*g,zC-.0),(1.10,Z+.20)]
    for s,xx in((1,x+.012),(-1,x)): 
        if s>0: poly('B','noir',(xx,0,0),(0,1,0),(0,0,1),pts,lm=.6)
        else: poly('B','noir',(xx,0,0),(0,-1,0),(0,0,1),[(-p,q) for p,q in pts][::-1],lm=.6)
    for p,q in zip(pts,pts[1:]+pts[:1]):
        A=V((x,p[0],p[1]));B=V((x,q[0],q[1]));L=(B-A).length
        rect('B','noir',tuple(A),(1,0,0),tuple(B-A),.012,L,lm=.5) if False else patches.append(dict(zone='B',mat='noir',P=[tuple(A),tuple(A+V((.012,0,0))),tuple(B+V((.012,0,0))),tuple(B)],T=[(0,2,1),(0,3,2)],uv=[(0,0)]*4,l=[(0,0),(.012,0),(.012,L),(0,L)],w=.012,h=L,lm=.5,grp=''))
floors.append([sx0-.04,1.13,sx1+.04,3.80,zB,zC,'y'])
# claire-voie chêne côté cuisine, du sol au plafond ; main courante côté salon
for k in range(19):
    y=1.17+k*.14
    box('B','chene',(4.46,y,Z+.0),(4.50,y+.04,cB if k<0 else zC+.95),skip='B',lm=.5)
solids.append([4.42,1.13,4.52,3.80,Z,zC+1])
solids.append([3.44,1.45,3.52,3.80,Z,Z+2.0])
hr=[(sx0-.03,1.17,Z+.98),(sx0-.03,1.15+12*g,zC+.93)]
sweep('B','chene',hr,.021,12)
for i in(1,4,7,10,12): y=1.15+(i-.5)*g;sweep('B','noir',[(sx0-.03,y,Z+i*rh-.1),(sx0-.03,y,Z+.98+(y-1.17)/(12*g)*(zC-zB))],.008,6)
for off in(.3,.6): sweep('B','noir',[(sx0-.03,1.17+.05,Z+off+.02),(sx0-.03,1.15+12*g,zC-.05+off)],.004,6)
# salon
sofa('B',ix0+.48,1.78,Z,pi/2,2.0,'sofa2',('tartan','teddy'),.90)
rug('B','teddy',1.05,.75,2.95,2.75,Z);ph('B','coffee_table_round_01',(1.85,1.78,Z+.02),.3,.62);solid('B',1.5,1.45,2.2,2.1,0,.5)
ph('B','wooden_bowl_01',(1.85,1.8,Z+.325),1.1,.8)
ph('B','modern_arm_chair_01',(2.85,.95,Z),pi/2+pi+.0 if 0 else -pi/2-.35,.82);solid('B',2.5,.62,3.2,1.3,0,.8)
# poêle à bois sur conduit existant
px,py=2.62,3.02
lathe('B','granit' if 0 else 'plan',[(.44,0),(.44,.014),(.0001,.014)],(px,py,Z),40)
lathe('B','fonte',[(.21,.014),(.23,.03),(.23,.12),(.245,.13),(.245,1.08),(.235,1.10),(.10,1.105)],(px,py,Z),40)
fa=[(px+.249*math.sin(a),py-.249*math.cos(a)) for a in np.linspace(-1.0+(-.5),1.0-.5,15)]
def curved(zone,m,pp,z0,z1,sm=True):
    vs=[(x,y,z) for z in np.linspace(z0,z1,5) for x,y in pp];N=len(pp);add(zone,m,vs,[(j*N+i,j*N+i+1,j*N+N+i+1,j*N+N+i) for j in range(4) for i in range(N-1)])
curved('B','verrenoir',fa,Z+.42,Z+.92)
ff=[(px+.251*math.sin(a),py-.251*math.cos(a)) for a in np.linspace(-1.2,.2,18)]
vs=[];N=18
for j in range(7):
    for i,(x,y) in enumerate(ff):
        fl=(.10+.20*abs(math.sin(i*1.3+.4))*math.sin(math.pi*i/(N-1))+.05*math.sin(i*2.9))*math.sin(math.pi*i/(N-1))**.4;vs.append((x,y,Z+.47+max(.01,fl)*j/6))
add('B','feu',vs,[(j*N+i,j*N+i+1,j*N+N+i+1,j*N+N+i) for j in range(6) for i in range(N-1)])
for q in(-.12,0.02,.12): sweep('B','ecorce',[(px-.17+q*.4,py-.17+q,Z+.455),(px+.02+q*.4,py-.255+q*.1,Z+.47)],.028,8)
light('point',(px-.22,py-.42,Z+.6),.10,9,(1,.45,.18))
sweep('B','fonte',[(px,py,Z+1.1),(px,py,cB)],.075,24);sweep('C','fonte',[(px,py,zC),(px,py,rz_(px))],.075,24);lathe('B','fonte',[(.13,-.012),(.13,0)],(px,py,cB),28);lathe('C','fonte',[(.12,0),(.12,.012),(.08,.012)],(px,py,zC),28)
solid('B',px-.28,py-.28,px+.28,py+.28)
ph('B','wicker_basket_02',(3.10,3.30,Z),.3,1.5)
for i in range(7): 
    a=i*.9;sweep('B','ecorce',[(3.10+.05*math.cos(a),3.30+.05*math.sin(a),Z+.12),(3.10+.09*math.cos(a+.3),3.30+.09*math.sin(a+.3),Z+.46)],.032,8)
solid('B',2.95,3.12,3.28,3.5,0,.5)
lx,ly=.55,.55;lathe('B','noir',[(.14,0),(.14,.015),(.012,.025),(.011,1.36)],(lx,ly,Z),24);lathe('B','lampe',[(.20,1.30),(.13,1.55)],(lx,ly,Z),30);light('point',(lx,ly,Z+1.42),.08,14);solid('B',.35,.35,.75,.75)
# console entrée
ph('B','modern_wooden_cabinet',(ix0+.26,3.72,Z),pi/2,.45);solid('B',ix0,3.15,ix0+.36,4.3,0,.4) ;ph('B','ceramic_vase_01',(ix0+.2,3.55,Z+.305),0,.8);ph('B','ceramic_vase_02',(ix0+.2,3.85,Z+.305),0,.7);pic('B','art1',(ix0,3.98 if 0 else 4.0,Z+1.35),.62,.44,'E')
coats('B',.5,1.15,5.45,Z)
# cuisine + repas
kitchen('B',4.55,ix1,3.71,Z,cB-Z,'laque','E')
tx,ty=6.25,1.50
rbox('B','chene',(tx-.72,ty-.42,Z+.71),(tx+.72,ty+.42,Z+.75),.012)
for sx in(-1,1):
    for sy in(-1,1): sweep('B','noir',[(tx+sx*.6,ty+sy*.32,Z+.71),(tx+sx*.66,ty+sy*.36,Z)],.016,8)
for q,r in(((-.36,-.60),pi),((.36,-.60),pi),((-.36,.60),0),((.36,.60),0)): chair('B',tx+q[0],ty+q[1],Z,r,'linocre')
solid('B',tx-.72,ty-.42,tx+.72,ty+.42,0,.8);pendant('B',tx,ty,Z+1.42,cB,.19,'laquev',34)
ph('B','ceramic_vase_02',(tx,ty,Z+.75),0,.8);ph('B','potted_plant_01',(7.30,.72,Z),1.1,.95,.12);solid('B',7.1,.5,7.6,.95)
pic('B','art2',(ix1,1.55,Z+1.42),.95,.66,'W')
for q in((5.2,2.6),(6.9,2.6),(5.0,.8),(2.0,.8),(1.0,4.1),(3.0,4.1),(1.2,5.0)): spot('B',*q,cB,8)
# chambre nord
bed('B',ix1-.14-1.0,4.96,Z,-pi/2,1.4,2.0,'linblanc');solid('B',ix1-2.1,4.24,ix1,5.68,0,.6)
nightstand('B',7.44,4.02,Z);nightstand('B',7.44,5.90,Z)
wardrobe('B',4.545,6.08,5.95,iy1,Z,cB-Z-.02,3);pic('B','art3',(4.54,5.3,Z+1.4),.8,.56,'E')
curtains_n=None
spot('B',5.1,4.9,cB,8);spot('B',5.1,5.7,cB,7)
# ---------- combles ----------
Z=zC;kx0,kx1=1.15,6.85;kh=rz_(kx0)
def gab(m,yy,face,holes,U):
    # pignon intérieur
    xs=[(kx0,Z),(kx1,Z),(kx1,rz_(kx1)),(4,ridge),(kx0,rz_(kx0))]
    if U>0: poly('C',m,(0,yy,0),(1,0,0),(0,0,1),xs,holes) 
    else: poly('C',m,(0,yy,0),(-1,0,0),(0,0,1),[(-a,b) for a,b in xs][::-1],[[(-a,b) for a,b in h][::-1] for h in holes])
a,b,c,d=NC;gab('mur',iy1,'S',[[(a,c),(b,c),(b,d),(a,d)]] if 0 else [[(a,c+.001),(b,c+.001),(b,d),(a,d)]],1)
a,b,c,d=LUC;gab('mur',iy0,'N',[[(a,c),(b,c),(b,d),(a,d)]],-1)
def reveal(a,b,z0,z1,y0,y1):
    rect('C','chene',(a,y1,z0),(0,-1,0),(0,0,1),y1-y0,z1-z0);rect('C','chene',(b,y0,z0),(0,1,0),(0,0,1),y1-y0,z1-z0)
    rect('C','chene',(a,y1,z1),(1,0,0),(0,-1,0),b-a,y1-y0);rect('C','chene',(a,y0,z0),(1,0,0),(0,1,0),b-a,y1-y0)
reveal(*LUC,0,iy0);reveal(*NC,iy1,DP)
windowfix('C','S',*LUC,.12);windowfix('C','N',NC[0],NC[1],NC[2],NC[3],DP-.12);box('C','chene',(4.36,DP-.16,Z+.05),(4.94,DP-.09,Z+.75),skip='')
solids.append([ix0,iy1-.02,ix1,DP,Z,ridge]);solids.append([ix0,0,ix1,iy0+.02,Z,ridge]);solids.append([0,0,kx0+.05,DP,Z,ridge]);solids.append([kx1-.05,0,W,DP,Z,ridge])
x0,y0,x1,y1=HOLE
rect('C','parquet',(kx0,iy0,Z),(0,1,0),(-1,0,0),0,0) if False else None
for a in((kx0,iy0,x0,iy1),(x1,iy0,kx1,iy1),(x0,iy0,x1,y0),(x0,y1,x1,iy1)): floor('C','parquet',*a,rot=True);F('C',*a)
for s in(-1,1):
    k=math.hypot(1,sl);L=(4-kx0)*k;ex=kx0 if s<0 else kx1;wd=iy1-iy0
    # sous-face rampant : normale vers le bas
    U=V((0,1,0)) if s<0 else V((0,-1,0));Vv=V((-s,0,sl)).normalized();o=V((ex,iy0 if s<0 else iy1,kh))
    hs=[]
    for a,b,xa,xb in VEL:
        v0,v1=(4-kx0-xb)*k,(4-kx0-xa)*k;u0,u1=(a-iy0,b-iy0) if s<0 else (iy1-b,iy1-a);hs.append((u0,v0,u1,v1))
        # tableaux de velux
        T=.36;nz=V((s*sl,0,1)).normalized()*T
        P=[o+U*u+Vv*v for u,v in((u0,v0),(u1,v0),(u1,v1),(u0,v1))]
        for i in range(4):
            A,B=P[i],P[(i+1)%4];q=[A,B,B+nz,A+nz];w=(B-A).length
            nn=(B-A).cross(nz);cen=sum(P,V((0,0,0)))/4;fl=nn.dot(cen-A)<0
            patches.append(dict(zone='C',mat='blanc',P=[tuple(p) for p in q],T=[(0,2,1),(0,3,2)] if fl else [(0,1,2),(0,2,3)],uv=[(0,0)]*4,l=[(0,0),(w,0),(w,T),(0,T)],w=w,h=T,lm=1,grp='toitint'))
            m1=A+nz*.92;m2=B+nz*.92;sweep('CT','chene',[tuple(m1),tuple(m2)],.035,4)
        specials.append(dict(kind='glass',zone='C',P=[tuple(p+nz*.95) for p in P]))
    rect('C','lambris',tuple(o),tuple(U),tuple(Vv),wd,L,hs,grp='toitint',rot=False)
    # murets de rive avec rangements
    if s<0: rect('C','mur',(kx0,iy0,Z),(0,1,0),(0,0,1),wd,kh-Z)
    else: rect('C','mur',(kx1,iy1,Z),(0,-1,0),(0,0,1),wd,kh-Z)
    n=6
    for i in range(n):
        y=iy0+.15+i*(wd-.3)/n;w=(wd-.3)/n-.006
        if s<0: box('C','chene',(kx0,y,Z+.05),(kx0+.018,y+w,Z+.62),skip='W')
        else: box('C','chene',(kx1-.018,y,Z+.05),(kx1,y+w,Z+.62),skip='E')
    # pannes apparentes
    px_=4+s*1.55;zb=rz_(px_);box('C','chenefonce',(px_-.07,iy0,zb-.13),(px_+.07,iy1,zb+.02),skip='TNS',grp='toitint')
box('C','chenefonce',(3.93,iy0,ridge-.11),(4.07,iy1,ridge),skip='TNS',grp='toitint')
# garde-corps trémie
def guard(p,q):
    L=math.dist(p,q);sweep('C','chene',[(*p,Z+.95),(*q,Z+.95)],.021,12);n=int(L/.11)
    for i in range(n+1): 
        r=i/n;x,y=p[0]+(q[0]-p[0])*r,p[1]+(q[1]-p[1])*r;sweep('C','noir',[(x,y,Z),(x,y,Z+.94)],.012 if i in(0,n) else .006,6)
guard((x0-.03,y1),(x0-.03,y0-.03));guard((x0-.03,y0-.03),(x1+.03,y0-.03));
solids+= [[x0-.07,y0-.08,x0+.0,y1,Z,Z+1],[x0-.07,y0-.08,x1+.05,y0-.0,Z,Z+1],[x1,y0,x1+.06,y1,Z,Z+1]]
# dortoir nord : deux lits bas sous rampants
bed('C',1.72,5.35,Z,0,.9,1.95,'linvert',head=False,low=.14);bed('C',6.28,5.35,Z,0,.9,1.95,'linocre',head=False,low=.14)
solid('C',1.2,4.35,2.2,iy1,0,.9);solid('C',5.8,4.35,6.8,iy1,0,.9)
rug('C','teddy',2.75,4.6,5.2,6.2,Z)
for x in(2.45,5.55): rbox('C','chene',(x-.17,6.2,Z),(x+.17,6.55,Z+.36),.01);lathe('C','ceram',[(.05,0),(.065,.05),(.05,.1),(.015,.13)],(x,6.38,Z+.36),20);lathe('C','lampe',[(.09,.13),(.065,.27)],(x,6.38,Z+.36),24);light('point',(x,6.38,Z+.57),.05,6)
solid('C',2.25,6.2,2.65,iy1);solid('C',5.35,6.2,5.75,iy1)
# coin lecture sud-est + bibliothèque basse ; coin bureau sud-ouest
[soft('C','sofa',(5.95,y,Z+.15),(1.3,.94,.30),.07,.025,14) for y in(1.05,2.02)];pillow('C','linocre',(6.35,1.0,Z+.48),.5,.5,.18,pi/2,rx=.7);pillow('C','teddy',(6.35,1.6,Z+.48),.5,.5,.18,pi/2,rx=.7);pillow('C','linvert',(6.35,2.2,Z+.48),.5,.5,.18,pi/2,rx=.7);solid('C',5.25,.6,6.8,2.5,0,.5)
rug('C','teddy',4.75,2.65,6.5,3.95,Z)
rbox('C','chene',(1.35,.50,Z+.40),(3.0,.95,Z+.44),.01)
for x in(1.4,2.92): box('C','noir',(x,.53,Z),(x+.03,.92,Z+.40))
solid('C',1.3,.45,3.0,.97,0,.5);soft('C','linvert',(2.2,1.35,Z+.09),(.6,.6,.18),.07,.02,10)
ph('C','desk_lamp_arm_01',(1.6,.72,Z+.44),2.4,.62);ph('C','potted_plant_04',(2.75,.72,Z+.44),0,.9);ph('C','wicker_basket_02',(3.1,2.6,Z),0,1.3)
random.seed(9)
x=1.95
for i in range(9):
    w=random.uniform(.02,.04);h=random.uniform(.17,.25);box('C',random.choice(['bleu','rouge','laquev','laque','linocre','joint']),(x,.60,Z+.44),(x+w,.60+.17,Z+.44+h));x+=w+.002
for q in((3.0,4.0),): pass
for y in(1.6,4.6,6.0): light('point',(4,y,ridge-.2),.06,17);lathe('CT','lampe',[(.0001,-.09),(.04,-.075),(.055,-.045),(.04,-.012),(.0001,0)],(4,y,ridge-.115),18)
# étiquettes / points de vue
VIEWS=dict(
 G=[('Garage atelier',[1.2,1.0,0],[2.6,4.0,1.1])],
 A=[('Séjour',[3.75,3.95,0],[6.4,1.4,1.0]),('Cuisine et repas',[4.35,2.75,0],[6.9,6.2,1.1]),('Chambre',[2.95,.75,0],[.6,2.0,.9]),('Salle d’eau',[2.95,4.95,0],[3.4,6.6,1.1]),('Entrée',[1.0,4.9,.34],[4.0,4.0,1.2])],
 B=[('Salon et poêle',[1.2,4.0,0],[2.5,1.2,.9]),('Cuisine et repas',[4.95,.65,0],[6.7,3.2,1.0]),('Chambre',[4.85,4.0,0],[7.2,5.6,.8]),('Salle de bain',[2.95,4.95,0],[3.4,6.6,1.1])],
 C=[('Dortoir',[4.0,4.0,0],[3.9,6.6,.75]),('Coin lecture',[4.0,.75,0],[6.2,2.2,.5])])
ROOMS=[('A','Séjour, cuisine',3.34,iy0,ix1,4.55,.0),('A','',4.54,4.55,ix1,iy1,0),('A','Chambre',ix0,iy0,3.25,3.46,0),('A','Salle d’eau',2.15,4.64,4.45,iy1,0),('A','Entrée',ix0,3.55,3.34,5.45,0),('A','Cellier',ix0,5.54,2.06,iy1,0),
 ('B','Salon',ix0,iy0,3.42,4.55,0),('B','Cuisine, repas',4.53,iy0,ix1,3.71,0),('B','Chambre',4.54,3.80,ix1,iy1,0),('B','Salle de bain',2.15,4.64,4.45,iy1,0),('B','WC',ix0,5.54,2.06,iy1,0),('B','Entrée',ix0,4.55,2.06,5.45,0),
 ('C','Dortoir',kx0,3.79,kx1,iy1,0),('C','Coin lecture',4.53,iy0,kx1,3.79,0),('C','Bureau',kx0,iy0,3.42,3.79,0),
 ('G','Garage 1',ix0,iy0,3.98,4.4,0),('G','Garage 2',4.12,iy0,ix1,4.4,0),('G','Technique',ix0,4.5,3.98,iy1,0),('G','Technique',4.12,4.5,ix1,iy1,0)]
