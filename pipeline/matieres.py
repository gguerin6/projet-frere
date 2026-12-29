"""Matières des images calculées : ce qu'une photographie montre et que la visite 3D simplifie.

Chaque matière du modèle (core/model/lib.py, MAT) est rebâtie avec ses images d'origine, non réduites : couleur, brillance mesurée (Rough.jpg) et relief.
S'y ajoutent les défauts du réel : grain du rouleau sur les murs, fil et velouté des tissus, planches et panneaux tous un peu différents, traces sur les
laques et les métaux, arêtes légèrement arrondies. Les couleurs restent celles du modèle. Appelé par photos.py ; ne touche ni la géométrie ni la lumière.
"""
import os

import bpy
from sortie import BOIS

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
A = RACINE + "/assets/"
HD = RACINE + "/.cache/hd/"  # versions plus fines des mêmes images, facultatives (textures_hd.py)
MOYENNES: dict = {}


class Arbre:
    """petit assembleur de nœuds : chaque méthode rend une sortie que l'on peut brancher"""

    def __init__(s, m):
        m.use_nodes = True
        s.m, s.nt = m, m.node_tree
        s.nt.nodes.clear()
        s.sortie = s.nt.nodes.new("ShaderNodeOutputMaterial")

    def n(s, genre: str, props: dict | None = None, **entrees):
        k = s.nt.nodes.new("ShaderNode" + genre)
        for a, b in (props or {}).items():
            setattr(k, a, b)
        for a, b in entrees.items():
            e = k.inputs[int(a[1:]) if a[0] == "i" and a[1:].isdigit() else a.replace("_", " ")]
            s.met(e, b)
        return k

    def met(s, entree, v) -> None:
        if hasattr(v, "links") or isinstance(v, bpy.types.NodeSocket):
            s.nt.links.new(v, entree)
        elif v is not None:
            if hasattr(entree.default_value, "__len__") and not hasattr(v, "__len__"):
                v = (v,) * len(entree.default_value)
            if hasattr(entree.default_value, "__len__") and len(v) == 3 and len(entree.default_value) == 4:
                v = (*v, 1)
            entree.default_value = v

    def math(s, op: str, a, b=0.0, c=0.0, borne: bool = False):
        return s.n("Math", dict(operation=op, use_clamp=borne), i0=a, i1=b, i2=c).outputs[0]

    def vec(s, op: str, a, b=(0, 0, 0)):
        k = s.n("VectorMath", dict(operation=op), i0=a)
        s.met(k.inputs[1 if op != "SCALE" else "Scale"], b)
        return k.outputs["Value" if op in ("DOT_PRODUCT", "LENGTH") else "Vector"]

    def plage(s, v, a: float, b: float, c, d):
        """v de [a, b] vers [c, d], borné"""
        return s.n("MapRange", dict(clamp=True), Value=v, From_Min=a, From_Max=b, To_Min=c, To_Max=d).outputs[0]

    def uv(s, echelle=1.0, decale=None, tourne: float = 0.0):
        k = s.n("UVMap", dict(uv_map="u0")).outputs[0]
        if echelle != 1.0 or decale is not None or tourne:
            q = s.n("Mapping", Vector=k, Scale=(echelle,) * 3 if not hasattr(echelle, "__len__") else echelle, Rotation=(0, 0, tourne))
            if decale is not None:
                s.met(q.inputs["Location"], decale)
            k = q.outputs[0]
        return k

    def image(s, f: str, uv, couleur: bool = True):
        i = bpy.data.images.load(f, check_existing=True)
        i.colorspace_settings.name = "sRGB" if couleur else "Non-Color"
        return s.n("TexImage", dict(image=i, interpolation="Cubic"), Vector=uv).outputs[0]

    def bruit(s, echelle: float, detail: float = 3, rugueux: float = 0.55, vecteur=None, etire=None):
        v = vecteur if vecteur is not None else s.n("NewGeometry").outputs["Position"]
        if etire:
            v = s.vec("MULTIPLY", v, etire)
        return s.n("TexNoise", Vector=v, Scale=echelle, Detail=detail, Roughness=rugueux).outputs[0]

    def ilot(s):
        """nombre au hasard, propre à chaque planche ou panneau"""
        return s.n("NewGeometry").outputs["Random Per Island"]

    def arrondi(s, rayon: float = 0.0025, essais: int = 2):
        return s.n("Bevel", dict(samples=essais), Radius=rayon).outputs[0]

    def normale(s, f: str, uv, force: float, base=None):
        """carte de relief ajoutée à une normale déjà arrondie"""
        nm = s.n("NormalMap", dict(uv_map="u0"), Strength=force, Color=s.image(f, uv, False)).outputs[0]
        if base is None:
            return nm
        plan = s.n("NewGeometry").outputs["Normal"]
        return s.vec("NORMALIZE", s.vec("ADD", base, s.vec("SUBTRACT", nm, plan)))

    def bosse(s, hauteur, force: float, distance: float, base=None):
        return s.n("Bump", Strength=force, Distance=distance, Height=hauteur, Normal=base).outputs[0]

    def teinte(s, couleur, contraste: float = 1.0, valeur=1.0, saturation: float = 1.0, tour: float = 0.5):
        if contraste != 1.0:
            couleur = s.n("Gamma", Color=couleur, Gamma=contraste).outputs[0]
        return s.n("HueSaturation", Color=couleur, Value=valeur, Saturation=saturation, Hue=tour).outputs[0]

    def fini(s, **k):
        p = s.n("BsdfPrincipled", **k)
        s.nt.links.new(p.outputs[0], s.sortie.inputs[0])
        return p


def moyenne(f: str) -> float:
    """luminance linéaire moyenne d'une image, pour la teinter sans l'assombrir"""
    if f not in MOYENNES:
        import numpy as np
        from PIL import Image

        a = np.asarray(Image.open(f).convert("RGB").resize((256, 256)), "f4") / 255
        MOYENNES[f] = float(np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4).mean())
    return MOYENNES[f]


def sources(M: dict) -> dict:
    """images d'origine d'une matière"""
    if M.get("files"):
        q = {a: (b if os.path.isabs(b) else A + b) for a, b in M["files"].items()}
        return dict(couleur=q.get("diff"), relief=q.get("nor"), arm=q.get("arm"), brillance=q.get("rough"))
    d = lambda t, f: next((p for p in (HD + f"{t}/{f}", A + f"textures/{t}/{f}") if t and t != "none" and os.path.exists(p)), None)
    t, r = M["tex"], M["nor"]
    return dict(couleur=d(t, "Diffuse.jpg"), relief=d(r, "nor_gl.jpg"), brillance=d(t, "Rough.jpg"), arm=None)


# ---------------------------------------------------------------- recettes
def _base(a: Arbre, M: dict, Q: dict, uv, contraste: float = 1.0):
    """couleur du modèle : image d'origine multipliée par la teinte, ou teinte modulée par la trame de l'image"""
    col = tuple(c * M["gain"] for c in M["col"][:3])
    if not Q["couleur"]:
        return a.vec("SCALE", col, 1.0)
    im = a.image(Q["couleur"], uv)
    if M["tint"]:
        l = a.math("DIVIDE", a.n("RGBToBW", Color=im).outputs[0], moyenne(Q["couleur"]))
        if contraste != 1.0:
            l = a.math("POWER", l, contraste)
        return a.vec("SCALE", col, l)
    if contraste != 1.0:
        im = a.n("Gamma", Color=im, Gamma=contraste).outputs[0]
    return a.vec("MULTIPLY", im, col)


