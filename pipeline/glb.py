"""Exporte la maison en glTF 2.0 binaire. Sans Blender.
  python3 pipeline/glb.py                          -> exports/house.glb, house-collisions.glb, house-navmesh.glb
  python3 pipeline/glb.py --objets n1-canape,n2-table-repas --sortie objet.glb
  python3 pipeline/glb.py --niveaux n1             (sous-ensemble ; accepte rdc,n1,n2,combles,ext)
Hiérarchie : maison > niveau > niveau_categorie > objet > partie. Repère glTF : X=x, Y=z, Z=-y (mètres)."""
import argparse,struct,io,math
from PIL import Image
from sortie import *
import textures,donnees
CV=lambda P:np.c_[P[:,0],P[:,2],-P[:,1]]
c3=lambda p:[round(float(p[0]),5),round(float(p[2]),5),round(float(-p[1]),5)]
_lire=lambda n:json.load(open(donnees.OUT+n+'.json',encoding='utf-8'))
def altitude(s,x,y):
    """hauteur d'une surface de marche en (x, y) : constante, ou linéaire de z à z_arrivee le long de direction"""
    if s['type']=='plat': return s['z']
    x0,y0,x1,y1=s['rect'];dx,dy,_=s['direction'];t=((x-x0)/(x1-x0) if dx>0 else (x1-x)/(x1-x0)) if dx else ((y-y0)/(y1-y0) if dy>0 else (y1-y)/(y1-y0))
    return s['z']+(s['z_arrivee']-s['z'])*t
class Glb:
    def __init__(s,extras): s.b=bytearray();s.j=dict(asset=dict(version='2.0',generator='house-interior pipeline/glb.py',extras=extras),scene=0,scenes=[dict(name='scene',nodes=[])],nodes=[],meshes=[],materials=[],accessors=[],bufferViews=[],buffers=[{}])
    def vue(s,o,cible=None):
        while len(s.b)%4: s.b.append(0)
        v=dict(buffer=0,byteOffset=len(s.b),byteLength=len(o));s.b+=o
        if cible: v['target']=cible
        s.j['bufferViews'].append(v);return len(s.j['bufferViews'])-1
    def acc(s,a,typ,cible=None,norm=False,mm=False):
        ct={'f4':5126,'u4':5125,'u2':5123,'u1':5121}[a.dtype.str[1:]];q=dict(bufferView=s.vue(a.tobytes(),cible),componentType=ct,count=len(a),type=typ)
        if norm: q['normalized']=True
        if mm: q['min'],q['max']=[float(x) for x in np.atleast_1d(a.min(0))],[float(x) for x in np.atleast_1d(a.max(0))]
        s.j['accessors'].append(q);return len(s.j['accessors'])-1
    def noeud(s,nom,parent=None,**k):
        s.j['nodes'].append(dict(name=nom,**k));i=len(s.j['nodes'])-1
        if parent is None: s.j['scenes'][0]['nodes'].append(i)
        else: s.j['nodes'][parent].setdefault('children',[]).append(i)
        return i
    def image(s,o,mime,nom): s.j.setdefault('images',[]).append(dict(bufferView=s.vue(o),mimeType=mime,name=nom));s.j.setdefault('samplers',[dict(magFilter=9729,minFilter=9987,wrapS=10497,wrapT=10497)]);s.j.setdefault('textures',[]).append(dict(source=len(s.j['images'])-1,sampler=0));return len(s.j['textures'])-1
    def ecrire(s,f):
        while len(s.b)%4: s.b.append(0)
        s.j['buffers'][0]['byteLength']=len(s.b);j=json.dumps({k:v for k,v in s.j.items() if v!=[]},ensure_ascii=False,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
        os.makedirs(os.path.dirname(os.path.abspath(f)),exist_ok=True)
        with open(f,'wb') as o: o.write(struct.pack('<III',0x46546C67,2,28+len(j)+len(s.b))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(s.b),0x004E4942)+s.b)
        print(os.path.relpath(f,RACINE),round(os.path.getsize(f)/1e6,1),'Mo',len(s.j['nodes']),'nœuds',len(s.j['meshes']),'maillages')
