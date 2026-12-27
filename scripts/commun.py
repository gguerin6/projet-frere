import json,os,sys,hashlib,glob
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'
sys.path[:0]=[R+'pipeline']
lire=lambda f:json.load(open(R+f,encoding='utf8'))
def ecrire(f,d):
    with open(R+f,'w',encoding='utf8',newline='\n') as o: json.dump(d,o,ensure_ascii=False,indent=1);o.write('\n')
sha=lambda f:hashlib.sha256(open(f,'rb').read()).hexdigest()
REF=['core/data/building.json','core/data/integration.json','core/data/identifiers.json','core/model','pipeline','standalone/src','core/geometry','core/lighting','assets','integration']
def fichiers(*rac):
    for r in rac:
        p=R+r
        if os.path.isfile(p): yield r
        else:
            for d,D,F in os.walk(p,followlinks=True):
                D[:]=sorted(x for x in D if x not in('__pycache__','node_modules'))
                for f in sorted(F):
                    if not f.endswith(('.pyc','.DS_Store')): yield os.path.relpath(d+'/'+f,R).replace(os.sep,'/')
def etat(): return {f:sha(R+f) for f in fichiers(*REF)}
def revision(e=None): e=e or etat();return hashlib.sha256(''.join(f'{h}  {f}\n' for f,h in sorted(e.items())).encode()).hexdigest()[:16]
