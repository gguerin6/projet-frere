"""Précalcul de la lumière (Blender Cycles, CPU). Usage : python3 pipeline/bake.py ABCGXN 72 256 32 ; puis python3 pipeline/lumiere.py <mêmes zones>.
Les trois nombres : échantillons par point des cartes, échantillons par sommet des objets, échantillons du soleil direct ; 0 saute l'étape.
Zones : G rdc, A 1er, B 2e, C combles, X extérieur, N neige. Plusieurs zones peuvent être calculées en parallèle, dans des processus
distincts (MAISON_THREADS = nombre de fils par processus), après un geometrie.py. Chaque carte est calculée en deux moitiés
indépendantes (72 = 2 x 36 échantillons) : lumiere.py ne garde que les nuances présentes dans les deux. Le rayonnement direct du soleil est
calculé à part (moins d'une minute par zone) : lumiere.py le retire et l'application le dessine en temps réel, avec des ombres nettes.
En deux passes, bien plus vite et avec moins de grain : une première, grossière, de toutes les zones (16 48 8, puis lumiere.py), puis la bonne avec
--affine : au-delà du premier rebond, la lumière vient de la première (raccourci.py). La neige, qui change la lumière du dehors, se calcule toujours en entier.
Un métal n'a pas de couleur diffuse : son précalcul donne zéro, et ses reflets s'éteindraient dans l'application. Sa lumière est donc mesurée à part, sur
des points blancs mats posés à sa surface ; --metaux ne refait que cela. De même pour les deux côtés de chaque vitre dépolie (core/lighting/vitres.json),
seule chose que refait --vitres. Les grands meubles ont leur propre carte, à la place d'une valeur par sommet (meubles.py) ; --meubles ne refait que celle-là. Les grandes faces qui n'ont de sommets qu'à leurs coins (maisons du lointain,
vantail d'une seule pièce) sont mesurées en pleine surface ; --pans ne refait que cela."""
import copy,json,os,sys,time
AFFINE,METAUX,VITRES,SEULS_PANS,MEUBLES=(a in sys.argv for a in('--affine','--metaux','--vitres','--pans','--meubles'));sys.argv=[a for a in sys.argv if a not in('--affine','--metaux','--vitres','--pans','--meubles')]
sys.path.insert(0,os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'core','model'))
import plan;ORIGINE=copy.deepcopy(plan.MAT)  # couleurs avant que scene.py ne les adapte à ses images réduites
from scene import *
import raccourci as rc
zs=sys.argv[1]; spp,vs,sol=[int(sys.argv[i]) if len(sys.argv)>i else d for i,d in((2,72),(3,256),(4,32))]
BK=RACINE+'/.cache/bk'+'-soir'*SOIR+'/';os.makedirs(BK,exist_ok=True)
b=sc.render.bake;b.use_pass_direct=b.use_pass_indirect=True;b.use_pass_color=False;b.margin=4;b.margin_type='EXTEND';b.use_clear=True
C.use_adaptive_sampling=False;C.use_denoising=False
def sel(o):
    for q in bpy.data.objects:q.select_set(False)
    o.select_set(True);bpy.context.view_layer.objects.active=o
from geometrie import reprend
from sortie import cle_vitre,lire_geometrie
reprend()  # la lumière doit toujours correspondre à la géométrie enregistrée, pas aux tissus que cette machine simulerait
import meubles;AVEC=meubles.pose(DENSE,'' if SOIR or METAUX or VITRES or SEULS_PANS else zs)  # étages dont les grands meubles ont leur carte
def depolis():
    """vitres dépolies : elles arrêtent le soleil et répandent sa lumière (même verre que givree() dans photos.py) ; les vitres claires laissent tout passer et n'ont pas à être là"""
    m=bpy.data.materials.new('vitre depolie');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();a,d,x,s=(nt.nodes.new('ShaderNode'+t) for t in('BsdfTranslucent','BsdfDiffuse','MixShader','OutputMaterial'))
    a.inputs[0].default_value,d.inputs[0].default_value,x.inputs[0].default_value=(.92,.95,.95,1),(.85,.89,.89,1),.45
    for i,o in((a.outputs[0],x.inputs[1]),(d.outputs[0],x.inputs[2]),(x.outputs[0],s.inputs[0])): nt.links.new(i,o)
    for q in specials:
        if not q.get('frost') or q['zone']=='N': continue
        k=q.get('dyn');P=np.array(q['P'],float)-(dyns[k]['pivot'] if k else 0);me=bpy.data.meshes.new('depoli');me.from_pydata(P.tolist(),[],[(0,1,2,3)]);me.materials.append(m)
        o=bpy.data.objects.new('depoli',me);sc.collection.objects.link(o);o.parent=DENSE.get(k)  # la vitre suit son vantail
