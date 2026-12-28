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


def bois(a: Arbre, M: dict, Q: dict, bas: float = 0.36, haut: float = 0.62, relief: float = 0.55, ecart: float = 0.10, fil: tuple = (900.0, 14.0), contraste: float = 1.0, sens: str = "v") -> None:
    """bois verni mat : fil et pores plus fins que l'image, planches et panneaux de teintes un peu différentes"""
    uv = a.uv()
    s = M["scale"]
    # le fil suit v dans oak_veneer, u dans les planchers
    ech = (fil[0] * s, fil[1] * s, 1) if sens == "v" else (fil[1] * s, fil[0] * s, 1)
    fibre = a.n("TexNoise", Vector=a.vec("MULTIPLY", uv, ech), Scale=1.0, Detail=3, Roughness=0.6).outputs[0]
    pores = a.plage(a.n("TexNoise", Vector=a.vec("MULTIPLY", uv, tuple(c * 1.9 for c in ech)), Scale=1.0, Detail=1, Roughness=0.4).outputs[0], 0.62, 0.74, 0.0, 1.0)
    i = a.ilot()
    c = _base(a, M, Q, uv, contraste)
    c = a.vec("SCALE", c, a.math("MULTIPLY", a.plage(fibre, 0.25, 0.75, 0.93, 1.06), a.math("SUBTRACT", 1.0, a.math("MULTIPLY", pores, 0.16))))
    c = a.teinte(c, 1.0, a.plage(i, 0, 1, 1 - ecart, 1 + ecart * 0.7), BOIS[a.m.name], a.plage(a.math("FRACT", a.math("MULTIPLY", i, 7.31)), 0, 1, 0.4955, 0.5035))
    n = a.normale(Q["relief"], uv, relief, a.arrondi(0.0022)) if Q["relief"] else a.arrondi(0.0022)
    n = a.bosse(a.math("SUBTRACT", fibre, a.math("MULTIPLY", pores, 0.7)), 0.22, 0.00035, n)
    r = _brillance(a, M, Q, uv, bas, haut)
    r = a.math("ADD", r, a.plage(a.bruit(2.3, 3), 0.3, 0.7, -0.035, 0.045))
    a.fini(Base_Color=c, Roughness=r, Normal=n, Specular_IOR_Level=0.42)


def tissu(a: Arbre, M: dict, Q: dict, relief: float = 1.0, duvet: float = 0.35, contraste: float = 1.25, clair: float = 1.35, passe: float = 0.0) -> None:
    """étoffe : trame, mélange de fils, duvet qui accroche la lumière rasante ; passe = part de lumière qui traverse"""
    uv = a.uv()
    c = _base(a, M, Q, uv, contraste)
    # fils plus clairs et plus foncés, usure très légère
    c = a.vec("SCALE", c, a.math("MULTIPLY", a.plage(a.n("TexNoise", Vector=uv, Scale=520.0, Detail=2).outputs[0], 0.3, 0.7, 0.90, 1.10), a.plage(a.bruit(6.5, 3), 0.3, 0.7, 0.965, 1.03)))
    n = a.normale(Q["relief"], uv, relief) if Q["relief"] else None
    p = a.fini(Base_Color=c, Roughness=0.92, Specular_IOR_Level=0.18, Sheen_Weight=duvet, Sheen_Roughness=0.42, Sheen_Tint=tuple(min(1, x * clair + 0.05) for x in M["col"][:3]), Normal=n)
    if passe:
        t = a.n("BsdfTranslucent", Color=a.vec("SCALE", c, 1.05), Normal=n)
        v = a.n("BsdfTransparent", Color=(1, 1, 1))
        # jours entre les fils
        jour = a.math("MULTIPLY", a.plage(a.n("RGBToBW", Color=a.image(Q["couleur"], a.uv(3.0))).outputs[0], 0.25, 0.45, 0.16, 0.0), 1.0) if Q["couleur"] else 0.05
        m = a.n("MixShader", i0=passe, i1=p.outputs[0], i2=t.outputs[0])
        m = a.n("MixShader", i0=jour, i1=m.outputs[0], i2=v.outputs[0])
        a.nt.links.new(m.outputs[0], a.sortie.inputs[0])


