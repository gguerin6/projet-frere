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
    for o in lire('core/generated/interactions.json')['interactions']:
        b=o['boite_fermee'];assert b[5]-b[4]>=1.85 or 'trappe' in o['id'],o['id']
    return f'marche {h*100:.2f} cm, surface utile {s} m² par étage (56 annoncés)'
def objets():
    O=lire('core/generated/objets.json')['objets'];P={p['id'] for p in lire('core/generated/pieces.json')['pieces']};I={o['id'] for o in O}
    for o in O: assert all(d>=0 for d in o['dimensions']);assert o['piece'] is None or o['piece'] in P;assert o['parent'] is None or o['parent'] in I
    v=[p for p in P if not p.startswith('ext-') and not any(o['piece']==p for o in O)];assert not v,v;return f'{len(O)} objets, {len(P)} pièces et abords'
def assets():
    m=[x['source'] for x in lire('core/generated/matieres.json')['matieres'].values() if x['source']]+[s for o in lire('core/generated/objets.json')['objets'] for s in o.get('modele_source',[])];k=[s for s in set(m) if not os.path.exists(R+s)];assert not k,k;return f'{len(set(m))} sources présentes'
def lumiere():
    from sortie import lire_geometrie,lire_lumiere
    G=lire_geometrie();L=lire_lumiere(G);assert all(os.path.exists(R+f'core/lighting/L{z}.webp') for z in 'GABCXN');return f'{len(L)} maillages éclairés'
def programme():
    """les exigences du projet restent vraies : couchages, tables, équipements, ski, vélos, voitures"""
    U={}
    for o in lire('core/generated/objets.json')['objets']:
        for k,v in (o.get('usage') or {}).items():
            if isinstance(v,(int,float)) and not isinstance(v,bool): k=('permanents' if o['usage']['permanent'] else 'appoint') if k=='couchages' else k;z={'n1':1,'n2':2,'combles':2}.get(o['niveau'],0);U[z,k]=U.get((z,k),0)+v
    u=lambda z,k:U.get((z,k),0);e=[];maxi=0
    for z in(1,2):
        c=u(z,'permanents')+u(z,'appoint');maxi+=c
        for k,n,m in(('lave_vaisselle','lave-vaisselle',1),('micro_ondes','micro-ondes',1),('lave_linge','lave-linge',1),('wc','WC',2),('douche','douches',2),('places_table','places à table',c),('places_salon','places au salon',u(z,'permanents'))):
            if u(z,k)<m: e.append(f'logement {z} : {u(z,k)} {n} au lieu de {m}')
    P=u(1,'permanents')+u(2,'permanents')
    for k,n,m in(('skis','paires de skis',maxi),('chaussures','paires de chaussures',maxi),('casiers','casiers',maxi),('velos','vélos',P),('voitures','voitures, cour comprise',3),('atelier','atelier',1),('recharge','borne de recharge',1)):
        if u(0,k)+(u(0,'voitures_cour') if k=='voitures' else 0)<m: e.append(f'rez-de-chaussée : {u(0,k)} {n} au lieu de {m}')
    if u(0,'lave_linge'): e.append('lave-linge dans le garage')
    assert not e,' ; '.join(e);return f"{P} couchages permanents, {maxi} au plus ; {u(0,'skis')} paires de skis, {u(0,'velos')} vélos, {u(0,'voitures')} voitures à l’abri et {u(0,'voitures_cour')} dans la cour, atelier"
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
    for n,f in(('Schémas JSON',schemas),('Identifiants permanents',ids),('Référentiel spatial et ancres',repere),('Dimensions',dimensions),('Objets et pièces',objets),('Programme du projet',programme),('Références aux assets',assets),('Lumière précalculée accordée à la géométrie',lumiere)): test(n,f)
    if complet:
        for n,f in(('Fichiers GLB',glb),('Validateur glTF Khronos',gltf),('Parcours de navigation (rayon 20 cm)',nav)): test(n,f)
    return RES
if __name__=='__main__': sys.exit(any(r['resultat']!='reussi' for r in lancer('--complet' in sys.argv)))
