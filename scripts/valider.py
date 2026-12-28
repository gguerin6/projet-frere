"""Contrôles du modèle. python3 scripts/valider.py [--complet]   (--complet ajoute GLB, navigation et tests)"""
from commun import *
import jsonschema,math,subprocess
RES=[]
def test(nom,f):
    try: r=f();RES.append(dict(controle=nom,resultat='reussi',detail=r if isinstance(r,str) else ''))
    except (AssertionError,Exception) as e: RES.append(dict(controle=nom,resultat='echec',detail=f'{type(e).__name__} : {e}'[:600]))
    q=RES[-1];print('OK   ' if q['resultat']=='reussi' else 'ÉCHEC',nom,q['detail'])
def schemas():
    n=0
    for d in('core/data','core/generated'):
        for f in sorted(glob.glob(R+d+'/*.json')):
            s=f'core/schemas/{os.path.basename(f)[:-5]}.schema.json'
            if os.path.exists(R+s): jsonschema.validate(json.load(open(f,encoding='utf-8')),lire(s));n+=1
    return f'{n} fichiers'
def ids(): 
    from identifiants import controle,courants
    e=controle();assert not e,' ; '.join(e[:8]);return f'{len(courants())} actifs'
def repere():
    B=lire('core/data/building.json');A={a['id']:a for a in lire('core/generated/ancres.json')['ancres']};E=B['enveloppe'];assert A['anc-origine']['position']==[0,0,0];assert A['anc-angle-ne']['position'][:2]==[E['largeur'],E['profondeur']]
    b=lire('core/generated/repere.json')['boite_interieure'];assert -.05<=b[0] and -.15<=b[1] and b[3]<=E['largeur']+.05 and b[4]<=E['profondeur']+.05,b;return 'origine et angles cohérents'
def dimensions():
    B=lire('core/data/building.json');e=B['plan']['escalier'];h=(B['niveaux']['combles']['sol']-B['niveaux']['n2']['sol'])/e['hauteurs'];assert .17<=h<=.19,h
    N={n['id']:n for n in lire('core/generated/niveaux.json')['niveaux']};s=N['n1']['surface_interieure_m2'];assert abs(s-56)<4,s
    O={o['id']:o for o in lire('core/generated/objets.json')['objets']};meuble=lambda i:O[O[i]['parent']]['categorie'] in('mobilier','electromenager') # une porte de placard n'est pas un passage
    for o in lire('core/generated/interactions.json')['interactions']:
        b=o['boite_fermee'];assert b[5]-b[4]>=1.85 or 'trappe' in o['id'] or meuble(o['objet']),o['id']
    return f'marche {h*100:.2f} cm, surface utile {s} m² par étage (56 annoncés)'
def objets():
    O=lire('core/generated/objets.json')['objets'];P={p['id'] for p in lire('core/generated/pieces.json')['pieces']};I={o['id'] for o in O}
    for o in O: assert all(d>=0 for d in o['dimensions']);assert o['piece'] is None or o['piece'] in P;assert o['parent'] is None or o['parent'] in I
    v=[p for p in P if not p.startswith('ext-') and not any(o['piece']==p for o in O)];assert not v,v;return f'{len(O)} objets, {len(P)} pièces et abords'
def assets():
    m=[x['source'] for x in lire('core/generated/matieres.json')['matieres'].values() if x['source']]+[s for o in lire('core/generated/objets.json')['objets'] for s in o.get('modele_source',[])];k=[s for s in set(m) if not os.path.exists(R+s)];assert not k,k;return f'{len(set(m))} sources présentes'
def lumiere():
    from sortie import lire_geometrie,lire_lumiere,lire_portes
    G=lire_geometrie();L=lire_lumiere(G);assert all(os.path.exists(R+f'core/lighting/L{z}.webp') for z in 'GABCXN')
    P=lire_portes(G);m=[k for k in G['dyns'] if 'l' not in P.get(k,{})];assert not m,f'abords des portes à recalculer (pipeline/bake_local.py portes) : {m[:6]}'
    V=[z+str(i) for z,q in G['VIEWS'].items() for i in range(len(q))];I=[v for v in V if os.path.exists(R+f'core/lighting/photos/{v}.webp')]  # une image absente n'est pas une faute : la vue 3D reste seule
    D=lire('core/data/tours.json');f=R+'core/lighting/tours/tours.json';T=json.load(open(f,encoding='utf-8')) if os.path.exists(f) else {};Q={q['id']:q for q in D['points']};assert len(Q)==len(D['points'])
    z=[k for k,t in T.items() if k not in Q or t[:2]!=Q[k]['lieu'] or not all(os.path.exists(R+f'core/lighting/tours/{k}{e}.webp') for e in ('','-p'))];assert not z,f'vues à 360 degrés à refaire (pipeline/tours.py) : {z}'
    z=[(p['de'],p['a']) for p in D['passages'] if p['de'] not in Q or p['a'] not in Q];assert not z,z
    return f'{len(L)} maillages éclairés, {len(P)} vantaux dans leurs deux positions, {len(I)} images calculées pour {len(V)} points de vue, {len(T)} vues à 360 degrés sur {len(Q)}'