depolis()
if AFFINE: assert rc.connues()==rc.ETAGES and rc.raccourci(rc.moyennes(ORIGINE)),'--affine : première passe de toutes les zones nécessaire'
def soleil_seul(on):
    """ne laisse que le soleil et son rayonnement direct"""
    for o in bpy.data.objects:
        if o.type=='LIGHT' and o.data.type!='SUN': o.hide_render=on
    for m in bpy.data.materials:
        if m.name in MAT and MAT[m.name]['emit']: next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Emission Strength'].default_value=0 if on else MAT[m.name]['emit']*.8
    next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND').inputs[1].default_value=0 if on else CIEL
    b.use_pass_indirect=not on;rc.actif(not on)
def carte(z,n,g,marge=4,nom='L'):
    """lumière reçue par les faces planes de l'étage (L) ou par ses grands meubles (M) : (R, R, 4), alpha = 1 là où une face couvre le point ; n échantillons, graine g"""
    o=DENSE[z] if nom=='M' else ARCH[z][0];sel(o);R=RES[z];im=bpy.data.images.new(nom+z,R,R,alpha=True,float_buffer=True);im.colorspace_settings.name='Linear Rec.709' if 'Linear Rec.709' in [i.name for i in bpy.types.Image.bl_rna.properties['colorspace_settings'].fixed_type.properties['name'].enum_items] else im.colorspace_settings.name
    for m in o.data.materials:
        nt=m.node_tree;q=nt.nodes.get('BK') or nt.nodes.new('ShaderNodeTexImage');q.name='BK';q.image=im;nt.nodes.active=q
    o.data.uv_layers.active=o.data.uv_layers['u1']
    C.samples=max(1,n);C.seed=g;bpy.ops.object.bake(type='DIFFUSE',uv_layer='u1',use_clear=True,margin=marge)
    a=np.empty(R*R*4,'f');im.pixels.foreach_get(a);C.seed=0;bpy.data.images.remove(im);return a.reshape(R,R,4)
