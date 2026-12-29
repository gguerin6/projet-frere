"""Vues à 360 degrés d'hiver : ce que la neige change à la scène de jour déjà enregistrée (photos.py --enregistre), sans rien reconstruire.

Même soleil qu'en été, 33 degrés au-dessus de l'horizon : celui de la mi-février à midi, à Beuil. La neige est la zone N du modèle (exterieur.py, environs.py) : cour, escaliers,
passages et routes sont déneigés, comme le veut un hiver habité. Appelé par met_l_hiver() dans photos.py ; aucune lumière à précalculer : la neige n'a pas de raccourci, chaque
rebond y est suivi, et c'est elle qui éclaire les façades par le bas."""
import bpy
import numpy as np

MOUILLES = {**dict.fromkeys(("asphalte", "enrobe_cour", "enrobe_reprise", "trait_blanc", "granit", "trottoir"), (0.60, 0.74)), **dict.fromkeys(("gravier", "accotement", "herbe", "terre"), (0.42, 0.56))}  # sols
# déneigés, et part de neige tassée qui y reste : quelques plaques sur l'enrobé, plus de la moitié sur la terre et l'herbe
FANES = {"herbe": (1.10, 0.80, 0.55), "terre": (0.80, 0.78, 0.76)}  # herbe d'hiver, terre humide


def _outils(m) -> tuple:
    nt = m.node_tree
    n = lambda t, **k: _regle(nt.nodes.new("ShaderNode" + t), k)
    return nt, n, nt.links.new


def _regle(n, k: dict):
    for a, b in k.items():
        if a in ("operation", "use_clamp", "data_type", "blend_type", "feature", "clamp"):
            setattr(n, a, b)
        else:
            n.inputs[a.replace("_", " ")].default_value = b
    return n


def _bruit(n, K, ici, echelle: float, detail: float = 3.0, a: float = 0.35, b: float = 0.65, bas: float = 0.0, haut: float = 1.0):
    """bruit de l'échelle donnée (par mètre), ramené de [a, b] vers [bas, haut]"""
    t, r = n("TexNoise", Scale=echelle, Detail=detail), n("MapRange", From_Min=a, From_Max=b, To_Min=bas, To_Max=haut)
    K(ici, t.inputs["Vector"]), K(t.outputs[0], r.inputs["Value"])
    return r.outputs[0]


SOLS = ("herbe", "terre", "asphalte", "enrobe_cour", "enrobe_reprise", "trait_blanc", "gravier", "accotement", "granit", "trottoir")
CHAMPS = ((-16.0, -18.0, 30.0, -3.96), (16.95, -3.96, 26.0, -1.2), (-16.0, 11.9, 30.0, 19.4), (10.15, 0.2, 15.2, 9.75), (6.05, 7.2, 9.08, 11.55))  # sols vus de près : route des Launes, cour d'à côté, route
# du Camp, terrasse, plateforme (x0, y0, x1, y1) ; aucun à-pic dedans
PAS = 0.07  # m


def _arbre(P: np.ndarray, T: np.ndarray):
    from mathutils.bvhtree import BVHTree

    return BVHTree.FromPolygons(P.tolist(), T.tolist(), all_triangles=True)


