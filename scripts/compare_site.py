"""Compare standalone/site à la version publiée de référence (original/artifact), octet par octet puis donnée par donnée."""
import json,os,sys
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));a,b=R+'/original/artifact/',R+'/standalone/site/'
L=lambda r:{os.path.relpath(os.path.join(d,f),r) for d,_,F in os.walk(r) for f in F}
A,B=L(a),L(b);rd=lambda p:open(p,'rb').read()
dif=[f for f in sorted(A&B) if rd(a+f)!=rd(b+f)];ko=sorted(A^B)
for f in dif:
    if f=='maison.bin':
        import numpy as np
        x,y=(np.frombuffer(rd(r+f),'u1').astype(int) for r in(a,b));e=np.abs(x-y).max() if len(x)==len(y) else 999;n=int((x!=y).sum()) if len(x)==len(y) else -1;print(f'maison.bin : {n} octet(s) différent(s) sur {len(x)}, écart maximal {e}/255');ko+=[f] if e>1 else []
    elif f=='maison.json' and json.load(open(a+f))==json.load(open(b+f)): print('maison.json : mêmes données, ordre des clés différent')
    else: ko.append(f)
print('fichiers comparés',len(A&B),'; identiques octet pour octet',len(A&B)-len(dif));print('ÉCARTS :',ko) if ko else print('FIDÈLE à la version publiée');sys.exit(bool(ko))
