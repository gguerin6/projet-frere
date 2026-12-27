from scene import *
import time
zs=sys.argv[1]; spp=int(sys.argv[2]) if len(sys.argv)>2 else 96; vs=int(sys.argv[3]) if len(sys.argv)>3 else 96
os.makedirs('bk',exist_ok=True)
b=sc.render.bake;b.use_pass_direct=b.use_pass_indirect=True;b.use_pass_color=False;b.margin=4;b.margin_type='EXTEND';b.use_clear=True
C.use_adaptive_sampling=False;C.use_denoising=False
def sel(o):
    for q in bpy.data.objects:q.select_set(False)
    o.select_set(True);bpy.context.view_layer.objects.active=o
import pickle
def dump():
    out={}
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
            if kind=='A': g=[p['grp'] for p in ARCH[k][1] for _ in p['T']]
            out[kind+k]=dict(P=co.reshape(-1,3)[vi],N=no.reshape(-1,3),u0=u.reshape(-1,2),u1=u1,T=tl.reshape(-1,3),tp=tp,mi=mi,mats=[m.name for m in me.materials],grp=g)
    pickle.dump(dict(obj=out,specials=specials,dyns=dyns,solids=solids,floors=floors,MAT={k:v for k,v in MAT.items()},VIEWS=VIEWS,ROOMS=ROOMS,ZH=ZH,ridge=ridge,sl=sl),open('bk/geoC.pkl' if zs=='C' else 'bk/geoBC.pkl' if zs=='CB' else 'bk/geoA.pkl','wb'))
if zs in('A','C','CB'): dump();print('BAKE dump',flush=True)
for z in zs:
    if spp:
        t=time.time();o,ps=ARCH[z];sel(o);R=RES[z];im=bpy.data.images.new('L'+z,R,R,alpha=True,float_buffer=True);im.colorspace_settings.name='Linear Rec.709' if 'Linear Rec.709' in [i.name for i in bpy.types.Image.bl_rna.properties['colorspace_settings'].fixed_type.properties['name'].enum_items] else im.colorspace_settings.name
        for m in o.data.materials:
            nt=m.node_tree;n=nt.nodes.get('BK') or nt.nodes.new('ShaderNodeTexImage');n.name='BK';n.image=im;nt.nodes.active=n
        o.data.uv_layers.active=o.data.uv_layers['u1'];C.samples=spp
        bpy.ops.object.bake(type='DIFFUSE',uv_layer='u1',use_clear=True,margin=4)
        a=np.empty(R*R*4,'f');im.pixels.foreach_get(a);np.save(f'bk/L{z}.npy',a.reshape(R,R,4).astype('f2'))
        print('BAKE L',z,round(time.time()-t),'s',a.reshape(-1,4)[:,:3].mean(),flush=True)
    if vs:
        t=time.time()
        for k,o in DENSE.items():
            zone=dyns[k]['zone'] if k in dyns else k[0]
            if zone!=z: continue
            sel(o);me=o.data;ca=me.color_attributes.new('L','FLOAT_COLOR','CORNER');me.color_attributes.active_color=ca;C.samples=vs
            bpy.ops.object.bake(type='DIFFUSE',target='VERTEX_COLORS')
            a=np.empty(len(me.loops)*4,'f');ca=me.color_attributes['L'];ca.data.foreach_get('color',a);np.save(f'bk/D{k}.npy',a.reshape(-1,4)[:,:3])
        print('BAKE D',z,round(time.time()-t),'s',flush=True)