def _brillance(a: Arbre, M: dict, Q: dict, uv, bas: float, haut: float, gris=None):
    """rugosité mesurée, ramenée entre bas et haut"""
    if not Q["brillance"]:
        return M["rough"]
    return a.plage(a.n("RGBToBW", Color=a.image(Q["brillance"], uv, False)).outputs[0], *(gris or (0.25, 0.8)), bas, haut)


def peinture(a: Arbre, M: dict, Q: dict, grain: float = 1.0) -> None:
    """mur peint au rouleau : peau très fine, légères vagues de l'enduit, matité inégale"""
    ici = a.n("NewGeometry").outputs["Position"]
    n = a.arrondi(0.004)
    n = a.bosse(a.bruit(1.7, 2, 0.5, ici), 0.10 * grain, 0.02, n)
    n = a.bosse(a.bruit(42, 2, 0.5, ici), 0.05 * grain, 0.0016, n)
    n = a.bosse(a.bruit(420, 2, 0.6, ici), 0.16 * grain, 0.0006, n)
    t = a.plage(a.bruit(0.9, 4, 0.55, ici), 0.3, 0.7, 0.975, 1.02)
    a.fini(Base_Color=a.vec("SCALE", M["col"][:3], t), Roughness=a.plage(a.bruit(3.1, 4, 0.6, ici), 0.3, 0.7, 0.62, 0.78), Normal=n, Specular_IOR_Level=0.32)


def bois(a: Arbre, M: dict, Q: dict, bas: float = 0.36, haut: float = 0.62, relief: float = 0.55, ecart: float = 0.10, fil: tuple = (900.0, 14.0), contraste: float = 1.0, sens: str = "v", detail: float = 1.0, arete: float = 0.0022, jeu: float = 0.0) -> None:
    """bois verni mat : fil et pores plus fins que l'image, planches et panneaux de teintes un peu différentes. detail : force de ce fil (les images de genere_bois.py ont déjà le leur) ;
    arete : arrondi des arêtes, 0 pour des lames posées dans un même plan ; jeu : d'une lame à l'autre, ce plan penche d'un rien, en radians, et les reflets ne se suivent pas"""
    uv = a.uv()
    s = M["scale"]
    # le fil suit v dans oak_veneer, u dans les planchers
    ech = (fil[0] * s, fil[1] * s, 1) if sens == "v" else (fil[1] * s, fil[0] * s, 1)
    fibre = a.n("TexNoise", Vector=a.vec("MULTIPLY", uv, ech), Scale=1.0, Detail=3, Roughness=0.6).outputs[0]
    pores = a.plage(a.n("TexNoise", Vector=a.vec("MULTIPLY", uv, tuple(c * 1.9 for c in ech)), Scale=1.0, Detail=1, Roughness=0.4).outputs[0], 0.62, 0.74, 0.0, 1.0)
    i = a.ilot()
    c = _base(a, M, Q, uv, contraste)
    c = a.vec("SCALE", c, a.math("MULTIPLY", a.plage(fibre, 0.25, 0.75, 1 - 0.07 * detail, 1 + 0.06 * detail), a.math("SUBTRACT", 1.0, a.math("MULTIPLY", pores, 0.16 * detail))))
    c = a.teinte(c, 1.0, a.plage(i, 0, 1, 1 - ecart, 1 + ecart * 0.7), BOIS[a.m.name], a.plage(a.math("FRACT", a.math("MULTIPLY", i, 7.31)), 0, 1, 0.4955, 0.5035))
    n = a.arrondi(arete) if arete else a.n("NewGeometry").outputs["Normal"]
    if jeu:
        p = [a.math("MULTIPLY", a.math("SUBTRACT", a.math("FRACT", a.math("MULTIPLY", i, k)), 0.5), 2 * jeu) for k in (13.7, 29.3)]
        n = a.vec("NORMALIZE", a.vec("ADD", n, a.n("CombineXYZ", X=p[0], Y=p[1]).outputs[0]))
    n = a.normale(Q["relief"], uv, relief, n) if Q["relief"] else n
    n = a.bosse(a.math("SUBTRACT", fibre, a.math("MULTIPLY", pores, 0.7)), 0.22 * detail, 0.00035, n)
    r = _brillance(a, M, Q, uv, bas, haut)
    r = a.math("ADD", r, a.plage(a.bruit(2.3, 3), 0.3, 0.7, -0.035, 0.045))
    a.fini(Base_Color=c, Roughness=r, Normal=n, Specular_IOR_Level=0.42)


def tissu(a: Arbre, M: dict, Q: dict, relief: float = 1.0, duvet: float = 0.35, contraste: float = 1.25, clair: float = 1.35, passe: float = 0.0, gros: float = 0.0, nuance: float = 0.0) -> None:
    """étoffe : trame, mélange de fils, duvet qui accroche la lumière rasante ; passe = part de lumière qui traverse ; gros = écart de clarté des fils plus épais,
    semés au hasard dans la chaîne et la trame : 4 mm sur 45, on les voit encore à deux mètres, où la trame de l'image s'est fondue en aplat ; nuance = teinture
    inégale, large d'une main"""
    uv = a.uv()
    c = _base(a, M, Q, uv, contraste)
    # fils plus clairs et plus foncés, usure très légère
    c = a.vec("SCALE", c, a.math("MULTIPLY", a.plage(a.n("TexNoise", Vector=uv, Scale=520.0, Detail=2).outputs[0], 0.3, 0.7, 0.90, 1.10), a.plage(a.bruit(6.5, 3), 0.3, 0.7, 0.965, 1.03)))
    n = a.normale(Q["relief"], uv, relief) if Q["relief"] else None
    if gros:
        m = a.vec("SCALE", uv, M["scale"])  # mètres sur l'étoffe
        chaine, trame = (a.plage(a.n("TexNoise", Vector=a.vec("MULTIPLY", m, e), Scale=1.0, Detail=1, Roughness=0.5).outputs[0], 0.32, 0.68, -1.0, 1.0) for e in ((250, 22, 1), (22, 250, 1)))
        fils = a.math("ADD", chaine, trame)
        c = a.vec("SCALE", c, a.math("MULTIPLY_ADD", fils, gros / 1.4, 1.0))
        n = a.bosse(fils, 0.8, 0.00015, n)
    if nuance:
        c = a.vec("SCALE", c, a.plage(a.bruit(9.0, 3, 0.6), 0.3, 0.7, 1 - nuance, 1 + nuance))
    p = a.fini(Base_Color=c, Roughness=0.92, Specular_IOR_Level=0.18, Sheen_Weight=duvet, Sheen_Roughness=0.42, Sheen_Tint=tuple(min(1, x * clair + 0.05) for x in M["col"][:3]), Normal=n)
    if passe:
        t = a.n("BsdfTranslucent", Color=a.vec("SCALE", c, 1.05), Normal=n)
        v = a.n("BsdfTransparent", Color=(1, 1, 1))
        # jours entre les fils
        jour = a.math("MULTIPLY", a.plage(a.n("RGBToBW", Color=a.image(Q["couleur"], a.uv(3.0))).outputs[0], 0.25, 0.45, 0.16, 0.0), 1.0) if Q["couleur"] else 0.05
        m = a.n("MixShader", i0=passe, i1=p.outputs[0], i2=t.outputs[0])
        m = a.n("MixShader", i0=jour, i1=m.outputs[0], i2=v.outputs[0])
        a.nt.links.new(m.outputs[0], a.sortie.inputs[0])