def matiere(g,n,MAT,cache):
    if n in cache: return cache[n]
    M=MAT[n];col=[float(c) for c in M['col'][:3]];p=dict(metallicFactor=float(M['metal']),roughnessFactor=float(M['rough']));m=dict(name=n,pbrMetallicRoughness=p,extras=dict(id=n))
    if n=='verre': p.update(baseColorFactor=[1,1,1,.09],roughnessFactor=.02);m.update(alphaMode='BLEND',doubleSided=True)
    elif n=='miroir': p.update(baseColorFactor=[.807,.831,.823,1],roughnessFactor=0.0,metallicFactor=1.0)
    elif M['emit']:
        k=max(col);p['baseColorFactor']=[0,0,0,1];m['emissiveFactor']=[c/k for c in col];m['extensions']=dict(KHR_materials_emissive_strength=dict(emissiveStrength=float(M['emit'])));g.j['extensionsUsed']=['KHR_materials_emissive_strength']
    else:
        if 'map' in M:
            k=('t',M['map'],tuple(col) if max(col)>1 else None)
            if k not in cache:
                im=Image.open(textures.image(M['map'],MAT)).convert('RGB')
                if k[2]: im=Image.fromarray((textures.l2s(textures.s2l(np.asarray(im)/255.)*np.array(col))*255+.5).astype('u1')) # gain > 1 : intégré à la texture
                b=io.BytesIO();im.save(b,'JPEG',quality=90,subsampling=0);cache[k]=g.image(b.getvalue(),'image/jpeg',M['map']+('' if not k[2] else '@'+n))
            p['baseColorTexture']=dict(index=cache[k])
            if k[2]: col=[1,1,1]
        p['baseColorFactor']=[min(1,c) for c in col]+[1]
        if 'nmap' in M:
            k=('n',M['nmap'])
            if k not in cache: b=io.BytesIO();Image.open(textures.image(M['nmap'],MAT)).convert('RGB').save(b,'JPEG',quality=90,subsampling=0);cache[k]=g.image(b.getvalue(),'image/jpeg',M['nmap'])
            m['normalTexture']=dict(index=cache[k],scale=float(M['ns'] or 1))
        if M['kind'] in('voile','decoupe'): m['doubleSided']=True
        if M['kind']=='decoupe': m['alphaMode']='BLEND'
    g.j['materials'].append(m);cache[n]=len(g.j['materials'])-1;return cache[n]