def programme():
    """les exigences du projet restent vraies : couchages, tables, équipements, ski, vélos, voitures (docs/decisions.md, 37 à 52)"""
    U={};lieu={}
    for o in lire('core/generated/objets.json')['objets']:
        for k,v in (o.get('usage') or {}).items():
            if k in('skis','chaussures','velos'): lieu.setdefault(k,set()).add(o['piece'])
            if isinstance(v,(int,float)) and not isinstance(v,bool): k=('permanents' if o['usage']['permanent'] else 'appoint') if k=='couchages' else k;z={'n1':1,'n2':2,'combles':2}.get(o['niveau'],0);U[z,k]=U.get((z,k),0)+v
    u=lambda z,k:U.get((z,k),0);e=[];maxi=0
    for z in(1,2):
        c=u(z,'permanents')+u(z,'appoint');maxi+=c
        for k,n,m in(('lave_vaisselle','lave-vaisselle',1),('micro_ondes','micro-ondes',1),('lave_linge','lave-linge',1),('wc','WC',z),('douche','douche',1),('places_table','places à table',c),('places_salon','places au salon',u(z,'permanents'))):
            if u(z,k)<m: e.append(f'logement {z} : {u(z,k)} {n} au lieu de {m}')
    P=u(1,'permanents')+u(2,'permanents')
    if (u(1,'permanents'),u(1,'appoint'),u(2,'permanents'))!=(4,2,5): e.append(f"couchages : {u(1,'permanents')} et {u(1,'appoint')} d’appoint au 1er, {u(2,'permanents')} dans les combles, au lieu de 4, 2 et 5")
    for k,n,m in(('skis','paires de skis',maxi),('chaussures','paires de chaussures',maxi),('velos','vélos',maxi),('voitures','voitures à l’abri',2),('atelier','atelier',1),('recharge','borne de recharge',1)):
        if u(0,k)<m: e.append(f'rez-de-chaussée : {u(0,k)} {n} au lieu de {m}')
    if u(0,'lave_linge'): e.append('lave-linge dans le garage')
    if u(2,'baignoire')<1: e.append('plus de baignoire au 2e')
    if any(o['niveau']=='n2' and (o.get('usage') or {}).get('douche') for o in lire('core/generated/objets.json')['objets']): e.append('une douche est revenue au 2e')
    entree=[k for k in lire('core/lighting/vitres.json') if k[0]=='B' and 7.2<float(k.split()[1])<9.1 and float(k.split()[2])>6.6]
    if len(entree)<2: e.append('entrée du 2e : la porte et la vitre fixe ne sont plus toutes les deux en verre dépoli')
    if carreaux:=[k for k,m in lire('core/generated/matieres.json')['matieres'].items() if 'tile' in (m['source'] or '') and m['source'].split('/')[-1]!='granite_tile_03']: e.append(f'petits carreaux de retour : {carreaux}')
    aire={p['id']:p['surface_m2'] for p in lire('core/generated/pieces.json')['pieces']};petites=[f'{i} {aire[i]} m²' for i,m in(('n1-salle-eau',6.4),('n2-salle-bain',6.4),('combles-salle-eau',4.6)) if aire[i]<m]
    if petites: e.append(f'pièces d’eau de nouveau étriquées : {petites}')
    if set().union(*lieu.values())!={'rdc-abri-velos'}: e.append(f'skis, chaussures et vélos ne sont plus dans le même local : {lieu}')
    if any(b['niveau']=='rdc' for b in lire('core/data/reseaux.json')['chauffage']['boucles']): e.append('boucle de chauffage au rez-de-chaussée')
    assert not e,' ; '.join(e);return f"{P} couchages permanents, {maxi} au plus ; {u(0,'velos')} vélos et {u(0,'skis')} paires de skis dans le même local, {u(0,'voitures')} voiture{'s'*(u(0,'voitures')>1)} à l’abri et {u(0,'voitures_cour')} dans la cour, atelier"
