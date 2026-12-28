"""Construit la maison (Blender requis) et écrit core/geometry/geometrie.npz : la géométrie complète, triangulée,
avec l'identifiant d'objet de chaque face. Tous les exports (application, GLB, données) partent de ce fichier.
Usage : python3 pipeline/geometrie.py [--garde GABC]
--garde : étages dont on reprend les formes denses déjà enregistrées (GABCXN : seules les faces planes changent). Les tissus simulés et les modèles
allégés ne retombent pas au même millimètre d'une machine à l'autre : sans cela, la lumière d'un étage que l'on n'a pas touché serait à recalculer."""
from scene import *
from sortie import ecrire_geometrie,lire_geometrie
TOLERANCE=.03 # mètres, entre un meuble du modèle et sa forme enregistrée : tissus et modèles allégés s'écartent de 12 mm au plus entre Windows et Linux
def extraire():
    out={};noms=sorted(OBJ);ix={n:i for i,n in enumerate(noms)}
    for kind,D_ in(('A',{z:q[0] for z,q in ARCH.items()}),('D',DENSE)):
        for k,o in D_.items():
            me=o.data;me.calc_loop_triangles();nl=len(me.loops);f=lambda n,s,d='f4':np.empty(n*s,d)
            co=f(len(me.vertices),3);me.vertices.foreach_get('co',co);vi=f(nl,1,'i4');me.loops.foreach_get('vertex_index',vi)
            no=f(nl,3);me.corner_normals.foreach_get('vector',no);u=f(nl,2);me.uv_layers['u0'].data.foreach_get('uv',u)
            u1=None
            if 'u1' in me.uv_layers: u1=f(nl,2);me.uv_layers['u1'].data.foreach_get('uv',u1);u1=u1.reshape(-1,2)
            nt=len(me.loop_triangles);tl=f(nt,3,'i4');me.loop_triangles.foreach_get('loops',tl);tp=f(nt,1,'i4');me.loop_triangles.foreach_get('polygon_index',tp)
            mi=f(len(me.polygons),1,'i4');me.polygons.foreach_get('material_index',mi)
            g=None
            if kind=='A': g=[p['grp'] for p in ARCH[k][1] for _ in p['T']];tg=[ix[p['ob']] for p in ARCH[k][1] for _ in p['T']]
            else: tg=[ix[t] for t,q in zip(dense_ob[k],dense[k]) for _ in q[2]]
            assert len(tg)==len(me.polygons)
            out[kind+k]=dict(P=co.reshape(-1,3)[vi],N=no.reshape(-1,3),u0=u.reshape(-1,2),u1=u1,T=tl.reshape(-1,3),tp=tp,mi=mi,mats=[m.name for m in me.materials],grp=g,ob=np.array(tg,'i4'))
    MM={k:{a:(b if a!='files' else {c:os.path.relpath(d,D).replace(os.sep,'/') for c,d in sorted(b.items())}) for a,b in v.items()} for k,v in MAT.items() if k in used}
    lum=[dict(objet=t,**{a:b for a,b in q.items() if a!='ob'}) for q,t in zip(lights,lights.tags)]
    return dict(obj=out,noms=noms,OBJ=OBJ,specials=specials,dyns={k:dict(v,objet=dense_ob[k][0]) for k,v in dyns.items()},
        solids=list(solids),solids_ob=solids.tags,floors=list(floors),floors_ob=floors.tags,lights=lum,MAT=MM,VIEWS=VIEWS,ROOMS=ROOMS,ROOM_IDS=ROOM_IDS,ZH=ZH,ridge=ridge,sl=sl,xf=XR)
def encombrements(noms,P):
    """{objet : boîte englobante} d'après le nom de l'objet de chaque point"""
    n,i=np.unique(noms,return_inverse=True);a,b=np.full((len(n),3),np.inf),np.full((len(n),3),-np.inf);np.minimum.at(a,i,P);np.maximum.at(b,i,P);return dict(zip(n.tolist(),np.c_[a,b]))
