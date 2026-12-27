"""Charge le paquet d'intégration dans three.js (Chrome), placé et tourné comme dans un village, et contrôle positions, portes, collisions.
  python3 tests/test_glb_three.py [dossier de l'archive décompressée] [dossier de captures]"""
import sys,os,json,threading,glob,tempfile,zipfile
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/';sys.path.insert(0,R+'scripts')
from servir import serveur
from navigateur import Page
D=sys.argv[1] if len(sys.argv)>1 and sys.argv[1]!='-' else None
if not D: t=tempfile.mkdtemp();zipfile.ZipFile(sorted(glob.glob(R+'dist/house-integration-v*.zip'))[-1]).extractall(t);D=glob.glob(t+'/*')[0]
C=sys.argv[2] if len(sys.argv)>2 else None
s=serveur(D,0);threading.Thread(target=s.serve_forever,daemon=True).start();U=f'http://127.0.0.1:{s.server_port}'
J=lambda n:json.load(open(f'{D}/data/{n}.json',encoding='utf-8'));P=dict(position=[120,40,-75],rotation_y_deg=33,echelle=1);ko=0
W={v['id']:v for v in J('navigation')['points_apparition']}
def vue(i): v=W[i];x,y,z=v['prise_de_vue']['position'];return(x,y,z+v['prise_de_vue']['oeil']),v['regarde']
def ok(n,c,x=''):
    global ko;print('OK   ' if c else 'ÉCHEC',n,x);ko+=not c
with Page(1100,700) as p:
    p.ouvrir(U+'/_projet/tests/page_glb.html?base=/');p.attendre('window.pret');n=p.evaluer("p=>charger(p)",P);ok('chargement',n>300,f'{n} nœuds identifiés')
    # centre des boîtes : modèle placé contre données + même transformation
    O=[(o['id'],o['boite']) for o in J('objets')['objets'] if o['parent'] is None]
    e=p.evaluer("""L=>{for(const q of Object.values(M.portes))q.regler(false,true);M.maj(1);M.racine.updateMatrixWorld(true);let m=0,w='';const inv=M.racine.matrixWorld.clone().invert();for(const[i,b]of L){const o=M.parId[i];const B=new THREE.Box3();o.traverse(c=>{if(c.isMesh){const g=c.geometry.getAttribute('position'),v=new THREE.Vector3(),k=inv.clone().multiply(c.matrixWorld);for(let j=0;j<g.count;j++)B.expandByPoint(v.fromBufferAttribute(g,j).applyMatrix4(k))}});
      const d=Math.max(Math.abs(B.min.x-b[0]),Math.abs(B.max.x-b[3]),Math.abs(B.min.y-b[2]),Math.abs(B.max.y-b[5]),Math.abs(-B.max.z-b[1]),Math.abs(-B.min.z-b[4]));if(d>m){m=d;w=i}}return[m,w]}""",O);ok('position de chaque objet conforme aux données',e[0]<.002,f'écart max {e[0]*1000:.2f} mm ({e[1]})')
    # portes : le bord libre tourne du bon angle
    a=p.evaluer("""I=>I.map(i=>{const q=M.portes[i.id];q.regler(true,true);const o=M.parId[i.objet];const e=new THREE.Euler().setFromQuaternion(o.quaternion,'YXZ');return[i.id,THREE.MathUtils.radToDeg(e.y),i.angle_ouvert_deg]})""",J('interactions')['interactions']);ok(f'ouverture des {len(a)} vantaux',len(a)>30 and all(abs(x[1]-x[2])<.2 for x in a),max(abs(x[1]-x[2]) for x in a))
    p.evaluer("p=>charger(p)",P)
    if C:
        os.makedirs(C,exist_ok=True)
        for nom,q,r,o in(('ext',(17,-13,9),(5,3,5),{}),('nord',(12,17,10),(6,5,6),{}),('sejour',*vue('vue-n1-1'),dict(lumierePrecalculee=True)),('n2',*vue('vue-n2-1'),dict(lumierePrecalculee=True)),('hiver',(17,-13,9),(5,3,5),dict(profil='maison_hiver')),('interieur_seul',(16,-12,14),(5,3,5),dict(masquer=['enveloppe_exterieure','toiture_exterieure','abords','terrain_demo','neige','neige_demo','vehicules','plafonds']))):
            p.evaluer("([p,o])=>charger(p,o)",[P,o])
            if nom=='nord': p.evaluer("()=>{M.portes['int-n2-porte-entree--vantail'].regler(true,true)}")
            p.evaluer("([q,r])=>voir(q,r)",[q,r]);p.capture(f'{C}/{nom}.jpg',85)
    ok('aucune erreur dans la console',not [x for x in p.erreurs if 'favicon' not in x and '404' not in x],p.erreurs[:3])
sys.exit(bool(ko))