def _altitudes(A, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """première surface rencontrée en descendant, nan s'il n'y en a pas"""
    v = (0.0, 0.0, -1.0)
    return np.array([(q.z if q is not None else np.nan) for q in (A.ray_cast((a, b, 60.0), v)[0] for a, b in zip(x.ravel().tolist(), y.ravel().tolist()))], "f4").reshape(x.shape)


def tasse(e0: np.ndarray, bord: np.ndarray, r) -> np.ndarray:
    """épaisseur d'une neige ronde et tassée, d'après celle du modèle : même emprise aux angles adoucis, congère au bord de ce qui est déneigé, mottes laissées par la lame.
    bord : distance au bord du champ, où l'on retrouve l'épaisseur du modèle"""
    import cv2

    flou = lambda a, s: cv2.GaussianBlur(a.astype("f4"), (0, 0), s / PAS)

    def champ(maille: float) -> np.ndarray:
        b = flou(r.standard_normal(e0.shape), maille / 2.5)
        return (b - b.mean()) / b.std()

    m0 = e0 > 0.015
    m = flou(m0, 0.20) > 0.5
    loin = lambda q: cv2.distanceTransform(q.astype("u1"), cv2.DIST_L2, cv2.DIST_MASK_PRECISE) - 0.5
    d = flou(np.where(m, loin(m), -loin(~m)) * PAS, 0.16)  # négative dehors, puis lissée : le pied de la congère file droit entre les points, sans marches d'escalier
    d = np.maximum(d + 0.07 * champ(0.55), 0)
    fond = np.clip(flou(e0 * m0, 0.9) / np.maximum(flou(m0, 0.9), 1e-3), 0.05, 0.47) + 0.035 * champ(1.6) + 0.014 * champ(0.45)
    butte = np.clip(0.26 + 0.10 * champ(0.9) + 0.05 * champ(0.35), 0.04, 0.55) * np.exp(-(((d - 0.65) / 0.42) ** 2))
    e = (fond + butte) * (1 - np.exp(-((d / 0.21) ** 1.35))) + 0.020 * champ(0.17) * np.exp(-(((d - 0.45) / 0.55) ** 2)) * np.minimum(1, d / 0.15)
    t = np.clip(bord / 0.7, 0, 1)
    return e0 + (np.maximum(e, 0) - e0) * t * t * (3 - 2 * t)


def neige_du_modele() -> None:
    """montre la zone N de core/geometry, à la place de celle de la scène, peut-être plus ancienne. Les mailles du modèle, d'un mètre près des routes, feraient des facettes à deux
    pas de l'œil : dans les champs vus de près, la couche est refaite point par point, tous les 7 cm ; les toits et le lointain restent ceux du modèle"""
    import cv2
    import shapely
    from sortie import lire_geometrie

    G = lire_geometrie()
    O, noms = G["obj"], np.array(G["noms"], object)
    faces = lambda k, mats: O[k]["T"][np.isin(np.array(O[k]["mats"], object)[O[k]["mi"][O[k]["tp"]]], mats)]
    P, T, n = [], [], 0
    for k, mats in (("AX", SOLS), ("DX", SOLS[:8])):  # la dalle « granit » de DX est une terrasse de toit
        P.append(np.asarray(O[k]["P"], float)), T.append(faces(k, mats) + n)
        n += len(P[-1])
    sol = _arbre(np.concatenate(P), np.concatenate(T))
    a, b = O["AN"], O["DN"]
    P = np.concatenate([a["P"], b["P"]]).astype(float)
    basse = np.isin(noms[a["ob"][a["tp"]]], ("ext-neige-sol", "ext-neige-terrain"))
    c = np.asarray(b["P"], float)[b["T"]].mean(1)
    basse = np.r_[basse, ~(c[:, 2] - _altitudes(sol, c[:, 0], c[:, 1]) > 1.3)]
    T = np.concatenate([a["T"], b["T"] + len(a["P"])])
    dessus, boites = _arbre(P, T[basse]), shapely.box(*np.array(CHAMPS).T)
    V, F, n, r = [], [], 0, np.random.default_rng(1798)
    for x0, y0, x1, y1 in CHAMPS:
        x, y = (x0 + np.arange(-2, round((x1 - x0) / PAS) + 3) * PAS for x0, x1 in ((x0, x1), (y0, y1)))  # deux points de plus de chaque côté : ils passent sous la neige du modèle, la couture ne bâille pas
        x, y = np.meshgrid(x, y)
        z, h = _altitudes(sol, x, y), _altitudes(dessus, x, y)
        vu = np.isfinite(z)
        e0 = np.where(vu & np.isfinite(h), np.clip(h - z, 0, 1.2), 0)
        bord = np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y))
        e, t = tasse(e0, bord, r), np.clip(bord / 0.7, 0, 1)
        t = t * t * (3 - 2 * t)
        g = lambda q: cv2.GaussianBlur(q.astype("f4"), (0, 0), 0.18 / PAS)
        plan = np.where(vu, z, 0)
        z = np.where(vu, g(plan) / np.maximum(g(vu), 1e-3), 0) * t + plan * (1 - t) + e - 0.014 * np.exp(-e / 0.02) - 0.004 * (bord < 0)  # la couche naît un doigt sous le sol : aucun jour à son pied
        i = np.arange(x.size).reshape(x.shape)
        q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
        q = q[(e.ravel()[q].max(1) > 0.004) & vu.ravel()[q].all(1) & (np.ptp(plan.ravel()[q], axis=1) < 0.5)]
        ix, q = np.unique(q, return_inverse=True)
        V.append(np.stack([x.ravel()[ix], y.ravel()[ix], z.ravel()[ix]], 1)), F.append(q.reshape(-1, 4) + n)
        n += len(ix)
    # le reste de la neige, coupé au bord des champs
    t = shapely.polygons(np.concatenate([P[T][..., :2], P[T][:, :1, :2]], 1))
    dedans, touche = np.zeros(len(T), bool), np.zeros(len(T), bool)
    for q in boites:
        dedans |= basse & shapely.covers(q, t)
        touche |= basse & shapely.intersects(q, t)
    L, W, k = T[~touche].tolist(), P.tolist(), shapely.union_all(boites)
    for i in np.flatnonzero(touche & ~dedans):
        A, B, C = P[T[i]]
        m = np.cross(B - A, C - A)
        for q in shapely.get_parts(shapely.difference(t[i], k)) if abs(m[2]) > 1e-9 else ():
            if q.geom_type == "Polygon" and q.area > 1e-4:
                for u in shapely.get_parts(shapely.constrained_delaunay_triangles(q)):
                    p = [(x, y, A[2] - (m[0] * (x - A[0]) + m[1] * (y - A[1])) / m[2]) for x, y in list(u.exterior.coords)[:3]]
                    s = (p[1][0] - p[0][0]) * (p[2][1] - p[0][1]) - (p[1][1] - p[0][1]) * (p[2][0] - p[0][0])
                    L.append([len(W), len(W) + 1, len(W) + 2] if s > 0 else [len(W), len(W) + 2, len(W) + 1])
                    W += p
    for nom, v, f in (("A_N", W, L), ("D_N", np.concatenate(V).tolist(), np.concatenate(F).tolist())):
        me = bpy.data.meshes.new(nom)
        me.from_pydata(v, [], f)
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
        me.materials.append(bpy.data.materials["neige"])
        o = bpy.data.objects[nom]
        o.data, o.hide_render = me, False
    print("neige :", sum(len(f) for f in F), "mailles de", PAS, "m,", len(L), "triangles du modèle gardés", flush=True)


