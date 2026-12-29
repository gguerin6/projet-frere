"""Publication À LA DEMANDE EXPLICITE de l'utilisateur uniquement.
  python3 scripts/publier.py --complet      EXPORT COMPLET : les deux archives
  python3 scripts/publier.py --source       EXPORT SOURCE
  python3 scripts/publier.py --integration  EXPORT INTÉGRATION VILLAGE
Options : --captures (refaire les captures). Écrit dist/. Une version déjà publiée n'est jamais écrasée."""
from commun import *
import re,shutil,subprocess,zipfile,tempfile
import valider
PLAGES={z:float(m) for z,m in re.findall(r'([GABCXN])=([\d.]+)',re.search(r'^PLAGES=dict\((.*?)\)',open(R+'pipeline/lumiere.py',encoding='utf-8').read(),re.M)[1])}  # échelle des cartes, lue dans lumiere.py sans l'importer : il charge oidn
a=sys.argv[1:];SRC='--source' in a or '--complet' in a;INT='--integration' in a or '--complet' in a
if not(SRC or INT): sys.exit(__doc__)
v=lire('version.json');V=v['modele'];BAT=lire('core/data/building.json')['id'];DATE=v['date_publication']
def py(*c): print('$',*c);subprocess.run([sys.executable,*c],cwd=R,check=True)
# immuabilité : un numéro publié désigne un seul état
rel=f'releases/{V}.json';E0=etat();REV=revision(E0)
if os.path.exists(R+rel) and lire(rel)['revision']!=REV: sys.exit(f'La version {V} est déjà publiée dans un autre état. Lancer d’abord scripts/version.py.')
for k,n in((SRC,'source'),(INT,'integration')):
    if k and os.path.exists(R+f'dist/house-{n}-v{V}.zip'): sys.exit(f'dist/house-{n}-v{V}.zip existe déjà : archive immuable. Changer de version, ou la supprimer si elle n’a jamais été transmise.')
py('pipeline/donnees.py');py('scripts/identifiants.py');py('pipeline/glb.py');py('scripts/plans_svg.py');py('pipeline/indicateurs.py','--ecrit');py('scripts/inventaire_assets.py')
if '--captures' in a: py('pipeline/web.py');py('scripts/captures.py')
RES=valider.lancer(True)
if any(r['resultat']!='reussi' for r in RES): sys.exit('Publication refusée : un contrôle indispensable a échoué.')
VANT=[i for i in lire('core/generated/interactions.json')['interactions'] if i['statut']=='implemente']
CAP=dict(disponibles=['modèle GLB complet, un nœud par objet','couches et niveaux masquables','collisions simplifiées','surfaces de marche et navmesh',f'{len(VANT)} vantaux animés, toutes les portes d’entrée comprises','lumière précalculée facultative','neige en couche séparée','géoréférencement Lambert 93'],
 non_implementees=['fenêtres, volets, tiroirs et autres placards articulés','niveaux de détail (LOD)','textures compressées KTX2','luminaires allumables'])
LIM=['Intérieur : projet d’aménagement, aujourd’hui seules les dalles béton existent','Cotes extérieures à 10–40 cm près','Petite fenêtre nord du 1er : position et taille supposées','Poteaux et porteurs intérieurs inconnus','Points à vérifier avant travaux : core/data/validations.json','Non testé dans le village ni sur un vrai téléphone']
def manifeste(typ,L,**k):
    F=[dict(chemin=n,taille=os.path.getsize(p),sha256=sha(p)) for n,p in sorted(L.items())];g=hashlib.sha256(''.join(f"{f['sha256']}  {f['chemin']}\n" for f in sorted(F,key=lambda f:f['chemin'].encode())).encode()).hexdigest()
    G=lambda n:lire(f'core/generated/{n}.json')
    return dict(schema='manifest/1.0.0',type_archive=typ,batiment=BAT,version_modele=V,version_schema=v['schema'],version_contrat=v['contrat'],date_publication=DATE,revision_modele=REV,revision_git=None,
     empreinte_globale=g,empreinte_methode='sha256 des lignes « sha256, deux espaces, chemin » triées par chemin ; manifest.json est exclu de la liste',formats=sorted({f['chemin'].rsplit('.',1)[-1] for f in F}),unites='metre',
     repere='voir data/repere.json' if typ=='integration' else 'voir core/generated/repere.json',boite_englobante=G('repere')['boite_complete'],niveaux=[n['id'] for n in G('niveaux')['niveaux']],ancres=[x['id'] for x in G('ancres')['ancres']],capacites=CAP,limitations=LIM,migrations=[m['vers'] for m in lire('integration/open-world/migrations/index.json')['migrations']],validations=RES,**k,fichiers=F)
