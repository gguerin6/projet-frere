import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'core','model'))
from plan import *
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
O=RACINE+'/.cache/';os.makedirs(O+'t',exist_ok=True)
def l2s(x): x=np.clip(x,0,1);return np.where(x<=.0031308,12.92*x,1.055*x**(1/2.4)-.055)
def s2l(x): return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
TEX={}
def ecrire_png(im,n):
    """écriture en deux temps : plusieurs calculs peuvent tourner en même temps"""
    f=O+f't/{n}.png';t=f'{f}.{os.getpid()}';im.save(t,format='PNG')
    try: os.replace(t,f)
    except PermissionError: os.remove(t)  # déjà écrite, identique, et lue par un autre processus
    TEX[n]=1
def prep(m):
    M=MAT[m];t=M['tex'];M['col']=tuple(c*M['gain'] for c in M['col'])
    if t:
        key=t.replace(':','_').replace('ph_','')
        if M.get('files'): src=M['files'].get('diff');sz=512
        elif t.startswith('art'): src=D+'art/'+t+'.png';sz=512
        else: src=f'{D}textures/{t}/Diffuse.jpg';sz=1024
        if src:
            n=key+('_g' if M['tint'] else '')
            if n not in TEX and M['kind']=='decoupe': ecrire_png(Image.open(src.replace('Diffuse.jpg','ete.webp')).convert('RGBA'),n)
            if n not in TEX:
                im=Image.open(src).convert('RGB').resize((sz,sz if not t.startswith('art') else 384),Image.LANCZOS) if not M['tint'] else Image.open(src).convert('RGB').resize((1024,)*2 if t=='concrete_wall_008' else (512,)*2,Image.LANCZOS)
                if M['tint']:
                    a=s2l(np.asarray(im)/255.).mean(2);a=a/a.mean()*.6;im=Image.fromarray((l2s(np.repeat(a[...,None],3,2))*255).astype('uint8'))
                ecrire_png(im,n)
            M['map']=n
            if M['tint']: M['col']=tuple(c/.6 for c in M['col'])
    t=M['nor']
    if t and t!='none':
        src=M['files'].get('nor') if M.get('files') else f'{D}textures/{t}/nor_gl.jpg'
        if src and os.path.exists(src):
            n=t.replace(':','_').replace('ph_','')+'_n'
            if n not in TEX: ecrire_png(Image.open(src).convert('RGB').resize((512,512) if M.get('files') or t in('rough_linen','poly_wool_herringbone','painted_plaster_wall') else (1024,1024),Image.LANCZOS),n)
            M['nmap']=n
    if M.get('files') and 'arm' in M['files']:
        i=Image.open(M['files']['arm']);a=np.asarray(i.convert('RGB').resize((64,64)))/255.;M['rough']=round(float(np.median(a[...,1])),2)
        M['metal']=round(float(np.median(a[...,2])),2) if i.mode!='L' and a[...,2].mean()>.05 else 0  # image grise : rugosité seule, pas de métal
used={p['mat'] for p in patches}|{q[0] for v in dense.values() for q in v}|{'miroir','verre'}
for m in used: prep(m)
IMG={}
def lumineux(b,p,M):
    """surface allumée (verre d'une ampoule, bandeau, tube) : l'œil et les miroirs la voient, à la clarté d'une vraie lampe ; ce qui éclaire la pièce, c'est la lampe de lighting(), posée au même endroit.
    Les surfaces mates ne la voient donc pas : sa lumière compterait deux fois"""
    nt=b.node_tree;p.inputs['Base Color'].default_value=(0,0,0,1);p.inputs['Specular IOR Level'].default_value=0;p.inputs['Emission Color'].default_value=(*M['col'][:3],1);e=p.inputs['Emission Strength'];e.default_value=M['emit']*.8
    ray,ou,x=nt.nodes.new('ShaderNodeLightPath'),nt.nodes.new('ShaderNodeMath'),nt.nodes.new('ShaderNodeMath');ou.operation,x.operation,x.inputs[1].default_value='MAXIMUM','MULTIPLY',M['emit']*.8
    for a,c in((ray.outputs['Is Camera Ray'],ou.inputs[0]),(ray.outputs['Is Singular Ray'],ou.inputs[1]),(ou.outputs[0],x.inputs[0]),(x.outputs[0],e)): nt.links.new(a,c)
    b.cycles.emission_sampling='NONE'