def usure(a: Arbre, c, force: float):
    """temps passé dehors : crasse dans les creux et au ras du sol, coulures verticales, lavage inégal"""
    creux = a.math("SUBTRACT", 1.0, a.n("AmbientOcclusion", dict(samples=6), Distance=0.5).outputs["AO"])
    creux = a.math("MULTIPLY", a.plage(creux, 0.12, 0.75, 0.0, 1.0), a.plage(a.bruit(6.0, 4, 0.62), 0.32, 0.62, 0.25, 1.0))
    coule = a.math("MULTIPLY", a.plage(a.bruit(9.0, 3, 0.6, etire=(1, 1, 0.055)), 0.50, 0.74, 0.0, 1.0), a.plage(a.bruit(0.9, 2), 0.42, 0.62, 0.0, 1.0))
    sale = a.math("ADD", a.math("MULTIPLY", creux, 0.62), a.math("MULTIPLY", coule, 0.30), borne=True)
    sale = a.math("MULTIPLY", sale, force, borne=True)
    c = a.vec("SCALE", c, a.plage(a.bruit(0.45, 4, 0.6), 0.32, 0.68, 1 - 0.09 * force, 1 + 0.05 * force))
    return a.n("Mix", dict(data_type="RGBA", blend_type="MIX"), i0=sale, i6=c, i7=a.vec("MULTIPLY", c, (0.50, 0.46, 0.40))).outputs[2]


def mineral(a: Arbre, M: dict, Q: dict, relief: float = 1.0, bas: float | None = None, haut: float | None = None, contraste: float = 1.0, saturation: float = 1.0, ecart: float = 0.0, arete: float = 0.003, vieux: float = 0.0) -> None:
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
    n = a.arrondi(arete) if arete else a.n("NewGeometry").outputs["Normal"]
    if Q["relief"]:
        n = a.normale(Q["relief"], uv, relief * (M.get("ns") or 1), n)
    r = M["rough"]
    if Q["brillance"] and bas is not None:
        r = _brillance(a, M, Q, uv, bas, haut)
    r = a.math("ADD", r, a.plage(a.bruit(5.0, 4), 0.3, 0.7, -0.04, 0.05), borne=True)
    a.fini(Base_Color=c, Roughness=r, Normal=n, Specular_IOR_Level=0.45)


def laque(a: Arbre, M: dict, Q: dict, rough: float | None = None, metal: float | None = None, peau: float = 0.05, traces: float = 0.05, vernis: float = 0.0) -> None:
    """surface peinte, laquée, émaillée ou plastique : peau d'orange à peine visible, traces de doigts et d'usage"""
    r0 = M["rough"] if rough is None else rough
    r = a.math("ADD", r0, a.plage(a.bruit(4.2, 5, 0.65), 0.35, 0.72, -traces * 0.5, traces), borne=True)
    n = a.arrondi(0.0018)
    if peau:
        n = a.bosse(a.bruit(260, 1), peau, 0.0006, n)
    a.fini(Base_Color=M["col"][:3], Roughness=r, Metallic=M["metal"] if metal is None else metal, Normal=n, Coat_Weight=vernis, Coat_Roughness=0.05)


def metal(a: Arbre, M: dict, Q: dict, rough: float | None = None, brosse: float = 0.0, traces: float = 0.06) -> None:
    """métal nu : traces, brossage dans un seul sens"""
    r0 = M["rough"] if rough is None else rough
    ici = a.n("NewGeometry").outputs["Position"]
    r = a.math("ADD", r0, a.plage(a.bruit(7.0, 5, 0.65, ici), 0.35, 0.7, -traces, traces), borne=True)
    n = a.arrondi(0.0012)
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


