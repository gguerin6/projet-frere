"""Précalcul de la lumière (Blender Cycles, CPU). Usage : python3 pipeline/bake.py ABCGX 56 256 ; puis python3 pipeline/lumiere.py <mêmes zones>.
Zones : G rdc, A 1er, B 2e, C combles, X extérieur. Compter 10 à 25 min par étage sur 2 cœurs."""
from scene import *
import time
zs=sys.argv[1]; spp=int(sys.argv[2]) if len(sys.argv)>2 else 96; vs=int(sys.argv[3]) if len(sys.argv)>3 else 96
BK=RACINE+'/.cache/bk/';os.makedirs(BK,exist_ok=True)
b=sc.render.bake;b.use_pass_direct=b.use_pass_indirect=True;b.use_pass_color=False;b.margin=4;b.margin_type='EXTEND';b.use_clear=True
C.use_adaptive_sampling=False;C.use_denoising=False
def sel(o):
    for q in bpy.data.objects:q.select_set(False)
    o.select_set(True);bpy.context.view_layer.objects.active=o
from geometrie import extraire
from sortie import ecrire_geometrie
ecrire_geometrie(extraire())  # la lumière doit toujours correspondre à la géométrie enregistrée
for z in zs:
    if spp:
        t=time.time();o,ps=ARCH[z];sel(o);R=RES[z];im=bpy.data.images.new('L'+z,R,R,alpha=True,float_buffer=True);im.colorspace_settings.name='Linear Rec.709' if 'Linear Rec.709' in [i.name for i in bpy.types.Image.bl_rna.properties['colorspace_settings'].fixed_type.properties['name'].enum_items] else im.colorspace_settings.name
        for m in o.data.materials:
            nt=m.node_tree;n=nt.nodes.get('BK') or nt.nodes.new('ShaderNodeTexImage');n.name='BK';n.image=im;nt.nodes.active=n
        o.data.uv_layers.active=o.data.uv_layers['u1'];C.samples=spp
        bpy.ops.object.bake(type='DIFFUSE',uv_layer='u1',use_clear=True,margin=4)
        a=np.empty(R*R*4,'f');im.pixels.foreach_get(a);np.save(BK+f'L{z}.npy',a.reshape(R,R,4).astype('f2'))
        print('BAKE L',z,round(time.time()-t),'s',a.reshape(-1,4)[:,:3].mean(),flush=True)
    if vs:
        t=time.time()
        for k,o in DENSE.items():
            zone=dyns[k]['zone'] if k in dyns else k[0]
            if zone!=z: continue
            sel(o);me=o.data;ca=me.color_attributes.new('L','FLOAT_COLOR','CORNER');me.color_attributes.active_color=ca;C.samples=vs
            bpy.ops.object.bake(type='DIFFUSE',target='VERTEX_COLORS')
            a=np.empty(len(me.loops)*4,'f');ca=me.color_attributes['L'];ca.data.foreach_get('color',a);np.save(BK+f'D{k}.npy',a.reshape(-1,4)[:,:3])
        print('BAKE D',z,round(time.time()-t),'s',flush=True)
