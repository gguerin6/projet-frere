"""python3 scripts/version.py majeure|mineure|correctif [--contrat 1.1.0] [--schema 1.1.0]  : prépare un nouveau numéro (n'exporte rien)"""
from commun import *
import datetime
v=lire('version.json');a,b,c=map(int,v['modele'].split('.'));q=sys.argv[1] if len(sys.argv)>1 else ''
if q not in('majeure','mineure','correctif'): sys.exit(__doc__)
v['modele']={'majeure':f'{a+1}.0.0','mineure':f'{a}.{b+1}.0','correctif':f'{a}.{b}.{c+1}'}[q];v['date_publication']=datetime.date.today().isoformat()
for k in('contrat','schema'):
    if '--'+k in sys.argv: v[k]=sys.argv[sys.argv.index('--'+k)+1]
ecrire('version.json',v);print(v)