def maison(f,niveaux=None,objets=None,ver=None):
    G,B,I=donnees.charger();LUM=lire_lumiere(G,False);bb=donnees.boites(G);inv={o['id']:o for o in _lire('objets')['objets']};inter=_lire('interactions')['interactions']
    ok=lambda i:(not niveaux or donnees.niveau(i) in niveaux) and (not objets or i in objets or i.split('--')[0] in objets)
    g=Glb(dict(batiment=B['id'],version_modele=ver));C={};N={};ND={}
    rac=g.noeud(B['id'],extras=dict(id=B['id'],type='batiment',nom=B['nom']));VU={n:c['visible_par_defaut'] for c in _lire('couches')['couches'].values() for n in c['noeuds']}
    def noeud(i):
        if i in ND: return ND[i]
        o=inv[i];n=o['niveau']
        if o['parent']: pi=noeud(o['parent']);pp=inv[o['parent']]['position']
        else:
            if n not in N: N[n]=g.noeud(n,rac,extras=dict(id=n,type='niveau'))
            k=f"{n}_{o['categorie']}"
            if k not in N: N[k]=g.noeud(k,N[n],extras=dict(id=k,type='couche',categorie=o['categorie'],**({} if VU[k] else dict(visible_par_defaut=False))))
            pi=N[k];pp=(0,0,0)
        x=dict(id=i,nom=o['nom'],type='objet',categorie=o['categorie'],niveau=n,comportement=o['comportement'])
        if o['piece']: x['piece']=o['piece']
        q=next((q for q in inter if q['objet']==i),None)
        if q: x['interaction']=q['id'];x['angle_ouvert_deg']=q['angle_ouvert_deg'];x['etat_par_defaut']=q['etat_par_defaut'];x.update({'translation_ouverte_m':q['translation_ouverte_m']} if 'translation_ouverte_m' in q else {})
        ND[i]=g.noeud(i,pi,translation=c3(np.array(o['position'])-pp),extras=x);return ND[i]
    prim={}
    for i,k,d,t in donnees.morceaux(G):
        if not ok(i) or not len(t): continue
        o=G['obj'][k];mi=o['mi'][o['tp']][t];off=np.array(inv[i]['position'])-(np.array(G['dyns'][d]['pivot']) if d else 0)
        for m in np.unique(mi):
            l=o['T'][t[mi==m]].ravel();uv=o['u0'][l];uv=uv-np.floor(uv.min(0));A=[CV(o['P'][l]-off),CV(o['N'][l]),np.c_[uv[:,0],1-uv[:,1]]]
            A+=[np.c_[o['u1'][l][:,0],1-o['u1'][l][:,1]]] if o['u1'] is not None else [np.sqrt(np.clip(LUM[k][l]/4,0,1)) if LUM else None]
            prim.setdefault(i,[]).append((o['mats'][m],k[0]=='A' and k[1],A))
    for s in G['specials']:
        if not ok(s['ob']): continue
        P=CV(np.array(s['P'])-inv[s['ob']]['position'])[[0,1,2,0,2,3]];nn=np.cross(P[1]-P[0],P[2]-P[0]);nn/=np.linalg.norm(nn);prim.setdefault(s['ob'],[]).append(('miroir' if s['kind']=='mirror' else 'verre',None,[P,np.repeat(nn[None],6,0),np.tile([0.,0.],(6,1)),None]))
    for i in sorted(prim):
        L=[]
        # regroupe par matière
        for (m,z) in sorted({(a,b or '') for a,b,_ in prim[i]}):
            Q=[A for a,b,A in prim[i] if a==m and (b or '')==z];cols=[np.concatenate([A[c] for A in Q]).astype('f4') for c in range(3)];ex=None if Q[0][3] is None else np.concatenate([A[3] for A in Q]).astype('f4')
            K=np.concatenate([np.round(cols[0],5),np.round(cols[1],3),np.round(cols[2],5)]+([ex] if ex is not None else []),1).astype('f4');K=np.ascontiguousarray(K);_,ix,inv_=np.unique(K.view(np.dtype((np.void,K.shape[1]*4))).ravel(),return_index=True,return_inverse=True);inv_=inv_.ravel()
            n=cols[1][ix];ln=np.linalg.norm(n,axis=1,keepdims=True);n=np.where(ln>1e-6,n/np.maximum(ln,1e-6),[0,1,0]).astype('f4')
            at=dict(POSITION=g.acc(cols[0][ix],'VEC3',34962,mm=True),NORMAL=g.acc(n,'VEC3',34962),TEXCOORD_0=g.acc(cols[2][ix],'VEC2',34962))
            pr=dict(attributes=at,indices=g.acc(inv_.astype('u2' if len(ix)<65535 else 'u4'),'SCALAR',34963),material=matiere(g,m,G['MAT'],C))
            if ex is not None and z: at['TEXCOORD_1']=g.acc(ex[ix],'VEC2',34962);pr.update(extras=dict(lightmap=f'L{z}')) if LUM else None
            elif ex is not None: at['_LUMIERE']=g.acc(np.c_[ex[ix]*255+.5,np.full(len(ix),255)].astype('u1'),'VEC4',34962,norm=True)
            L.append(pr)
        g.j['meshes'].append(dict(name=i,primitives=L));g.j['nodes'][noeud(i)]['mesh']=len(g.j['meshes'])-1
    # une animation d'ouverture par vantail
    for q in inter:
        if q['objet'] not in ND: continue
        n=13;u=np.linspace(0,1,n);a=np.radians(q['angle_ouvert_deg'])*(u*u*(3-2*u))/2
        t=g.acc((u*q['duree_s']).astype('f4'),'SCALAR',mm=True);gl=q.get('translation_ouverte_m')
        r=g.acc((np.array(g.j['nodes'][ND[q['objet']]]['translation'])+(u*u*(3-2*u))[:,None]*np.array(c3(gl))).astype('f4'),'VEC3') if gl else g.acc(np.c_[0*u,np.sin(a),0*u,np.cos(a)].astype('f4'),'VEC4')
        g.j.setdefault('animations',[]).append(dict(name='ouvrir:'+q['objet'],samplers=[dict(input=t,output=r)],channels=[dict(sampler=0,target=dict(node=ND[q['objet']],path='translation' if gl else 'rotation'))],extras=dict(statut=q['statut'])))
    g.ecrire(f)