def neige_vraie() -> None:
    """neige tassée par le vent : modelé de 60 cm, de 8 cm et grain de 4 mm, lumière qui pénètre un peu, cristaux qui brillent au soleil"""
    m = bpy.data.materials.get("neige")
    if m is None:
        return
    nt, n, K = _outils(m)
    nt.nodes.clear()
    ici = n("NewGeometry").outputs["Position"]
    p, s = n("BsdfPrincipled", Roughness=0.62, IOR=1.31), n("OutputMaterial")
    p.inputs["Base Color"].default_value = (0.87, 0.895, 0.925, 1)
    p.inputs["Specular IOR Level"].default_value = 0.35
    relief = None
    for echelle, detail, force, creux in ((1.7, 3.0, 0.55, 0.050), (12.0, 3.0, 0.45, 0.008), (240.0, 2.0, 0.50, 0.0016)):
        b = n("Bump", Strength=force, Distance=creux)
        K(_bruit(n, K, ici, echelle, detail, 0.25, 0.75), b.inputs["Height"])
        if relief:
            K(relief, b.inputs["Normal"])
        relief = b.outputs[0]
    v = n("TexVoronoi", Scale=420.0)  # un cristal sur cent, tourné au hasard, renvoie le soleil
    K(ici, v.inputs["Vector"])
    c, g = n("SeparateColor"), n("Math", operation="GREATER_THAN")
    g.inputs[1].default_value = 0.988
    K(v.outputs["Color"], c.inputs[0]), K(c.outputs[0], g.inputs[0])
    e, ec, mx = n("VectorMath", operation="SUBTRACT"), n("VectorMath", operation="MULTIPLY_ADD"), n("Mix", data_type="VECTOR")
    e.inputs[1].default_value, ec.inputs[1].default_value = (0.5, 0.5, 0.5), (0.9, 0.9, 0.9)
    K(v.outputs["Color"], e.inputs[0]), K(e.outputs[0], ec.inputs[0]), K(relief, ec.inputs[2])
    K(g.outputs[0], mx.inputs[0]), K(relief, mx.inputs[4]), K(ec.outputs[0], mx.inputs[5])
    r = n("MapRange", To_Min=0.62, To_Max=0.18)
    K(g.outputs[0], r.inputs["Value"]), K(r.outputs[0], p.inputs["Roughness"]), K(mx.outputs[1], p.inputs["Normal"])
    K(p.outputs[0], s.inputs[0])


