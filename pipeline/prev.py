"""Aperçus Cycles sans précalcul : python3 pipeline/prev.py C [indice max de vue] ; X = extérieur. Sortie : .cache/pv"""
from scene import *
import time
PV=RACINE+'/.cache/pv/';os.makedirs(PV,exist_ok=True)
sel=sys.argv[1] if len(sys.argv)>1 else 'GABC'
n=0;fs=[]
for z in sel.replace('X','').replace('P',''):
    for i,(nm,p,q,_) in enumerate(VIEWS[z]):
        if len(sys.argv)>2 and i>int(sys.argv[2]): continue
        t=time.time();f=f'{PV}{z}{i}.jpg';shot(f,(p[0],p[1],ZH[z]+p[2]+1.62),(q[0],q[1],ZH[z]+q[2]),82,40,(720,460));print(nm,round(time.time()-t));fs.append(f)
if 'X' in sel:
    for nm,p,q in(('x1',(13.5,-11,2.6),(6.5,0,5.6)),('x2',(-7,16,13),(5,3.5,6)),('x3',(12,4.5,4.4),(5,-14,4))): f=f'{PV}{nm}.jpg';shot(f,p,q,60 if nm!='x3' else 80,24,(720,460),0 if nm!='x3' else 1);fs.append(f)
s=Image.new('RGB',(1440,460*((len(fs)+1)//2)))
for i,f in enumerate(fs): s.paste(Image.open(f),(i%2*720,i//2*460))
s.save(PV+'all.jpg',quality=88)