RECETTES = {
    "mur": (peinture, {}), "teinte": (peinture, {}), "plafond": (peinture, dict(grain=0.6)), "voisin": (mineral, dict(vieux=0.9)), "voisin_blanc": (mineral, dict(vieux=1.0)), "voisin_ocre": (mineral, dict(vieux=1.0)), "voisintoit": (mineral, dict(vieux=0.7)), "voisintoit2": (mineral, dict(vieux=0.7)),
    "parquet": (bois, dict(bas=0.30, haut=0.52, relief=0.9, ecart=0.0, sens="u")),
    "lambris": (bois, dict(bas=0.45, haut=0.70, relief=0.9, ecart=0.0, sens="u")),
    "chene": (bois, {}), "chenefonce": (bois, {}), "bois_ext": (bois, dict(bas=0.5, haut=0.8)),
    "bardage": (bois, dict(bas=0.6, haut=0.9, relief=1.2, sens="u")), "volet": (bois, dict(bas=0.55, haut=0.85, relief=1.0, sens="u")),
    "lin": (tissu, {}), "linblanc": (tissu, dict(duvet=0.25, contraste=0.9)), "linvert": (tissu, dict(contraste=1.5)), "linocre": (tissu, dict(contraste=1.5)), "toilebleue": (tissu, dict(contraste=1.4, duvet=0.2)),
    "voile": (tissu, dict(passe=0.42, duvet=0.1, contraste=0.9)), "sofa": (tissu, dict(relief=1.3, contraste=1.6, duvet=0.45)), "sofa2": (tissu, dict(relief=1.3, contraste=1.6, duvet=0.45)),
    "teddy": (tissu, dict(relief=1.6, contraste=1.5, duvet=0.6)), "tartan": (tissu, dict(relief=1.3, duvet=0.4, contraste=1.0)), "berbere": (tissu, dict(relief=1.4, duvet=0.4, contraste=1.0)),
    "reliures": (imprime, {}), "couverture": (imprime, {}),
    "osier": (mineral, dict(relief=1.4)), "skis": (mineral, dict(arete=0.001)), "pierre": (mineral, dict(relief=1.15, bas=0.65, haut=0.95)), "quartzite": (mineral, dict(relief=1.0, arete=0.0015)), "calcaire": (mineral, dict(relief=1.0, arete=0.0015)),
    "granit": (mineral, dict(relief=0.9, contraste=0.85)), "plan": (mineral, {}), "beton": (mineral, {}), "betonmur": (mineral, dict(bas=0.7, haut=0.95)), "resine": (mineral, {}),
    "facade": (mineral, dict(vieux=0.85, arete=0)), "ocre": (mineral, dict(vieux=0.85, arete=0)), "neige": (mineral, {}), "tole": (mineral, {}), "toleext": (mineral, dict(vieux=0.8)), "asphalte": (mineral, {}), "trottoir": (mineral, {}), "herbe": (mineral, {}), "terre": (mineral, {}), "ecorce": (mineral, {}),
    "noir": (laque, dict(rough=0.42, metal=0.0, peau=0.12)), "noirmat": (laque, dict(rough=0.62)), "fonte": (laque, dict(rough=0.55, metal=0.0, peau=0.25)), "bac": (laque, {}),
    "chrome": (metal, dict(rough=0.09)), "laiton": (metal, dict(rough=0.24, traces=0.02)), "inox": (metal, dict(rough=0.27, brosse=0.12)), "acier": (metal, dict(rough=0.33, brosse=0.08)), "cuivre": (metal, {}), "jante": (metal, {}), "miroirauto": (metal, dict(rough=0.02)),
    "auto1": (laque, dict(rough=0.34, metal=0.35, vernis=1.0, peau=0.0)), "auto2": (laque, dict(rough=0.34, metal=0.25, vernis=1.0, peau=0.0)), "auto3": (laque, dict(rough=0.4, vernis=1.0, peau=0.0)),
    "ceram": (laque, dict(rough=0.09, peau=0.02, traces=0.03)), "verrenoir": (laque, dict(rough=0.05, peau=0.0, traces=0.05)), "ecran": (laque, dict(rough=0.10, peau=0.0, traces=0.03)), "vitreauto": (laque, dict(peau=0.0, traces=0.0)),
    "optique": (laque, dict(peau=0.0)), "laquenoire": (laque, dict(peau=0.0, vernis=0.5)),
}


def habille(MAT: dict, sauf: tuple = ()) -> None:
    """rebâtit toutes les matières de la scène qui viennent du modèle"""
    for m in list(bpy.data.materials):
        M = MAT.get(m.name)
        if not M or m.name in sauf or M["emit"] or M["kind"] in ("glass", "mirror"):
            continue
        Q = sources(M)
        if m.name.startswith("art"):
            a = Arbre(m)
            a.fini(Base_Color=a.image(A + f"art/{m.name}.png", a.uv()), Roughness=0.62, Specular_IOR_Level=0.25)
            continue
        f, k = (importe, {}) if M.get("files") else RECETTES.get(m.name, (laque, {}))
        assert f is not laque or not Q["couleur"], f"{m.name} : cette matière a une image, il lui faut une recette"
        f(Arbre(m), M, Q, **k)