def sols_mouilles() -> None:
    """enrobé, dalles et marches déneigés : mouillés par plaques, donc plus sombres et plus lisses, avec des restes de neige tassée"""
    for nom, c in FANES.items():
        m = bpy.data.materials.get(nom)
        p = m and next((k for k in m.node_tree.nodes if k.type == "BSDF_PRINCIPLED"), None)
        if p and p.inputs["Base Color"].links:
            nt, n, K = _outils(m)
            f = n("VectorMath", operation="MULTIPLY")
            f.inputs[1].default_value = c
            K(p.inputs["Base Color"].links[0].from_socket, f.inputs[0]), K(f.outputs[0], p.inputs["Base Color"])
    for nom, (peu, beaucoup) in MOUILLES.items():
        m = bpy.data.materials.get(nom)
        p = m and next((k for k in m.node_tree.nodes if k.type == "BSDF_PRINCIPLED"), None)
        if not p:
            continue
        nt, n, K = _outils(m)
        ici = n("NewGeometry").outputs["Position"]
        eau = _bruit(n, K, ici, 0.9, 4.0, 0.36, 0.56)
        reste = n("Math", operation="MULTIPLY")
        K(_bruit(n, K, ici, 0.55, 3.0, peu, beaucoup), reste.inputs[0]), K(_bruit(n, K, ici, 14.0, 6.0, 0.44, 0.62), reste.inputs[1])
        base, r = p.inputs["Base Color"], p.inputs["Roughness"]
        sombre, blanc = n("VectorMath", operation="SCALE"), n("Mix", data_type="RGBA")
        f = n("MapRange", To_Min=0.86, To_Max=0.50)
        K(eau, f.inputs["Value"]), K(f.outputs[0], sombre.inputs["Scale"])
        if base.links:
            K(base.links[0].from_socket, sombre.inputs[0])
        else:
            sombre.inputs[0].default_value = base.default_value[:3]
        blanc.inputs[7].default_value = (0.74, 0.77, 0.81, 1)
        K(reste.outputs[0], blanc.inputs[0]), K(sombre.outputs[0], blanc.inputs[6]), K(blanc.outputs[2], base)
        lisse, mat = n("MapRange", To_Max=0.24), n("Mix", data_type="FLOAT")
        if r.links:
            K(r.links[0].from_socket, lisse.inputs["To Min"])
        else:
            lisse.inputs["To Min"].default_value = r.default_value
        mat.inputs[3].default_value = 0.75
        K(eau, lisse.inputs["Value"]), K(reste.outputs[0], mat.inputs[0]), K(lisse.outputs[0], mat.inputs[2]), K(mat.outputs[0], r)


def branches_nues(me, garde: float = 0.55) -> None:
    """feuillu en hiver : chaque feuille, un losange de deux triangles, devient un rameau fin ; les autres disparaissent"""
    i, v = np.empty(len(me.polygons), "i4"), np.empty(len(me.vertices) * 3, "f4")
    me.polygons.foreach_get("material_index", i), me.vertices.foreach_get("co", v)
    v, k = v.reshape(-1, 3), int((i == 1).sum()) // 2
    q = v[len(v) - 6 * k :].reshape(k, 6, 3)  # base, bord, pointe, base, pointe, autre bord (arbres.py, feuilles())
    a, d = q[:, 0].copy(), q[:, 2].copy()
    d = a + (d - a) * 1.9
    c = (a + d) / 2
    b, f = c + (q[:, 1] - (q[:, 0] + q[:, 2]) / 2) * 0.10, c + (q[:, 5] - (q[:, 0] + q[:, 2]) / 2) * 0.10
    p = np.stack([a, b, d, a, d, f], 1)
    p[np.random.default_rng(3).random(k) > garde] = 0  # au pied du tronc : triangles sans surface
    v[len(v) - 6 * k :] = p.reshape(-1, 3)
    me.vertices.foreach_set("co", v.ravel())
    me.update()


def vegetation() -> None:
    """herbe sous la neige, conifères chargés, feuillus nus"""
    import arbres

    for o in [o for o in bpy.data.objects if o.name.split(".")[0] in ("pose", "pose-m")]:
        bpy.data.objects.remove(o)
    for nom in arbres.ESSENCES:
        L = [me for me in bpy.data.meshes if me.name.startswith(f"arbre-{nom}")]
        if L:
            mats = arbres.matieres(nom, True)
        for me in L:
            for k, x in enumerate(mats):
                me.materials[k] = x
            if nom == "feuillu":
                branches_nues(me)
