"""Précalcul de la lumière (Blender Cycles, CPU). Usage : python3 pipeline/bake.py ABCGXN 72 256 32 ; puis python3 pipeline/lumiere.py <mêmes zones>.
Les trois nombres : échantillons par point des cartes, échantillons par sommet des objets, échantillons du soleil direct ; 0 saute l'étape.
Zones : G rdc, A 1er, B 2e, C combles, X extérieur, N neige. Plusieurs zones peuvent être calculées en parallèle, dans des processus
distincts (MAISON_THREADS = nombre de fils par processus), après un geometrie.py. Chaque carte est calculée en deux moitiés
indépendantes (72 = 2 x 36 échantillons) : lumiere.py ne garde que les nuances présentes dans les deux. Le rayonnement direct du soleil est
calculé à part (moins d'une minute par zone) : lumiere.py le retire et l'application le dessine en temps réel, avec des ombres nettes."""
from scene import *
import time
zs=sys.argv[1]; spp,vs,sol=[int(sys.argv[i]) if len(sys.argv)>i else d for i,d in((2,72),(3,256),(4,32))]
BK=RACINE+'/.cache/bk/';os.makedirs(BK,exist_ok=True)
b=sc.render.bake;b.use_pass_direct=b.use_pass_indirect=True;b.use_pass_color=False;b.margin=4;b.margin_type='EXTEND';b.use_clear=True
C.use_adaptive_sampling=False;C.use_denoising=False
def sel(o):
    for q in bpy.data.objects:q.select_set(False)
    o.select_set(True);bpy.context.view_layer.objects.active=o
from geometrie import extraire
from sortie import ecrire_geometrie,meme_geometrie
_g=extraire()
if not meme_geometrie(_g): ecrire_geometrie(_g)  # la lumière doit toujours correspondre à la géométrie enregistrée
def soleil_seul(on):
    """ne laisse que le soleil et son rayonnement direct"""
    for o in bpy.data.objects:
        if o.type=='LIGHT' and o.data.type!='SUN': o.hide_render=on
    for m in bpy.data.materials:
        if m.name in MAT and MAT[m.name]['emit']: next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Emission Strength'].default_value=0 if on else MAT[m.name]['emit']*.8
    next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND').inputs[1].default_value=0 if on else 1.15
    b.use_pass_indirect=not on
def cartes(z,suites): # suites : [(suffixe du fichier, échantillons, graine)]
    o,ps=ARCH[z];sel(o);R=RES[z];im=bpy.data.images.new('L'+z,R,R,alpha=True,float_buffer=True);im.colorspace_settings.name='Linear Rec.709' if 'Linear Rec.709' in [i.name for i in bpy.types.Image.bl_rna.properties['colorspace_settings'].fixed_type.properties['name'].enum_items] else im.colorspace_settings.name
    for m in o.data.materials:
        nt=m.node_tree;n=nt.nodes.get('BK') or nt.nodes.new('ShaderNodeTexImage');n.name='BK';n.image=im;nt.nodes.active=n
    o.data.uv_layers.active=o.data.uv_layers['u1']
    for suf,n,g in suites:
        C.samples=max(1,n);C.seed=g;bpy.ops.object.bake(type='DIFFUSE',uv_layer='u1',use_clear=True,margin=4)
        a=np.empty(R*R*4,'f');im.pixels.foreach_get(a);np.save(BK+f'L{z}.{suf}.npy',a.reshape(R,R,4).astype('f2'))
    C.seed=0;bpy.data.images.remove(im);return a.reshape(-1,4)[:,:3].mean()
def objets(z,suf,n):
    for k,o in DENSE.items():
        zone=dyns[k]['zone'] if k in dyns else k[0]
        if zone!=z: continue
        sel(o);me=o.data;ca=me.color_attributes.get('L') or me.color_attributes.new('L','FLOAT_COLOR','CORNER');me.color_attributes.active_color=ca;C.samples=n
        bpy.ops.object.bake(type='DIFFUSE',target='VERTEX_COLORS')
        a=np.empty(len(me.loops)*4,'f');ca=me.color_attributes['L'];ca.data.foreach_get('color',a);np.save(BK+f'D{k}{suf}.npy',a.reshape(-1,4)[:,:3])
for z in zs:
    neige(z=='N')
    if spp: t=time.time();m=cartes(z,[(i,spp//2,i) for i in (1,2)]);print('BAKE L',z,round(time.time()-t),'s',m,flush=True)
    if vs: t=time.time();objets(z,'',vs);print('BAKE D',z,round(time.time()-t),'s',flush=True)
    if sol: t=time.time();soleil_seul(True);cartes(z,[('s',sol,3)]);objets(z,'.s',sol*2);soleil_seul(False);print('BAKE S',z,round(time.time()-t),'s',flush=True)
