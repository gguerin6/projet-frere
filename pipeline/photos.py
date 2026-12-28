"""Images calculées (Blender Cycles) aux points de vue de la visite : lumière, matières et optique d'une vraie photographie.

Usage : python pipeline/photos.py --enregistre .cache/maison.blend            scène complète, une fois après chaque changement du modèle (3 minutes)
        python pipeline/photos.py A0 B0 … --scene .cache/maison.blend         images, sans rien reconstruire (--spp 64, --taille 1920x1080, --fils 4)
        python pipeline/photos.py --expositions --scene .cache/maison.blend   exposition de chaque pièce, tous les 30 degrés, pour l'application

Un point de vue se nomme par sa zone et son rang dans plan.VIEWS. L'appareil est toujours de niveau (verticales droites) ; hauteur de l'œil, champ
vertical et décentrement viennent du point de vue. L'application prend le même cadrage, pose l'image sur la vue 3D quand on arrive et l'efface dès que
l'on bouge.
- Formes : celles du modèle, deux fois plus finement découpées que dans l'application (MAISON_FIN, core/model/lib.py). Matières : pipeline/matieres.py.
- Exposition et balance : automatiques, comme sur un appareil, et rangées dans core/lighting/expositions.json ; l'application reprend les mêmes au même
  endroit. Contraste et saturation sont lus dans standalone/src/app.js.
- Fenêtres : vu de l'intérieur, le dehors est assombri par un filtre posé sur les vitres, comme le font les photographes, pour rester lisible.
  On y voit le paysage réel de Beuil (pipeline/panorama.py), jamais le ciel de scene.py, qui n'éclaire que les surfaces mates.
- Vitres et miroirs, absents du précalcul de la lumière, sont ajoutés ici, ainsi que les poils des tapis, l'herbe et les arbres proches.
- Rapidité : après le premier rebond, la lumière vient du calcul déjà fait pour l'application (pipeline/raccourci.py) ; --complet pour tout recalculer.
Sortie : core/lighting/photos/<zone><rang>.webp ; valeurs linéaires gardées dans .cache/photos pour redévelopper sans recalculer (--redeveloppe).
"""
import argparse
import json
import math
import os
import re
import sys
import time

_p = argparse.ArgumentParser()
_p.add_argument("vues", nargs="*")
_p.add_argument("--spp", type=int, default=64)
_p.add_argument("--taille", default="1920x1080")
_p.add_argument("--sortie", default="")
_p.add_argument("--scene", default="")
_p.add_argument("--enregistre", default="")
_p.add_argument("--redeveloppe", action="store_true")
_p.add_argument("--expositions", action="store_true")
_p.add_argument("--complet", action="store_true")
_p.add_argument("--fils", type=int, default=int(os.environ.get("MAISON_THREADS", 0)) or 4)
_p.add_argument("--essai", action="store_true", help="sans arêtes adoucies ni poils : aperçu rapide")
_p.add_argument("--ev", type=float, default=0.0)
ARGS = _p.parse_args()
sys.argv = sys.argv[:1]
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
O = RACINE + "/.cache/"

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

sys.path.insert(0, RACINE + "/pipeline")
from sortie import dehors_vu  # noqa: E402

if ARGS.scene or ARGS.redeveloppe:
    J_ = json.load(open((ARGS.scene or ARGS.enregistre or O + "maison.blend").replace(".blend", ".json"), encoding="utf-8"))
    VIEWS, ZH, ridge, sl, floors, solids, MAT, TAPIS, ROOMS, ROOM_IDS = (J_[k] for k in ("VIEWS", "ZH", "ridge", "sl", "floors", "solids", "MAT", "TAPIS", "ROOMS", "ROOM_IDS"))
    s2l = lambda x: np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
    if not ARGS.redeveloppe:
        import bpy
        from mathutils import Vector as V

        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(ARGS.scene))
        sc = bpy.context.scene
        C = sc.cycles
else:
    import copy

    os.environ["MAISON_FIN"] = "1"
    sys.path.insert(0, RACINE + "/core/model")
    import plan

    ORIGINE = copy.deepcopy(plan.MAT)  # couleurs avant que scene.py ne les adapte à ses images réduites
    from scene import *  # noqa: E402,F403  (construit la scène et ses éclairages)
    from matieres import habille, sources  # noqa: E402

APP = open(RACINE + "/standalone/src/app.js", encoding="utf-8").read()
nombre = lambda motif: [float(v) for v in re.search(motif, APP).groups()]
CONTRASTE, SATURATION = nombre(r"pow\(max\(color,0\.\),vec3\(([\d.]+)\)\)")[0], nombre(r"color=l\+\(color-l\)\*([\d.]+)")[0]
LOIN = 2.07  # le panorama est enregistré sur une échelle deux fois plus basse que la lumière de scene.py
DEHORS = dehors_vu("ete")  # exposition du dehors vu de l'intérieur, selon la direction ; la même que dans app.js
MOYENNE, NETTETE = (0.53, 0.47), 0.30  # clarté moyenne visée par l'exposition automatique, dedans et dehors ; accentuation finale
EXPOSITIONS = RACINE + "/core/lighting/expositions.json"


def _matiere(nom: str, construit) -> object:
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    s = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(construit(nt), s.inputs[0])
    return m


def baies(portes: list) -> None:
    """portes ouvertes sur le dehors : l'appareil y voit le soleil avec la même retenue que derrière une vitre (filtre()) ; portes = [(x0, y0, x1, y1, z0, z1)]"""
    def libre(nt: object):
        a, b, ray, mx = (nt.nodes.new("ShaderNode" + t) for t in ("BsdfTransparent", "BsdfTransparent", "LightPath", "MixShader"))
        a.inputs[0].default_value, b.name = (1, 1, 1, 1), "filtre"
        for s, e in ((ray.outputs["Is Camera Ray"], mx.inputs[0]), (a.outputs[0], mx.inputs[1]), (b.outputs[0], mx.inputs[2])):
            nt.links.new(s, e)
        return mx.outputs[0]

    m = _matiere("baie-ouverte", libre)
    lieu = lambda x, y, ext: any(bool(r[6]) == ext and r[2] <= x <= r[4] and r[3] <= y <= r[5] for r in ROOMS if (r[0] == "X") == ext)
    for x0, y0, x1, y1, z0, z1 in portes:
        x, y, e = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0 < y1 - y0)
        for s in (-1, 1):  # du côté du dehors, contre le mur
            u, v = (x + s * 0.4 * e, y + s * 0.4 * (not e))
            if lieu(u, v, True) and lieu(2 * x - u, 2 * y - v, False):
                a, b = (((x1 if s > 0 else x0), y0), ((x1 if s > 0 else x0), y1)) if e else ((x0, (y1 if s > 0 else y0)), (x1, (y1 if s > 0 else y0)))
                me = bpy.data.meshes.new("baie")
                me.from_pydata([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], [], [(0, 1, 2, 3)])
                me.materials.append(m)
                sc.collection.objects.link(bpy.data.objects.new("baie", me))