def toile(a: Arbre, M: dict, Q: dict, passe: float = 0.45) -> None:
    """abat-jour : lin contrecollé, sans jour entre les fils. Il n'a pas de lumière propre : l'ampoule l'éclaire de dedans, et la trame se lit surtout en transparence"""
    uv = a.uv()
    n = a.normale(Q["relief"], uv, 0.5)
    p = a.fini(Base_Color=_base(a, M, Q, uv, 0.8), Roughness=0.9, Specular_IOR_Level=0.15, Normal=n)
    t = a.n("BsdfTranslucent", Color=_base(a, M, Q, uv, 1.5), Normal=n)
    a.nt.links.new(a.n("MixShader", i0=passe, i1=p.outputs[0], i2=t.outputs[0]).outputs[0], a.sortie.inputs[0])


def opale(a: Arbre, M: dict, Q: dict, bord: tuple = (0.40, 0.33, 0.23)) -> None:
    """globe de verre opale allumé : clair au milieu, plus sombre et plus chaud vers le bord, où le regard traverse plus de verre. Retenu bien au-dessous d'une vraie lampe, comme sur une photo
    où l'on a gardé le dessin du globe. Vu de l'œil et des miroirs seulement : c'est la lampe posée autour du verre qui éclaire (lumineux, dans scene.py)"""
    e = tuple(c * M["emit"] * 0.8 for c in M["col"][:3])
    f = a.math("POWER", a.n("LayerWeight", Blend=0.5).outputs["Facing"], 1.8)  # 0 de face, 1 au bord
    c = a.n("Mix", dict(data_type="RGBA", blend_type="MIX"), i0=f, i6=e, i7=tuple(v * t for v, t in zip(e, bord))).outputs[2]
    r = a.n("LightPath")
    a.nt.links.new(a.n("Emission", Color=c, Strength=a.math("MAXIMUM", r.outputs["Is Camera Ray"], r.outputs["Is Singular Ray"])).outputs[0], a.sortie.inputs[0])
    a.m.cycles.emission_sampling = "NONE"


def usure(a: Arbre, c, force: float):
    """temps passé dehors : crasse dans les creux et au ras du sol, coulures verticales, lavage inégal"""
    creux = a.math("SUBTRACT", 1.0, a.n("AmbientOcclusion", dict(samples=6), Distance=0.5).outputs["AO"])
    creux = a.math("MULTIPLY", a.plage(creux, 0.12, 0.75, 0.0, 1.0), a.plage(a.bruit(6.0, 4, 0.62), 0.32, 0.62, 0.25, 1.0))
    coule = a.math("MULTIPLY", a.plage(a.bruit(9.0, 3, 0.6, etire=(1, 1, 0.055)), 0.50, 0.74, 0.0, 1.0), a.plage(a.bruit(0.9, 2), 0.42, 0.62, 0.0, 1.0))
    sale = a.math("ADD", a.math("MULTIPLY", creux, 0.62), a.math("MULTIPLY", coule, 0.30), borne=True)
    sale = a.math("MULTIPLY", sale, force, borne=True)
    c = a.vec("SCALE", c, a.plage(a.bruit(0.45, 4, 0.6), 0.32, 0.68, 1 - 0.09 * force, 1 + 0.05 * force))
    return a.n("Mix", dict(data_type="RGBA", blend_type="MIX"), i0=sale, i6=c, i7=a.vec("MULTIPLY", c, (0.50, 0.46, 0.40))).outputs[2]


def plaque(a: Arbre, c, uv, force: float):
    """plaque ondulée restée des années sous la neige : creux noircis, coulures dans la pente (v), lichens par colonies"""
    creux = a.plage(a.math("SUBTRACT", 1.0, a.n("AmbientOcclusion", dict(samples=6), Distance=0.09).outputs["AO"]), 0.08, 0.50, 0.0, 1.0)
    coule = a.plage(a.n("TexNoise", Vector=a.vec("MULTIPLY", uv, (30.0, 0.8, 1.0)), Scale=1.0, Detail=4, Roughness=0.6).outputs[0], 0.44, 0.70, 0.0, 1.0)
    noir = a.math("MULTIPLY", a.math("ADD", a.math("MULTIPLY", creux, 0.60), a.math("MULTIPLY", coule, 0.42), borne=True), force, borne=True)
    c = a.n("Mix", dict(data_type="RGBA", blend_type="MIX"), i0=noir, i6=c, i7=a.vec("MULTIPLY", c, (0.40, 0.385, 0.34))).outputs[2]
    lichen = a.math("MULTIPLY", a.plage(a.bruit(30.0, 4, 0.7), 0.51, 0.57, 0.0, 1.0), a.plage(a.bruit(1.9, 3), 0.42, 0.58, 0.0, 1.0))
    return a.n("Mix", dict(data_type="RGBA", blend_type="MIX"), i0=a.math("MULTIPLY", lichen, 0.65 * force), i6=c, i7=(0.27, 0.25, 0.14, 1)).outputs[2]


def mineral(a: Arbre, M: dict, Q: dict, relief: float = 1.0, bas: float | None = None, haut: float | None = None, contraste: float = 1.0, saturation: float = 1.0, ecart: float = 0.0, arete: float = 0.003, vieux: float = 0.0, plaques: float = 0.0, eclat: float = 0.45) -> None:
    """pierre, béton, carrelage, enduit : image, relief et brillance d'origine, grain fin ajouté de près"""
    uv = a.uv()
    c = _base(a, M, Q, uv, contraste)
    t = a.plage(a.bruit(140, 4, 0.65), 0.25, 0.75, 0.94, 1.05)
    if ecart:
        t = a.math("MULTIPLY", t, a.plage(a.ilot(), 0, 1, 1 - ecart, 1 + ecart))
    c = a.vec("SCALE", c, t)
    if saturation != 1.0:
        c = a.teinte(c, saturation=saturation)
    if vieux:
        c = usure(a, c, vieux)
    if plaques:
        c = plaque(a, c, uv, plaques)
    n = a.arrondi(arete) if arete else a.n("NewGeometry").outputs["Normal"]
    if Q["relief"]:
        n = a.normale(Q["relief"], uv, relief * (M.get("ns") or 1), n)
    r = M["rough"]
    if Q["brillance"] and bas is not None:
        r = _brillance(a, M, Q, uv, bas, haut)
    r = a.math("ADD", r, a.plage(a.bruit(5.0, 4), 0.3, 0.7, -0.04, 0.05), borne=True)
    a.fini(Base_Color=c, Roughness=r, Normal=n, Specular_IOR_Level=eclat)