BLANC=bpy.data.materials.new('blanc mat');BLANC.use_nodes=True;next(n for n in BLANC.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Roughness'].default_value=1
def mates(P,N,n,g):
    """lumière reçue par de minuscules triangles blancs mats, à un millimètre de points donnés (position, orientation)"""
    a=np.cross(N,np.where(abs(N[:,2:])<.9,(0,0,1.),(1.,0,0)));a/=np.linalg.norm(a,axis=1)[:,None];e=np.cross(N,a);c=P+N*.001
    q=np.stack([c+a*5e-4,c-a*2.5e-4+e*4.3e-4,c-a*2.5e-4-e*4.3e-4],1).reshape(-1,3);me=bpy.data.meshes.new('mates');me.from_pydata(q.tolist(),[],np.arange(len(q)).reshape(-1,3).tolist())
    me.materials.append(BLANC);o=bpy.data.objects.new('mates',me);sc.collection.objects.link(o)
    for k in('diffuse','glossy','transmission','shadow'): setattr(o,'visible_'+k,False)  # ils ne se cachent pas la lumière les uns aux autres
    me.color_attributes.active_color=me.color_attributes.new('L','FLOAT_COLOR','CORNER')
    sel(o);C.samples=max(1,n//3);C.seed=g;bpy.ops.object.bake(type='DIFFUSE',target='VERTEX_COLORS');C.seed=0
    v=np.empty(len(me.loops)*4,'f');me.color_attributes['L'].data.foreach_get('color',v);bpy.data.objects.remove(o);bpy.data.meshes.remove(me);return v.reshape(-1,3,4)[...,:3].mean(1)
def metal(me):
    """faces métalliques d'un objet"""
    i=np.empty(len(me.polygons),'i4');me.polygons.foreach_get('material_index',i);return np.flatnonzero(np.isin(i,[k for k,m in enumerate(me.materials) if m and MAT.get(m.name,{}).get('metal',0)>.5 and MAT[m.name]['kind']!='mirror']))
def metaux_carte(z,suites):
    o,_=ARCH[z];me=o.data;u=me.uv_layers['u1'].data;L=[]
    for p in(me.polygons[int(i)] for i in metal(me)): # points de la carte dans le rectangle de chaque face, ramenés à elle
        co=np.array([me.vertices[v].co for v in p.vertices]);px=np.array([u[l].uv for l in p.loop_indices])*RES[z];x,y=np.meshgrid(*(np.arange(int(np.floor(q.min())),int(np.ceil(q.max()))) for q in px.T))
        A=np.linalg.lstsq(np.c_[px,np.ones(len(px))],co,rcond=None)[0];q=np.clip(np.c_[x.ravel()+.5,y.ravel()+.5,np.ones(x.size)]@A,co.min(0),co.max(0));L.append((y.ravel(),x.ravel(),q,np.tile(p.normal,(x.size,1))))
    if not L: return
    y,x,P,N=map(np.concatenate,zip(*L));i=np.unique(y*RES[z]+x,return_index=True)[1];y,x,P,N=y[i],x[i],P[i],N[i]  # deux triangles par face
    for suf,n,g in suites: f=BK+f'L{z}.{suf}.npy';a=np.load(f);a[y,x,:3]=mates(P,N,n,g);np.save(f,a)
def points_metal(k):
    """coins de faces métalliques d'un objet ou d'un vantail : leurs rangs, puis leur place et leur orientation dans la maison"""
    me=DENSE[k].data;i=np.concatenate([np.empty(0,int),*(np.array(me.polygons[int(p)].loop_indices) for p in metal(me))]).astype(int)
    if not len(i): return i,np.empty((0,6))
    v=np.empty(len(me.loops),'i4');me.loops.foreach_get('vertex_index',v);P=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',P);N=np.empty(len(me.loops)*3,'f');me.corner_normals.foreach_get('vector',N)
    bpy.context.view_layer.update();W=np.array(DENSE[k].matrix_world);return i,np.c_[P.reshape(-1,3)[v[i]]@W[:3,:3].T+W[:3,3],N.reshape(-1,3)[i]@W[:3,:3].T]
def metaux_objets(z,suf,n):
    """objets de l'étage et vantaux de ses portes : le cadre d'une porte de douche est en laiton"""
    if z not in DENSE: return
    L=[(k,*points_metal(k)) for k in DENSE if k==z or k in dyns and dyns[k]['zone']==z];L=[q for q in L if len(q[1])]
    if not L: return
    q,j=np.unique(np.round(np.concatenate([m for _,_,m in L]),4),axis=0,return_inverse=True);E=mates(q[:,:3],q[:,3:],n,0)[j.ravel()];d=0  # tous à la fois : chaque appel relit la scène entière
    for k,i,_ in L: f=BK+f'D{k}{suf}.npy';a=np.load(f);a[i]=E[d:d+len(i)];d+=len(i);np.save(f,a)
PANS={'X':('ext-environs-maisons',2.,0.,1.2)};VANTAIL=(None,.4,.012,150.)  # objet, surface d'un pan et de chacun de ses triangles (m² au moins ; un vantail est fait de lames coupées en tronçons), points par m²
def pans(k,a,n):
    """grandes faces qui n'ont de sommets qu'à leurs coins, cachés ou dans une encoignure (mur lointain derrière un volet, vantail d'une seule pièce contre son
    cadre) : la face entière en paraîtrait à l'ombre. Leur lumière est mesurée en pleine surface, là où rien ne les recouvre, puis répartie au plus juste
    (moindres carrés) sur leurs sommets. k : objet ; a : lumière de ses coins de face, rendue corrigée"""
    from scipy import sparse as sp
    from scipy.sparse.csgraph import connected_components
    from scipy.sparse.linalg import spsolve
    nom,aire,mini,dens=PANS.get(k,VANTAIL);G=lire_geometrie();o=G['obj']['D'+k];P,N=o['P'].astype(float),o['N'].astype(float);T=o['T'] if nom is None else o['T'][o['ob'][o['tp']]==G['noms'].index(nom)]
    A=np.linalg.norm(np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]),axis=1)/2;T=T[A>mini]
    if not len(T): return a
    bpy.context.view_layer.update();M=np.array(DENSE[k].matrix_world);P,N=P@M[:3,:3].T+M[:3,3],N@M[:3,:3].T  # un vantail est décrit autour de ses gonds
    c,j=np.unique(T,return_inverse=True);q,j2=np.unique(np.round(np.c_[P[c]*100,N[c]*20]),axis=0,return_inverse=True);cle=j2.ravel();K=cle[j.reshape(-1,3)];nk=len(q)  # sommets d'un même plan réunis
    A=np.linalg.norm(np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]),axis=1)/2;pan=connected_components(sp.coo_matrix((np.ones(2*len(K)),(K[:,[0,0]].ravel(),K[:,[1,2]].ravel())),(nk,nk)),directed=False)[1]
    g=np.bincount(pan[K[:,0]],A,pan.max()+1)[pan[K[:,0]]]>aire;T,K,A=T[g],K[g],A[g]  # murs et toits, pas les volets ni les cadres
    if not len(T): return a
    m=np.clip(np.ceil(A*dens),1,60).astype(int);t=np.repeat(np.arange(len(T)),m);r=np.random.default_rng(1798).random((len(t),2));r=np.where(r.sum(1)[:,None]>1,1-r,r);w=np.c_[1-r.sum(1),r]*.96+.04/3
    p,n_=(np.einsum('ij,ijk->ik',w,V[T[t]]) for V in(P,N));n_/=np.linalg.norm(n_,axis=1)[:,None];dg=bpy.context.evaluated_depsgraph_get()
    vu=np.array([not sc.ray_cast(dg,a+b*.002,b,distance=.15)[0] for a,b in zip(p,n_)]);p,n_,w,t=p[vu],n_[vu],w[vu],t[vu]
    if not len(p): return a  # ouvert contre un mur ou un meuble : rien à mesurer de ce côté
    E=mates(p,n_,n,0);W=sp.csr_matrix((w.ravel(),(np.repeat(np.arange(len(t)),3),K[t].ravel())),(len(t),nk));D=sp.diags(A[t]/m[t]);M=(W.T@D@W).tocsr();d=np.asarray(W.T@D.diagonal());b=W.T@(D@E);su=d>1e-4
    moy=b/np.maximum(d,1e-9)[:,None];L=np.zeros((nk,3));i=np.flatnonzero(su);L[i]=np.stack([spsolve((M[i][:,i]+sp.diags(.15*d[i])).tocsc(),b[i,k]+.15*d[i]*moy[i,k]) for k in range(3)],1)
    v=K[t].ravel();lo=np.full((nk,3),1e9);hi=np.zeros((nk,3));e=np.repeat(E,3,0);np.minimum.at(lo,v,e);np.maximum.at(hi,v,e);L=np.clip(L,lo,hi)
    a=a.copy();v=su[K];a[T[v]]=L[K[v]];print('grands pans',k,len(T),'faces',len(t),'points',flush=True);return a
