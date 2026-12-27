"""Marche simulée sur core/generated/navigation.json : depuis chaque entrée, quelles pièces peut-on atteindre ?
Même règle que l'application d'origine (rayon 20 cm, obstacle si entre 36 cm et 1,50 m au-dessus du sol). Portes ouvrables."""
import json,os,sys,collections
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/core/generated/'
L=lambda n:json.load(open(R+n+'.json'))
N,P,E=L('navigation'),L('pieces')['pieces'],L('entrees')['entrees'];r=.20;p=.05
def sol(x,y,z):
    h=None
    for s in N['surfaces']:
        a,b,c,d=s['rect']
        if a<=x<=c and b<=y<=d:
            q=s['z'] if s['type']=='plat' else s['z']+(s['z_arrivee']-s['z'])*min(1,max(0,(c-x)/(c-a)))
            if q<=z+.45 and (h is None or q>h): h=q
    return h
OB=[o['boite'] for o in N['obstacles']]
def libre(x,y,z): return not any(x+r>o[0] and x-r<o[2] and y+r>o[1] and y-r<o[3] and o[4]<z+1.5 and o[5]>z+.36 for o in OB)
def explorer(x,y,z):
    z=sol(x,y,z+.1);assert z is not None and libre(x,y,z),('départ impossible',x,y,z)
    vu={};f=collections.deque([(round(x/p),round(y/p),z)]);vu[(round(x/p),round(y/p),round(z*2))]=1;pts=[]
    while f:
        i,j,z=f.popleft();pts.append((i*p,j*p,z))
        for a,b in((1,0),(-1,0),(0,1),(0,-1)):
            X,Y=(i+a)*p,(j+b)*p;h=sol(X,Y,z)
            if h is None or h<z-.9 or not libre(X,Y,h): continue
            k=(i+a,j+b,round(h*2))
            if k not in vu: vu[k]=1;f.append((i+a,j+b,h))
    return pts
zs={'rdc':0,'n1':2.9,'n2':5.8,'combles':8.72};tot=set();ko=[]
attendu={'ent-n1-terrasse':{'n1-sejour-cuisine','n1-chambre1','n1-chambre2','n1-salle-eau'},'ent-n2-nord':{'n2-sejour-cuisine','n2-entree','n2-salle-bain','n2-cellier','combles-chambre1','combles-chambre2','combles-mezzanine'},'ent-rdc-garage':{'rdc-garage','rdc-atelier','rdc-technique'}}
for e in E:
    if e['id'] not in attendu: continue
    pts=explorer(*e['interieur']);a=set()
    for q in P:
        if q['niveau']=='ext': continue
        n=sum(1 for x,y,z in pts if abs(z-zs[q['niveau']])<.2 and any(b[0]<=x<=b[2] and b[1]<=y<=b[3] for b in q['rectangles']))
        if n*p*p>.4: a.add(q['id'])
    m=attendu[e['id']]-a;x=a-attendu[e['id']];print(e['id'],'->',sorted(a));ko+=[f'{e["id"]} : {k} inatteignable' for k in m]+[f'{e["id"]} : {k} atteint à tort (logements séparés)' for k in x]
if ko: print('\n'.join(ko));sys.exit(1)
print('14 pièces atteintes depuis leurs entrées, logements bien séparés')
