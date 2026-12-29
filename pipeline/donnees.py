"""Génère core/generated/*.json (données dérivées, ne pas éditer) à partir de la géométrie, de building.json et d'integration.json.
Usage : python3 pipeline/donnees.py"""
import math,shutil,sys
from sortie import *
sys.path.insert(0,RACINE+'/core/model')
from pieces import PIECES as FICHES
OUT=RACINE+'/core/generated/'
NIV={'rdc':'G','n1':'A','n2':'B','combles':'C','ext':'X'}
SENS={'x-':[-1,0,0],'x+':[1,0,0],'y+':[0,1,0],'y-':[0,-1,0]}
SOURCES={'rdc':'niveau_rdc.py','n1':'niveau_n1.py','n2':'niveau_n2.py','combles':'niveau_combles.py','ext':'exterieur.py'}
niveau=lambda i:i.split('-')[0]
r4=lambda v:[round(float(x),4) for x in v]
def charger():
    lire=lambda f: json.load(open(RACINE+'/core/data/'+f,encoding='utf-8'));return lire_geometrie(),lire('building.json'),lire('integration.json')
def morceaux(G):
    """itère sur (id objet, clé de maillage, dyn ou None, indices de triangles) hors plans de coupe de la maquette"""
    for k,o in G['obj'].items():
        dyn=k[1:] if k[1:] in G['dyns'] else None;f=o['ob'][o['tp']];ok=np.array([m!='cap' for m in o['mats']])[o['mi'][o['tp']]]
        for i in np.unique(f): yield G['noms'][i],k,dyn,np.nonzero((f==i)&ok)[0]
def boites(G):
    bb={}
    def add(i,P):
        a,b=P.min(0),P.max(0)
        while i:
            q=bb.get(i);bb[i]=(a,b) if q is None else (np.minimum(q[0],a),np.maximum(q[1],b));i=i.split('--')[0] if '--' in i else None
    for i,k,d,t in morceaux(G):
        if len(t): add(i,G['obj'][k]['P'][G['obj'][k]['T'][t].ravel()]+(np.array(G['dyns'][d]['pivot']) if d else 0))
    for s in G['specials']: add(s['ob'],np.array(s['P']))
    return bb
def sous_toit(G): return f"{G['ridge']:.2f} - abs(x-5)*{G['sl']:.2f} - {G['ZH']['C']:.2f}"  # hauteur sous rampant dans les combles
def pieces(G):
    """une fiche par pièce : emprise libre entre cloisons ; dans les combles, part où l'on tient debout (1,80 m et plus)"""
    from shapely.geometry import box as bx;from shapely.ops import unary_union
    R={};F={q['id']:q for q in FICHES};d=(G['ridge']-G['ZH']['C']-1.8)/G['sl']
    for (z,n,x0,y0,x1,y1,ext,_,_),i in zip(G['ROOMS'],G['ROOM_IDS']):
        q=R.setdefault(i,dict(id=i,nom=n or None,niveau='ext' if ext else next(k for k,v in NIV.items() if v==z),logement=F.get(i,{}).get('logement'),rectangles=[]));q['nom']=q['nom'] or n;q['rectangles'].append(r4((x0,y0,x1,y1)))
    for q in R.values():
        u=unary_union([bx(*r) for r in q['rectangles']]);q['surface_m2']=round(u.area,2);q['surface_note']='Emprise libre entre cloisons, meubles et escalier compris'+(' ; au sol, zones basses comprises' if q['niveau']=='combles' else '')
        if q['niveau']=='combles': q['surface_180_m2']=round(u.intersection(bx(G['xf']-d,-9,G['xf']+d,99)).area,2)
    return R
def piece_de(R,niv,p):
    """pièce qui contient le point ; à défaut (porte, objet accroché au mur) la plus proche à moins de 25 cm, la plus petite à distance égale"""
    L=[(round(max(x0-p[0],p[0]-x1,y0-p[1],p[1]-y1,0)/.03),(x1-x0)*(y1-y0),q['id']) for q in R.values() if q['niveau']==niv for x0,y0,x1,y1 in q['rectangles']]
    return min(L)[2] if L and min(L)[0]<=8 else None