def vitrages() -> None:
    """vitres, verre dépoli et miroirs"""
    def noeud(nt: object, t: str, **k):
        n = nt.nodes.new(t)
        for a, v in k.items():
            n.inputs[a].default_value = v
        return n

    def claire(nt: object):
        clair, voit = noeud(nt, "ShaderNodeBsdfTransparent", Color=(0.985, 0.99, 0.985, 1)), noeud(nt, "ShaderNodeBsdfTransparent", Color=(0.96, 0.975, 0.965, 1))
        voit.name = "filtre"
        ray, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(ray.outputs["Is Camera Ray"], mx.inputs[0])
        nt.links.new(clair.outputs[0], mx.inputs[1])
        nt.links.new(voit.outputs[0], mx.inputs[2])
        g, fr, m2 = noeud(nt, "ShaderNodeBsdfAnisotropic", Roughness=0.0), noeud(nt, "ShaderNodeFresnel", IOR=1.5), nt.nodes.new("ShaderNodeMixShader")
        x = nt.nodes.new("ShaderNodeMath")
        x.operation = "MULTIPLY"
        nt.links.new(fr.outputs[0], x.inputs[0])
        nt.links.new(ray.outputs["Is Camera Ray"], x.inputs[1])  # le reflet n'est vu que de la caméra : la lumière entre comme dans le précalcul
        nt.links.new(x.outputs[0], m2.inputs[0])
        nt.links.new(mx.outputs[0], m2.inputs[1])
        nt.links.new(g.outputs[0], m2.inputs[2])
        return m2.outputs[0]

    def givree(nt: object):
        """verre dépoli : la lumière le traverse comme dans le précalcul, l'appareil voit une surface claire (assombrie par filtre() au soleil, sinon elle serait brûlée)"""
        a, t, mx = noeud(nt, "ShaderNodeBsdfTranslucent", Color=(0.92, 0.95, 0.95, 1)), noeud(nt, "ShaderNodeBsdfTransparent", Color=(0.97, 0.98, 0.98, 1)), noeud(nt, "ShaderNodeMixShader")
        d, m2 = noeud(nt, "ShaderNodeBsdfDiffuse", Color=(0.85, 0.89, 0.89, 1)), nt.nodes.new("ShaderNodeMixShader")
        ray, a.name, d.name = nt.nodes.new("ShaderNodeLightPath"), "givre-a", "givre-b"
        m2.inputs[0].default_value = 0.45
        nt.links.new(a.outputs[0], m2.inputs[1])
        nt.links.new(d.outputs[0], m2.inputs[2])
        nt.links.new(ray.outputs["Is Camera Ray"], mx.inputs[0])
        nt.links.new(t.outputs[0], mx.inputs[1])
        nt.links.new(m2.outputs[0], mx.inputs[2])
        return mx.outputs[0]

    dedans = lambda z, p: any(r[0] == z and not r[6] and r[2] <= p[0] <= r[4] and r[3] <= p[1] <= r[5] for r in ROOMS)
    mats = {"glass": _matiere("vitre-claire", claire), "cloison": _matiere("vitre-interieure", claire), "frost": _matiere("vitre-givree", givree), "soleil": _matiere("vitre-givree-soleil", givree), "mirror": _matiere("miroir-net", lambda nt: noeud(nt, "ShaderNodeBsdfAnisotropic", Color=(0.90, 0.92, 0.91, 1), Roughness=0.0).outputs[0])}
    for i, s in enumerate(specials):
        k = "frost" if s.get("frost") else s["kind"]
        if k not in mats or s["zone"] == "N":
            continue
        P = np.array(s["P"], float)
        if s.get("dyn"):  # vantail représenté dans sa position habituelle
            d = dyns[s["dyn"]]
            q = P - np.array(d["pivot"])
            if d["open"]:
                a = math.radians(d["ang"])
                q = np.c_[q[:, 0] * math.cos(a) - q[:, 1] * math.sin(a), q[:, 0] * math.sin(a) + q[:, 1] * math.cos(a), q[:, 2]]
                g = d.get("glisse")
                if g:
                    q[:, :2] += g[:2]
            P = q + np.array(d["pivot"])
        c, n = P.mean(0), np.cross(P[1] - P[0], P[3] - P[0])
        n *= 0.25 / np.linalg.norm(n)
        if k == "glass" and dedans(s["zone"], c + n) and dedans(s["zone"], c - n):
            k = "cloison"  # paroi de douche, écran de machine : le filtre des fenêtres n'y a pas sa place
        if k == "frost" and s["zone"] == "G":
            k = "soleil"  # portes du garage et de l'atelier, plein sud
        me = bpy.data.meshes.new(f"special-{i}")
        me.from_pydata([tuple(p) for p in P], [], [(0, 1, 2, 3)])
        me.materials.append(mats[k])
        o = bpy.data.objects.new(f"special-{i}", me)
        sc.collection.objects.link(o)


def sans_coupes() -> None:
    """retire les plaques qui ferment le haut des murs dans la maquette : elles débordent les façades de 3 mm, une ligne sombre à chaque étage"""
    import bmesh

    for me in bpy.data.meshes:
        i = me.materials.find("cap")
        if i >= 0:
            b = bmesh.new()
            b.from_mesh(me)
            bmesh.ops.delete(b, geom=[f for f in b.faces if f.material_index == i], context="FACES")
            b.to_mesh(me)
            b.free()


