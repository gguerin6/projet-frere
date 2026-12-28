"""Essaie les outils du village sur la dernière archive d'intégration : installation, saut de la version courante à une 4.0.0 factice, refus, acceptation, retour, archive abîmée.
La « version 4.0.0 » est une archive FACTICE fabriquée ici à partir de la vraie, uniquement pour le test."""
import json,os,sys,shutil,subprocess,tempfile,zipfile,hashlib,glob,struct
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'
z=sys.argv[1] if len(sys.argv)>1 else sorted(glob.glob(R+'dist/house-integration-v*.zip'))[-1]
T=tempfile.mkdtemp();zipfile.ZipFile(z).extractall(T+'/a');A=glob.glob(T+'/a/*')[0];B=T+'/b';M=T+'/village/buildings/house-1798-beuil';shutil.copytree(A,B)
J=lambda f:json.load(open(f,encoding='utf-8'));W=lambda f,d:json.dump(d,open(f,'w',encoding='utf-8'),ensure_ascii=False)
def node(*a): p=subprocess.run(['node',*a],capture_output=True,text=True,encoding='utf-8');return p.returncode,p.stdout+p.stderr
def sceller(d):
    m=J(d+'/manifest.json');F=[]
    for p,_,L in os.walk(d):
        for f in L:
            c=os.path.relpath(p+'/'+f,d).replace(os.sep,'/')
            if c!='manifest.json': b=open(p+'/'+f,'rb').read();F.append(dict(chemin=c,taille=len(b),sha256=hashlib.sha256(b).hexdigest()))
    F.sort(key=lambda f:f['chemin']);m['fichiers']=F;m['empreinte_globale']=hashlib.sha256(''.join(f"{f['sha256']}  {f['chemin']}\n" for f in F).encode()).hexdigest();m['version_modele']='4.0.0';W(d+'/manifest.json',m)
# --- fabrique la version factice : porte de terrasse déplacée de 30 cm, canapé déplacé, suspension remplacée
def ed(n,f): d=J(f'{B}/data/{n}.json');f(d);W(f'{B}/data/{n}.json',d)
def objs(d):
    for o in d['objets']:
        if o['id']=='n1-canape': o['position'][0]+=.2;o['boite'][0]+=.2;o['boite'][3]+=.2
        if o['id']=='n1-suspension-1': o['id']='n1-lustre'
ed('objets',objs)
def reg(d): r=d['identifiants'];r['n1-suspension-1'].update(statut='remplace',remplace_par=['n1-lustre'],retire_en='4.0.0');r['n1-lustre']=dict(type='objet',nom='Lustre',depuis='3.1.0',statut='actif')
ed('identifiers',reg);ed('building',lambda d:d['ouvertures']['n1-porte-terrasse'].update(rect=[3.42,4.50,2.9,4.95]))
def anc(d):
    for a in d['ancres']:
        if a['id'] in('anc-ouv-n1-porte-terrasse','anc-ent-n1-terrasse'): a['position'][1]-=.3
ed('ancres',anc);d=J(B+'/migrations/index.json');V=J(A+'/manifest.json')['version_modele'];d['migrations']=[dict(de=V,vers='3.0.0',identifiants={},ancres=[],repere=None,etapes=['étape A']),dict(de='3.0.0',vers='4.0.0',identifiants={'n1-suspension-1':['n1-lustre']},ancres=['anc-ouv-n1-porte-terrasse'],repere=None,etapes=['étape B'])];W(B+'/migrations/index.json',d)
c=J(B+'/contract.json');c['versions']['modele']='4.0.0';W(B+'/contract.json',c)
g=B+'/models/house.glb';b=open(g,'rb').read();n=struct.unpack('<I',b[12:16])[0];j=json.loads(b[20:20+n]);j['asset']['extras']['version_modele']='4.0.0'
for q in j['nodes']:
    if q.get('extras',{}).get('id')=='n1-suspension-1': q['name']=q['extras']['id']='n1-lustre'
s=json.dumps(j,ensure_ascii=False,separators=(',',':')).encode();s+=b' '*(-len(s)%4);r=b[20+n:];open(g,'wb').write(b[:8]+struct.pack('<III',20+len(s)+len(r),len(s),0x4E4F534A)+s+r);sceller(B)
I=A+'/outils/installer.mjs';N=0
def ok(nom,cond,x=''):
    global N;print('OK   ' if cond else 'ÉCHEC',nom);
    if not cond: print(x);sys.exit(1)
    N+=1
c,x=node(I,A,M);ok('première installation',c==0,x)
p=J(M+'/placement.json');p.update(position=[12.5,3,-40],rotation_y_deg=17);W(M+'/placement.json',p);W(M+'/overrides.json',dict(references=['n1-porte-terrasse--vantail','n1-canape']));os.makedirs(M+'/integration');open(M+'/integration/code.txt','w').write('local')
c,x=node(I,A,M);ok('réinstaller la même version est compatible',c==0,x)
c,x=node(A+'/outils/verifier.mjs',B);ok('version factice 4.0.0 cohérente',c==0,x)
c,x=node(I,B,M);D=J(M+'/generated/diagnostic-mise-a-jour.json');ok('saut vers la 4.0.0 suspendu avec diagnostic',c==2 and J(M+'/installed-version.json')['version_modele']!='4.0.0',x)
ok('ancre déplacée détectée',any('0.300' in t for t in D['5_ancres']),D['5_ancres']);ok('baie modifiée détectée',any('n1-porte-terrasse' in t for t in D['6_enveloppe']),D['6_enveloppe']);ok('canapé classé en géométrie interne',any('n1-canape' in t for t in D['2_geometrie_interne']))
ok('remplacement d’identifiant suivi',D['correspondances'].get('n1-suspension-1')==['n1-lustre']);ok('migrations intermédiaires listées',len(D['etapes'])==2);ok('adaptation locale à revoir signalée',D['references_a_revoir']==['n1-canape'],D['references_a_revoir'])
c,x=node(I,B,M,'--accepter');ok('mise à jour acceptée',c==0 and J(M+'/installed-version.json')['version_modele']=='4.0.0',x)
ok('placement et adaptations conservés',J(M+'/placement.json')['position']==[12.5,3,-40] and os.path.exists(M+'/integration/code.txt') and J(M+'/overrides.json')['references'][1]=='n1-canape')
W(M+'/overrides.json',dict(references=['n1-suspension-1']));c,x=node(I,'--retour',M);ok('retour à la version précédente',c==0 and J(M+'/imported-model/manifest.json')['version_modele']!='4.0.0',x)
c,x=node(I,B,M);ok('référence locale cassée signalée avec son remplaçant',c==2 and 'n1-suspension-1 → n1-lustre' in x,x)
open(B+'/data/ancres.json','a',encoding='utf-8').write(' ');c,x=node(I,B,M,'--accepter');ok('archive abîmée refusée',c==1 and 'modifié' in x,x)
shutil.rmtree(T);print(N,'contrôles réussis')
