"""Contrôles du modèle. python3 scripts/valider.py [--complet]   (--complet ajoute GLB, navigation et tests)"""
from commun import *
import jsonschema,math,re,subprocess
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
    if not any(k[0]=='A' and float(k.split()[1])>9 for k in lire('core/lighting/vitres.json')): e.append('entrée du 1er : la porte n’est plus en verre dépoli')
    if len({'n1-porte-douche--vantail','combles-porte-douche--vantail'}&{o['id'] for o in lire('core/generated/objets.json')['objets']})<2: e.append('une douche n’a plus sa porte')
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
def tuyaux():
    """le local technique se tient : aucun tuyau isolé ne finit dans le vide (dans l'axe de chaque bout, une surface à 3 cm au plus), aucune évacuation n'a moins de 1 % de pente"""
    import numpy as np
    from sortie import lire_geometrie
    e=[];pentes=[(100*abs(a[2]-b[2])/math.dist(a[:2],b[:2]),n,a) for n,L in lire('core/data/reseaux.json')['lignes'].items() for t,q in L if t=='evacuation' for a,b in zip(q,q[1:]) if math.dist(a[:2],b[:2])>.12]
    e+=[f'évacuation à {p:.1f} % ({n}, depuis {a})' for p,n,a in pentes if p<1]
    G=lire_geometrie();Q=G['obj'];o=Q['DG'];A=np.concatenate([q['P'][q['T']] for k,q in Q.items() if k in('AG','DG')]);d0=sum(len(q['T']) for k,q in Q.items() if k=='AG' and list(Q).index('AG')<list(Q).index('DG'))
    lo,hi=A.min(1),A.max(1);n=np.bincount(o['tp']);ordre=np.argsort(o['tp'],kind='stable');deb=np.r_[0,np.cumsum(n)];bouts=np.flatnonzero((n>6)&np.isin(np.array(o['mats'])[o['mi']],('isolant','manchon')))
    for c in bouts: # un bout de tuyau : une face de neuf côtés ou plus ; ce : son centre, u : l'axe
        i=d0+ordre[deb[c]:deb[c+1]];p=A[i].reshape(-1,3);ce=(p.min(0)+p.max(0))/2;u=np.cross(A[i[0],1]-A[i[0],0],A[i[-1],2]-A[i[-1],0]);u/=np.linalg.norm(u)
        k=((lo<ce+.03)&(hi>ce-.03)).all(1);k[i]=False;a,b,v=A[k,0],A[k,1]-A[k,0],A[k,2]-A[k,0];h=np.cross(u,v);s=(b*h).sum(1);m=np.abs(s)>1e-12;s=np.where(m,s,1);w=np.cross(ce-a,b);x,y,z=((ce-a)*h).sum(1)/s,(w*u).sum(1)/s,(v*w).sum(1)/s
        if not (m&(x>-1e-6)&(y>-1e-6)&(x+y<1+1e-6)&(np.abs(z)<.03)).any(): e.append(f"{G['noms'][o['ob'][c]]} : tuyau dans le vide en {[round(float(q),2) for q in ce]}")
    assert not e,' ; '.join(e);return f'{len(bouts)} bouts de tuyaux tous raccordés, {len(pentes)} tronçons d’évacuation à {min(pentes)[0]:.1f} % au moins'.replace('.',',')