def pivot(i,G,bb):
    for d in G['dyns'].values():
        if d['objet']==i: return d['pivot']
    a,b=bb[i];return [(a[0]+b[0])/2,(a[1]+b[1])/2,a[2]]
def ancres(B):
    E=B['enveloppe'];W,D=E['largeur'],E['profondeur'];L=[]
    def A(i,nom,p,o,niv,prec,conf,prov,**k): L.append(dict(id=i,nom=nom,position=r4(p),orientation=o,niveau=niv,precision_m=prec,confiance=conf,provenance=prov,**k))
    S,N_,Es,O,H=[0,-1,0],[0,1,0],[1,0,0],[-1,0,0],[0,0,1]
    A('anc-origine','Origine : angle sud-ouest de la maçonnerie, sol du garage',(0,0,0),S,'rdc',.3,'bonne','photographie+lidar',connu=True)
    for i,n,x,y in(('so','sud-ouest',0,0),('se','sud-est',W,0),('ne','nord-est',W,D),('no','nord-ouest',0,D)): A(f'anc-angle-{i}',f'Angle {n} de la maçonnerie, à z=0',(x,y,0),S if y==0 else N_,'rdc',.3,'bonne','photographie+lidar+cadastre',connu=True)
    fz=B['enveloppe_info']['faitage_exterieur_z']['valeur']
    A('anc-faitage-sud','Extrémité sud du faîtage extérieur',(E['faitage_x'],-1.0,fz),S,'combles',.2,'bonne','lidar',connu=True);A('anc-faitage-nord','Extrémité nord du faîtage extérieur',(E['faitage_x'],D+.75,fz),N_,'combles',.2,'bonne','lidar',connu=True)
    for k,n in B['niveaux'].items(): A(f'anc-sol-{k}',f"Sol fini, {n['nom']}",(0,0,n['sol']),H,k,n.get('precision_m',.2),'hypothese' if k=='combles' else 'moyenne',n['provenance'],connu=k!='combles')
    n={'sud':S,'nord':N_,'est':Es,'ouest':O};ep=E['epaisseur_murs']
    for k,o in B['ouvertures'].items():
        a,b,c,d=o['rect']
        p=((a+b)/2,0 if o['mur']=='sud' else D,(c+d)/2) if o['mur'] in('sud','nord') else (W if o['mur']=='est' else 0,(a+b)/2,(c+d)/2)
        A(f'anc-ouv-{k}',f"Centre de baie au nu extérieur : {o['nom']}",p,n[o['mur']],o['niveau'],o['precision_m'],o['confiance'],o['provenance'],dimensions=dict(largeur=round(b-a,3),hauteur=round(d-c,3),z_bas=c,z_haut=d),connu=o['provenance']=='photographie',contrainte='La baie extérieure du village doit s’aligner sur ce rectangle')
    Q=B['abords'];t,p,e,m,c=Q['terrasse_est'],Q['plateforme_nord'],Q['escalier_est'],Q['escalier_nord_est'],Q['cour'];gx=B['garages'];milieu=lambda r:((r[0]+r[2])/2,(r[1]+r[3])/2)
    A('anc-terrasse-est','Angle sud-ouest du dessus de la terrasse est',(t['rect'][0],t['rect'][1],t['z']),H,'ext',.15,'bonne','photographie+lidar',dimensions=dict(largeur=round(t['rect'][2]-t['rect'][0],2),profondeur=gx['y'][1]-gx['y'][0],prolongee_au_nord_jusqu_a_y=t['rect'][3]),connu=True)
    A('anc-terrain-nord','Terrain au pied de la porte nord',(7.75,D,p['z']),H,'ext',.15,'bonne','photographie+lidar',connu=True,contrainte='Le terrain du village doit arriver au plus à 5,80 m (relatif) ici')
    A('anc-cour','Cour, au pied de la porte de l’atelier',(7.725,0,c['z'][0]),H,'ext',c['precision_m'],'bonne',c['provenance'],connu=True,contrainte='Cour en pente douce : 43 cm de moins au bord de la route')
    A('anc-escalier-est','Pied de l’escalier extérieur existant',(milieu(e['marche_basse'][:4])[0],e['marche_basse'][1],e['marche_basse'][4]),S,'ext',e['precision_m'],'bonne',e['provenance'],connu=True)
    A('anc-route-du-camp','Arrivée de la remontée nord-est sur la route du Camp',(milieu(m['rect'])[0],m['rect'][3],m['z'][1]),N_,'ext',m['precision_m'],'moyenne',m['provenance'],connu=True)
    return L
