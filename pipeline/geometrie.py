"""Construit la maison (Blender requis) et écrit core/geometry/geometrie.npz : la géométrie complète, triangulée,
avec l'identifiant d'objet de chaque face. Tous les exports (application, GLB, données) partent de ce fichier.
Usage : python3 pipeline/geometrie.py"""
from scene import *
from sortie import ecrire_geometrie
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
if __name__=='__main__':
    ecrire_geometrie(extraire())
