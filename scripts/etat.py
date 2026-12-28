"""Ce qui a changé depuis la dernière publication (rapide, sans rien générer) : python3 scripts/etat.py"""
from commun import *
v=lire('version.json');q=max([x for x in(v['derniere_archive_source'],v['derniere_archive_integration']) if x],key=lambda s:[int(n) for n in s.split('.')],default='-');p=f'releases/{q}.json'  # la plus récente des deux archives
if not os.path.exists(R+p): sys.exit('Aucune publication enregistrée.')
P=lire(p);A,B=P['fichiers'],etat();ch=[('modifié',f) for f in B if f in A and A[f]!=B[f]]+[('ajouté',f) for f in B if f not in A]+[('supprimé',f) for f in A if f not in B]
print(f"modèle {v['modele']} ; dernière source {v['derniere_archive_source']}, dernière intégration {v['derniere_archive_integration']} ; comparé à la {q}, révision {P['revision']} -> {revision(B)}")
for k,f in ch: print(' ',k,f)
I=lire('core/data/identifiers.json')['identifiants'];n=sorted(i for i in I if I[i].get('statut')=='actif' and i not in P['identifiants']);r=[i for i in P['identifiants'] if I.get(i,{}).get('statut')!='actif']
if n: print('  identifiants ajoutés :',', '.join(n))
if r: print('  identifiants retirés :',', '.join(r))
for a in lire('core/generated/ancres.json')['ancres']:
    q=P['ancres'].get(a['id'])
    if q and q!=a['position']: print('  ancre déplacée :',a['id'],q,'->',a['position'])
if not ch: print('  rien n’a changé')
elif v['modele']==P['version']: print('  -> choisir un nouveau numéro (scripts/version.py) avant tout export')
