"""Prépare les textures (couleur, teinte neutralisée, relief) depuis assets/ vers .cache/t. Sans Blender."""
import hashlib,os
import numpy as np
from PIL import Image
RACINE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D=RACINE+'/assets/';T=RACINE+'/.cache/t-app/'  # pas .cache/t : scene.py y écrit les mêmes noms en 1 024 points, que la visite reprenait à la place des siens
GRANDS=('projet_quartzite','projet_calcaire','projet_parquet','projet_chene','projet_lambris','projet_beton','projet_panne')  # motifs de 2,4 à 4 m : deux fois plus de pixels, sinon la pierre est floue de près
MURS=dict(projet_moellon=((3072,1378),(2048,919)),projet_pierre=((2048,2048),(1024,1024)),projet_pierre_voisin=((1024,1024),(1024,1024)))  # murs de moellons : taille de la couleur, puis du relief ; le premier est un mur entier, 5,95 x 2,67 m
def l2s(x): x=np.clip(x,0,1);return np.where(x<=.0031308,12.92*x,1.055*x**(1/2.4)-.055)
def s2l(x): return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
def image(n,MAT):
    """chemin du PNG préparé portant le nom n (map ou nmap d'une matière). Le fichier porte aussi l'empreinte de l'image d'origine et de sa taille : une texture redessinée est préparée de
    nouveau, sans quoi la visite garderait l'ancienne"""
    M=next(M for M in MAT.values() if n in(M.get('map'),M.get('nmap')));teinte=taille=None
    if n==M.get('nmap'):
        t=M['nor'];src=D+M['files']['nor'] if M.get('files') else D+f'textures/{t}/nor_gl.jpg';p=512 if M.get('files') or t in('rough_linen','poly_wool_herringbone','painted_plaster_wall') else 2048 if t in GRANDS else 1024
        taille=MURS[t][1] if t in MURS else (p,p)
    elif M['kind']=='decoupe': src=D+f"textures/{M['tex']}/ete.webp"
    else:
        t=M['tex'];src=D+M['files']['diff'] if M.get('files') else D+(f'art/{t}.png' if t.startswith('art') else f'textures/{t}/Diffuse.jpg');sz=512 if M.get('files') or M['tint'] and t not in('concrete_wall_008','projet_beton') else 2048 if t in GRANDS else 1024
        taille,teinte=MURS[t][0] if t in MURS else (sz,683 if t.startswith('art') else sz),bool(M['tint'])
    with open(src,'rb') as h: f=T+n+'-'+hashlib.md5(h.read()+repr((taille,teinte)).encode()).hexdigest()[:8]+'.png'
    if os.path.exists(f): return f
    im=Image.open(src).convert('RGB' if taille else 'RGBA');im=im.resize(taille,Image.LANCZOS) if taille else im
    if teinte: a=s2l(np.asarray(im)/255.).mean(2);a=a/a.mean()*.6;im=Image.fromarray((l2s(np.repeat(a[...,None],3,2))*255).astype('uint8'))
    os.makedirs(T,exist_ok=True);im.save(f'{f}.{os.getpid()}',format='PNG');os.replace(f'{f}.{os.getpid()}',f);return f