def reprend(soude=False):
    """donne à la scène les formes denses de core/geometry, celles que l'application affiche. Faces et coins restent dans l'ordre du fichier, pour le
    calcul de la lumière ; soude réunit les sommets confondus, pour l'arrondi des arêtes des images calculées. S'arrête si une face plane ou un meuble a changé."""
    A=lire_geometrie()
    for k,o in A['obj'].items():
        ob=bpy.data.objects[f'{k[0]}_{k[1:]}'];me=ob.data
        if len(me.loops)==len(o['P']):
            co=np.empty(len(me.vertices)*3,'f4');me.vertices.foreach_get('co',co);vi=np.empty(len(me.loops),'i4');me.loops.foreach_get('vertex_index',vi)
            if np.abs(co.reshape(-1,3)[vi]-o['P']).max()<2e-4: continue
        assert k[0]=='D',f'{k} : le modèle a changé depuis core/geometry ; relancer geometrie.py, puis la lumière'
        # un meuble déplacé, refait, ajouté ou retiré se voit à son encombrement
        co=np.empty(len(me.vertices)*3,'f4');me.vertices.foreach_get('co',co);vi=np.empty(len(me.loops),'i4');me.loops.foreach_get('vertex_index',vi);nc=np.empty(len(me.polygons),'i4');me.polygons.foreach_get('loop_total',nc)
        a=encombrements(np.repeat([t for t,q in zip(dense_ob[k[1:]],dense[k[1:]]) for _ in q[2]],nc),co.reshape(-1,3)[vi]);b=encombrements(np.array(A['noms'])[o['ob'][np.repeat(o['tp'],3)]],o['P'][o['T'].ravel()])
        change=sorted(q for q in {*a,*b} if q not in a or q not in b or np.abs(a[q]-b[q]).max()>TOLERANCE)
        assert not change,f'{k} : meubles changés depuis core/geometry, {change[:6]} ; relancer geometrie.py, puis la lumière'
        if soude:
            _,ix,vi=np.unique(o['P'],axis=0,return_index=True,return_inverse=True);t=vi.ravel()[o['T']];b=(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2])&(t[:,0]!=t[:,2])
            Vs,Fs,mi,c=o['P'][ix],t[b],o['mi'][o['tp'][b]],o['T'][b].ravel()
        else: # les coins d'une face se suivent dans le fichier
            d=np.full(len(o['mi']),1<<30);np.minimum.at(d,o['tp'],o['T'].min(1));d=np.r_[d,len(o['P'])];assert (np.diff(d)>2).all(),k
            Vs,Fs,mi,c=o['P'],[range(a,b) for a,b in zip(d,d[1:])],o['mi'],np.arange(len(o['P']))
        n=bpy.data.meshes.new(me.name);n.from_pydata(Vs.tolist(),[],[list(map(int,f)) for f in Fs])
        for m in o['mats']: n.materials.append(bpy.data.materials[m])
        n.polygons.foreach_set('material_index',mi);n.polygons.foreach_set('use_smooth',np.ones(len(mi),bool))
        n.uv_layers.new(name='u0').data.foreach_set('uv',o['u0'][c].ravel());n.normals_split_custom_set(o['N'][c].tolist());n.update()
        ob.data=n;print('géométrie enregistrée reprise :',k,len(mi),'faces',flush=True)
def garde(G,zones):
    """remet dans G les formes denses enregistrées des étages cités"""
    A=lire_geometrie();ix={n:i for i,n in enumerate(G['noms'])};zone=lambda k:G['dyns'][k[1:]]['zone'] if k[1:] in G['dyns'] else k[1]
    for k in [k for k in G['obj'] if k[0]=='D' and zone(k) in zones]:
        o=A['obj'][k];assert o['mats']==G['obj'][k]['mats'] and len(o['mi'])>0,k
        G['obj'][k]=dict(o,ob=np.array([ix[A['noms'][i]] for i in o['ob']],'i4'));print('repris tel quel :',k,flush=True)
    return G
if __name__=='__main__':
    G=extraire();ecrire_geometrie(garde(G,sys.argv[2]) if sys.argv[1:2]==['--garde'] else G)
    import textile;textile.menage()
