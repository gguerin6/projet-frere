"""Raccourci de calcul : au-delà du premier rebond, une surface mate n'est plus calculée, elle émet sa couleur fois la lumière que l'application
connaît déjà (bake.py puis lumiere.py : .cache/bk/T*.npy et T*.npz). Même éclairage qu'avec tous les rebonds, bien plus vite et avec moins de grain.
Les reflets flous font de même ; les miroirs restent calculés en entier. Sert aux images (photos.py) et à la passe fine de la lumière (--affine)."""
import os
import time

import bpy
import numpy as np
from PIL import Image

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
CARTES = RACINE + ("/.cache/bk-soir/" if os.environ.get("MAISON_SOIR") == "1" else "/.cache/bk/")
ETAGES, COTE = "GABCX", 2048  # cartes placées côte à côte, puis 16 colonnes noires pour les formes denses, éclairées par sommet
LARGEUR = COTE * len(ETAGES) + 16


def connues() -> str:
    """étages dont la lumière totale est disponible"""
    return "".join(z for z in ETAGES if all(os.path.exists(f"{CARTES}T{z}.{e}") for e in ("npy", "npz")))


def couleur_moyenne(M: dict) -> list:
    """couleur linéaire moyenne d'une matière du modèle, image comprise"""
    from matieres import sources

    c, f = [v * M["gain"] for v in M["col"][:3]], sources(M)["couleur"]
    if not f or M["tint"]:
        return c
    m = np.asarray(Image.open(f).convert("RGB").resize((128, 128)), "f4") / 255
    m = np.where(m <= 0.04045, m / 12.92, ((m + 0.055) / 1.055) ** 2.4).mean((0, 1))
    return [float(a * b) for a, b in zip(c, m)]


def moyennes(MAT: dict) -> dict:
    """{matière : couleur moyenne}, None pour ce qui doit toujours être calculé : lampes, vitres, feuillages, bouchons de coupe"""
    return {k: None if v["emit"] or v["kind"] or k == "cap" else couleur_moyenne(v) for k, v in MAT.items()}


def vers_atlas(z: str, u1: np.ndarray) -> np.ndarray:
    """coordonnées dans l'atlas d'un point de la carte de lumière d'un étage"""
    return u1 * (COTE / LARGEUR, 1) + (ETAGES.index(z) * COTE / LARGEUR, 0)


def actif(oui: bool) -> None:
    """coupe ou remet le raccourci, sans effet s'il n'est pas en place"""
    if "raccourci" in bpy.data.node_groups:
        bpy.data.node_groups["raccourci"].nodes["actif"].outputs[0].default_value = float(oui)


def _groupe() -> object:
    """part du raccourci dans ce que voit un rayon : « Flou » pour un reflet dans une surface satinée, pas dans un miroir ; « Mat » après un rebond diffus"""
    g = bpy.data.node_groups.new("raccourci", "ShaderNodeTree")
    K, n = g.links.new, lambda t, **k: _regle(g.nodes.new("ShaderNode" + t), k)
    ray, v = n("LightPath"), n("Value")
    v.name, v.outputs[0].default_value = "actif", 1.0
    sortie = g.nodes.new("NodeGroupOutput")
    for i, (nom, a, b, op) in enumerate((("Flou", "Is Glossy Ray", "Is Singular Ray", "SUBTRACT"), ("Mat", "Diffuse Depth", 0.5, "GREATER_THAN"))):
        g.interface.new_socket(nom, in_out="OUTPUT", socket_type="NodeSocketFloat")
        f, m = n("Math", operation=op, use_clamp=True), n("Math", operation="MULTIPLY")
        K(ray.outputs[a], f.inputs[0])
        if isinstance(b, str):
            K(ray.outputs[b], f.inputs[1])
        else:
            f.inputs[1].default_value = b
        K(f.outputs[0], m.inputs[0]), K(v.outputs[0], m.inputs[1]), K(m.outputs[0], sortie.inputs[i])
    return g


def _regle(n: object, props: dict) -> object:
    for a, b in props.items():
        setattr(n, a, b)
    return n