def enrobe(a: Arbre, M: dict, Q: dict, nuance: float = 0.15, fissures: float = 1.0, use: float = 0.0) -> None:
    """sol des abords : l'image d'origine, plus ce que montre la photographie aérienne, des nuances de 40 cm et de 2,5 m, et ce qui se voit à pied, de fines fissures.
    use : part de peinture routière mangée par le passage"""
    ici = a.n("NewGeometry").outputs["Position"]
    c = _base(a, M, Q, a.uv(), 1.0)
    g = a.math("ADD", a.plage(a.bruit(2.5, 4, 0.62, ici), 0.32, 0.68, -nuance * 0.6, nuance * 0.6), a.plage(a.bruit(0.4, 3, 0.6, ici), 0.32, 0.68, -nuance, nuance))
    c = a.vec("SCALE", c, a.math("ADD", 1.0, g))
    if fissures:
        tremble = a.vec("ADD", ici, a.vec("SCALE", a.n("TexNoise", Vector=ici, Scale=3.0, Detail=4.0).outputs["Color"], 0.30))
        d = a.n("TexVoronoi", dict(feature="DISTANCE_TO_EDGE"), Vector=tremble, Scale=0.42).outputs["Distance"]
        f = a.math("MULTIPLY", a.plage(d, 0.0008, 0.0030, 0.62 * fissures, 0.0), a.plage(a.bruit(0.23, 2, 0.5, ici), 0.47, 0.56, 0.0, 1.0))
        c = a.vec("SCALE", c, a.math("SUBTRACT", 1.0, f))
    if use:
        trou = a.math("MULTIPLY", a.plage(a.bruit(38, 4, 0.7, ici), 0.47, 0.60, 0.0, 1.0), a.plage(a.bruit(1.3, 3, 0.6, ici), 0.35, 0.65, 0.35 * use, use))
        c = a.n("Mix", dict(data_type="RGBA", blend_type="MIX"), i0=trou, i6=c, i7=(0.115, 0.112, 0.107, 1)).outputs[2]
    n = a.n("NewGeometry").outputs["Normal"]
    if Q["relief"]:
        n = a.normale(Q["relief"], a.uv(), M.get("ns") or 1, n)
    a.fini(Base_Color=c, Roughness=a.math("SUBTRACT", M["rough"], a.math("MULTIPLY", g, 0.6), borne=True), Normal=n, Specular_IOR_Level=0.4)


def laque(a: Arbre, M: dict, Q: dict, rough: float | None = None, metal: float | None = None, peau: float = 0.05, traces: float = 0.05, vernis: float = 0.0) -> None:
    """surface peinte, laquée, émaillée ou plastique : peau d'orange à peine visible, traces de doigts et d'usage"""
    r0 = M["rough"] if rough is None else rough
    r = a.math("ADD", r0, a.plage(a.bruit(4.2, 5, 0.65), 0.35, 0.72, -traces * 0.5, traces), borne=True)
    n = a.arrondi(0.0018)
    if peau:
        n = a.bosse(a.bruit(260, 1), peau, 0.0006, n)
    a.fini(Base_Color=M["col"][:3], Roughness=r, Metallic=M["metal"] if metal is None else metal, Normal=n, Coat_Weight=vernis, Coat_Roughness=0.05)


def machine(a: Arbre, M: dict, Q: dict, use: float = 1.0) -> None:
    """tôle peinte d'une machine : peinture épaisse, arêtes usées jusqu'à l'apprêt gris là où l'on touche, film gras et poussière dans les creux, brillance inégale"""
    ici, plan = a.n("NewGeometry").outputs["Position"], a.n("NewGeometry").outputs["Normal"]
    n = a.bosse(a.bruit(190, 2, 0.5, ici), 0.09, 0.0008, a.arrondi(0.0018))
    arete = a.math("SUBTRACT", 1.0, a.vec("DOT_PRODUCT", a.arrondi(0.007, 4), plan))  # 0 à plat, 0,1 à 0,3 sur une arête vive
    creux = a.math("SUBTRACT", 1.0, a.n("AmbientOcclusion", dict(samples=4), Distance=0.035).outputs["AO"])
    touche = a.math("MULTIPLY", a.plage(a.bruit(5.5, 3, 0.6, ici), 0.44, 0.62, 0.0, 1.0), a.plage(a.bruit(85, 4, 0.7, ici), 0.36, 0.60, 0.0, 1.0))
    nu = a.math("MULTIPLY", a.math("MULTIPLY", a.plage(arete, 0.035, 0.11, 0.0, 1.0), touche), a.plage(creux, 0.10, 0.35, use, 0.0), borne=True)
    gras = a.math("MULTIPLY", a.plage(creux, 0.18, 0.80, 0.0, 0.62), a.plage(a.bruit(13, 4, 0.6, ici), 0.30, 0.65, 0.35, 1.0))
    c = a.vec("SCALE", M["col"][:3], a.plage(a.bruit(2.6, 4, 0.6, ici), 0.3, 0.7, 0.93, 1.05))
    c = a.n("Mix", dict(data_type="RGBA", blend_type="MIX"), i0=gras, i6=c, i7=a.vec("MULTIPLY", c, (0.42, 0.37, 0.29))).outputs[2]
    c = a.n("Mix", dict(data_type="RGBA", blend_type="MIX"), i0=nu, i6=c, i7=(0.225, 0.222, 0.212)).outputs[2]
    r = a.math("ADD", a.plage(a.bruit(4.6, 5, 0.65, ici), 0.32, 0.70, 0.35, 0.56), a.math("MULTIPLY", nu, 0.10), borne=True)
    a.fini(Base_Color=c, Roughness=r, Normal=n, Specular_IOR_Level=0.45)


def caoutchouc(a: Arbre, M: dict, Q: dict, poudre: float = 0.50) -> None:
    """gomme : noire, jamais uniforme ; une poussière grise par plaques de 5 à 10 cm, davantage sur ce qui regarde vers le haut"""
    ici, uv = a.n("NewGeometry").outputs["Position"], a.uv()
    haut = a.plage(a.n("SeparateXYZ", Vector=a.n("NewGeometry").outputs["Normal"]).outputs[2], -0.3, 0.9, 0.35, 1.0)
    voile = a.math("MULTIPLY", a.plage(a.bruit(12, 4, 0.62, ici), 0.36, 0.68, 0.06, poudre), haut)
    c = a.image(Q["couleur"], uv) if Q["couleur"] else a.vec("SCALE", M["col"][:3], a.plage(a.bruit(60, 3, 0.6, ici), 0.3, 0.7, 0.85, 1.2))
    c = a.n("Mix", dict(data_type="RGBA", blend_type="MIX"), i0=voile, i6=c, i7=(0.120, 0.112, 0.100)).outputs[2]
    n = a.normale(Q["relief"], uv, 1.0, a.arrondi(0.0015)) if Q["relief"] else a.arrondi(0.0015)
    n = a.bosse(a.bruit(420, 2, 0.5, ici), 0.12, 0.0004, n)
    a.fini(Base_Color=c, Roughness=a.plage(a.bruit(9, 4, 0.6, ici), 0.3, 0.7, 0.70, 0.95), Normal=n, Specular_IOR_Level=0.35)


def mousse(a: Arbre, M: dict, Q: dict) -> None:
    """isolant en mousse noire : peau grenue, mate, un peu grise de poussière dessus"""
    ici = a.n("NewGeometry").outputs["Position"]
    haut = a.plage(a.n("SeparateXYZ", Vector=a.n("NewGeometry").outputs["Normal"]).outputs[2], 0.1, 0.95, 0.0, 0.32)
    g = a.bruit(520, 2, 0.6, ici)
    c = a.vec("SCALE", M["col"][:3], a.math("MULTIPLY", a.plage(g, 0.3, 0.7, 0.80, 1.22), a.plage(a.bruit(8, 3, 0.6, ici), 0.3, 0.7, 0.88, 1.14)))
    c = a.n("Mix", dict(data_type="RGBA", blend_type="MIX"), i0=a.math("MULTIPLY", haut, a.plage(a.bruit(17, 3, 0.6, ici), 0.35, 0.65, 0.3, 1.0)), i6=c, i7=(0.14, 0.132, 0.12)).outputs[2]
    a.fini(Base_Color=c, Roughness=0.93, Normal=a.bosse(g, 0.55, 0.0011, a.arrondi(0.0015)), Specular_IOR_Level=0.22)