def rebonds_simples() -> None:
    """après un premier rebond, une surface mate n'est plus que sa couleur : relief, arêtes et brillance ne sont calculés que là où on les voit"""
    for m in bpy.data.materials:
        if not m.use_nodes or m.name.startswith(("vitre", "miroir")):
            continue
        nt = m.node_tree
        p, s = next((k for k in nt.nodes if k.type == "BSDF_PRINCIPLED"), None), next((k for k in nt.nodes if k.type == "OUTPUT_MATERIAL"), None)
        if p is None or s is None or not s.inputs[0].links or s.inputs[0].links[0].from_node != p or (p.inputs["Emission Strength"].default_value > 0 and max(p.inputs["Emission Color"].default_value[:3]) > 0):
            continue
        ray, mat, mx, ou = (nt.nodes.new(t) for t in ("ShaderNodeLightPath", "ShaderNodeBsdfDiffuse", "ShaderNodeMixShader", "ShaderNodeMath"))
        base = p.inputs["Base Color"]
        if base.links:
            nt.links.new(base.links[0].from_socket, mat.inputs[0])
        else:
            mat.inputs[0].default_value = base.default_value
        ou.operation = "MAXIMUM"
        nt.links.new(ray.outputs["Is Camera Ray"], ou.inputs[0])
        nt.links.new(ray.outputs["Is Glossy Ray"], ou.inputs[1])
        for a, b in ((ou.outputs[0], mx.inputs[0]), (mat.outputs[0], mx.inputs[1]), (p.outputs[0], mx.inputs[2]), (mx.outputs[0], s.inputs[0])):
            nt.links.new(a, b)


def lointain() -> None:
    """paysage réel derrière les fenêtres et dans les reflets ; le ciel de scene.py n'éclaire plus que les surfaces mates"""
    f = O + "pano_ete.npy"  # valeurs complètes du dernier calcul ; à défaut, l'image de l'application
    im = np.load(f).astype("f4") if os.path.exists(f) else s2l(np.asarray(Image.open(RACINE + "/assets/paysage/ete.jpg").convert("RGB"), "f4") / 255).astype("f4")
    w = im.shape[1]
    h = w // 2
    e = 90 - (np.arange(h) + 0.5) / h * 180
    f = np.where(e > 50, (90 - e) / 400, np.where(e > -35, 0.1 + (50 - e) * 0.82 / 85, 0.92 - (e + 35) * 0.08 / 55)) * im.shape[0] - 0.5
    a = np.clip(f.astype(int), 0, im.shape[0] - 2)
    b = np.clip(f - a, 0, 1)[:, None, None].astype("f4")
    px = np.ones((h, w, 4), "f4")
    px[..., :3] = (im[a] * (1 - b) + im[a + 1] * b)[::-1]  # mêmes colonnes dans l'application et dans une texture d'environnement de Blender ; lignes à partir du bas
    I = bpy.data.images.new("loin", w, h, float_buffer=True)
    I.colorspace_settings.name = "Linear Rec.709"
    I.pixels.foreach_set(px.ravel())
    I.pack()
    nt = sc.world.node_tree
    ciel, sortie = next(n for n in nt.nodes if n.type == "BACKGROUND" and n.name != "loin"), next(n for n in nt.nodes if n.type == "OUTPUT_WORLD")
    for n in [n for n in nt.nodes if n.get("loin")]:
        nt.nodes.remove(n)
    tx, fond, ray, mx = (nt.nodes.new(t) for t in ("ShaderNodeTexEnvironment", "ShaderNodeBackground", "ShaderNodeLightPath", "ShaderNodeMixShader"))
    tx.image, fond.name, fond.inputs[1].default_value = I, "loin", LOIN
    vu, neufs = ray.outputs["Is Camera Ray"], [tx, fond, ray, mx]
    for autre in ("Is Glossy Ray", "Is Transmission Ray"):
        ou = nt.nodes.new("ShaderNodeMath")
        ou.operation = "MAXIMUM"
        nt.links.new(vu, ou.inputs[0])
        nt.links.new(ray.outputs[autre], ou.inputs[1])
        vu = ou.outputs[0]
        neufs.append(ou)
    mat = nt.nodes.new("ShaderNodeMath")  # la lumière diffusée à travers un verre dépoli ou un brin d'herbe vient du même ciel que celle des surfaces mates
    mat.operation, mat.use_clamp = "SUBTRACT", True
    nt.links.new(vu, mat.inputs[0])
    nt.links.new(ray.outputs["Is Diffuse Ray"], mat.inputs[1])
    vu = mat.outputs[0]
    neufs.append(mat)
    for n in neufs:
        n["loin"] = 1
    for a, b in ((tx.outputs[0], fond.inputs[0]), (vu, mx.inputs[0]), (ciel.outputs[0], mx.inputs[1]), (fond.outputs[0], mx.inputs[2]), (mx.outputs[0], sortie.inputs[0])):
        nt.links.new(a, b)


def parois_dehors() -> object:
    """arbre des parois verticales du dehors, contre lesquelles l'herbe s'arrête"""
    from mathutils.bvhtree import BVHTree

    V_, F_ = [], []
    for z, L in dense.items():
        if z[0] != "X" or z in dyns:
            continue
        for m, vs, fs, *_ in L:
            if m in ("herbe", "terre", "asphalte", "arbres"):
                continue
            vs = np.asarray(vs, float)
            t = np.array([(f[0], f[i], f[i + 1]) for f in fs for i in range(1, len(f) - 1)])
            n = np.cross(vs[t[:, 1]] - vs[t[:, 0]], vs[t[:, 2]] - vs[t[:, 0]])
            t = t[np.abs(n[:, 2]) < 0.6 * np.maximum(np.linalg.norm(n, axis=1), 1e-12)]
            F_ += (t + sum(map(len, V_))).tolist()
            V_.append(vs)
    n = sum(map(len, V_))
    for p in patches:
        if p["zone"] == "X" and p["mat"] not in ("herbe", "terre", "asphalte", "arbres"):
            q = np.asarray(p["P"], float)
            u = np.cross(*(q[list(p["T"][0][1:])] - q[p["T"][0][0]]))
            if abs(u[2]) < 0.6 * np.linalg.norm(u):
                F_ += [[n + k for k in t] for t in p["T"]]
                V_.append(q)
                n += len(q)
    return BVHTree.FromPolygons(np.concatenate(V_).tolist(), F_, all_triangles=True)