def _boite(b,P=None):
    x0,y0,x1,y1,z0,z1=b;F=[]
    v=lambda x,y,z:(x,y,z)
    for q in(((x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)),((x1,y1,z0),(x0,y1,z0),(x0,y1,z1),(x1,y1,z1)),((x0,y1,z0),(x0,y0,z0),(x0,y0,z1),(x0,y1,z1)),((x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)),((x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)),((x0,y1,z0),(x1,y1,z0),(x1,y0,z0),(x0,y0,z0))): F+=[q[0],q[1],q[2],q[0],q[2],q[3]]
    return np.array(F,float)
def _simple(g,nom,parent,T,extras,orig=(0,0,0)):
    P=CV(T-np.array(orig)).astype('f4');u,ix=np.unique(np.round(P,5),axis=0,return_inverse=True);g.j['meshes'].append(dict(name=nom,primitives=[dict(attributes=dict(POSITION=g.acc(u.astype('f4'),'VEC3',34962,mm=True)),indices=g.acc(ix.ravel().astype('u2'),'SCALAR',34963))]));return g.noeud(nom,parent,mesh=len(g.j['meshes'])-1,translation=c3(orig),extras=extras)
def collisions(f,ver=None):
    nav=_lire('navigation');B=json.load(open(RACINE+'/core/data/building.json',encoding='utf-8'));g=Glb(dict(batiment=B['id'],version_modele=ver,role='collisions'));r=g.noeud('collisions',extras=dict(id=B['id'],type='collisions'));c={};grp={k:g.noeud('col_'+k,r) for k in('obstacles','portes','sols','rampes')}
    def nm(o): c[o]=c.get(o,0)+1;return f'col-{o}-{c[o]}'
    for o in nav['obstacles']: _simple(g,nm(o['objet']),grp['obstacles'],_boite(o['boite']),dict(objet=o['objet'],niveau=o['niveau'],classe=o['classe']))
    for o in nav['portes']: _simple(g,nm(o['objet']),grp['portes'],_boite(o['boite']),dict(objet=o['objet'],interaction=o['interaction'],active_si='ferme',etat_par_defaut=o['etat_par_defaut']))
    for s in nav['surfaces']:
        x0,y0,x1,y1=s['rect'];z=s['z']
        if s['type']=='plat': _simple(g,nm(s['objet']),grp['sols'],_boite([x0,y0,x1,y1,z-.1,z]),dict(objet=s['objet'],niveau=s['niveau']))
        else:
            p=lambda x,y,d=0:(x,y,altitude(s,x,y)-d);T=[]
            for q in((p(x0,y0),p(x1,y0),p(x1,y1),p(x0,y1)),(p(x0,y1,.12),p(x1,y1,.12),p(x1,y0,.12),p(x0,y0,.12)),(p(x0,y0,.12),p(x1,y0,.12),p(x1,y0),p(x0,y0)),(p(x1,y1,.12),p(x0,y1,.12),p(x0,y1),p(x1,y1)),(p(x0,y1,.12),p(x0,y0,.12),p(x0,y0),p(x0,y1)),(p(x1,y0,.12),p(x1,y1,.12),p(x1,y1),p(x1,y0))): T+=[q[0],q[1],q[2],q[0],q[2],q[3]]
            _simple(g,nm(s['objet']),grp['rampes'],np.array(T,float),dict(objet=s['objet'],niveau=s['niveau'],note='rampe : escalier ou sol en pente'))
    g.ecrire(f)