def vitre_auto(a: Arbre, M: dict, Q: dict) -> None:
    """vitre avant de voiture, une seule épaisseur : on voit au travers, un peu verte, avec les reflets du verre"""
    t, g = a.n("BsdfTransparent", Color=(0.70, 0.76, 0.73)), a.n("BsdfAnisotropic", Color=(1, 1, 1), Roughness=0.0)
    f = a.n("LayerWeight", Blend=0.5).outputs["Facing"]
    a.nt.links.new(a.n("MixShader", i0=a.math("ADD", 0.075, a.math("MULTIPLY", a.math("POWER", f, 5.0), 0.90), borne=True), i1=t.outputs[0], i2=g.outputs[0]).outputs[0], a.sortie.inputs[0])


def housse(a: Arbre, M: dict, Q: dict) -> None:
    """toile de housse : polyester gris un peu satiné, froissé par des années de pliage"""
    ici, uv = a.n("NewGeometry").outputs["Position"], a.uv()
    c = a.vec("SCALE", _base(a, M, Q, uv, 0.5), a.plage(a.bruit(2.2, 4, 0.6, ici), 0.3, 0.7, 0.93, 1.04))
    n = a.bosse(a.bruit(7.0, 3, 0.55, ici), 0.42, 0.012)
    n = a.bosse(a.math("ABSOLUTE", a.math("SUBTRACT", a.bruit(11.0, 2, 0.5, ici), 0.5)), 0.38, 0.012, n)  # plis marqués : crêtes du bruit
    a.fini(Base_Color=c, Roughness=a.plage(a.bruit(5, 3, 0.6, ici), 0.3, 0.7, 0.52, 0.68), Normal=n, Specular_IOR_Level=0.38, Sheen_Weight=0.15, Sheen_Roughness=0.4)


def dalle(a: Arbre, M: dict, Q: dict, bas: float = 0.40, haut: float = 0.78, passages: tuple = (), sciure: tuple = (), murs: tuple = (), huile: tuple = ()) -> None:
    """sol de béton lissé : image, nuages de séchage plus larges qu'elle, donc jamais répétés, brillance inégale ; passages = traces ((x0, y0, x1, y1, largeur, clarté), …)
    en mètres dans la maison : bande plus claire où l'on marche, plus sombre où roulent les pneus ; sciure = ((x, y, demi-axes, force), …), ce que le balai a laissé ;
    murs = ((x0, y0, x1, y1), …), pieds de mur où reste la poussière ; huile = ((x, y, rayon), …), petites taches brillantes"""
    ici, uv = a.n("NewGeometry").outputs["Position"], a.uv()
    c = _base(a, M, Q, uv)
    nuage = a.bruit(0.95, 4, 0.55, ici)
    t = a.math("MULTIPLY", a.plage(nuage, 0.30, 0.70, 0.90, 1.07), a.plage(a.bruit(170, 3, 0.65, ici), 0.25, 0.75, 0.95, 1.04))
    lustre = 0.0
    q = a.n("SeparateXYZ", Vector=ici)
    flou_ = a.math("MULTIPLY", a.math("SUBTRACT", a.bruit(3.2, 4, 0.6, ici), 0.5), 0.34)
    for x0, y0, x1, y1, l, k in passages:  # distance au segment, bord flou et irrégulier
        dx, dy = x1 - x0, y1 - y0
        n2 = dx * dx + dy * dy
        s = a.math("ADD", a.math("MULTIPLY", a.math("SUBTRACT", q.outputs[0], x0), dx / n2), a.math("MULTIPLY", a.math("SUBTRACT", q.outputs[1], y0), dy / n2), borne=True)
        u = a.math("SUBTRACT", a.math("SUBTRACT", q.outputs[0], x0), a.math("MULTIPLY", s, dx))
        v = a.math("SUBTRACT", a.math("SUBTRACT", q.outputs[1], y0), a.math("MULTIPLY", s, dy))
        d = a.math("SQRT", a.math("ADD", a.math("MULTIPLY", u, u), a.math("MULTIPLY", v, v)))
        m = a.math("MULTIPLY", a.plage(a.math("ADD", d, a.math("MULTIPLY", flou_, l)), l * 0.30, l * 0.72, 1.0, 0.0), a.plage(q.outputs[2], 0.15, 0.25, 1.0, 0.0))  # rez-de-chaussée seulement : la terrasse est au-dessus du garage
        t = a.math("MULTIPLY", t, a.math("ADD", 1.0, a.math("MULTIPLY", m, k - 1.0)))
        lustre = a.math("MAXIMUM", lustre, m)
    c = a.vec("SCALE", c, t)
    mele = lambda k, u, v: a.n("Mix", dict(data_type="RGBA", blend_type="MIX"), i0=k, i6=u, i7=v).outputs[2]
    norme = lambda u, v: a.math("SQRT", a.math("ADD", a.math("MULTIPLY", u, u), a.math("MULTIPLY", v, v)))
    loin = lambda x, y, rx=1.0, ry=1.0: norme(a.math("DIVIDE", a.math("SUBTRACT", q.outputs[0], x), rx), a.math("DIVIDE", a.math("SUBTRACT", q.outputs[1], y), ry))
    ici_bas, mat_, gras = a.plage(q.outputs[2], 0.15, 0.25, 1.0, 0.0), 0.0, 0.0
    if murs:  # poussière grise, en bande irrégulière de quelques centimètres
        d = 9.0
        for x0, y0, x1, y1 in murs:
            u = a.math("MAXIMUM", a.math("MAXIMUM", a.math("SUBTRACT", x0, q.outputs[0]), a.math("SUBTRACT", q.outputs[0], x1)), 0.0)
            v = a.math("MAXIMUM", a.math("MAXIMUM", a.math("SUBTRACT", y0, q.outputs[1]), a.math("SUBTRACT", q.outputs[1], y1)), 0.0)
            d = a.math("MINIMUM", d, norme(u, v))
        m = a.math("MULTIPLY", a.plage(a.math("ADD", d, a.math("MULTIPLY", a.math("SUBTRACT", a.bruit(7.0, 4, 0.62, ici), 0.5), 0.22)), 0.0, 0.12, 0.50, 0.0), ici_bas)
        c, mat_ = mele(m, c, (0.215, 0.195, 0.168)), m
    if sciure:  # grains de 2 à 3 mm, 7 % du sol au plus, clairsemés au bord ; un voile à peine blond dessous
        b_, m = a.math("MULTIPLY", a.math("SUBTRACT", a.bruit(2.6, 4, 0.6, ici), 0.5), 1.3), 0.0
        for x, y, rx, ry, k in sciure:
            m = a.math("MAXIMUM", m, a.plage(a.math("ADD", loin(x, y, rx, ry), b_), 0.10, 1.15, k, 0.0))
        m = a.math("MULTIPLY", m, ici_bas)
        g = a.math("ADD", a.math("MULTIPLY", a.bruit(330, 2, 0.6, ici), 0.62), a.math("MULTIPLY", a.bruit(26, 4, 0.65, ici), 0.38))
        s = a.math("MULTIPLY", a.plage(a.math("ADD", g, a.math("MULTIPLY", m, 0.10)), 0.650, 0.686, 0.0, 0.85), a.plage(m, 0.0, 0.10, 0.0, 1.0))
        c = mele(a.math("MULTIPLY", m, 0.10), c, (0.50, 0.385, 0.25))
        c = mele(s, c, a.vec("SCALE", (0.56, 0.40, 0.235), a.plage(a.bruit(210, 1, 0.5, ici), 0.3, 0.7, 0.72, 1.18)))
        mat_ = a.math("MAXIMUM", mat_, s)
    if huile:
        d = 9.0
        for x, y, ray in huile:
            d = a.math("MINIMUM", d, a.math("DIVIDE", loin(x, y), ray))
        gras = a.math("MULTIPLY", a.plage(a.math("ADD", d, a.math("MULTIPLY", a.math("SUBTRACT", a.bruit(19, 3, 0.6, ici), 0.5), 0.9)), 0.45, 1.0, 0.45, 0.0), ici_bas)
        c = a.vec("SCALE", c, a.math("SUBTRACT", 1.0, gras))
    n = a.arrondi(0.002)
    if Q["relief"]:
        n = a.normale(Q["relief"], uv, M.get("ns") or 1, n)
    lustre = a.math("ADD", a.math("SUBTRACT", lustre, a.math("MULTIPLY", mat_, 3.0)), a.math("MULTIPLY", gras, 3.0))
    r = a.math("SUBTRACT", a.plage(a.math("ADD", a.math("MULTIPLY", nuage, 0.6), a.math("MULTIPLY", a.bruit(6.5, 4, 0.6, ici), 0.4)), 0.36, 0.64, bas, haut), a.math("MULTIPLY", lustre, 0.07), borne=True)
    a.fini(Base_Color=c, Roughness=r, Normal=n, Specular_IOR_Level=0.45)


