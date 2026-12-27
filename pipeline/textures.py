"""Prépare les textures (couleur, teinte neutralisée, relief) depuis assets/ vers .cache/t. Sans Blender."""
import os
import numpy as np
from PIL import Image
RACINE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D=RACINE+'/assets/';T=RACINE+'/.cache/t/'
def l2s(x): x=np.clip(x,0,1);return np.where(x<=.0031308,12.92*x,1.055*x**(1/2.4)-.055)
def s2l(x): return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
def image(n,MAT):
    """chemin du PNG préparé portant le nom n (map ou nmap d'une matière)"""
    os.makedirs(T,exist_ok=True);f=T+n+'.png'
    if os.path.exists(f): return f
    M=next(M for M in MAT.values() if n in(M.get('map'),M.get('nmap')))
    if n==M.get('nmap'):
        t=M['nor'];src=D+M['files']['nor'] if M.get('files') else D+f'textures/{t}/nor_gl.jpg';p=512 if M.get('files') or t in('rough_linen','poly_wool_herringbone','painted_plaster_wall') else 1024
        Image.open(src).convert('RGB').resize((p,p),Image.LANCZOS).save(f);return f
    t=M['tex'];src=D+M['files']['diff'] if M.get('files') else D+(f'art/{t}.png' if t.startswith('art') else f'textures/{t}/Diffuse.jpg');sz=512 if M.get('files') or t.startswith('art') or M['tint'] else 1024
    im=Image.open(src).convert('RGB').resize((sz,384 if t.startswith('art') else sz),Image.LANCZOS)
    if M['tint']: a=s2l(np.asarray(im)/255.).mean(2);a=a/a.mean()*.6;im=Image.fromarray((l2s(np.repeat(a[...,None],3,2))*255).astype('uint8'))
    im.save(f);return f
