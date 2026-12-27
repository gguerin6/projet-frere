"""Ce qui a changé depuis la dernière publication (rapide, sans rien générer) : python3 scripts/etat.py"""
from commun import *
v=lire('version.json');p=f"releases/{v['derniere_archive_source'] or v['derniere_archive_integration'] or '-'}.json"
if not os.path.exists(R+p): sys.exit('Aucune publication enregistrée.')
P=lire(p);A,B=P['fichiers'],etat();ch=[('modifié',f) for f in B if f in A and A[f]!=B[f]]+[('ajouté',f) for f in B if f not in A]+[('supprimé',f) for f in A if f not in B]
print(f"modèle {v['modele']} ; dernière source {v['derniere_archive_source']}, dernière intégration {v['derniere_archive_integration']} ; révision {P['revision']} -> {revision(B)}")
for k,f in ch: print(' ',k,f)
I=lire('core/data/identifiers.json')['identifiants'];n=sorted(set(I)-set(P['identifiants']));r=[i for i in P['identifiants'] if I.get(i,{}).get('statut')!='actif']
if n: print('  identifiants ajoutés :',', '.join(n))
if r: print('  identifiants retirés :',', '.join(r))
for a in lire('core/generated/ancres.json')['ancres']:
    q=P['ancres'].get(a['id'])
    if q and q!=a['position']: print('  ancre déplacée :',a['id'],q,'->',a['position'])
if not ch: print('  rien n’a changé')
elif v['modele']==P['version']: print('  -> choisir un nouveau numéro (scripts/version.py) avant tout export')