def zipper(nom,L):
    f=R+f'dist/{nom}.zip';os.makedirs(R+'dist',exist_ok=True)
    with zipfile.ZipFile(f,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for n,p in sorted(L.items()):
            i=zipfile.ZipInfo(f'{nom}/{n}',(*map(int,DATE.split('-')),0,0,0));i.external_attr=0o644<<16;i.compress_type=zipfile.ZIP_STORED if n.endswith(('.jpg','.webp','.npz','.png')) else zipfile.ZIP_DEFLATED;z.writestr(i,open(p,'rb').read())
    # relecture : décompression dans un dossier neuf, puis vérificateur indépendant (Node)
    with tempfile.TemporaryDirectory() as t:
        with zipfile.ZipFile(f) as z: assert z.testzip() is None;z.extractall(t)
        q=subprocess.run(['node',R+'integration/open-world/outils/verifier.mjs',f'{t}/{nom}'],capture_output=True,text=True);print(q.stdout+q.stderr)
        if q.returncode: os.remove(f);sys.exit('Archive refusée par le vérificateur.')
    print(f"dist/{nom}.zip  {os.path.getsize(f)/1e6:.1f} Mo  sha256 {sha(f)}");return f
C=R+'.cache/publication/';shutil.rmtree(C,ignore_errors=True);os.makedirs(C)
def tmp(n,d): p=C+n;json.dump(d,open(p,'w',encoding='utf-8',newline='\n'),ensure_ascii=False,indent=1);return p
if INT:
    O='integration/open-world/';L={}
    for n in('README.md','INTEGRATION.md','UPDATE.md','PROMPTS.md','LICENCES.md'): L[n]=R+O+n
    L['CHANGELOG.md']=R+'CHANGELOG.md'
    for f in fichiers(O+'outils',O+'examples',O+'migrations'): L[f[len(O):]]=R+f
    for n in('house','house-collisions','house-navmesh'): L[f'models/{n}.glb']=R+f'exports/{n}.glb'
    for z in 'GABCXN': L[f'assets/lightmaps/L{z}.webp']=R+f'core/lighting/L{z}.webp'
    for f in fichiers('core/generated'): L['data/'+os.path.basename(f)]=R+f
    for n in('building','integration','identifiers'): L[f'data/{n}.json']=R+f'core/data/{n}.json'
    for f in fichiers('core/schemas'): L['schemas/'+os.path.basename(f)]=R+f
    for f in fichiers('screenshots'): L[f]=R+f
    for f in fichiers('docs/plans'): L['plans/'+os.path.basename(f)]=R+f
    L['contract.json']=tmp('contract.json',dict(schema='contract/1.0.0',batiment=dict(id=BAT,nom=lire('core/data/building.json')['nom']),versions=dict(modele=V,schema=v['schema'],contrat=v['contrat']),formats=['glTF 2.0 binaire (GLB)','JSON','WebP (cartes de lumière)'],
      unites='metre',repere=dict(modele='droitier, Y vers le haut, X=est, Z=sud, origine à l’angle sud-ouest de la maçonnerie au sol du garage',donnees='droitier, Z vers le haut, x=est, y=nord ; conversion X=x, Y=z, Z=-y',rotations='degrés, sens trigonométrique vu de dessus',detail='data/repere.json'),
      modeles=dict(maison='models/house.glb',collisions='models/house-collisions.glb',navmesh='models/house-navmesh.glb'),
      noeuds=dict(regle='nom du nœud = identifiant permanent, répété dans extras.id',hierarchie='batiment > niveau > niveau_categorie (couche) > objet > partie',animations='« ouvrir:<objet> », de fermé à ouvert ; pose du fichier = tout fermé, état par défaut dans interactions.json'),
      lumiere=dict(description='Facultative. Éclairement précalculé de jour : E = π × échelle de la carte × valeur linéaire',echelles={f'L{z}':m for z,m in PLAGES.items()},cartes={f'L{z}':f'assets/lightmaps/L{z}.webp' for z in 'GABCXN'},uv='TEXCOORD_1 ; la carte est nommée dans primitive.extras.lightmap',sommets='attribut _LUMIERE (u8 normalisé) : E = π × 4 × v²'),
      donnees={k:f'data/{k}.json' for k in('repere','ancres','entrees','interactions','navigation','couches','objets','pieces','niveaux','ouvertures','escaliers','murs','matieres','lumieres','building','integration','identifiers')},
      identifiants=dict(registre='data/identifiers.json',garantie='jamais réattribués ; un retrait est signalé avec ses remplaçants'),stabilite=dict(garanti=['identifiant du bâtiment','origine et axes','noms de nœuds','structure des fichiers data/*.json','chemins listés ici'],non_garanti=['nombre de triangles et de matières','textures','identifiants marqués « supprime »','dimensions et positions : comparer avec outils/comparer.mjs']),
      regles_de_version=dict(contrat_majeur='origine, axes, unités, format, entrée ou champ supprimés',contrat_mineur='champ ou fichier ajouté',modele='toute publication ; majeure si l’enveloppe ou les ancres bougent'),dependances=dict(execution='aucune',outils='Node.js 18 ou plus',extensions_gltf=['KHR_materials_emissive_strength (facultative)']),capacites=CAP))
    L['validation/rapport.json']=tmp('rapport.json',dict(version=V,automatiques_executes=RES,a_executer_dans_le_village=lire(O+'tests-village.json')))
    L['manifest.json']=None;del L['manifest.json'];M=manifeste('integration',L,notes='CHANGELOG.md (cumulatif)');L['manifest.json']=tmp('manifest-i.json',M);zipper(f'house-integration-v{V}',L);v['derniere_archive_integration']=V
if SRC:
    v['derniere_archive_source']=V
ecrire('version.json',v);os.makedirs(R+'releases',exist_ok=True)
ecrire(rel,dict(version=V,date=DATE,revision=REV,fichiers=E0,identifiants=[i for i,q in lire('core/data/identifiers.json')['identifiants'].items() if q['statut']=='actif'],ancres={x['id']:x['position'] for x in lire('core/generated/ancres.json')['ancres']}))
if SRC:
    L={f:R+f for f in fichiers('CLAUDE.md','README.md','HANDOVER.md','CHANGELOG.md','TODO.md','PROMPTS.md','version.json','package.json','package-lock.json','requirements.txt','.gitignore','original','core','pipeline','standalone/src','standalone/vendor','assets','integration','scripts','docs','tests','screenshots','releases')}
    M=manifeste('source',L);L['manifest.json']=tmp('manifest-s.json',M);zipper(f'house-source-v{V}',L)
print('Terminé. Révision',REV)
