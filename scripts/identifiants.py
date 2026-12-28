"""Registre des identifiants permanents (core/data/identifiers.json).
  python3 scripts/identifiants.py            contrôle : échoue si un identifiant apparaît ou disparaît sans être déclaré
  python3 scripts/identifiants.py --sync     enregistre les nouveaux, marque « supprime » les absents
  python3 scripts/identifiants.py --remplace ancien nouveau[,nouveau2]   déclare un remplacement ou une division
  python3 scripts/identifiants.py --retablit id[,id2]   le même objet revient dans le modèle : il retrouve son identifiant"""
from commun import *
P='core/data/identifiers.json'
def courants():
    g=lambda n,k:lire(f'core/generated/{n}.json')[k];C={lire('core/data/building.json')['id']:('batiment','Maison')}
    for n,k,t in(('objets','objets','objet'),('niveaux','niveaux','niveau'),('pieces','pieces','piece'),('interactions','interactions','interaction'),('ancres','ancres','ancre'),('entrees','entrees','entree'),('escaliers','escaliers','objet')):
        for o in g(n,k): 
            C[o['id']]=(t,o.get('nom') or o.get('objet') or o['id']) if o['id'] not in C else C[o['id']]
    for i in lire('core/data/building.json')['ouvertures']: C.setdefault(i,('baie',i))
    for c in lire('core/generated/couches.json')['couches'].values():
        for i in c['noeuds']: C[i]=('couche',i)
    return C
def controle():
    r=lire(P)['identifiants'];C=courants();A={i for i,q in r.items() if q['statut']=='actif'};e=[]
    e+=[f'nouvel identifiant non enregistré : {i}' for i in sorted(set(C)-A) if i not in r]+[f'identifiant retiré réutilisé : {i}' for i in sorted(set(C)-A) if i in r]
    return e+[f'identifiant actif absent du modèle : {i}' for i in sorted(A-set(C))]
if __name__=='__main__':
    a=sys.argv[1:];v=lire('version.json')['modele']
    if '--remplace' in a:
        i,n=a[1],a[2].split(',');d=lire(P);d['identifiants'][i].update(statut='remplace' if len(n)==1 else 'divise',remplace_par=n,retire_en=v);ecrire(P,d);print(i,'->',n)
    elif '--retablit' in a:
        d=lire(P);C=courants()
        for i in a[1].split(','):
            q=d['identifiants'][i];assert q['statut']=='supprime' and i in C,(i,q['statut']);q.pop('retire_en',0);q.pop('remplace_par',0);q.update(statut='actif',revenu_en=v,nom=C[i][1]);print('rétabli :',i)
        ecrire(P,d)
    elif '--sync' in a:
        d=lire(P) if os.path.exists(R+P) else dict(_doc='FICHIER DE RÉFÉRENCE. Registre cumulatif : un identifiant n’est jamais effacé ni réattribué. Il est opaque : le préfixe rappelle son lieu d’origine, pas forcément l’actuel.',schema='identifiers/1.0.0',identifiants={})
        C=courants();r=d['identifiants'];n=m=0
        for i,(t,nom) in sorted(C.items()):
            if i not in r: r[i]=dict(type=t,nom=nom,depuis=v,statut='actif');n+=1
            elif r[i]['statut']!='actif': sys.exit(f'{i} a été retiré : choisir un autre identifiant')
            else: r[i]['nom']=nom
        for i,q in r.items():
            if q['statut']=='actif' and i not in C: q.update(statut='supprime',retire_en=v,remplace_par=[]);m+=1;print('retiré :',i)
        d['identifiants']=dict(sorted(r.items()));ecrire(P,d);print(n,'ajoutés,',m,'retirés,',len(C),'actifs')
    else: e=controle();print('\n'.join(e) or f'{len(courants())} identifiants actifs, registre à jour');sys.exit(bool(e))