def bmat(m):
    if m in bpy.data.materials: return bpy.data.materials[m]
    M=MAT[m];b=bpy.data.materials.new(m);b.use_nodes=True;nt=b.node_tree;p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    p.inputs['Roughness'].default_value=max(M['rough'],.05);p.inputs['Metallic'].default_value=M['metal']
    if 'map' in M:
        if M['map'] not in IMG: IMG[M['map']]=bpy.data.images.load(O+f"t/{M['map']}.png")
        t=nt.nodes.new('ShaderNodeTexImage');t.image=IMG[M['map']]
        uv=nt.nodes.new('ShaderNodeUVMap');uv.uv_map='u0';nt.links.new(uv.outputs[0],t.inputs[0])
        x=nt.nodes.new('ShaderNodeVectorMath');x.operation='MULTIPLY';x.inputs[1].default_value=M['col'][:3];nt.links.new(t.outputs[0],x.inputs[0]);nt.links.new(x.outputs[0],p.inputs['Base Color'])
    else: p.inputs['Base Color'].default_value=(*M['col'][:3],1)
    if M['emit']: lumineux(b,p,M)
    if M['kind']=='decoupe': # plan découpé : transparent hors du motif
        nt.links.new(t.outputs['Alpha'],p.inputs['Alpha'])
    if M['kind']=='voile':
        tr=nt.nodes.new('ShaderNodeBsdfTranslucent');tr.inputs[0].default_value=(.85,.83,.78,1);mx=nt.nodes.new('ShaderNodeMixShader');mx.inputs[0].default_value=.45
        out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL');nt.links.new(p.outputs[0],mx.inputs[1]);nt.links.new(tr.outputs[0],mx.inputs[2]);nt.links.new(mx.outputs[0],out.inputs[0])
    return b
sc=bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
RES=dict(G=2048,A=2048,B=2048,C=2048,X=2048,N=1024)
def pack(ps,R,pad=3):
    order=sorted(range(len(ps)),key=lambda i:-min(1e9,ps[i]['h2']))
    def tryd(d):
        x=y=sh=0;pos={}
        for i in order:
            w=max(2,math.ceil(ps[i]['w2']*d)+1)+pad;h=max(2,math.ceil(ps[i]['h2']*d)+1)+pad
            if x+w>R: y+=sh;x=0;sh=0
            if w>R or y+h>R: return None
            pos[i]=(x,y,w-pad,h-pad);x+=w;sh=max(sh,h)
        return pos
    lo,hi=2,400
    for _ in range(22):
        m=(lo+hi)/2
        if tryd(m): lo=m
        else: hi=m
    return tryd(lo),lo
ARCH={};DENSE={}
def mk(name,V_,Fc,mats,mi,uv0,uv1=None,lisse=None):
    me=bpy.data.meshes.new(name);me.from_pydata(V_,[],Fc)
    if lisse is not None: me.polygons.foreach_set('use_smooth',lisse)
    for m in mats: me.materials.append(bmat(m))
    me.polygons.foreach_set('material_index',mi)
    l=me.uv_layers.new(name='u0');l.data.foreach_set('uv',np.asarray(uv0,'f').ravel())
    if uv1 is not None: l=me.uv_layers.new(name='u1');l.data.foreach_set('uv',np.asarray(uv1,'f').ravel())
    me.update();o=bpy.data.objects.new(name,me);sc.collection.objects.link(o);return o
