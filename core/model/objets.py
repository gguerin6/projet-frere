"""Identité des objets.
Chaque primitive géométrique, collision, vitrage et lumière créée par house.py / plan.py porte l'identifiant
de l'objet courant, fixé par ob(). Les identifiants sont écrits en toutes lettres : ils ne dépendent jamais de l'ordre.
  ob(id, nom, categorie)   -> tout ce qui suit appartient à cet objet
  part(id, nom, categorie) -> sous-partie « objet--id », valable jusqu'à la fin de la fonction de mobilier en cours
  @gen                     -> enregistre l'appel paramétrique (fonction, arguments, repère) dans la fiche de l'objet
"""
import functools,inspect
OBJ={}                    # id -> fiche
_cur=['?'];_sub=[None];_depth=[0]
PLACE=[]                  # repères locaux actifs (class place)
def tag():
    return _cur[0]+('--'+_sub[0] if _sub[0] else '')
def _new(i,nom,cat,parent=None,**k):
    if i not in OBJ: OBJ[i]=dict(id=i,nom=nom,categorie=cat,parent=parent,generation=[],**k)
    return OBJ[i]
def ob(i,nom,cat,**k):
    _new(i,nom,cat,**k);_cur[0]=i;_sub[0]=None
def part(i,nom=None,cat=None,**k):
    if i is None: _sub[0]=None;return
    p=OBJ[_cur[0]];_sub[0]=i;_new(tag(),p['nom']+' : '+(nom or i),cat or p['categorie'],parent=_cur[0],**k)
def _j(v):
    if isinstance(v,(list,tuple)): return [_j(x) for x in v]
    if isinstance(v,(int,float,str,bool)) or v is None: return v
    try: return float(v)
    except Exception: return f'fonction {v.__name__}' if callable(v) else repr(v)  # sans adresse mémoire, qui change à chaque calcul
def gen(fn):
    sig=inspect.signature(fn)
    @functools.wraps(fn)
    def w(*a,**k):
        top=_depth[0]==0;s0=_sub[0]
        if top and tag() in OBJ:
            b=sig.bind(*a,**k);b.apply_defaults()
            r=dict(fonction=fn.__name__,parametres={n:_j(v) for n,v in b.arguments.items()})
            if PLACE: r['repere']=dict(quarts_de_tour=PLACE[-1][0],origine=list(PLACE[-1][1]))
            OBJ[tag()]['generation'].append(r)
        _depth[0]+=1
        try: return fn(*a,**k)
        finally: _depth[0]-=1;_sub[0]=s0
    return w
class Suivi(list):
    """liste dont chaque élément mémorise l'objet qui l'a créé (voir .tags)"""
    def __init__(s): super().__init__();s.tags=[]
    def append(s,x):
        if isinstance(x,dict) and 'door' not in x: x['ob']=tag()
        super().append(x);s.tags.append(tag())
    def extend(s,L):
        for x in L: s.append(x)
    def __iadd__(s,L): s.extend(L);return s