def raccourci(moy: dict) -> bool:
    """met le raccourci en place dans la scène ouverte ; moy : couleur moyenne de chaque matière (moyennes)"""
    from scipy.spatial import cKDTree
    from sortie import lire_geometrie

    t0, la = time.time(), connues()
    if not la:
        print("lumière totale absente : calcul avec tous les rebonds", flush=True)
        return False
    if len(la) < len(ETAGES):
        print("ATTENTION, lumière supposée pour", "".join(z for z in ETAGES if z not in la), ": essai seulement", flush=True)
    G = lire_geometrie()
    px = np.zeros((COTE, LARGEUR, 4), "f4")
    px[..., 3] = 1
    for i, z in enumerate(ETAGES):
        c = np.load(f"{CARTES}T{z}.npy").astype("f4") if z in la else np.full((COTE, COTE, 3), 1.2 if z == "X" else 0.3, "f4")
        assert c.shape[0] == COTE, f"carte {z} : {c.shape}"
        px[:, i * COTE : (i + 1) * COTE, :3] = np.clip(np.nan_to_num(c), 0, 60)
    I = bpy.data.images.new("lumiere", LARGEUR, COTE, float_buffer=True)
    I.colorspace_settings.name = "Linear Rec.709"
    I.pixels.foreach_set(px.ravel())
    I.update()
    T = {k: v for z in la for k, v in np.load(f"{CARTES}T{z}.npz").items()}
    for o in [o for o in bpy.data.objects if o.type == "MESH" and o.name[:2] in ("A_", "D_") and not o.hide_render]:
        me, k = o.data, o.name[0] + o.name[2:]
        u = np.empty(len(me.loops) * 2, "f4")
        if k[0] == "A":
            if k[1] not in ETAGES:
                continue
            me.uv_layers["u1"].data.foreach_get("uv", u)
            u, g = u.reshape(-1, 2), G["obj"][k]
            co, vi, e = np.empty(len(me.vertices) * 3, "f4"), np.empty(len(me.loops), "i4"), np.random.default_rng(1).integers(0, len(u), 3000)
            me.vertices.foreach_get("co", co)
            me.loops.foreach_get("vertex_index", vi)
            ecart = cKDTree(np.c_[g["P"], g["u1"] * 20]).query(np.c_[co.reshape(-1, 3)[vi[e]], u[e] * 20])[0]
            assert np.mean(ecart < 0.004) > 0.995, f"{o.name} : cartes de lumière rangées autrement que dans core/geometry, relancer geometrie.py"
            u = vers_atlas(k[1], u)
        elif k in T:
            g, n = G["obj"][k], len(me.vertices)
            assert len(T[k]) == len(g["P"]), f"{o.name} : lumière d'une autre géométrie, relancer bake.py puis lumiere.py"
            co, no = np.empty(n * 3, "f4"), np.empty(n * 3, "f4")
            me.vertices.foreach_get("co", co)
            me.vertex_normals.foreach_get("vector", no)
            co, no = co.reshape(-1, 3), no.reshape(-1, 3)
            _, ix = np.unique(np.round(np.c_[g["P"], g["N"] * 0.5], 3), axis=0, return_index=True)
            d, j = cKDTree(np.c_[g["P"][ix], g["N"][ix] * 0.03]).query(np.c_[co, no * 0.03], k=4, workers=-1)  # même endroit, même orientation
            w = 1 / (d + 0.002) ** 2
            v = (T[k][ix].astype("f4")[j] * w[..., None]).sum(1) / w.sum(1)[:, None]
            me.attributes.new("Lt", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.clip(v, 0, 60).astype("f4").ravel())
            u = np.full((len(me.loops), 2), ((LARGEUR - 8) / LARGEUR, 0.5), "f4")
        else:
            print("sans lumière connue :", o.name)
            continue
        me.uv_layers.new(name="u2", do_init=False).data.foreach_set("uv", u.astype("f4").ravel())
    part = _groupe()
    for m in bpy.data.materials:
        if not moy.get(m.name):
            continue
        nt = m.node_tree
        sortie = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        plein = sortie.inputs[0].links[0].from_socket
        p = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        ray, carte, uv, att, somme = nt.nodes.new("ShaderNodeGroup"), nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeUVMap"), nt.nodes.new("ShaderNodeAttribute"), nt.nodes.new("ShaderNodeVectorMath")
        ray.node_tree, carte.image, carte.extension, uv.uv_map, att.attribute_name = part, I, "EXTEND", "u2", "Lt"
        K = nt.links.new
        K(uv.outputs[0], carte.inputs[0]), K(carte.outputs[0], somme.inputs[0]), K(att.outputs["Vector"], somme.inputs[1])
        for quand, couleur in (("Flou", p.inputs["Base Color"] if p else None), ("Mat", None)):
            e, x, c = (nt.nodes.new("ShaderNode" + t) for t in ("Emission", "MixShader", "VectorMath"))
            c.operation = "MULTIPLY"
            K(somme.outputs[0], c.inputs[0])
            if couleur is not None and couleur.links:
                K(couleur.links[0].from_socket, c.inputs[1])
            else:
                c.inputs[1].default_value = moy[m.name]
            K(c.outputs[0], e.inputs[0]), K(ray.outputs[quand], x.inputs[0]), K(plein, x.inputs[1]), K(e.outputs[0], x.inputs[2])
            plein = x.outputs[0]
        K(plein, sortie.inputs[0])
        m.cycles.emission_sampling = "NONE"
    print("raccourci de lumière en place", round(time.time() - t0), "s", flush=True)
    return True