def navmesh(f,rayon=0.,hauteur=1.75,ver=None):
    from shapely.geometry import box as bx,Polygon
    from shapely.ops import unary_union
    from shapely import constrained_delaunay_triangles as cdt
    nav=_lire('navigation');B=json.load(open(RACINE+'/core/data/building.json',encoding='utf-8'));g=Glb(dict(batiment=B['id'],version_modele=ver,role='navmesh',rayon_agent=rayon,hauteur_agent=hauteur));r=g.noeud('navmesh',extras=dict(id=B['id'],type='navmesh',portes='considérées ouvertes'))
    zs={}
    for s in nav['surfaces']:
        if s['type']=='plat': zs.setdefault((s['niveau'],s['z']),[]).append(s['rect'])
    rampes=[s for s in nav['surfaces'] if s['type']=='rampe']
    for (n,z),L in sorted(zs.items()):
        u=unary_union([bx(*q) for q in L]).buffer(1e-4,join_style=2);ob=[bx(o['boite'][0]-rayon,o['boite'][1]-rayon,o['boite'][2]+rayon,o['boite'][3]+rayon) for o in nav['obstacles'] if o['boite'][4]<z+hauteur and o['boite'][5]>z+.36]
        for s in rampes: # sous une rampe qui part de ce sol, on ne passe pas : seuls ses 45 premiers centimètres sont de plain-pied
            if s['niveau']!=n or abs(s['z']-z)>.3 or s['z_arrivee']<z+1: continue
            (x0,y0,x1,y1),(dx,dy,_)=s['rect'],s['direction'];ob.append(bx(x0+.45*max(dx,0),y0+.45*max(dy,0),x1+.45*min(dx,0),y1+.45*min(dy,0)))
        if n=='combles': d=(B['enveloppe']['faitage_z_interieur']-B['niveaux']['combles']['sol']-hauteur)/B['enveloppe']['pente_toit'];u=u.intersection(bx(5-d,0,5+d,9)) # hauteur libre
        u=u.difference(unary_union(ob)).simplify(.005) if ob else u;T=[]
        for p in(u.geoms if u.geom_type!='Polygon' else [u]):
            if p.area<.15: continue
            for t in cdt(p).geoms: c=list(t.exterior.coords)[:3];c=c if t.exterior.is_ccw else c[::-1];T+=[(a,b,z) for a,b in c]
        if T: _simple(g,f'nav-{n}-{z:g}',r,np.array(T),dict(niveau=n,z=z,type='plat'))
    vus={}
    for s in rampes:
        (x0,y0,x1,y1),(dx,dy,_)=s['rect'],s['direction'];i=s['objet'];vus[i]=vus.get(i,0)+1;u=bx(x0+rayon*abs(dy),y0+rayon*abs(dx),x1-rayon*abs(dy),y1-rayon*abs(dx))
        zm=(s['z'],s['z_arrivee']);ob=[bx(o['boite'][0]-rayon,o['boite'][1]-rayon,o['boite'][2]+rayon,o['boite'][3]+rayon) for o in nav['obstacles'] if o['niveau']==s['niveau']=='ext' and o['boite'][4]<min(zm)+hauteur and o['boite'][5]>max(zm)+.36]
        u=u.difference(unary_union(ob)).simplify(.005) if ob else u;T=[]
        for q in(u.geoms if u.geom_type!='Polygon' else [u]):
            if q.area<.15: continue
            for t in cdt(q).geoms: c=list(t.exterior.coords)[:3];c=c if t.exterior.is_ccw else c[::-1];T+=[(a,b,altitude(s,a,b)) for a,b in c]
        if T: _simple(g,'nav-'+i+('' if vus[i]==1 else f'-{vus[i]}'),r,np.array(T),dict(niveau=s['niveau'],type='rampe',**(dict(relie=['n2','combles']) if i=='n2-escalier' else {})))
    g.ecrire(f)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--niveaux');a.add_argument('--objets');a.add_argument('--sortie');a.add_argument('--rayon',type=float,default=0);a.add_argument('--hauteur',type=float,default=1.75);q=a.parse_args()
    v=json.load(open(RACINE+'/version.json',encoding='utf-8'))['modele'];X=RACINE+'/exports/'
    if q.niveaux or q.objets: maison(os.path.abspath(q.sortie or X+'extrait.glb'),q.niveaux and q.niveaux.split(','),q.objets and q.objets.split(','),v)
    else: maison(X+'house.glb',ver=v);collisions(X+'house-collisions.glb',v);navmesh(X+'house-navmesh.glb',q.rayon,q.hauteur,v)