def reseaux():
    """chaque appareil a ses arrivées (tracé à 25 cm au plus, liste dans reseaux.json), chaque pièce son air, aucun tube de chauffage sous un meuble de cuisine ou un placard"""
    N=lire('core/data/reseaux.json');O={o['id']:o for o in lire('core/generated/objets.json')['objets']};H=dict(rdc=0,n1=2.9,n2=5.8,combles=8.72);P={};e=[]
    for n,L in N['lignes'].items():
        for t,q in L:
            for a,b in zip(q,q[1:]):
                k=max(1,int(math.dist(a,b)/.1));P.setdefault(t,[]).extend([a[i]+(b[i]-a[i])*j/k+(H[n] if i==2 else 0) for i in range(3)] for j in range(k+1))
    loin=lambda p,b:math.hypot(*(max(0,b[i]-p[i],p[i]-b[i+3]) for i in range(3)))
    for i,T in N['raccordements'].items():
        if i not in O: e.append(f'{i} : objet absent');continue
        e+=[f'{i} : pas de tracé « {t} »' for t in T if min(loin(p,O[i]['boite']) for p in P[t])>.25]
    for b in N['chauffage']['boucles']:
        for o in O.values():
            m,z=o['boite'],H[b['niveau']]
            if o['niveau']==b['niveau'] and o['id'].endswith(('-vestiaire','-penderie','--colonne-froid','-lave-linge','-dressing','-etageres')) and m[2]<z+.12 and any(min(q[2],m[3])-max(q[0],m[0])>.06<min(q[3],m[4])-max(q[1],m[1]) for q in b['rects']): e.append(f"{b['id']} passe sous {o['id']}")
    assert not e,' ; '.join(e);return f"{len(N['raccordements'])} appareils raccordés, {len(N['chauffage']['boucles'])} boucles de chauffage"
def glb():
    import struct
    v=lire('version.json')['modele'];r=[]
    for f in('house','house-collisions','house-navmesh'):
        b=open(R+f'exports/{f}.glb','rb').read();assert b[:4]==b'glTF' and struct.unpack('<I',b[8:12])[0]==len(b);j=json.loads(b[20:20+struct.unpack('<I',b[12:16])[0]]);assert j['asset']['extras']['version_modele']==v,f'{f} : regénérer';r.append(f"{f} {len(j['nodes'])} nœuds")
        if f=='house': N={n['extras']['id'] for n in j['nodes'] if 'extras' in n};k=[o['id'] for o in lire('core/generated/objets.json')['objets'] if o['id'] not in N];assert not k,k[:5]
    return ', '.join(r)
def gltf():
    p=subprocess.run(['node','scripts/valide_gltf.cjs'],cwd=R,capture_output=True,text=True,encoding='utf-8')
    if p.returncode==3: return 'NON EXÉCUTÉ : gltf-validator absent (npm install)'
    assert p.returncode==0,p.stdout+p.stderr[-300:];return p.stdout.strip().replace('\n',' ; ')
def nav():
    p=subprocess.run([sys.executable,'tests/test_navigation.py'],cwd=R,capture_output=True,text=True,encoding='utf-8',env={**os.environ,'PYTHONUTF8':'1'});assert p.returncode==0,p.stdout[-500:]+p.stderr[-300:];return p.stdout.strip().split('\n')[-1]
def lancer(complet=False):
    RES.clear()
    for n,f in(('Schémas JSON',schemas),('Identifiants permanents',ids),('Référentiel spatial et ancres',repere),('Dimensions',dimensions),('Objets et pièces',objets),('Programme du projet',programme),('Réseaux',reseaux),('Références aux assets',assets),('Lumière précalculée accordée à la géométrie',lumiere)): test(n,f)
    if complet:
        for n,f in(('Fichiers GLB',glb),('Validateur glTF Khronos',gltf),('Parcours de navigation (rayon 20 cm)',nav)): test(n,f)
    return RES
if __name__=='__main__': sys.exit(any(r['resultat']!='reussi' for r in lancer('--complet' in sys.argv)))