def aretes_vives(me,lim):
    """chaque forme garde l'arrondi prévu par son auteur (ang de lib.add) ; lim : en degrés, un angle par face, une arête est vive au-delà"""
    n,t,e=np.empty((len(me.polygons),3),'f4'),np.empty(len(me.polygons),'i4'),np.empty(len(me.loops),'i4')
    me.polygons.foreach_get('normal',n.ravel());me.polygons.foreach_get('loop_total',t);me.loops.foreach_get('edge_index',e)
    f=np.repeat(np.arange(len(t)),t);i=np.argsort(e,kind='stable');e,f=e[i],f[i];d=np.flatnonzero(e[1:]==e[:-1]);v=np.zeros(len(me.edges),bool)
    v[e[d]]=(n[f[d]]*n[f[d+1]]).sum(1)<np.cos(np.radians(np.minimum(lim[f[d]],lim[f[d+1]])))
    (me.attributes.get('sharp_edge') or me.attributes.new('sharp_edge','BOOLEAN','EDGE')).data.foreach_set('value',v);me.update()
def build():
    for z in 'GABCXN':
        ps=[p for p in patches if p['zone']==z and p['T']]
        if not ps: continue
        for p in ps: 
            p['tr']=p['h']>p['w'];s=p['lm'];a,b=p['w']*s,p['h']*s;p['w2'],p['h2']=(b,a) if p['tr'] else (a,b)
        R=RES[z];pos,d=pack(ps,R);print(z,len(ps),'densité',round(d),'px/m')
        Vs=[];Fs=[];mi=[];u0=[];u1=[];mats=sorted({p['mat'] for p in ps});base=0
        for i,p in enumerate(ps):
            x,y,w,h=pos[i];W_,H_=max(p['w'],1e-6),max(p['h'],1e-6);L=[]
            for a,b in p['l']:
                a/=W_;b/=H_
                if p['tr']: a,b=b,a
                L.append(((x+.5+a*(w-1))/R,(y+.5+b*(h-1))/R))
            p['u1']=L;Vs+=p['P']
            for t in p['T']: Fs.append(tuple(base+k for k in t));mi.append(mats.index(p['mat']));u0+=[p['uv'][k] for k in t];u1+=[L[k] for k in t]
            base+=len(p['P'])
        ARCH[z]=(mk('A_'+z,Vs,Fs,mats,mi,u0,u1,[bool(p.get('lisse')) for p in ps for _ in p['T']]),ps)
    for k,L in dense.items():
        mats=sorted({q[0] for q in L});Vs=[];Fs=[];mi=[];uv=[];b=0
        piv=dyns[k]['pivot'] if k in dyns else (0,0,0)
        for m,vs,fs,u,sm,ang in L:
            Vs+=[tuple(v) for v in (np.asarray(vs)-piv)];Fs+=[tuple(b+i for i in f) for f in fs];mi+=[mats.index(m)]*len(fs);uv+=list(u);b+=len(vs)
        o=mk('D_'+k,Vs,Fs,mats,mi,uv);o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons))
        aretes_vives(o.data,np.concatenate([np.full(len(q[2]),q[5],'f4') for q in L]))
        if k in dyns: 
            gl=dyns[k].get('glisse') if dyns[k]['open'] else None
            o.location=(piv[0]+gl[0],piv[1]+gl[1],piv[2]) if gl else piv;o.rotation_euler[2]=math.radians(dyns[k]['ang']) if dyns[k]['open'] else 0
        DENSE[k]=o
    neige(False)
def neige(on):
    """la neige (zone N) n'est visible que pour son propre calcul et les vues d'hiver"""
    for o in [ARCH[z][0] for z in ARCH if z=='N']+[o for k,o in DENSE.items() if k[0]=='N']: o.hide_render=not on