def entrees_ancres(I): return [dict(id='anc-'+e['id'],nom='Seuil : '+e['nom'],position=e['seuil'],orientation=[-x for x in e['direction_entree']],niveau=e['niveau'],precision_m=.25,confiance='moyenne',provenance='photographie+projet',dimensions=dict(largeur=e['largeur'],hauteur=e['hauteur']),connu=not e.get('secondaire',False) ) for e in I['entrees']]
def generer():
    G,B,I=charger();bb=boites(G);R=pieces(G);shutil.rmtree(OUT,ignore_errors=True);os.makedirs(OUT)
    def W(n,d,doc):
        with open(OUT+n+'.json','w',encoding='utf-8',newline='\n') as f: json.dump(dict(_genere='Fichier GÉNÉRÉ par pipeline/donnees.py. Ne pas éditer.',_doc=doc,schema=f'{n}/1.0.0',**d),f,ensure_ascii=False,indent=1)
    # triangles et matières par objet
    st={}
    for i,k,d,t in morceaux(G):
        q=st.setdefault(i,[0,set()]);q[0]+=len(t);o=G['obj'][k];q[1]|={o['mats'][m] for m in np.unique(o['mi'][o['tp']][t])}
    col={}
    for s,t in zip(G['solids'],G['solids_ob']): col.setdefault(t,[]).append(r4(s['r'] if isinstance(s,dict) else s))
    for c in I['collisions_complementaires']: col.setdefault(c['objet'],[]).append(r4(c['boite']))
    dy={d['objet']:k for k,d in G['dyns'].items()};objs=[]
    for i in sorted(G['OBJ']):
        if i not in bb: continue
        o=G['OBJ'][i];a,b=bb[i];p=pivot(i,G,bb);n=niveau(i);c=(a+b)/2;g=o['generation'];q=dict(id=i,nom=o['nom'],categorie=o['categorie'],niveau=n,piece=piece_de(R,n,c) if n!='ext' else None,parent=o['parent'],
            position=r4(p),dimensions=r4(b-a),boite=r4([*a,*b]),triangles=st.get(i,[0])[0],matieres=sorted(st[i][1]) if i in st else [])
        yaw=next((e['parametres'][k] for e in g for k in('rz',) if k in e['parametres'] and isinstance(e['parametres'][k],(int,float))),None)
        if yaw is not None: q['rotation_z_deg']=round(math.degrees(yaw)+90*(g[0].get('repere') or {}).get('quarts_de_tour',0),2)
        q['collision']=col.get(i,[]);q['comportement']='interactif' if i in dy else 'interactif_propose' if i in I['interactions_proposees'] else 'statique'
        ph=sorted({e['parametres']['name'] for e in g if e['fonction']=='ph'})
        if ph: q['modele_source']=['assets/models/'+x for x in ph]
        if o.get('usage'): q['usage']=o['usage']
        q['generation']=dict(fichier='core/model/'+SOURCES[n],appels=g) if g else dict(fichier='core/model/'+SOURCES[n],appels=[],note='Primitives (boîtes, tours, balayages) écrites directement dans le plan du niveau')
        objs.append(q)
    W('objets',dict(nombre=len(objs),objets=objs),'Inventaire complet. position = pivot du nœud 3D ; boite = [xmin,ymin,zmin,xmax,ymax,zmax] ; repère maison, mètres.')
    niv=[]
    for k,n in B['niveaux'].items():
        rr=[q for q in R.values() if q['niveau']==k];niv.append(dict(id=k,nom=n['nom'],z_sol=n['sol'],z_plafond=n['plafond'],hauteur_sous_plafond=round(n['plafond']-n['sol'],3) if n['plafond'] else dict(formule=sous_toit(G),max=round(G['ridge']-G['ZH']['C'],2),min=round(G['ridge']-(5-.95)*G['sl']-G['ZH']['C'],2)),surface_interieure_m2=round((B['enveloppe']['largeur']-2*B['enveloppe']['epaisseur_murs'])*(B['enveloppe']['profondeur']-2*B['enveloppe']['epaisseur_murs']),2) if k in('n1','n2') else None,pieces=[q['id'] for q in rr],provenance=n['provenance'],precision_m=n.get('precision_m'),note=n.get('note')))
    W('niveaux',dict(niveaux=niv),'Niveaux, altitudes et pièces')
    W('pieces',dict(pieces=list(R.values())),'Pièces : rectangles [x0,y0,x1,y1] entre faces de cloisons')
    mu=[dict(id=o['id'],nom=o['nom'],niveau=o['niveau'],categorie=o['categorie'],porteur=o['categorie']=='mur-exterieur' or None,boite=o['boite'],segments=o['collision'],parametres=[e['parametres'] for e in G['OBJ'][o['id']]['generation'] if e['fonction']=='wall']) for o in objs if o['categorie'] in('mur-exterieur','cloison')]
    W('murs',dict(note_porteur='Seuls les murs extérieurs sont considérés porteurs. Porteurs ou poteaux intérieurs : INCONNUS (les photos et l’étude structurelle manquent).',murs=mu),'Murs et cloisons ; parametres = appel wall(zone,x0,y0,x1,y1,z0,z1, op=ouvertures(a0,a1,z0,z1), neg/pos=matière côté S-O / N-E)')
    inter=[]
    for k,d in G['dyns'].items():
        pair,g=d.get('paire'),d.get('glisse');s=next(x['r'] for x in G['solids'] if isinstance(x,dict) and x['door'] in(k,pair))
        inter.append(dict(id='int-'+d['objet'],objet=d['objet'],noeud=d['objet'],type='porte-coulissante' if g else 'porte-battante',code_origine=k,niveau=niveau(d['objet']),axe_position=r4(d['pivot']),axe_direction=[0,0,1],angle_ferme_deg=0,angle_ouvert_deg=d['ang'],**(dict(translation_ouverte_m=r4([*g,0])) if g else {}),etat_par_defaut='ouvert' if d['open'] else 'ferme',duree_s=.45,courbe='smoothstep',liee_a='int-'+G['dyns'][pair]['objet'] if pair else None,boite_fermee=r4(s),collision_active_si='ferme',franchissable_a_partir_de=.35,declencheur=dict(type='cylindre',centre=r4([(s[0]+s[2])/2,(s[1]+s[3])/2,s[4]]),rayon=1.6),actions_origine=['clic ou toucher à moins de 4,5 m','touche E à moins de 1,6 m','ouverture automatique au contact'],statut='implemente'))
    for k,q in I['interactions_proposees'].items():
        c=next(c['boite'] for c in I['collisions_complementaires'] if c['objet']==k);inter.append(dict(id='int-'+k,objet=k,noeud=k,type='porte-battante',niveau=niveau(k),axe_position=q['axe'],axe_direction=[0,0,1],angle_ferme_deg=0,angle_ouvert_deg=q['angle_ouvert_deg'],etat_par_defaut='ferme',duree_s=.45,courbe='smoothstep',liee_a=None,boite_fermee=c,collision_active_si='ferme',declencheur=dict(type='cylindre',centre=r4([(c[0]+c[2])/2,(c[1]+c[3])/2,c[4]]),rayon=1.6),statut='propose',note=q['note']))
    W('interactions',dict(interactions=inter,non_articules=I['objets_non_articules']),'Définition des interactions, indépendante de toute interface. Angles autour de z (repère maison), sens trigonométrique vu de dessus ; une porte coulissante se déplace de translation_ouverte_m.')
    ouv=[dict(id=k,**o) for k,o in B['ouvertures'].items()]
    for o in objs:
        if o['categorie']=='porte' and o['id'] in dy: 
            d=next(x for x in inter if x['objet']==o['id']);b=d['boite_fermee'];ouv.append(dict(id=o['id'].split('--')[0]+('' if o['id'].split('--')[0] not in B['ouvertures'] and not d['liee_a'] else '--'+o['id'].split('--')[1]),nom=o['nom'],niveau=o['niveau'],type='vantail',vantail=o['id'],passage=dict(largeur=round(max(b[2]-b[0],b[3]-b[1]),3),hauteur=round(b[5]-b[4],3)),charniere=d['axe_position'],angle_ouvert_deg=d['angle_ouvert_deg'],provenance='proposition_claude'))
    W('ouvertures',dict(convention=B['ouvertures_convention'],ouvertures=ouv),'Baies de façade (reprises de building.json) et portes')
    # échappée : à l'aplomb du bord de la trémie, au-dessus de la ligne qui joint les nez de marche (et non du dessus d'une marche, qui donnerait 18 cm de trop)
    e=B['plan']['escalier'];z0,z1,n,gi=B['niveaux']['n2']['sol'],B['niveaux']['combles']['sol'],e['hauteurs'],e['giron'];h=(z1-z0)/n;ym=(e['y0']+e['y1'])/2;xd=e['depart_x'];assert e['sens']=='ouest'
    ech=B['niveaux']['n2']['plafond']-(z0+h+(xd+.02-e['tremie'][2])*h/gi);x=B['abords']['escalier_est'];xx=(x['rect'][0]+x['rect'][2])/2;zb=x['marche_basse'][4];za=B['abords']['passage_est']['palier_z']
    W('escaliers',dict(escaliers=[
        dict(id='n2-escalier',nom='Escalier droit du 2e aux combles',de='n2',vers='combles',hauteurs=n,hauteur_marche=round(h,5),giron=gi,largeur=e['largeur'],depart=r4([xd,ym,z0]),arrivee=r4([xd-(n-1)*gi,ym,z1]),direction=[-1,0,0],pente_deg=round(math.degrees(math.atan(h/gi)),1),tremie=r4(e['tremie']),echappee_min_m=round(ech,2),marches=[dict(n=k+1,x0=round(xd-(k+1)*gi,3),x1=round(xd-k*gi,3),y0=e['y0'],y1=e['y1'],z=round(z0+(k+1)*h,4)) for k in range(n-1)],provenance='proposition_claude',note=e['note']),
        dict(id='ext-escalier-est',nom='Escalier extérieur, de la cour à la terrasse',de='ext',vers='n1',hauteurs=x['marches']+1,hauteur_marche=x['hauteur'],giron=x['giron'],largeur=round(x['rect'][2]-x['rect'][0],2),depart=r4([xx,x['rect'][1],zb]),arrivee=r4([xx,x['rect'][3],za]),direction=[0,1,0],pente_deg=round(math.degrees(math.atan(x['hauteur']/x['giron'])),1),marches=[dict(n=k+1,x0=x['rect'][0],x1=x['rect'][2],y0=round(x['rect'][1]+k*x['giron'],3),y1=round(x['rect'][1]+(k+1)*x['giron'],3),z=round(x['premier_nez_z']+k*x['hauteur'],4)) for k in range(x['marches'])],provenance=x['provenance'],note=x['note'])],
        inexistants='Aucun escalier intérieur entre rez-de-chaussée, 1er et 2e : accès par l’extérieur.'),'Escaliers')
    # navigation
    HL={'rdc':2.65,'n1':2.65,'n2':2.67,'combles':None};prat=[];
    for f,t in zip(G['floors'],G['floors_ob']):
        q=dict(objet=t,niveau=niveau(t),rect=r4(f[:4]),z=round(f[4],4))
        if len(f)>5: q.update(type='rampe',z_arrivee=round(f[5],4),direction=SENS[f[6]],note='z varie de façon linéaire de z à z_arrivee le long de direction ; remplace les marches pour la marche')
        else: q['type']='plat'
        prat.append(q)
    for c in I['surfaces_complementaires']: prat.append(dict(objet=c['objet'],niveau=niveau(c['objet']),rect=c['rect'][:4],z=c['rect'][4],type='plat',complement=True,note=c['note']))
    obst=[dict(objet=t,niveau=niveau(t),boite=r4(s),classe=G['OBJ'][t]['categorie']) for s,t in zip(G['solids'],G['solids_ob']) if not isinstance(s,dict)]+[dict(objet=c['objet'],niveau=niveau(c['objet']),boite=c['boite'],classe=G['OBJ'][c['objet']]['categorie'],complement=True) for c in I['collisions_complementaires'] if not c.get('porte')]
    prt=[dict(objet=d['objet'],interaction=d['id'],boite=d['boite_fermee'],etat_par_defaut=d['etat_par_defaut']) for d in inter if not(d.get('liee_a') and d['objet'].endswith('vantail-2'))]
    def libre(p):
        """place libre (rayon 20 cm) la plus proche dans la même pièce : l'appareil photo peut être posé au-dessus d'un meuble, pas un visiteur"""
        q=[b for b in(o['boite'] for o in obst) if b[4]<p[2]+1.5 and b[5]>p[2]+.36];S=[r for r in G['ROOMS'] if r[2]<=p[0]<=r[4] and r[3]<=p[1]<=r[5] and r[7]<=p[2]+.1<=r[8]]
        ok=lambda x,y:not any(x+.2>b[0] and x-.2<b[2] and y+.2>b[1] and y-.2<b[3] for b in q)
        for k in range(34):
            for a in range(32 if k else 1):
                x,y=p[0]+.03*k*math.cos(a*math.pi/16),p[1]+.03*k*math.sin(a*math.pi/16)
                if(not S or any(r[2]<=x<=r[4] and r[3]<=y<=r[5] for r in S)) and ok(x,y): return[x,y,p[2]]
        return p
    pts=[dict(id=f"vue-{next(k for k,v in NIV.items() if v==z)}-{j+1}",nom=v[0],niveau=next(k for k,w in NIV.items() if w==z),position=r4(libre([v[1][0],v[1][1],G['ZH'][z]+v[1][2]])),prise_de_vue=dict(position=r4([v[1][0],v[1][1],G['ZH'][z]+v[1][2]]),oeil=v[3]['oeil'],champ_vertical_deg=v[3]['champ'],decentrement_vertical=v[3]['bas']),regarde=r4([v[2][0],v[2][1],G['ZH'][z]+v[2][2]])) for z,L in G['VIEWS'].items() for j,v in enumerate(L)]
    W('navigation',dict(agent_origine=dict(rayon=.20,hauteur_yeux=1.62,hauteur_testee=1.5,marche_franchissable=.36,note='Réglages de l’artefact, à remplacer par ceux du personnage du village'),surfaces=prat,obstacles=obst,portes=prt,hauteur_libre=dict(rdc=2.65,n1=2.65,n2=2.67,combles=sous_toit(G)+' ; debout (1,75 m) pour x entre '+' et '.join(f"{5+q*(G['ridge']-G['ZH']['C']-1.75)/G['sl']:.2f}".replace('.',',') for q in(-1,1)),garages=B['garages']['plafond']),points_apparition=pts,liaisons=I['liaisons_internes'],zones_inaccessibles=['volume derrière les pieds-droits des combles (x < 0,95 et x > 9,05)','niche de la pompe à chaleur','cour nord-ouest','bâtiments voisins']),'Surfaces praticables, obstacles (boîtes [x0,y0,x1,y1,z0,z1]), portes et points de vue')
    W('entrees',dict(entrees=I['entrees'],liaisons=I['liaisons_internes']),'Entrées et sorties')
    W('ancres',dict(ancres=ancres(B)+entrees_ancres(I)),'Points d’ancrage. orientation = normale sortante. connu=false : point proposé pour faciliter l’intégration')
    W('lumieres',dict(unites='puissance : watts Blender avant facteur (area ×0,1375, spot ×0,275, point ×0,1375) ; couleur linéaire',interieures=[dict(id=f"lum-{l['objet']}-{k+1}",objet=l['objet'],type=l['kind'],position=r4(l['p']),puissance=l['power'],couleur=l['col'],taille=l['size'],**(dict(direction=r4(l['vers'])) if l.get('vers') else {})) for l,k in _num(G['lights'])],naturelle=dict(soleil=dict(energie=22,hauteur_deg=33,azimut_depuis_sud_vers_est_deg=22,couleur=[1,.93,.82]),ciel='assets/hdri/lago_disola_2k.hdr, normalisé, intensité 1,15'),propre_au_rendu='Exposition et courbe AgX de l’application : voir standalone/src/app.js'),'Sources lumineuses utilisées pour le précalcul. Sans « direction », une lampe éclaire vers le bas ; un type point, tout autour')
    M={}
    for m,v in sorted(G['MAT'].items()):
        if m=='cap': continue
        M[m]=dict(couleur_lineaire=r4(v['col'][:3]),rugosite=v['rough'],metal=v['metal'],emission=v['emit'],genre=v['kind'] or 'standard',texture=v.get('map'),relief=v.get('nmap'),force_relief=v['ns'],echelle_m_par_tuile=v['scale'],fil_du_bois=v['grain'],source='assets/models/'+m.split(':')[1] if m.startswith('ph:') else ('assets/art/'+v['tex']+'.png' if v['tex'] and v['tex'].startswith('art') else 'assets/textures/'+v['tex']) if v['tex'] else None,utilisee_par=sum(m in s[1] for s in st.values()))
    W('matieres',dict(matieres=M),'Matières intrinsèques. couleur_lineaire multiplie la texture et peut dépasser 1 (gain).')
    cou={}
    cats={}
    for o in objs: cats.setdefault((o['niveau'],o['categorie'] if not o['parent'] else next(x['categorie'] for x in objs if x['id']==o['parent']) ),[]).append(o['id'])
    for k,c in I['couches'].items(): cou[k]=dict(description=c.get('description'),visible_par_defaut=k not in I['profils']['maison_complete']['masquer'],noeuds=sorted(f'{n}_{a}' for n,a in cats if a in c['categories'] and n in c.get('niveaux',list(NIV))))
    tn={f'{n}_{a}' for n,a in cats};vu=[n for c in cou.values() for n in c['noeuds']];assert set(vu)==tn and len(vu)==len(tn),('couches incomplètes ou doubles',tn-set(vu),[n for n in vu if vu.count(n)>1])
    W('couches',dict(couches=cou,profils=I['profils']),'Groupes de géométrie : chaque nœud « niveau_categorie » du GLB appartient à une seule couche')
    E=B['enveloppe'];dans=lambda v: v[0][0]>=-.1 and v[1][0]<=E['largeur']+.1 and v[0][1]>=-.15 and v[1][1]<=E['profondeur']+.1;hors=lambda v: (v[0][0]+v[1][0])/2>E['largeur'] or (v[0][1]+v[1][1])/2<0
    P=np.concatenate([np.stack(v) for k,v in bb.items() if niveau(k)!='ext' and dans(v) and not hors(v)]);Q=np.concatenate([np.stack(v) for k,v in bb.items() if niveau(k)=='rdc' and hors(v)]);M_=[v for k,v in bb.items() if G['OBJ'][k]['categorie'] not in('terrain','neige','neige-terrain')]
    W('repere',dict(unite='metre',echelle=1,repere_maison=dict(x='ouest → est (le long de la façade sud)',y='sud → nord',z='vertical, vers le haut',main='droite',origine='angle sud-ouest de la maçonnerie, au sol du garage',rotations='degrés, sens trigonométrique vu de dessus (axe z)'),repere_glb=dict(x='est',y='haut',z='sud',main='droite',conversion='X=x ; Y=z ; Z=-y',matrice_colonnes=[1,0,0,0,0,0,-1,0,0,1,0,0,0,0,0,1],rotations='rotation autour de z maison = même angle autour de +Y'),boite_interieure=r4([*P.min(0),*P.max(0)]),boite_annexes=r4([*Q.min(0),*Q.max(0)]),boite_complete=r4([*np.min([v[0] for v in M_],0),*np.max([v[1] for v in M_],0)]),boite_note='interieure : maçonnerie de la maison ; annexes : garage sous la terrasse et abri à vélos ; complete : tout, sauf terrain, voisins et neige',georeference=B['georeference'],stabilite='L’origine ne suit JAMAIS la boîte englobante. Tout changement d’origine est une rupture de contrat, à décrire dans migrations/.'),'Référentiel spatial')
    import calques,indicateurs;calques.generer(G,B,R,objs,W);indicateurs.generer(R,objs,W)
    print('données :',len(objs),'objets,',len(R),'pièces,',len(inter),'interactions,',len(prat),'surfaces,',len(obst),'obstacles')
def _num(L):
    c={}
    for l in L: k=c.get(l['objet'],0);c[l['objet']]=k+1;yield l,k
if __name__=='__main__': generer()