def metal(a: Arbre, M: dict, Q: dict, rough: float | None = None, brosse: float = 0.0, traces: float = 0.06, sans_raie: bool = False) -> None:
    """métal nu : traces, brossage dans un seul sens ; sans_raie : inox de cuisine, dont les rayures d'un dixième de millimètre ne se voient jamais une à une. Elles n'y sont donc
    ni dessinées ni en relief, elles sortiraient en taches ; reste ce que l'on en voit, des reflets étirés de haut en bas, en travers d'un brossage horizontal"""
    r0 = M["rough"] if rough is None else rough
    ici = a.n("NewGeometry").outputs["Position"]
    r = a.math("ADD", r0, a.plage(a.bruit(7.0, 5, 0.65, ici), 0.35, 0.7, -traces, traces), borne=True)
    n = a.arrondi(0.0012)
    if sans_raie:
        a.fini(Base_Color=M["col"][:3], Roughness=r, Metallic=1.0, Normal=n, Anisotropic=0.65, Anisotropic_Rotation=0.25)
        return
    if brosse:
        raie = a.bruit(1.0, 2, 0.5, ici, (14, 14, 1400))
        r = a.math("ADD", r, a.plage(raie, 0.3, 0.7, -0.05, 0.06), borne=True)
        n = a.bosse(raie, brosse, 0.0002, n)
    a.fini(Base_Color=M["col"][:3], Roughness=r, Metallic=1.0, Normal=n, Anisotropic=0.45 if brosse else 0.0)


def imprime(a: Arbre, M: dict, Q: dict) -> None:
    """reliure ou couverture imprimée : l'image telle quelle, sur un papier toilé un peu satiné"""
    ici = a.n("NewGeometry").outputs["Position"]
    n = a.bosse(a.bruit(900, 2, 0.6, ici), 0.12, 0.0003, a.arrondi(0.0006))
    a.fini(Base_Color=a.image(Q["couleur"], a.uv()), Roughness=a.plage(a.bruit(9.0, 4, 0.6, ici), 0.3, 0.7, 0.44, 0.62), Normal=n, Specular_IOR_Level=0.4)


def importe(a: Arbre, M: dict, Q: dict) -> None:
    """modèle importé : ses propres images, à leur finesse d'origine"""
    uv = a.uv()
    r, m = M["rough"], M["metal"]
    if Q["arm"]:
        s = a.n("SeparateColor", Color=a.image(Q["arm"], uv, False))
        r, m = s.outputs[1], (s.outputs[2] if M["metal"] else 0.0)
    elif Q["brillance"]:
        r = a.n("RGBToBW", Color=a.image(Q["brillance"], uv, False)).outputs[0]
    n = a.normale(Q["relief"], uv, 1.0) if Q["relief"] else None
    feuille = any(k in a.m.name for k in ("leaves", "leaf", "plant", "feuill")) and "pot" not in a.m.name.split(":")[-1].replace("potted", "")
    p = a.fini(Base_Color=a.image(Q["couleur"], uv) if Q["couleur"] else M["col"][:3], Roughness=r, Metallic=m, Normal=n)
    if feuille:
        t = a.n("BsdfTranslucent", Color=a.vec("MULTIPLY", a.image(Q["couleur"], uv), (1.1, 1.25, 0.6)))
        a.nt.links.new(a.n("MixShader", i0=0.28, i1=p.outputs[0], i2=t.outputs[0]).outputs[0], a.sortie.inputs[0])


# sol du rez-de-chaussée, en mètres dans la maison : chemin de la porte vitrée au garage, devant l'établi du métal, devant l'établi de menuisier et le tour ; deux traces de pneus par voiture
TRACES = ((7.7, 0.4, 7.9, 4.9, 0.85, 1.07), (7.9, 4.9, 9.4, 5.0, 0.70, 1.06), (8.35, 1.5, 8.35, 3.5, 0.60, 1.08), (1.0, 3.0, 3.9, 2.85, 0.65, 1.07),
          *((x, 0.0, x, 5.0, 0.24, 0.90) for x in (10.31, 11.88, 12.89, 14.45)))
# et sa vie, sans désordre : sciure devant l'établi de menuisier, sous le tour et sous la scie ; poussière au pied des murs ; trois gouttes d'huile sous la fraiseuse, une sous le compresseur
ATELIER = dict(sciure=((3.05, 2.98, 1.15, 0.42, 1.0), (1.35, 3.30, 0.95, 0.40, 1.0), (8.72, 3.28, 0.42, 0.50, 0.55)), murs=((0.45, 0.45, 9.55, 0.45), (9.55, 0.45, 9.55, 6.60), (4.40, 6.60, 9.55, 6.60), (0.45, 0.45, 0.45, 3.95), (0.45, 3.95, 4.40, 6.60)),
               huile=((6.62, 5.12, 0.055), (6.74, 5.03, 0.028), (8.05, 5.22, 0.040), (8.92, 2.41, 0.032)))