def sur_l_herbe() -> object:
    """dit, pour des points au sol, si la première surface rencontrée en descendant est bien de l'herbe : rien ne pousse sur les marches, la cour ou le gravier"""
    from mathutils.bvhtree import BVHTree

    V_, F_, H = [], [], []
    for m, vs, fs in [(p["mat"], p["P"], p["T"]) for p in patches if p["zone"] == "X"] + [q[:3] for z, L in dense.items() if z[0] == "X" and z not in dyns for q in L if q[0] != "arbres"]:
        n = len(V_)
        V_ += [tuple(map(float, v)) for v in vs]
        F_ += [[n + k for k in f] for f in fs]
        H += [m == "herbe"] * len(fs)
    T = BVHTree.FromPolygons(V_, F_)

    def sous(x: np.ndarray) -> bool:
        i = T.ray_cast((x[0], x[1], x[2] + 0.45), (0, 0, -1), 1.2)[2]
        return i is not None and H[i]

    return lambda X: np.array([sous(x) for x in X], bool)


def ecarte(T: object, X: np.ndarray, N: np.ndarray, ecart: float) -> np.ndarray:
    """repousse les touffes d'herbe à « ecart » des parois, sans quitter la pente ; rend celles qui ont trouvé leur place"""
    garde = np.ones(len(X), bool)
    for i, x in enumerate(X):
        for tour in range(4):
            q, *_ = T.find_nearest((x[0], x[1], x[2] + 0.12), ecart)
            if q is None:
                break
            d = np.array([x[0] - q[0], x[1] - q[1]])
            d *= (ecart * 1.02 - np.linalg.norm(d)) / max(np.linalg.norm(d), 1e-6)
            x[:2] += d
            x[2] -= d @ N[i, :2] / max(N[i, 2], 0.3)
        else:
            garde[i] = False
    return garde


def semis(P: np.ndarray, d: np.ndarray, g) -> tuple:
    """un point par case d'une grille de 25 cm, tiré au hasard dans sa case puis posé sur les triangles P : au hasard seul, des plaques resteraient nues.
    Plus clair au loin (d : distance de chaque triangle à la maison). Rend les points mélangés et leur triangle"""
    pas, X, I = 0.25, [], []
    for i, t in enumerate(P):
        (x0, y0), (x1, y1) = np.floor(t[:, :2].min(0) / pas).astype(int), np.ceil(t[:, :2].max(0) / pas).astype(int)
        u, v = (q.ravel() for q in np.meshgrid(np.arange(x0, x1), np.arange(y0, y1)))
        r = np.stack([np.modf(np.abs(np.sin(u * a + v * b + c) * 43758.5453))[0] for a, b, c in ((12.9898, 78.233, 0), (39.346, 11.135, 1), (73.156, 52.235, 2))])  # le même tirage pour tous les triangles d'une case
        x, y = (u + r[0]) * pas, (v + r[1]) * pas
        (ax, ay), (bx, by), (cx, cy) = t[:, :2]
        D = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(D) < 1e-9:
            continue
        k, l = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / D, ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / D
        ok = (k >= 0) & (l >= 0) & (k + l <= 1) & (r[2] < np.interp(d[i], [12, 30, 75], [1.0, 0.62, 0.22]))
        X.append(k[ok, None] * t[0] + l[ok, None] * t[1] + (1 - k - l)[ok, None] * t[2])
        I.append(np.full(ok.sum(), i))
    X, I = np.concatenate(X), np.concatenate(I)
    o = g.permutation(len(X))
    return X[o], I[o]


def ombre_du_pied() -> None:
    """entre les brins, le sol est à l'ombre : on l'assombrit là où l'herbe pousse en relief, de moins en moins jusqu'à 75 m"""
    nt = bpy.data.materials["herbe"].node_tree
    N, K = nt.nodes.new, nt.links.new
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"]
    geo, dist, cadre, m = N("ShaderNodeNewGeometry"), N("ShaderNodeVectorMath"), N("ShaderNodeMapRange"), N("ShaderNodeVectorMath")
    dist.operation, dist.inputs[1].default_value, m.operation = "DISTANCE", (5, 3.5, 3), "SCALE"
    for k, v in (("From Min", 30), ("From Max", 75), ("To Min", 0.42), ("To Max", 1.0)):
        cadre.inputs[k].default_value = v
    K(geo.outputs["Position"], dist.inputs[0]), K(dist.outputs["Value"], cadre.inputs["Value"]), K(cadre.outputs[0], m.inputs["Scale"])
    K(b.links[0].from_socket, m.inputs[0]), K(m.outputs[0], b)