def textes():
    """les chiffres recopiés à la main dans les documents et les textes affichés sont ceux du modèle : une phrase à trous, puis ce qu'il faut y lire. Un nombre est juste s'il l'est
    à son dernier chiffre près. Une phrase réécrite n'est plus suivie : elle est signalée, ce n'est pas une faute. Les récits d'une version passée (CHANGELOG, état 1.0.0…) ne sont pas lus"""
    import fiche_releve,indicateurs,plans_svg
    g=lambda n,k:lire(f'core/generated/{n}.json')[k];B=lire('core/data/building.json');V=lire('version.json')['modele'];N,E,A=B['niveaux'],B['enveloppe'],B['abords'];P={p['id']:p for p in g('pieces','pieces')};K=lire('core/data/reseaux.json')['chauffage'];U={}
    for o in g('objets','objets'):
        for k,v in (o.get('usage') or {}).items():
            if k in('velos','skis','snowboards','chaussures'): U[k]=U.get(k,0)+v
    e=g('escaliers','escaliers')[0];x0,y0,x1,y1=e['tremie'];cage=(e['hauteurs'],100*e['hauteur_marche'],100*e['giron'],e['echappee_min_m']);m2=lambda *z:sum(p['surface_m2'] for i,p in P.items() if i.startswith(z));cm=lambda i:tuple(100*(b-a) for a,b in(B['ouvertures'][i]['rect'][:2],B['ouvertures'][i]['rect'][2:]))
    faite=E['faitage_z_interieur']-N['combles']['sol'];toit=100*(B['enveloppe_info']['faitage_exterieur_z']['valeur']-E['faitage_z_interieur']);portes,vues,tours=len(g('interactions','interactions')),len(g('navigation','points_apparition')),len(lire('core/data/tours.json')['points'])
    pluie=B['ouvertures']['n1-fenetre-nord']['rect'][2];boucles=sum((r[2]-r[0])*(r[3]-r[1]) for b in K['boucles'] for r in b['rects']);tuyau=sum(math.dist(p,q) for L in K['liaison_pac'].values() for p,q in zip(L,L[1:]));a,b=(v['rect'] for v in B['stationnement']['voitures'])
    vie=P['n2-sejour-cuisine'];SUIVI={
     'HANDOVER.md':(('refonte complète, version {}.',V),('atelier de {} m² sous la maison',m2('rdc-atelier')),('une seule pièce de vie de {} m²',vie['surface_m2'])),
     'package.json':(('"version": "{}"',V),),
     'docs/specifications.md':(('opérationnelles dans la version {}.',V),('Les {} vantaux s’ouvrent',portes),('{} points, l’été',tours),('les {} images fixes en plein écran',vues),('aux {} points de vue, une image',vues)),
     'docs/problemes-connus.md':(('problèmes connus ({})',V),('giron {} cm, {}°, {} m de hauteur libre',cage[2],e['pente_deg'],cage[3]),('une seule petite fenêtre, {} × {} cm',*cm('combles-lucarne'))),
     'docs/refonte-2026-12.md':(('gardée telle quelle : {} × {} m, au milieu',x1-x0,y1-y0),('{} hauteurs de {} cm, giron {} cm, {} m de hauteur libre',*cage),('place le faîtage à {} m, avec une pente de {} %',E['faitage_z_interieur']+toit/100,100*E['pente_toit']),
      ('En supposant {} cm de toiture isolée, il reste {} m au faîtage',toit,faite),('seule fenêtre existante, {} × {} cm',*cm('combles-lucarne')),('une seule pièce de {} m², entrée de {} m²',vie['surface_m2'],m2('n2-entree')),('hors local technique, {} m²',m2('rdc-atelier')),
      ('qu’une pièce de {} m², longue de {} m',vie['surface_m2'],max(r[2] for r in vie['rectangles'])-min(r[0] for r in vie['rectangles'])),('{} m de tuyaux au lieu de',tuyau),('en {} points de la maison',tours),('{} m² de boucles dessinées pour {} m²',boucles,m2('n1-','n2-','combles-')),('environ {} m² chauffés',m2('n1-','n2-','combles-'))),
     'core/data/validations.json':(('{} × {} m, au milieu de l’étage',x1-x0,y1-y0),('La lucarne existante, {} × {} cm',*cm('combles-lucarne')),('{} m au faîtage et 1,80 m sur {} m de large',faite,2*(faite-1.8)/E['pente_toit']),('et {} cm de toiture supposés',toit),
      ('{} × {} cm supposés, à {} m du sol',*cm('n1-fenetre-nord'),pluie-N['n1']['sol']),('elle est à {} cm du sol',100*(pluie-A['cour_nord_ouest']['z'])),('Allèges de {} cm',100*(B['ouvertures']['combles-fenetre-pignon-se']['rect'][2]-N['combles']['sol'])),
      ('{} et {} m mesurés sur photo',cm('rdc-garage-porte-1')[0]/100,cm('rdc-garage-porte-2')[0]/100),('Entre les deux voitures, {} cm',100*(b[0]-a[2]))),
     'core/data/building.json':(('l’appentis : {} vélos, {} paires de skis, {} snowboards et {} paires de chaussures',*(U.get(k,0) for k in('velos','skis','snowboards','chaussures'))),('remplit exactement : {} hauteurs de {} cm',*cage[:2])),
     'integration/open-world/INTEGRATION.md':(('| Emprise maçonnerie | {} × {} m |',E['largeur'],E['profondeur']),('`data/lumieres.json` ({} sources',len(g('lumieres','interieures'))))}
    propre=str.maketrans({'’':"'",'\u00a0':' ','\u202f':' '});nombre=r'(\d+(?: \d{3})*(?:[.,]\d+)*)';fautes,perdues,n=[],[],0
    dec=lambda t:len(t.partition(',')[2]);juste=lambda t,v:t==v if isinstance(v,str) else abs(float(t.replace(' ','').replace(',','.'))-v)<=.5*10**-dec(t)+1e-6
    for f,S in SUIVI.items():
        L=open(R+f,encoding='utf8').read().translate(propre).split('\n')
        for phrase,*v in S:
            m=re.compile(nombre.join(map(re.escape,phrase.translate(propre).split('{}'))));T=[(i,q) for i,l in enumerate(L,1) for q in m.finditer(l)];n+=len(T)*len(v);perdues+=[f'{f} « {phrase} »']*(not T)
            fautes+=[f"{f}:{i} « {q[0]} », attendu "+', '.join(w if isinstance(w,str) else f'{w:.2f}'.rstrip('0').rstrip('.').replace('.',',') for w in v) for i,q in T if not all(map(juste,q.groups(),v))]
    if indicateurs.document()[1]!=indicateurs.markdown(): fautes.append('docs/refonte-2026-12.md : tableau avant et après à refaire (npm run build:docs)')
    fautes+=[f'docs/plans/plan-{z}.svg à refaire (npm run build:docs)' for z in plans_svg.EMPRISES if open(R+f'docs/plans/plan-{z}.svg',encoding='utf8').read()!=plans_svg.plan(z)]
    fautes+=[f'{f} à refaire (npm run build:docs)' for f,q in(('docs/plans/coupe.svg',plans_svg.coupe),('docs/fiche-de-releve.html',fiche_releve.fiche)) if not os.path.exists(R+f) or open(R+f,encoding='utf8').read()!=q()]
    vides={os.path.relpath(f,R):k for f in sorted(glob.glob(R+'*.md')+glob.glob(R+'docs/*.md')) if (k:=open(f,encoding='utf8').read().count('À COMPLÉTER'))}  # blancs laissés pour un calcul en cours : signalés, à remplir avant de publier
    assert not fautes,' ; '.join(fautes);return f'{n} nombres suivis dans {len(SUIVI)} fichiers, tableau et plans à jour'+(' ; phrases réécrites, plus suivies : '+', '.join(perdues) if perdues else '')+(' ; À COMPLÉTER : '+', '.join(f'{f} ({k})' for f,k in vides.items()) if vides else '')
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
    for n,f in(('Schémas JSON',schemas),('Identifiants permanents',ids),('Référentiel spatial et ancres',repere),('Dimensions',dimensions),('Objets et pièces',objets),('Programme du projet',programme),('Réseaux',reseaux),('Tuyaux et pentes',tuyaux),('Chiffres des documents et des textes',textes),('Références aux assets',assets),('Lumière précalculée accordée à la géométrie',lumiere)): test(n,f)
    if complet:
        for n,f in(('Fichiers GLB',glb),('Validateur glTF Khronos',gltf),('Parcours de navigation (rayon 20 cm)',nav)): test(n,f)
    return RES
if __name__=='__main__': sys.exit(any(r['resultat']!='reussi' for r in lancer('--complet' in sys.argv)))