RECETTES = {
    "mur": (peinture, {}), "teinte": (peinture, {}), "plafond": (peinture, dict(grain=0.6)), "voisin": (mineral, dict(vieux=0.9)), "voisin_blanc": (mineral, dict(vieux=1.0)), "voisin_ocre": (mineral, dict(vieux=1.0)), 
    **{f"toit_{t}": (mineral, dict(vieux=0.85, arete=0, eclat=0.25)) for t in ("sombre", "moyen", "clair", "galva", "blanc", "rouille")}, "vitre_voisin": (laque, dict(peau=0.0, traces=0.02)), "rideau_voisin": (laque, dict(peau=0.0, traces=0.02)),
    "parquet": (bois, dict(bas=0.30, haut=0.52, relief=1.0, ecart=0.035, sens="u", detail=0.5, arete=0.0, jeu=0.008)),
    "lambris": (bois, dict(bas=0.45, haut=0.70, relief=1.0, ecart=0.03, sens="u", detail=0.6, arete=0.0, jeu=0.006)),
    "panne": (bois, dict(bas=0.55, haut=0.80, relief=0.6, ecart=0.05, sens="u")),
    "chene": (bois, dict(ecart=0.05, detail=0.7)), "chenefonce": (bois, dict(ecart=0.05, detail=0.7)), "bois_ext": (bois, dict(bas=0.5, haut=0.8)),
    "bardage": (bois, dict(bas=0.6, haut=0.9, relief=1.2, sens="u")), "volet": (bois, dict(bas=0.55, haut=0.85, relief=1.0, sens="u")),
    "lin": (tissu, dict(gros=0.06, nuance=0.03)), "linblanc": (tissu, dict(duvet=0.25, contraste=0.9, gros=0.035, nuance=0.015)), "eponge": (tissu, dict(relief=1.5, duvet=0.6, contraste=1.0, nuance=0.02)), "linvert": (tissu, dict(contraste=1.5, gros=0.09, nuance=0.04)), "linocre": (tissu, dict(contraste=1.5, gros=0.09, nuance=0.04)), "toilebleue": (tissu, dict(contraste=1.4, duvet=0.2, gros=0.07, nuance=0.03)),
    "toile": (toile, {}), "opale": (opale, {}),
    "voile": (tissu, dict(passe=0.42, duvet=0.1, contraste=0.9)), "sofa": (tissu, dict(relief=1.3, contraste=1.6, duvet=0.45)), "sofa2": (tissu, dict(relief=1.3, contraste=1.6, duvet=0.45)),
    "teddy": (tissu, dict(relief=1.6, contraste=1.5, duvet=0.6)), "tartan": (tissu, dict(relief=1.3, duvet=0.4, contraste=1.0)), "berbere": (tissu, dict(relief=1.4, duvet=0.4, contraste=1.0)),
    "reliures": (imprime, {}), "couverture": (imprime, {}),
    "osier": (mineral, dict(relief=1.4)), "skis": (mineral, dict(arete=0.001)), "pierre": (mineral, dict(relief=1 / 1.2, arete=0)), "moellon": (mineral, dict(relief=1 / 1.2, arete=0)), "pierre_voisin": (mineral, dict(relief=1 / 1.2, arete=0, vieux=0.35)), "quartzite": (mineral, dict(relief=1.0, arete=0.0015)), "calcaire": (mineral, dict(relief=1.0, arete=0.0015)),
    "granit": (mineral, dict(relief=0.9, contraste=0.85)), "plan": (mineral, {}), "beton": (dalle, dict(passages=TRACES)), "betonmur": (mineral, dict(bas=0.7, haut=0.95)), "beton_dehors": (mineral, dict(bas=0.7, haut=0.95)), "resine": (dalle, dict(bas=0.32, haut=0.62, passages=TRACES, **ATELIER)),
    "facade": (mineral, dict(vieux=0.85, arete=0)), "ocre": (mineral, dict(vieux=0.85, arete=0)), "neige": (mineral, {}), "tole": (mineral, dict(vieux=0.45)), "toleext": (mineral, dict(vieux=0.5, plaques=1.0)), "asphalte": (enrobe, {}), "enrobe_cour": (enrobe, dict(nuance=0.17)), "enrobe_reprise": (enrobe, dict(fissures=0)), "trait_blanc": (enrobe, dict(nuance=0.06, fissures=0, use=0.7)),
    "gravier": (enrobe, dict(nuance=0.20, fissures=0)), "accotement": (enrobe, dict(nuance=0.22, fissures=0)), "trottoir": (mineral, {}), "herbe": (mineral, {}), "terre": (mineral, {}), "ecorce": (mineral, {}),
    "noir": (laque, dict(rough=0.42, metal=0.0, peau=0.12)), "noirmat": (laque, dict(rough=0.62)), "fonte": (laque, dict(rough=0.55, metal=0.0, peau=0.25)), "bac": (laque, {}),
    "chrome": (metal, dict(rough=0.09)), "laiton": (metal, dict(rough=0.24, traces=0.02)), "inox": (metal, dict(rough=0.28, sans_raie=True, traces=0.03)), "acier": (metal, dict(rough=0.33, brosse=0.08)), "cuivre": (metal, {}), "jante": (metal, {}), "miroirauto": (metal, dict(rough=0.02)),
    "auto1": (laque, dict(rough=0.34, metal=0.35, vernis=1.0, peau=0.0)), "auto2": (laque, dict(rough=0.34, metal=0.25, vernis=1.0, peau=0.0)), "auto3": (laque, dict(rough=0.4, vernis=1.0, peau=0.0)),
    "ceram": (laque, dict(rough=0.09, peau=0.02, traces=0.03)), "verrenoir": (laque, dict(rough=0.05, peau=0.0, traces=0.05)), "ecran": (laque, dict(rough=0.10, peau=0.0, traces=0.03)), "vitreauto": (laque, dict(peau=0.0, traces=0.0)),
    "optique": (laque, dict(peau=0.0)), "laquenoire": (laque, dict(peau=0.0, vernis=0.5)),
    # rez-de-chaussée : peintures de machine, gomme, mousse, bois de bout, étiquettes, housse
    "vertmachine": (machine, {}), "grismachine": (machine, dict(use=0.7)), "gristole": (machine, dict(use=0.7)), "bleumachine": (machine, dict(use=1.2)), "caoutchouc": (caoutchouc, {}), "tapis": (caoutchouc, dict(poudre=0.14)),
    "isolant": (mousse, {}), "coque": (mousse, {}), "chenebout": (mineral, dict(arete=0.0015)), "etiquettes": (imprime, {}), "housse": (housse, {}), "vitreclaire": (vitre_auto, {}),
}


MURS = dict(moellon=("projet_moellon", 6.0), pierre=("projet_pierre", 10.0))  # murs en vrai relief : dossier de leur carte de hauteur, maille en mm
RELEVES: list = []  # ceux de l'étage en cours : étage, maillage d'origine, ses sommets, leur recul, objet en relief