build()
SOIR=os.environ.get('MAISON_SOIR')=='1' # heure bleue : soleil couché, lampes allumées ; seulement pour les vues à 360 degrés du soir (tours.py --soir) et la lumière qui leur sert
CIEL,BLEU=1.15,(1.,1.,1.) # clarté et teinte du ciel qui éclaire les surfaces mates
if SOIR: from scene_soir import CIEL,BLEU,part
def lighting():
    a=bpy.data.images.load(D+'hdri/lago_disola_2k.hdr');w,h=a.size;px=np.empty(w*h*4,'f');a.pixels.foreach_get(px);px=px.reshape(h,w,4)
    lum=px[...,:3].mean(2);print('hdr moy',lum[h//2:].mean(),lum.max())
    k=1/np.minimum(lum,8*np.median(lum[h//2:]))[h//2:].mean();px[...,:3]*=k;px[...,:3]=np.minimum(px[...,:3],7)*np.array(BLEU,'f')
    px=np.roll(px,int((.75-.70)*w),1);b=bpy.data.images.new('sky',w,h,float_buffer=True);b.pixels.foreach_set(px.ravel());b.pack()
    W_=bpy.data.worlds.new('w');sc.world=W_;W_.use_nodes=True;nt=W_.node_tree;e=nt.nodes.new('ShaderNodeTexEnvironment');e.image=b
    bg=next(n for n in nt.nodes if n.type=='BACKGROUND');nt.links.new(e.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=CIEL
    W_.cycles.sampling_method='MANUAL';W_.cycles.sample_map_resolution=512
    def L(n,t,loc,vers=None,**k):
        l=bpy.data.lights.new(n,t);o=bpy.data.objects.new(n,l);o.location=loc;sc.collection.objects.link(o)
        if vers: o.rotation_euler=V(vers).to_track_quat('-Z','Y').to_euler()  # sinon vers le bas
        for q,v in k.items(): setattr(l,q,v)
        return o
    s=L('sun','SUN',(0,0,20),energy=0 if SOIR else 22,angle=.02,color=(1,.93,.82));el,az=math.radians(33),math.radians(22)
    s.rotation_euler=V((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el))).to_track_quat('Z','Y').to_euler()
    for i,q in enumerate(lights):
        k=dict(vers=q.get('vers'),color=q['col']);w=q['power']*(part(q['kind'],q['p'],np.max(q['size'])) if SOIR else 1)
        if q['kind']=='area': L(f'l{i}','AREA',q['p'],shape='RECTANGLE',size=q['size'][0],size_y=q['size'][1],energy=w*.1375,**k)
        elif q['kind']=='spot': L(f'l{i}','SPOT',q['p'],spot_size=2.1,spot_blend=.7,energy=w*.275,shadow_soft_size=q['size'],**k)
        else: L(f'l{i}','POINT',q['p'],energy=w*.1375,shadow_soft_size=q['size'],use_soft_falloff=not q.get('ampoule'),**k)  # ampoule : vraie sphère autour du verre dessiné, qui sinon ferait de l'ombre à sa propre lumière
    # portails : guident l'échantillonnage du ciel, tournés vers l'intérieur
    for Q,p,rot in((S1+S2+PS+[LUC],lambda u,v:(u,-.03,v),(90,0,0)),(N1+N2+PN,lambda u,v:(u,DP+.03,v),(-90,0,0)),(E1+E2,lambda u,v:(W+.03,u,v),(0,90,0))):
        for a,b,c,d in Q:
            s=(d-c,b-a) if rot[1] else (b-a,d-c)
            o=L('p','AREA',p((a+b)/2,(c+d)/2),shape='RECTANGLE',size=s[0],size_y=s[1]);o.data.cycles.is_portal=True;o.rotation_euler=[math.radians(r) for r in rot]
lighting()
sc.render.engine='CYCLES';C=sc.cycles;C.device='CPU';C.max_bounces=8;C.diffuse_bounces=6;C.glossy_bounces=2;C.transmission_bounces=2;C.sample_clamp_indirect=6;C.caustics_reflective=False;C.caustics_refractive=False
sc.render.threads_mode='FIXED';sc.render.threads=int(os.environ.get('MAISON_THREADS',0)) or max(2,(os.cpu_count() or 4)-2)
def shot(name,cam,at,fov=75,spp=48,res=(760,480),exp=2.2):
    c=bpy.data.cameras.new('c');o=bpy.data.objects.new('c',c);sc.collection.objects.link(o);sc.camera=o;c.angle=math.radians(fov);c.clip_start=.05
    o.location=cam;o.rotation_euler=(V(at)-V(cam)).to_track_quat('-Z','Y').to_euler()
    C.samples=spp;C.use_denoising=True;C.adaptive_threshold=.05;sc.render.resolution_x,sc.render.resolution_y=res;sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=exp
    sc.render.filepath=name;sc.render.image_settings.file_format='JPEG';bpy.ops.render.render(write_still=True)