def vitres(z,n):
    """lumière reçue devant et derrière chaque vitre dépolie de l'étage, portes fermées, en 5 x 3 points (de P0 vers P1, puis vers P3) ; devant : vers P1-P0 x P3-P0"""
    f=RACINE+'/core/lighting/vitres.json';J=json.load(open(f)) if os.path.exists(f) else {};L=[q for q in specials if q.get('frost') and q['zone']==z]
    J={k:v for k,v in J.items() if k[0]!=z}
    PN=[]
    for q in L:
        p=np.array(q['P'],float);a,b=p[1]-p[0],p[3]-p[0];m=np.cross(a,b);m/=np.linalg.norm(m);P=np.array([p[0]+a*u+b*v for u in(.1,.3,.5,.7,.9) for v in(.15,.5,.85)]);PN+=[(P,np.tile(m*k,(len(P),1))) for k in(1,-1)]
    if not L: return
    E=mates(*(np.concatenate(q) for q in zip(*PN)),n*4,0).reshape(len(L),2,-1,3)  # toutes à la fois : chaque appel relit la scène entière
    for q,e in zip(L,E): J[cle_vitre(q)]=e.round(4).tolist()
    json.dump(J,open(f+'.neuf','w'),indent=0);os.replace(f+'.neuf',f)