def nature() -> None:
    """dehors, en volume : les arbres isolés à la place de leurs plans découpés, et de l'herbe sur les talus autour de la maison"""
    import arbres
    from arbres_proches import ARBRES
    from environs import terre

    m = bpy.data.materials["arbres"]
    m.node_tree.nodes.clear()
    m.node_tree.links.new(m.node_tree.nodes.new("ShaderNodeBsdfTransparent").outputs[0], m.node_tree.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    vert = bpy.data.collections.new("nature")
    sc.collection.children.link(vert)
    for i, (x, y, h) in enumerate(ARBRES):
        arbres.plante(np.array([[x, y, float(terre(x, y)), h]]), "epicea", 1 + i % 3, 0, vert, True, np.random.default_rng(i))
    P = [[p["P"][k] for k in t] for p in patches if p["mat"] == "herbe" and p["zone"] == "X" for t in p["T"]]  # talus de la maison
    P += [[q[1][k] for k in t[:3]] for z, L in dense.items() if z[0] == "X" and z not in dyns for q in L if q[0] == "herbe" for t in q[2]]  # prés alentour
    P = np.array(P, float)
    c = P.mean(1)
    d = np.hypot(c[:, 0] - 5, c[:, 1] - 3.5)
    P, d = P[d < 75], d[d < 75]
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    a = np.linalg.norm(n, axis=1)
    ok = (a > 1e-6) & (n[:, 2] / np.maximum(a, 1e-9) > 0.3)
    P, n, a, d = P[ok], n[ok] / a[ok][:, None], a[ok] / 2, d[ok]
    g, T, herbe = np.random.default_rng(11), parois_dehors(), sur_l_herbe()
    ombre_du_pied()
    X_, i_ = semis(P, d, g)
    for q in range(5):
        X, i = X_[q::5].copy(), i_[q::5]
        pres = np.array([T.find_nearest((x[0], x[1], x[2] + 0.12), 0.42)[0] is not None for x in X])
        loin = ~pres
        loin[loin] = herbe(X[loin])
        arbres.pose(X[loin], n[i][loin], arbres.touffes(20 + q, 0.42, 80, 9, 0.85), vert, g)
        # au pied des murs : des touffes plus petites et plus serrées, un carré entier passerait au travers
        N = np.repeat(n[i][pres], 4, 0)
        Y = np.repeat(X[pres], 4, 0)
        e = g.uniform(-0.2, 0.2, (len(Y), 2))
        Y[:, :2] += e
        Y[:, 2] -= (e * N[:, :2]).sum(1) / np.maximum(N[:, 2], 0.3)
        ok = ecarte(T, Y, N, 0.17)
        for r in ROOMS:  # celles que le hasard a jetées de l'autre côté d'une paroi
            if not r[6]:
                ok &= (Y[:, 0] < r[2] - 0.05) | (Y[:, 0] > r[4] + 0.05) | (Y[:, 1] < r[3] - 0.05) | (Y[:, 1] > r[5] + 0.05)
        ok[ok] = herbe(Y[ok])
        arbres.pose(Y[ok], N[ok], arbres.touffes(20 + q, 0.42, 80, 9, 0.85), vert, g, 0.42)
    print("herbe et arbres posés :", len(P), "faces d'herbe,", round(float(a.sum())), "m²", flush=True)


def poils(m: str, x0: float, y0: float, x1: float, y1: float, z: float, long_: float = 0.017, larg: float = 0.00075) -> None:
    """laine d'un tapis : 55 000 brins au m², couleur prise dans la texture du tapis, penchés par touffes ; tapis-brosse : fibres de coco courtes et droites"""
    brosse = m == "coco"
    if brosse:
        long_, larg = 0.009, 0.00045
    n = int((x1 - x0) * (y1 - y0) * (190000 if brosse else 55000))
    g = np.random.default_rng(round(x0 * 100 + y0 * 1000))
    X, Y = g.uniform(x0 + 0.004, x1 - 0.004, n), g.uniform(y0 + 0.004, y1 - 0.004, n)
    img = next((k.image for k in bpy.data.materials[m].node_tree.nodes if k.type == "TEX_IMAGE" and k.image.colorspace_settings.name != "Non-Color" and k.image.name != "lumiere"), None)  # « lumiere » : la carte du raccourci, pas une couleur
    col = np.ones((n, 3)) * g.uniform(0.55, 1.5, (n, 1))
    if img is not None:
        a = np.empty(img.size[0] * img.size[1] * 4, "f4")
        img.pixels.foreach_get(a)
        a, s = a.reshape(img.size[1], img.size[0], 4), MAT[m]["scale"]
        col = s2l(a[((Y / s % 1) * img.size[1]).astype(int) % img.size[1], ((X / s % 1) * img.size[0]).astype(int) % img.size[0], :3])
        if MAT[m].get("tint"):
            col = np.repeat(col.mean(1, keepdims=True) / max(1e-4, float(s2l(a[::7, ::7, :3]).mean())), 3, 1)
    col = col * np.array(MAT[m]["col"][:3])
    if m == "berbere":  # motif net : fond écru, losanges bruns
        lum = col.mean(1, keepdims=True)
        col = np.where(lum > np.median(lum) * 0.55, np.array([[0.62, 0.55, 0.455]]), np.array([[0.055, 0.034, 0.022]]))
    col = col * g.uniform(0.82, 1.12, (n, 1))
    ph = np.sin(X * 61 + 3 * np.sin(Y * 37)) * 1.3 + np.cos(Y * 53 + 2 * np.sin(X * 29)) * 1.3 + g.normal(0, 0.8, n)
    pen, L = np.stack([np.cos(ph), np.sin(ph)], 1) * g.uniform(0.25, 0.95, (n, 1)) * long_ * (0.35 if brosse else 0.8), long_ * g.uniform(0.75, 1.15, n)
    P = np.empty((n, 4, 3), "f4")
    for i in range(4):
        t = i / 3
        P[:, i] = np.c_[X + pen[:, 0] * t**1.6 + g.normal(0, 0.0007, n) * i, Y + pen[:, 1] * t**1.6 + g.normal(0, 0.0007, n) * i, z + L * (t - 0.28 * t * t)]
    hc = bpy.data.hair_curves.new("poils")
    hc.add_curves([4] * n)
    hc.position_data.foreach_set("vector", P.ravel())
    r = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT")
    r.data.foreach_set("value", np.tile(np.array([1, 0.95, 0.8, 0.35], "f4") * larg, n))
    hc.attributes.new("teinte", "FLOAT_COLOR", "CURVE").data.foreach_set("color", np.c_[col, np.ones(n)].astype("f4").ravel())

    def laine(nt: object):
        c, d, t, mx = (nt.nodes.new(k) for k in ("ShaderNodeAttribute", "ShaderNodeBsdfDiffuse", "ShaderNodeBsdfTranslucent", "ShaderNodeMixShader"))
        c.attribute_name, mx.inputs[0].default_value = "teinte", 0.3
        for u, v in ((c.outputs["Color"], d.inputs[0]), (c.outputs["Color"], t.inputs[0]), (d.outputs[0], mx.inputs[1]), (t.outputs[0], mx.inputs[2])):
            nt.links.new(u, v)
        return mx.outputs[0]

    hc.materials.append(bpy.data.materials.get("laine") or _matiere("laine", laine))
    sc.collection.objects.link(bpy.data.objects.new("poils", hc))


def altitude(x: float, y: float, z: float) -> float:
    """sol sous le point de vue (même règle que l'application)"""
    h = -9.0
    for f in floors:
        if f[0] <= x <= f[2] and f[1] <= y <= f[3]:
            q = f[4]
            if len(f) > 5:
                s = f[6] if len(f) > 6 else "x-"
                t = {"x-": (f[2] - x) / (f[2] - f[0]), "x+": (x - f[0]) / (f[2] - f[0]), "y+": (y - f[1]) / (f[3] - f[1]), "y-": (f[3] - y) / (f[3] - f[1])}[s]
                q += (f[5] - f[4]) * min(1, max(0, t))
            if h < q <= z + 0.45:
                h = q
    return h


def reglages(vue: str) -> tuple:
    """nom, position, visée et réglages d'un point de vue"""
    v = VIEWS[vue[0]][int(vue[1:])]
    return v[0], v[1], v[2], v[3]


def dehors_(vue: str) -> bool:
    return vue[0] == "X"


def filtre(k: float) -> None:
    """assombrit ce que l'on voit à travers les vitres et les portes ouvertes"""
    for m, c in (("vitre-claire", (0.96, 0.975, 0.965)), ("baie-ouverte", (1, 1, 1))):
        bpy.data.materials[m].node_tree.nodes["filtre"].inputs[0].default_value = (*(v * k for v in c), 1)
    n, k = bpy.data.materials["vitre-givree-soleil"].node_tree.nodes, min(1.0, 0.45 * k) if k < 1 else 1.0
    n["givre-a"].inputs[0].default_value, n["givre-b"].inputs[0].default_value = (0.92 * k, 0.95 * k, 0.95 * k, 1), (0.85 * k, 0.89 * k, 0.89 * k, 1)


def appareil(p: tuple, q: tuple, c_: dict, z: str, dehors: bool) -> object:
    """appareil de niveau, posé au-dessus du sol, tourné vers q"""
    sol = altitude(p[0], p[1], ZH[z] + p[2] + 0.1)
    sol = sol if sol > -5 else ZH[z] + p[2]
    oeil = min(c_["oeil"], ridge - sl * abs(p[0] - 5) - 0.13 - sol) if z == "C" else c_["oeil"]
    c = bpy.data.cameras.new("photo")
    o = bpy.data.objects.new("photo", c)
    sc.collection.objects.link(o)
    sc.camera = o
    c.sensor_fit, c.sensor_height, c.lens, c.clip_start, c.clip_end = "VERTICAL", 24, 12 / math.tan(math.radians(c_["champ"] / 2)), 0.03, 60000
    d = V((q[0] - p[0], q[1] - p[1], 0))
    o.location, o.rotation_euler, c.shift_y = (p[0], p[1], sol + max(0.8, oeil)), d.to_track_quat("-Z", "Y").to_euler(), -c_["bas"]
    c.dof.use_dof, c.dof.aperture_fstop, c.dof.focus_distance = True, c_.get("ouverture", 11 if dehors else 6.3), c_.get("point", d.length)
    return o


def calcule(w: int, h: int, spp: int, debruite: bool = True) -> np.ndarray:
    """image linéaire vue de l'appareil en place"""
    r = sc.render
    r.use_persistent_data, r.film_transparent, r.resolution_x, r.resolution_y, r.resolution_percentage, r.threads_mode, r.threads = True, False, w, h, 100, "FIXED", ARGS.fils
    C.samples, C.use_adaptive_sampling, C.adaptive_threshold = spp, debruite, 0.015 if spp > 40 else 0.04
    C.use_denoising, C.denoising_input_passes, C.denoising_prefilter = debruite, "RGB_ALBEDO_NORMAL", "ACCURATE"
    C.max_bounces, C.diffuse_bounces, C.glossy_bounces, C.transparent_max_bounces, C.transmission_bounces, C.sample_clamp_indirect = 12, 7, 4, 24, 4, 8
    r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.color_depth = "OPEN_EXR", "RGBA", "32"
    f = r.filepath = O + f"photo-{os.getpid()}.exr"
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(f, check_existing=False)
    a = np.empty(w * h * 4, "f4")
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    os.remove(f)
    return a.reshape(h, w, 4)[::-1, :, :3]


def mesure(dehors: bool, w: int = 240, h: int = 136, spp: int = 12, tours: int = 2) -> tuple:
    """exposition et balance de l'appareil en place, par une petite image d'essai ; le filtre des vitres en dépend, d'où deux tours"""
    k, wb = 0.3 if dehors else 3.2, (1, 1, 1)
    a = sc.camera.rotation_euler.z * 6 / math.pi  # même repère que l'application : 0 au nord, en tournant vers l'ouest
    i, f = math.floor(a), a - math.floor(a)
    clarte = DEHORS[i % 12] * (1 - f) + DEHORS[(i + 1) % 12] * f
    for _ in range(1 if dehors else tours):
        filtre(1.0 if dehors else min(1.0, clarte / 2**k))
        k, wb = exposition(calcule(w, h, spp), MOYENNE[dehors])  # débruitée : le grain tromperait la mesure d'un tiers de diaphragme
    filtre(1.0 if dehors else min(1.0, clarte / 2**k))
    return k, wb


def prend(vue: str, w: int, h: int, spp: int) -> tuple:
    """image linéaire d'un point de vue, et son exposition"""
    _, p, q, c_ = reglages(vue)
    dehors = dehors_(vue)
    o = appareil(p, q, c_, vue[0], dehors)
    k, wb = mesure(dehors)
    a = calcule(w, h, spp)
    bpy.data.objects.remove(o)
    return a, k, wb


def debout(L: list, z: str, h0: float) -> tuple:
    """endroit libre le plus proche du milieu d'une pièce : au sol, à 30 cm au moins des murs et de ce qui arrive à la taille"""
    r, choix = max(L, key=lambda r: (r[4] - r[2]) * (r[5] - r[3])), []
    cx, cy = (r[2] + r[4]) / 2, (r[3] + r[5]) / 2
    S = [b for b in solids if len(b) == 6]
    for q in L:
        mx, my = min(0.3, (q[4] - q[2]) * 0.45), min(0.3, (q[5] - q[3]) * 0.45)
        for x in np.linspace(q[2] + mx, q[4] - mx, 21):
            for y in np.linspace(q[3] + my, q[5] - my, 21):
                h = altitude(x, y, ZH[z] + h0 + 0.1)
                if h > -5 and not any(b[0] - 0.28 < x < b[2] + 0.28 and b[1] - 0.28 < y < b[3] + 0.28 and b[4] < h + 1.7 and b[5] > h + 0.8 for b in S):
                    choix.append((math.hypot(x - cx, y - cy), float(x), float(y)))
    return min(choix)[1:] if choix else (cx, cy)


def tour_d_horizon(x: float, y: float, z: str, h0: float, dehors: bool) -> tuple:
    """image linéaire, sur 360 degrés, de ce que voit une personne debout à cet endroit : la pièce sans ses fenêtres, puis ce que les fenêtres y ajoutent"""
    o = appareil((x, y, h0), (x, y + 3, h0), dict(oeil=1.62, champ=70, bas=0), z, dehors)  # dehors, l'altitude haute du lieu fait trouver le bon sol
    c = o.data
    c.type, c.dof.use_dof = "PANO", False
    p = c if hasattr(c, "panorama_type") else c.cycles
    p.panorama_type = "EQUIRECTANGULAR"
    p.latitude_min, p.latitude_max, p.longitude_min, p.longitude_max = -math.pi / 5, math.pi / 5, -math.pi, math.pi
    filtre(1.0 if dehors else 0.0)
    a = calcule(720, 144, 12)
    b = np.zeros_like(a)
    if not dehors:
        filtre(0.999)  # les vitres laissent voir le dehors en proportion de ce réglage
        b = np.maximum(calcule(720, 144, 12) - a, 0)
    bpy.data.objects.remove(o)
    return a, b


def directions(a: np.ndarray, b: np.ndarray, dehors: bool) -> list:
    """réglages de l'appareil dans douze directions, au nord puis en tournant vers l'ouest, d'après un tour d'horizon ; chacune y est découpée comme par
    l'appareil (champ de 70 degrés, 16/9)"""
    import cv2

    U, V_ = np.meshgrid((np.arange(160) + 0.5) / 80 - 1, 1 - (np.arange(90) + 0.5) / 45)
    f = math.tan(math.radians(35))
    droite, haut = np.arctan(U * f * 16 / 9), np.arctan2(V_ * f, np.hypot(1, U * f * 16 / 9))
    T, k, wb = [], 3.2, (1, 1, 1)
    for q in range(12):
        u = (((droite / (2 * math.pi) - q / 12 + 0.5) % 1) * a.shape[1] - 0.5).astype("f4")
        v = ((0.5 - haut / (2 * math.pi / 5)) * a.shape[0] - 0.5).astype("f4")
        A, B = (cv2.remap(np.concatenate([m, m[:, :1]], 1), u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for m in (a, b))
        for _ in range(1 if dehors else 6):
            k, wb = exposition(A + B * min(1.0, DEHORS[q] / 2**k), MOYENNE[dehors])
        T.append([round(k, 2), *(round(v, 3) for v in wb)])
    return T


def pieces() -> None:
    """réglages de l'appareil au milieu de chaque pièce, à hauteur d'homme, dans douze directions : l'application passe de l'un à l'autre en marchant"""
    rects = {}
    for r, i in zip(ROOMS, ROOM_IDS):
        rects.setdefault(i, []).append(r)
    t0 = time.time()
    for i, L in rects.items():
        r = max(L, key=lambda r: (r[4] - r[2]) * (r[5] - r[3]))
        z, dehors = r[0], bool(len(r) > 6 and r[6])
        x, y = debout(L, z, r[8] if dehors else 0)
        T = directions(*tour_d_horizon(x, y, z, r[8] if dehors else 0, dehors), dehors)
        note("pieces", i, T)
        print("PIECE", i, (round(x, 2), round(y, 2)), [t[0] for t in T], round(time.time() - t0), "s", flush=True)


def exposition(a: np.ndarray, cible: float) -> tuple:
    """ce que ferait l'automatisme d'un appareil : clarté moyenne visée, dominante de couleur corrigée à moitié"""
    a = np.minimum(a.astype("f4"), 50)
    pas = max(1, a.shape[1] // 240)
    if pas > 1:
        h, w = a.shape[0] // pas * pas, a.shape[1] // pas * pas
        a = a[:h, :w].reshape(h // pas, pas, w // pas, pas, 3).mean((1, 3))
    g = np.maximum(np.median(a.reshape(-1, 3), 0), 1e-6)
    wb = tuple(float(v) for v in np.clip((g[1] / g) ** 0.55, 0.75, 1.35))
    bas, haut = -3.0, 7.0
    for _ in range(12):
        k = (bas + haut) / 2
        bas, haut = (k, haut) if float(courbe(a * np.array(wb, "f4") * 2**k).mean()) < cible else (bas, k)
    return k, wb


def courbe(a: np.ndarray) -> np.ndarray:
    """AgX de three.js, contraste et saturation de l'application ; entrée linéaire exposée, sortie prête à afficher"""
    M = lambda m, v: v @ np.array(m, "f4").T
    vers2020 = [[0.6274, 0.3293, 0.0433], [0.0691, 0.9195, 0.0113], [0.0164, 0.0880, 0.8956]]
    de2020 = [[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]]
    entre = np.array([[0.856627153315983, 0.137318972929847, 0.11189821299995], [0.0951212405381588, 0.761241990602591, 0.0767994186031903], [0.0482516061458583, 0.101439036467562, 0.811302368396859]]).T
    sort = np.array([[1.1271005818144368, -0.1413297634984383, -0.14132976349843826], [-0.11060664309660323, 1.157823702216272, -0.11060664309660294], [-0.016493938717834573, -0.016493938717834257, 1.2519364065950405]]).T
    c = np.clip((np.log2(np.maximum(M(entre, M(vers2020, a)), 1e-10)) + 12.47393) / (4.026069 + 12.47393), 0, 1)
    x2 = c * c
    x4 = x2 * x2
    c = np.maximum(15.5 * x4 * x2 - 40.14 * x4 * c + 31.96 * x4 - 6.868 * x2 * c + 0.4298 * x2 + 0.1191 * c - 0.00232, 0) ** CONTRASTE
    l = (c @ np.array([0.2126, 0.7152, 0.0722], "f4"))[..., None]
    c = np.clip(M(de2020, np.maximum(M(sort, l + (c - l) * SATURATION), 0) ** 2.2), 0, 1)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


def developpe(a: np.ndarray, k: float, wb: tuple) -> np.ndarray:
    """exposition, halo des fenêtres, courbe, netteté, grain léger ; entrée linéaire.
    Pas de vignettage : l'application assombrit déjà les bords, de l'image comme de la vue 3D (#objectif)"""
    import cv2

    a = np.maximum(a.astype("f4"), 0) * np.array(wb, "f4") * 2**k
    H, W = a.shape[:2]
    haut = np.minimum(np.maximum(a - 1.6, 0), 6)
    s = courbe(a + sum(cv2.GaussianBlur(haut, (0, 0), W * e) * q for e, q in ((0.004, 0.10), (0.014, 0.05), (0.045, 0.030))))
    s = s + (s - cv2.GaussianBlur(s, (0, 0), W / 1600)) * NETTETE
    g = cv2.GaussianBlur(np.random.default_rng(5).normal(0, 1, (H, W)).astype("f4"), (0, 0), 0.7)
    return (s + (g / g.std() * 0.0065 * (1.1 - s.mean(2)))[..., None]).clip(0, 1)


def note(cle: str, nom: str, valeur: list) -> None:
    """ajoute un réglage à expositions.json ; plusieurs calculs peuvent s'y succéder"""
    J = json.load(open(EXPOSITIONS, encoding="utf-8")) if os.path.exists(EXPOSITIONS) else {}
    J.setdefault(cle, {})[nom] = valeur
    J[cle] = dict(sorted(J[cle].items()))
    with open(EXPOSITIONS + ".neuf", "w", encoding="utf-8") as f:
        f.write("{\n" + ",\n".join(f'"{c}": {{\n' + ",\n".join(f'  "{a}": {json.dumps(b)}' for a, b in q.items()) + "\n}" for c, q in sorted(J.items())) + "\n}\n")
    os.replace(EXPOSITIONS + ".neuf", EXPOSITIONS)


def enregistre(f: str) -> None:
    """scène complète, matières et vitrages compris, dans un .blend et sa fiche .json"""
    neige(False)
    from raccourci import moyennes

    moy = moyennes(ORIGINE)
    fiche = {k: dict(scale=v["scale"], col=[c * v["gain"] for c in v["col"][:3]], tint=v["tint"], moy=moy[k]) for k, v in ORIGINE.items()}
    for k, v in fiche.items():
        if k in MAT:
            MAT[k]["moy"] = v["moy"]
    habille(ORIGINE)
    nature()
    vitrages()
    baies([q["r"] for q in solids if isinstance(q, dict) and dyns[q["door"]]["open"]])
    lointain()
    json.dump(dict(VIEWS=VIEWS, ZH=ZH, ridge=ridge, sl=sl, floors=[list(q) for q in floors], solids=[list(q) for q in solids if len(q) == 6], TAPIS=TAPIS, MAT=fiche, ROOMS=[list(r) for r in ROOMS], ROOM_IDS=ROOM_IDS), open(f.replace(".blend", ".json"), "w", encoding="utf-8"), ensure_ascii=False, default=float)
    bpy.ops.file.make_paths_absolute()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(f), compress=False)
    print("SCENE", f, os.path.getsize(f) >> 20, "Mo", flush=True)


def enregistrement(img: np.ndarray, f: str) -> int:
    Image.fromarray((img * 255 + 0.5).astype("uint8")).save(f, quality=92, **({} if f.endswith(".jpg") else dict(method=6)))
    return os.path.getsize(f) // 1024


if __name__ == "__main__":
    L_, H_ = (int(v) for v in ARGS.taille.split("x"))
    lineaire = O + ("essais/" if ARGS.essai else "photos/")
    dossier = ARGS.sortie or RACINE + "/core/lighting/photos/"
    os.makedirs(lineaire, exist_ok=True)
    os.makedirs(dossier, exist_ok=True)
    if not ARGS.redeveloppe:
        if not ARGS.scene:
            enregistre(ARGS.enregistre or O + "maison.blend")
        elif os.path.exists(O + "pano_ete.npy") and os.path.getmtime(O + "pano_ete.npy") > os.path.getmtime(ARGS.scene):
            lointain()  # paysage recalculé depuis l'enregistrement de la scène
        if not ARGS.complet:
            from raccourci import raccourci

            raccourci({k_: v_.get("moy") for k_, v_ in MAT.items()})
        sans_coupes()
        if ARGS.expositions:
            rebonds_simples()
            pieces()
        if ARGS.vues:
            for m_ in bpy.data.materials if ARGS.essai else ():  # sans arêtes adoucies : la normale de la face à leur place, le relief s'y ajoute
                for n_ in [n for n in m_.node_tree.nodes if n.type == "BEVEL"] if m_.use_nodes else ():
                    g_ = m_.node_tree.nodes.new("ShaderNodeNewGeometry")
                    for e_ in [l.to_socket for l in n_.outputs[0].links]:
                        m_.node_tree.links.new(g_.outputs["Normal"], e_)
                    m_.node_tree.nodes.remove(n_)
            rebonds_simples()
            for t_ in TAPIS if not ARGS.essai else ():
                if any(v[0] == t_[0] for v in ARGS.vues):
                    poils(*t_[1:])
    for v_ in ARGS.vues:
        t0 = time.time()
        if not ARGS.redeveloppe:
            a_, k_, wb_ = prend(v_, L_, H_, ARGS.spp)
            np.savez(lineaire + v_ + ".npz", a=a_.astype("f2"), k=k_, wb=wb_)
        q_ = np.load(lineaire + v_ + ".npz")
        k_, wb_ = float(q_["k"]) + ARGS.ev + reglages(v_)[3].get("ev", 0), tuple(float(x) for x in q_["wb"])
        img_ = developpe(q_["a"], k_, wb_)
        n_ = enregistrement(img_, dossier + v_ + (".jpg" if ARGS.essai else ".webp"))
        if not ARGS.essai:
            note("vues", v_, [round(k_, 3), *(round(x, 3) for x in wb_)])
        print("PHOTO", v_, reglages(v_)[0], round(time.time() - t0), "s", n_, "Ko, exposition", round(k_, 2), "balance", [round(x, 2) for x in wb_], "moyenne", round(float(img_.mean()), 3), flush=True)