def relief(z: str) -> None:
    """donne leur vrai relief aux murs de pierre de l'étage que l'on photographie : joints en creux, pierres en saillie (relief.png, genere_moellons.py : 1 000 points par mm,
    le nu du mur à 20 mm). La lumière rasante y porte ainsi de vraies ombres. La face plane recule de 6 cm derrière un maillage serré, qui garde son image et sa lumière ;
    un seul étage à la fois, pour la mémoire. Appelé par photos.appareil(), donc par les images et par les vues à 360 degrés"""
    import cv2
    import numpy as np
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    if RELEVES and RELEVES[0][0] == z:
        return

    def recule(me, i, d):
        co = np.empty(len(me.vertices) * 3, "f4")
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        co[i] += d
        me.vertices.foreach_set("co", co.ravel())
        me.update()

    while RELEVES:
        _, me, i, d, o = RELEVES.pop()
        recule(me, i, -d)
        bpy.data.meshes.remove(o.data)
    ob = bpy.data.objects.get("A_" + z)
    if ob is None:
        return
    me = ob.data
    lit = lambda q, nom, n, t: (lambda a: (q.foreach_get(nom, a), a)[1])(np.empty(n, t))
    co, vi, mi = lit(me.vertices, "co", len(me.vertices) * 3, "f4").reshape(-1, 3), lit(me.loops, "vertex_index", len(me.loops), "i4"), lit(me.polygons, "material_index", len(me.polygons), "i4")
    assert len(vi) == 3 * len(mi), ob.name + " : faces en triangles attendues"
    uv = {k: lit(me.uv_layers[k].data, "uv", len(vi) * 2, "f4").reshape(-1, 2) for k in ("u0", "u2") if k in me.uv_layers}
    for nom, (dossier, maille) in MURS.items():
        f, j = f"{A}textures/{dossier}/relief.png", me.materials.find(nom)
        if j < 0 or not os.path.exists(f) or not (mi == j).any():
            continue
        h = cv2.imread(f, cv2.IMREAD_UNCHANGED).astype("f4") / 1e6 - 0.020
        pas = (5.95 if nom == "moellon" else 4.80) / h.shape[1]  # mètres par point
        h = np.pad(cv2.GaussianBlur(h, (0, 0), 0.5 * maille / 1000 / pas), 2, mode="edge" if nom == "moellon" else "wrap")
        t = vi.reshape(-1, 3)[mi == j]
        l = np.arange(len(vi)).reshape(-1, 3)[mi == j]
        c = connected_components(coo_matrix((np.ones(2 * len(t)), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), (len(co), len(co))), directed=False)[1][t[:, 0]]
        for k in np.unique(c):
            T, C = t[c == k], l[c == k].ravel()
            i, ix = np.unique(T, return_index=True)
            P, p0 = co[i].astype("f8"), co[i].astype("f8").mean(0)
            n = np.cross(co[T[:, 1]] - co[T[:, 0]], co[T[:, 2]] - co[T[:, 0]]).astype("f8")
            aire = np.linalg.norm(n, axis=1).sum() / 2
            n = n.sum(0) / np.linalg.norm(n.sum(0))
            if aire < 0.3 or abs(n[2]) > 0.1 or not (-3 < p0[0] < 18 and -6 < p0[1] < 12):
                continue  # morceaux, dessus de mur, maisons du lointain
            G = {q: (np.linalg.lstsq(P - p0, v[C[ix]] - v[C[ix]].mean(0), rcond=None)[0], v[C[ix]].mean(0)) for q, v in uv.items()}  # chaque image, en tout point du mur
            U, V = (G["u0"][0][:, q] / np.linalg.norm(G["u0"][0][:, q]) for q in (0, 1))
            a, b = (P - p0) @ U, (P - p0) @ V
            La, Lb = (np.unique(np.round(q, 4)) for q in (a, b))  # lignes des angles et des baies, puis la maille entre elles
            Sa, Sb = (np.concatenate([np.linspace(p, q, max(1, round((q - p) * 1000 / maille)) + 1)[:-1] for p, q in zip(L, L[1:])] + [L[-1:]]) for L in (La, Lb))
            ca, cb = np.meshgrid((Sa[1:] + Sa[:-1]) / 2, (Sb[1:] + Sb[:-1]) / 2)
            plein, q = np.zeros(ca.shape, bool), np.stack([(co[T] - p0) @ U, (co[T] - p0) @ V], -1)
            for (x0, y0), (x1, y1), (x2, y2) in q:
                e = [(x1 - x0) * (cb - y0) - (y1 - y0) * (ca - x0), (x2 - x1) * (cb - y1) - (y2 - y1) * (ca - x1), (x0 - x2) * (cb - y2) - (y0 - y2) * (ca - x2)]
                plein |= np.all([v >= -1e-9 for v in e], 0) | np.all([v <= 1e-9 for v in e], 0)
            ga, gb = np.meshgrid(Sa, Sb)
            X = p0 + ga[..., None] * U + gb[..., None] * V
            u = {q: (X - p0) @ g + m for q, (g, m) in G.items()}
            x, y = u["u0"][..., 0], u["u0"][..., 1]
            x, y = (x.clip(0, 1), y.clip(0, 1)) if nom == "moellon" else (x % 1, y % 1)
            d = cv2.remap(h, (x * (h.shape[1] - 4) + 1.5).astype("f4"), ((1 - y) * (h.shape[0] - 4) + 1.5).astype("f4"), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            m = ga.shape[1]
            s = (np.arange(plein.shape[0])[:, None] * m + np.arange(plein.shape[1]))[plein]
            F = np.stack([s, s + 1, s + 1 + m, s + m], 1)
            # au bord du mur et des baies, le chant rejoint le nu : pas de jour au ras du plafond
            Z = np.pad(plein, 1)
            r = np.concatenate([(np.argwhere(plein & ~w) @ (m, 1))[:, None] + e for w, e in ((Z[:-2, 1:-1], (0, 1)), (Z[2:, 1:-1], (m + 1, m)), (Z[1:-1, :-2], (m, 0)), (Z[1:-1, 2:], (1, m + 1)))])
            N = ga.size
            F = np.concatenate([F, np.c_[r[:, ::-1], r + N]])
            v, F = np.unique(F, return_inverse=True)
            F, X = F.reshape(-1, 4), np.concatenate([(X + d[..., None] * n).reshape(-1, 3), X.reshape(-1, 3)])[v]
            e = bpy.data.meshes.new(f"relief-{z}-{nom}-{k}")
            e.vertices.add(len(X)), e.loops.add(F.size), e.polygons.add(len(F))
            e.vertices.foreach_set("co", X.astype("f4").ravel()), e.loops.foreach_set("vertex_index", F.astype("i4").ravel()), e.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype="i4"))
            e.update(calc_edges=True)
            for q, w in u.items():
                e.uv_layers.new(name=q, do_init=False).data.foreach_set("uv", np.tile(w.reshape(-1, 2), (2, 1))[v][F.ravel()].astype("f4").ravel())
            e.materials.append(bpy.data.materials[nom])
            e.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
            e.normals_split_custom_set_from_vertices([tuple(n)] * len(X))  # normale du mur nu : la carte de normales contient déjà toutes les pentes
            o = bpy.data.objects.new(e.name, e)
            bpy.context.scene.collection.objects.link(o)
            recule(me, i, -0.06 * n)
            RELEVES.append((z, me, i, -0.06 * n, o))
            print("mur en relief :", nom, z, round(aire, 1), "m²,", len(F), "faces", flush=True)


def habille(MAT: dict, sauf: tuple = ()) -> None:
    """rebâtit toutes les matières de la scène qui viennent du modèle"""
    for m in list(bpy.data.materials):
        M = MAT.get(m.name)
        if not M or m.name in sauf or (M["emit"] and m.name not in RECETTES) or M["kind"] in ("glass", "mirror"):
            continue
        Q = sources(M)
        if m.name.startswith("art"):
            a = Arbre(m)
            a.fini(Base_Color=a.image(A + f"art/{m.name}.png", a.uv()), Roughness=0.62, Specular_IOR_Level=0.25)
            continue
        f, k = (importe, {}) if M.get("files") else RECETTES.get(m.name, (laque, {}))
        assert f is not laque or not Q["couleur"], f"{m.name} : cette matière a une image, il lui faut une recette"
        f(Arbre(m), M, Q, **k)