quoi=lambda z: 'LM' if z in AVEC else 'L'  # cartes d'un étage : L, ses faces planes ; M, ses grands meubles
def cartes(z,suites,noms='L'): # suites : [(suffixe du fichier, échantillons, graine)]
    for nom in noms:
        for suf,n,g in suites: np.save(BK+f'{nom}{z}.{suf}.npy',carte(z,n,g,nom=nom).astype('f2'))
def objets(z,suf,n):
    for k,o in DENSE.items():
        zone=dyns[k]['zone'] if k in dyns else k[0]
        if zone!=z: continue
        sel(o);me=o.data;ca=me.color_attributes.get('L') or me.color_attributes.new('L','FLOAT_COLOR','CORNER');me.color_attributes.active_color=ca;C.samples=n
        bpy.ops.object.bake(type='DIFFUSE',target='VERTEX_COLORS')
        a=np.empty(len(me.loops)*4,'f');ca=me.color_attributes['L'];ca.data.foreach_get('color',a);a=a.reshape(-1,4)[:,:3];np.save(BK+f'D{k}{suf}.npy',pans(k,a,n) if k in PANS or k in dyns else a)
for z in zs:
    neige(z=='N');rc.actif(z!='N')
    if SEULS_PANS:
        for suf,n in(('',vs),('.s',sol*2)):
            soleil_seul(suf!='')
            for k in DENSE:
                if k in PANS and k==z or k in dyns and dyns[k]['zone']==z: f=BK+f'D{k}{suf}.npy';np.save(f,pans(k,np.load(f),n))
        soleil_seul(False);continue
    if z!='N' and not SOIR and not MEUBLES: vitres(z,vs or 256)  # le soir ne sert qu'aux vues à 360 degrés : l'application garde ses vitres du jour
    if VITRES: continue
    moities=[(i,spp//2,i) for i in (1,2)];t=time.time()
    if MEUBLES:
        if z in AVEC: cartes(z,moities,'M');soleil_seul(True);cartes(z,[('s',sol,3)],'M');soleil_seul(False);print('BAKE M',z,round(time.time()-t),'s',flush=True)
        continue
    if spp:
        if not METAUX: cartes(z,moities,quoi(z))
        metaux_carte(z,moities);print('BAKE L',z,round(time.time()-t),'s',flush=True)
    if vs:
        if not METAUX: objets(z,'',vs)
        metaux_objets(z,'',vs)
        print('BAKE D',z,round(time.time()-t),'s',flush=True)
    if sol:
        soleil_seul(True)
        if not METAUX: cartes(z,[('s',sol,3)],quoi(z));objets(z,'.s',sol*2)
        metaux_carte(z,[('s',sol,3)]);metaux_objets(z,'.s',sol*2)
        soleil_seul(False);print('BAKE S',z,round(time.time()-t),'s',flush=True)
